"use client";

import { useCallback, useEffect, useState } from "react";
import { Activity, AlertTriangle, FlaskConical, RefreshCw, Upload } from "lucide-react";

import { TerminalShell } from "@/components/TerminalShell";
import { apiClient, HealthStatus, MatchSummary } from "@/lib/api";

export default function MatchCentrePage() {
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [matches, setMatches] = useState<MatchSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [syncLeague, setSyncLeague] = useState("IPL");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [h, m] = await Promise.all([apiClient.getHealth(), apiClient.getMatches()]);
      setHealth(h);
      setMatches(m);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load Match Centre.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const handleLoadDemo = async () => {
    setBusy(true);
    setMessage(null);
    setError(null);
    try {
      const res = await apiClient.loadSampleDemo();
      setMessage(`Loaded ${res.matches_processed} matches (${res.label} — demonstration data only).`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load demo dataset.");
    } finally {
      setBusy(false);
    }
  };

  const handleOnlineSync = async () => {
    setBusy(true);
    setMessage(null);
    setError(null);
    try {
      const res = await apiClient.syncCricsheetOnline(syncLeague, 5, 50);
      setMessage(
        `Synced ${res.matches_ingested} real ${res.league_code} matches (${res.deliveries_inserted} deliveries) from Cricsheet.org.`
      );
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Online Cricsheet sync failed.");
    } finally {
      setBusy(false);
    }
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setBusy(true);
    setMessage(null);
    setError(null);
    try {
      const text = await file.text();
      const json = JSON.parse(text) as Record<string, unknown>;
      const extId = file.name.replace(/\.json$/i, "");
      const res = await apiClient.ingestCricsheet(extId, json);
      setMessage(`Cricsheet '${extId}': ${res.status} (${res.deliveries_inserted} deliveries).`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Invalid Cricsheet JSON file.");
    } finally {
      setBusy(false);
      e.target.value = "";
    }
  };

  return (
    <TerminalShell dbConnected={health?.database_connected} dialect={health?.database_dialect}>
      <div className="mx-auto max-w-7xl space-y-6">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <h1 className="font-mono text-xl font-bold tracking-wide text-white">MATCH CENTRE</h1>
            <p className="mt-1 text-sm text-slate-400">
              Ingest Cricsheet JSON ball-by-ball files or inspect indexed fixtures and toss states.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2.5">
            <select
              value={syncLeague}
              onChange={(e) => setSyncLeague(e.target.value)}
              className="rounded border border-terminal-border bg-terminal-panel px-2.5 py-2 font-mono text-xs text-white"
              aria-label="League for Cricsheet sync"
            >
              <option value="IPL">IPL</option>
              <option value="T20I">T20I</option>
              <option value="BBL">BBL</option>
              <option value="PSL">PSL</option>
              <option value="SA20">SA20</option>
              <option value="THE_HUNDRED">THE_HUNDRED</option>
            </select>
            <button
              type="button"
              onClick={() => void handleOnlineSync()}
              disabled={busy}
              className="inline-flex items-center gap-2 rounded border border-terminal-neon/50 bg-terminal-neon/15 px-3 py-2 font-mono text-xs font-semibold text-terminal-neon hover:bg-terminal-neon/25 disabled:opacity-50"
            >
              {busy ? "SYNCING..." : "SYNC 5Y CRICSHEET"}
            </button>
            <label className="inline-flex cursor-pointer items-center gap-2 rounded border border-terminal-blue/50 bg-terminal-blue/10 px-3 py-2 font-mono text-xs text-terminal-blue hover:bg-terminal-blue/20">
              <Upload className="h-3.5 w-3.5" />
              INGEST CRICSHEET JSON
              <input type="file" accept=".json" onChange={handleFileUpload} className="hidden" disabled={busy} />
            </label>
            <button
              type="button"
              onClick={() => void handleLoadDemo()}
              disabled={busy}
              className="inline-flex items-center gap-2 rounded border border-terminal-purple/50 bg-terminal-purple/15 px-3 py-2 font-mono text-xs text-purple-300 hover:bg-terminal-purple/25 disabled:opacity-50"
            >
              <FlaskConical className="h-3.5 w-3.5" />
              LOAD SAMPLE IPL DEMO
            </button>
            <button
              type="button"
              onClick={() => void load()}
              disabled={loading}
              className="inline-flex items-center gap-2 rounded border border-terminal-border bg-terminal-elevated px-3 py-2 font-mono text-xs text-slate-300 hover:border-terminal-neon/40"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
            </button>
          </div>
        </div>

        {message && (
          <div className="terminal-panel border-terminal-neon/40 bg-terminal-neon/10 p-3 font-mono text-xs text-terminal-neon">
            {message}
          </div>
        )}
        {error && (
          <div className="terminal-panel flex items-center gap-2 border-terminal-danger/50 bg-terminal-danger/10 p-3 font-mono text-xs text-red-200">
            <AlertTriangle className="h-4 w-4 text-terminal-danger" />
            {error}
          </div>
        )}

        <section className="terminal-panel rounded-lg p-5">
          {loading ? (
            <div className="py-10 text-center font-mono text-xs text-slate-400">Loading matches...</div>
          ) : matches.length === 0 ? (
            <div className="py-12 text-center">
              <Activity className="mx-auto h-8 w-8 text-slate-600" />
              <p className="mt-2 font-mono text-xs text-slate-400">
                No matches ingested yet. Upload a Cricsheet JSON match file or load the labeled sample demo.
              </p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left font-mono text-xs">
                <thead>
                  <tr className="border-b border-terminal-border text-slate-400">
                    <th className="py-2.5 pr-4">MATCH ID</th>
                    <th className="py-2.5 pr-4">LEAGUE</th>
                    <th className="py-2.5 pr-4">FIXTURE</th>
                    <th className="py-2.5 pr-4">VENUE</th>
                    <th className="py-2.5 pr-4">TOSS</th>
                    <th className="py-2.5 pr-4">WINNER</th>
                    <th className="py-2.5 pr-4">BALLS</th>
                    <th className="py-2.5">SOURCE</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-terminal-border/60">
                  {matches.map((m) => (
                    <tr key={m.id} className="hover:bg-terminal-elevated/60">
                      <td className="py-2.5 pr-4 text-terminal-blue">{m.external_match_id}</td>
                      <td className="py-2.5 pr-4 font-bold text-terminal-neon">
                        {m.league_code} {m.season}
                      </td>
                      <td className="py-2.5 pr-4 text-white">
                        {m.home_team} vs {m.away_team}
                      </td>
                      <td className="py-2.5 pr-4 text-slate-300">{m.venue_name ?? "—"}</td>
                      <td className="py-2.5 pr-4 text-slate-400">
                        {m.toss_winner ? `${m.toss_winner} (${m.toss_decision})` : "—"}
                      </td>
                      <td className="py-2.5 pr-4 text-terminal-neon">{m.winner ?? "—"}</td>
                      <td className="py-2.5 pr-4 text-slate-200">{m.deliveries_count}</td>
                      <td className="py-2.5">
                        <span
                          className={`rounded px-2 py-0.5 text-[10px] ${
                            m.data_source.includes("demo")
                              ? "bg-terminal-amber/15 text-terminal-amber"
                              : "bg-terminal-neon/15 text-terminal-neon"
                          }`}
                        >
                          {m.data_source}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </div>
    </TerminalShell>
  );
}
