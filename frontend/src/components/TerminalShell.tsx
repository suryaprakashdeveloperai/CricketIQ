"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Activity,
  BarChart3,
  CloudRain,
  Cpu,
  Database,
  FileSpreadsheet,
  FlaskConical,
  Layers,
  MapPin,
  Menu,
  Settings,
  ShieldCheck,
  Sparkles,
  Swords,
  Target,
  Terminal,
  Users,
  X,
} from "lucide-react";
import { useState } from "react";

interface NavItem {
  label: string;
  href: string;
  phase: number;
  icon: React.ComponentType<{ className?: string }>;
}

const NAV_GROUPS: { title: string; items: NavItem[] }[] = [
  {
    title: "Command",
    items: [
      { label: "Dashboard", href: "/", phase: 1, icon: Terminal },
      { label: "Mega GL Studio", href: "/modules/mega-gl", phase: 6, icon: Sparkles },
      { label: "Match Centre", href: "/modules/match-centre", phase: 2, icon: Activity },
      { label: "Historical Database", href: "/modules/historical-db", phase: 2, icon: Database },
    ],
  },
  {
    title: "Intelligence",
    items: [
      { label: "Player Intelligence", href: "/modules/player-intelligence", phase: 3, icon: Users },
      { label: "Venue Intelligence", href: "/modules/venue-intelligence", phase: 2, icon: MapPin },
      { label: "Weather Analysis", href: "/modules/weather-analysis", phase: 2, icon: CloudRain },
      { label: "Pitch Analysis", href: "/modules/pitch-analysis", phase: 2, icon: Layers },
      { label: "Head-to-Head", href: "/modules/head-to-head", phase: 2, icon: Swords },
    ],
  },
  {
    title: "Lineups",
    items: [
      { label: "Predicted Playing XI", href: "/modules/predicted-xi", phase: 3, icon: Sparkles },
      { label: "Confirmed Playing XI", href: "/modules/confirmed-xi", phase: 3, icon: ShieldCheck },
    ],
  },
  {
    title: "Simulation & Portfolio",
    items: [
      { label: "Match Simulation", href: "/modules/simulation-engine", phase: 4, icon: Cpu },
      { label: "Player Projections", href: "/modules/player-projections", phase: 4, icon: BarChart3 },
      { label: "Captain & VC Engine", href: "/modules/captain-engine", phase: 5, icon: Target },
      { label: "Multi-Team Generator", href: "/modules/team-generation", phase: 5, icon: Layers },
      { label: "Portfolio Optimiser", href: "/modules/portfolio-optimisation", phase: 5, icon: Activity },
    ],
  },
  {
    title: "Verification & Config",
    items: [
      { label: "Accuracy Laboratory", href: "/modules/accuracy-lab", phase: 6, icon: FlaskConical },
      { label: "PDF & CSV Reports", href: "/modules/reports", phase: 6, icon: FileSpreadsheet },
      { label: "User Settings", href: "/settings", phase: 1, icon: Settings },
    ],
  },
];

