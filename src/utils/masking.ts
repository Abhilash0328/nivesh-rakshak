export interface MaskingResult {
  maskedText: string;
  maskedCount: number;
  detectedCountryCodes: string[];
  foreignCountryCodes: string[];
  preservedUpiIds: string[];
}

// ITU E.164 dialing codes ordered cleanly (3-digit, 2-digit, 1-digit) for accurate prefix matching
// even when numbers have no spaces (e.g., +919876543210 or +971501234567).
const E164_PREFIXES = [
  // 3-digit codes common in Asia / Middle East / Africa / Europe
  '971', '974', '973', '968', '966', '965', '962', '961', '960',
  '977', '975', '880', '852', '853', '855', '856', '886',
  '234', '254', '255', '256', '233', '212', '213', '216',
  '351', '353', '358', '380', '420', '421',
  // 2-digit codes
  '91', '92', '93', '94', '95', '98',
  '81', '82', '84', '86',
  '60', '61', '62', '63', '64', '65', '66',
  '44', '49', '48', '47', '46', '45', '43', '41', '40',
  '39', '34', '33', '32', '31', '30',
  '55', '54', '52', '51', '27', '20',
  // 1-digit codes
  '1', '7',
].sort((a, b) => b.length - a.length);

const E164_ALT = E164_PREFIXES.join('|');
const INTL_PHONE_REGEX = new RegExp(
  `(?<![\\w+])\\+(${E164_ALT})(?:[\\s.-]?\\(?\\d{2,5}\\)?){1,4}(?:[\\s.-]?\\d{2,6})(?!\\d)`,
  'g'
);
const INDIAN_LOCAL_MOBILE_REGEX = /(?<!\d)(?:0)?([6-9]\d{4}[\s-]?\d{5})(?!\d)/g;

const URL_REGEX = /\bhttps?:\/\/[^\s<>\]"']+/gi;
const UPI_URI_REGEX = /\bupi:\/\/pay\?[^\s<>\]"']+/gi;
const UPI_VPA_REGEX = /\b[a-zA-Z0-9][a-zA-Z0-9._-]{1,63}@[a-zA-Z][a-zA-Z0-9.-]{1,31}\b/g;

/**
 * Masks phone numbers in-browser before any network upload while keeping only
 * the dialing code (e.g., +91, +44, +1) and preserving UPI payment VPAs and URLs.
 */
export function maskPhoneNumbers(input: string): MaskingResult {
  if (!input) {
    return {
      maskedText: '',
      maskedCount: 0,
      detectedCountryCodes: [],
      foreignCountryCodes: [],
      preservedUpiIds: [],
    };
  }

  const protectedTokens: string[] = [];
  const preservedUpiIds = new Set<string>();

  const protect = (match: string, isUpi = false): string => {
    if (isUpi) {
      preservedUpiIds.add(match.toLowerCase());
    }
    const idx = protectedTokens.length;
    protectedTokens.push(match);
    return `__NR_PROTECTED_${idx}__`;
  };

  // 1. Protect already-masked tokens, UPI URIs, URLs, and email/UPI VPAs
  let working = input.replace(/\[PHONE:(\+\d{1,3})-XXXX\]/g, (m) => protect(m));
  working = working.replace(UPI_URI_REGEX, (m) => {
    const paMatch = m.match(/(?:^|[?&])pa=([^&\s]+)/i);
    if (paMatch?.[1]) {
      preservedUpiIds.add(decodeURIComponent(paMatch[1]).toLowerCase());
    }
    return protect(m);
  });
  working = working.replace(URL_REGEX, (m) => protect(m));
  working = working.replace(UPI_VPA_REGEX, (m) => protect(m, true));

  const detectedCodes = new Set<string>();
  let maskedCount = 0;

  // Preserve country codes already present from idempotent [PHONE:+CC-XXXX] tokens
  for (const token of protectedTokens) {
    const existing = token.match(/^\[PHONE:(\+\d{1,3})-XXXX\]$/);
    if (existing?.[1]) {
      detectedCodes.add(existing[1]);
    }
  }

  // 2. Mask international phone numbers (+CC ...)
  working = working.replace(INTL_PHONE_REGEX, (fullMatch, code: string) => {
    const digitsOnly = fullMatch.replace(/\D/g, '');
    // Require at least 8 total digits (country code + subscriber number) to avoid false positives on short percentages/numbers
    if (digitsOnly.length < 8 || digitsOnly.length > 15) {
      return fullMatch;
    }
    const normalizedCode = `+${code}`;
    detectedCodes.add(normalizedCode);
    maskedCount += 1;
    return `[PHONE:${normalizedCode}-XXXX]`;
  });

  // 3. Mask unprefixed 10-digit Indian mobile numbers (e.g., 9876543210 or 098765 43210)
  working = working.replace(INDIAN_LOCAL_MOBILE_REGEX, (fullMatch) => {
    const digitsOnly = fullMatch.replace(/\D/g, '');
    if (digitsOnly.length !== 10 && digitsOnly.length !== 11) {
      return fullMatch;
    }
    detectedCodes.add('+91');
    maskedCount += 1;
    return '[PHONE:+91-XXXX]';
  });

  // 4. Restore protected tokens (VPAs, URLs, UPI URIs, existing masked tokens)
  const maskedText = working.replace(/__NR_PROTECTED_(\d+)__/g, (_m, idxStr: string) => {
    const idx = Number(idxStr);
    return protectedTokens[idx] ?? '';
  });

  const detectedList = Array.from(detectedCodes).sort();
  const foreignList = detectedList.filter((code) => code !== '+91');

  return {
    maskedText,
    maskedCount,
    detectedCountryCodes: detectedList,
    foreignCountryCodes: foreignList,
    preservedUpiIds: Array.from(preservedUpiIds).sort(),
  };
}

/**
 * Checks whether a dialing code is non-Indian (a common WhatsApp investment scam signal).
 */
export function isForeignCountryCode(code: string): boolean {
  const normalized = code.trim();
  return normalized.startsWith('+') && normalized !== '+91';
}
