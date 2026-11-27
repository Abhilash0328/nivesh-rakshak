import 'dotenv/config';
import express from 'express';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import type { AnalyzeInputType } from './src/utils/extractor.ts';
import { extractWithGeminiOrFallback } from './src/utils/geminiExtractor.ts';
import { buildHealthPayload } from './src/utils/health.ts';
import type { AppLanguage } from './src/utils/i18n.ts';
import { buildVerdictFromExtraction } from './src/utils/verdictEngine.ts';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const VALID_INPUT_TYPES = new Set<AnalyzeInputType>([
  'text',
  'image',
  'url',
  'app',
  'qr',
  'upi',
]);

const VALID_LANGUAGES = new Set<AppLanguage>(['en', 'hi', 'kn']);

function loadLocalReferenceStatus() {
  const dataDir = path.resolve(__dirname, 'data');
  const files = [
    'sebi_intermediaries.json',
    'nse_bse_surveillance.json',
    'sebi_warnings.json',
    'scam_domains.json',
    'upi_psp_handles.json',
    'stock_profiles.json',
  ];
  const datasets = [];
  for (const file of files) {
    const full = path.join(dataDir, file);
    if (!fs.existsSync(full)) continue;
    try {
      const parsed = JSON.parse(fs.readFileSync(full, 'utf-8')) as {
        metadata?: Record<string, unknown>;
        records?: unknown[];
        handles?: Record<string, unknown>;
      };
      const meta = parsed.metadata ?? {};
      const count = Array.isArray(parsed.records)
        ? parsed.records.length
        : Object.keys(parsed.handles ?? {}).length;
      datasets.push({
        dataset_name: String(meta.dataset_name ?? file),
        source_name: String(meta.source_name ?? file),
        source_url: String(meta.source_url ?? 'https://www.sebi.gov.in/'),
        snapshot_date: String(meta.snapshot_date ?? '2026-11-27'),
        is_seeded_snapshot: Boolean(meta.is_seeded_snapshot ?? true),
        record_count: count,
      });
    } catch {
      // Skip malformed files
    }
  }
  return { datasets };
}

/**
 * Creates and configures the Express application for Nivesh Rakshak.
 * Proxies to FastAPI when BACKEND_URL is reachable, with full deterministic fallback.
 * Never logs raw chat content or unmasked PII.
 */
export async function createServer() {
  const app = express();
  app.disable('x-powered-by');
  app.use(express.json({ limit: '6mb' }));

  const backendUrl = process.env.BACKEND_URL || 'http://127.0.0.1:8000';

  app.get('/health', (_req, res) => {
    res.status(200).json(buildHealthPayload());
  });

  app.get('/api/health', (_req, res) => {
    res.status(200).json(buildHealthPayload());
  });

  app.get('/api/reference-status', async (_req, res) => {
    try {
      const upstream = await fetch(`${backendUrl}/reference-status`, {
        signal: AbortSignal.timeout(1500),
      });
      if (upstream.ok) {
        res.status(200).json(await upstream.json());
        return;
      }
    } catch {
      // Fall back to reading local data/ snapshots
    }
    res.status(200).json(loadLocalReferenceStatus());
  });

  const handleAnalyze = async (req: express.Request, res: express.Response) => {
    const body = (req.body ?? {}) as Record<string, unknown>;
    const rawType = typeof body.input_type === 'string' ? body.input_type : 'text';
    const inputType: AnalyzeInputType = VALID_INPUT_TYPES.has(rawType as AnalyzeInputType)
      ? (rawType as AnalyzeInputType)
      : 'text';
    const rawLang = typeof body.language === 'string' ? body.language : 'en';
    const language: AppLanguage = VALID_LANGUAGES.has(rawLang as AppLanguage)
      ? (rawLang as AppLanguage)
      : 'en';

    const textInput =
      typeof body.text === 'string'
        ? body.text
        : typeof body.url === 'string'
          ? body.url
          : typeof body.upi_id === 'string'
            ? body.upi_id
            : typeof body.qr_payload === 'string'
              ? body.qr_payload
              : typeof body.app_name === 'string'
                ? body.app_name
                : '';

    const imageBase64 = typeof body.image_base64 === 'string' ? body.image_base64 : undefined;
    const imageMimeType = typeof body.image_mime_type === 'string' ? body.image_mime_type : undefined;
    const useOfflineFallback = Boolean(body.use_offline_fallback);

    if (!textInput.trim() && !imageBase64) {
      res.status(400).json({
        error: 'Provide chat text, URL, UPI ID, QR payload, app name, or an image.',
      });
      return;
    }

    if (textInput.length > 100_000) {
      res.status(413).json({
        error: 'Input exceeds 100,000 character limit.',
      });
      return;
    }

    // Prefer FastAPI backend when available (full Phase 1-4 Python pipeline)
    try {
      const upstream = await fetch(`${backendUrl}/analyze`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
        signal: AbortSignal.timeout(8000),
      });
      if (upstream.ok) {
        res.status(200).json(await upstream.json());
        return;
      }
    } catch {
      // FastAPI not running locally; use built-in Gemini + deterministic TypeScript pipeline
    }

    try {
      const extracted = await extractWithGeminiOrFallback({
        rawInput: textInput,
        inputType,
        imageBase64,
        imageMimeType,
        useOfflineFallback,
      });
      const fullResult = buildVerdictFromExtraction(extracted, language);
      res.status(200).json(fullResult);
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Analysis failed';
      res.status(500).json({ error: message });
    }
  };

  app.post('/analyze', handleAnalyze);
  app.post('/api/analyze', handleAnalyze);

  const isProd = process.env.NODE_ENV === 'production';

  if (!isProd) {
    const { createServer: createViteServer } = await import('vite');
    const vite = await createViteServer({
      server: { middlewareMode: true },
      appType: 'spa',
    });
    app.use(vite.middlewares);
  } else {
    const distPath = path.resolve(__dirname, 'dist');
    if (fs.existsSync(distPath)) {
      app.use(express.static(distPath));
      app.get('*', (_req, res) => {
        res.sendFile(path.join(distPath, 'index.html'));
      });
    }
  }

  return app;
}

const port = Number(process.env.PORT || 3000);

createServer()
  .then((app) => {
    app.listen(port, '0.0.0.0', () => {
      console.log(`Nivesh Rakshak listening on http://0.0.0.0:${port}`);
    });
  })
  .catch((err) => {
    console.error('Failed to start server:', err);
    process.exit(1);
  });
