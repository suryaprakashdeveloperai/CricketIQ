"use client";

import { useEffect, useState } from "react";
import { Target } from "lucide-react";

import { TerminalShell } from "@/components/TerminalShell";
import { apiClient, CaptainResponse, HealthStatus, SimulationRunMeta } from "@/lib/api";

export default function CaptainEnginePage() {
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [runs, setRuns] = useState<SimulationRunMeta[]>([]);
  const [selectedUuid, setSelectedUuid] = useState<string | null>(null);
  const [data, setData] = useState<CaptainResponse | null>(null);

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
    void apiClient.getCaptains(selectedUuid).then(setData);
  }, [selectedUuid]);

  return (
    <TerminalShell dbConnected={health?.database_connected} dialect={health?.database_dialect}>
      <div className="mx-auto max-w-7xl space-y-6">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <h1 className="font-mono text-xl font-bold tracking-wide text-white">
              CAPTAIN &amp; VICE-CAPTAIN ENGINE
            </h1>
            <p className="mt-1 text-sm text-slate-400">
              Scenario-based C/VC pairing evaluating expected points, P90 ceiling, and platform multipliers.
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
                  Run {r.run_uuid.slice(0, 8)} ({r.simulation_batches} sims)
                </option>
              ))}
            </select>
          )}
        </div>

        {!data ? (
          <div className="terminal-panel rounded-lg p-12 text-center">
            <Target className="mx-auto h-8 w-8 text-slate-600" />
            <p className="mt-2 font-mono text-xs text-slate-400">
              Run a Monte Carlo simulation first to evaluate Captain &amp; Vice-Captain scenarios.
            </p>
          </div>
        ) : (
          <>
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              {data.combinations.map((c) => (
                <div key={c.scenario} className="terminal-panel-glow rounded-lg p-4">
                  <div className="font-mono text-xs font-bold text-terminal-blue">{c.scenario}</div>
                  <div className="mt-2 flex items-center gap-4 font-mono text-sm">
                    <span className="text-terminal-neon">C: {c.captain_name} (2.0x)</span>
                    <span className="text-terminal-purple">VC: {c.vice_captain_name} (1.5x)</span>
                  </div>
                  <div className="mt-2 font-mono text-xs text-slate-300">
                    Multiplier Bonus: +{c.combined_expected_bonus} exp / +{c.combined_p90_bonus} P90
                  </div>
                  <p className="mt-1.5 text-xs text-slate-400">{c.rationale}</p>
                </div>
              ))}
            </div>

            <section className="terminal-panel rounded-lg p-5">
              <h2 className="mb-3 font-mono text-sm font-semibold uppercase tracking-wider text-white">
                Ranked Captain Candidates
              </h2>
              <div className="overflow-x-auto">
                <table className="w-full text-left font-mono text-xs">
                  <thead>
                    <tr className="border-b border-terminal-border text-slate-400">
                      <th className="py-2 pr-3">PLAYER</th>
                      <th className="py-2 pr-3">SIDE</th>
                      <th className="py-2 pr-3">C EXP (2x)</th>
                      <th className="py-2 pr-3">C P90 (2x)</th>
                      <th className="py-2 pr-3">HIGH-SCORE %</th>
                      <th className="py-2">GL SCORE</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-terminal-border/60">
                    {data.candidates.map((cand) => (
                      <tr key={cand.player_id}>
                        <td className="py-2 pr-3 font-bold text-white">{cand.player_name}</td>
                        <td className="py-2 pr-3 text-terminal-blue">{cand.team_side}</td>
                        <td className="py-2 pr-3 text-terminal-neon">{cand.captain_expected_pts}</td>
                        <td className="py-2 pr-3 text-terminal-purple">{cand.captain_p90_pts}</td>
                        <td className="py-2 pr-3 text-slate-300">
                          {Math.round(cand.high_score_probability * 100)}%
                        </td>
                        <td className="py-2 font-bold text-white">{cand.gl_captain_score}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          </>
        )}
      </div>
    </TerminalShell>
  );
}
