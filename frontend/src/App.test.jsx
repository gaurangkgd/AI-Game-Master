import React from "react";
import { describe, it, expect, beforeEach, vi } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import App from "./App";

const INITIAL_STATE = {
  current_room: "rocky_cove",
  health: 10,
  max_health: 10,
  coins: 5,
  inventory: [],
  inventory_capacity: 5,
  room_items: { rocky_cove: ["brass_key", "sea_amber", "ancient_anchor"] },
  doors: { cottage_door: true, iron_door: true },
  shop_stock: {},
  world_flags: {
    cottage_door_unlocked: false,
    iron_door_unlocked: false,
    lens_cleaned: false,
    reservoir_fueled: false,
    beacon_restored: false,
    game_won: false,
    game_over: false,
  },
  consumed_items: [],
};

function mockFetchSequence(handlers) {
  const fn = vi.fn(async (url, options = {}) => {
    for (const h of handlers) {
      if (h.match(url, options)) {
        const result = await h.respond(url, options);
        return {
          ok: (result.status || 200) >= 200 && (result.status || 200) < 300,
          status: result.status || 200,
          json: async () => result.body,
        };
      }
    }
    throw new Error(`Unhandled fetch: ${url}`);
  });
  globalThis.fetch = fn;
  return fn;
}

