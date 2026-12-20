"use client";

import { useEffect, useState } from "react";

import { TerminalShell } from "@/components/TerminalShell";
import { apiClient, HealthStatus, Venue, VenueIntelligence } from "@/lib/api";

export default function PitchAnalysisPage() {
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [venues, setVenues] = useState<Venue[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [intel, setIntel] = useState<VenueIntelligence | null>(null);

  useEffect(() => {
    async function init() {
      const [h, v] = await Promise.all([apiClient.getHealth(), apiClient.getVenues()]);
      setHealth(h);
      setVenues(v);
      if (v[0]) setSelectedId(v[0].id);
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
            <h1 className="font-mono text-xl font-bold tracking-wide text-white">PITCH ANALYSIS</h1>
            <p className="mt-1 text-sm text-slate-400">
              Empirical surface behavior derived strictly from historical deliveries (no invented metrics).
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

        {!intel ? (
          <div className="terminal-panel rounded-lg p-10 text-center font-mono text-xs text-slate-400">
            No pitch profile data yet. Ingest match data in Match Centre first.
          </div>
        ) : (
          <section className="terminal-panel rounded-lg p-5">
            <div className="mb-4 flex items-center justify-between font-mono text-xs">
              <span className="text-terminal-blue">{intel.venue.name}</span>
              <span className="text-slate-400">DATA QUALITY: {intel.data_quality}</span>
            </div>
            <table className="w-full text-left font-mono text-xs">
              <thead>
                <tr className="border-b border-terminal-border text-slate-400">
                  <th className="py-2 pr-4">PHASE</th>
                  <th className="py-2 pr-4">OVERS</th>
                  <th className="py-2 pr-4">DELIVERIES</th>
                  <th className="py-2 pr-4">RUNS</th>
                  <th className="py-2 pr-4">WICKETS</th>
                  <th className="py-2 pr-4">RUN RATE</th>
                  <th className="py-2">BOUNDARY %</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-terminal-border/60">
                {intel.phase_splits.map((p) => (
                  <tr key={p.phase}>
                    <td className="py-2.5 pr-4 font-bold text-terminal-neon">{p.phase}</td>
                    <td className="py-2.5 pr-4 text-slate-300">{p.overs_label}</td>
                    <td className="py-2.5 pr-4 text-slate-300">{p.deliveries}</td>
                    <td className="py-2.5 pr-4 text-white">{p.runs}</td>
                    <td className="py-2.5 pr-4 text-terminal-danger">{p.wickets}</td>
                    <td className="py-2.5 pr-4 text-terminal-blue">{p.run_rate}</td>
                    <td className="py-2.5 text-slate-200">{p.boundary_pct}%</td>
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
