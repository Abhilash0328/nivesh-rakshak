import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { extractFindingsOffline } from './extractor';
import { buildVerdictFromExtraction } from './verdictEngine';

test('buildVerdictFromExtraction flags scam as HIGH_RISK with citations and masked complaints', () => {
  const ext = extractFindingsOffline(
    '[25/11/26, 09:15] +44 7700 900123: Guaranteed 300% assured returns! Pay 9876543210@ybl.',
    'text'
  );
  const res = buildVerdictFromExtraction(ext, 'kn');
  assert.equal(res.verdict, 'HIGH_RISK');
  assert.ok(res.flags.length >= 3);
  for (const f of res.flags) {
    assert.ok(f.source_url.startsWith('https://'));
    assert.ok(f.snapshot_date.length > 0);
  }
  assert.equal(res.explanation.language, 'kn');
  assert.ok(!res.complaints.cybercrime_1930.draft.includes('900123'));
  assert.ok(!res.complaints.cybercrime_1930.draft.includes('9876543210'));
});

test('buildVerdictFromExtraction returns NO_RED_FLAGS_FOUND and never outputs safe', () => {
  const ext = extractFindingsOffline(
    '[26/11/26, 20:05] +91 98450 12345: Continued my monthly SIP in NIFTYBEES on Zerodha. No guarantees.',
    'text'
  );
  const res = buildVerdictFromExtraction(ext, 'en');
  assert.equal(res.verdict, 'NO_RED_FLAGS_FOUND');
  assert.notEqual(res.verdict.toLowerCase(), 'safe');
  assert.ok(!res.explanation.badge.toLowerCase().includes('safe'));
});

test('PWA manifest, service worker, and offline scam-stage cache exist', () => {
  const pub = path.resolve(process.cwd(), 'public');
  assert.ok(fs.existsSync(path.join(pub, 'manifest.json')));
  assert.ok(fs.existsSync(path.join(pub, 'sw.js')));
  const stages = JSON.parse(fs.readFileSync(path.join(pub, 'offline-scam-stages.json'), 'utf-8'));
  assert.equal(stages.stages.length, 5);
});
