// ── auth token (JWT from /api/v1/auth/login; NOTE: localStorage tokens are
// readable by any XSS that lands on this origin — the app has no
// dangerouslySetInnerHTML, and a cookie-based session is the follow-up) ────
const TOKEN_KEY = 'devflow-token';
export const getToken = () => localStorage.getItem(TOKEN_KEY);
export const setToken = (t) => localStorage.setItem(TOKEN_KEY, t);
export const clearToken = () => localStorage.removeItem(TOKEN_KEY);
export const isAuthenticated = () => Boolean(getToken());

const authHeaders = () => {
  const t = getToken();
  return t ? { Authorization: `Bearer ${t}` } : {};
};

// ── helpers ──────────────────────────────────────────────────────────────────
const json = (r) => {
  if (r.status === 401) {
    // Session expired/missing: drop the token and let App's guard route to /login.
    clearToken();
    window.dispatchEvent(new CustomEvent('devflow:unauthorized'));
    throw new Error('HTTP 401');
  }
  if (!r.ok) throw new Error(`HTTP ${r.status}`);
  return r.status === 204 ? null : r.json();
};
const post = (url, body) => fetch(url, { method: 'POST',   headers: { 'Content-Type': 'application/json', ...authHeaders() }, body: JSON.stringify(body) }).then(json);
const put  = (url, body) => fetch(url, { method: 'PUT',    headers: { 'Content-Type': 'application/json', ...authHeaders() }, body: JSON.stringify(body) }).then(json);
const del  = (url)       => fetch(url, { method: 'DELETE', headers: { ...authHeaders() } }).then(json);
const patch= (url)       => fetch(url, { method: 'PATCH', headers: { ...authHeaders() } }).then(json);
const get  = (url)       => fetch(url, { headers: { ...authHeaders() } }).then(json);

// ── Health ────────────────────────────────────────────────────────────────────
export const getUserHealth    = () => fetch('/health/user').then(r => r.json()).catch(() => ({ status: 'unhealthy' }));
export const getProductHealth = () => fetch('/health/product').then(r => r.json()).catch(() => ({ status: 'unhealthy' }));

// ── Auth ────────────────────────────────────────────────────────────────────
export const login = (username, password) => post('/api/v1/auth/login', { username, password });

// ── Users ─────────────────────────────────────────────────────────────────────
export const getUsers    = (skip = 0, limit = 50)     => get(`/api/v1/users/?skip=${skip}&limit=${limit}`);
export const createUser  = (data)                      => post('/api/v1/users/', data);
export const updateUser  = (id, data)                  => put(`/api/v1/users/${id}`, data);
export const deleteUser  = (id)                        => del(`/api/v1/users/${id}`);

// ── Products ──────────────────────────────────────────────────────────────────
export const getProducts    = (skip = 0, limit = 50, cat = '') => get(`/api/v1/products/?skip=${skip}&limit=${limit}${cat ? '&category=' + cat : ''}`);
export const createProduct  = (data)                             => post('/api/v1/products/', data);
export const updateProduct  = (id, data)                         => put(`/api/v1/products/${id}`, data);
export const adjustStock    = (id, delta)                        => patch(`/api/v1/products/${id}/stock?delta=${delta}`);
export const deleteProduct  = (id)                               => del(`/api/v1/products/${id}`);
