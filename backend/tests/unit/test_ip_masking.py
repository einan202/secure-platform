"""app/events.py: which texts are hidden from viewers."""

import pytest

from app.services.ip_masking import without_ips


@pytest.mark.parametrize("text, expected", [
    ("from 203.0.113.9", "from [IP hidden]"),
    ("from 203.0.113.9.", "from [IP hidden]."),                         # sentence-ending dot
    ("198.51.100.7:22 and 10.0.0.0/24", "[IP hidden]:22 and [IP hidden]/24"),  # port and range
    ("203[.]0[.]113[.]9", "[IP hidden]"),                              # defanged
    ("203(.)0(.)113(.)9", "[IP hidden]"),
    ("from 2001:db8::1", "from [IP hidden]"),                          # IPv6
    ("from 2001:db8::1.", "from [IP hidden]."),
    ("(::1)", "([IP hidden])"),
    ("::ffff:203.0.113.9", "::ffff:[IP hidden]"),                      # IPv4 inside IPv6
    ("2001:0db8:0000:0000:0000:ff00:0042:8329", "[IP hidden]"),
    ("from 0xCB007109", "from [IP hidden]"),                           # hex form
    ("two: 10.0.0.1, 10.0.0.2", "two: [IP hidden], [IP hidden]"),
], ids=["ipv4", "ipv4-dot", "port-range", "defanged-brackets", "defanged-parens", "ipv6", "ipv6-dot",
        "ipv6-short", "ipv4-in-ipv6", "ipv6-long", "hex", "several"])
def test_addresses_are_hidden(text, expected):
    assert without_ips(text) == expected


@pytest.mark.parametrize("text", [
    "version 1.2.3", "build 1.2.3.4.5", "evt-001", "released 2025-02-18T14:32:01Z",
    "at 12:30:45", "mac aa:bb:cc:dd:ee:ff", "std::vector", "ratio 3:1", "http://example.com:8080/path",
    "bare number 3405803785",
], ids=["version", "five-parts", "id", "timestamp", "time", "mac", "scope", "ratio", "url", "decimal"])
def test_other_text_is_left_alone(text):
    assert without_ips(text) == text
