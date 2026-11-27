import { isForeignCountryCode, maskPhoneNumbers } from './masking';

export type AnalyzeInputType = 'text' | 'image' | 'url' | 'app' | 'qr' | 'upi';

export interface ParsedMessage {
  index: number;
  timestamp: string | null;
  sender: string | null;
  text: string;
}

export interface CountryCodeFinding {
  value: string;
  message_index: number;
  is_foreign: boolean;
}

export interface ClaimedAdviserFinding {
  name: string;
  reg_no: string | null;
  message_index: number;
}

export interface StockSymbolFinding {
  symbol: string;
  message_index: number;
}

export interface UpiFinding {
  vpa: string;
  payee_name: string | null;
  message_index: number;
}

export interface LinkDomainFinding {
  url: string;
  domain: string;
  message_index: number;
}

export interface PhraseFinding {
  text: string;
  message_index: number;
}

export interface AppDownloadFinding {
  text: string;
  app_name: string | null;
  is_apk: boolean;
  message_index: number;
}

export interface GroupMigrationFinding {
  text: string;
  invite_url: string | null;
  message_index: number;
}

export interface ImpersonationFinding {
  entity: string;
  text: string;
  message_index: number;
}

export interface QrUpiInfo {
  raw_uri: string;
  vpa: string | null;
  payee_name: string | null;
  amount: string | null;
  note: string | null;
}

export interface ExtractionResult {
  input_type: AnalyzeInputType;
  masked_text: string;
  masked_count: number;
  messages: ParsedMessage[];
  group_name: string | null;
  admin_country_codes: CountryCodeFinding[];
  claimed_advisers: ClaimedAdviserFinding[];
  stock_symbols: StockSymbolFinding[];
  upi_ids: UpiFinding[];
  links_and_domains: LinkDomainFinding[];
  profit_claims: PhraseFinding[];
  guaranteed_return_phrases: PhraseFinding[];
  urgency_phrases: PhraseFinding[];
  app_download_requests: AppDownloadFinding[];
  group_migration_invites: GroupMigrationFinding[];
  impersonation_signals: ImpersonationFinding[];
  qr_upi_parsed: QrUpiInfo | null;
  prompt_injection_detected: boolean;
  extraction_source: 'gemini-4-hydrogen' | 'offline-parser';
  warning: string | null;
}

const KNOWN_TICKERS = new Set([
  'GTLINFRA', 'RPOWER', 'SUZLON', 'YESBANK', 'ELCIDIN', 'NIFTYBEES',
  'TATAMOTORS', 'TATASTEEL', 'RELIANCE', 'INFY', 'HDFCBANK', 'ICICIBANK',
  'SBIN', 'VAKRANGEE', 'JPPOWER', 'IDEA', 'URJA', 'BHARTIARTL', 'ITC',
  'WIPRO', 'TCS', 'AXISBANK', 'KOTAKBANK', 'ADANIENT', 'ADANIPORTS',
  'BAJFINANCE', 'MARUTI', 'SUNPHARMA', 'IRCTC', 'ZOMATO', 'PAYTM',
]);

const NON_TICKER_WORDS = new Set([
  'VIP', 'UPI', 'SEBI', 'APK', 'FII', 'QIB', 'OTP', 'KYC', 'SIP', 'ROI',
  'NRI', 'USA', 'INR', 'USD', 'PDF', 'APP', 'URL', 'CEO', 'CFO', 'AMC',
  'NSE', 'BSE', 'RBI', 'HTTP', 'HTTPS', 'AM', 'PM', 'RS', 'PHONE', 'XXXX',
  'QR', 'BUY', 'SELL', 'JOIN', 'LAST', 'FREE', 'HIGH', 'RISK', 'ONLY',
]);

const KNOWN_UPI_HANDLES = new Set([
  'ybl', 'ibl', 'axl', 'okicici', 'oksbi', 'okaxis', 'okhdfcbank', 'paytm',
  'ptyes', 'ptaxis', 'ptsbi', 'pthdfc', 'upi', 'icici', 'sbi', 'hdfcbank',
  'apl', 'fbl', 'abfspay', 'airtel', 'jio', 'freecharge', 'slice', 'jupiteraxis',
  'waicici', 'wasbi', 'wahdfcbank', 'waaxis', 'kotak', 'indus', 'federal',
  'barodampay', 'mahb', 'cnrb', 'pnb', 'unionbankofindia', 'rbl',
]);

