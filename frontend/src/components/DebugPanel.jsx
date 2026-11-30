import React from "react";
import { Clock, Code2, Cpu, KeyRound, X } from "lucide-react";

export default function DebugPanel({
  isOpen,
  onClose,
  sessionId,
  debugInfo,
  gameState,
}) {
  if (!isOpen) return null;

  const actionsExecuted = debugInfo?.actionsExecuted || [];
  const reasonCode = debugInfo?.reasonCode || null;
  const processingTimeMs = debugInfo?.processingTimeMs ?? null;

  return (
    <aside
      className="flex flex-col rounded-2xl border border-slate-700/70 bg-[#08121e]/95 p-4 shadow-xl backdrop-blur-md"
      aria-label="Developer Debug Panel"
      data-testid="debug-panel"
    >
      <div className="flex items-center justify-between border-b border-slate-700/60 pb-2.5">
        <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-amber-300">
          <Code2 className="h-4 w-4" aria-hidden="true" />
          Engine Debug Panel
        </div>
        <button
          type="button"
          onClick={onClose}
          aria-label="Close debug panel"
          className="rounded-md p-1 text-slate-400 transition hover:bg-slate-800 hover:text-slate-100"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      <div className="coastal-scroll mt-3 space-y-3 overflow-y-auto pr-1 text-xs">
        {/* Session ID & Timing */}
        <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-1">
          <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-2.5">
            <div className="flex items-center gap-1.5 text-[11px] font-medium text-slate-400">
              <KeyRound className="h-3 w-3 text-teal-400" aria-hidden="true" />
              Session ID
            </div>
            <div className="mt-1 break-all font-mono-code text-[11px] text-slate-200" data-testid="debug-session-id">
              {sessionId || "—"}
            </div>
          </div>

          <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-2.5">
            <div className="flex items-center gap-1.5 text-[11px] font-medium text-slate-400">
              <Clock className="h-3 w-3 text-amber-400" aria-hidden="true" />
              Processing Time / Reason
            </div>
            <div className="mt-1 flex flex-wrap items-center gap-2 font-mono-code text-[11px] text-slate-200">
              <span data-testid="debug-processing-time">
                {processingTimeMs !== null ? `${processingTimeMs} ms` : "—"}
              </span>
              {reasonCode && (
                <span className="rounded bg-slate-800 px-1.5 py-0.5 text-amber-300">
                  {reasonCode}
                </span>
              )}
            </div>
          </div>
        </div>

        {/* Parsed Actions & Execution Results */}
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-2.5">
          <div className="mb-1.5 flex items-center gap-1.5 text-[11px] font-medium text-slate-400">
            <Cpu className="h-3 w-3 text-teal-400" aria-hidden="true" />
            Parsed Actions &amp; Execution Results
          </div>
          {actionsExecuted.length === 0 ? (
            <div className="font-mono-code text-[11px] text-slate-500">No actions executed yet.</div>
          ) : (
            <pre
              className="coastal-scroll max-h-44 overflow-auto rounded-lg bg-slate-950/80 p-2 font-mono-code text-[11px] text-teal-200"
              data-testid="debug-actions-json"
            >
              {JSON.stringify(actionsExecuted, null, 2)}
            </pre>
          )}
        </div>

        {/* Current GameState */}
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-2.5">
          <div className="mb-1.5 text-[11px] font-medium text-slate-400">
            Current GameState
          </div>
          <pre
            className="coastal-scroll max-h-60 overflow-auto rounded-lg bg-slate-950/80 p-2 font-mono-code text-[11px] text-slate-300"
            data-testid="debug-state-json"
          >
            {gameState ? JSON.stringify(gameState, null, 2) : "null"}
          </pre>
        </div>
      </div>
    </aside>
  );
}
