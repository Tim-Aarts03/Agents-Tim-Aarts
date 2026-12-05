import json
from pathlib import Path

from tools.coach_site_build import OUTPUT
from tools.coach_site_serve import NEW_VISITOR, TEST_HOST, TRANSFER, transfer_page


def test_transfer_page_cannot_be_broken_by_text_in_the_data(tmp_path: Path):
    path = tmp_path / "data.json"
    path.write_text(json.dumps({"note": "</script><script>alert(1)</script>"}))
    assert transfer_page(path).count("</script>") == 1


def test_transfer_data_stays_outside_the_published_site():
    assert OUTPUT not in TRANSFER.parents


def test_new_visitor_link_never_runs_on_tims_own_address():
    assert TEST_HOST.startswith("127.0.0.1:")
    assert "localStorage.clear()" in NEW_VISITOR
