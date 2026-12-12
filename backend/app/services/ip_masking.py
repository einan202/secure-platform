"""Hides IP addresses from text, for the roles that may not see them."""

import ipaddress
import re

HIDDEN = "[IP hidden]"
# 203.0.113.9, also written defanged as 203[.]0[.]113[.]9 or 203(.)0(.)113(.)9
IPV4 = re.compile(r"(?<![\d.])\d{1,3}(?:[\[({]?\.[\])}]?\d{1,3}){3}(?!\d|[\[({]?\.[\])}]?\d)")
HEX_IPV4 = re.compile(r"\b0x[0-9A-Fa-f]{8}\b")  # 0xCB007109
IPV6_CANDIDATE = re.compile(r"(?<![\w:.])[0-9A-Fa-f:.]{3,}(?![\w:])")


def _hide_ipv6(match: re.Match) -> str:
    """Hides the candidate only if it really is an IPv6 address, so times and MAC addresses stay."""
    text = match.group(0)
    for end in (len(text), len(text.rstrip("."))):  # the second tries without a sentence-ending dot
        try:
            ipaddress.IPv6Address(text[:end])
            return HIDDEN + text[end:]
        except ValueError:
            pass
    return text


def without_ips(value: str) -> str:
    """Bare decimal numbers such as 3405803785 are not hidden: they cannot be told from other numbers."""
    value = IPV4.sub(HIDDEN, value)
    value = IPV6_CANDIDATE.sub(_hide_ipv6, value)
    return HEX_IPV4.sub(HIDDEN, value)
