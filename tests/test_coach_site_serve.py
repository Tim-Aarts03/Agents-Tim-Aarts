import json
from pathlib import Path

from tools.coach_site_build import OUTPUT
from tools.coach_site_serve import NEW_VISITOR, OWN_HOST, TRANSFER, CoachHandler, transfer_page


def test_transfer_page_cannot_be_broken_by_text_in_the_data(tmp_path: Path):
    path = tmp_path / "data.json"
    path.write_text(json.dumps({"note": "</script><script>alert(1)</script>"}))
    assert transfer_page(path).count("</script>") == 1


def test_transfer_data_stays_outside_the_published_site():
    assert OUTPUT not in TRANSFER.parents


def test_new_visitor_link_never_runs_on_tims_own_address():
    assert OWN_HOST.startswith("localhost:")
    assert "localStorage.clear()" in NEW_VISITOR


def handler(address: str, host: str) -> CoachHandler:
    h = CoachHandler.__new__(CoachHandler)
    h.client_address, h.headers = (address, 0), {"Host": host}
    return h


def test_only_this_mac_can_copy_tims_data():
    assert handler("127.0.0.1", OWN_HOST).from_this_mac()
    # A phone on the wifi cannot get it, not even by pretending to be localhost.
    assert not handler("192.168.68.20", OWN_HOST).from_this_mac()
    assert not handler("127.0.0.1", "192.168.68.108:8765").from_this_mac()
