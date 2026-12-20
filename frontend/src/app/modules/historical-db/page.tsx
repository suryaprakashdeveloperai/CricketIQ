"use client";

import { useCallback, useEffect, useState } from "react";
import { Database, Search } from "lucide-react";

import { TerminalShell } from "@/components/TerminalShell";
import { apiClient, DeliveryRecord, HealthStatus } from "@/lib/api";

export default function HistoricalDbPage() {
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [deliveries, setDeliveries] = useState<DeliveryRecord[]>([]);
  const [batter, setBatter] = useState("");
  const [bowler, setBowler] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async (b?: string, bw?: string) => {
    setLoading(true);
    setError(null);
    try {
      const [h, d] = await Promise.all([
        apiClient.getHealth(),
        apiClient.getDeliveries({ batter: b, bowler: bw, limit: 100 }),
      ]);
      setHealth(h);
      setDeliveries(d);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to query historical deliveries.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    void load(batter.trim() || undefined, bowler.trim() || undefined);
  };

  return (
    <TerminalShell dbConnected={health?.database_connected} dialect={health?.database_dialect}>
      <div className="mx-auto max-w-7xl space-y-6">
        <div>
          <h1 className="font-mono text-xl font-bold tracking-wide text-white">
            HISTORICAL CRICKET DATABASE
          </h1>
          <p className="mt-1 text-sm text-slate-400">
            Raw ball-by-ball delivery ledger separated from processed features with source provenance.
          </p>
        </div>

        <form onSubmit={handleSearch} className="terminal-panel flex flex-wrap items-center gap-3 rounded-lg p-4">
          <input
            type="text"
            value={batter}
            onChange={(e) => setBatter(e.target.value)}
            placeholder="Filter batter (e.g. Kohli)"
            className="rounded border border-terminal-border bg-terminal-bg px-3 py-1.5 font-mono text-xs text-white placeholder:text-slate-500 focus:border-terminal-neon focus:outline-none"
          />
          <input
            type="text"
            value={bowler}
            onChange={(e) => setBowler(e.target.value)}
            placeholder="Filter bowler (e.g. Siraj)"
            className="rounded border border-terminal-border bg-terminal-bg px-3 py-1.5 font-mono text-xs text-white placeholder:text-slate-500 focus:border-terminal-neon focus:outline-none"
          />
          <button
            type="submit"
            className="inline-flex items-center gap-2 rounded border border-terminal-neon/40 bg-terminal-neon/10 px-3.5 py-1.5 font-mono text-xs text-terminal-neon hover:bg-terminal-neon/20"
          >
            <Search className="h-3.5 w-3.5" />
            QUERY DELIVERIES
          </button>
        </form>

        {error && (
          <div className="terminal-panel border-terminal-danger/50 bg-terminal-danger/10 p-3 font-mono text-xs text-red-200">
            {error}
          </div>
        )}

        <section className="terminal-panel rounded-lg p-5">
          {loading ? (
            <div className="py-10 text-center font-mono text-xs text-slate-400">Querying ball-by-ball table...</div>
          ) : deliveries.length === 0 ? (
            <div className="py-12 text-center">
              <Database className="mx-auto h-8 w-8 text-slate-600" />
              <p className="mt-2 font-mono text-xs text-slate-400">
                No deliveries match this filter. Ingest match data in Match Centre first.
              </p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left font-mono text-xs">
                <thead>
                  <tr className="border-b border-terminal-border text-slate-400">
                    <th className="py-2 pr-3">MATCH</th>
                    <th className="py-2 pr-3">INN</th>
                    <th className="py-2 pr-3">OVER.BALL</th>
                    <th className="py-2 pr-3">BATTER</th>
                    <th className="py-2 pr-3">BOWLER</th>
                    <th className="py-2 pr-3">RUNS</th>
                    <th className="py-2 pr-3">WICKET</th>
                    <th className="py-2">SOURCE</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-terminal-border/60">
                  {deliveries.map((d) => (
                    <tr key={d.id} className="hover:bg-terminal-elevated/50">
                      <td className="py-2 pr-3 text-terminal-blue">{d.external_match_id}</td>
                      <td className="py-2 pr-3 text-slate-300">{d.innings}</td>
                      <td className="py-2 pr-3 text-slate-200">
                        {d.over_number}.{d.ball_number}
                      </td>
                      <td className="py-2 pr-3 text-white">{d.batter}</td>
                      <td className="py-2 pr-3 text-slate-300">{d.bowler}</td>
                      <td className="py-2 pr-3 text-terminal-neon">
                        {d.runs_off_bat}
                        {d.extras > 0 ? `+${d.extras}${d.extra_type ? `(${d.extra_type})` : ""}` : ""}
                      </td>
                      <td className="py-2 pr-3 text-terminal-danger">{d.wicket_kind ?? "—"}</td>
                      <td className="py-2 text-slate-400">{d.data_source}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </div>
    </TerminalShell>
  );
}
