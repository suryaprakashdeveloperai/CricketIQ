export interface HealthStatus {
  status: string;
  app_name: string;
  app_version: string;
  environment: string;
  database_connected: boolean;
  database_dialect: string;
  timestamp_utc: string;
}

export interface League {
  id: number;
  code: string;
  name: string;
  format_type: string;
  innings_balls: number;
  balls_per_over: number;
  max_balls_per_bowler: number;
  powerplay_balls: number;
  supports_impact_player: boolean;
  is_active: boolean;
}

export interface ScoringRuleset {
  id: number;
  code: string;
  version: number;
  name: string;
  platform_name: string;
  format_type: string;
  rules_json: Record<string, unknown>;
  is_default: boolean;
  data_source: string;
  updated_at: string;
}

export interface ModuleInfo {
  id: number;
  slug: string;
  name: string;
  phase: number;
  status: string;
  description: string;
}

export interface SystemOverview {
  leagues_count: number;
  rulesets_count: number;
  matches_count: number;
  players_count: number;
  deliveries_count: number;
  modules: ModuleInfo[];
}

export interface MatchSummary {
  id: number;
  external_match_id: string;
  league_code: string;
  season: string;
  match_date_utc: string;
  status: string;
  home_team: string;
  away_team: string;
  venue_name: string | null;
  toss_winner: string | null;
  toss_decision: string | null;
  winner: string | null;
  deliveries_count: number;
  data_source: string;
}

export interface DeliveryRecord {
  id: number;
  match_id: number;
  external_match_id: string;
  innings: number;
  over_number: number;
  ball_number: number;
  batter: string;
  bowler: string;
  runs_off_bat: number;
  extras: number;
  extra_type: string | null;
  wicket_kind: string | null;
  data_source: string;
}

export interface Venue {
  id: number;
  name: string;
  city: string | null;
  latitude: number | null;
  longitude: number | null;
  timezone_name: string | null;
}

export interface PhaseSplit {
  phase: string;
  overs_label: string;
  deliveries: number;
  runs: number;
  wickets: number;
  run_rate: number;
  boundary_pct: number;
}

export interface VenueIntelligence {
  venue: Venue;
  sample_matches: number;
  avg_first_innings_score: number | null;
  dew_chasing_bias: number | null;
  phase_splits: PhaseSplit[];
  data_quality: string;
}

export interface WeatherObservation {
  id: number;
  observed_at_utc: string;
  is_forecast: boolean;
  temperature_c: number | null;
  humidity_pct: number | null;
  dew_point_c: number | null;
  wind_speed_kmh: number | null;
  precipitation_prob_pct: number | null;
  data_source: string;
}

export interface WeatherAnalysis {
  venue: Venue;
  observations: WeatherObservation[];
  dew_risk: string;
}

export interface BatterBowlerMatchup {
  batter: string;
  bowler: string;
  balls: number;
  runs: number;
  dismissals: number;
  strike_rate: number;
  dot_pct: number;
}

export interface TeamH2H {
  team_a: string;
  team_b: string;
  matches_played: number;
  team_a_wins: number;
  team_b_wins: number;
  matchups: BatterBowlerMatchup[];
}

export interface PlayerRecord {
  id: number;
  stable_player_id: string;
  cricsheet_id: string | null;
  full_name: string;
  primary_role: string;
  batting_style: string | null;
  bowling_style: string | null;
}

export interface PlayerSplitStats {
  matches: number;
  runs: number;
  balls_faced: number;
  batting_avg: number | null;
  strike_rate: number | null;
  wickets: number;
  balls_bowled: number;
  economy: number | null;
  avg_batting_pos: number | null;
  expected_overs: number;
}

export interface PlayerIntelligence {
  player: PlayerRecord;
  cutoff_timestamp: string;
  five_year_history: PlayerSplitStats;
  recent_form_5: PlayerSplitStats;
  venue_split: PlayerSplitStats;
  opponent_split: PlayerSplitStats;
  bowling_phase_balls: Record<string, number>;
  confidence_level: string;
  data_quality: string;
}

export interface XIEntry {
  id: number;
  player_id: number;
  player_name: string;
  primary_role: string;
  team_id: number;
  team_name: string;
  xi_status: string;
  xi_probability: number;
  is_impact_player: boolean;
  expected_batting_order: number | null;
}

export interface MatchXIResponse {
  predicted: XIEntry[];
  confirmed: XIEntry[];
}

