"use client";

import { useCallback, useEffect, useState } from "react";
import { AlertTriangle, Database, RefreshCw, Server, ShieldCheck } from "lucide-react";

import { TerminalShell } from "@/components/TerminalShell";
import { apiClient, HealthStatus, League, SystemOverview } from "@/lib/api";

export default function DashboardPage() {
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [overview, setOverview] = useState<SystemOverview | null>(null);
  const [leagues, setLeagues] = useState<League[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [h, o, l] = await Promise.all([
        apiClient.getHealth(),
        apiClient.getOverview(),
        apiClient.getLeagues(),
      ]);
      setHealth(h);
      setOverview(o);
      setLeagues(l);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to connect to CRICKET IQ API.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  return (
    <TerminalShell dbConnected={health?.database_connected} dialect={health?.database_dialect}>
      <div className="mx-auto max-w-7xl space-y-6">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <h1 className="font-mono text-xl font-bold tracking-wide text-white">
              SYSTEM TELEMETRY &amp; MODULE MATRIX
            </h1>
            <p className="mt-1 text-sm text-slate-400">
              Live database health, supported league format specifications, and phase readiness.
            </p>
          </div>
          <button
            type="button"
            onClick={() => void loadData()}
            disabled={loading}
            className="inline-flex items-center gap-2 rounded border border-terminal-neon/40 bg-terminal-neon/10 px-3.5 py-2 font-mono text-xs text-terminal-neon transition hover:bg-terminal-neon/20 disabled:opacity-50"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
            REFRESH TELEMETRY
          </button>
        </div>

        {error && (
          <div className="terminal-panel flex items-start justify-between gap-4 border-terminal-danger/50 bg-terminal-danger/10 p-4 text-sm text-red-200">
            <div className="flex items-start gap-3">
              <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-terminal-danger" />
              <div>
                <div className="font-mono font-semibold text-terminal-danger">BACKEND CONNECTION ERROR</div>
                <p className="mt-1 text-xs text-slate-300">
                  {error}. Ensure the FastAPI server is running on{" "}
                  <code className="text-terminal-blue">http://localhost:8000</code>.
                </p>
              </div>
            </div>
          </div>
        )}

        {/* KPI Cards */}
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <div className="terminal-panel-glow rounded-lg p-4">
            <div className="flex items-center justify-between font-mono text-xs text-slate-400">
              <span>DATABASE ENGINE</span>
              <Database className="h-4 w-4 text-terminal-neon" />
            </div>
            <div className="mt-2 font-mono text-lg font-bold text-white">
              {loading ? "PROBING..." : health?.database_connected ? "CONNECTED" : "DISCONNECTED"}
            </div>
            <div className="mt-1 font-mono text-xs text-terminal-neon">
              {health ? `${health.database_dialect.toUpperCase()} // ${health.environment}` : "Awaiting API"}
            </div>
          </div>

          <div className="terminal-panel rounded-lg p-4">
            <div className="flex items-center justify-between font-mono text-xs text-slate-400">
              <span>SUPPORTED LEAGUES</span>
              <ShieldCheck className="h-4 w-4 text-terminal-blue" />
            </div>
            <div className="mt-2 font-mono text-2xl font-bold text-white">
              {loading ? "—" : overview?.leagues_count ?? 0}
            </div>
            <div className="mt-1 font-mono text-xs text-slate-400">T20 &amp; The Hundred configured</div>
          </div>

          <div className="terminal-panel rounded-lg p-4">
            <div className="flex items-center justify-between font-mono text-xs text-slate-400">
              <span>SCORING RULESETS</span>
              <Server className="h-4 w-4 text-terminal-purple" />
            </div>
            <div className="mt-2 font-mono text-2xl font-bold text-white">
              {loading ? "—" : overview?.rulesets_count ?? 0}
            </div>
            <div className="mt-1 font-mono text-xs text-slate-400">Versioned &amp; immutable</div>
          </div>

          <div className="terminal-panel rounded-lg p-4">
            <div className="flex items-center justify-between font-mono text-xs text-slate-400">
              <span>INGESTED DELIVERIES</span>
              <Database className="h-4 w-4 text-terminal-amber" />
            </div>
            <div className="mt-2 font-mono text-2xl font-bold text-white">
              {loading ? "—" : overview?.deliveries_count ?? 0}
            </div>
            <div className="mt-1 font-mono text-xs text-slate-400">
              {overview && overview.deliveries_count === 0
                ? "Empty — Phase 2 ingestion pending"
                : `${overview?.matches_count ?? 0} matches indexed`}
            </div>
          </div>
        </div>

        {/* Supported Leagues Format Matrix */}
        <section className="terminal-panel rounded-lg p-5">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="font-mono text-sm font-semibold uppercase tracking-wider text-terminal-blue">
              League Format Specifications
            </h2>
            <span className="font-mono text-xs text-slate-500">NO HARDCODED MATCH RESULTS</span>
          </div>

          {loading ? (
            <div className="py-8 text-center font-mono text-xs text-slate-400">Loading league formats...</div>
          ) : leagues.length === 0 ? (
            <div className="py-8 text-center font-mono text-xs text-slate-400">
              No leagues seeded yet. Run database seed script.
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left font-mono text-xs">
                <thead>
                  <tr className="border-b border-terminal-border text-slate-400">
                    <th className="py-2.5 pr-4">CODE</th>
                    <th className="py-2.5 pr-4">LEAGUE</th>
                    <th className="py-2.5 pr-4">FORMAT</th>
                    <th className="py-2.5 pr-4">INNINGS BALLS</th>
                    <th className="py-2.5 pr-4">BALLS / SET</th>
                    <th className="py-2.5 pr-4">BOWLER CAP</th>
                    <th className="py-2.5">IMPACT PLAYER</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-terminal-border/60">
                  {leagues.map((lg) => (
                    <tr key={lg.id} className="hover:bg-terminal-elevated/60">
                      <td className="py-2.5 pr-4 font-bold text-terminal-neon">{lg.code}</td>
                      <td className="py-2.5 pr-4 text-slate-200">{lg.name}</td>
                      <td className="py-2.5 pr-4 text-terminal-blue">{lg.format_type}</td>
                      <td className="py-2.5 pr-4 text-slate-300">{lg.innings_balls}</td>
                      <td className="py-2.5 pr-4 text-slate-300">{lg.balls_per_over}</td>
                      <td className="py-2.5 pr-4 text-slate-300">{lg.max_balls_per_bowler}</td>
                      <td className="py-2.5">
                        <span
                          className={`rounded px-2 py-0.5 text-[10px] ${
                            lg.supports_impact_player
                              ? "bg-terminal-purple/20 text-purple-300"
                              : "bg-slate-800 text-slate-400"
                          }`}
                        >
                          {lg.supports_impact_player ? "ENABLED" : "STANDARD"}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>

        {/* 18 Core Modules Matrix */}
        <section className="terminal-panel rounded-lg p-5">
          <h2 className="mb-4 font-mono text-sm font-semibold uppercase tracking-wider text-white">
            18-Module Platform Roadmap
          </h2>
          <div className="grid grid-cols-1 gap-3 md:grid-cols-2 lg:grid-cols-3">
            {(overview?.modules ?? []).map((mod) => (
              <div
                key={mod.id}
                className="rounded border border-terminal-border bg-terminal-elevated/50 p-3.5"
              >
                <div className="flex items-center justify-between font-mono text-xs">
                  <span className="text-slate-400">#{String(mod.id).padStart(2, "0")}</span>
                  <span
                    className={`rounded px-1.5 py-0.5 text-[10px] ${
                      mod.status === "ACTIVE"
                        ? "bg-terminal-neon/15 text-terminal-neon"
                        : "bg-slate-800 text-slate-400"
                    }`}
                  >
                    PHASE {mod.phase} // {mod.status}
                  </span>
                </div>
                <div className="mt-1.5 font-mono text-sm font-semibold text-white">{mod.name}</div>
                <p className="mt-1 text-xs text-slate-400">{mod.description}</p>
              </div>
            ))}
          </div>
        </section>
      </div>
    </TerminalShell>
  );
}
