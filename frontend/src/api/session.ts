import axios from "axios";

const STORAGE_KEY = "agentic-rag.session";

// Fallback for browsers that block storage; the session then lasts one page load.
let memoryToken: string | null = null;
let pending: Promise<string> | null = null;

function readToken(): string | null {
  try {
    return localStorage.getItem(STORAGE_KEY) ?? memoryToken;
  } catch {
    return memoryToken;
  }
}

function storeToken(token: string | null) {
  memoryToken = token;
  try {
    if (token) localStorage.setItem(STORAGE_KEY, token);
    else localStorage.removeItem(STORAGE_KEY);
  } catch {
    // storage unavailable: memoryToken is used instead
  }
}

/** Return this browser's token, creating one session even for parallel callers. */
export function getSessionToken(baseUrl: string): Promise<string> {
  const existing = readToken();
  if (existing) return Promise.resolve(existing);
  pending ??= axios
    .post<{ token: string }>(`${baseUrl}/sessions`, null, { timeout: 60000 })
    .then(({ data }) => {
      storeToken(data.token);
      return data.token;
    })
    .finally(() => {
      pending = null;
    });
  return pending;
}

/** Forget a token the server rejected, unless it was already replaced. */
export function discardSessionToken(rejected: string) {
  if (readToken() === rejected) storeToken(null);
}