export interface InningsSummary {
  mean: number;
  p10: number;
  p50: number;
  p90: number;
}

export interface ScoreHistogramBucket {
  bucket: string;
  innings_1_freq: number;
  innings_2_freq: number;
}

export interface PlayerProjection {
  player_id: number;
  player_name: string;
  role: string;
  team_side: string;
  expected_points: number;
  median_points: number;
  p10_points: number;
  p90_points: number;
  consistency: number;
  failure_probability: number;
  high_score_probability: number;
  confidence_level: string;
  data_quality: string;
}

export interface SimulationResult {
  run_uuid: string;
  match_id: number;
  home_team: string;
  away_team: string;
  league_code: string;
  innings_balls: number;
  batches: number;
  xi_mode: string;
  home_win_probability: number;
  away_win_probability: number;
  innings_1_summary: InningsSummary;
  innings_2_summary: InningsSummary;
  score_histogram: ScoreHistogramBucket[];
  player_projections: PlayerProjection[];
}

export interface SimulationRunMeta {
  id: number;
  run_uuid: string;
  match_id: number;
  model_version: string;
  simulation_batches: number;
  xi_mode: string;
  retrieved_at: string;
}

export interface CaptainCandidate {
  player_id: number;
  player_name: string;
  team_side: string;
  role: string;
  expected_points: number;
  p90_points: number;
  high_score_probability: number;
  failure_probability: number;
  captain_expected_pts: number;
  captain_p90_pts: number;
  gl_captain_score: number;
}

export interface CaptainCombination {
  scenario: string;
  captain_id: number;
  captain_name: string;
  captain_side: string;
  vice_captain_id: number;
  vice_captain_name: string;
  vice_captain_side: string;
  combined_expected_bonus: number;
  combined_p90_bonus: number;
  rationale: string;
}

export interface CaptainResponse {
  run_uuid: string;
  candidates: CaptainCandidate[];
  combinations: CaptainCombination[];
}

export interface PortfolioTeamPlayer {
  player_id: number;
  player_name: string;
  team_side: string;
  role: string;
  expected_points: number;
  p90_points: number;
  is_captain: boolean;
  is_vice_captain: boolean;
}

export interface PortfolioTeam {
  team_number: number;
  strategy: string;
  scenario_tag: string;
  captain_name: string;
  vice_captain_name: string;
  projected_score: number;
  ceiling_score: number;
  home_count: number;
  away_count: number;
  explanation: string;
  players: PortfolioTeamPlayer[];
}

export interface PlayerExposure {
  player_id: number;
  player_name: string;
  team_side: string;
  teams_selected: number;
  exposure_pct: number;
  captain_count: number;
  vc_count: number;
}

export interface PortfolioResult {
  run_uuid: string;
  strategy: string;
  requested_teams: number;
  generated_teams: number;
  unique_captains: number;
  unique_vice_captains: number;
  avg_projected_score: number;
  max_ceiling_score: number;
  player_exposure: PlayerExposure[];
  teams: PortfolioTeam[];
}

export interface BacktestMatchResult {
  match_id: number;
  external_match_id: string;
  match_date_utc: string;
  fixture: string;
  predicted_inn1_p50: number | null;
  actual_inn1_runs: number | null;
  predicted_top_captain: string;
  actual_best_player: string;
  captain_hit: boolean;
  xi_overlap_pct: number | null;
  match_mae: number;
}

export interface BacktestPlayerComparison {
  match_id: number;
  external_match_id: string;
  player_name: string;
  predicted_points: number;
  p10_points: number;
  p90_points: number;
  actual_points: number;
  abs_error: number;
  within_p10_p90: boolean;
}

export interface BacktestReport {
  evaluated_matches: number;
  mae: number | null;
  rmse: number | null;
  p10_p90_coverage_pct: number | null;
  spearman_rank_corr: number | null;
  captain_hit_rate_pct: number | null;
  xi_overlap_pct: number | null;
  match_results: BacktestMatchResult[];
  player_comparisons: BacktestPlayerComparison[];
}

export interface PlayerSplitMetric {
  matches: number;
  runs: number;
  avg: number | null;
  sr: number | null;
  wickets: number;
  econ: number | null;
}

export interface MegaGLXIPlayer {
  player_id: number;
  stable_player_id: string;
  player_name: string;
  primary_role: string;
  image_url: string | null;
  team_id: number;
  team_name: string;
  team_side: string;
  xi_probability: number;
  is_impact_player: boolean;
  expected_batting_order: number | null;
  venue_stats: PlayerSplitMetric;
  opposition_stats: PlayerSplitMetric;
  recent10_stats: PlayerSplitMetric;
}