export function TerminalShell({
  children,
  dbConnected,
  dialect,
}: {
  children: React.ReactNode;
  dbConnected?: boolean;
  dialect?: string;
}) {
  const pathname = usePathname();
  const [mobileOpen, setMobileOpen] = useState(false);

  const sidebarContent = (
    <div className="flex h-full flex-col justify-between p-4">
      <div>
        <div className="mb-6 flex items-center justify-between border-b border-terminal-border pb-4">
          <Link href="/" className="flex items-center gap-2.5">
            <span className="flex h-8 w-8 items-center justify-center rounded border border-terminal-neon/50 bg-terminal-neon/10 text-terminal-neon shadow-neon-green">
              <Terminal className="h-4 w-4" />
            </span>
            <div>
              <div className="font-mono text-sm font-bold tracking-widest text-white">CRICKET IQ</div>
              <div className="font-mono text-[10px] uppercase tracking-wider text-terminal-blue">
                Analytics Terminal
              </div>
            </div>
          </Link>
          <button
            type="button"
            onClick={() => setMobileOpen(false)}
            className="rounded p-1 text-slate-400 hover:text-white lg:hidden"
            aria-label="Close navigation"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="space-y-5">
          {NAV_GROUPS.map((group) => (
            <div key={group.title}>
              <div className="mb-1.5 px-2 font-mono text-[10px] font-semibold uppercase tracking-widest text-slate-500">
                {group.title}
              </div>
              <div className="space-y-0.5">
                {group.items.map((item) => {
                  const Icon = item.icon;
                  const active = pathname === item.href;
                  return (
                    <Link
                      key={item.href}
                      href={item.href}
                      onClick={() => setMobileOpen(false)}
                      className={`flex items-center justify-between rounded px-2.5 py-1.5 text-xs transition-colors ${
                        active
                          ? "border border-terminal-neon/40 bg-terminal-neon/10 font-medium text-terminal-neon"
                          : "border border-transparent text-slate-400 hover:border-terminal-border hover:bg-terminal-elevated hover:text-slate-200"
                      }`}
                    >
                      <span className="flex items-center gap-2 truncate">
                        <Icon className="h-3.5 w-3.5 shrink-0" />
                        <span className="truncate">{item.label}</span>
                      </span>
                      <span
                        className={`ml-2 rounded px-1.5 py-0.5 font-mono text-[9px] ${
                          item.phase <= 6
                            ? "bg-terminal-neon/15 text-terminal-neon"
                            : "bg-slate-800 text-slate-400"
                        }`}
                      >
                        P{item.phase}
                      </span>
                    </Link>
                  );
                })}
              </div>
            </div>
          ))}
        </nav>
      </div>

      <div className="mt-6 border-t border-terminal-border pt-3 font-mono text-[10px] text-slate-500">
        <div className="flex items-center justify-between">
          <span>ENGINE</span>
          <span className="text-terminal-blue">MONTE CARLO + OR-TOOLS</span>
        </div>
        <div className="mt-1 flex items-center justify-between">
          <span>DB TARGET</span>
          <span className="text-slate-300">{dialect ? dialect.toUpperCase() : "NEON POSTGRES"}</span>
        </div>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen">
      {/* Desktop Sidebar */}
      <aside className="hidden w-64 shrink-0 border-r border-terminal-border bg-terminal-panel/95 lg:block">
        {sidebarContent}
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="w-64 border-r border-terminal-border bg-terminal-panel">{sidebarContent}</div>
          <div className="flex-1 bg-black/70" onClick={() => setMobileOpen(false)} />
        </div>
      )}

      {/* Main Content */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex h-14 items-center justify-between border-b border-terminal-border bg-terminal-panel/80 px-4 backdrop-blur md:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              className="rounded border border-terminal-border p-1.5 text-slate-300 hover:border-terminal-neon/40 lg:hidden"
              aria-label="Open navigation"
            >
              <Menu className="h-4 w-4" />
            </button>
            <span className="font-mono text-xs tracking-wider text-slate-400">
              PHASE 6 // <span className="text-terminal-neon">ALL 18 MODULES ACTIVE</span>
            </span>
          </div>

          <div className="flex items-center gap-3 font-mono text-xs">
            <div
              className={`flex items-center gap-1.5 rounded border px-2.5 py-1 ${
                dbConnected === true
                  ? "border-terminal-neon/40 bg-terminal-neon/10 text-terminal-neon"
                  : dbConnected === false
                    ? "border-terminal-danger/40 bg-terminal-danger/10 text-terminal-danger"
                    : "border-terminal-border bg-terminal-elevated text-slate-400"
              }`}
            >
              <span
                className={`h-2 w-2 rounded-full ${
                  dbConnected === true
                    ? "bg-terminal-neon"
                    : dbConnected === false
                      ? "bg-terminal-danger"
                      : "bg-slate-500"
                }`}
              />
              <span>{dbConnected === true ? "DB ONLINE" : dbConnected === false ? "DB OFFLINE" : "CHECKING"}</span>
            </div>
            <Link
              href="/settings"
              className="hidden rounded border border-terminal-border bg-terminal-elevated px-2.5 py-1 text-slate-300 hover:border-terminal-blue/50 hover:text-terminal-blue sm:inline-block"
            >
              RULESETS
            </Link>
          </div>
        </header>

        <main className="flex-1 p-4 md:p-6">{children}</main>
      </div>
    </div>
  );
}
