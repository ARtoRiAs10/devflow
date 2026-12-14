import { afterEach, describe, expect, it, vi } from 'vitest';
import { createUser, getProducts, getUserHealth } from './index';

function mockFetchOnce(ok, status, body) {
  global.fetch = vi.fn().mockResolvedValue({
    ok, status, json: async () => body,
  });
}

afterEach(() => vi.restoreAllMocks());

describe('api helpers', () => {
  it('createUser POSTs JSON to the users endpoint', async () => {
    mockFetchOnce(true, 201, { id: 1, email: 'a@b.com' });
    const out = await createUser({ email: 'a@b.com', username: 'alice' });
    expect(out.id).toBe(1);
    const [url, opts] = global.fetch.mock.calls[0];
    expect(url).toBe('/api/v1/users/');
    expect(opts.method).toBe('POST');
    expect(JSON.parse(opts.body)).toEqual({ email: 'a@b.com', username: 'alice' });
  });

  it('throws "HTTP <status>" on non-ok responses', async () => {
    mockFetchOnce(false, 500, {});
    await expect(getProducts()).rejects.toThrow('HTTP 500');
  });

  it('getUserHealth falls back to unhealthy when fetch fails', async () => {
    global.fetch = vi.fn().mockRejectedValue(new Error('network down'));
    await expect(getUserHealth()).resolves.toEqual({ status: 'unhealthy' });
  });
});
