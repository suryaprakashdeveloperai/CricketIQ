
"""Phase 6 tests: chronological backtesting, MAE/calibration, CSV & PDF reports."""

from fastapi.testclient import TestClient


def test_accuracy_lab_backtest_and_reports(client: TestClient) -> None:
    client.post("/api/v1/ingestion/sample-demo")
    matches = client.get("/api/v1/matches").json()
    mid = next(m["id"] for m in matches if m["external_match_id"] == "demo_ipl_2024_m1")
    client.post(f"/api/v1/matches/{mid}/xi/predict")

    sim = client.post(
        "/api/v1/simulations/run",
        json={"match_id": mid, "batches": 200, "xi_mode": "PREDICTED", "seed": 99},
    ).json()
    run_uuid = sim["run_uuid"]

    # Backtest
    bt = client.get(f"/api/v1/accuracy/backtest?match_id={mid}")
    assert bt.status_code == 200
    bt_data = bt.json()
    assert bt_data["evaluated_matches"] == 1
    assert bt_data["mae"] is not None and bt_data["mae"] >= 0
    assert bt_data["rmse"] is not None and bt_data["rmse"] >= bt_data["mae"]
    assert 0.0 <= bt_data["p10_p90_coverage_pct"] <= 100.0
    assert len(bt_data["player_comparisons"]) >= 1

    # Projections CSV
    csv_res = client.get(f"/api/v1/reports/simulations/{run_uuid}/projections.csv")
    assert csv_res.status_code == 200
    assert "text/csv" in csv_res.headers["content-type"]
    assert "player_name,team_side" in csv_res.text

    # Simulation PDF
    pdf_res = client.get(f"/api/v1/reports/simulations/{run_uuid}/report.pdf")
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert pdf_res.content.startswith(b"%PDF")
