/**
 * API client for The Last Beacon FastAPI backend.
 * Strictly uses existing endpoints:
 *   GET  /api/health
 *   POST /api/new
 *   POST /api/turn
 */

export class ApiError extends Error {
  constructor(message, { status = 0, detail = null, isNetworkError = false } = {}) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail || message;
    this.isNetworkError = isNetworkError;
  }
}

async function requestJson(url, options = {}) {
  let response;
  try {
    response = await fetch(url, {
      headers: {
        "Content-Type": "application/json",
        ...(options.headers || {}),
      },
      ...options,
    });
  } catch (err) {
    throw new ApiError("Unable to reach the game server. Check that the backend is running.", {
      status: 0,
      detail: err?.message || "Network error",
      isNetworkError: true,
    });
  }

  let payload = null;
  try {
    payload = await response.json();
  } catch {
    payload = null;
  }

  if (!response.ok) {
    const detail =
      (payload && typeof payload.detail === "string" && payload.detail) ||
      `Server responded with HTTP ${response.status}`;
    throw new ApiError(detail, {
      status: response.status,
      detail,
      isNetworkError: false,
    });
  }

  return payload;
}

export async function checkHealth() {
  return requestJson("/api/health", { method: "GET" });
}

export async function startNewGame(sessionId = null) {
  const body = sessionId ? { session_id: sessionId } : {};
  const start = performance.now();
  const data = await requestJson("/api/new", {
    method: "POST",
    body: JSON.stringify(body),
  });
  const processingTimeMs = Math.round(performance.now() - start);
  return { data, processingTimeMs };
}

export async function submitTurn({ sessionId, command = null, actions = null }) {
  const body = { session_id: sessionId };
  if (actions !== null) {
    body.actions = actions;
  } else {
    body.command = command;
  }

  const start = performance.now();
  const data = await requestJson("/api/turn", {
    method: "POST",
    body: JSON.stringify(body),
  });
  const processingTimeMs = Math.round(performance.now() - start);
  return { data, processingTimeMs };
}
