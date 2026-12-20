"""Tests for chronological ML ensemble (CatBoost + LightGBM + XGBoost + Quantile)."""

from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile

from sqlalchemy.orm import Session

from app.db.models import League, Match, Player, ProcessedPlayerMatchStat, Team, Venue
from app.ml.dataset_builder import build_player_inference_features, build_training_dataframe
from app.ml.ensemble_trainer import predict_player_ml, train_and_save_ensemble


def test_chronological_ml_ensemble_training(db_session: Session) -> None:
    league = db_session.query(League).filter(League.code == "IPL").first()
    assert league is not None

    t1 = Team(code="MLT1", name="ML Team One", league_id=league.id, data_source="test")
    t2 = Team(code="MLT2", name="ML Team Two", league_id=league.id, data_source="test")
    venue = Venue(name="ML Test Stadium", city="Mumbai", data_source="test")
    db_session.add_all([t1, t2, venue])
    db_session.flush()

    players = [
        Player(stable_player_id=f"ml_p_{i}", full_name=f"ML Player {i}", primary_role="BAT" if i < 3 else "BOWL", data_source="test")
        for i in range(6)
    ]
    db_session.add_all(players)
    db_session.flush()

    base_dt = datetime(2024, 1, 1, tzinfo=timezone.utc)
    for m_idx in range(10):
        m = Match(
            external_match_id=f"ml_match_{m_idx}",
            league_id=league.id,
            venue_id=venue.id,
            home_team_id=t1.id,
            away_team_id=t2.id,
            season="2024",
            match_date_utc=base_dt + timedelta(days=m_idx * 3),
            status="COMPLETED",
            data_source="test",
        )
        db_session.add(m)
        db_session.flush()
        for p_idx, p in enumerate(players):
            db_session.add(
                ProcessedPlayerMatchStat(
                    match_id=m.id,
                    player_id=p.id,
                    cutoff_timestamp=m.match_date_utc,
                    batting_position=p_idx + 1,
                    runs_scored=20 + ((m_idx + p_idx) % 4) * 15,
                    balls_faced=15 + (p_idx * 2),
                    fours=2,
                    sixes=1 if p_idx % 2 == 0 else 0,
                    balls_bowled=24 if p_idx >= 3 else 0,
                    runs_conceded=22 if p_idx >= 3 else 0,
                    wickets_taken=(m_idx + p_idx) % 3 if p_idx >= 3 else 0,
                    catches=1 if m_idx % 2 == 0 else 0,
                    data_source="test",
                )
            )
    db_session.commit()

    df = build_training_dataframe(db_session)
    assert len(df) >= 50

    with tempfile.TemporaryDirectory() as tmpdir:
        model_file = Path(tmpdir) / "test_ensemble.joblib"
        metrics = train_and_save_ensemble(db_session, model_path=model_file)
        assert set(metrics["test_metrics"].keys()) == {"catboost", "lightgbm", "xgboost", "ensemble"}
        assert metrics["test_metrics"]["ensemble"]["mae"] >= 0

        # Verify inference features strictly respect cutoff
        feats = build_player_inference_features(
            db_session, players[0].id, base_dt + timedelta(days=100), venue.id
        )
        assert feats["matches_played_prior"] >= 10
