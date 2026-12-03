const base = (import.meta.env?.VITE_API_URL || "http://localhost:8000").replace(/\/$/, "");

// Build "?a=1&b=2" from an object, skipping empty values.
export function query(params = {}) {
  const q = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) {
    if (v !== undefined && v !== null && v !== "") q.set(k, String(v));
  }
  const s = q.toString();
  return s ? "?" + s : "";
}

// Only allow http(s) links (blocks javascript: / data: URLs coming from job data or LLM output).
export function safeLink(href) {
  if (!href || typeof href !== "string") return null;
  try {
    const u = new URL(href);
    return u.protocol === "https:" || u.protocol === "http:" ? u.href : null;
  } catch {
    return null;
  }
}

export function detailMessage(detail) {
  if (Array.isArray(detail)) return detail.map(e => (e.loc || []).join('.') + ': ' + e.msg).join('\n');
  if (typeof detail === 'string') return detail;
  return detail?.message || '';
}

export async function request(path, { token, method = "GET", body, file } = {}) {
  const headers = token ? { Authorization: "Bearer " + token } : {};
  let payload;
  if (file) {
    payload = new FormData();
    payload.append("file", file);
  } else if (body instanceof FormData) {
    payload = body; // browser sets the multipart boundary itself
  } else if (body) {
    headers["Content-Type"] = "application/json";
    payload = JSON.stringify(body);
  }
  let response;
  try {
    // Recommendations use GET but consume provider quota. Never replay them automatically.
    const safe = method === 'GET' && path.split('?')[0] !== '/recommendations';
    const attempts = safe ? 2 : 1;
    for (let i = 0; i < attempts; i++) {
      try {
        response = await fetch(base + path, {method, headers, body: payload,
          signal: AbortSignal.timeout(safe ? 55000 : 160000)});
        if (i + 1 === attempts || ![502, 503, 504].includes(response.status)) break;
      } catch (error) {
        if (i + 1 === attempts) throw error;
      }
      await new Promise(resolve => setTimeout(resolve, 800));
    }
  } catch {
    throw new Error(method === 'GET'
      ? 'CareerLens could not reach the API. The server may be waking up. Please retry.'
      : 'Connection interrupted. Check your workspace before submitting again.');
  }
  if (response.status === 204) return null;
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = data.detail;
    if (response.status === 401 && token) globalThis.window?.dispatchEvent(new Event("session-expired"));
    const err = new Error(detailMessage(detail) || "Request failed (" + response.status + "). Please retry.");
    err.status = response.status;
    throw err;
  }
  return data;
}
