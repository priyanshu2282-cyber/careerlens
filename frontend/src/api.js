export const BASE = (import.meta.env?.VITE_API_URL || 'http://127.0.0.1:8000').replace(/\/$/, '');
export function query(params = {}) {
  const search = new URLSearchParams();
  for (const [key, val] of Object.entries(params)) if (val !== '' && val !== null && val !== undefined) search.set(key, String(val));
  return search.size ? `?${search}` : '';
}
export function safeLink(value) {
  try {const url = new URL(value); return ['http:', 'https:'].includes(url.protocol) ? url.href : null;} catch {return null;}
}
export function detailMessage(detail) {
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail)) return detail.map(x => `${(x.loc || []).join('.')}: ${x.msg || 'Invalid input'}`).join('; ');
  if (detail && typeof detail === 'object') return detail.message || JSON.stringify(detail);
  return '';
}
export class ApiError extends Error { constructor(status, message) {super(message);this.status = status;} }
export async function request(path, {token, method='GET', body, signal}={}) {
  const headers = {Accept:'application/json'};
  if (token) headers.Authorization = `Bearer ${token}`;
  const form = typeof FormData !== 'undefined' && body instanceof FormData;
  if (body !== undefined && !form) headers['Content-Type']='application/json';
  let response;
  try {response = await fetch(BASE+path, {method, headers, body: body === undefined ? undefined : form ? body : JSON.stringify(body), signal});}
  catch(e) {if (e.name === 'AbortError') throw e; throw new ApiError(0,'Cannot reach the backend. Check FastAPI and the configured API URL.');}
  const data = await response.json().catch(()=>null);
  if (!response.ok) throw new ApiError(response.status, detailMessage(data?.detail) || `Request failed (${response.status})`);
  return data;
}
