const root = (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000") + "/api/v1";
const SESSION_KEY = "assistant-session";

export function readStoredSession() {
  if (typeof window === "undefined") return null;
  try {
    const raw = sessionStorage.getItem(SESSION_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export function writeStoredSession(session) {
  if (typeof window === "undefined") return;
  if (session) sessionStorage.setItem(SESSION_KEY, JSON.stringify(session));
  else sessionStorage.removeItem(SESSION_KEY);
  window.dispatchEvent(new CustomEvent("assistant-session-changed", {detail: session}));
}

let inflightRefresh = null;

export async function refreshSession() {
  if (inflightRefresh) return inflightRefresh;
  const current = readStoredSession();
  if (!current?.refresh_token || !current?.session_id) return null;

  inflightRefresh = (async () => {
    try {
      const response = await fetch(root + "/users/refresh", {
        method: "POST",
        headers: {
          "X-Refresh-Token": current.refresh_token,
          "X-Session-Id": current.session_id,
        },
      });
      if (!response.ok) return null;
      const next = await response.json();
      writeStoredSession(next);
      return next;
    } catch {
      return null;
    } finally {
      inflightRefresh = null;
    }
  })();

  return inflightRefresh;
}

async function rawRequest(path, {token, body, method, headers: extraHeaders} = {}) {
  const headers = {...extraHeaders};
  if (token) headers.Authorization = "Bearer " + token;
  if (body) headers["Content-Type"] = "application/json";
  return fetch(root + path, {
    method: method ?? (body ? "POST" : "GET"),
    headers,
    body: body ? JSON.stringify(body) : undefined,
  });
}

async function request(path, options = {}) {
  let response = await rawRequest(path, options);
  if (response.status === 401 && options.token && !options._retried) {
    const refreshed = await refreshSession();
    if (refreshed?.token) {
      response = await rawRequest(path, {...options, token: refreshed.token, _retried: true});
    }
  }
  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(typeof error.detail === "string" ? error.detail : "Yêu cầu thất bại (" + response.status + ").");
  }
  return response;
}

export async function api(path, options) {
  const response = await request(path, options);
  if (response.status !== 204) return response.json();
}

export async function stream(path, options, onEvent) {
  const response = await request(path, options);
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = "";
  try {
    while (true) {
      const {value, done} = await reader.read();
      if (done) break;
      buffer += value;
      let end = buffer.indexOf("\n\n");
      while (end !== -1) {
        const block = buffer.slice(0, end).trim();
        buffer = buffer.slice(end + 2);
        end = buffer.indexOf("\n\n");
        if (!block) continue;
        let eventName = "message";
        const dataLines = [];
        for (const line of block.split("\n")) {
          if (line.startsWith("event:")) eventName = line.slice(6).trim();
          else if (line.startsWith("data:")) dataLines.push(line.slice(5).trim());
        }
        if (dataLines.length > 0) {
          onEvent(eventName, JSON.parse(dataLines.join("\n")));
        }
      }
    }
  } finally {
    await reader.cancel();
  }
}
