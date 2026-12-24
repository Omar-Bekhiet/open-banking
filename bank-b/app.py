"""Fake Bank B. Its old system speaks XML and stores money in piasters."""
from flask import Flask, Response

app = Flask(__name__)
ACCOUNTS = {"2001": 1234575, "2002": 9900}


def xml(body, status=200):
    return Response(body, status=status, mimetype="application/xml")


@app.get("/health")
def health():
    return xml("<Status>ok</Status>")


@app.get("/core/customer/<number>")
def customer(number):
    if number not in ACCOUNTS:
        return xml("<Error>NOT FOUND</Error>", 404)
    return xml(
        f'<Customer><Id>{number}</Id>'
        f'<Funds currency="EGP" unit="piaster">{ACCOUNTS[number]}</Funds></Customer>'
    )
