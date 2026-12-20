"use client";

import { useEffect, useState } from "react";
import { Cpu, Play } from "lucide-react";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { TerminalShell } from "@/components/TerminalShell";
import { apiClient, HealthStatus, MatchSummary, SimulationResult } from "@/lib/api";

export default function SimulationEnginePage() {
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [matches, setMatches] = useState<MatchSummary[]>([]);
  const [matchId, setMatchId] = useState<number | null>(null);
  const [batches, setBatches] = useState(1000);
  const [xiMode, setXiMode] = useState("PREDICTED");
  const [result, setResult] = useState<SimulationResult | null>(null);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function init() {
      const [h, m, runs] = await Promise.all([
        apiClient.getHealth(),
        apiClient.getMatches(),
        apiClient.listSimulationRuns(),
      ]);
      setHealth(h);
      setMatches(m);
      if (m[0]) setMatchId(m[0].id);
      if (runs[0]) {
        const latest = await apiClient.getSimulationRun(runs[0].run_uuid);
        setResult(latest);
      }
    }
    void init();
  }, []);

  const handleRun = async () => {
    if (!matchId) return;
    setRunning(true);
    setError(null);
    try {
      const sim = await apiClient.runSimulation(matchId, batches, xiMode);
      setResult(sim);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Simulation failed.");
    } finally {
      setRunning(false);
    }
  };

  return (
    <TerminalShell dbConnected={health?.database_connected} dialect={health?.database_dialect}>
      <div className="mx-auto max-w-7xl space-y-6">
        <div className="flex flex-col justify-between gap-4 lg:flex-row lg:items-center">
          <div>
            <h1 className="font-mono text-xl font-bold tracking-wide text-white">
              MATCH SIMULATION ENGINE
            </h1>
            <p className="mt-1 text-sm text-slate-400">
              Delivery-by-delivery Monte Carlo engine producing full innings &amp; fantasy distributions.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2.5">
            {matches.length > 0 && (
              <select
                value={matchId ?? ""}
                onChange={(e) => setMatchId(Number(e.target.value))}
                className="rounded border border-terminal-border bg-terminal-panel px-3 py-2 font-mono text-xs text-white"
              >
                {matches.map((m) => (
                  <option key={m.id} value={m.id}>
                    {m.home_team} vs {m.away_team} ({m.league_code})
                  </option>
                ))}
              </select>
            )}
            <select
              value={batches}
              onChange={(e) => setBatches(Number(e.target.value))}
              className="rounded border border-terminal-border bg-terminal-panel px-3 py-2 font-mono text-xs text-white"
            >
              <option value={500}>500 sims</option>
              <option value={1000}>1,000 sims</option>
              <option value={2500}>2,500 sims</option>
              <option value={5000}>5,000 sims</option>
            </select>
            <select
              value={xiMode}
              onChange={(e) => setXiMode(e.target.value)}
              className="rounded border border-terminal-border bg-terminal-panel px-3 py-2 font-mono text-xs text-white"
            >
              <option value="PREDICTED">Predicted XI</option>
              <option value="CONFIRMED">Confirmed XI</option>
            </select>
            <button
              type="button"
              onClick={() => void handleRun()}
              disabled={!matchId || running}
              className="inline-flex items-center gap-2 rounded border border-terminal-neon/50 bg-terminal-neon/15 px-4 py-2 font-mono text-xs font-semibold text-terminal-neon hover:bg-terminal-neon/25 disabled:opacity-50"
            >
              <Play className="h-3.5 w-3.5" />
              {running ? "SIMULATING..." : "RUN MONTE CARLO"}
            </button>
          </div>
        </div>

        {error && (
          <div className="terminal-panel border-terminal-danger/50 bg-terminal-danger/10 p-3 font-mono text-xs text-red-200">
            {error}
          </div>
        )}

        {!result ? (
          <div className="terminal-panel rounded-lg p-12 text-center">
            <Cpu className="mx-auto h-8 w-8 text-slate-600" />
            <p className="mt-2 font-mono text-xs text-slate-400">
              No simulation runs yet. Select a match and click RUN MONTE CARLO.
            </p>
          </div>
        ) : (
          <>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
              <div className="terminal-panel-glow rounded-lg p-4">
                <div className="font-mono text-xs text-slate-400">{result.home_team} WIN PROB</div>
                <div className="mt-1 font-mono text-2xl font-bold text-terminal-neon">
                  {Math.round(result.home_win_probability * 100)}%
                </div>
                <div className="mt-1 font-mono text-[10px] text-slate-400">{result.batches} SIMS</div>
              </div>
              <div className="terminal-panel rounded-lg p-4">
                <div className="font-mono text-xs text-slate-400">{result.away_team} WIN PROB</div>
                <div className="mt-1 font-mono text-2xl font-bold text-terminal-blue">
                  {Math.round(result.away_win_probability * 100)}%
                </div>
              </div>
              <div className="terminal-panel rounded-lg p-4">
                <div className="font-mono text-xs text-slate-400">1ST INNINGS (P10 / P50 / P90)</div>
                <div className="mt-1 font-mono text-lg font-bold text-white">
                  {result.innings_1_summary.p10} / {result.innings_1_summary.p50} /{" "}
                  {result.innings_1_summary.p90}
                </div>
              </div>
              <div className="terminal-panel rounded-lg p-4">
                <div className="font-mono text-xs text-slate-400">2ND INNINGS (P10 / P50 / P90)</div>
                <div className="mt-1 font-mono text-lg font-bold text-white">
                  {result.innings_2_summary.p10} / {result.innings_2_summary.p50} /{" "}
                  {result.innings_2_summary.p90}
                </div>
              </div>
            </div>

            <section className="terminal-panel rounded-lg p-5">
              <div className="mb-4 flex items-center justify-between">
                <h2 className="font-mono text-sm font-semibold uppercase tracking-wider text-terminal-blue">
                  Simulated Innings Score Distribution
                </h2>
                <span className="font-mono text-[10px] text-slate-400">RUN UUID: {result.run_uuid}</span>
              </div>
              <div className="h-72 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={result.score_histogram}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                    <XAxis dataKey="bucket" stroke="#94a3b8" fontSize={11} />
                    <YAxis stroke="#94a3b8" fontSize={11} />
                    <Tooltip
                      contentStyle={{ backgroundColor: "#0e131b", borderColor: "#1e293b", color: "#e2e8f0" }}
                    />
                    <Legend />
                    <Bar dataKey="innings_1_freq" name="1st Innings" fill="#00FF87" radius={[3, 3, 0, 0]} />
                    <Bar dataKey="innings_2_freq" name="2nd Innings" fill="#00D2FF" radius={[3, 3, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </section>
          </>
        )}
      </div>
    </TerminalShell>
  );
}
