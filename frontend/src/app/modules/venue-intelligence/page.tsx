"use client";

import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { TerminalShell } from "@/components/TerminalShell";
import { apiClient, HealthStatus, Venue, VenueIntelligence } from "@/lib/api";

export default function VenueIntelligencePage() {
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [venues, setVenues] = useState<Venue[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [intel, setIntel] = useState<VenueIntelligence | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function init() {
      setLoading(true);
      try {
        const [h, v] = await Promise.all([apiClient.getHealth(), apiClient.getVenues()]);
        setHealth(h);
        setVenues(v);
        if (v[0]) setSelectedId(v[0].id);
      } finally {
        setLoading(false);
      }
    }
    void init();
  }, []);

  useEffect(() => {
    if (!selectedId) return;
    void apiClient.getVenueIntelligence(selectedId).then(setIntel);
  }, [selectedId]);

  return (
    <TerminalShell dbConnected={health?.database_connected} dialect={health?.database_dialect}>
      <div className="mx-auto max-w-6xl space-y-6">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <h1 className="font-mono text-xl font-bold tracking-wide text-white">VENUE INTELLIGENCE</h1>
            <p className="mt-1 text-sm text-slate-400">
              Powerplay, Middle, and Death over scoring curves derived from historical deliveries.
            </p>
          </div>
          {venues.length > 0 && (
            <select
              value={selectedId ?? ""}
              onChange={(e) => setSelectedId(Number(e.target.value))}
              className="rounded border border-terminal-border bg-terminal-panel px-3 py-2 font-mono text-xs text-white"
            >
              {venues.map((v) => (
                <option key={v.id} value={v.id}>
                  {v.name}
                </option>
              ))}
            </select>
          )}
        </div>

        {loading ? (
          <div className="terminal-panel rounded-lg p-8 text-center font-mono text-xs text-slate-400">
            Loading venues...
          </div>
        ) : !intel ? (
          <div className="terminal-panel rounded-lg p-10 text-center font-mono text-xs text-slate-400">
            No venues indexed yet. Ingest match data in Match Centre first.
          </div>
        ) : (
          <>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
              <div className="terminal-panel rounded-lg p-4">
                <div className="font-mono text-xs text-slate-400">SAMPLE MATCHES</div>
                <div className="mt-1 font-mono text-2xl font-bold text-white">{intel.sample_matches}</div>
                <div className="mt-1 font-mono text-[10px] text-terminal-blue">QUALITY: {intel.data_quality}</div>
              </div>
              <div className="terminal-panel rounded-lg p-4">
                <div className="font-mono text-xs text-slate-400">AVG 1ST INNINGS</div>
                <div className="mt-1 font-mono text-2xl font-bold text-terminal-neon">
                  {intel.avg_first_innings_score ?? "—"}
                </div>
              </div>
              <div className="terminal-panel rounded-lg p-4">
                <div className="font-mono text-xs text-slate-400">CHASING WIN SHARE</div>
                <div className="mt-1 font-mono text-2xl font-bold text-terminal-purple">
                  {intel.dew_chasing_bias !== null ? `${Math.round(intel.dew_chasing_bias * 100)}%` : "—"}
                </div>
              </div>
            </div>

            <section className="terminal-panel rounded-lg p-5">
              <h2 className="mb-4 font-mono text-sm font-semibold uppercase tracking-wider text-terminal-blue">
                Phase Run Rate Profile
              </h2>
              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={intel.phase_splits}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                    <XAxis dataKey="phase" stroke="#94a3b8" fontSize={12} />
                    <YAxis stroke="#94a3b8" fontSize={12} />
                    <Tooltip
                      contentStyle={{ backgroundColor: "#0e131b", borderColor: "#1e293b", color: "#e2e8f0" }}
                    />
                    <Bar dataKey="run_rate" name="Run Rate" fill="#00FF87" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="boundary_pct" name="Boundary %" fill="#00D2FF" radius={[4, 4, 0, 0]} />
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
