"""Sends good and bad requests to the LOCAL site and checks status codes."""
import sys
import urllib.error
import urllib.parse
import urllib.request

BASE = "http://127.0.0.1:8081"
BROWSER = "Mozilla/5.0 (TestScript)"
results = []


def send(path, method="GET", agent=BROWSER, form=None):
    data = urllib.parse.urlencode(form).encode() if form else None
    req = urllib.request.Request(BASE + path, data=data, method=method,
                                 headers={"User-Agent": agent})
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            return r.status
    except urllib.error.HTTPError as e:   # 4xx/5xx arrive as exceptions
        return e.code


def check(name, expected, **kwargs):
    got = send(**kwargs)
    ok = got == expected
    results.append(ok)
    print(f"{'PASS' if ok else 'FAIL'}  expected={expected} got={got}  {name}")


def search(text):
    return "/search?" + urllib.parse.urlencode({"q": text})


print("--- Genuine requests (must NOT be blocked) ---")
check("home page", 200, path="/")
check("login page", 200, path="/login")
check("search page", 200, path="/search")
for term in ["rice", "O'Brien", "union jack", "select seeds",
             "salt or pepper", "environment"]:
    check(f"search: {term}", 200, path=search(term))
check("correct login", 200, path="/login", method="POST",
      form={"username": "demo", "password": "demo123"})

print("--- Scanner paths ---")
for p in ["/.env", "/.env.bak", "/wp-admin", "/wp-admin/", "/WP-ADMIN",
          "/.git/config"]:
    check(p, 403, path=p)

print("--- Bad user agents ---")
check("sqlmap", 403, path="/", agent="sqlmap/1.8")
check("nikto", 403, path="/", agent="Mozilla/5.00 (Nikto/2.5.0)")

print("--- SQL injection in search ---")
check("' OR '1'='1", 403, path=search("' OR '1'='1"))
check("UNION SELECT", 403, path=search("x' UNION SELECT 1,2--"))

print("--- Known gap: comment trick gets past the pattern ---")
check("UNION/**/SELECT (expected to pass the filter)", 200,
      path=search("x' UNION/**/SELECT 1,2--"))

print("--- Login rate limit (10 rapid wrong logins) ---")
codes = [send("/login", "POST", form={"username": "demo", "password": "x"})
         for _ in range(10)]
print("codes:", codes)
# 5 slots in total, 1 already used by the correct login above
ok = codes == [401] * 4 + [429] * 6
results.append(ok)
print(f"{'PASS' if ok else 'FAIL'}  4 reach the app (401), then 6 are 429")
check("GET /login still works while POSTs are limited", 200, path="/login")
check("home still works", 200, path="/")

print(f"\n{sum(results)}/{len(results)} checks passed")
sys.exit(0 if all(results) else 1)
