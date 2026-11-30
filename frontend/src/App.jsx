import React, { useCallback, useEffect, useRef, useState } from "react";
import { checkHealth, startNewGame, submitTurn, ApiError } from "./api/gameApi";
import HeaderBar from "./components/HeaderBar";
import StatusSidebar from "./components/StatusSidebar";
import NarrationFeed from "./components/NarrationFeed";
import CommandInput from "./components/CommandInput";
import SaveLoadModal from "./components/SaveLoadModal";
import DebugPanel from "./components/DebugPanel";
import LighthouseScene from "./components/LighthouseScene";

const ACTIVE_SESSION_KEY = "last_beacon_active_session";
const SAVED_SLOTS_KEY = "last_beacon_saves";

function readSavedSlots() {
  try {
    const raw = localStorage.getItem(SAVED_SLOTS_KEY);
    const parsed = raw ? JSON.parse(raw) : [];
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

export default function App() {
  const [gameTitle, setGameTitle] = useState("The Last Beacon");
  const [healthStatus, setHealthStatus] = useState("checking");
  const [sessionId, setSessionId] = useState(null);
  const [gameState, setGameState] = useState(null);
  const [gameOver, setGameOver] = useState(false);
  const [gameWon, setGameWon] = useState(false);
  const [entries, setEntries] = useState([]);
  const [commandText, setCommandText] = useState("");
  const [isLoading, setIsLoading] = useState(false);

  const [showDebug, setShowDebug] = useState(false);
  const [debugInfo, setDebugInfo] = useState({
    actionsExecuted: [],
    reasonCode: null,
    processingTimeMs: null,
  });

  const [saveLoadOpen, setSaveLoadOpen] = useState(false);
  const [savedSlots, setSavedSlots] = useState(readSavedSlots);
  const [loadError, setLoadError] = useState(null);

  const entryCounter = useRef(0);
  const nextId = () => {
    entryCounter.current += 1;
    return `entry-${Date.now()}-${entryCounter.current}`;
  };

  const appendEntry = useCallback((entry) => {
    setEntries((prev) => [...prev, { id: nextId(), ...entry }]);
  }, []);

  const handleNewGame = useCallback(async () => {
    setIsLoading(true);
    setLoadError(null);
    try {
      const { data, processingTimeMs } = await startNewGame();
      setSessionId(data.session_id);
      setGameState(data.state);
      setGameOver(Boolean(data.game_over));
      setGameWon(Boolean(data.game_won));
      setCommandText("");
      setEntries([
        {
          id: nextId(),
          type: "welcome",
          title: "New Expedition",
          text: data.narration,
        },
      ]);
      setDebugInfo({
        actionsExecuted: [],
        reasonCode: null,
        processingTimeMs,
      });
      setHealthStatus("online");
      try {
        localStorage.setItem(ACTIVE_SESSION_KEY, data.session_id);
      } catch {
        // Ignore storage quota errors
      }
    } catch (err) {
      if (err instanceof ApiError && err.isNetworkError) {
        setHealthStatus("offline");
      }
      appendEntry({
        type: "error",
        title: "Could Not Start New Game",
        text: err.detail || err.message || "Unexpected error starting game.",
      });
    } finally {
      setIsLoading(false);
    }
  }, [appendEntry]);

  // Initial health check & session bootstrap
  useEffect(() => {
    let cancelled = false;

    async function bootstrap() {
      try {
        const health = await checkHealth();
        if (!cancelled) {
          if (health?.title) setGameTitle(health.title);
          setHealthStatus("online");
        }
      } catch {
        if (!cancelled) setHealthStatus("offline");
      }

      let storedSid = null;
      try {
        storedSid = localStorage.getItem(ACTIVE_SESSION_KEY);
      } catch {
        storedSid = null;
      }

      if (storedSid) {
        setIsLoading(true);
        try {
          const { data, processingTimeMs } = await submitTurn({
            sessionId: storedSid,
            actions: [{ action: "look" }],
          });
          if (!cancelled) {
            setSessionId(data.session_id);
            setGameState(data.state);
            setGameOver(Boolean(data.game_over));
            setGameWon(Boolean(data.game_won));
            setEntries([
              {
                id: nextId(),
                type: "welcome",
                title: "Session Restored",
                text: data.narration,
              },
            ]);
            setDebugInfo({
              actionsExecuted: data.actions_executed || [],
              reasonCode: data.reason_code || null,
              processingTimeMs,
            });
            setHealthStatus("online");
          }
          setIsLoading(false);
          return;
        } catch (err) {
          // If stored session no longer exists (404), fall back to creating a new game
          if (err instanceof ApiError && err.status === 404) {
            try {
              localStorage.removeItem(ACTIVE_SESSION_KEY);
            } catch {
              // ignore
            }
          }
        } finally {
          if (!cancelled) setIsLoading(false);
        }
      }

      if (!cancelled) {
        await handleNewGame();
      }
    }

    bootstrap();
    return () => {
      cancelled = true;
    };
  }, [handleNewGame]);

  const handleSubmitCommand = async (rawCommand) => {
    const trimmed = rawCommand.trim();
    if (!trimmed || isLoading || !sessionId || gameOver) return;

    setIsLoading(true);
    setCommandText("");
    appendEntry({ type: "player", text: trimmed });

    try {
      const { data, processingTimeMs } = await submitTurn({
        sessionId,
        command: trimmed,
      });

      setGameState(data.state);
      setGameOver(Boolean(data.game_over));
      setGameWon(Boolean(data.game_won));
      setDebugInfo({
        actionsExecuted: data.actions_executed || [],
        reasonCode: data.reason_code || null,
        processingTimeMs,
      });
      setHealthStatus("online");

      let entryType = "narration";
      if (!data.success) {
        entryType = data.reason_code === "AMBIGUOUS_COMMAND" ? "clarification" : "rejected";
      }

      appendEntry({
        type: entryType,
        text: data.narration || data.error || "No response from the Game Master.",
      });
    } catch (err) {
      if (err instanceof ApiError) {
        if (err.isNetworkError) {
          setHealthStatus("offline");
        }
        const errorTitle =
          err.status === 503
            ? "Game Master Unavailable (503)"
            : err.status === 404
              ? "Session Not Found (404)"
              : "Request Failed";
        appendEntry({
          type: "error",
          title: errorTitle,
          text: `${err.detail} Your current session state has been preserved.`,
        });
      } else {
        appendEntry({
          type: "error",
          title: "Unexpected Error",
          text: err?.message || "Something went wrong. Your session is preserved.",
        });
      }
    } finally {
      setIsLoading(false);
    }
  };

  const handleSaveToSlot = () => {
    if (!sessionId || !gameState) return;
    const newSlot = {
      sessionId,
      room: gameState.current_room,
      savedAt: new Date().toISOString(),
    };
    const updated = [newSlot, ...savedSlots.filter((s) => s.sessionId !== sessionId)].slice(0, 10);
    setSavedSlots(updated);
    try {
      localStorage.setItem(SAVED_SLOTS_KEY, JSON.stringify(updated));
    } catch {
      // Ignore storage errors
    }
  };

  const handleDeleteSlot = (sidToRemove) => {
    const updated = savedSlots.filter((s) => s.sessionId !== sidToRemove);
    setSavedSlots(updated);
    try {
      localStorage.setItem(SAVED_SLOTS_KEY, JSON.stringify(updated));
    } catch {
      // Ignore storage errors
    }
  };

  const handleLoadSession = async (targetSessionId) => {
    setIsLoading(true);
    setLoadError(null);
    try {
      const { data, processingTimeMs } = await submitTurn({
        sessionId: targetSessionId,
        actions: [{ action: "look" }],
      });
      setSessionId(data.session_id);
      setGameState(data.state);
      setGameOver(Boolean(data.game_over));
      setGameWon(Boolean(data.game_won));
      setEntries([
        {
          id: nextId(),
          type: "welcome",
          title: "Session Loaded",
          text: data.narration,
        },
      ]);
      setDebugInfo({
        actionsExecuted: data.actions_executed || [],
        reasonCode: data.reason_code || null,
        processingTimeMs,
      });
      setHealthStatus("online");
      try {
        localStorage.setItem(ACTIVE_SESSION_KEY, data.session_id);
      } catch {
        // Ignore storage errors
      }
      setSaveLoadOpen(false);
    } catch (err) {
      setLoadError(err.detail || err.message || "Unable to load session.");
    } finally {
      setIsLoading(false);
    }
  };

  const handleSelectItem = (itemId) => {
    if (gameOver || isLoading) return;
    setCommandText((prev) => (prev ? `${prev.trim()} ${itemId}` : `use ${itemId}`));
    document.getElementById("command-input")?.focus();
  };

  const beaconRestored = Boolean(gameState?.world_flags?.beacon_restored || gameWon);

  return (
    <div className="coastal-backdrop relative flex min-h-screen flex-col lg:h-screen lg:overflow-hidden">
      <LighthouseScene beaconRestored={beaconRestored} />

      <div className="relative z-10 flex min-h-screen flex-col lg:h-screen lg:overflow-hidden">
        <HeaderBar
          title={gameTitle}
          currentRoom={gameState?.current_room}
          healthStatus={healthStatus}
          isLoading={isLoading}
          showDebug={showDebug}
          onToggleDebug={() => setShowDebug((prev) => !prev)}
          onNewGame={handleNewGame}
          onOpenSaveLoad={() => {
            setLoadError(null);
            setSaveLoadOpen(true);
          }}
        />

        <main className="mx-auto flex min-h-0 w-full max-w-7xl flex-1 flex-col gap-4 p-3 sm:p-5 lg:grid lg:grid-cols-12 lg:items-stretch">
          {/* Left/Top Status & Inventory Sidebar */}
          <div className="coastal-scroll lg:col-span-3 lg:min-h-0 lg:overflow-y-auto lg:pr-1">
            <StatusSidebar gameState={gameState} onSelectItem={handleSelectItem} />
          </div>

          {/* Center Main Gameplay Area (Translucent Dark Glass) */}
          <section
            className={`flex min-h-[440px] flex-1 flex-col overflow-hidden rounded-2xl border border-slate-400/20 bg-[#06111f]/65 shadow-[0_24px_64px_rgba(2,8,18,0.78)] ring-1 ring-amber-400/10 backdrop-blur-md lg:min-h-0 ${
              showDebug ? "lg:col-span-5" : "lg:col-span-9"
            }`}
            aria-label="Gameplay Terminal"
          >
            <NarrationFeed
              entries={entries}
              isLoading={isLoading}
              gameOver={gameOver}
              gameWon={gameWon}
              onNewGame={handleNewGame}
            />
            <CommandInput
              value={commandText}
              onChange={setCommandText}
              onSubmit={handleSubmitCommand}
              isLoading={isLoading}
              disabled={!sessionId}
              gameOver={gameOver}
            />
          </section>

          {/* Collapsible Debug Panel */}
          {showDebug && (
            <div className="lg:col-span-4 lg:flex lg:min-h-0 lg:flex-col lg:overflow-hidden">
              <DebugPanel
                isOpen={showDebug}
                onClose={() => setShowDebug(false)}
                sessionId={sessionId}
                debugInfo={debugInfo}
                gameState={gameState}
              />
            </div>
          )}
        </main>
      </div>

      <SaveLoadModal
        isOpen={saveLoadOpen}
        onClose={() => setSaveLoadOpen(false)}
        currentSessionId={sessionId}
        currentRoom={gameState?.current_room}
        savedSlots={savedSlots}
        onSaveToSlot={handleSaveToSlot}
        onDeleteSlot={handleDeleteSlot}
        onLoadSession={handleLoadSession}
        isLoading={isLoading}
        loadError={loadError}
      />
    </div>
  );
}
