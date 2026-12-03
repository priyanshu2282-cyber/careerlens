const base = (import.meta.env.VITE_API_URL || "http://localhost:8000").replace(/\/$/, "");

// Build "?a=1&b=2" from an object, skipping empty values.
export function query(params = {}) {
  const q = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) {
    if (v !== undefined && v !== null && v !== "" && v !== false) q.set(k, String(v));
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
    response = await fetch(base + path, { method, headers, body: payload });
  } catch {
    throw new Error("Could not reach the CareerLens API. Check the API URL or retry after the server starts.");
  }
  if (response.status === 204) return null;
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = data.detail;
    if (response.status === 401 && token) window.dispatchEvent(new Event("session-expired"));
    const err = new Error(
      Array.isArray(detail)
        ? detail.map((e) => (e.loc || []).at(-1) + " · " + e.msg).join("\n")
        : detail || "Request failed (" + response.status + "). Please retry.",
    );
    err.status = response.status;
    throw err;
  }
  return data;
}
