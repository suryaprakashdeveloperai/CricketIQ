"use client";

import { useState } from "react";

interface PlayerAvatarProps {
  name: string;
  role?: string;
  teamSide?: string;
  imageUrl?: string | null;
  size?: "sm" | "md" | "lg";
}

function getInitials(name: string): string {
  const parts = name.trim().split(/\s+/);
  if (parts.length >= 2) {
    return `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase();
  }
  return name.slice(0, 2).toUpperCase();
}

export function PlayerAvatar({
  name,
  role = "BAT",
  teamSide = "HOME",
  imageUrl,
  size = "md",
}: PlayerAvatarProps) {
  const [imgFailed, setImgFailed] = useState(false);

  const dims =
    size === "lg" ? "h-14 w-14 text-sm" : size === "sm" ? "h-8 w-8 text-[10px]" : "h-10 w-10 text-xs";
  const accent =
    teamSide === "AWAY"
      ? "border-terminal-blue/60 bg-terminal-blue/15 text-terminal-blue"
      : "border-terminal-neon/60 bg-terminal-neon/15 text-terminal-neon";

  return (
    <div className="relative inline-flex shrink-0">
      {imageUrl && !imgFailed ? (
        <img
          src={imageUrl}
          alt={name}
          onError={() => setImgFailed(true)}
          className={`${dims} rounded-full border object-cover ${
            teamSide === "AWAY" ? "border-terminal-blue/60" : "border-terminal-neon/60"
          }`}
        />
      ) : (
        <div
          className={`${dims} flex items-center justify-center rounded-full border font-mono font-bold ${accent}`}
          title={`${name} (${role})`}
        >
          {getInitials(name)}
        </div>
      )}
      <span className="absolute -bottom-1 -right-1 rounded bg-terminal-bg px-1 font-mono text-[8px] font-semibold text-slate-300 ring-1 ring-terminal-border">
        {role}
      </span>
    </div>
  );
}
