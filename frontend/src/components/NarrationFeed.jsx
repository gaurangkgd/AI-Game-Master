import React, { useEffect, useRef } from "react";
import {
  AlertTriangle,
  HelpCircle,
  Skull,
  Sparkles,
  Trophy,
  WifiOff,
  RotateCcw,
} from "lucide-react";

export default function NarrationFeed({
  entries,
  isLoading,
  gameOver,
  gameWon,
  onNewGame,
}) {
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [entries.length, isLoading, gameOver]);

  return (
    <div
      className="coastal-scroll flex-1 overflow-y-auto px-4 py-5 sm:px-6"
      role="log"
      aria-live="polite"
      aria-label="Adventure Narration"
      data-testid="narration-feed"
    >
      <div className="mx-auto flex max-w-3xl flex-col gap-3.5">
        {entries.map((entry) => {
          if (entry.type === "player") {
            return (
              <div key={entry.id} className="animate-entry flex justify-end">
                <div className="max-w-[85%] rounded-2xl rounded-br-sm border border-teal-500/30 bg-teal-950/50 px-4 py-2 text-sm font-medium text-teal-100 shadow-sm">
                  <span className="mr-2 font-mono-code text-xs text-teal-400">&gt;</span>
                  {entry.text}
                </div>
              </div>
            );
          }

          if (entry.type === "clarification") {
            return (
              <div
                key={entry.id}
                className="animate-entry rounded-2xl border border-amber-500/40 bg-amber-950/30 p-4 text-amber-100 shadow-sm"
                role="status"
              >
                <div className="mb-1.5 flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-amber-300">
                  <HelpCircle className="h-4 w-4" aria-hidden="true" />
                  Clarification Needed
                </div>
                <p className="whitespace-pre-line text-sm leading-relaxed text-amber-50/95">
                  {entry.text}
                </p>
              </div>
            );
          }

          if (entry.type === "rejected") {
            return (
              <div
                key={entry.id}
                className="animate-entry rounded-2xl border border-orange-500/35 bg-orange-950/25 p-4 text-orange-100 shadow-sm"
                role="status"
              >
                <div className="mb-1.5 flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-orange-300">
                  <AlertTriangle className="h-4 w-4" aria-hidden="true" />
                  Action Blocked
                </div>
                <p className="whitespace-pre-line text-sm leading-relaxed text-orange-50/95">
                  {entry.text}
                </p>
              </div>
            );
          }

          if (entry.type === "error") {
            return (
              <div
                key={entry.id}
                className="animate-entry rounded-2xl border border-rose-500/45 bg-rose-950/35 p-4 text-rose-100 shadow-sm"
                role="alert"
              >
                <div className="mb-1.5 flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-rose-300">
                  <WifiOff className="h-4 w-4" aria-hidden="true" />
                  {entry.title || "Service Unavailable"}
                </div>
                <p className="whitespace-pre-line text-sm leading-relaxed text-rose-50/95">
                  {entry.text}
                </p>
              </div>
            );
          }

          if (entry.type === "welcome") {
            return (
              <div
                key={entry.id}
                className="animate-entry rounded-2xl border border-amber-500/30 bg-gradient-to-b from-[#112238]/90 to-[#0b1829]/90 p-5 shadow-md"
              >
                <div className="mb-2 flex items-center gap-2 text-xs font-semibold uppercase tracking-widest text-amber-400">
                  <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
                  {entry.title || "New Expedition"}
                </div>
                <p className="whitespace-pre-line text-[15px] leading-7 text-[#f4efe6]">
                  {entry.text}
                </p>
              </div>
            );
          }

          return (
            <div
              key={entry.id}
              className="animate-entry rounded-2xl border border-slate-700/50 bg-[#0d1c30]/80 p-4 shadow-sm"
            >
              <p className="whitespace-pre-line text-[15px] leading-7 text-[#efe9de]">
                {entry.text}
              </p>
            </div>
          );
        })}

        {isLoading && (
          <div className="animate-entry flex items-center gap-3 rounded-2xl border border-slate-700/40 bg-slate-900/50 px-4 py-3 text-sm text-slate-300">
            <span className="inline-flex gap-1" aria-hidden="true">
              <span className="h-2 w-2 animate-bounce rounded-full bg-amber-400 [animation-delay:-0.2s]" />
              <span className="h-2 w-2 animate-bounce rounded-full bg-amber-400 [animation-delay:-0.1s]" />
              <span className="h-2 w-2 animate-bounce rounded-full bg-amber-400" />
            </span>
            <span>The Game Master considers your action...</span>
          </div>
        )}

        {gameOver && gameWon && (
          <div
            className="animate-entry mt-2 rounded-2xl border border-amber-400/60 bg-gradient-to-br from-amber-500/20 via-amber-900/25 to-[#0b1829] p-6 text-center shadow-xl"
            data-testid="victory-banner"
          >
            <div className="mx-auto mb-3 flex h-12 w-12 items-center justify-center rounded-full border border-amber-400/50 bg-amber-500/20 text-amber-300">
              <Trophy className="h-6 w-6" aria-hidden="true" />
            </div>
            <h2 className="font-display text-xl font-bold text-amber-200">
              The Last Beacon Burns Bright!
            </h2>
            <p className="mx-auto mt-2 max-w-md text-sm leading-relaxed text-amber-100/90">
              Its golden beam pierces the coastal storm, guiding distant vessels safely past the
              shoals. You have restored Stormwatch Lighthouse.
            </p>
            <button
              type="button"
              onClick={onNewGame}
              className="mt-4 inline-flex min-h-[40px] items-center gap-2 rounded-xl bg-amber-500 px-5 py-2 text-sm font-semibold text-slate-950 transition hover:bg-amber-400 focus:outline-none focus:ring-2 focus:ring-amber-300"
            >
              <RotateCcw className="h-4 w-4" aria-hidden="true" />
              Play Again
            </button>
          </div>
        )}

        {gameOver && !gameWon && (
          <div
            className="animate-entry mt-2 rounded-2xl border border-rose-500/50 bg-gradient-to-br from-rose-950/50 via-slate-900/80 to-[#0b1829] p-6 text-center shadow-xl"
            data-testid="defeat-banner"
          >
            <div className="mx-auto mb-3 flex h-12 w-12 items-center justify-center rounded-full border border-rose-400/40 bg-rose-500/15 text-rose-300">
              <Skull className="h-6 w-6" aria-hidden="true" />
            </div>
            <h2 className="font-display text-xl font-bold text-rose-200">
              Claimed by the Storm
            </h2>
            <p className="mx-auto mt-2 max-w-md text-sm leading-relaxed text-rose-100/85">
              Your strength has given out along the windswept cliffs, and the lighthouse remains
              dark. Begin a new expedition to try again.
            </p>
            <button
              type="button"
              onClick={onNewGame}
              className="mt-4 inline-flex min-h-[40px] items-center gap-2 rounded-xl bg-rose-600 px-5 py-2 text-sm font-semibold text-white transition hover:bg-rose-500 focus:outline-none focus:ring-2 focus:ring-rose-300"
            >
              <RotateCcw className="h-4 w-4" aria-hidden="true" />
              Start New Game
            </button>
          </div>
        )}

        <div ref={bottomRef} />
      </div>
    </div>
  );
}
