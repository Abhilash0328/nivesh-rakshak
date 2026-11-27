export interface HealthPayload {
  status: 'ok';
  service: string;
  version: string;
  phase: string;
  environment: string;
  timestamp: string;
}

/**
 * Builds the deterministic Phase 0 health payload returned by GET /health.
 * Never logs or includes user chat content.
 */
export function buildHealthPayload(
  environment: string = process.env.ENVIRONMENT || 'development',
  now: Date = new Date()
): HealthPayload {
  return {
    status: 'ok',
    service: 'nivesh-rakshak',
    version: '0.2.0',
    phase: 'phase-2',
    environment,
    timestamp: now.toISOString(),
  };
}
