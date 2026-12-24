"""Quick tests that need no database or banks. Run: python -m pytest"""
import pytest

import adapters
from app import app


@pytest.fixture
def client():
    return app.test_client()


def test_health(client):
    assert client.get("/health").status_code == 200


def test_partner_is_required(client):
    assert client.get("/api/accounts/bank-a/1001/balance").status_code == 401


def test_unknown_bank_and_bad_account(client):
    headers = {"X-Partner-Id": "test"}
    assert client.get("/api/accounts/bank-z/1/balance", headers=headers).status_code == 404
    assert client.get("/api/accounts/bank-a/abc/balance", headers=headers).status_code == 400


def test_both_banks_become_one_format(monkeypatch):
    replies = {
        "legacy": b'{"acct_no": "1001", "available_balance": "2500.00", "ccy": "EGP"}',
        "core": b'<Customer><Id>2001</Id><Funds currency="EGP">1234575</Funds></Customer>',
    }
    monkeypatch.setattr(adapters, "fetch",
                        lambda url: replies["legacy" if "legacy" in url else "core"])
    a, b = adapters.bank_a("1001"), adapters.bank_b("2001")
    assert a == {"bankId": "bank-a", "accountId": "1001", "balance": 2500.0, "currency": "EGP"}
    assert b == {"bankId": "bank-b", "accountId": "2001", "balance": 12345.75, "currency": "EGP"}
