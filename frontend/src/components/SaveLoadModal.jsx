import React, { useEffect, useState } from "react";
import { Check, Copy, FolderOpen, Save, Trash2, X } from "lucide-react";
import { formatRoomName } from "../utils/gameFormatting";

export default function SaveLoadModal({
  isOpen,
  onClose,
  currentSessionId,
  currentRoom,
  savedSlots,
  onSaveToSlot,
  onDeleteSlot,
  onLoadSession,
  isLoading,
  loadError = null,
}) {
  const [manualId, setManualId] = useState("");
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    if (!isOpen) return;
    const handleKey = (e) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", handleKey);
    return () => window.removeEventListener("keydown", handleKey);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  const handleCopyId = async () => {
    if (!currentSessionId) return;
    try {
      await navigator.clipboard.writeText(currentSessionId);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      // Clipboard API may be unavailable in some contexts
    }
  };

  const handleManualLoad = (e) => {
    e.preventDefault();
    const trimmed = manualId.trim();
    if (!trimmed || isLoading) return;
    onLoadSession(trimmed);
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/75 p-4 backdrop-blur-sm"
      role="dialog"
      aria-modal="true"
      aria-labelledby="save-load-title"
    >
      <div className="w-full max-w-lg rounded-2xl border border-slate-700/80 bg-[#0b1829] p-5 shadow-2xl">
        <div className="flex items-center justify-between border-b border-slate-700/60 pb-3">
          <h2
            id="save-load-title"
            className="font-display text-lg font-bold text-[#f4efe6]"
          >
            Save &amp; Load Session
          </h2>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close modal"
            className="rounded-lg p-1.5 text-slate-400 transition hover:bg-slate-800 hover:text-slate-100 focus:outline-none focus:ring-2 focus:ring-amber-500/50"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Save Current Session */}
        <div className="mt-4 rounded-xl border border-slate-700/60 bg-slate-900/60 p-4">
          <div className="text-xs font-semibold uppercase tracking-wider text-amber-300">
            Current Session
          </div>
          {currentSessionId ? (
            <>
              <div className="mt-2 flex items-center justify-between gap-2 rounded-lg border border-slate-700 bg-slate-950/70 px-3 py-2">
                <code className="truncate font-mono-code text-xs text-slate-200">
                  {currentSessionId}
                </code>
                <button
                  type="button"
                  onClick={handleCopyId}
                  className="inline-flex shrink-0 items-center gap-1 rounded-md border border-slate-700 bg-slate-800 px-2 py-1 text-xs text-slate-200 hover:border-amber-500/50"
                >
                  {copied ? (
                    <>
                      <Check className="h-3.5 w-3.5 text-emerald-400" />
                      Copied
                    </>
                  ) : (
                    <>
                      <Copy className="h-3.5 w-3.5" />
                      Copy
                    </>
                  )}
                </button>
              </div>
              <button
                type="button"
                onClick={onSaveToSlot}
                disabled={isLoading}
                className="mt-3 inline-flex min-h-[38px] w-full items-center justify-center gap-2 rounded-xl bg-teal-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-teal-500 focus:outline-none focus:ring-2 focus:ring-teal-400 disabled:opacity-50"
              >
                <Save className="h-4 w-4" aria-hidden="true" />
                Save Session Bookmark
              </button>
            </>
          ) : (
            <p className="mt-2 text-xs text-slate-400">No active session.</p>
          )}
        </div>

        {/* Load by Session ID */}
        <form onSubmit={handleManualLoad} className="mt-4">
          <label
            htmlFor="load-session-id-input"
            className="block text-xs font-semibold uppercase tracking-wider text-slate-300"
          >
            Restore by Session ID
          </label>
          <div className="mt-2 flex gap-2">
            <input
              id="load-session-id-input"
              type="text"
              value={manualId}
              onChange={(e) => setManualId(e.target.value)}
              placeholder="Paste session UUID..."
              className="min-h-[40px] flex-1 rounded-xl border border-slate-700 bg-slate-900/80 px-3 py-2 font-mono-code text-xs text-slate-100 placeholder-slate-500 focus:border-amber-500/60 focus:outline-none focus:ring-2 focus:ring-amber-500/30"
            />
            <button
              type="submit"
              disabled={!manualId.trim() || isLoading}
              className="inline-flex min-h-[40px] items-center gap-1.5 rounded-xl bg-amber-500 px-4 py-2 text-xs font-semibold text-slate-950 transition hover:bg-amber-400 disabled:opacity-50"
            >
              <FolderOpen className="h-4 w-4" aria-hidden="true" />
              Load
            </button>
          </div>
          {loadError && (
            <p className="mt-2 text-xs text-rose-300" role="alert">
              {loadError}
            </p>
          )}
        </form>

        {/* Saved Bookmarks */}
        <div className="mt-4">
          <div className="text-xs font-semibold uppercase tracking-wider text-slate-300">
            Saved Bookmarks
          </div>
          {savedSlots.length === 0 ? (
            <p className="mt-2 rounded-xl border border-dashed border-slate-700/70 px-3 py-4 text-center text-xs text-slate-400">
              No saved bookmarks yet.
            </p>
          ) : (
            <ul className="coastal-scroll mt-2 max-h-48 space-y-2 overflow-y-auto pr-1">
              {savedSlots.map((slot) => (
                <li
                  key={slot.sessionId}
                  className="flex items-center justify-between gap-2 rounded-xl border border-slate-700/70 bg-slate-900/60 px-3 py-2.5"
                >
                  <div className="min-w-0">
                    <div className="truncate text-sm font-medium text-[#f4efe6]">
                      {formatRoomName(slot.room)}
                    </div>
                    <div className="truncate font-mono-code text-[11px] text-slate-400">
                      {slot.sessionId}
                    </div>
                  </div>
                  <div className="flex shrink-0 items-center gap-1.5">
                    <button
                      type="button"
                      disabled={isLoading}
                      onClick={() => onLoadSession(slot.sessionId)}
                      className="rounded-lg border border-amber-500/40 bg-amber-500/15 px-2.5 py-1.5 text-xs font-medium text-amber-200 transition hover:bg-amber-500/25 disabled:opacity-50"
                    >
                      Load
                    </button>
                    <button
                      type="button"
                      onClick={() => onDeleteSlot(slot.sessionId)}
                      aria-label={`Delete saved session ${slot.sessionId}`}
                      className="rounded-lg p-1.5 text-slate-400 transition hover:bg-rose-500/15 hover:text-rose-300"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </div>
  );
}