export interface MegaGLBrief {
  match: {
    id: number;
    external_match_id: string;
    league_code: string;
    season: string;
    match_date_utc: string;
    status: string;
    home_team: string;
    away_team: string;
    venue_id: number | null;
    venue_name: string;
    toss_winner: string | null;
    toss_decision: string | null;
  };
  xi_mode: string;
  playing_xi: MegaGLXIPlayer[];
  venue_favorites: {
    sample_matches: number;
    avg_first_innings_score: number | null;
    dew_chasing_bias: number | null;
    phases: Record<string, { deliveries: number; run_rate: number | null; wickets_per_match: number | null }>;
  };
  toss_factor: {
    venue_matches: number;
    chose_field: number;
    chose_bat: number;
    chase_wins: number;
    bat_first_wins: number;
    chase_win_pct: number | null;
  };
  venue_last_10: {
    match_id: number;
    date: string;
    fixture: string;
    inn1_score: string;
    inn2_score: string;
    toss: string;
    winner: string;
  }[];
  weather_favorites: {
    temperature_c: number | null;
    humidity_pct: number | null;
    dew_point_c: number | null;
    wind_speed_kmh: number | null;
    dew_risk: string;
  };
  xi_head_to_head: {
    batter_name: string;
    bowler_name: string;
    balls: number;
    runs: number;
    dismissals: number;
    strike_rate: number;
    dot_pct: number;
  }[];
  past_patterns: {
    category: string;
    severity: string;
    insight: string;
  }[];
}

export interface MLModelMetrics {
  mae: number;
  rmse: number;
  r2: number;
  spearman: number | null;
}

export interface MLStatusResponse {
  trained: boolean;
  metrics: {
    trained_at_utc: string;
    total_rows: number;
    train_rows: number;
    val_rows: number;
    test_rows: number;
    ensemble_weights: Record<string, number>;
    test_metrics: Record<string, MLModelMetrics>;
    top_features: { feature: string; importance: number }[];
  } | null;
}

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000/api/v1";

async function fetchJson<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, { cache: "no-store", ...init });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`API ${path} failed (${res.status}): ${text}`);
  }
  return (await res.json()) as T;
}

