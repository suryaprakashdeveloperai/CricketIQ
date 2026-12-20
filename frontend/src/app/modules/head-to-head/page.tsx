"use client";

import { useEffect, useState } from "react";
import { Swords } from "lucide-react";

import { TerminalShell } from "@/components/TerminalShell";
import { apiClient, HealthStatus, TeamH2H } from "@/lib/api";

export default function HeadToHeadPage() {
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [h2h, setH2h] = useState<TeamH2H | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function init() {
      setLoading(true);
      try {
        const [h, data] = await Promise.all([apiClient.getHealth(), apiClient.getH2H()]);
        setHealth(h);
        setH2h(data);
      } finally {
        setLoading(false);
      }
    }
    void init();
  }, []);

  return (
    <TerminalShell dbConnected={health?.database_connected} dialect={health?.database_dialect}>
      <div className="mx-auto max-w-6xl space-y-6">
        <div>
          <h1 className="font-mono text-xl font-bold tracking-wide text-white">HEAD-TO-HEAD ANALYSIS</h1>
          <p className="mt-1 text-sm text-slate-400">
            Historical team win splits and batter-vs-bowler matchup ledger from raw deliveries.
          </p>
        </div>

        {loading ? (
          <div className="terminal-panel rounded-lg p-8 text-center font-mono text-xs text-slate-400">
            Computing matchups...
          </div>
        ) : !h2h || h2h.matchups.length === 0 ? (
          <div className="terminal-panel rounded-lg p-10 text-center">
            <Swords className="mx-auto h-8 w-8 text-slate-600" />
            <p className="mt-2 font-mono text-xs text-slate-400">
              No head-to-head deliveries available yet. Ingest match data in Match Centre first.
            </p>
          </div>
        ) : (
          <>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
              <div className="terminal-panel rounded-lg p-4">
                <div className="font-mono text-xs text-slate-400">{h2h.team_a}</div>
                <div className="mt-1 font-mono text-2xl font-bold text-terminal-neon">
                  {h2h.team_a_wins} WINS
                </div>
              </div>
              <div className="terminal-panel rounded-lg p-4">
                <div className="font-mono text-xs text-slate-400">MATCHES IN SAMPLE</div>
                <div className="mt-1 font-mono text-2xl font-bold text-white">{h2h.matches_played}</div>
              </div>
              <div className="terminal-panel rounded-lg p-4">
                <div className="font-mono text-xs text-slate-400">{h2h.team_b}</div>
                <div className="mt-1 font-mono text-2xl font-bold text-terminal-blue">
                  {h2h.team_b_wins} WINS
                </div>
              </div>
            </div>

            <section className="terminal-panel rounded-lg p-5">
              <h2 className="mb-4 font-mono text-sm font-semibold uppercase tracking-wider text-terminal-blue">
                Batter vs. Bowler Matchup Splits
              </h2>
              <div className="overflow-x-auto">
                <table className="w-full text-left font-mono text-xs">
                  <thead>
                    <tr className="border-b border-terminal-border text-slate-400">
                      <th className="py-2 pr-4">BATTER</th>
                      <th className="py-2 pr-4">BOWLER</th>
                      <th className="py-2 pr-4">BALLS</th>
                      <th className="py-2 pr-4">RUNS</th>
                      <th className="py-2 pr-4">DISMISSALS</th>
                      <th className="py-2 pr-4">STRIKE RATE</th>
                      <th className="py-2">DOT %</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-terminal-border/60">
                    {h2h.matchups.map((m, idx) => (
                      <tr key={`${m.batter}-${m.bowler}-${idx}`} className="hover:bg-terminal-elevated/50">
                        <td className="py-2 pr-4 font-bold text-white">{m.batter}</td>
                        <td className="py-2 pr-4 text-slate-300">{m.bowler}</td>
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
            </section>
          </>
        )}
      </div>
    </TerminalShell>
  );
}
