// ── helpers ──────────────────────────────────────────────────────────────────
const json = (r) => { if (!r.ok) throw new Error(`HTTP ${r.status}`); return r.status === 204 ? null : r.json(); };
const post = (url, body) => fetch(url, { method: 'POST',   headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }).then(json);
const put  = (url, body) => fetch(url, { method: 'PUT',    headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }).then(json);
const del  = (url)       => fetch(url, { method: 'DELETE' }).then(json);
const patch= (url)       => fetch(url, { method: 'PATCH'  }).then(json);
const get  = (url)       => fetch(url).then(json);

// ── Health ────────────────────────────────────────────────────────────────────
export const getUserHealth    = () => fetch('/health/user').then(r => r.json()).catch(() => ({ status: 'unhealthy' }));
export const getProductHealth = () => fetch('/health/product').then(r => r.json()).catch(() => ({ status: 'unhealthy' }));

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
