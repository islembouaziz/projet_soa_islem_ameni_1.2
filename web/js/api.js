const DEFAULT_API_BASE = 'http://localhost:8001';
const TOKEN_KEY = 'smarthome.tokens.v1';
const API_KEY = 'smarthome.api-base.v1';

export class ApiError extends Error {
  constructor(message, status = 0, payload = null) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.payload = payload;
  }
}

export function getApiBase() {
  const configured = window.SMART_HOME_API_URL || localStorage.getItem(API_KEY) || DEFAULT_API_BASE;
  return configured.replace(/\/+$/, '');
}

export function saveApiBase(value) {
  const url = value.trim().replace(/\/+$/, '');
  if (!/^https?:\/\//i.test(url)) throw new Error('Enter a full API URL, including http:// or https://.');
  localStorage.setItem(API_KEY, url);
}

export function getTokens() {
  try { return JSON.parse(localStorage.getItem(TOKEN_KEY) || 'null'); }
  catch { return null; }
}

export function saveTokens(tokens) {
  localStorage.setItem(TOKEN_KEY, JSON.stringify(tokens));
}

export function clearTokens() {
  localStorage.removeItem(TOKEN_KEY);
}

function messageFor(payload, fallback) {
  const detail = payload?.detail;
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail)) return detail.map(issue => {
    const field = Array.isArray(issue.loc) ? issue.loc.filter(part => part !== 'body').join(' → ') : '';
    return `${field ? `${field}: ` : ''}${issue.msg || 'Invalid value'}`;
  }).join(' · ');
  return payload?.error || fallback;
}

async function rawRequest(path, options = {}, accessToken = null) {
  const headers = new Headers(options.headers || {});
  headers.set('Accept', 'application/json');
  if (accessToken) headers.set('Authorization', `Bearer ${accessToken}`);

  let body = options.body;
  if (body && !(body instanceof FormData) && typeof body !== 'string') {
    headers.set('Content-Type', 'application/json');
    body = JSON.stringify(body);
  }

  let response;
  try {
    response = await fetch(`${getApiBase()}${path}`, { ...options, headers, body });
  } catch (error) {
    const reason = error instanceof TypeError
      ? `Could not reach the HomiQ API at ${getApiBase()}. Start the backend and check its CORS settings.`
      : error.message;
    throw new ApiError(reason, 0, null);
  }

  if (response.status === 204) return null;
  const contentType = response.headers.get('content-type') || '';
  const payload = contentType.includes('application/json')
    ? await response.json().catch(() => null)
    : await response.text().catch(() => '');
  if (!response.ok) {
    throw new ApiError(messageFor(payload, response.statusText || 'Request failed'), response.status, payload);
  }
  return payload;
}

async function refreshAccessToken() {
  const tokens = getTokens();
  if (!tokens?.refresh_token) return null;
  try {
    const refreshed = await rawRequest('/api/v1/auth/refresh', {
      method: 'POST', body: { refresh_token: tokens.refresh_token },
    });
    saveTokens(refreshed);
    return refreshed.access_token;
  } catch {
    clearTokens();
    return null;
  }
}

export async function api(path, options = {}) {
  const tokens = getTokens();
  let payload;
  try {
    payload = await rawRequest(path, options, tokens?.access_token || null);
  } catch (error) {
    if (error.status !== 401 || !tokens?.refresh_token || path === '/api/v1/auth/refresh') throw error;
    const accessToken = await refreshAccessToken();
    if (!accessToken) throw error;
    payload = await rawRequest(path, options, accessToken);
  }
  return payload;
}

export function queryString(values) {
  const query = new URLSearchParams();
  Object.entries(values).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== '') query.set(key, String(value));
  });
  return query.toString();
}
