import test from 'node:test';
import assert from 'node:assert/strict';
import { buildHealthPayload } from './health';

test('buildHealthPayload returns ok status and service metadata', () => {
  const fixedDate = new Date('2026-11-26T12:00:00.000Z');
  const payload = buildHealthPayload('test', fixedDate);

  assert.equal(payload.status, 'ok');
  assert.equal(payload.service, 'nivesh-rakshak');
  assert.equal(payload.version, '0.2.0');
  assert.equal(payload.phase, 'phase-2');
  assert.equal(payload.environment, 'test');
  assert.equal(payload.timestamp, '2026-11-26T12:00:00.000Z');
});
