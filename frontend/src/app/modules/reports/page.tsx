"use client";

import { useEffect, useState } from "react";
import { Download, FileSpreadsheet, FileText } from "lucide-react";

import { TerminalShell } from "@/components/TerminalShell";
import { apiClient, HealthStatus, SimulationRunMeta } from "@/lib/api";

export default function ReportsPage() {
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [runs, setRuns] = useState<SimulationRunMeta[]>([]);
  const [selectedUuid, setSelectedUuid] = useState<string>("");

  useEffect(() => {
    async function init() {
      const [h, r] = await Promise.all([apiClient.getHealth(), apiClient.listSimulationRuns()]);
      setHealth(h);
      setRuns(r);
      if (r[0]) setSelectedUuid(r[0].run_uuid);
    }
    void init();
  }, []);

  return (
    <TerminalShell dbConnected={health?.database_connected} dialect={health?.database_dialect}>
      <div className="mx-auto max-w-5xl space-y-6">
        <div>
          <h1 className="font-mono text-xl font-bold tracking-wide text-white">
            PDF &amp; CSV REPORT GENERATION
          </h1>
          <p className="mt-1 text-sm text-slate-400">
            Export immutable simulation runs, player percentile projections, and portfolio sheets.
          </p>
        </div>

        {runs.length === 0 ? (
          <div className="terminal-panel rounded-lg p-12 text-center">
            <FileSpreadsheet className="mx-auto h-8 w-8 text-slate-600" />
            <p className="mt-2 font-mono text-xs text-slate-400">
              No simulation runs available to export yet. Run a Monte Carlo simulation first.
            </p>
          </div>
        ) : (
          <section className="terminal-panel space-y-5 rounded-lg p-6">
            <div>
              <label className="block font-mono text-xs text-slate-400">SELECT SIMULATION RUN</label>
              <select
                value={selectedUuid}
                onChange={(e) => setSelectedUuid(e.target.value)}
                className="mt-2 w-full rounded border border-terminal-border bg-terminal-bg px-3 py-2 font-mono text-xs text-white"
              >
                {runs.map((r) => (
                  <option key={r.run_uuid} value={r.run_uuid}>
                    {r.run_uuid} ({r.simulation_batches} sims // {r.xi_mode})
                  </option>
                ))}
              </select>
            </div>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <a
                href={apiClient.getProjectionsCsvUrl(selectedUuid)}
                target="_blank"
                rel="noreferrer"
                className="terminal-panel-glow flex items-center justify-between rounded-lg p-4 transition hover:bg-terminal-elevated"
              >
                <div className="flex items-center gap-3">
                  <FileSpreadsheet className="h-5 w-5 text-terminal-neon" />
                  <div>
                    <div className="font-mono text-sm font-bold text-white">Projections CSV</div>
                    <div className="text-xs text-slate-400">Expected, P10/P50/P90, Fail %, Quality</div>
                  </div>
                </div>
                <Download className="h-4 w-4 text-terminal-neon" />
              </a>

              <a
                href={apiClient.getSimulationPdfUrl(selectedUuid)}
                target="_blank"
                rel="noreferrer"
                className="terminal-panel flex items-center justify-between rounded-lg border-terminal-blue/40 p-4 transition hover:bg-terminal-elevated"
              >
                <div className="flex items-center gap-3">
                  <FileText className="h-5 w-5 text-terminal-blue" />
                  <div>
                    <div className="font-mono text-sm font-bold text-white">Simulation PDF Report</div>
                    <div className="text-xs text-slate-400">Match summary &amp; player table</div>
                  </div>
                </div>
                <Download className="h-4 w-4 text-terminal-blue" />
              </a>
            </div>
          </section>
        )}
      </div>
    </TerminalShell>
  );
}
