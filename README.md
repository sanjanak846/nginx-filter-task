# Host, Log and Filter a Simple Website

**Samunnati | Information Security | Cyber Security Pod: Application Security Hardening Program**
Student selection task, individual work.

A small farm-store website placed behind an **Nginx reverse proxy** that:

1. logs every request as **JSON**,
2. **blocks** bad requests (HTTP 403) and **rate-limits** login attempts (HTTP 429),
3. lets **genuine** requests through (HTTP 200).

> **Safety note:** everything runs on my own machine (`127.0.0.1`). All data is dummy data, and the demo login (`demo` / `demo123`) is fake. No external website or system was tested.

---

## Table of contents
1. [Architecture](#1-architecture)
2. [Tech stack](#2-tech-stack)
3. [Project structure](#3-project-structure)
4. [How the project was made](#4-how-the-project-was-made)
5. [How to run it](#5-how-to-run-it)
6. [JSON log format](#6-json-log-format)
7. [Security rules](#7-security-rules)
8. [The 7 demonstrations (website and PowerShell)](#8-the-7-demonstrations)
9. [Results summary](#9-results-summary)
10. [Honest findings and limitations](#10-honest-findings-and-limitations)
11. [What I would add next](#11-what-i-would-add-next)
12. [Author](#12-author)

---

## 1. Architecture

```mermaid
flowchart LR
    U["Browser / PowerShell / test script"] -->|"http://127.0.0.1:8081"| N["Nginx<br/>reverse proxy + filters + JSON log"]
    N -->|"allowed: 200"| F["Flask app<br/>port 5000, internal only"]
    N -.->|"scanner path, bad user agent, SQLi pattern: 403"| X["Blocked at Nginx"]
    N -.->|"too many logins: 429"| X
    N --> L[("logs/access.json")]
```

- Only **Nginx** publishes a port to my computer (`127.0.0.1:8081`).
- The **Flask app has no published port**. It can only be reached inside the Docker network, so it can only be reached through Nginx.

| Status | Meaning in this project |
|---|---|
| **200** | Request passed Nginx and was handled by Flask |
| **401** | Request passed Nginx, but Flask rejected the wrong password |
| **403** | **Nginx** blocked the request because of a rule |
| **429** | **Nginx** rejected the request because the rate limit was exceeded |


## 2. Tech stack

| Part | Tool |
|---|---|
| Website | Python 3, Flask, SQLite (in memory, dummy data), HTML and CSS |
| App server | Gunicorn |
| Reverse proxy | Nginx (official Docker image) |
| Containers | Docker and Docker Compose |
| Testing | Python test script (`urllib`), `curl.exe` in PowerShell |
| Editor | VS Code |

## 3. Project structure

```
nginx-filter-task/
├── app/
│   ├── app.py               # Flask routes: home, login, search
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── static/style.css
│   └── templates/           # base, home, login, search, product card
├── nginx/
│   └── default.conf         # reverse proxy, JSON log format, all rules
├── tests/
│   └── test_rules.py        # good and bad requests, checks status codes
├── logs/                    # access.json is written here
├── docker-compose.yml
└── README.md
```

## 4. How the project was made

1. **Built the website** with Flask. It has a home page, a login page and a search page.
   - The login accepts one fake user. A wrong password returns 401.
   - Search reads dummy products from an in-memory SQLite table. Queries are **parameterised** (`?`), so user input is treated as data and never as SQL.
2. **Containerised the app** with a `Dockerfile`. It runs under Gunicorn as a non-root user on port 5000.
3. **Put Nginx in front** with Docker Compose.
   - The `app` service uses `expose: 5000` and **no `ports:`**, so it is not reachable from the host.
   - The `nginx` service publishes only `127.0.0.1:8081:80`.
4. **Enabled JSON access logging** with a custom `log_format ... escape=json`. Nginx writes one JSON object per request to `logs/access.json`, which is mounted from the container.
5. **Added the filtering rules** in `nginx/default.conf` (see [section 7](#7-security-rules)).
6. **Wrote `tests/test_rules.py`.** It sends genuine requests (which must be allowed) and bad requests (which must be blocked), and checks every status code.
7. **Checked the logs** to confirm which requests were allowed (200), blocked (403) and rate-limited (429).
8. **Improved the interface** (store layout, product cards, filter sidebar, login card) without changing the form field names, so the tests stayed valid.

## 5. How to run it

**Requirements:** Docker Desktop (with Docker Compose) and Python 3.

```powershell
# 1. Clone and enter the project
git clone <this-repo-url>
cd nginx-filter-task

# 2. Build and start both containers (first run needs internet)
docker compose up -d --build
docker compose ps

# 3. Open the site
#    http://127.0.0.1:8081
#    Demo login (fake): demo / demo123

# 4. Prove the app is NOT reachable directly (this should FAIL to connect)
curl.exe http://127.0.0.1:5000

# 5. Run the automated tests
docker compose restart nginx
python tests/test_rules.py

# 6. Stop everything
docker compose down
```

- If port **8081** is busy, change it in `docker-compose.yml` (`"127.0.0.1:8081:80"`) **and** in `BASE` at the top of `tests/test_rules.py`.
- The login rate limit remembers earlier attempts. Run `docker compose restart nginx` (or wait one minute) before each test run or demo.
- With Docker Desktop the logged `client_ip` may be a Docker gateway address (for example `172.x.x.x`) instead of `127.0.0.1`.

![Containers running](screenshots/02-docker-running.png)
![Direct access to Flask fails](screenshots/03-direct-access-blocked.png)

## 6. JSON log format

Each request is one line in `logs/access.json`:

```json
{"time":"2026-12-05T22:01:59+05:30","client_ip":"127.0.0.1","method":"GET","url":"/.env","status":403,"response_time":0.000,"user_agent":"Mozilla/5.0 (TestScript)","rule":"scanner_path","limit_status":"","upstream_status":""}
```

| Field | Meaning | Required by task |
|---|---|---|
| `time` | When the request happened (ISO 8601) | Yes |
| `client_ip` | Who sent it | Yes |
| `method` | GET, POST, ... | Yes |
| `url` | Path and query string | Yes |
| `status` | HTTP status returned | Yes |
| `response_time` | Seconds to serve the request | Yes |
| `user_agent` | Client identification | Yes |
| `rule` | Which rule blocked it (empty if none) | Extra |
| `limit_status` | `PASSED` or `REJECTED` by the rate limiter | Extra |
| `upstream_status` | Status from Flask. **Empty means Flask never saw the request** | Extra |

The three extra fields answer "what happened to this request?" without guessing from the status code. `escape=json` stops a crafted user agent from breaking the log format.

![JSON log fields](screenshots/18-log-fields.png)

## 7. Security rules

| # | Rule | Result |
|---|---|---|
| 1 | Paths `/.env`, `/.git`, `/wp-admin`, `/wp-login.php`, `/phpmyadmin` (case-insensitive) | **403** |
| 2 | User agent containing `sqlmap` or `nikto` | **403** |
| 3 | `POST /login` more than 5 quick attempts per IP (one new slot every 12 s) | **429** |
| 4 | Two SQL-injection patterns in the search parameter `q` (`UNION SELECT`, quote followed by `OR`) | **403** |

Key parts of `nginx/default.conf`:

```nginx
# Rule 2: flag scanner user agents
map $http_user_agent $bad_agent { default 0; "~*(sqlmap|nikto)" 1; }

# Rule 3: only POSTs count toward the login limit
map $request_method $login_key { default ""; POST $binary_remote_addr; }
limit_req_zone $login_key zone=login:10m rate=5r/m;

# Rule 1: scanner paths
location ~* ^/(\.env|\.git|wp-admin|wp-login\.php|phpmyadmin)($|/|\.) { return 403; }

# Rule 3 applied to the login page
location = /login {
    limit_req zone=login burst=4 nodelay;
    limit_req_status 429;      # default would be 503
    proxy_pass http://app:5000;
}
```

The full file is `nginx/default.conf`.

---

## 8. The 7 demonstrations

Each demonstration is shown **in the browser** (what a normal user or attacker sees) and **in PowerShell** (how a tester builds the exact request). The base address is `http://127.0.0.1:8081`.

> Run `docker compose restart nginx` first so the login counter starts clean.

### Demo 1: Normal product search (allowed, 200)

**Website:** open `/search`, type `rice` and press Search. Product cards appear. Also try the filters (type, brand, price range).

![Website: normal search](screenshots/05-website-search.png)

**PowerShell:**
```powershell
curl.exe -i "http://127.0.0.1:8081/search?q=rice"
```
Expected: `HTTP/1.1 200 OK`.

![PowerShell: normal request 200](screenshots/10-ps-normal-200.png)

### Demo 2: SQL injection pattern (blocked, 403)

**Website:** on the search page enter `' OR '1'='1` and press Search. Nginx returns a **403 Forbidden** page.

![Website: SQLi blocked](screenshots/07-web-sqli-403.png)
![Website: SQLi blocked](screenshots/07.1-web-sqli-403.png)

**PowerShell:**
```powershell
curl.exe -i --get --data-urlencode "q=' OR '1'='1" http://127.0.0.1:8081/search
curl.exe -i --get --data-urlencode "q=UNION SELECT" http://127.0.0.1:8081/search
```
Expected: `403 Forbidden` for both. Flask never receives these requests.

![PowerShell: SQLi 403](screenshots/11-ps-sqli-403.png)
![PowerShell: SQLi 403](screenshots/11.1-ps-sqli-403.png)

### Demo 3: Sensitive path discovery (blocked, 403)

**Website:** type these into the address bar:
```
http://127.0.0.1:8081/.env
http://127.0.0.1:8081/.git/config
http://127.0.0.1:8081/wp-admin
```

![Website: sensitive path blocked](screenshots/08-web-env-403.png)

**PowerShell:**
```powershell
curl.exe -i http://127.0.0.1:8081/.env
curl.exe -i http://127.0.0.1:8081/.git/config
curl.exe -i http://127.0.0.1:8081/wp-admin
```
Expected: `403 Forbidden` for all three.

![PowerShell: paths 403](screenshots/12-ps-paths-403.png)
![PowerShell: paths 403](screenshots/12.1-ps-paths-403.png)
![PowerShell: paths 403](screenshots/12.2-ps-paths-403.png)

### Demo 4: Scanner user agent (blocked, 403)

**Website (optional):** a browser sets its own user agent. In Chrome, open DevTools, then **More tools, Network conditions**, untick *Use browser default*, enter `sqlmap`, and reload the home page.

![Website: scanner user agent blocked](screenshots/13-ps-useragent.png)
![Website: scanner user agent blocked](screenshots/13.1-ps-useragent.png)
![Website: scanner user agent blocked](screenshots/13.2-ps-useragent.png)

**PowerShell:**
```powershell
curl.exe -i -A "sqlmap" http://127.0.0.1:8081/
curl.exe -i -A "nikto" http://127.0.0.1:8081/
curl.exe -i -A "Mozilla/5.0" http://127.0.0.1:8081/     # normal agent, for comparison
```
Expected: `403`, `403`, then `200 OK`.


### Demo 5: Repeated login attempts (401 then 429)

**Website:** open `/login` and submit a wrong password about 6 times quickly. The first attempts show "Invalid username or password" (401). After the limit, Nginx returns **429 Too Many Requests**.

![Website: login rate limit](screenshots/09-web-login-429.png)

**PowerShell:**
```powershell
1..10 | ForEach-Object {
  curl.exe -s -o NUL -w "%{http_code} " -X POST -d "username=demo&password=wrong" http://127.0.0.1:8081/login
}
```
Expected: the first few `401`, the rest `429`. Genuine `GET` requests to `/login` and `/` still return 200 during the limit, because only POSTs are counted.

![PowerShell: rate limit](screenshots/14-ps-ratelimit-429.png)

### Demo 6: JSON access logs

**Website:** not applicable. This reads the log file written by Nginx for all the requests above.

**PowerShell:**
```powershell
Get-Content logs\access.json -Tail 15
Select-String '"status":200' logs\access.json | Select-Object -Last 3
Select-String '"status":403' logs\access.json | Select-Object -Last 5
Select-String '"status":429' logs\access.json | Select-Object -Last 5
Get-Content logs\access.json -Tail 1 | ConvertFrom-Json
```

Allowed (200):
![Log: allowed](screenshots/15-log-allowed-200.png)

Blocked (403):
![Log: blocked](screenshots/16-log-blocked-403.png)

Rate-limited (429):
![Log: rate limited](screenshots/17-log-ratelimited-429.png)

How to read a line: `status` is what the client got, `rule` says which rule fired, `limit_status` says whether the rate limiter rejected it, and an empty `upstream_status` means Flask never saw the request.

### Demo 7: Automated test suite

**Website:** not applicable (a script).

**PowerShell:**
```powershell
docker compose restart nginx
python tests/test_rules.py
```
The script sends 10 genuine requests, 6 scanner paths, 2 bad user agents, 2 SQL-injection strings, 1 known bypass and the login burst, and prints PASS or FAIL for each. Expected: **24/24 checks passed**.

![Test suite 24/24](screenshots/19-test-suite-24.png)

---

## 9. Results summary

| # | Request | Expected | Screenshot |
|---|---|---|---|
| 1 | Normal search (`rice`, `O'Brien`, `union jack`, ...) | 200 | 05, 10 |
| 2 | `' OR '1'='1`, `UNION SELECT` in search | 403 | 07, 11 |
| 3 | `/.env`, `/.git/config`, `/wp-admin` | 403 | 08, 12 |
| 4 | User agent `sqlmap` / `nikto` | 403 | 13 |
| 5 | Repeated wrong logins | 401, then 429 | 09, 14 |
| 6 | JSON access logs | One line per request | 15, 16, 17, 18 |
| 7 | `python tests/test_rules.py` | 24/24 passed | 19 |

**Did any genuine request get blocked?** None of the genuine requests in the test script were blocked. See the false positive below, which I found separately.

## 10. Honest findings and limitations

What did not work perfectly, reported as found:

| Finding | Detail |
|---|---|
| **SQL filter can be bypassed** | `x' UNION/**/SELECT 1,2--` returns 200, because the pattern expects a space between the words. The test script lists this as a known gap on purpose. |
| **SQL filter has false positives** | A harmless search such as `union select committee` is blocked with 403, because it contains the pattern. |
| **Other encodings pass** | Double-encoded input (`%2527`) and a tab instead of a space were not matched in my testing. |
| **Real protection is elsewhere** | The app is protected from SQL injection by **parameterised queries** in `app.py`. The Nginx patterns are only a first filter. |
| **User agent is easy to fake** | Blocking `sqlmap` and `nikto` only stops tools that announce themselves. |
| **Rate limit is per IP** | Attempts spread across many IP addresses would not be limited. |
| **Local demo only** | Plain HTTP, one hard-coded demo user with no sessions, an in-memory database, no CSRF protection and a growing log file. This is not production-ready. |

## 11. What I would add next

1. **ModSecurity with the OWASP Core Rule Set** instead of hand-written regular expressions.
2. **HTTPS** with a certificate, plus security headers (HSTS, CSP, X-Frame-Options).
3. **fail2ban or a similar tool** to block repeat offenders by IP, not just slow them down.
4. **Log rotation, retention and alerts**, with the JSON logs shipped to a SIEM.
5. **Real authentication:** hashed passwords, sessions, logout, CSRF tokens and account lockout.
6. **Per-client rate limits for all routes**, and `real_ip` handling when behind a load balancer.

## 12. Author

**Name:** `<SANJANA K>`
**Programme:** B.Tech CSE (Cyber Security), VIT Vellore
**Task:** Samunnati selection task, Cyber Security Pod

