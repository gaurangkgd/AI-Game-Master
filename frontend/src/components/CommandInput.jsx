import React from "react";
import { Loader2, Send } from "lucide-react";

const QUICK_COMMANDS = [
  { label: "Look", cmd: "look" },
  { label: "Inventory", cmd: "inventory" },
  { label: "North", cmd: "move north" },
  { label: "South", cmd: "move south" },
  { label: "East", cmd: "move east" },
  { label: "West", cmd: "move west" },
  { label: "Up", cmd: "move up" },
];

export default function CommandInput({
  value,
  onChange,
  onSubmit,
  isLoading,
  disabled,
  gameOver,
}) {
  const handleFormSubmit = (e) => {
    e.preventDefault();
    if (isLoading || disabled || gameOver) return;
    const trimmed = value.trim();
    if (!trimmed) return;
    onSubmit(trimmed);
  };

  return (
    <div className="border-t border-slate-700/60 bg-[#081322]/90 px-4 py-3 backdrop-blur-md sm:px-6 sm:py-4">
      <div className="mx-auto max-w-3xl">
        {/* Quick action chips */}
        <div
          className="mb-2.5 flex flex-wrap gap-1.5"
          role="group"
          aria-label="Quick commands"
        >
          {QUICK_COMMANDS.map((item) => (
            <button
              key={item.cmd}
              type="button"
              disabled={isLoading || disabled || gameOver}
              onClick={() => onSubmit(item.cmd)}
              className="min-h-[34px] rounded-lg border border-slate-700/70 bg-slate-800/60 px-2.5 py-1 text-xs font-medium text-slate-300 transition hover:border-teal-400/50 hover:bg-slate-800 hover:text-teal-100 focus:outline-none focus:ring-2 focus:ring-teal-400/40 disabled:cursor-not-allowed disabled:opacity-40"
            >
              {item.label}
            </button>
          ))}
        </div>

        {/* Command Input Form */}
        <form onSubmit={handleFormSubmit} className="flex items-center gap-2.5">
          <label htmlFor="command-input" className="sr-only">
            Enter your command
          </label>
          <input
            id="command-input"
            type="text"
            value={value}
            onChange={(e) => onChange(e.target.value)}
            disabled={isLoading || disabled || gameOver}
            placeholder={
              gameOver
                ? "Adventure ended — start a New Game to continue"
                : "What do you do? (e.g. 'take brass key', 'go north', 'talk to barnaby')"
            }
            autoComplete="off"
            className="min-h-[44px] flex-1 rounded-xl border border-slate-600/80 bg-[#0d1c30] px-4 py-2.5 text-sm text-[#f4efe6] placeholder-slate-400 transition focus:border-amber-500/70 focus:outline-none focus:ring-2 focus:ring-amber-500/30 disabled:cursor-not-allowed disabled:opacity-50"
          />
          <button
            type="submit"
            disabled={isLoading || disabled || gameOver || !value.trim()}
            aria-label="Send command"
            className="inline-flex min-h-[44px] shrink-0 items-center gap-2 rounded-xl bg-amber-500 px-4 py-2.5 text-sm font-semibold text-slate-950 shadow-sm transition hover:bg-amber-400 focus:outline-none focus:ring-2 focus:ring-amber-300 disabled:cursor-not-allowed disabled:bg-slate-700 disabled:text-slate-400"
          >
            {isLoading ? (
              <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
            ) : (
              <Send className="h-4 w-4" aria-hidden="true" />
            )}
            <span className="hidden sm:inline">{isLoading ? "Sending" : "Send"}</span>
          </button>
        </form>
      </div>
    </div>
  );
}
