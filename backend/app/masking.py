"""Replaces IP addresses with server names before anything leaves the API."""

import ipaddress
import re
from collections.abc import Iterable

IPV4 = re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d]|\.\d)")
INTERNAL = [ipaddress.ip_network(n) for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")]


def _address(text: str) -> ipaddress.IPv4Address | None:
    try:
        return ipaddress.IPv4Address(text)
    except ValueError:
        return None


class Masker:
    """Built from all events (in a fixed order), so a given IP always gets the same name."""

    def __init__(self, events: Iterable):
        events = list(events)
        self._names: dict[str, str] = {}
        for event in events:
            # An asset that is only known by its IP has no server name to use.
            if _address(event.asset_ip) and not _address(event.asset_hostname):
                self._names.setdefault(event.asset_ip, event.asset_hostname)
        self._counts = {"internal": 0, "external": 0}
        for event in events:
            for text in (event.source_ip, event.asset_ip, event.asset_hostname,
                         event.title, event.description, *event.tags):
                for match in IPV4.findall(text):
                    self._label(match)

    def _label(self, ip: str) -> None:
        address = _address(ip)
        if address is None or ip in self._names:
            return
        kind = "internal" if any(address in network for network in INTERNAL) else "external"
        self._counts[kind] += 1
        self._names[ip] = f"{kind}-host-{self._counts[kind]}"

    def mask(self, text: str) -> str:
        return IPV4.sub(lambda m: self._names.get(m[0], "unknown-host") if _address(m[0]) else m[0], text)
