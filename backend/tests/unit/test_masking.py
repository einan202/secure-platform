"""IP addresses must be replaced by server names. No database."""

from types import SimpleNamespace

from app.masking import Masker


def event(**changes):
    values = dict(asset_hostname="web-01", asset_ip="10.0.0.1", source_ip="203.0.113.9",
                  title="t", description="d", tags=[])
    return SimpleNamespace(**{**values, **changes})


def test_known_server_address_becomes_its_hostname():
    masker = Masker([event(), event(asset_hostname="db-01", asset_ip="10.0.0.2", source_ip="10.0.0.1")])
    assert masker.mask("10.0.0.1 talked to 10.0.0.2") == "web-01 talked to db-01"


def test_unknown_addresses_get_stable_internal_or_external_labels():
    masker = Masker([event(source_ip="203.0.113.9"), event(source_ip="10.9.9.9"),
                     event(source_ip="203.0.113.9")])
    assert masker.mask("203.0.113.9") == "external-host-1"
    assert masker.mask("10.9.9.9") == "internal-host-1"


def test_addresses_inside_text_ports_ranges_and_punctuation():
    masker = Masker([event(description="from 198.51.100.7:22, range 10.0.0.0/24. Last 8.8.8.8.")])
    masked = masker.mask("from 198.51.100.7:22, range 10.0.0.0/24. Last 8.8.8.8.")
    assert "198.51.100.7" not in masked and "10.0.0.0" not in masked and "8.8.8.8" not in masked
    assert masked.endswith(".") and ":22" in masked and "/24" in masked


def test_asset_known_only_by_ip_is_still_masked():
    """For example a cloud resource whose hostname field holds an address."""
    masker = Masker([event(asset_hostname="54.0.0.1", asset_ip="54.0.0.1", source_ip="54.0.0.1")])
    assert masker.mask("54.0.0.1") == "external-host-1"


def test_strings_that_are_not_addresses_are_left_alone():
    masker = Masker([event()])
    for text in ("version 1.2.3", "999.1.1.1", "build 1.2.3.4.5", "evt-001"):
        assert masker.mask(text) == text


def test_address_never_seen_before_is_still_hidden():
    assert Masker([]).mask("1.2.3.4") == "unknown-host"