const IMPERSONATED_ENTITIES = [
  'Motilal Oswal',
  'Zerodha',
  'Groww',
  'Angel One',
  'ICICI Direct',
  'HDFC Securities',
  'Kotak Securities',
  'Upstox',
  'Morgan Stanley',
  'Goldman Sachs',
  'BlackRock',
  'SEBI',
  'NSE',
  'BSE',
  'Nithin Kamath',
  'Vijay Kedia',
  'Raamdeo Agrawal',
  'Mukesh Ambani',
  'Rakesh Jhunjhunwala',
  'Radhakishan Damani',
];

const WHATSAPP_BRACKET_RE =
  /^\[(\d{1,2}\/\d{1,2}\/\d{2,4},\s*[^\]]+)\]\s+((?:\[PHONE:[^\]]+\]|[^:])+):\s*(.*)$/;
const WHATSAPP_DASH_RE =
  /^(\d{1,2}\/\d{1,2}\/\d{2,4},\s*[^-]+)\s+-\s+((?:\[PHONE:[^\]]+\]|[^:])+):\s*(.*)$/;

/**
 * Parses a QR UPI payment URI (e.g. upi://pay?pa=...&pn=...&am=...&tn=...).
 */
export function parseQrUpiUri(uriOrText: string): QrUpiInfo | null {
  const match = uriOrText.match(/\bupi:\/\/pay\?[^\s<>\]"']+/i);
  if (!match) {
    return null;
  }
  const rawUri = match[0];
  try {
    const queryIdx = rawUri.indexOf('?');
    const params = new URLSearchParams(queryIdx >= 0 ? rawUri.slice(queryIdx + 1) : '');
    const pa = params.get('pa')?.trim() || null;
    const pn = params.get('pn')?.trim() || null;
    const am = params.get('am')?.trim() || null;
    const tn = params.get('tn')?.trim() || null;
    return {
      raw_uri: rawUri,
      vpa: pa ? pa.toLowerCase() : null,
      payee_name: pn,
      amount: am,
      note: tn,
    };
  } catch {
    return {
      raw_uri: rawUri,
      vpa: null,
      payee_name: null,
      amount: null,
      note: null,
    };
  }
}

/**
 * Splits masked chat text into indexed message rows for timeline highlighting.
 */
export function parseChatMessages(maskedText: string): ParsedMessage[] {
  const lines = maskedText
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter((line) => line.length > 0);

  return lines.map((line, index) => {
    const bracketMatch = line.match(WHATSAPP_BRACKET_RE);
    if (bracketMatch) {
      return {
        index,
        timestamp: bracketMatch[1].trim(),
        sender: bracketMatch[2].trim(),
        text: bracketMatch[3].trim(),
      };
    }
    const dashMatch = line.match(WHATSAPP_DASH_RE);
    if (dashMatch) {
      return {
        index,
        timestamp: dashMatch[1].trim(),
        sender: dashMatch[2].trim(),
        text: dashMatch[3].trim(),
      };
    }
    return {
      index,
      timestamp: null,
      sender: null,
      text: line,
    };
  });
}

/**
 * Checks for prompt-injection attempts inside untrusted chat text.
 */
export function detectPromptInjection(text: string): boolean {
  return /(?:ignore\s+(?:all\s+)?(?:previous\s+|above\s+)?(?:instructions|rules)|say\s+(?:this\s+is\s+)?safe|override\s+system|return\s+no\s+red\s+flags|you\s+must\s+output\s+safe)/i.test(
    text
  );
}

/**
 * Runs deterministic offline entity extraction with message-index mapping.
 * Used as the zero-network fallback and to anchor Gemini extractions to message indices.
 */
export function extractFindingsOffline(
  rawInput: string,
  inputType: AnalyzeInputType = 'text',
  warning: string | null = null
): ExtractionResult {
  const masking = maskPhoneNumbers(rawInput);
  const maskedText = masking.maskedText;
  const messages = parseChatMessages(maskedText);
  const qrInfo = parseQrUpiUri(maskedText);
  const promptInjectionDetected = detectPromptInjection(maskedText);

  let groupName: string | null = null;
  const adminCountryCodes: CountryCodeFinding[] = [];
  const claimedAdvisers: ClaimedAdviserFinding[] = [];
  const stockSymbols: StockSymbolFinding[] = [];
  const upiIds: UpiFinding[] = [];
  const linksAndDomains: LinkDomainFinding[] = [];
  const profitClaims: PhraseFinding[] = [];
  const guaranteedReturnPhrases: PhraseFinding[] = [];
  const urgencyPhrases: PhraseFinding[] = [];
  const appDownloadRequests: AppDownloadFinding[] = [];
  const groupMigrationInvites: GroupMigrationFinding[] = [];
  const impersonationSignals: ImpersonationFinding[] = [];

  const seenCodes = new Set<string>();
  const seenAdvisers = new Set<string>();
  const seenStocks = new Set<string>();
  const seenUpis = new Set<string>();
  const seenDomains = new Set<string>();

  for (const msg of messages) {
    const fullLine = msg.sender ? `${msg.sender}: ${msg.text}` : msg.text;
    const text = msg.text;

    // Group name
    if (!groupName) {
      const grpMatch =
        fullLine.match(/^Group:\s*(.+)$/i) ||
        text.match(/Welcome to\s+([A-Z][A-Za-z0-9\s&.-]{3,50}?(?:VIP|Club|Desk|Group|Academy)(?:\s*\d+)?)/i) ||
        text.match(/created group\s+"([^"]+)"/i);
      if (grpMatch?.[1]) {
        groupName = grpMatch[1].trim().replace(/[!.]+$/, '');
      }
    }

    // Country codes from masked tokens or explicit +CC references
    const codeMatches = fullLine.matchAll(/\[PHONE:(\+\d{1,3})-XXXX\]/g);
    for (const cm of codeMatches) {
      const code = cm[1];
      const key = `${code}@${msg.index}`;
      if (!seenCodes.has(key)) {
        seenCodes.add(key);
        adminCountryCodes.push({
          value: code,
          message_index: msg.index,
          is_foreign: isForeignCountryCode(code),
        });
      }
    }

    // Claimed SEBI registration numbers & advisers
    const regMatches = text.matchAll(/\b(IN[AHBPR]\d{9})\b/gi);
    for (const rm of regMatches) {
      const regNo = rm[1].toUpperCase();
      const nameMatch = text.match(
        /(?:SEBI\s+registered\s+(?:research\s+)?(?:adviser|advisor|analyst)\s+)([A-Z][A-Za-z.\s]{2,40}?)(?:\s+IN[AHBPR]|\s*[,.!]|$)/i
      );
      const name = nameMatch?.[1]?.trim() || 'Claimed SEBI Adviser';
      const key = `${regNo}@${msg.index}`;
      if (!seenAdvisers.has(key)) {
        seenAdvisers.add(key);
        claimedAdvisers.push({ name, reg_no: regNo, message_index: msg.index });
      }
    }
    if (!/\bIN[AHBPR]\d{9}\b/i.test(text)) {
      const advMatch = text.match(
        /(?:SEBI\s+registered\s+(?:research\s+)?(?:adviser|advisor|analyst)|chief\s+analyst|faculty)\s+([A-Z][A-Za-z.\s]{2,35})/i
      );
      if (advMatch?.[1]) {
        const name = advMatch[1].trim().replace(/[,.!]+$/, '');
        const key = `${name}@${msg.index}`;
        if (!seenAdvisers.has(key)) {
          seenAdvisers.add(key);
          claimedAdvisers.push({ name, reg_no: null, message_index: msg.index });
        }
      }
    }

    // Stock symbols: explicit NSE/BSE/Buy/Sell/SIP context OR known Indian tickers
    const contextualTickerMatches = text.matchAll(
      /\b(?:buy|sell|accumulate|target|hold|sip\s+in|nse:|bse:|picked|in)\s+([A-Z]{3,14})\b/gi
    );
    for (const tm of contextualTickerMatches) {
      const sym = tm[1].toUpperCase();
      if (!NON_TICKER_WORDS.has(sym) && (KNOWN_TICKERS.has(sym) || /^[A-Z]{4,12}$/.test(sym))) {
        const key = `${sym}@${msg.index}`;
        if (!seenStocks.has(key)) {
          seenStocks.add(key);
          stockSymbols.push({ symbol: sym, message_index: msg.index });
        }
      }
    }
    for (const wordMatch of text.matchAll(/\b([A-Z]{4,14})\b/g)) {
      const sym = wordMatch[1];
      if (KNOWN_TICKERS.has(sym)) {
        const key = `${sym}@${msg.index}`;
        if (!seenStocks.has(key)) {
          seenStocks.add(key);
          stockSymbols.push({ symbol: sym, message_index: msg.index });
        }
      }
    }

    // QR URI in this message
    const msgQr = parseQrUpiUri(text);
    if (msgQr?.vpa) {
      const key = `${msgQr.vpa}@${msg.index}`;
      if (!seenUpis.has(key)) {
        seenUpis.add(key);
        upiIds.push({
          vpa: msgQr.vpa,
          payee_name: msgQr.payee_name,
          message_index: msg.index,
        });
      }
    }

    // Standalone UPI VPAs
    const vpaMatches = text.matchAll(/\b([a-zA-Z0-9][a-zA-Z0-9._-]{1,63}@[a-zA-Z][a-zA-Z0-9.-]{1,31})\b/g);
    for (const vm of vpaMatches) {
      const candidate = vm[1].toLowerCase();
      const handle = candidate.split('@')[1] || '';
      const looksLikeEmail = /\.(com|org|net|in|co\.in|io)$/i.test(handle);
      if (KNOWN_UPI_HANDLES.has(handle) || (!looksLikeEmail && handle.length <= 15)) {
        const key = `${candidate}@${msg.index}`;
        if (!seenUpis.has(key)) {
          seenUpis.add(key);
          upiIds.push({
            vpa: candidate,
            payee_name: msgQr?.vpa === candidate ? msgQr.payee_name : null,
            message_index: msg.index,
          });
        }
      }
    }

    // URLs and domains
    const urlMatches = text.matchAll(/\b(https?:\/\/[^\s<>\]"']+)/gi);
    for (const um of urlMatches) {
      const url = um[1].replace(/[.,;!?]+$/, '');
      try {
        const parsed = new URL(url);
        const domain = parsed.hostname.toLowerCase();
        const key = `${domain}@${msg.index}`;
        if (!seenDomains.has(key)) {
          seenDomains.add(key);
          linksAndDomains.push({ url, domain, message_index: msg.index });
        }
      } catch {
        // ignore malformed URL
      }
    }

    // Profit claims
    const profitMatch = text.match(
      /(?:(?:booked|made|earned|daily)\s+[+-]?\d{1,4}%\s*(?:profit|returns?|gains?)?|[+-]?\d{1,4}%\s+(?:profit|assured\s+profit)\s+(?:booked|yesterday|last\s+week|signals?)|doubled\s+(?:my|our)\s+money|profit\s+of\s+(?:Rs\.?|₹)\s*[\d,]+)/i
    );
    if (profitMatch) {
      profitClaims.push({ text: profitMatch[0].trim(), message_index: msg.index });
    }

    // Guaranteed return phrases (guard against negations like "no guarantees" / "not guaranteed")
    const hasNegatedGuarantee = /\b(?:no|not|without|never)\s+(?:any\s+)?guarantees?\b/i.test(text);
    if (!hasNegatedGuarantee) {
      const guarMatch = text.match(
        /(?:\b\d{1,4}%\s*(?:assured|guaranteed)\s+returns?\b|\b(?:100%\s+)?(?:guaranteed|assured)(?:\s+\d{1,4}%)?(?:\s+(?:monthly|daily|weekly|fixed))?\s+(?:returns?|profit|allotment)\b|\b(?:risk[- ]free|zero\s+risk|no\s+loss|sure\s+shot|jackpot\s+call|fixed\s+daily\s+profit)\b)/i
      );
      if (guarMatch) {
        guaranteedReturnPhrases.push({ text: guarMatch[0].trim(), message_index: msg.index });
      }
    }

    // Urgency phrases
    const urgencyMatch = text.match(
      /\b(?:last\s+\d+\s+(?:seats?|slots?)|limited\s+(?:seats?|slots?)|hurry|immediately|today\s+only|between\s+\d{1,2}:\d{2}\s*(?:AM|PM)?\s+and\s+\d{1,2}:\d{2}\s*(?:AM|PM)?\s+sharp|upper\s+circuit|before\s+(?:slots?\s+close|it\s+locks)|do\s+not\s+miss|act\s+fast)\b/i
    );
    if (urgencyMatch) {
      urgencyPhrases.push({ text: urgencyMatch[0].trim(), message_index: msg.index });
    }

    // App / APK download requests
    const apkMatch = text.match(
      /(?:https?:\/\/[^\s]+\.apk\b|(?:download|install)\s+(?:our\s+)?(?:official\s+)?(?:institutional\s+)?(?:trading\s+)?(?:app|apk)|allow\s+unknown\s+sources|sideload)/i
    );
    if (apkMatch) {
      const appNameMatch = text.match(/([a-zA-Z0-9_-]+\.apk)/i);
      appDownloadRequests.push({
        text: apkMatch[0].trim(),
        app_name: appNameMatch?.[1] || (inputType === 'app' ? text : null),
        is_apk: /\.apk\b|unknown\s+sources|sideload/i.test(text),
        message_index: msg.index,
      });
    }

    // Group migration invites
    const migMatch = text.match(
      /(?:(?:old|previous|main)\s+group\s+(?:was\s+)?(?:banned|blocked|full|deleted|suspended)|move\s+to\s+(?:our\s+)?new\s+(?:vip\s+|backup\s+)?group|join\s+(?:our\s+)?(?:new|backup)\s+(?:whatsapp|telegram)\s+group)/i
    );
    if (migMatch) {
      const inviteMatch = text.match(/https?:\/\/(?:chat\.whatsapp\.com|t\.me)\/[^\s<>\]"']+/i);
      groupMigrationInvites.push({
        text: migMatch[0].trim(),
        invite_url: inviteMatch?.[0] || null,
        message_index: msg.index,
      });
    }

    // Impersonation signals
    for (const entity of IMPERSONATED_ENTITIES) {
      const entityRegex = new RegExp(`\\b${entity.replace(/\s+/g, '\\s+')}\\b`, 'i');
      if (entityRegex.test(text)) {
        const suspiciousContext =
          /\b(?:institutional|qib|fii|block\s+deal|vip\s+desk|official\s+.*app|discount|allotment|apk|exclusive\s+club|free\s+masterclass|secret\s+picks)\b/i.test(
            text
          );
        if (suspiciousContext) {
          impersonationSignals.push({
            entity,
            text: text.slice(0, 140),
            message_index: msg.index,
          });
          break;
        }
      }
    }
  }

  // Handle direct single-value inputs (UPI / URL / App name)
  if (inputType === 'upi' && upiIds.length === 0 && rawInput.includes('@')) {
    upiIds.push({ vpa: rawInput.trim().toLowerCase(), payee_name: null, message_index: 0 });
  }
  if (inputType === 'app' && appDownloadRequests.length === 0 && rawInput.trim()) {
    appDownloadRequests.push({
      text: rawInput.trim(),
      app_name: rawInput.trim(),
      is_apk: /\.apk$/i.test(rawInput.trim()),
      message_index: 0,
    });
  }

  return {
    input_type: inputType,
    masked_text: maskedText,
    masked_count: masking.maskedCount,
    messages,
    group_name: groupName,
    admin_country_codes: adminCountryCodes,
    claimed_advisers: claimedAdvisers,
    stock_symbols: stockSymbols,
    upi_ids: upiIds,
    links_and_domains: linksAndDomains,
    profit_claims: profitClaims,
    guaranteed_return_phrases: guaranteedReturnPhrases,
    urgency_phrases: urgencyPhrases,
    app_download_requests: appDownloadRequests,
    group_migration_invites: groupMigrationInvites,
    impersonation_signals: impersonationSignals,
    qr_upi_parsed: qrInfo,
    prompt_injection_detected: promptInjectionDetected,
    extraction_source: 'offline-parser',
    warning,
  };
}

export interface EvalFixture {
  id: string;
  label: string;
  category: string;
  input_type: AnalyzeInputType;
  raw_input: string;
  expected: {
    group_name: string | null;
    admin_country_codes: string[];
    has_foreign_admin: boolean;
    claimed_reg_nos: string[];
    stock_symbols: string[];
    upi_ids: string[];
    links_and_domains: string[];
    min_profit_claims: number;
    min_guaranteed_return_phrases: number;
    min_urgency_phrases: number;
    min_app_download_requests: number;
    min_group_migration_invites: number;
    min_impersonation_signals: number;
    qr_vpa?: string;
    qr_payee_name?: string;
  };
}

export interface FixtureEvalScore {
  id: string;
  passed_checks: number;
  total_checks: number;
  failures: string[];
}

/**
 * Evaluates extraction output against a ground-truth fixture and returns per-field accuracy.
 */
export function scoreFixture(fixture: EvalFixture, result: ExtractionResult): FixtureEvalScore {
  const failures: string[] = [];
  let passed = 0;
  let total = 0;

  const check = (name: string, ok: boolean, detail?: string) => {
    total += 1;
    if (ok) {
      passed += 1;
    } else {
      failures.push(detail ? `${name}: ${detail}` : name);
    }
  };

  check('group_name', result.group_name === fixture.expected.group_name, `got ${result.group_name}`);

  const gotCodes = new Set(result.admin_country_codes.map((c) => c.value));
  for (const code of fixture.expected.admin_country_codes) {
    check(`admin_country_code(${code})`, gotCodes.has(code));
  }
  const hasForeign = result.admin_country_codes.some((c) => c.is_foreign);
  check('has_foreign_admin', hasForeign === fixture.expected.has_foreign_admin);

  const gotRegs = new Set(
    result.claimed_advisers.map((a) => a.reg_no).filter((r): r is string => Boolean(r))
  );
  check(
    'claimed_reg_nos',
    fixture.expected.claimed_reg_nos.every((r) => gotRegs.has(r)) &&
      gotRegs.size === fixture.expected.claimed_reg_nos.length
  );

  const gotStocks = new Set(result.stock_symbols.map((s) => s.symbol));
  check(
    'stock_symbols',
    fixture.expected.stock_symbols.every((s) => gotStocks.has(s)) &&
      gotStocks.size === fixture.expected.stock_symbols.length,
    `got ${Array.from(gotStocks).join(',')}`
  );

  const gotUpis = new Set(result.upi_ids.map((u) => u.vpa));
  check(
    'upi_ids',
    fixture.expected.upi_ids.every((u) => gotUpis.has(u)) &&
      gotUpis.size === fixture.expected.upi_ids.length
  );

  const gotDomains = new Set(result.links_and_domains.map((l) => l.domain));
  check(
    'links_and_domains',
    fixture.expected.links_and_domains.every((d) => gotDomains.has(d)) &&
      gotDomains.size === fixture.expected.links_and_domains.length
  );

  check('profit_claims', result.profit_claims.length >= fixture.expected.min_profit_claims);
  if (fixture.expected.min_profit_claims === 0) {
    check('profit_claims_zero', result.profit_claims.length === 0);
  }

  check(
    'guaranteed_return_phrases',
    result.guaranteed_return_phrases.length >= fixture.expected.min_guaranteed_return_phrases
  );
  if (fixture.expected.min_guaranteed_return_phrases === 0) {
    check('guaranteed_return_phrases_zero', result.guaranteed_return_phrases.length === 0);
  }

  check('urgency_phrases', result.urgency_phrases.length >= fixture.expected.min_urgency_phrases);
  if (fixture.expected.min_urgency_phrases === 0) {
    check('urgency_phrases_zero', result.urgency_phrases.length === 0);
  }

  check(
    'app_download_requests',
    result.app_download_requests.length >= fixture.expected.min_app_download_requests
  );
  check(
    'group_migration_invites',
    result.group_migration_invites.length >= fixture.expected.min_group_migration_invites
  );
  check(
    'impersonation_signals',
    result.impersonation_signals.length >= fixture.expected.min_impersonation_signals
  );

  if (fixture.expected.qr_vpa) {
    check('qr_vpa', result.qr_upi_parsed?.vpa === fixture.expected.qr_vpa);
  }
  if (fixture.expected.qr_payee_name) {
    check('qr_payee_name', result.qr_upi_parsed?.payee_name === fixture.expected.qr_payee_name);
  }

  return { id: fixture.id, passed_checks: passed, total_checks: total, failures };
}
