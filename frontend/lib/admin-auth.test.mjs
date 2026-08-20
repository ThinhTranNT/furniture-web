import assert from 'node:assert/strict';
import { AdminAuthError, requireAdmin } from './admin-auth.mjs';

const previous = {
  username: process.env.ADMIN_USERNAME,
  password: process.env.ADMIN_PASSWORD,
  passwordFile: process.env.ADMIN_PASSWORD_FILE,
};

try {
  delete process.env.ADMIN_PASSWORD_FILE;
  delete process.env.ADMIN_USERNAME;
  delete process.env.ADMIN_PASSWORD;
  assert.throws(() => requireAdmin(null), (error) => error instanceof AdminAuthError && error.status === 503);

  process.env.ADMIN_USERNAME = 'catalog-admin';
  process.env.ADMIN_PASSWORD = 'a-long-random-password';
  assert.throws(() => requireAdmin('Basic invalid'), (error) => error instanceof AdminAuthError && error.status === 401);
  assert.doesNotThrow(() => requireAdmin(`Basic ${Buffer.from('catalog-admin:a-long-random-password').toString('base64')}`));
  console.log('admin auth check passed');
} finally {
  for (const [name, value] of Object.entries({
    ADMIN_USERNAME: previous.username,
    ADMIN_PASSWORD: previous.password,
    ADMIN_PASSWORD_FILE: previous.passwordFile,
  })) {
    if (value === undefined) delete process.env[name];
    else process.env[name] = value;
  }
}
