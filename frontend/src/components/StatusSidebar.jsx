import React, { useState } from "react";
import {
  Heart,
  Coins,
  Backpack,
  Compass,
  CheckCircle2,
  Circle,
  ChevronDown,
  ChevronUp,
  MapPin,
  Eye,
  Signpost,
  Lock,
  DoorOpen,
} from "lucide-react";
import {
  formatItemName,
  formatRoomName,
  getBeaconMilestones,
  getGameStatus,
  getRoomDescription,
  getRoomExits,
} from "../utils/gameFormatting";

export default function StatusSidebar({ gameState, onSelectItem }) {
  const [mobileExpanded, setMobileExpanded] = useState(false);

  if (!gameState) {
    return null;
  }

  const currentRoom = gameState.current_room;
  const roomName = formatRoomName(currentRoom);
  const roomDescription = getRoomDescription(currentRoom);
  const roomItems = gameState.room_items?.[currentRoom] ?? [];
  const exits = getRoomExits(currentRoom, gameState.doors);
  const gameStatus = getGameStatus(gameState.world_flags);

  const health = gameState.health ?? 0;
  const maxHealth = gameState.max_health ?? 10;
  const healthPct = Math.max(0, Math.min(100, Math.round((health / maxHealth) * 100)));
  const coins = gameState.coins ?? 0;
  const inventory = gameState.inventory ?? [];
  const capacity = gameState.inventory_capacity ?? 5;
  const milestones = getBeaconMilestones(gameState.world_flags);
  const completedCount = milestones.filter((m) => m.done).length;

  const healthBarColor =
    healthPct > 60
      ? "bg-gradient-to-r from-teal-500 to-emerald-400"
      : healthPct > 30
        ? "bg-gradient-to-r from-amber-600 to-amber-400"
        : "bg-gradient-to-r from-rose-700 to-rose-500";

  const statusBadgeStyle =
    gameStatus === "Won"
      ? "border-amber-400/50 bg-amber-500/20 text-amber-200"
      : gameStatus === "Lost"
        ? "border-rose-400/50 bg-rose-500/20 text-rose-200"
        : "border-teal-400/40 bg-teal-500/15 text-teal-200";

  return (
    <aside className="flex flex-col gap-3" aria-label="Current State and Inventory" data-testid="current-state-panel">
      {/* Current Location, Game Status & Vitals Card (Always Visible) */}
      <section
        className="rounded-2xl border border-slate-400/20 bg-[#071424]/70 p-4 shadow-lg backdrop-blur-md"
        aria-label="Current State Summary"
      >
        <div className="flex items-start justify-between gap-2">
          <div className="min-w-0">
            <div className="text-[10px] font-semibold uppercase tracking-widest text-teal-300/80">
              Current State
            </div>
            <h2
              className="mt-0.5 flex items-center gap-1.5 font-display text-sm font-semibold tracking-wide text-[#f4efe6]"
              data-testid="state-location-name"
            >
              <MapPin className="h-3.5 w-3.5 shrink-0 text-teal-400" aria-hidden="true" />
              <span className="truncate">{roomName}</span>
            </h2>
          </div>
          <span
            className={`shrink-0 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${statusBadgeStyle}`}
            data-testid="game-status-badge"
          >
            {gameStatus}
          </span>
        </div>

        {roomDescription && (
          <p
            className="mt-2 text-xs leading-relaxed text-slate-300/90"
            data-testid="state-location-description"
          >
            {roomDescription}
          </p>
        )}

        <div className="mt-3.5 grid grid-cols-2 gap-3 lg:grid-cols-1 lg:gap-3">
          {/* Health */}
          <div>
            <div className="flex items-center justify-between text-xs font-medium text-slate-300">
              <span className="inline-flex items-center gap-1.5">
                <Heart className="h-3.5 w-3.5 text-rose-400" aria-hidden="true" />
                Health
              </span>
              <span className="font-mono-code text-slate-100" data-testid="status-health">
                {health}/{maxHealth}
              </span>
            </div>
            <div
              className="mt-1.5 h-2 w-full overflow-hidden rounded-full bg-slate-800"
              role="progressbar"
              aria-valuenow={health}
              aria-valuemin={0}
              aria-valuemax={maxHealth}
              aria-label="Player health"
            >
              <div
                className={`h-full rounded-full transition-all duration-300 ${healthBarColor}`}
                style={{ width: `${healthPct}%` }}
              />
            </div>
          </div>

          {/* Coins */}
          <div className="flex items-center justify-between rounded-xl border border-amber-500/20 bg-amber-500/5 px-3 py-2">
            <span className="inline-flex items-center gap-1.5 text-xs font-medium text-amber-200/90">
              <Coins className="h-4 w-4 text-amber-400" aria-hidden="true" />
              Coins
            </span>
            <span className="font-mono-code text-base font-semibold text-amber-300" data-testid="status-coins">
              {coins}
            </span>
          </div>
        </div>

        {/* Mobile/Tablet toggle for Items, Exits, Inventory & Beacon */}
        <button
          type="button"
          onClick={() => setMobileExpanded((prev) => !prev)}
          className="mt-3 flex w-full items-center justify-between rounded-lg border border-slate-700/60 bg-slate-800/50 px-3 py-2 text-xs font-medium text-slate-300 transition hover:bg-slate-800 lg:hidden"
          aria-expanded={mobileExpanded}
        >
          <span className="inline-flex items-center gap-2">
            <Backpack className="h-3.5 w-3.5 text-teal-400" aria-hidden="true" />
            Items ({roomItems.length}) • Exits ({exits.length}) • Bag ({inventory.length}/{capacity})
          </span>
          {mobileExpanded ? (
            <ChevronUp className="h-4 w-4 text-slate-400" aria-hidden="true" />
          ) : (
            <ChevronDown className="h-4 w-4 text-slate-400" aria-hidden="true" />
          )}
        </button>
      </section>

      {/* Collapsible Detail Cards on Mobile/Tablet, Always Visible on Desktop */}
      <div className={`${mobileExpanded ? "flex" : "hidden"} flex-col gap-3 lg:flex`}>
        {/* Visible Items & Available Exits Card */}
        <section
          className="rounded-2xl border border-slate-400/20 bg-[#071424]/70 p-4 shadow-lg backdrop-blur-md"
          aria-label="Room Surroundings"
        >
          {/* Visible Items in Current Room */}
          <div>
            <h3 className="flex items-center gap-2 font-display text-xs font-semibold uppercase tracking-wider text-teal-200">
              <Eye className="h-3.5 w-3.5 text-teal-400" aria-hidden="true" />
              Visible Items
            </h3>
            {roomItems.length === 0 ? (
              <p className="mt-2 text-xs text-slate-400" data-testid="room-items-empty">
                No items on the ground here.
              </p>
            ) : (
              <ul className="mt-2 flex flex-wrap gap-1.5" data-testid="room-items-list">
                {roomItems.map((itemId) => (
                  <li
                    key={itemId}
                    className="rounded-lg border border-teal-500/25 bg-slate-900/65 px-2.5 py-1 text-xs font-medium text-slate-200"
                  >
                    {formatItemName(itemId)}
                  </li>
                ))}
              </ul>
            )}
          </div>

          {/* Available Exits */}
          <div className="mt-4 border-t border-slate-700/50 pt-3">
            <h3 className="flex items-center gap-2 font-display text-xs font-semibold uppercase tracking-wider text-amber-200">
              <Signpost className="h-3.5 w-3.5 text-amber-400" aria-hidden="true" />
              Available Exits
            </h3>
            {exits.length === 0 ? (
              <p className="mt-2 text-xs text-slate-400">No exits from here.</p>
            ) : (
              <ul className="mt-2 space-y-1.5" data-testid="room-exits-list">
                {exits.map((ex) => (
                  <li
                    key={`${ex.direction}-${ex.targetRoom}`}
                    className="flex items-center justify-between gap-2 rounded-xl border border-slate-700/60 bg-slate-900/55 px-2.5 py-1.5 text-xs"
                  >
                    <div className="min-w-0 truncate">
                      <span className="font-semibold capitalize text-teal-300">{ex.direction}</span>
                      <span className="mx-1.5 text-slate-500">&rarr;</span>
                      <span className="text-slate-200">{ex.targetName}</span>
                    </div>
                    {ex.locked ? (
                      <span className="inline-flex shrink-0 items-center gap-1 rounded-full border border-amber-500/40 bg-amber-500/15 px-2 py-0.5 text-[10px] font-semibold text-amber-300">
                        <Lock className="h-2.5 w-2.5" aria-hidden="true" />
                        Locked
                      </span>
                    ) : (
                      <span className="inline-flex shrink-0 items-center gap-1 rounded-full border border-teal-500/35 bg-teal-500/15 px-2 py-0.5 text-[10px] font-semibold text-teal-300">
                        <DoorOpen className="h-2.5 w-2.5" aria-hidden="true" />
                        Open
                      </span>
                    )}
                  </li>
                ))}
              </ul>
            )}
          </div>
        </section>

        {/* Inventory Card */}
        <section
          className="rounded-2xl border border-slate-400/20 bg-[#071424]/70 p-4 shadow-lg backdrop-blur-md"
          aria-label="Inventory"
        >
          <div className="flex items-center justify-between">
            <h2 className="flex items-center gap-2 font-display text-sm font-semibold tracking-wide text-[#f4efe6]">
              <Backpack className="h-4 w-4 text-teal-400" aria-hidden="true" />
              Inventory
            </h2>
            <span
              className="rounded-md border border-slate-700 bg-slate-800/80 px-2 py-0.5 font-mono-code text-xs text-slate-300"
              data-testid="inventory-count"
            >
              {inventory.length}/{capacity}
            </span>
          </div>

          {inventory.length === 0 ? (
            <p className="mt-3 rounded-xl border border-dashed border-slate-700/70 bg-slate-900/40 px-3 py-4 text-center text-xs text-slate-400">
              Your bag is empty. Search the beach and cliffs for useful items.
            </p>
          ) : (
            <ul className="mt-3 space-y-1.5" data-testid="inventory-list">
              {inventory.map((itemId) => (
                <li key={itemId}>
                  <button
                    type="button"
                    onClick={() => onSelectItem?.(itemId)}
                    title="Click to insert item name into command bar"
                    className="flex w-full items-center justify-between rounded-xl border border-slate-700/60 bg-slate-900/60 px-3 py-2 text-left transition hover:border-amber-500/40 hover:bg-slate-800/80 focus:outline-none focus:ring-2 focus:ring-amber-500/40"
                  >
                    <span className="text-sm font-medium text-[#f4efe6]">
                      {formatItemName(itemId)}
                    </span>
                    <span className="font-mono-code text-[11px] text-slate-400">{itemId}</span>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </section>

        {/* Beacon Progress Card */}
        <section
          className="rounded-2xl border border-amber-400/20 bg-[#071424]/70 p-4 shadow-lg backdrop-blur-md"
          aria-label="Beacon Progress"
        >
          <div className="flex items-center justify-between">
            <h2 className="flex items-center gap-2 font-display text-sm font-semibold tracking-wide text-[#f4efe6]">
              <Compass className="h-4 w-4 text-amber-400" aria-hidden="true" />
              The Beacon
            </h2>
            <span className="font-mono-code text-xs text-amber-300/90">
              {completedCount}/{milestones.length}
            </span>
          </div>

          <div className="mt-2.5 h-1.5 w-full overflow-hidden rounded-full bg-slate-800/80">
            <div
              className="h-full rounded-full bg-gradient-to-r from-amber-600 via-amber-400 to-yellow-200 transition-all duration-500"
              style={{ width: `${Math.round((completedCount / milestones.length) * 100)}%` }}
            />
          </div>

          <ul className="mt-3 space-y-2">
            {milestones.map((m) => (
              <li
                key={m.key}
                className={`flex items-center gap-2 text-xs ${
                  m.done ? "text-amber-200" : "text-slate-400"
                }`}
              >
                {m.done ? (
                  <CheckCircle2 className="h-3.5 w-3.5 shrink-0 text-amber-400" aria-hidden="true" />
                ) : (
                  <Circle className="h-3.5 w-3.5 shrink-0 text-slate-600" aria-hidden="true" />
                )}
                <span>{m.label}</span>
              </li>
            ))}
          </ul>
        </section>
      </div>
    </aside>
  );
}
