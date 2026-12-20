import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "CRICKET IQ | Sports Intelligence & Simulation Terminal",
  description:
    "Advanced Cricket Intelligence, Monte Carlo Match Simulation and Grand League Portfolio Optimisation Platform",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className="dark">
      <body className="min-h-screen bg-terminal-bg text-slate-200 antialiased terminal-grid-bg">
        {children}
      </body>
    </html>
  );
}
