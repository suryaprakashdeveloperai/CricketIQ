"use client";

import { useEffect, useState } from "react";
import { BarChart3 } from "lucide-react";

import { TerminalShell } from "@/components/TerminalShell";
import { apiClient, HealthStatus, SimulationResult, SimulationRunMeta } from "@/lib/api";

export default function PlayerProjectionsPage() {
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [runs, setRuns] = useState<SimulationRunMeta[]>([]);
  const [selectedUuid, setSelectedUuid] = useState<string | null>(null);
  const [sim, setSim] = useState<SimulationResult | null>(null);

  useEffect(() => {
    async function init() {
      const [h, r] = await Promise.all([apiClient.getHealth(), apiClient.listSimulationRuns()]);
      setHealth(h);
      setRuns(r);
      if (r[0]) setSelectedUuid(r[0].run_uuid);
    }
    void init();
  }, []);

  useEffect(() => {
    if (!selectedUuid) return;
    void apiClient.getSimulationRun(selectedUuid).then(setSim);
  }, [selectedUuid]);

  return (
    <TerminalShell dbConnected={health?.database_connected} dialect={health?.database_dialect}>
      <div className="mx-auto max-w-7xl space-y-6">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <h1 className="font-mono text-xl font-bold tracking-wide text-white">
              PLAYER FANTASY PROJECTION ENGINE
            </h1>
            <p className="mt-1 text-sm text-slate-400">
              Expected, median, P10/P90 ceiling, consistency, failure risk, and data quality per player.
            </p>
          </div>
          {runs.length > 0 && (
            <select
              value={selectedUuid ?? ""}
              onChange={(e) => setSelectedUuid(e.target.value)}
              className="rounded border border-terminal-border bg-terminal-panel px-3 py-2 font-mono text-xs text-white"
            >
              {runs.map((r) => (
                <option key={r.run_uuid} value={r.run_uuid}>
                  Run {r.run_uuid.slice(0, 8)} ({r.simulation_batches} sims / {r.xi_mode})
                </option>
              ))}
            </select>
          )}
        </div>

        {!sim ? (
          <div className="terminal-panel rounded-lg p-12 text-center">
            <BarChart3 className="mx-auto h-8 w-8 text-slate-600" />
            <p className="mt-2 font-mono text-xs text-slate-400">
              No simulation runs found. Run a Monte Carlo simulation in Match Simulation Engine first.
            </p>
          </div>
        ) : (
          <section className="terminal-panel rounded-lg p-5">
            <div className="overflow-x-auto">
              <table className="w-full text-left font-mono text-xs">
                <thead>
                  <tr className="border-b border-terminal-border text-slate-400">
                    <th className="py-2 pr-3">PLAYER</th>
                    <th className="py-2 pr-3">SIDE</th>
                    <th className="py-2 pr-3">EXPECTED</th>
                    <th className="py-2 pr-3">MEDIAN</th>
                    <th className="py-2 pr-3">P10</th>
                    <th className="py-2 pr-3">P90</th>
                    <th className="py-2 pr-3">CONSISTENCY</th>
                    <th className="py-2 pr-3">FAIL (&lt;15)</th>
                    <th className="py-2 pr-3">CEILING (&ge;60)</th>
                    <th className="py-2">QUALITY</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-terminal-border/60">
                  {sim.player_projections.map((p) => (
                    <tr key={p.player_id} className="hover:bg-terminal-elevated/50">
                      <td className="py-2.5 pr-3 font-bold text-white">{p.player_name}</td>
                      <td className="py-2.5 pr-3 text-terminal-blue">{p.team_side}</td>
                      <td className="py-2.5 pr-3 font-bold text-terminal-neon">{p.expected_points}</td>
                      <td className="py-2.5 pr-3 text-slate-200">{p.median_points}</td>
                      <td className="py-2.5 pr-3 text-slate-400">{p.p10_points}</td>
                      <td className="py-2.5 pr-3 text-terminal-purple">{p.p90_points}</td>
                      <td className="py-2.5 pr-3 text-slate-200">{p.consistency}</td>
                      <td className="py-2.5 pr-3 text-terminal-danger">
                        {Math.round(p.failure_probability * 100)}%
                      </td>
                      <td className="py-2.5 pr-3 text-terminal-neon">
                        {Math.round(p.high_score_probability * 100)}%
                      </td>
                      <td className="py-2.5 text-slate-400">{p.data_quality}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        )}
      </div>
    </TerminalShell>
  );
}
