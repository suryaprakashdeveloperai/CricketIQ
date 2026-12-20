"use client";

import { useEffect, useState } from "react";
import { ShieldCheck } from "lucide-react";

import { TerminalShell } from "@/components/TerminalShell";
import { apiClient, HealthStatus, MatchSummary, MatchXIResponse } from "@/lib/api";

export default function ConfirmedXIPage() {
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [matches, setMatches] = useState<MatchSummary[]>([]);
  const [matchId, setMatchId] = useState<number | null>(null);
  const [xi, setXi] = useState<MatchXIResponse | null>(null);

  useEffect(() => {
    async function init() {
      const [h, m] = await Promise.all([apiClient.getHealth(), apiClient.getMatches()]);
      setHealth(h);
      setMatches(m);
      if (m[0]) setMatchId(m[0].id);
    }
    void init();
  }, []);

  useEffect(() => {
    if (!matchId) return;
    void apiClient.getMatchXI(matchId).then(setXi);
  }, [matchId]);

  return (
    <TerminalShell dbConnected={health?.database_connected} dialect={health?.database_dialect}>
      <div className="mx-auto max-w-6xl space-y-6">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <h1 className="font-mono text-xl font-bold tracking-wide text-white">CONFIRMED PLAYING XI</h1>
            <p className="mt-1 text-sm text-slate-400">
              Official post-toss lineups and Impact Player designations tracked separately from predictions.
            </p>
          </div>
          {matches.length > 0 && (
            <select
              value={matchId ?? ""}
              onChange={(e) => setMatchId(Number(e.target.value))}
              className="rounded border border-terminal-border bg-terminal-panel px-3 py-2 font-mono text-xs text-white"
            >
              {matches.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.home_team} vs {m.away_team} ({m.season})
                </option>
              ))}
            </select>
          )}
        </div>

        {!xi || xi.confirmed.length === 0 ? (
          <div className="terminal-panel rounded-lg p-10 text-center">
            <ShieldCheck className="mx-auto h-8 w-8 text-slate-600" />
            <p className="mt-2 font-mono text-xs text-slate-400">
              No confirmed post-toss XI recorded for this match yet. Confirmed lineups are submitted via{" "}
              <code className="text-terminal-blue">POST /api/v1/matches/&#123;id&#125;/xi/confirm</code>.
            </p>
          </div>
        ) : (
          <section className="terminal-panel rounded-lg p-5">
            <table className="w-full text-left font-mono text-xs">
              <thead>
                <tr className="border-b border-terminal-border text-slate-400">
                  <th className="py-2 pr-4">TEAM</th>
                  <th className="py-2 pr-4">PLAYER</th>
                  <th className="py-2 pr-4">ROLE</th>
                  <th className="py-2 pr-4">BATTING ORDER</th>
                  <th className="py-2">IMPACT PLAYER</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-terminal-border/60">
                {xi.confirmed.map((row) => (
                  <tr key={row.id}>
                    <td className="py-2 pr-4 text-terminal-blue">{row.team_name}</td>
                    <td className="py-2 pr-4 font-bold text-white">{row.player_name}</td>
                    <td className="py-2 pr-4 text-slate-300">{row.primary_role}</td>
                    <td className="py-2 pr-4 text-slate-300">{row.expected_batting_order ?? "—"}</td>
                    <td className="py-2 text-terminal-neon">
                      {row.is_impact_player ? "CONFIRMED IMPACT SUB" : "STARTING XI"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
        )}
      </div>
    </TerminalShell>
  );
}
