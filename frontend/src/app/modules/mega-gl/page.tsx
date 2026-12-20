"use client";

import { useCallback, useEffect, useState } from "react";
import { CalendarPlus, CloudRain, Copy, ExternalLink, Flame, MapPin, RefreshCw, Search, Sparkles, Swords, Trophy } from "lucide-react";

import { PlayerAvatar } from "@/components/PlayerAvatar";
import { TerminalShell } from "@/components/TerminalShell";
import {
  apiClient,
  HealthStatus,
  MatchSummary,
  MegaGLBrief,
  PortfolioResult,
  ScoringRuleset,
  SimulationResult,
  Venue,
} from "@/lib/api";

export default function MegaGLStudioPage() {
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [matches, setMatches] = useState<MatchSummary[]>([]);
  const [rulesets, setRulesets] = useState<ScoringRuleset[]>([]);
  const [teams, setTeams] = useState<{ id: number; code: string; name: string }[]>([]);
  const [venues, setVenues] = useState<Venue[]>([]);
  const [matchId, setMatchId] = useState<number | null>(null);
  const [brief, setBrief] = useState<MegaGLBrief | null>(null);
  const [sim, setSim] = useState<SimulationResult | null>(null);
  const [portfolio, setPortfolio] = useState<PortfolioResult | null>(null);
  const [numTeams, setNumTeams] = useState(1);
  const [strategy, setStrategy] = useState("SCENARIO_BASED");
  const [showScheduler, setShowScheduler] = useState(false);
  const [showPasteXI, setShowPasteXI] = useState(false);
  const [pasteHome, setPasteHome] = useState("");
  const [pasteAway, setPasteAway] = useState("");
  const [searchQuery, setSearchQuery] = useState("");
  const [searchRes, setSearchRes] = useState<Awaited<ReturnType<typeof apiClient.searchMatchday>> | null>(null);
  const [showAIBridge, setShowAIBridge] = useState(false);
  const [aiRawText, setAiRawText] = useState("");
  const [copiedPrompt, setCopiedPrompt] = useState(false);
  const [schedLeague, setSchedLeague] = useState("IPL");
  const [schedHome, setSchedHome] = useState<number>(0);
  const [schedAway, setSchedAway] = useState<number>(0);
  const [schedVenue, setSchedVenue] = useState<number>(0);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadMatches = useCallback(async (selectId?: number) => {
    const m = await apiClient.getMatches();
    setMatches(m);
    if (selectId) setMatchId(selectId);
    else if (m[0]) setMatchId((prev) => prev ?? m[0].id);
  }, []);

  useEffect(() => {
    async function init() {
      setLoading(true);
      try {
        const [h, m, r, t, v] = await Promise.all([
          apiClient.getHealth(),
          apiClient.getMatches(),
          apiClient.getRulesets(),
          apiClient.getTeams(),
          apiClient.getVenues(),
        ]);
        setHealth(h);
        setMatches(m);
        setRulesets(r);
        setTeams(t);
        setVenues(v);
        if (m[0]) setMatchId(m[0].id);
        if (t[0]) setSchedHome(t[0].id);
        if (t[1]) setSchedAway(t[1].id);
        if (v[0]) setSchedVenue(v[0].id);
      } finally {
        setLoading(false);
      }
    }
    void init();
  }, []);

  const loadBrief = useCallback(async (id: number) => {
    setError(null);
    setSim(null);
    setPortfolio(null);
    try {
      const data = await apiClient.getMegaGLBrief(id);
      setBrief(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load Mega GL brief.");
    }
  }, []);

  useEffect(() => {
    if (matchId) void loadBrief(matchId);
  }, [matchId, loadBrief]);

  const handleScheduleToday = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!schedHome || !schedAway || schedHome === schedAway) {
      setError("Please select two different teams for the upcoming match.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const created = await apiClient.scheduleTodayMatch({
        league_code: schedLeague,
        home_team_id: schedHome,
        away_team_id: schedAway,
        venue_id: schedVenue || null,
        home_player_ids: [],
        away_player_ids: [],
      });
      setShowScheduler(false);
      await loadMatches(created.match_id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to schedule upcoming match.");
    } finally {
      setBusy(false);
    }
  };

  const handlePasteXI = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!matchId) return;
    const hNames = pasteHome.split(/[\n,]+/).map((s) => s.trim()).filter(Boolean);
    const aNames = pasteAway.split(/[\n,]+/).map((s) => s.trim()).filter(Boolean);
    if (!hNames.length || !aNames.length) {
      setError("Paste player names for both Home and Away XIs.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await apiClient.pasteMatchXI(matchId, hNames, aNames);
      setShowPasteXI(false);
      await loadBrief(matchId);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save Confirmed XI.");
    } finally {
      setBusy(false);
    }
  };

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const res = await apiClient.searchMatchday(searchQuery);
      setSearchRes(res);
      setShowAIBridge(true);
      if (res.existing_matches[0]) {
        setMatchId(res.existing_matches[0].id);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Matchday search failed.");
    } finally {
      setBusy(false);
    }
  };

  const handleLaunchSearchedMatch = async () => {
    if (!searchRes?.home_team || !searchRes?.away_team) return;
    setBusy(true);
    setError(null);
    try {
      const created = await apiClient.scheduleTodayMatch({
        league_code: searchRes.detected_league,
        home_team_id: searchRes.home_team.id,
        away_team_id: searchRes.away_team.id,
        venue_id: searchRes.venue?.id ?? null,
        home_player_ids: [],
        away_player_ids: [],
      });
      setShowAIBridge(false);
      await loadMatches(created.match_id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to launch match.");
    } finally {
      setBusy(false);
    }
  };

  const handleCopyPrompt = async () => {
    if (!searchRes?.lmarena_prompt) return;
    await navigator.clipboard.writeText(searchRes.lmarena_prompt);
    setCopiedPrompt(true);
    setTimeout(() => setCopiedPrompt(false), 2000);
  };

  const handleImportAIBrief = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!aiRawText.trim()) return;
    setBusy(true);
    setError(null);
    try {
      const imported = await apiClient.importAIBrief(aiRawText);
      setShowAIBridge(false);
      setAiRawText("");
      await loadMatches(imported.match_id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to import AI JSON brief.");
    } finally {
      setBusy(false);
    }
  };

  const handleSyncWeather = async () => {
    if (!brief?.match.venue_id || !matchId) return;
    setBusy(true);
    setError(null);
    try {
      await apiClient.syncWeather(brief.match.venue_id);
      await loadBrief(matchId);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Weather sync failed.");
    } finally {
      setBusy(false);
    }
  };

  const handleSimulateAndGenerate = async () => {
    if (!matchId) return;
    setBusy(true);
    setError(null);
    try {
      const d11 = rulesets.find((r) => r.code === "DREAM11_MEGA_GL");
      const simRes = await apiClient.runSimulationWithRuleset(
        matchId,
        1000,
        d11?.id,
        brief?.xi_mode ?? "PREDICTED"
      );
      setSim(simRes);
      const portRes = await apiClient.generatePortfolio(simRes.run_uuid, numTeams, strategy);
      setPortfolio(portRes);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Simulation or portfolio generation failed.");
    } finally {
      setBusy(false);
    }
  };

  const xiAvatarMap = new Map((brief?.playing_xi ?? []).map((p) => [p.player_id, p]));

  return (
    <TerminalShell dbConnected={health?.database_connected} dialect={health?.database_dialect}>
      <div className="mx-auto max-w-7xl space-y-6">
        {/* Header & Controls */}
        <div className="flex flex-col justify-between gap-4 lg:flex-row lg:items-center">
          <div>
            <div className="flex items-center gap-2 font-mono text-xs text-terminal-neon">
              <Trophy className="h-4 w-4" />
              <span>DREAM11 MEGA GL STUDIO // ALL-IN-ONE MATCHDAY COCKPIT</span>
            </div>
            <h1 className="mt-1 font-mono text-xl font-bold tracking-wide text-white">
              MATCHDAY INTELLIGENCE &amp; MEGA TEAM GENERATOR
            </h1>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => setShowScheduler((v) => !v)}
              className="inline-flex items-center gap-1.5 rounded border border-terminal-blue/50 bg-terminal-blue/10 px-3 py-2 font-mono text-xs text-terminal-blue hover:bg-terminal-blue/20"
            >
              <CalendarPlus className="h-3.5 w-3.5" />
              UPCOMING MATCH
            </button>
            <button
              type="button"
              onClick={() => setShowPasteXI((v) => !v)}
              disabled={!matchId}
              className="inline-flex items-center gap-1.5 rounded border border-terminal-purple/50 bg-terminal-purple/10 px-3 py-2 font-mono text-xs text-purple-300 hover:bg-terminal-purple/20 disabled:opacity-50"
            >
              PASTE TOSS XI
            </button>
            {matches.length > 0 && (
              <select
                value={matchId ?? ""}
                onChange={(e) => setMatchId(Number(e.target.value))}
                className="max-w-xs rounded border border-terminal-border bg-terminal-panel px-3 py-2 font-mono text-xs text-white"
              >
                {matches.map((m) => (
                  <option key={m.id} value={m.id}>
                    [{m.status}] {m.home_team} vs {m.away_team} ({m.season})
                  </option>
                ))}
              </select>
            )}
            <select
              value={strategy}
              onChange={(e) => setStrategy(e.target.value)}
              className="rounded border border-terminal-border bg-terminal-panel px-3 py-2 font-mono text-xs text-white"
            >
              <option value="ALL_FOUR_MIX">ALL_FOUR_MIX (All 4 Strategies)</option>
              <option value="SCENARIO_BASED">SCENARIO_BASED</option>
              <option value="HIGH_RISK_DIFFERENTIAL">HIGH_RISK_DIFFERENTIAL</option>
              <option value="BALANCED">BALANCED</option>
              <option value="ALTERNATIVE_BALANCED">ALTERNATIVE_BALANCED</option>
            </select>
            <select
              value={numTeams}
              onChange={(e) => {
                const count = Number(e.target.value);
                setNumTeams(count);
                if (count >= 4) setStrategy("ALL_FOUR_MIX");
              }}
              className="rounded border border-terminal-border bg-terminal-panel px-3 py-2 font-mono text-xs text-white"
            >
              <option value={1}>1 Team (Best GL XI)</option>
              <option value={5}>5 Teams</option>
              <option value={10}>10 Teams</option>
              <option value={20}>20 Teams</option>
              <option value={50}>50 Teams</option>
            </select>
            <button
              type="button"
              onClick={() => void handleSimulateAndGenerate()}
              disabled={!matchId || busy}
              className="inline-flex items-center gap-2 rounded border border-terminal-neon/50 bg-terminal-neon/15 px-4 py-2 font-mono text-xs font-semibold text-terminal-neon hover:bg-terminal-neon/25 disabled:opacity-50"
            >
              <Sparkles className="h-3.5 w-3.5" />
              {busy ? "RUNNING..." : "SIMULATE & BUILD TEAMS"}
            </button>
          </div>
        </div>

        {/* Smart Matchday Search + LMArena Bridge */}
        <section className="terminal-panel space-y-3 rounded-lg p-4">
          <form onSubmit={handleSearch} className="flex flex-wrap items-center gap-2.5">
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search any match (e.g. India vs Sri Lanka Colombo ODI, or CSK vs RCB Chepauk)"
              className="min-w-[260px] flex-1 rounded border border-terminal-border bg-terminal-bg px-3 py-2 font-mono text-xs text-white placeholder:text-slate-500 focus:border-terminal-neon focus:outline-none"
            />
            <button
              type="submit"
              disabled={busy}
              className="inline-flex items-center gap-1.5 rounded border border-terminal-neon/40 bg-terminal-neon/10 px-3.5 py-2 font-mono text-xs text-terminal-neon hover:bg-terminal-neon/20"
            >
              <Search className="h-3.5 w-3.5" />
              SEARCH &amp; AI PROMPT
            </button>
            <button
              type="button"
              onClick={() => setShowAIBridge((v) => !v)}
              className="rounded border border-terminal-border px-3 py-2 font-mono text-xs text-slate-300 hover:border-terminal-blue"
            >
              {showAIBridge ? "HIDE LMARENA BRIDGE" : "LMARENA BRIDGE"}
            </button>
          </form>

          {searchRes && (
            <div className="flex flex-wrap items-center justify-between gap-2 rounded border border-terminal-neon/30 bg-terminal-neon/5 px-3 py-2 font-mono text-xs">
              <span className="text-slate-200">
                DETECTED:{" "}
                <strong className="text-terminal-neon">
                  {searchRes.home_team?.name ?? "TBD"} vs {searchRes.away_team?.name ?? "TBD"}
                </strong>{" "}
                ({searchRes.detected_league}
                {searchRes.venue ? ` @ ${searchRes.venue.name}` : ""})
              </span>
              <div className="flex flex-wrap items-center gap-2">
                {searchRes.home_team && searchRes.away_team && (
                  <button
                    type="button"
                    onClick={() => void handleLaunchSearchedMatch()}
                    disabled={busy}
                    className="rounded border border-terminal-neon/50 bg-terminal-neon/20 px-3 py-1 text-[11px] font-bold text-terminal-neon hover:bg-terminal-neon/30"
                  >
                    LAUNCH TODAY&apos;S {searchRes.home_team.name.toUpperCase()} vs{" "}
                    {searchRes.away_team.name.toUpperCase()}
                  </button>
                )}
              </div>
            </div>
          )}

          {showAIBridge && (
            <div className="grid grid-cols-1 gap-4 border-t border-terminal-border pt-3 lg:grid-cols-2">
              <div className="space-y-2">
                <div className="flex items-center justify-between font-mono text-xs">
                  <span className="text-terminal-blue">1. COPY PROMPT &amp; OPEN LMARENA</span>
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() => void handleCopyPrompt()}
                      disabled={!searchRes}
                      className="inline-flex items-center gap-1 rounded border border-terminal-neon/40 px-2 py-1 text-[10px] text-terminal-neon disabled:opacity-40"
                    >
                      <Copy className="h-3 w-3" />
                      {copiedPrompt ? "COPIED" : "COPY PROMPT"}
                    </button>
                    <a
                      href="https://lmarena.ai"
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 rounded border border-terminal-blue/40 px-2 py-1 text-[10px] text-terminal-blue"
                    >
                      OPEN LMARENA <ExternalLink className="h-3 w-3" />
                    </a>
                  </div>
                </div>
                <pre className="max-h-36 overflow-auto rounded border border-terminal-border bg-terminal-bg p-2.5 font-mono text-[10px] text-slate-300">
                  {searchRes?.lmarena_prompt ?? "Search a match above to generate a structured LMArena JSON prompt."}
                </pre>
              </div>

              <form onSubmit={handleImportAIBrief} className="space-y-2">
                <div className="font-mono text-xs text-terminal-neon">
                  2. PASTE LMARENA JSON REPLY TO LOAD MATCH + CONFIRMED XI
                </div>
                <textarea
                  rows={4}
                  value={aiRawText}
                  onChange={(e) => setAiRawText(e.target.value)}
                  placeholder='{"league_code":"ODI","home_team":"India","away_team":"Sri Lanka","venue":"Colombo","home_xi":[...],"away_xi":[...]}'
                  className="w-full rounded border border-terminal-border bg-terminal-bg p-2 font-mono text-[11px] text-white"
                />
                <button
                  type="submit"
                  disabled={busy || !aiRawText.trim()}
                  className="rounded border border-terminal-neon/50 bg-terminal-neon/15 px-3.5 py-1.5 font-mono text-xs font-semibold text-terminal-neon disabled:opacity-40"
                >
                  IMPORT AI BRIEF INTO NEON
                </button>
              </form>
            </div>
          )}
        </section>

        {/* Upcoming Match Scheduler Drawer */}
        {showScheduler && (
          <form
            onSubmit={handleScheduleToday}
            className="terminal-panel-glow grid grid-cols-1 gap-3 rounded-lg p-4 sm:grid-cols-5"
          >
            <select
              value={schedLeague}
              onChange={(e) => setSchedLeague(e.target.value)}
              className="rounded border border-terminal-border bg-terminal-bg px-3 py-2 font-mono text-xs text-white"
            >
              <option value="IPL">IPL</option>
              <option value="T20I">T20I</option>
              <option value="ODI">ODI</option>
              <option value="BBL">BBL</option>
              <option value="THE_HUNDRED">THE_HUNDRED</option>
            </select>
            <select
              value={schedHome}
              onChange={(e) => setSchedHome(Number(e.target.value))}
              className="rounded border border-terminal-border bg-terminal-bg px-3 py-2 font-mono text-xs text-white"
            >
              {teams.map((t) => (
                <option key={t.id} value={t.id}>
                  Home: {t.name}
                </option>
              ))}
            </select>
            <select
              value={schedAway}
              onChange={(e) => setSchedAway(Number(e.target.value))}
              className="rounded border border-terminal-border bg-terminal-bg px-3 py-2 font-mono text-xs text-white"
            >
              {teams.map((t) => (
                <option key={t.id} value={t.id}>
                  Away: {t.name}
                </option>
              ))}
            </select>
            <select
              value={schedVenue}
              onChange={(e) => setSchedVenue(Number(e.target.value))}
              className="rounded border border-terminal-border bg-terminal-bg px-3 py-2 font-mono text-xs text-white"
            >
              {venues.map((v) => (
                <option key={v.id} value={v.id}>
                  {v.name}
                </option>
              ))}
            </select>
            <button
              type="submit"
              disabled={busy}
              className="rounded border border-terminal-neon/50 bg-terminal-neon/20 px-3 py-2 font-mono text-xs font-bold text-terminal-neon"
            >
              CREATE UPCOMING MATCH
            </button>
          </form>
        )}

        {/* Paste Toss XI Drawer */}
        {showPasteXI && brief && (
          <form
            onSubmit={handlePasteXI}
            className="terminal-panel-glow grid grid-cols-1 gap-3 rounded-lg p-4 md:grid-cols-2"
          >
            <div>
              <label className="block font-mono text-xs text-terminal-neon">
                {brief.match.home_team} XI (comma or newline separated)
              </label>
              <textarea
                rows={4}
                value={pasteHome}
                onChange={(e) => setPasteHome(e.target.value)}
                placeholder="RG Sharma, V Kohli, S Gill, ..."
                className="mt-1 w-full rounded border border-terminal-border bg-terminal-bg p-2 font-mono text-xs text-white"
              />
            </div>
            <div>
              <label className="block font-mono text-xs text-terminal-blue">
                {brief.match.away_team} XI (comma or newline separated)
              </label>
              <textarea
                rows={4}
                value={pasteAway}
                onChange={(e) => setPasteAway(e.target.value)}
                placeholder="P Nissanka, K Mendis, C Asalanka, ..."
                className="mt-1 w-full rounded border border-terminal-border bg-terminal-bg p-2 font-mono text-xs text-white"
              />
            </div>
            <div className="md:col-span-2">
              <button
                type="submit"
                disabled={busy}
                className="rounded border border-terminal-neon/50 bg-terminal-neon/20 px-4 py-2 font-mono text-xs font-bold text-terminal-neon"
              >
                LOCK CONFIRMED XI
              </button>
            </div>
          </form>
        )}

        {error && (
          <div className="terminal-panel border-terminal-danger/50 bg-terminal-danger/10 p-3 font-mono text-xs text-red-200">
            {error}
          </div>
        )}

        {loading ? (
          <div className="terminal-panel rounded-lg p-12 text-center font-mono text-xs text-slate-400">
            Loading Mega GL Studio...
          </div>
        ) : !brief ? (
          <div className="terminal-panel rounded-lg p-12 text-center font-mono text-xs text-slate-400">
            No matches available. Sync 5-year Cricsheet data in Match Centre first.
          </div>
        ) : (
          <>
            {/* Match Analysis: Pitch Report, Toss Factor & Weather/Dew */}
            <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
              <section className="terminal-panel rounded-lg p-4">
                <div className="flex items-center justify-between font-mono text-xs text-terminal-blue">
                  <span className="flex items-center gap-1.5 font-semibold">
                    <MapPin className="h-4 w-4" /> PITCH REPORT
                  </span>
                  <span className="text-[10px] text-slate-400">{brief.venue_favorites.sample_matches} MATCHES</span>
                </div>
                <div className="mt-1 truncate font-mono text-xs text-slate-300">{brief.match.venue_name}</div>
                <div className="mt-3 grid grid-cols-4 gap-2 font-mono text-xs">
                  <div>
                    <div className="text-[10px] text-slate-400">1ST PAR</div>
                    <div className="font-bold text-white">{brief.venue_favorites.avg_first_innings_score ?? "—"}</div>
                  </div>
                  <div>
                    <div className="text-[10px] text-slate-400">PP RPO</div>
                    <div className="font-bold text-terminal-neon">{brief.venue_favorites.phases.powerplay?.run_rate ?? "—"}</div>
                  </div>
                  <div>
                    <div className="text-[10px] text-slate-400">MID RPO</div>
                    <div className="font-bold text-terminal-blue">{brief.venue_favorites.phases.middle?.run_rate ?? "—"}</div>
                  </div>
                  <div>
                    <div className="text-[10px] text-slate-400">DEATH RPO</div>
                    <div className="font-bold text-terminal-purple">{brief.venue_favorites.phases.death?.run_rate ?? "—"}</div>
                  </div>
                </div>
              </section>

              <section className="terminal-panel rounded-lg p-4">
                <div className="font-mono text-xs font-semibold text-terminal-purple">TOSS FACTOR (AT VENUE)</div>
                <div className="mt-1 font-mono text-xs text-slate-300">
                  {brief.match.toss_winner
                    ? `Match Toss: ${brief.match.toss_winner} (${brief.match.toss_decision})`
                    : "Match Toss: Pre-toss / Upcoming"}
                </div>
                <div className="mt-3 grid grid-cols-3 gap-2 font-mono text-xs">
                  <div>
                    <div className="text-[10px] text-slate-400">CHASE WIN %</div>
                    <div className="font-bold text-terminal-neon">
                      {brief.toss_factor.chase_win_pct !== null ? `${brief.toss_factor.chase_win_pct}%` : "—"}
                    </div>
                  </div>
                  <div>
                    <div className="text-[10px] text-slate-400">BAT 1ST WINS</div>
                    <div className="font-bold text-white">{brief.toss_factor.bat_first_wins}</div>
                  </div>
                  <div>
                    <div className="text-[10px] text-slate-400">FIELD / BAT</div>
                    <div className="font-bold text-terminal-blue">
                      {brief.toss_factor.chose_field} / {brief.toss_factor.chose_bat}
                    </div>
                  </div>
                </div>
              </section>

              <section className="terminal-panel rounded-lg p-4">
                <div className="flex items-center justify-between">
                  <span className="flex items-center gap-1.5 font-mono text-xs font-semibold text-terminal-neon">
                    <CloudRain className="h-4 w-4" /> WEATHER &amp; DEW
                  </span>
                  <button
                    type="button"
                    onClick={() => void handleSyncWeather()}
                    disabled={!brief.match.venue_id || busy}
                    className="inline-flex items-center gap-1 rounded border border-terminal-border px-2 py-0.5 font-mono text-[10px] text-slate-300 hover:border-terminal-blue"
                  >
                    <RefreshCw className="h-3 w-3" /> SYNC
                  </button>
                </div>
                <div className="mt-3 grid grid-cols-4 gap-2 font-mono text-xs">
                  <div>
                    <div className="text-[10px] text-slate-400">TEMP</div>
                    <div className="font-bold text-white">
                      {brief.weather_favorites.temperature_c !== null ? `${brief.weather_favorites.temperature_c}°C` : "—"}
                    </div>
                  </div>
                  <div>
                    <div className="text-[10px] text-slate-400">HUMID</div>
                    <div className="font-bold text-white">
                      {brief.weather_favorites.humidity_pct !== null ? `${brief.weather_favorites.humidity_pct}%` : "—"}
                    </div>
                  </div>
                  <div>
                    <div className="text-[10px] text-slate-400">DEW PT</div>
                    <div className="font-bold text-terminal-blue">
                      {brief.weather_favorites.dew_point_c !== null ? `${brief.weather_favorites.dew_point_c}°C` : "—"}
                    </div>
                  </div>
                  <div>
                    <div className="text-[10px] text-slate-400">DEW RISK</div>
                    <div className="font-bold text-terminal-neon">{brief.weather_favorites.dew_risk}</div>
                  </div>
                </div>
              </section>
            </div>

            {/* Last 10 Matches Scores at This Venue */}
            <section className="terminal-panel rounded-lg p-5">
              <h2 className="mb-3 font-mono text-xs font-semibold uppercase tracking-wider text-terminal-blue">
                Last {brief.venue_last_10.length} Matches at {brief.match.venue_name}
              </h2>
              {brief.venue_last_10.length === 0 ? (
                <p className="font-mono text-xs text-slate-400">No completed prior matches indexed at this venue yet.</p>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-left font-mono text-xs">
                    <thead>
                      <tr className="border-b border-terminal-border text-slate-400">
                        <th className="py-2 pr-3">DATE</th>
                        <th className="py-2 pr-3">FIXTURE</th>
                        <th className="py-2 pr-3">1ST INN</th>
                        <th className="py-2 pr-3">2ND INN</th>
                        <th className="py-2 pr-3">TOSS</th>
                        <th className="py-2">WINNER</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-terminal-border/60">
                      {brief.venue_last_10.map((m) => (
                        <tr key={m.match_id}>
                          <td className="py-2 pr-3 text-slate-400">{m.date}</td>
                          <td className="py-2 pr-3 font-bold text-white">{m.fixture}</td>
                          <td className="py-2 pr-3 text-terminal-neon">{m.inn1_score}</td>
                          <td className="py-2 pr-3 text-terminal-blue">{m.inn2_score}</td>
                          <td className="py-2 pr-3 text-slate-300">{m.toss}</td>
                          <td className="py-2 font-bold text-terminal-neon">{m.winner}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </section>

            {/* Past Pattern Detector */}
            {brief.past_patterns.length > 0 && (
              <section className="terminal-panel-glow rounded-lg p-5">
                <div className="mb-3 flex items-center gap-2 font-mono text-xs font-semibold uppercase tracking-wider text-terminal-neon">
                  <Flame className="h-4 w-4" />
                  Past Pattern Detector (5-Year Empirical Signals)
                </div>
                <div className="grid grid-cols-1 gap-2.5 md:grid-cols-2">
                  {brief.past_patterns.map((pat, idx) => (
                    <div key={idx} className="rounded border border-terminal-border bg-terminal-elevated/60 p-3 text-xs">
                      <span className="mr-2 rounded bg-terminal-purple/20 px-1.5 py-0.5 font-mono text-[10px] text-purple-300">
                        {pat.category}
                      </span>
                      <span className="text-slate-200">{pat.insight}</span>
                    </div>
                  ))}
                </div>
              </section>
            )}

            {/* Playing XI Venue, Opposition & Recent Splits */}
            <section className="terminal-panel rounded-lg p-5">
              <div className="mb-4 flex items-center justify-between font-mono text-xs">
                <span className="font-semibold uppercase tracking-wider text-white">
                  Playing XI Stats: Venue, Opposition &amp; Recent Form ({brief.xi_mode})
                </span>
                <span className="text-slate-400">{brief.playing_xi.length} PLAYERS</span>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-left font-mono text-xs">
                  <thead>
                    <tr className="border-b border-terminal-border text-slate-400">
                      <th className="py-2 pr-3">PLAYER</th>
                      <th className="py-2 pr-3">TEAM</th>
                      <th className="py-2 pr-3">VENUE (M / RUNS / AVG / SR / W)</th>
                      <th className="py-2 pr-3">VS OPP (M / AVG / SR / W)</th>
                      <th className="py-2">LAST 10 (AVG / SR / W)</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-terminal-border/60">
                    {brief.playing_xi.map((p) => (
                      <tr key={`${p.team_id}-${p.player_id}`} className="hover:bg-terminal-elevated/40">
                        <td className="py-2 pr-3">
                          <div className="flex items-center gap-2.5">
                            <PlayerAvatar
                              name={p.player_name}
                              role={p.primary_role}
                              teamSide={p.team_side}
                              imageUrl={p.image_url}
                              size="sm"
                            />
                            <span className="font-bold text-white">{p.player_name}</span>
                          </div>
                        </td>
                        <td className="py-2 pr-3 text-terminal-blue">{p.team_name}</td>
                        <td className="py-2 pr-3 text-terminal-neon">
                          {p.venue_stats.matches}m / {p.venue_stats.runs}r / {p.venue_stats.avg ?? "—"} /{" "}
                          {p.venue_stats.sr ?? "—"} / {p.venue_stats.wickets}w
                        </td>
                        <td className="py-2 pr-3 text-slate-200">
                          {p.opposition_stats.matches}m / {p.opposition_stats.avg ?? "—"} /{" "}
                          {p.opposition_stats.sr ?? "—"} / {p.opposition_stats.wickets}w
                        </td>
                        <td className="py-2 text-slate-300">
                          {p.recent10_stats.avg ?? "—"} / {p.recent10_stats.sr ?? "—"} /{" "}
                          {p.recent10_stats.wickets}w
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>

            {/* Playing XI-Scoped Head-to-Head */}
            <section className="terminal-panel rounded-lg p-5">
              <div className="mb-3 flex items-center gap-2 font-mono text-xs font-semibold uppercase tracking-wider text-terminal-blue">
                <Swords className="h-4 w-4" />
                Playing XI Head-to-Head Matchups (Pre-Match History)
              </div>
              {brief.xi_head_to_head.length === 0 ? (
                <p className="font-mono text-xs text-slate-400">
                  No direct historical deliveries recorded between these two XIs yet.
                </p>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-left font-mono text-xs">
                    <thead>
                      <tr className="border-b border-terminal-border text-slate-400">
                        <th className="py-2 pr-4">BATTER</th>
                        <th className="py-2 pr-4">BOWLER</th>
                        <th className="py-2 pr-4">BALLS</th>
                        <th className="py-2 pr-4">RUNS</th>
                        <th className="py-2 pr-4">OUTS</th>
                        <th className="py-2 pr-4">SR</th>
                        <th className="py-2">DOT %</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-terminal-border/60">
                      {brief.xi_head_to_head.map((m, idx) => (
                        <tr key={idx}>
                          <td className="py-2 pr-4 font-bold text-white">{m.batter_name}</td>
                          <td className="py-2 pr-4 text-slate-300">{m.bowler_name}</td>
                          <td className="py-2 pr-4 text-slate-300">{m.balls}</td>
                          <td className="py-2 pr-4 text-terminal-neon">{m.runs}</td>
                          <td className="py-2 pr-4 text-terminal-danger">{m.dismissals}</td>
                          <td className="py-2 pr-4 text-terminal-blue">{m.strike_rate}</td>
                          <td className="py-2 text-slate-300">{m.dot_pct}%</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </section>

            {/* Generated Mega GL Portfolio */}
            {sim && portfolio && (
              <section className="space-y-4">
                <div className="terminal-panel-glow flex flex-wrap items-center justify-between gap-4 rounded-lg p-4 font-mono text-xs">
                  <div>
                    <span className="text-terminal-neon">
                      GENERATED {portfolio.generated_teams} UNIQUE DREAM11 TEAMS
                    </span>{" "}
                    // {portfolio.strategy}
                  </div>
                  <div className="text-slate-300">
                    AVG EXP: {portfolio.avg_projected_score} | MAX P90 CEILING: {portfolio.max_ceiling_score} |
                    UNIQUE C: {portfolio.unique_captains}
                  </div>
                </div>

                <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                  {portfolio.teams.map((t) => (
                    <div key={t.team_number} className="terminal-panel rounded-lg p-4">
                      <div className="flex items-center justify-between font-mono text-xs">
                        <span className="font-bold text-terminal-neon">MEGA TEAM #{t.team_number}</span>
                        <span className="text-terminal-blue">
                          EXP {t.projected_score} // CEIL {t.ceiling_score}
                        </span>
                      </div>
                      <p className="mt-1.5 text-xs text-slate-300">{t.explanation}</p>
                      <div className="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-3">
                        {t.players.map((p) => {
                          const meta = xiAvatarMap.get(p.player_id);
                          return (
                            <div
                              key={p.player_id}
                              className={`flex items-center gap-2 rounded border p-1.5 font-mono text-[10px] ${
                                p.is_captain
                                  ? "border-terminal-neon/60 bg-terminal-neon/15 text-terminal-neon"
                                  : p.is_vice_captain
                                    ? "border-terminal-purple/60 bg-terminal-purple/15 text-purple-300"
                                    : "border-terminal-border bg-terminal-elevated text-slate-200"
                              }`}
                            >
                              <PlayerAvatar
                                name={p.player_name}
                                role={p.role}
                                teamSide={p.team_side}
                                imageUrl={meta?.image_url}
                                size="sm"
                              />
                              <span className="truncate">
                                {p.player_name}
                                {p.is_captain ? " (C)" : p.is_vice_captain ? " (VC)" : ""}
                              </span>
                            </div>
                          );
                        })}
                      </div>
                    </div>
                  ))}
                </div>
              </section>
            )}
          </>
        )}
      </div>
    </TerminalShell>
  );
}
