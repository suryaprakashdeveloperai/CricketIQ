"use client";

import { useCallback, useEffect, useState } from "react";
import { CloudRain, RefreshCw } from "lucide-react";
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { TerminalShell } from "@/components/TerminalShell";
import { apiClient, HealthStatus, Venue, WeatherAnalysis } from "@/lib/api";

export default function WeatherAnalysisPage() {
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [venues, setVenues] = useState<Venue[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [weather, setWeather] = useState<WeatherAnalysis | null>(null);
  const [syncing, setSyncing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function init() {
      const [h, v] = await Promise.all([apiClient.getHealth(), apiClient.getVenues()]);
      setHealth(h);
      setVenues(v);
      if (v[0]) setSelectedId(v[0].id);
    }
    void init();
  }, []);

  const loadWeather = useCallback(async (vid: number) => {
    setError(null);
    try {
      const data = await apiClient.getWeather(vid);
      setWeather(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load weather.");
    }
  }, []);

  useEffect(() => {
    if (selectedId) void loadWeather(selectedId);
  }, [selectedId, loadWeather]);

  const handleSync = async () => {
    if (!selectedId) return;
    setSyncing(true);
    setError(null);
    try {
      await apiClient.syncWeather(selectedId);
      await loadWeather(selectedId);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Open-Meteo sync failed.");
    } finally {
      setSyncing(false);
    }
  };

  const chartData = (weather?.observations ?? []).map((o) => ({
    hour: new Date(o.observed_at_utc).toISOString().slice(11, 16),
    temp: o.temperature_c,
    dew: o.dew_point_c,
    humidity: o.humidity_pct,
  }));

  return (
    <TerminalShell dbConnected={health?.database_connected} dialect={health?.database_dialect}>
      <div className="mx-auto max-w-6xl space-y-6">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <h1 className="font-mono text-xl font-bold tracking-wide text-white">WEATHER ANALYSIS</h1>
            <p className="mt-1 text-sm text-slate-400">
              Open-Meteo hourly temperature, humidity, and dew point tracking for chasing/swing bias.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2.5">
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
            <button
              type="button"
              onClick={() => void handleSync()}
              disabled={!selectedId || syncing}
              className="inline-flex items-center gap-2 rounded border border-terminal-neon/40 bg-terminal-neon/10 px-3.5 py-2 font-mono text-xs text-terminal-neon hover:bg-terminal-neon/20 disabled:opacity-50"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${syncing ? "animate-spin" : ""}`} />
              SYNC OPEN-METEO
            </button>
          </div>
        </div>

        {error && (
          <div className="terminal-panel border-terminal-danger/50 bg-terminal-danger/10 p-3 font-mono text-xs text-red-200">
            {error}
          </div>
        )}

        {!weather ? (
          <div className="terminal-panel rounded-lg p-10 text-center font-mono text-xs text-slate-400">
            Select a venue (after ingesting matches) to sync Open-Meteo weather.
          </div>
        ) : (
          <>
            <div className="terminal-panel flex items-center justify-between rounded-lg p-4 font-mono text-xs">
              <div className="flex items-center gap-2 text-terminal-blue">
                <CloudRain className="h-4 w-4" />
                <span>{weather.venue.name}</span>
              </div>
              <div className="text-terminal-neon">DEW RISK: {weather.dew_risk}</div>
            </div>

            {chartData.length === 0 ? (
              <div className="terminal-panel rounded-lg p-10 text-center font-mono text-xs text-slate-400">
                No weather observations stored yet. Click SYNC OPEN-METEO to fetch live forecast data.
              </div>
            ) : (
              <section className="terminal-panel rounded-lg p-5">
                <h2 className="mb-4 font-mono text-sm font-semibold uppercase tracking-wider text-terminal-blue">
                  24-Hour Temperature &amp; Dew Point (°C)
                </h2>
                <div className="h-64 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={chartData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                      <XAxis dataKey="hour" stroke="#94a3b8" fontSize={11} />
                      <YAxis stroke="#94a3b8" fontSize={11} />
                      <Tooltip
                        contentStyle={{ backgroundColor: "#0e131b", borderColor: "#1e293b", color: "#e2e8f0" }}
                      />
                      <Line type="monotone" dataKey="temp" name="Temp °C" stroke="#00FF87" strokeWidth={2} />
                      <Line type="monotone" dataKey="dew" name="Dew Point °C" stroke="#00D2FF" strokeWidth={2} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </section>
            )}
          </>
        )}
      </div>
    </TerminalShell>
  );
}
