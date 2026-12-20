"use client";

import { useEffect, useState } from "react";
import { Activity } from "lucide-react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { TerminalShell } from "@/components/TerminalShell";
import { apiClient, HealthStatus, PortfolioResult, SimulationRunMeta } from "@/lib/api";

export default function PortfolioOptimisationPage() {
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [portfolio, setPortfolio] = useState<PortfolioResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function init() {
      const [h, runs] = await Promise.all([apiClient.getHealth(), apiClient.listSimulationRuns()]);
      setHealth(h);
      if (runs[0]) {
        try {
          const res = await apiClient.generatePortfolio(runs[0].run_uuid, 10, "SCENARIO_BASED");
          setPortfolio(res);
        } catch (err) {
          setError(err instanceof Error ? err.message : "Could not optimize portfolio.");
        }
      }
    }
    void init();
  }, []);

  return (
    <TerminalShell dbConnected={health?.database_connected} dialect={health?.database_dialect}>
      <div className="mx-auto max-w-7xl space-y-6">
        <div>
          <h1 className="font-mono text-xl font-bold tracking-wide text-white">
            TEAM PORTFOLIO OPTIMISATION
          </h1>
          <p className="mt-1 text-sm text-slate-400">
            Exposure balance, Captain/VC diversity, and ceiling metrics across your generated portfolio.
          </p>
        </div>

        {error && (
          <div className="terminal-panel border-terminal-danger/50 bg-terminal-danger/10 p-3 font-mono text-xs text-red-200">
            {error}
          </div>
        )}

        {!portfolio ? (
          <div className="terminal-panel rounded-lg p-12 text-center">
            <Activity className="mx-auto h-8 w-8 text-slate-600" />
            <p className="mt-2 font-mono text-xs text-slate-400">
              Run a simulation with at least 11 players to inspect portfolio exposure optimisation.
            </p>
          </div>
        ) : (
          <>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-4">
              <div className="terminal-panel-glow rounded-lg p-4">
                <div className="font-mono text-xs text-slate-400">UNIQUE TEAMS</div>
                <div className="mt-1 font-mono text-2xl font-bold text-terminal-neon">
                  {portfolio.generated_teams}
                </div>
              </div>
              <div className="terminal-panel rounded-lg p-4">
                <div className="font-mono text-xs text-slate-400">UNIQUE CAPTAINS</div>
                <div className="mt-1 font-mono text-2xl font-bold text-terminal-blue">
                  {portfolio.unique_captains}
                </div>
              </div>
              <div className="terminal-panel rounded-lg p-4">
                <div className="font-mono text-xs text-slate-400">AVG PROJECTED</div>
                <div className="mt-1 font-mono text-2xl font-bold text-white">
                  {portfolio.avg_projected_score}
                </div>
              </div>
              <div className="terminal-panel rounded-lg p-4">
                <div className="font-mono text-xs text-slate-400">MAX P90 CEILING</div>
                <div className="mt-1 font-mono text-2xl font-bold text-terminal-purple">
                  {portfolio.max_ceiling_score}
                </div>
              </div>
            </div>

            <section className="terminal-panel rounded-lg p-5">
              <h2 className="mb-4 font-mono text-sm font-semibold uppercase tracking-wider text-terminal-blue">
                Player Portfolio Exposure (%)
              </h2>
              <div className="h-72 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={portfolio.player_exposure.slice(0, 14)}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                    <XAxis dataKey="player_name" stroke="#94a3b8" fontSize={10} />
                    <YAxis stroke="#94a3b8" fontSize={11} />
                    <Tooltip
                      contentStyle={{ backgroundColor: "#0e131b", borderColor: "#1e293b", color: "#e2e8f0" }}
                    />
                    <Bar dataKey="exposure_pct" name="Exposure %" fill="#00FF87" radius={[3, 3, 0, 0]} />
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
