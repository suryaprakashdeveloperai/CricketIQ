import Link from "next/link";
import { ArrowLeft, Layers } from "lucide-react";

import { TerminalShell } from "@/components/TerminalShell";

export default async function ModulePlaceholderPage({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = await params;

  return (
    <TerminalShell>
      <div className="mx-auto max-w-4xl space-y-6">
        <Link
          href="/"
          className="inline-flex items-center gap-2 font-mono text-xs text-terminal-blue hover:underline"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          BACK TO DASHBOARD
        </Link>

        <div className="terminal-panel rounded-lg p-6">
          <div className="flex items-center gap-3">
            <span className="flex h-10 w-10 items-center justify-center rounded border border-terminal-purple/40 bg-terminal-purple/10 text-terminal-purple">
              <Layers className="h-5 w-5" />
            </span>
            <div>
              <div className="font-mono text-xs uppercase tracking-widest text-slate-400">
                MODULE ROUTE // {slug}
              </div>
              <h1 className="font-mono text-lg font-bold text-white">
                Scheduled for Upcoming Implementation Phase
              </h1>
            </div>
          </div>

          <p className="mt-4 text-sm text-slate-300">
            This module is wired into the CRICKET IQ navigation shell and will be activated in its
            dedicated implementation phase using real database-backed analytics—no mock statistics
            or hardcoded match results are displayed.
          </p>
        </div>
      </div>
    </TerminalShell>
  );
}
