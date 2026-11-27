import test from 'node:test';
import assert from 'node:assert/strict';
import { isForeignCountryCode, maskPhoneNumbers } from './masking';

test('masks Indian and foreign phone numbers while keeping dialing codes', () => {
  const raw =
    '[12/11/26, 09:15] +44 7700 900123: Join VIP desk. Call +91 98765 43210 or +1 (415) 555-0192 or 9811122233.';
  const res = maskPhoneNumbers(raw);

  assert.equal(res.maskedCount, 4);
  assert.ok(!res.maskedText.includes('900123'));
  assert.ok(!res.maskedText.includes('98765'));
  assert.ok(!res.maskedText.includes('555-0192'));
  assert.ok(!res.maskedText.includes('9811122233'));
  assert.ok(res.maskedText.includes('[PHONE:+44-XXXX]'));
  assert.ok(res.maskedText.includes('[PHONE:+91-XXXX]'));
  assert.ok(res.maskedText.includes('[PHONE:+1-XXXX]'));
  assert.deepEqual(res.detectedCountryCodes, ['+1', '+44', '+91']);
  assert.deepEqual(res.foreignCountryCodes, ['+1', '+44']);
});

test('masks unspaced E.164 numbers accurately (+919876543210 and +971501234567)', () => {
  const res = maskPhoneNumbers('Admin +971501234567 and assistant +919876543210');
  assert.equal(res.maskedCount, 2);
  assert.equal(res.maskedText, 'Admin [PHONE:+971-XXXX] and assistant [PHONE:+91-XXXX]');
  assert.deepEqual(res.foreignCountryCodes, ['+971']);
});

test('preserves UPI payment VPAs including mobile-number VPAs and upi://pay URIs', () => {
  const raw =
    'Send Rs 25000 to 9876543210@ybl or arjun.desk@okicici or upi://pay?pa=9988776655@paytm&pn=AlphaDesk&am=5000';
  const res = maskPhoneNumbers(raw);

  assert.equal(res.maskedCount, 0);
  assert.equal(res.maskedText, raw);
  assert.deepEqual(res.preservedUpiIds, [
    '9876543210@ybl',
    '9988776655@paytm',
    'arjun.desk@okicici',
  ]);
});

test('is idempotent when run on already masked text', () => {
  const first = maskPhoneNumbers('Contact +44 7700 900123');
  const second = maskPhoneNumbers(first.maskedText);

  assert.equal(second.maskedText, first.maskedText);
  assert.equal(second.maskedCount, 0);
  assert.deepEqual(second.foreignCountryCodes, ['+44']);
});

test('isForeignCountryCode identifies non-+91 codes', () => {
  assert.equal(isForeignCountryCode('+91'), false);
  assert.equal(isForeignCountryCode('+44'), true);
  assert.equal(isForeignCountryCode('+1'), true);
});
