# CRICKET IQ – Architectural Decisions

## ADR-001: Lightweight Modular Monolith
- **Context**: Target development hardware is Windows 11 with 8 GB RAM and Ryzen 3.
- **Decision**: Use a single FastAPI backend process with in-process NumPy vectorized simulation and Google OR-Tools optimization. Avoid Docker, Celery, Redis, or local LLMs.
- **Consequence**: Low memory footprint (~150–300 MB idle) and fast local iteration while remaining deployable to standard cloud containers.

## ADR-002: Neon DB (Serverless PostgreSQL)
- **Context**: Managed PostgreSQL without local database server overhead.
- **Decision**: Target Neon DB via `postgresql+psycopg://...?sslmode=require` with `pool_pre_ping=True` and `pool_recycle=300` to gracefully handle Neon auto-suspend/cold starts. Provide an explicit `USE_SQLITE_FALLBACK` / test-DB mode for offline automated tests.

## ADR-003: Raw vs. Processed Data & Temporal Isolation
- **Context**: Pre-match fantasy prediction is invalidated if post-match data leaks into features or backtests.
- **Decision**:
  - Raw ingested deliveries (`raw_deliveries`) store `source`, `retrieved_at`, and `updated_at`.
  - Processed player/match features (`processed_player_match_stats`) and `prediction_runs` enforce a `cutoff_timestamp` strictly prior to `match_date_utc`.
  - `playing_xi_entries` explicitly distinguishes `PREDICTED` vs. `CONFIRMED` lineups and Impact Player status.

## ADR-004: Format-Agnostic & Versioned Scoring Rulesets
- **Context**: IPL/T20 leagues use 20×6-ball overs (with IPL Impact Player since 2023), while The Hundred uses 100 balls per innings in 5-ball sets and a 10-ball bowler limit.
- **Decision**: Parameterize format rules on `leagues` and store fantasy point multipliers and team eligibility constraints as immutable, versioned `scoring_rulesets`.
