"""Tests for the read-only demo report endpoints."""

from fastapi.testclient import TestClient

from app.api.routes.demo import demo_fixture_ids
from app.main import app

client = TestClient(app)

EXPECTED_MATERIALS = {"aluminium", "pet", "energy", "barley"}


def test_demo_fixtures_cover_all_materials() -> None:
    ids = demo_fixture_ids()
    assert set(ids) == EXPECTED_MATERIALS
    assert all(ids.values())


def test_get_demo_report_aluminium() -> None:
    r = client.get("/demo/reports/aluminium")
    assert r.status_code == 200
    payload = r.json()
    assert payload["status"] == "completed"
    assert payload["material"] == "aluminium"
    assert payload["request_id"] == demo_fixture_ids()["aluminium"]
    report = payload["report_json"]
    assert report["recommendation"]["action"]
    assert len(report["drivers"]) > 0
    assert len(report["evidence"]) > 0


def test_get_demo_report_all_materials() -> None:
    for material in EXPECTED_MATERIALS:
        r = client.get(f"/demo/reports/{material}")
        assert r.status_code == 200
        assert r.json()["material"] == material


def test_get_demo_report_unknown_material() -> None:
    r = client.get("/demo/reports/unknown-material")
    assert r.status_code in (404, 422)


def test_get_demo_executive_pdf() -> None:
    r = client.get("/demo/reports/aluminium/executive.pdf")
    assert r.status_code == 200
    assert r.headers["content-type"] == "application/pdf"
    assert r.content[:5] == b"%PDF-"


def test_demo_report_pdf_url_points_to_demo_route() -> None:
    for material in EXPECTED_MATERIALS:
        r = client.get(f"/demo/reports/{material}")
        assert r.json()["executive_pdf"]["url"] == f"/demo/reports/{material}/executive.pdf"
