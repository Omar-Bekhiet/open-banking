"""Bank adapters: each one turns a bank's own format into our standard format.

To add a bank, write one function and add it to BANKS.
"""
import json
import os
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from decimal import Decimal


class AccountNotFound(Exception):
    pass


class BankUnavailable(Exception):
    pass


def fetch(url):
    try:
        with urllib.request.urlopen(url, timeout=3) as reply:
            return reply.read()
    except urllib.error.HTTPError as error:
        if error.code == 404:
            raise AccountNotFound from error
        raise BankUnavailable from error
    except OSError as error:
        raise BankUnavailable from error


def standard(bank_id, account_id, balance, currency):
    return {
        "bankId": bank_id,
        "accountId": account_id,
        "balance": float(balance),
        "currency": currency,
    }


def bank_a(account_id):
    base = os.environ.get("BANK_A_URL", "http://localhost:9001")
    data = json.loads(fetch(f"{base}/legacy/account/{account_id}"))
    return standard("bank-a", data["acct_no"],
                    Decimal(data["available_balance"]), data["ccy"])


def bank_b(account_id):
    base = os.environ.get("BANK_B_URL", "http://localhost:9002")
    root = ET.fromstring(fetch(f"{base}/core/customer/{account_id}"))
    funds = root.find("Funds")
    return standard("bank-b", root.findtext("Id"),
                    Decimal(funds.text) / 100, funds.get("currency"))


BANKS = {"bank-a": bank_a, "bank-b": bank_b}
