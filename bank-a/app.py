"""Fake Bank A. Its old system speaks JSON, with its own field names."""
from flask import Flask, jsonify

app = Flask(__name__)
ACCOUNTS = {
    "1001": {"acct_no": "1001", "available_balance": "2500.00", "ccy": "EGP"},
    "1002": {"acct_no": "1002", "available_balance": "780.50", "ccy": "EGP"},
}


@app.get("/health")
def health():
    return jsonify(status="ok")


@app.get("/legacy/account/<number>")
def account(number):
    if number not in ACCOUNTS:
        return jsonify(err="NO_SUCH_ACCOUNT"), 404
    return jsonify(ACCOUNTS[number])