describe("The Last Beacon Frontend", () => {
  beforeEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  it("creates a new game on load and displays room, vitals, and narration", async () => {
    mockFetchSequence([
      {
        match: (url) => url === "/api/health",
        respond: () => ({ body: { status: "healthy", title: "The Last Beacon", version: "1.0.0" } }),
      },
      {
        match: (url) => url === "/api/new",
        respond: () => ({
          body: {
            session_id: "sess-123",
            state: INITIAL_STATE,
            narration: "Welcome to The Last Beacon! You stand in Rocky Cove.",
            game_over: false,
            game_won: false,
          },
        }),
      },
    ]);

    render(<App />);

    expect(await screen.findByText(/Welcome to The Last Beacon/i)).toBeInTheDocument();
    expect(screen.getByTestId("current-room-name")).toHaveTextContent("Rocky Cove");
    expect(screen.getByTestId("status-health")).toHaveTextContent("10/10");
    expect(screen.getByTestId("status-coins")).toHaveTextContent("5");
    expect(screen.getByTestId("inventory-count")).toHaveTextContent("0/5");
  });

  it("submits a command, updates narration and inventory, and updates debug panel", async () => {
    const updatedState = {
      ...INITIAL_STATE,
      inventory: ["brass_key"],
    };

    mockFetchSequence([
      {
        match: (url) => url === "/api/health",
        respond: () => ({ body: { status: "healthy", title: "The Last Beacon", version: "1.0.0" } }),
      },
      {
        match: (url) => url === "/api/new",
        respond: () => ({
          body: {
            session_id: "sess-abc",
            state: INITIAL_STATE,
            narration: "Welcome to Rocky Cove.",
            game_over: false,
            game_won: false,
          },
        }),
      },
      {
        match: (url) => url === "/api/turn",
        respond: () => ({
          body: {
            session_id: "sess-abc",
            success: true,
            actions_executed: [
              { action: "take", success: true, narration: "You pick up Tarnished Brass Key." },
            ],
            error: null,
            reason_code: null,
            state: updatedState,
            narration: "You stoop and retrieve the Tarnished Brass Key.",
            game_over: false,
            game_won: false,
          },
        }),
      },
    ]);

    render(<App />);
    await screen.findByText(/Welcome to Rocky Cove/i);

    const input = screen.getByPlaceholderText(/What do you do/i);
    fireEvent.change(input, { target: { value: "take brass key" } });
    fireEvent.submit(input.closest("form"));

    expect(await screen.findByText(/retrieve the Tarnished Brass Key/i)).toBeInTheDocument();
    expect(screen.getByTestId("inventory-count")).toHaveTextContent("1/5");
    expect(screen.getByTestId("inventory-list")).toHaveTextContent("Tarnished Brass Key");

    // Open Debug panel
    fireEvent.click(screen.getByRole("button", { name: /Debug/i }));
    expect(screen.getByTestId("debug-panel")).toBeInTheDocument();
    expect(screen.getByTestId("debug-session-id")).toHaveTextContent("sess-abc");
    expect(screen.getByTestId("debug-actions-json")).toHaveTextContent("take");
  });

  it("handles clarification, rejected action, and 503 error without losing session", async () => {
    let turnCount = 0;
    mockFetchSequence([
      {
        match: (url) => url === "/api/health",
        respond: () => ({ body: { status: "healthy", title: "The Last Beacon", version: "1.0.0" } }),
      },
      {
        match: (url) => url === "/api/new",
        respond: () => ({
          body: {
            session_id: "sess-keep",
            state: INITIAL_STATE,
            narration: "Welcome.",
            game_over: false,
            game_won: false,
          },
        }),
      },
      {
        match: (url) => url === "/api/turn",
        respond: () => {
          turnCount += 1;
          if (turnCount === 1) {
            return {
              body: {
                session_id: "sess-keep",
                success: false,
                actions_executed: [],
                error: "Which item do you mean?",
                reason_code: "AMBIGUOUS_COMMAND",
                state: INITIAL_STATE,
                narration: "Which item would you like to take?",
                game_over: false,
                game_won: false,
              },
            };
          }
          if (turnCount === 2) {
            return {
              body: {
                session_id: "sess-keep",
                success: false,
                actions_executed: [{ action: "move", success: false, narration: "No exit south." }],
                error: "No exit south.",
                reason_code: "NO_EXIT_IN_DIRECTION",
                state: INITIAL_STATE,
                narration: "Frothing surf blocks your way south.",
                game_over: false,
                game_won: false,
              },
            };
          }
          return {
            status: 503,
            body: { detail: "Narration timed out after 15.0s." },
          };
        },
      },
    ]);

    render(<App />);
    await screen.findByText(/Welcome\./i);

    const input = screen.getByPlaceholderText(/What do you do/i);

    // 1. Clarification
    fireEvent.change(input, { target: { value: "take" } });
    fireEvent.submit(input.closest("form"));
    expect(await screen.findByText(/Clarification Needed/i)).toBeInTheDocument();

    // 2. Rejected action
    fireEvent.change(input, { target: { value: "go south" } });
    fireEvent.submit(input.closest("form"));
    expect(await screen.findByText(/Action Blocked/i)).toBeInTheDocument();

    // 3. 503 Unavailable — session preserved
    fireEvent.change(input, { target: { value: "look" } });
    fireEvent.submit(input.closest("form"));
    expect(await screen.findByText(/Game Master Unavailable \(503\)/i)).toBeInTheDocument();
    expect(screen.getByTestId("current-room-name")).toHaveTextContent("Rocky Cove");
  });

  it("supports save bookmark and load session by ID via existing /api/turn endpoint", async () => {
    const fetchMock = mockFetchSequence([
      {
        match: (url) => url === "/api/health",
        respond: () => ({ body: { status: "healthy", title: "The Last Beacon", version: "1.0.0" } }),
      },
      {
        match: (url) => url === "/api/new",
        respond: () => ({
          body: {
            session_id: "sess-current",
            state: INITIAL_STATE,
            narration: "Start.",
            game_over: false,
            game_won: false,
          },
        }),
      },
      {
        match: (url) => url === "/api/turn",
        respond: () => ({
          body: {
            session_id: "sess-restored-99",
            success: true,
            actions_executed: [{ action: "look", success: true, narration: "You are at the Tower." }],
            error: null,
            reason_code: null,
            state: { ...INITIAL_STATE, current_room: "tower_top", coins: 12 },
            narration: "You stand in the Lighthouse Lantern Room.",
            game_over: false,
            game_won: false,
          },
        }),
      },
    ]);

    render(<App />);
    await screen.findByText(/Start\./i);

    fireEvent.click(screen.getByRole("button", { name: /Save \/ Load/i }));
    fireEvent.click(screen.getByRole("button", { name: /Save Session Bookmark/i }));
    expect(localStorage.getItem("last_beacon_saves")).toContain("sess-current");

    const loadInput = screen.getByLabelText(/Restore by Session ID/i);
    fireEvent.change(loadInput, { target: { value: "sess-restored-99" } });
    fireEvent.submit(loadInput.closest("form"));

    expect(await screen.findByText(/You stand in the Lighthouse Lantern Room/i)).toBeInTheDocument();
    expect(screen.getByTestId("current-room-name")).toHaveTextContent("Lighthouse Lantern Room");
    expect(screen.getByTestId("status-coins")).toHaveTextContent("12");

    const turnCall = fetchMock.mock.calls.find(([u]) => u === "/api/turn");
    expect(JSON.parse(turnCall[1].body)).toEqual({
      session_id: "sess-restored-99",
      actions: [{ action: "look" }],
    });
  });

  it("renders victory and defeat banners when game_over is true", async () => {
    let winMode = true;
    mockFetchSequence([
      {
        match: (url) => url === "/api/health",
        respond: () => ({ body: { status: "healthy", title: "The Last Beacon", version: "1.0.0" } }),
      },
      {
        match: (url) => url === "/api/new",
        respond: () => ({
          body: {
            session_id: "sess-end",
            state: INITIAL_STATE,
            narration: "Begin.",
            game_over: false,
            game_won: false,
          },
        }),
      },
      {
        match: (url) => url === "/api/turn",
        respond: () => ({
          body: {
            session_id: "sess-end",
            success: true,
            actions_executed: [],
            error: null,
            reason_code: null,
            state: {
              ...INITIAL_STATE,
              health: winMode ? 10 : 0,
              world_flags: {
                ...INITIAL_STATE.world_flags,
                beacon_restored: winMode,
                game_won: winMode,
                game_over: true,
              },
            },
            narration: winMode ? "The beacon flares to life!" : "You collapse.",
            game_over: true,
            game_won: winMode,
          },
        }),
      },
    ]);

    render(<App />);
    await screen.findByText(/Begin\./i);

    const input = screen.getByPlaceholderText(/What do you do/i);
    fireEvent.change(input, { target: { value: "light beacon" } });
    fireEvent.submit(input.closest("form"));

    expect(await screen.findByTestId("victory-banner")).toBeInTheDocument();

    // Start new game, then trigger defeat
    winMode = false;
    fireEvent.click(screen.getByRole("button", { name: /Play Again/i }));
    await waitFor(() => expect(screen.queryByTestId("victory-banner")).not.toBeInTheDocument());

    const inputAfterReset = screen.getByPlaceholderText(/What do you do/i);
    fireEvent.change(inputAfterReset, { target: { value: "take anchor" } });
    fireEvent.submit(inputAfterReset.closest("form"));

    expect(await screen.findByTestId("defeat-banner")).toBeInTheDocument();
  });

  it("updates dynamic Current State panel with room description, visible items, exits, lock status, and game status", async () => {
    const porchLockedState = {
      ...INITIAL_STATE,
      current_room: "cottage_porch",
      inventory: ["brass_key"],
      room_items: { cottage_porch: ["copper_chisel"] },
      doors: { cottage_door: true, iron_door: true },
    };
    const porchUnlockedState = {
      ...porchLockedState,
      doors: { cottage_door: false, iron_door: true },
      world_flags: { ...INITIAL_STATE.world_flags, cottage_door_unlocked: true },
    };

    let turnNum = 0;
    mockFetchSequence([
      {
        match: (url) => url === "/api/health",
        respond: () => ({ body: { ok: true, status: "healthy", title: "The Last Beacon", version: "1.0.0" } }),
      },
      {
        match: (url) => url === "/api/new",
        respond: () => ({
          body: {
            session_id: "sess-state",
            state: INITIAL_STATE,
            narration: "Welcome to Rocky Cove.",
            game_over: false,
            game_won: false,
          },
        }),
      },
      {
        match: (url) => url === "/api/turn",
        respond: () => {
          turnNum += 1;
          if (turnNum === 1) {
            return {
              body: {
                session_id: "sess-state",
                success: true,
                actions_executed: [],
                state: porchLockedState,
                narration: "You step onto the Cottage Porch.",
                game_over: false,
                game_won: false,
              },
            };
          }
          return {
            body: {
              session_id: "sess-state",
              success: true,
              actions_executed: [],
              state: porchUnlockedState,
              narration: "The cottage door unlocks.",
              game_over: false,
              game_won: false,
            },
          };
        },
      },
    ]);

    render(<App />);
    await screen.findByText(/Welcome to Rocky Cove/i);

    // Initial state in Rocky Cove
    expect(screen.getByTestId("state-location-name")).toHaveTextContent("Rocky Cove");
    expect(screen.getByTestId("state-location-description")).toHaveTextContent(/quiet beach covered with small stones/i);
    expect(screen.getByTestId("game-status-badge")).toHaveTextContent("Playing");
    expect(screen.getByTestId("room-items-list")).toHaveTextContent("Tarnished Brass Key");
    expect(screen.getByTestId("room-exits-list")).toHaveTextContent("Winding Bluff Path");
    expect(screen.getByTestId("room-exits-list")).toHaveTextContent("Open");

    // Move to Cottage Porch with locked cottage door
    const input = screen.getByPlaceholderText(/What do you do/i);
    fireEvent.change(input, { target: { value: "go to porch" } });
    fireEvent.submit(input.closest("form"));

    expect(await screen.findByText(/step onto the Cottage Porch/i)).toBeInTheDocument();
    expect(screen.getByTestId("state-location-name")).toHaveTextContent("Cottage Porch");
    expect(screen.getByTestId("room-items-list")).toHaveTextContent("Weathered Copper Chisel");
    expect(screen.getByTestId("room-exits-list")).toHaveTextContent("Keeper's Cottage");
    expect(screen.getByTestId("room-exits-list")).toHaveTextContent("Locked");

    // Unlock cottage door -> Locked changes to Open
    fireEvent.change(screen.getByPlaceholderText(/What do you do/i), { target: { value: "use brass key" } });
    fireEvent.submit(screen.getByPlaceholderText(/What do you do/i).closest("form"));

    expect(await screen.findByText(/cottage door unlocks/i)).toBeInTheDocument();
    expect(screen.getByTestId("room-exits-list")).not.toHaveTextContent("Locked");
  });
});