export const apiClient = {
  getHealth: () => fetchJson<HealthStatus>("/health"),
  getLeagues: () => fetchJson<League[]>("/leagues"),
  getRulesets: () => fetchJson<ScoringRuleset[]>("/rulesets"),
  getOverview: () => fetchJson<SystemOverview>("/overview"),
  getMatches: () => fetchJson<MatchSummary[]>("/matches"),
  loadSampleDemo: () =>
    fetchJson<{ label: string; matches_processed: number }>("/ingestion/sample-demo", {
      method: "POST",
    }),
  syncCricsheetOnline: (leagueCode = "IPL", years = 5, maxMatches = 50) =>
    fetchJson<{
      league_code: string;
      matches_ingested: number;
      deliveries_inserted: number;
    }>(
      `/ingestion/cricsheet-sync?league_code=${encodeURIComponent(leagueCode)}&years=${years}&max_matches=${maxMatches}`,
      { method: "POST" }
    ),
  ingestCricsheet: (externalMatchId: string, payload: Record<string, unknown>, leagueCode?: string) =>
    fetchJson<{ status: string; deliveries_inserted: number }>("/ingestion/cricsheet", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        external_match_id: externalMatchId,
        league_code: leagueCode || null,
        payload,
      }),
    }),
  getDeliveries: (params?: { batter?: string; bowler?: string; limit?: number }) => {
    const qs = new URLSearchParams();
    if (params?.batter) qs.set("batter", params.batter);
    if (params?.bowler) qs.set("bowler", params.bowler);
    if (params?.limit) qs.set("limit", String(params.limit));
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return fetchJson<DeliveryRecord[]>(`/historical/deliveries${suffix}`);
  },
  getVenues: () => fetchJson<Venue[]>("/venues"),
  getVenueIntelligence: (venueId: number) =>
    fetchJson<VenueIntelligence>(`/venues/${venueId}/intelligence`),
  getWeather: (venueId: number) => fetchJson<WeatherAnalysis>(`/weather/${venueId}`),
  syncWeather: (venueId: number) =>
    fetchJson<{ observations_synced: number }>(`/weather/${venueId}/sync`, { method: "POST" }),
  getH2H: (teamA?: string, teamB?: string) => {
    const qs = new URLSearchParams();
    if (teamA) qs.set("team_a", teamA);
    if (teamB) qs.set("team_b", teamB);
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return fetchJson<TeamH2H>(`/h2h${suffix}`);
  },
  getPlayers: (q?: string) =>
    fetchJson<PlayerRecord[]>(`/players${q ? `?q=${encodeURIComponent(q)}` : ""}`),
  getPlayerIntelligence: (playerId: number, matchId?: number) =>
    fetchJson<PlayerIntelligence>(
      `/players/${playerId}/intelligence${matchId ? `?match_id=${matchId}` : ""}`
    ),
  getMatchXI: (matchId: number) => fetchJson<MatchXIResponse>(`/matches/${matchId}/xi`),
  predictMatchXI: (matchId: number) =>
    fetchJson<MatchXIResponse>(`/matches/${matchId}/xi/predict`, { method: "POST" }),
  runSimulation: (matchId: number, batches: number, xiMode = "PREDICTED") =>
    fetchJson<SimulationResult>("/simulations/run", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ match_id: matchId, batches, xi_mode: xiMode }),
    }),
  listSimulationRuns: (matchId?: number) =>
    fetchJson<SimulationRunMeta[]>(
      `/simulations/runs${matchId ? `?match_id=${matchId}` : ""}`
    ),
  getSimulationRun: (runUuid: string) =>
    fetchJson<SimulationResult>(`/simulations/runs/${runUuid}`),
  getCaptains: (runUuid: string) =>
    fetchJson<CaptainResponse>(`/simulations/runs/${runUuid}/captains`),
  generatePortfolio: (runUuid: number | string, numTeams: number, strategy: string) =>
    fetchJson<PortfolioResult>("/portfolios/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ run_uuid: runUuid, num_teams: numTeams, strategy }),
    }),
  getBacktest: (matchId?: number) =>
    fetchJson<BacktestReport>(`/accuracy/backtest${matchId ? `?match_id=${matchId}` : ""}`),
  getProjectionsCsvUrl: (runUuid: string) => `${API_BASE}/reports/simulations/${runUuid}/projections.csv`,
  getSimulationPdfUrl: (runUuid: string) => `${API_BASE}/reports/simulations/${runUuid}/report.pdf`,
  getMegaGLBrief: (matchId: number) => fetchJson<MegaGLBrief>(`/mega-gl/${matchId}/brief`),
  runSimulationWithRuleset: (
    matchId: number,
    batches: number,
    rulesetId?: number,
    xiMode = "PREDICTED"
  ) =>
    fetchJson<SimulationResult>("/simulations/run", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        match_id: matchId,
        batches,
        ruleset_id: rulesetId ?? null,
        xi_mode: xiMode,
      }),
    }),
  getMLStatus: () => fetchJson<MLStatusResponse>("/ml/status"),
  trainMLEnsemble: () => fetchJson<MLStatusResponse>("/ml/train", { method: "POST" }),
  getTeams: () => fetchJson<{ id: number; code: string; name: string }[]>("/teams"),
  scheduleTodayMatch: (payload: {
    league_code: string;
    home_team_id: number;
    away_team_id: number;
    venue_id: number | null;
    home_player_ids: number[];
    away_player_ids: number[];
  }) =>
    fetchJson<{ match_id: number; external_match_id: string }>("/mega-gl/schedule-today", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  pasteMatchXI: (matchId: number, homeNames: string[], awayNames: string[]) =>
    fetchJson<{ match_id: number; confirmed_players_saved: number }>(`/mega-gl/${matchId}/paste-xi`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ home_names: homeNames, away_names: awayNames }),
    }),
  searchMatchday: (q: string) =>
    fetchJson<{
      query: string;
      detected_league: string;
      home_team: { id: number; name: string } | null;
      away_team: { id: number; name: string } | null;
      venue: { id: number; name: string } | null;
      existing_matches: { id: number; external_match_id: string; season: string; status: string }[];
      lmarena_prompt: string;
    }>(`/mega-gl/search?q=${encodeURIComponent(q)}`),
  importAIBrief: (rawText: string) =>
    fetchJson<{
      match_id: number;
      external_match_id: string;
      home_team: string;
      away_team: string;
      confirmed_players_saved: number;
    }>("/mega-gl/import-ai-brief", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ raw_text: rawText }),
    }),
};
