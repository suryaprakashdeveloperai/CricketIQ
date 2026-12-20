"use client";

import { useEffect, useState } from "react";
import { Layers, Sparkles } from "lucide-react";

import { TerminalShell } from "@/components/TerminalShell";
import { apiClient, HealthStatus, PortfolioResult, SimulationRunMeta } from "@/lib/api";

const STRATEGIES = [
  "BALANCED",
  "ALTERNATIVE_BALANCED",
  "HIGH_RISK_DIFFERENTIAL",
  "SCENARIO_BASED",
];

export default function TeamGenerationPage() {
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [runs, setRuns] = useState<SimulationRunMeta[]>([]);
  const [selectedUuid, setSelectedUuid] = useState<string | null>(null);
  const [numTeams, setNumTeams] = useState(10);
  const [strategy, setStrategy] = useState("BALANCED");
  const [portfolio, setPortfolio] = useState<PortfolioResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function init() {
      const [h, r] = await Promise.all([apiClient.getHealth(), apiClient.listSimulationRuns()]);
      setHealth(h);
      setRuns(r);
      if (r[0]) setSelectedUuid(r[0].run_uuid);
    }
    void init();
  }, []);

  const handleGenerate = async () => {
    if (!selectedUuid) return;
    setBusy(true);
    setError(null);
    try {
      const res = await apiClient.generatePortfolio(selectedUuid, numTeams, strategy);
      setPortfolio(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Portfolio generation failed.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <TerminalShell dbConnected={health?.database_connected} dialect={health?.database_dialect}>
      <div className="mx-auto max-w-7xl space-y-6">
        <div className="flex flex-col justify-between gap-4 lg:flex-row lg:items-center">
          <div>
            <h1 className="font-mono text-xl font-bold tracking-wide text-white">
              MULTI-TEAM GENERATION ENGINE
            </h1>
            <p className="mt-1 text-sm text-slate-400">
              Google OR-Tools CP-SAT generator producing unique, constraint-compliant Grand League teams.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2.5">
            {runs.length > 0 && (
              <select
                value={selectedUuid ?? ""}
                onChange={(e) => setSelectedUuid(e.target.value)}
                className="rounded border border-terminal-border bg-terminal-panel px-3 py-2 font-mono text-xs text-white"
              >
                {runs.map((r) => (
                  <option key={r.run_uuid} value={r.run_uuid}>
                    Run {r.run_uuid.slice(0, 8)}
                  </option>
                ))}
              </select>
            )}
            <select
              value={strategy}
              onChange={(e) => setStrategy(e.target.value)}
              className="rounded border border-terminal-border bg-terminal-panel px-3 py-2 font-mono text-xs text-white"
            >
              {STRATEGIES.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
            <input
              type="number"
              min={1}
              max={100}
              value={numTeams}
              onChange={(e) => setNumTeams(Number(e.target.value))}
              className="w-20 rounded border border-terminal-border bg-terminal-panel px-2.5 py-2 font-mono text-xs text-white"
              aria-label="Number of teams"
            />
            <button
              type="button"
              onClick={() => void handleGenerate()}
              disabled={!selectedUuid || busy}
              className="inline-flex items-center gap-2 rounded border border-terminal-neon/50 bg-terminal-neon/15 px-4 py-2 font-mono text-xs font-semibold text-terminal-neon hover:bg-terminal-neon/25 disabled:opacity-50"
            >
              <Sparkles className="h-3.5 w-3.5" />
              {busy ? "OPTIMISING..." : "GENERATE TEAMS"}
            </button>
          </div>
        </div>

        {error && (
          <div className="terminal-panel border-terminal-danger/50 bg-terminal-danger/10 p-3 font-mono text-xs text-red-200">
            {error}
          </div>
        )}

        {!portfolio ? (
          <div className="terminal-panel rounded-lg p-12 text-center">
            <Layers className="mx-auto h-8 w-8 text-slate-600" />
            <p className="mt-2 font-mono text-xs text-slate-400">
              Select a simulation run, strategy, and team count (5, 10, 20, 50, or custom) to generate teams.
            </p>
          </div>
        ) : (
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            {portfolio.teams.map((team) => (
              <div key={team.team_number} className="terminal-panel rounded-lg p-4">
                <div className="flex items-center justify-between font-mono text-xs">
                  <span className="font-bold text-terminal-neon">TEAM #{team.team_number}</span>
                  <span className="text-terminal-blue">
                    EXP {team.projected_score} // CEIL {team.ceiling_score}
                  </span>
                </div>
                <p className="mt-2 text-xs text-slate-300">{team.explanation}</p>
                <div className="mt-3 flex flex-wrap gap-1.5 font-mono text-[11px]">
                  {team.players.map((p) => (
                    <span
                      key={p.player_id}
                      className={`rounded border px-2 py-0.5 ${
                        p.is_captain
                          ? "border-terminal-neon/60 bg-terminal-neon/15 text-terminal-neon"
                          : p.is_vice_captain
                            ? "border-terminal-purple/60 bg-terminal-purple/15 text-purple-300"
                            : "border-terminal-border bg-terminal-elevated text-slate-300"
                      }`}
                    >
                      {p.player_name}
                      {p.is_captain ? " (C)" : p.is_vice_captain ? " (VC)" : ""}
                    </span>
                  ))}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </TerminalShell>
  );
}
