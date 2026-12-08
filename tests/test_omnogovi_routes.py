import pytest
from fastapi.testclient import TestClient

from app.api import omnogovi_routes as routes
from app.main import app

client = TestClient(app)


def test_status_reports_each_expected_file_as_boolean():
    response = client.get("/api/omnogovi/status")

    assert response.status_code == 200
    body = response.json()
    assert set(body["files"]) == set(routes.EXPECTED_FILES)
    assert all(isinstance(present, bool) for present in body["files"].values())


def test_database_suitability_returns_ranking_and_omnogovi_summary():
    response = client.get("/api/omnogovi/database-suitability")

    assert response.status_code == 200
    body = response.json()
    assert {"units", "criteria", "omnogovi", "aimags"} <= set(body)
    assert body["aimags"], "expected at least one aimag row"
    assert {"aimag", "suitability", "criteria_used"} <= set(body["aimags"][0])
    assert body["omnogovi"] is not None
    assert "suitability" in body["omnogovi"]


def test_gdd_returns_season_total_and_period_totals(tmp_path, monkeypatch):
    monkeypatch.setattr(routes, "DATA_DIR", tmp_path)
    (tmp_path / routes.TEMPERATURE_FILE).write_text(
        "date,tmax,tmin\n"
        "2024-04-30,20,10\n"
        "2024-05-01,20,10\n"
        "2024-05-02,20,10\n"
        "2024-09-30,20,10\n",
        encoding="utf-8",
    )

    response = client.get(
        "/api/omnogovi/gdd",
        params={"last_spring_frost": "2024-05-01", "first_fall_frost": "2024-09-30", "base": 10},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["units"] == {"gdd": "C*day", "base_c": 10.0}
    assert body["growing_season_gdd"] == pytest.approx(5.0)
    assert body["monthly_gdd"] == {"2024-04": 5.0, "2024-05": 10.0, "2024-09": 5.0}
    assert body["annual_gdd"] == {"2024": 20.0}


def test_run_without_inputs_returns_404_naming_missing_file(tmp_path, monkeypatch):
    monkeypatch.setattr(routes, "DATA_DIR", tmp_path)

    response = client.post("/api/omnogovi/run")

    assert response.status_code == 404
    assert "config.json" in response.json()["detail"]
