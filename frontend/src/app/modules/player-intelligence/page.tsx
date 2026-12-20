"use client";

import { useEffect, useState } from "react";
import { Users } from "lucide-react";

import { TerminalShell } from "@/components/TerminalShell";
import { apiClient, HealthStatus, PlayerIntelligence, PlayerRecord } from "@/lib/api";

export default function PlayerIntelligencePage() {
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [players, setPlayers] = useState<PlayerRecord[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [intel, setIntel] = useState<PlayerIntelligence | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function init() {
      setLoading(true);
      try {
        const [h, p] = await Promise.all([apiClient.getHealth(), apiClient.getPlayers()]);
        setHealth(h);
        setPlayers(p);
        if (p[0]) setSelectedId(p[0].id);
      } finally {
        setLoading(false);
      }
    }
    void init();
  }, []);

  useEffect(() => {
    if (!selectedId) return;
    void apiClient.getPlayerIntelligence(selectedId).then(setIntel);
  }, [selectedId]);

  return (
    <TerminalShell dbConnected={health?.database_connected} dialect={health?.database_dialect}>
      <div className="mx-auto max-w-6xl space-y-6">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <h1 className="font-mono text-xl font-bold tracking-wide text-white">PLAYER INTELLIGENCE</h1>
            <p className="mt-1 text-sm text-slate-400">
              Temporal-safe 5-year splits, recent form, phase usage, and data quality indicators.
            </p>
          </div>
          {players.length > 0 && (
            <select
              value={selectedId ?? ""}
              onChange={(e) => setSelectedId(Number(e.target.value))}
              className="rounded border border-terminal-border bg-terminal-panel px-3 py-2 font-mono text-xs text-white"
            >
              {players.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.full_name} ({p.primary_role})
                </option>
              ))}
            </select>
          )}
        </div>

        {loading ? (
          <div className="terminal-panel rounded-lg p-8 text-center font-mono text-xs text-slate-400">
            Loading players...
          </div>
        ) : !intel ? (
          <div className="terminal-panel rounded-lg p-10 text-center">
            <Users className="mx-auto h-8 w-8 text-slate-600" />
            <p className="mt-2 font-mono text-xs text-slate-400">
              No players indexed yet. Ingest match data in Match Centre first.
            </p>
          </div>
        ) : (
          <>
            <section className="terminal-panel-glow rounded-lg p-5">
              <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
                <div>
                  <div className="font-mono text-xs text-terminal-blue">
                    STABLE ID: {intel.player.stable_player_id}
                  </div>
                  <h2 className="mt-1 font-mono text-2xl font-bold text-white">{intel.player.full_name}</h2>
                </div>
                <div className="flex flex-wrap gap-2 font-mono text-xs">
                  <span className="rounded border border-terminal-neon/40 bg-terminal-neon/10 px-2.5 py-1 text-terminal-neon">
                    QUALITY: {intel.data_quality}
                  </span>
                  <span className="rounded border border-terminal-purple/40 bg-terminal-purple/10 px-2.5 py-1 text-purple-300">
                    CONFIDENCE: {intel.confidence_level}
                  </span>
                </div>
              </div>
            </section>

            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              {[
                { title: "5-Year Historical Window", data: intel.five_year_history },
                { title: "Recent Form (Last 5)", data: intel.recent_form_5 },
              ].map((block) => (
                <div key={block.title} className="terminal-panel rounded-lg p-5">
                  <h3 className="mb-3 font-mono text-xs font-semibold uppercase tracking-wider text-terminal-blue">
                    {block.title}
                  </h3>
                  <div className="grid grid-cols-2 gap-3 font-mono text-xs">
                    <div>
                      <span className="text-slate-400">MATCHES:</span>{" "}
                      <span className="text-white">{block.data.matches}</span>
                    </div>
                    <div>
                      <span className="text-slate-400">RUNS:</span>{" "}
                      <span className="text-terminal-neon">{block.data.runs}</span>
                    </div>
                    <div>
                      <span className="text-slate-400">STRIKE RATE:</span>{" "}
                      <span className="text-white">{block.data.strike_rate ?? "—"}</span>
                    </div>
                    <div>
                      <span className="text-slate-400">WICKETS:</span>{" "}
                      <span className="text-terminal-danger">{block.data.wickets}</span>
                    </div>
                    <div>
                      <span className="text-slate-400">AVG BAT POS:</span>{" "}
                      <span className="text-white">{block.data.avg_batting_pos ?? "—"}</span>
                    </div>
                    <div>
                      <span className="text-slate-400">EXP OVERS:</span>{" "}
                      <span className="text-terminal-blue">{block.data.expected_overs}</span>
                    </div>
                  </div>
                </div>
              ))}
            </div>

            <section className="terminal-panel rounded-lg p-5">
              <h3 className="mb-3 font-mono text-xs font-semibold uppercase tracking-wider text-white">
                Bowling Phase Distribution (Balls Bowled Pre-Cutoff)
              </h3>
              <div className="grid grid-cols-3 gap-4 font-mono text-xs">
                {Object.entries(intel.bowling_phase_balls).map(([phase, balls]) => (
                  <div key={phase} className="rounded border border-terminal-border bg-terminal-elevated/60 p-3">
                    <div className="text-slate-400">{phase.toUpperCase()}</div>
                    <div className="mt-1 text-lg font-bold text-terminal-neon">{balls} balls</div>
                  </div>
                ))}
              </div>
            </section>
          </>
        )}
      </div>
    </TerminalShell>
  );
}
