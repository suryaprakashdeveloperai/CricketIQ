"use client";

import { useCallback, useEffect, useState } from "react";
import { Sparkles } from "lucide-react";

import { TerminalShell } from "@/components/TerminalShell";
import { apiClient, HealthStatus, MatchSummary, MatchXIResponse } from "@/lib/api";

export default function PredictedXIPage() {
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [matches, setMatches] = useState<MatchSummary[]>([]);
  const [matchId, setMatchId] = useState<number | null>(null);
  const [xi, setXi] = useState<MatchXIResponse | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    async function init() {
      const [h, m] = await Promise.all([apiClient.getHealth(), apiClient.getMatches()]);
      setHealth(h);
      setMatches(m);
      if (m[0]) setMatchId(m[0].id);
    }
    void init();
  }, []);

  const loadXI = useCallback(async (id: number) => {
    const res = await apiClient.getMatchXI(id);
    setXi(res);
  }, []);

  useEffect(() => {
    if (matchId) void loadXI(matchId);
  }, [matchId, loadXI]);

  const handlePredict = async () => {
    if (!matchId) return;
    setBusy(true);
    try {
      const res = await apiClient.predictMatchXI(matchId);
      setXi(res);
    } finally {
      setBusy(false);
    }
  };

  return (
    <TerminalShell dbConnected={health?.database_connected} dialect={health?.database_dialect}>
      <div className="mx-auto max-w-6xl space-y-6">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <h1 className="font-mono text-xl font-bold tracking-wide text-white">PREDICTED PLAYING XI</h1>
            <p className="mt-1 text-sm text-slate-400">
              Pre-toss selection probabilities, expected batting order, and Impact Player projections.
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
                    {m.home_team} vs {m.away_team} ({m.season})
                  </option>
                ))}
              </select>
            )}
            <button
              type="button"
              onClick={() => void handlePredict()}
              disabled={!matchId || busy}
              className="inline-flex items-center gap-2 rounded border border-terminal-neon/40 bg-terminal-neon/10 px-3.5 py-2 font-mono text-xs text-terminal-neon hover:bg-terminal-neon/20 disabled:opacity-50"
            >
              <Sparkles className="h-3.5 w-3.5" />
              {busy ? "PREDICTING..." : "GENERATE PREDICTED XI"}
            </button>
          </div>
        </div>

        {!xi || xi.predicted.length === 0 ? (
          <div className="terminal-panel rounded-lg p-10 text-center font-mono text-xs text-slate-400">
            {matches.length === 0
              ? "Ingest match data in Match Centre first."
              : "Click GENERATE PREDICTED XI to compute pre-toss player probabilities."}
          </div>
        ) : (
          <section className="terminal-panel rounded-lg p-5">
            <table className="w-full text-left font-mono text-xs">
              <thead>
                <tr className="border-b border-terminal-border text-slate-400">
                  <th className="py-2 pr-4">TEAM</th>
                  <th className="py-2 pr-4">PLAYER</th>
                  <th className="py-2 pr-4">ROLE</th>
                  <th className="py-2 pr-4">EXP ORDER</th>
                  <th className="py-2 pr-4">XI PROBABILITY</th>
                  <th className="py-2">IMPACT SUB</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-terminal-border/60">
                {xi.predicted.map((row) => (
                  <tr key={row.id} className="hover:bg-terminal-elevated/50">
                    <td className="py-2 pr-4 text-terminal-blue">{row.team_name}</td>
                    <td className="py-2 pr-4 font-bold text-white">{row.player_name}</td>
                    <td className="py-2 pr-4 text-slate-300">{row.primary_role}</td>
                    <td className="py-2 pr-4 text-slate-300">{row.expected_batting_order ?? "—"}</td>
                    <td className="py-2 pr-4 text-terminal-neon">{Math.round(row.xi_probability * 100)}%</td>
                    <td className="py-2">
                      {row.is_impact_player ? (
                        <span className="rounded bg-terminal-purple/20 px-2 py-0.5 text-[10px] text-purple-300">
                          IMPACT CANDIDATE
                        </span>
                      ) : (
                        "—"
                      )}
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
