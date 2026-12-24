"""Open Banking gateway: checks consent, calls the right bank, logs the request.

It keeps nothing in memory between requests, so any copy can answer any request.
"""
import os
import socket

import psycopg
from flask import Flask, jsonify, request

import adapters

app = Flask(__name__)


def db():
    return psycopg.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        port=os.environ.get("DB_PORT", "5432"),
        dbname=os.environ.get("DB_NAME", "openbanking"),
        user=os.environ.get("DB_USER", "postgres"),
        password=os.environ.get("DB_PASSWORD", ""),
        sslmode=os.environ.get("DB_SSLMODE", "prefer"),
        connect_timeout=3,
    )


def error(status, code, message):
    return jsonify(error=code, message=message), status


def log(conn, partner, action, bank, account, status):
    conn.execute(
        "INSERT INTO audit_log (partner_id, action, bank_id, account_id, status)"
        " VALUES (%s, %s, %s, %s, %s)",
        (partner, action, bank, account, status),
    )


def check_input(bank, account):
    """Return an error reply if the input is bad, otherwise None."""
    if bank not in adapters.BANKS:
        return error(404, "unknown_bank", "That bank is not a member.")
    if not (isinstance(account, str) and account.isascii()
            and account.isdigit() and len(account) <= 20):
        return error(400, "bad_account", "Account must be 1 to 20 digits.")
    return None


@app.errorhandler(psycopg.OperationalError)
def database_down(exc):
    app.logger.error("database error: %s", exc)
    return error(503, "database_unavailable", "Could not reach the database.")


@app.after_request
def show_which_copy_answered(response):
    response.headers["X-Served-By"] = socket.gethostname()
    response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/health")
def health():
    """For the load balancer: is this copy running?"""
    return jsonify(status="ok")


@app.get("/api/ready")
def ready():
    """For the smoke test: can this copy also reach the database?"""
    with db() as conn:
        conn.execute("SELECT 1 FROM consents LIMIT 1")
    return jsonify(status="ok", database="ok")


@app.route("/api/consents", methods=["POST", "DELETE"])
def consents():
    partner = request.headers.get("X-Partner-Id", "").strip()[:50]
    if not partner:
        return error(401, "missing_partner", "Send an X-Partner-Id header.")
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return error(400, "bad_json", "Send a JSON object.")
    bank, account = body.get("bankId"), body.get("accountId")
    if not isinstance(bank, str):
        return error(400, "bad_bank", "bankId must be text.")
    problem = check_input(bank, account)
    if problem:
        return problem

    key = (partner, bank, account)
    with db() as conn:
        if request.method == "POST":
            conn.execute(
                "INSERT INTO consents (partner_id, bank_id, account_id)"
                " VALUES (%s, %s, %s) ON CONFLICT DO NOTHING", key)
            log(conn, partner, "consent_given", bank, account, 201)
            return jsonify(consent="given", bankId=bank, accountId=account), 201
        conn.execute(
            "DELETE FROM consents WHERE partner_id = %s AND bank_id = %s"
            " AND account_id = %s", key)
        log(conn, partner, "consent_withdrawn", bank, account, 200)
        return jsonify(consent="withdrawn", bankId=bank, accountId=account)


@app.get("/api/accounts/<bank>/<account>/balance")
def balance(bank, account):
    partner = request.headers.get("X-Partner-Id", "").strip()[:50]
    if not partner:
        return error(401, "missing_partner", "Send an X-Partner-Id header.")
    problem = check_input(bank, account)
    if problem:
        return problem

    with db() as conn:
        allowed = conn.execute(
            "SELECT 1 FROM consents WHERE partner_id = %s AND bank_id = %s"
            " AND account_id = %s", (partner, bank, account)).fetchone()
        if not allowed:
            reply, status = error(403, "no_consent",
                                  "The customer has not given consent.")
        else:
            try:
                reply, status = jsonify(adapters.BANKS[bank](account)), 200
            except adapters.AccountNotFound:
                reply, status = error(404, "unknown_account",
                                      "The bank has no such account.")
            except adapters.BankUnavailable:
                reply, status = error(502, "bank_unavailable",
                                      "The bank did not answer.")
        log(conn, partner, "balance", bank, account, status)
        return reply, status


@app.get("/api/audit")
def audit():
    """Latest requests, for the demo page. A real system would restrict this."""
    with db() as conn:
        rows = conn.execute(
            "SELECT created_at, partner_id, action, bank_id, account_id, status"
            " FROM audit_log ORDER BY id DESC LIMIT 10").fetchall()
    return jsonify([
        {"time": r[0].isoformat(), "partnerId": r[1], "action": r[2],
         "bankId": r[3], "accountId": r[4], "status": r[5]} for r in rows])
