import { createHash, timingSafeEqual } from 'node:crypto';
import { readFileSync } from 'node:fs';

export class AdminAuthError extends Error {
  constructor(message, status) {
    super(message);
    this.name = 'AdminAuthError';
    this.status = status;
  }
}

export function readSecret(name) {
  const file = process.env[`${name}_FILE`];
  return file ? readFileSync(file, 'utf8').trimEnd() : process.env[name];
}

function digest(value) {
  return createHash('sha256').update(value).digest();
}

export function requireAdmin(authorization) {
  const username = process.env.ADMIN_USERNAME;
  const password = readSecret('ADMIN_PASSWORD');
  if (!username || !password) {
    throw new AdminAuthError('Admin authentication is not configured', 503);
  }

  const expected = `Basic ${Buffer.from(`${username}:${password}`).toString('base64')}`;
  if (!timingSafeEqual(digest(authorization || ''), digest(expected))) {
    throw new AdminAuthError('Authentication required', 401);
  }
}
