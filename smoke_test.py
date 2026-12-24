"""Checks a running copy of the project.  python smoke_test.py [URL]"""
import json
import sys
import time
import urllib.error
import urllib.request

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080").rstrip("/")


def call(method, path, body=None):
    req = urllib.request.Request(
        BASE + path, method=method,
        data=json.dumps(body).encode() if body else None,
        headers={"X-Partner-Id": "smoke-test", "Content-Type": "application/json",
                 "User-Agent": "open-banking-smoke-test"})
    try:
        with urllib.request.urlopen(req, timeout=10) as reply:
            return reply.status, reply.read()
    except urllib.error.HTTPError as err:
        return err.code, err.read()
    except OSError as err:
        return 0, str(err).encode()


def check(name, got, want):
    print(("PASS" if got == want else "FAIL"), name, "" if got == want else f"got {got}, wanted {want}")
    if got != want:
        sys.exit(1)


for _ in range(30):                      # give the containers time to start
    if call("GET", "/api/ready")[0] == 200:
        break
    time.sleep(2)

check("gateway and database are up", call("GET", "/api/ready")[0], 200)
check("web page loads", call("GET", "/")[0], 200)
for bank, account, amount in (("bank-a", "1001", 2500.0), ("bank-b", "2001", 12345.75)):
    who = {"bankId": bank, "accountId": account}
    path = f"/api/accounts/{bank}/{account}/balance"
    call("DELETE", "/api/consents", who)
    check(f"{bank}: refused without consent", call("GET", path)[0], 403)
    check(f"{bank}: consent saved", call("POST", "/api/consents", who)[0], 201)
    status, text = call("GET", path)
    check(f"{bank}: allowed with consent", status, 200)
    check(f"{bank}: standard format", json.loads(text), {**who, "balance": amount, "currency": "EGP"})
    call("DELETE", "/api/consents", who)
    check(f"{bank}: refused after withdrawal", call("GET", path)[0], 403)
print("All checks passed.")
