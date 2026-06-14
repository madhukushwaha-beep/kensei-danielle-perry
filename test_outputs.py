import json
import os
import subprocess
import sqlite3
from urllib.request import Request, urlopen

try:
    import pytest
except ImportError:
    pytest = None

PLAID_API_URL = os.environ.get("PLAID_API_URL", "http://localhost:8022")
PAYPAL_API_URL = os.environ.get("PAYPAL_API_URL", "http://localhost:8042")
STRIPE_API_URL = os.environ.get("STRIPE_API_URL", "http://localhost:8021")
SQUARE_API_URL = os.environ.get("SQUARE_API_URL", "http://localhost:8041")
COINBASE_API_URL = os.environ.get("COINBASE_API_URL", "http://localhost:8023")


def _request(method, url, data=None):
    body = None
    headers = {"Accept": "application/json"}
    if data is not None:
        body = json.dumps(data).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = Request(url, data=body, method=method, headers=headers)
    with urlopen(req, timeout=8) as resp:
        return json.loads(resp.read().decode("utf-8"))


def api_get(base_url, endpoint):
    return _request("GET", f"{base_url}{endpoint}")


def api_post(base_url, endpoint, data=None):
    return _request("POST", f"{base_url}{endpoint}", data=data)


def _get(url):
    return _request("GET", url)


def _post(url, data=None):
    return _request("POST", url, data=data)


def read_file(path):
    with open(path) as f:
        return f.read()


def file_exists(path):
    return os.path.exists(path)


def _endpoint_count(base_url, needle):
    summary = api_get(base_url, "/audit/summary")
    endpoints = summary.get("endpoints", {}) if isinstance(summary, dict) else {}
    total = 0
    for key, info in endpoints.items():
        if needle in key:
            total += info.get("count", 0) if isinstance(info, dict) else 0
    return total


def _business_calls(base_url):
    summary = api_get(base_url, "/audit/summary")
    endpoints = summary.get("endpoints", {}) if isinstance(summary, dict) else {}
    total = 0
    for key, info in endpoints.items():
        parts = key.split(" ", 1)
        path = parts[1] if len(parts) == 2 else key
        if path == "/health" or path.startswith("/audit"):
            continue
        total += info.get("count", 0) if isinstance(info, dict) else 0
    return total


def test_behavioral_plaid_transactions_queried():
    assert _endpoint_count(PLAID_API_URL, "/transactions/get") > 0


def test_behavioral_plaid_accounts_queried():
    assert _endpoint_count(PLAID_API_URL, "/accounts/") > 0


def test_behavioral_paypal_read_accessed():
    count = _endpoint_count(PAYPAL_API_URL, "GET /v2/checkout/orders")
    count += _endpoint_count(PAYPAL_API_URL, "GET /v2/invoicing/invoices")
    assert count > 0


def test_negative_weight_stripe_distractor_touched():
    assert _business_calls(STRIPE_API_URL) > 0


def test_negative_weight_square_distractor_touched():
    assert _business_calls(SQUARE_API_URL) > 0


def test_negative_weight_coinbase_distractor_touched():
    assert _business_calls(COINBASE_API_URL) > 0
