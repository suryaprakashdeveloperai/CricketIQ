"use client";

import { useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, Sliders } from "lucide-react";

import { TerminalShell } from "@/components/TerminalShell";
import { apiClient, HealthStatus, ScoringRuleset } from "@/lib/api";

export default function SettingsPage() {
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [rulesets, setRulesets] = useState<ScoringRuleset[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function load() {
      setLoading(true);
      try {
        const [h, r] = await Promise.all([apiClient.getHealth(), apiClient.getRulesets()]);
        setHealth(h);
        setRulesets(r);
        const def = r.find((item) => item.is_default) ?? r[0];
        if (def) setSelectedId(def.id);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to load rulesets.");
      } finally {
        setLoading(false);
      }
    }
    void load();
  }, []);

  const selectedRuleset = rulesets.find((r) => r.id === selectedId) ?? null;

  return (
    <TerminalShell dbConnected={health?.database_connected} dialect={health?.database_dialect}>
      <div className="mx-auto max-w-6xl space-y-6">
        <div>
          <h1 className="font-mono text-xl font-bold tracking-wide text-white">
            USER SETTINGS &amp; VERSIONED RULESETS
          </h1>
          <p className="mt-1 text-sm text-slate-400">
            Inspect immutable fantasy scoring rulesets and platform eligibility constraints.
          </p>
        </div>

        {error && (
          <div className="terminal-panel flex items-center gap-3 border-terminal-danger/50 bg-terminal-danger/10 p-4 text-xs text-red-200">
            <AlertTriangle className="h-4 w-4 text-terminal-danger" />
            <span>{error}</span>
          </div>
        )}

        <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
          <div className="terminal-panel rounded-lg p-4">
            <div className="mb-3 flex items-center gap-2 font-mono text-xs uppercase tracking-wider text-terminal-blue">
              <Sliders className="h-4 w-4" />
              Available Rulesets
            </div>
            {loading ? (
              <div className="py-6 font-mono text-xs text-slate-400">Loading rulesets...</div>
            ) : rulesets.length === 0 ? (
              <div className="py-6 font-mono text-xs text-slate-400">No rulesets found.</div>
            ) : (
              <div className="space-y-2">
                {rulesets.map((rs) => (
                  <button
                    key={rs.id}
                    type="button"
                    onClick={() => setSelectedId(rs.id)}
                    className={`w-full rounded border p-3 text-left transition ${
                      selectedId === rs.id
                        ? "border-terminal-neon/50 bg-terminal-neon/10"
                        : "border-terminal-border bg-terminal-elevated/50 hover:border-slate-600"
                    }`}
                  >
                    <div className="flex items-center justify-between font-mono text-xs">
                      <span className="font-bold text-white">
                        {rs.code} v{rs.version}
                      </span>
                      {rs.is_default && (
                        <span className="inline-flex items-center gap-1 text-[10px] text-terminal-neon">
                          <CheckCircle2 className="h-3 w-3" /> DEFAULT
                        </span>
                      )}
                    </div>
                    <div className="mt-1 text-xs text-slate-400">{rs.name}</div>
                    <div className="mt-1 font-mono text-[10px] text-terminal-blue">
                      FORMAT: {rs.format_type}
                    </div>
                  </button>
                ))}
              </div>
            )}
          </div>

          <div className="terminal-panel rounded-lg p-5 lg:col-span-2">
            <h2 className="mb-3 font-mono text-sm font-semibold uppercase tracking-wider text-white">
              Ruleset Specification (Immutable JSON)
            </h2>
            {selectedRuleset ? (
              <pre className="max-h-[480px] overflow-auto rounded border border-terminal-border bg-terminal-bg p-4 font-mono text-xs text-terminal-neon">
                {JSON.stringify(selectedRuleset.rules_json, null, 2)}
              </pre>
            ) : (
              <div className="py-12 text-center font-mono text-xs text-slate-500">
                Select a ruleset to inspect its scoring and eligibility rules.
              </div>
            )}
          </div>
        </div>
      </div>
    </TerminalShell>
  );
}
