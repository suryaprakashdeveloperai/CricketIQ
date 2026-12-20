"use client";

import { useCallback, useEffect, useState } from "react";
import { Cpu, FlaskConical, RefreshCw } from "lucide-react";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { TerminalShell } from "@/components/TerminalShell";
import { apiClient, BacktestReport, HealthStatus, MLStatusResponse } from "@/lib/api";

export default function AccuracyLabPage() {
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [report, setReport] = useState<BacktestReport | null>(null);
  const [mlStatus, setMlStatus] = useState<MLStatusResponse | null>(null);
  const [training, setTraining] = useState(false);
  const [mlError, setMlError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [h, bt, ml] = await Promise.all([
        apiClient.getHealth(),
        apiClient.getBacktest(),
        apiClient.getMLStatus(),
      ]);
      setHealth(h);
      setReport(bt);
      setMlStatus(ml);
    } finally {
      setLoading(false);
    }
  }, []);

  const handleTrainML = async () => {
    setTraining(true);
    setMlError(null);
    try {
      const res = await apiClient.trainMLEnsemble();
      setMlStatus(res);
    } catch (err) {
      setMlError(err instanceof Error ? err.message : "ML training failed.");
    } finally {
      setTraining(false);
    }
  };

  useEffect(() => {
    void load();
  }, [load]);

  return (
    <TerminalShell dbConnected={health?.database_connected} dialect={health?.database_dialect}>
      <div className="mx-auto max-w-7xl space-y-6">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <h1 className="font-mono text-xl font-bold tracking-wide text-white">
              PREDICTION ACCURACY LABORATORY
            </h1>
            <p className="mt-1 text-sm text-slate-400">
              Chronological backtesting comparing stored pre-match predictions against actual outcomes.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => void handleTrainML()}
              disabled={training}
              className="mr-2 inline-flex items-center gap-2 rounded border border-terminal-purple/50 bg-terminal-purple/15 px-3.5 py-2 font-mono text-xs text-purple-300 hover:bg-terminal-purple/25 disabled:opacity-50"
            >
              <Cpu className={`h-3.5 w-3.5 ${training ? "animate-spin" : ""}`} />
              {training ? "TRAINING ENSEMBLE..." : "TRAIN ML ENSEMBLE"}
            </button>
            <button
              type="button"
              onClick={() => void load()}
              disabled={loading}
              className="inline-flex items-center gap-2 rounded border border-terminal-neon/40 bg-terminal-neon/10 px-3.5 py-2 font-mono text-xs text-terminal-neon hover:bg-terminal-neon/20"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
              RUN BACKTEST AUDIT
            </button>
          </div>
        </div>

        {mlError && (
          <div className="terminal-panel border-terminal-danger/50 bg-terminal-danger/10 p-3 font-mono text-xs text-red-200">
            {mlError}
          </div>
        )}

        {mlStatus?.trained && mlStatus.metrics && (
          <section className="terminal-panel-glow rounded-lg p-5">
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2 font-mono text-xs">
              <span className="font-semibold uppercase tracking-wider text-terminal-neon">
                ML Ensemble Benchmark (CatBoost + LightGBM + XGBoost + Quantiles)
              </span>
              <span className="text-slate-400">
                ROWS: {mlStatus.metrics.total_rows} (TRAIN {mlStatus.metrics.train_rows} / VAL{" "}
                {mlStatus.metrics.val_rows} / TEST {mlStatus.metrics.test_rows})
              </span>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left font-mono text-xs">
                <thead>
                  <tr className="border-b border-terminal-border text-slate-400">
                    <th className="py-2 pr-4">MODEL</th>
                    <th className="py-2 pr-4">TEST MAE</th>
                    <th className="py-2 pr-4">TEST RMSE</th>
                    <th className="py-2 pr-4">R²</th>
                    <th className="py-2">SPEARMAN</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-terminal-border/60">
                  {Object.entries(mlStatus.metrics.test_metrics).map(([name, m]) => (
                    <tr key={name}>
                      <td className="py-2 pr-4 font-bold uppercase text-white">{name}</td>
                      <td className="py-2 pr-4 text-terminal-neon">{m.mae}</td>
                      <td className="py-2 pr-4 text-slate-200">{m.rmse}</td>
                      <td className="py-2 pr-4 text-terminal-blue">{m.r2}</td>
                      <td className="py-2 text-terminal-purple">{m.spearman ?? "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        )}

        {loading ? (
          <div className="terminal-panel rounded-lg p-10 text-center font-mono text-xs text-slate-400">
            Running chronological backtest...
          </div>
        ) : !report || report.evaluated_matches === 0 ? (
          <div className="terminal-panel rounded-lg p-12 text-center">
            <FlaskConical className="mx-auto h-8 w-8 text-slate-600" />
            <p className="mt-2 font-mono text-xs text-slate-400">
              No completed matches have a stored PredictionRun yet. Run a Monte Carlo simulation on a
              completed match first to measure empirical MAE &amp; calibration.
            </p>
          </div>
        ) : (
          <>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-5">
              <div className="terminal-panel-glow rounded-lg p-4">
                <div className="font-mono text-xs text-slate-400">EVALUATED MATCHES</div>
                <div className="mt-1 font-mono text-2xl font-bold text-white">
                  {report.evaluated_matches}
                </div>
              </div>
              <div className="terminal-panel rounded-lg p-4">
                <div className="font-mono text-xs text-slate-400">MAE (FANTASY PTS)</div>
                <div className="mt-1 font-mono text-2xl font-bold text-terminal-neon">
                  {report.mae ?? "—"}
                </div>
              </div>
              <div className="terminal-panel rounded-lg p-4">
                <div className="font-mono text-xs text-slate-400">[P10, P90] CALIBRATION</div>
                <div className="mt-1 font-mono text-2xl font-bold text-terminal-blue">
                  {report.p10_p90_coverage_pct !== null ? `${report.p10_p90_coverage_pct}%` : "—"}
                </div>
              </div>
              <div className="terminal-panel rounded-lg p-4">
                <div className="font-mono text-xs text-slate-400">SPEARMAN RANK CORR</div>
                <div className="mt-1 font-mono text-2xl font-bold text-terminal-purple">
                  {report.spearman_rank_corr ?? "—"}
                </div>
              </div>
              <div className="terminal-panel rounded-lg p-4">
                <div className="font-mono text-xs text-slate-400">CAPTAIN HIT RATE</div>
                <div className="mt-1 font-mono text-2xl font-bold text-white">
                  {report.captain_hit_rate_pct !== null ? `${report.captain_hit_rate_pct}%` : "—"}
                </div>
              </div>
            </div>

            <section className="terminal-panel rounded-lg p-5">
              <h2 className="mb-4 font-mono text-sm font-semibold uppercase tracking-wider text-terminal-blue">
                Predicted vs. Actual Player Fantasy Points
              </h2>
              <div className="h-72 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={report.player_comparisons.slice(0, 15)}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                    <XAxis dataKey="player_name" stroke="#94a3b8" fontSize={10} />
                    <YAxis stroke="#94a3b8" fontSize={11} />
                    <Tooltip
                      contentStyle={{ backgroundColor: "#0e131b", borderColor: "#1e293b", color: "#e2e8f0" }}
                    />
                    <Legend />
                    <Bar dataKey="predicted_points" name="Predicted Exp" fill="#00D2FF" />
                    <Bar dataKey="actual_points" name="Actual Pts" fill="#00FF87" />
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
