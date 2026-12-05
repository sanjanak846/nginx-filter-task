# Host, Log and Filter a Simple Website

    client -> Nginx (127.0.0.1:8081) -> Flask app (port 5000, internal only)

## Requirements
Docker with Docker Compose, and Python 3 for the test script.

## Run
    docker compose up -d --build
Open http://127.0.0.1:8081. Dummy login: demo / demo123 (fake).

## Check the app is not reachable directly
    curl http://127.0.0.1:5000      # should fail to connect

## Test
    python3 tests/test_rules.py     # on Windows: python tests/test_rules.py
Wait 60 seconds between runs, or run `docker compose restart nginx`,
because the login rate limit remembers earlier attempts.

## Logs
Written to `logs/access.json`, one JSON object per line.

## Rules
| Rule | Action |
|---|---|
| /.env, /.git, /wp-admin, /wp-login.php, /phpmyadmin | 403 |
| User agent containing sqlmap or nikto | 403 |
| POST /login above 5 quick attempts per IP (1 new slot per 12 s) | 429 |
| Basic SQL injection patterns in search `q` (extra) | 403 |

## Stop
    docker compose down
