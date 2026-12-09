// Load state for panel data requested from the BehavesWell Core backend (Issue #226).
// The panel keeps no store of its own: each view loads, shows, and reloads.

export const INITIAL = Object.freeze({ status: "idle", data: null, error: null });

// Home Assistant websocket error codes that mean the account may not use the panel.
const UNAUTHORIZED = new Set(["unauthorized", "not_system_user", "only_active_user"]);
// home-assistant-js-websocket rejects with ERR_CONNECTION_LOST (3) when the socket drops.
const CONNECTION_LOST = 3;

export function describeError(error) {
  const code = error && typeof error === "object" ? error.code : error;
  if (UNAUTHORIZED.has(code)) {
    return Object.freeze({ kind: "unauthorized" });
  }
  if (code === CONNECTION_LOST || code === "connection_lost") {
    return Object.freeze({ kind: "connection" });
  }
  if (code === "not_found") {
    return Object.freeze({ kind: "not_found" });
  }
  return Object.freeze({ kind: "unknown" });
}

export const APP_INFO = Object.freeze({ type: "htbw/app/info" });

// Loads the panel's application information through Home Assistant's authenticated
// websocket connection, dispatching load, then loaded or failed. Never throws.
export function loadAppInfo(hass, dispatch) {
  return loadWith(() => hass.callWS({ ...APP_INFO }), dispatch);
}

// Runs one request, dispatching load, then loaded or failed. Never throws.
export async function loadWith(request, dispatch) {
  dispatch({ type: "load" });
  try {
    dispatch({ type: "loaded", data: await request() });
  } catch (error) {
    dispatch({ type: "failed", error });
  }
}

export function transition(state, event) {
  switch (event.type) {
    case "load":
      return Object.freeze({ status: "loading", data: state.data, error: null });
    case "loaded":
      if (state.status !== "loading") {
        return state;
      }
      return Object.freeze({ status: "ready", data: event.data, error: null });
    case "failed":
      if (state.status !== "loading") {
        return state;
      }
      return Object.freeze({ status: "error", data: state.data, error: describeError(event.error) });
    case "reset":
      return INITIAL;
    default:
      return state;
  }
}
