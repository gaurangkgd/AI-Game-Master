import React from "react";
import { Flame, MapPin, RotateCcw, Save, Terminal } from "lucide-react";
import { formatRoomName } from "../utils/gameFormatting";

export default function HeaderBar({
  title = "The Last Beacon",
  currentRoom,
  healthStatus = "checking",
  isLoading = false,
  showDebug = false,
  onToggleDebug,
  onNewGame,
  onOpenSaveLoad,
}) {
  const statusColors = {
    online: "bg-emerald-400 shadow-[0_0_8px_rgba(52,211,153,0.7)]",
    offline: "bg-rose-400 shadow-[0_0_8px_rgba(251,113,133,0.7)]",
    checking: "bg-amber-400 animate-pulse",
  };

  const statusLabels = {
    online: "Connected",
    offline: "Server Offline",
    checking: "Connecting...",
  };

  return (
    <header className="border-b border-slate-400/15 bg-[#06111f]/70 backdrop-blur-md">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
        {/* Brand & Current Room */}
        <div className="flex min-w-0 items-center gap-3">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-amber-500/40 bg-amber-500/10 text-amber-400">
            <Flame className="h-5 w-5 animate-beacon" aria-hidden="true" />
          </div>
          <div className="min-w-0">
            <div className="flex items-center gap-2.5">
              <h1 className="truncate font-display text-lg font-bold tracking-wide text-[#f4efe6] sm:text-xl">
                {title}
              </h1>
              <span
                className="inline-flex items-center gap-1.5 rounded-full border border-slate-700/70 bg-slate-900/70 px-2 py-0.5 text-[11px] font-medium text-slate-300"
                title={`API Status: ${statusLabels[healthStatus] || "Unknown"}`}
              >
                <span
                  className={`h-2 w-2 rounded-full ${statusColors[healthStatus] || statusColors.checking}`}
                  aria-hidden="true"
                />
                <span className="hidden sm:inline">{statusLabels[healthStatus]}</span>
              </span>
            </div>

            {currentRoom && (
              <div className="mt-0.5 flex items-center gap-1.5 text-xs text-[#7ec4c8]">
                <MapPin className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                <span className="truncate font-medium" data-testid="current-room-name">
                  {formatRoomName(currentRoom)}
                </span>
              </div>
            )}
          </div>
        </div>

        {/* Action Controls */}
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={onNewGame}
            disabled={isLoading}
            className="inline-flex min-h-[38px] items-center gap-1.5 rounded-lg border border-slate-600/70 bg-slate-800/70 px-3 py-1.5 text-xs font-medium text-slate-200 transition hover:border-amber-500/50 hover:bg-slate-800 hover:text-amber-100 focus:outline-none focus:ring-2 focus:ring-amber-500/50 disabled:cursor-not-allowed disabled:opacity-50 sm:text-sm"
          >
            <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
            <span>New Game</span>
          </button>

          <button
            type="button"
            onClick={onOpenSaveLoad}
            disabled={isLoading}
            className="inline-flex min-h-[38px] items-center gap-1.5 rounded-lg border border-slate-600/70 bg-slate-800/70 px-3 py-1.5 text-xs font-medium text-slate-200 transition hover:border-teal-400/50 hover:bg-slate-800 hover:text-teal-100 focus:outline-none focus:ring-2 focus:ring-teal-400/50 disabled:cursor-not-allowed disabled:opacity-50 sm:text-sm"
          >
            <Save className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Save / Load</span>
          </button>

          <button
            type="button"
            onClick={onToggleDebug}
            aria-expanded={showDebug}
            className={`inline-flex min-h-[38px] items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-medium transition focus:outline-none focus:ring-2 focus:ring-amber-500/50 sm:text-sm ${
              showDebug
                ? "border-amber-500/60 bg-amber-500/15 text-amber-200"
                : "border-slate-600/70 bg-slate-800/70 text-slate-300 hover:border-slate-500 hover:text-slate-100"
            }`}
          >
            <Terminal className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Debug</span>
          </button>
        </div>
      </div>
    </header>
  );
}
