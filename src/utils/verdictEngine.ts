import type { ExtractionResult } from './extractor';
import type { AppLanguage } from './i18n';
import { maskPhoneNumbers } from './masking';

export type VerdictLabel = 'HIGH_RISK' | 'CAUTION' | 'NO_RED_FLAGS_FOUND';

export interface CitedFlag {
  rule_id: string;
  title: string;
  severity: 'high' | 'medium' | 'low';
  weight: number;
  reason: string;
  explanation?: string;
  source_name: string;
  source_url: string;
  snapshot_date: string;
  message_indices: number[];
}

export interface ComplaintDraft {
  title: string;
  portal_url: string;
  helpline?: string;
  draft: string;
}

export interface RecoveryStage {
  id: string;
  title: string;
  steps: string[];
}

export interface FullAnalysisResponse extends ExtractionResult {
  verdict: VerdictLabel;
  risk_score: number;
  flags: CitedFlag[];
  scam_stage: string;
  sources: Array<{ name: string; url: string; snapshot_date: string }>;
  explanation: {
    language: AppLanguage;
    verdict: VerdictLabel;
    badge: string;
    summary: string;
    scam_stage: string;
    scam_stage_explanation: string;
    flag_explanations: Array<{
      rule_id: string;
      severity: string;
      title: string;
      explanation: string;
      source_name: string;
      source_url: string;
      snapshot_date: string;
      message_indices: number[];
    }>;
    voice_script: string;
  };
  complaints: {
    cybercrime_1930: ComplaintDraft;
    sebi_scores: ComplaintDraft;
    bank_dispute: ComplaintDraft;
  };
  recovery_checklist: RecoveryStage[];
}

const SNAPSHOT_DATE = '2026-11-27';
const SURVEILLED_STOCKS = new Set(['GTLINFRA', 'RPOWER', 'VAKRANGEE', 'JPPOWER', 'URJA', 'ELCIDIN']);
const LOW_CAP_STOCKS = new Set(['GTLINFRA', 'RPOWER', 'VAKRANGEE', 'JPPOWER', 'URJA', 'ELCIDIN']);
const KNOWN_SCAM_DOMAINS = new Set([
  'fii-block-desk.in',
  'zerodha-vip-trade.com',
  'motilal-qib-desk.in',
  'angelone-institutional.top',
  'groww-ipo-allotment.xyz',
  'sebi-verify-portal.xyz',
]);
const OFFICIAL_BROKER_DOMAINS = new Set([
  'zerodha.com',
  'kite.zerodha.com',
  'groww.in',
  'angelone.in',
  'motilaloswal.com',
  'icicidirect.com',
  'hdfcsec.com',
  'kotaksecurities.com',
  'upstox.com',
]);
const REGISTERED_REGNOS = new Set([
  'INZ000031633',
  'INZ000301838',
  'INZ000161534',
  'INZ000158836',
  'INZ000183631',
  'INZ000186937',
  'INZ000200137',
  'INZ000185137',
]);

function maskUpi(vpa: string): string {
  const parts = vpa.split('@');
  if (parts.length !== 2) return '[MASKED-UPI]';
  const [local, handle] = parts;
  if (local.length <= 3) return `***@${handle}`;
  return `${local.slice(0, 2)}${'*'.repeat(Math.max(2, local.length - 4))}${local.slice(-2)}@${handle}`;
}

const VERDICT_TEXT: Record<VerdictLabel, Record<AppLanguage, { badge: string; summary: string }>> = {
  HIGH_RISK: {
    en: {
      badge: 'HIGH RISK — Do Not Send Money',
      summary:
        'Strong warning signs of an investment scam were found. Please do not transfer money, do not install any app from links, and check with a trusted family member first.',
    },
    hi: {
      badge: 'उच्च जोखिम — कृपया पैसे न भेजें',
      summary:
        'इन संदेशों में निवेश धोखाधड़ी के गंभीर संकेत मिले हैं। कृपया अभी कोई पैसा न भेजें, किसी लिंक से ऐप डाउनलोड न करें और पहले परिवार से बात करें।',
    },
    kn: {
      badge: 'ಹೆಚ್ಚಿನ ಅಪಾಯ — ದಯವಿಟ್ಟು ಹಣ ಕಳುಹಿಸಬೇಡಿ',
      summary:
        'ಈ ಸಂದೇಶಗಳಲ್ಲಿ ಹೂಡಿಕೆ ವಂಚನೆಯ ಗಂಭೀರ ಲಕ್ಷಣಗಳು ಕಂಡುಬಂದಿವೆ. ದಯವಿಟ್ಟು ಹಣ ವರ್ಗಾಯಿಸಬೇಡಿ, ಲಿಂಕ್‌ನಿಂದ ಆ್ಯಪ್ ಡೌನ್‌ಲೋಡ್ ಮಾಡಬೇಡಿ ಮತ್ತು ಕುಟುಂಬದವರೊಂದಿಗೆ ಮಾತನಾಡಿ.',
    },
  },
  CAUTION: {
    en: {
      badge: 'CAUTION — Verify Before Acting',
      summary:
        'Some warning signs were found. Pause and verify the adviser, stock, or payment handle on official SEBI and NSE/BSE websites before acting.',
    },
    hi: {
      badge: 'सावधान — आगे बढ़ने से पहले जाँच करें',
      summary:
        'कुछ संदिग्ध संकेत मिले हैं। कृपया जल्दबाज़ी न करें और पैसे लगाने से पहले SEBI या NSE/BSE की आधिकारिक वेबसाइट पर जाँच लें।',
    },
    kn: {
      badge: 'ಎಚ್ಚರಿಕೆ — ಮುಂದುವರಿಯುವ ಮೊದಲು ಪರಿಶೀಲಿಸಿ',
      summary:
        'ಕೆಲವು ಅನುಮಾನಾಸ್ಪದ ಲಕ್ಷಣಗಳು ಕಂಡುಬಂದಿವೆ. ದಯವಿಟ್ಟು ಆತುರಪಡಬೇಡಿ; ಹಣ ಹೂಡುವ ಮೊದಲು ಅಧಿಕೃತ SEBI ಅಥವಾ NSE/BSE ಜಾಲತಾಣದಲ್ಲಿ ಪರಿಶೀಲಿಸಿ.',
    },
  },
  NO_RED_FLAGS_FOUND: {
    en: {
      badge: 'No Known Red Flags Found',
      summary:
        'No known scam signals were found in what you shared. This does not guarantee an offer is genuine—always verify on SEBI’s official portal before paying.',
    },
    hi: {
      badge: 'कोई ज्ञात खतरे का संकेत नहीं मिला',
      summary:
        'अभी कोई ज्ञात धोखाधड़ी का संकेत नहीं मिला। फिर भी, पैसे देने से पहले SEBI के आधिकारिक पोर्टल पर जाँच ज़रूर करें।',
    },
    kn: {
      badge: 'ಯಾವುದೇ ತಿಳಿದ ಅಪಾಯದ ಲಕ್ಷಣಗಳು ಕಂಡುಬಂದಿಲ್ಲ',
      summary:
        'ಸದ್ಯಕ್ಕೆ ತಿಳಿದ ವಂಚನೆಯ ಲಕ್ಷಣಗಳು ಕಂಡುಬಂದಿಲ್ಲ. ಆದರೂ ಹಣ ಪಾವತಿಸುವ ಮೊದಲು ಅಧಿಕೃತ SEBI ಜಾಲತಾಣದಲ್ಲಿ ಪರಿಶೀಲಿಸಿ.',
    },
  },
};

/**
 * Deterministic TypeScript verification + explanation fallback matching the FastAPI Phase 3-4 schema.
 * Ensures full offline/3G resilience when FastAPI is unreachable.
 */
export function buildVerdictFromExtraction(
  extraction: ExtractionResult,
  language: AppLanguage = 'en'
): FullAnalysisResponse {
  const flags: CitedFlag[] = [];

  const foreignCodes = extraction.admin_country_codes.filter((c) => c.is_foreign);
  if (foreignCodes.length > 0) {
    flags.push({
      rule_id: 'foreign_admin_number',
      title: 'Foreign Phone Number Promoting Indian Investments',
      severity: 'medium',
      weight: 25,
      reason: `Non-Indian dialing code(s) (${[...new Set(foreignCodes.map((c) => c.value))].join(', ')}) are promoting Indian stock tips.`,
      source_name: 'SEBI Investor Caution Notices',
      source_url: 'https://www.sebi.gov.in/media/press-releases.html',
      snapshot_date: SNAPSHOT_DATE,
      message_indices: foreignCodes.map((c) => c.message_index),
    });
  }

  const unreg = extraction.claimed_advisers.filter(
    (a) => !a.reg_no || !REGISTERED_REGNOS.has(a.reg_no.toUpperCase())
  );
  if (unreg.length > 0) {
    flags.push({
      rule_id: 'unregistered_adviser',
      title: 'Unregistered Investment Adviser or Unverified SEBI Reg No',
      severity: 'high',
      weight: 35,
      reason: `Claimed adviser (${unreg.map((a) => a.reg_no || a.name).join(', ')}) was not found in the SEBI registered intermediaries snapshot.`,
      source_name: 'SEBI Registered Intermediaries Portal',
      source_url: 'https://www.sebi.gov.in/sebiweb/other/OtherAction.do?doRecognisedFpi=yes&intmId=13',
      snapshot_date: SNAPSHOT_DATE,
      message_indices: unreg.map((a) => a.message_index),
    });
  }

  if (extraction.impersonation_signals.length > 0) {
    flags.push({
      rule_id: 'registered_adviser_impersonation',
      title: 'Suspected Impersonation of Registered Broker or Public Figure',
      severity: 'high',
      weight: 40,
      reason: `Invokes trusted brand/person (${[...new Set(extraction.impersonation_signals.map((i) => i.entity))].join(', ')}) with VIP/FII/APK lures.`,
      source_name: 'SEBI Caution Against Fraudulent FII/QIB Impersonation',
      source_url: 'https://www.sebi.gov.in/media/press-releases.html',
      snapshot_date: SNAPSHOT_DATE,
      message_indices: extraction.impersonation_signals.map((i) => i.message_index),
    });
  }

  if (extraction.guaranteed_return_phrases.length > 0) {
    flags.push({
      rule_id: 'guaranteed_returns',
      title: 'Guaranteed or Risk-Free Equity Return Claims',
      severity: 'high',
      weight: 35,
      reason: `Promised assured/guaranteed returns (${extraction.guaranteed_return_phrases.map((g) => g.text).slice(0, 2).join(', ')}). SEBI prohibits guaranteed equity return claims.`,
      source_name: 'SEBI (Investment Advisers / Research Analysts) Regulations',
      source_url: 'https://www.sebi.gov.in/legal/regulations.html',
      snapshot_date: SNAPSHOT_DATE,
      message_indices: extraction.guaranteed_return_phrases.map((g) => g.message_index),
    });
  }

  const normalizedClaims = extraction.profit_claims.map((p) =>
    p.text.toLowerCase().replace(/[^a-z0-9%\s]/g, ' ').replace(/\s+/g, ' ').trim()
  );
  const claimCounts = new Map<string, number>();
  for (const c of normalizedClaims) {
    claimCounts.set(c, (claimCounts.get(c) ?? 0) + 1);
  }
  if (Array.from(claimCounts.values()).some((n) => n >= 2)) {
    flags.push({
      rule_id: 'repeated_identical_profit_claims',
      title: 'Repeated Identical Profit Testimonials (Shill/Bot Pattern)',
      severity: 'medium',
      weight: 20,
      reason: 'Multiple accounts repeat identical profit claims to manufacture false social proof.',
      source_name: 'SEBI Enforcement & Investor Caution Guidance',
      source_url: 'https://www.sebi.gov.in/enforcement/orders.html',
      snapshot_date: SNAPSHOT_DATE,
      message_indices: extraction.profit_claims.map((p) => p.message_index),
    });
  }

  if (extraction.group_migration_invites.length > 0) {
    flags.push({
      rule_id: 'group_migration_evasion',
      title: 'Group Ban Evasion / Migration to Backup VIP Group',
      severity: 'medium',
      weight: 25,
      reason: 'Admins urge members to shift to a backup/VIP group after an earlier group was banned.',
      source_name: 'National Cybercrime Reporting Portal Advisory',
      source_url: 'https://cybercrime.gov.in/',
      snapshot_date: SNAPSHOT_DATE,
      message_indices: extraction.group_migration_invites.map((g) => g.message_index),
    });
  }

  const apkReqs = extraction.app_download_requests.filter((a) => a.is_apk || a.app_name);
  if (apkReqs.length > 0) {
    flags.push({
      rule_id: 'apk_sideload_request',
      title: 'Unofficial APK Download / Sideloading Request',
      severity: 'high',
      weight: 45,
      reason: 'Requests downloading an unofficial APK outside Play Store / App Store.',
      source_name: 'SEBI Caution Against Fraudulent Trading Apps',
      source_url: 'https://www.sebi.gov.in/media/press-releases.html',
      snapshot_date: SNAPSHOT_DATE,
      message_indices: apkReqs.map((a) => a.message_index),
    });
  }

  const badDomains = extraction.links_and_domains.filter((l) => {
    const d = l.domain.toLowerCase();
    if (d === 'chat.whatsapp.com' || d === 't.me' || OFFICIAL_BROKER_DOMAINS.has(d)) return false;
    return (
      KNOWN_SCAM_DOMAINS.has(d) ||
      /\.(?:xyz|top|buzz|vip|click|icu)$/.test(d) ||
      /(?:zerodha|groww|motilal|angelone|sebi)/.test(d)
    );
  });
  if (badDomains.length > 0) {
    flags.push({
      rule_id: 'lookalike_or_new_domain',
      title: 'Look-Alike or Newly Registered Domain',
      severity: 'high',
      weight: 35,
      reason: `Suspicious domain(s) detected: ${badDomains.map((d) => d.domain).join(', ')}.`,
      source_name: 'Known Scam Domains & SEBI Broker Allow-List',
      source_url: 'https://cybercrime.gov.in/',
      snapshot_date: SNAPSHOT_DATE,
      message_indices: badDomains.map((d) => d.message_index),
    });
  }

  const personalUpis = extraction.upi_ids.filter((u) => !u.vpa.endsWith('@valid'));
  if (personalUpis.length > 0) {
    flags.push({
      rule_id: 'suspicious_investment_upi',
      title: 'Personal or Unverified UPI ID Used for Investment Payment',
      severity: 'high',
      weight: 35,
      reason: `UPI ID(s) (${personalUpis.map((u) => maskUpi(u.vpa)).join(', ')}) are not SEBI-validated (@valid) broker handles.`,
      source_name: 'SEBI @valid UPI & NPCI Handle Verification',
      source_url: 'https://www.npci.org.in/what-we-do/upi/3rd-party-apps',
      snapshot_date: SNAPSHOT_DATE,
      message_indices: personalUpis.map((u) => u.message_index),
    });
  }

  const surveilled = extraction.stock_symbols.filter((s) => SURVEILLED_STOCKS.has(s.symbol));
  if (surveilled.length > 0) {
    flags.push({
      rule_id: 'stock_under_surveillance',
      title: 'Promoted Stock Is Under NSE/BSE Surveillance (ASM/GSM)',
      severity: 'medium',
      weight: 25,
      reason: `Stock(s) under exchange surveillance: ${[...new Set(surveilled.map((s) => s.symbol))].join(', ')}.`,
      source_name: 'NSE/BSE ASM & GSM Surveillance List',
      source_url: 'https://www.nseindia.com/reports/asm',
      snapshot_date: SNAPSHOT_DATE,
      message_indices: surveilled.map((s) => s.message_index),
    });
  }

  const lowCap = extraction.stock_symbols.filter((s) => LOW_CAP_STOCKS.has(s.symbol));
  if (lowCap.length > 0 && (extraction.urgency_phrases.length > 0 || extraction.profit_claims.length > 0)) {
    flags.push({
      rule_id: 'pump_and_dump_pattern',
      title: 'Coordinated Pump-and-Dump Pattern on Low-Cap Stock',
      severity: 'high',
      weight: 40,
      reason: `Low-cap stock(s) (${[...new Set(lowCap.map((s) => s.symbol))].join(', ')}) pushed with urgency or coordinated buying windows.`,
      source_name: 'SEBI PFUTP Enforcement & NSE/BSE Market Profile',
      source_url: 'https://www.sebi.gov.in/enforcement/orders.html',
      snapshot_date: SNAPSHOT_DATE,
      message_indices: lowCap.map((s) => s.message_index),
    });
  }

  const riskScore = Math.min(100, flags.reduce((acc, f) => acc + f.weight, 0));
  const ids = new Set(flags.map((f) => f.rule_id));
  const verdict: VerdictLabel =
    riskScore >= 45 || ids.has('apk_sideload_request') || ids.has('registered_adviser_impersonation')
      ? 'HIGH_RISK'
      : riskScore >= 20 || flags.length > 0
        ? 'CAUTION'
        : 'NO_RED_FLAGS_FOUND';

  const lower = extraction.masked_text.toLowerCase();
  const scamStage =
    lower.includes('withdrawal') || lower.includes('pay tax')
      ? 'withdrawal_block'
      : ids.has('apk_sideload_request') || ids.has('lookalike_or_new_domain')
        ? 'app_download'
        : ids.has('group_migration_evasion') || ids.has('suspicious_investment_upi')
          ? 'vip_group'
          : ids.has('repeated_identical_profit_claims') || extraction.profit_claims.length > 0
            ? 'fake_wins'
            : flags.length > 0
              ? 'hook'
              : 'none';

  const vCopy = VERDICT_TEXT[verdict][language];
  const maskedPhones =
    [...new Set(extraction.admin_country_codes.map((c) => `[PHONE:${c.value}-XXXX]`))].join(', ') ||
    'None detected';
  const maskedUpis =
    [...new Set(extraction.upi_ids.map((u) => maskUpi(u.vpa)))].join(', ') || 'None detected';
  const today = new Date().toISOString().slice(0, 10);

  const sanitize = (s: string) => maskPhoneNumbers(s).maskedText;

  return {
    ...extraction,
    verdict,
    risk_score: riskScore,
    flags,
    scam_stage: scamStage,
    sources: Array.from(
      new Map(
        flags.map((f) => [
          `${f.source_name}|${f.source_url}`,
          { name: f.source_name, url: f.source_url, snapshot_date: f.snapshot_date },
        ])
      ).values()
    ),
    explanation: {
      language,
      verdict,
      badge: vCopy.badge,
      summary: vCopy.summary,
      scam_stage: scamStage,
      scam_stage_explanation: `Detected playbook stage: ${scamStage.replace('_', ' ')}`,
      flag_explanations: flags.map((f) => ({
        rule_id: f.rule_id,
        severity: f.severity,
        title: f.title,
        explanation: f.reason,
        source_name: f.source_name,
        source_url: f.source_url,
        snapshot_date: f.snapshot_date,
        message_indices: f.message_indices,
      })),
      voice_script: `${vCopy.badge}. ${vCopy.summary}`,
    },
    complaints: {
      cybercrime_1930: {
        title: 'National Cybercrime Portal (cybercrime.gov.in) / 1930 Draft',
        portal_url: 'https://cybercrime.gov.in/',
        helpline: '1930',
        draft: sanitize(
          `Subject: Suspected WhatsApp Investment Fraud Report (${verdict})\nDate: ${today}\nGroup: ${extraction.group_name || 'Not specified'}\nMasked Senders: ${maskedPhones}\nMasked UPI IDs: ${maskedUpis}\nRed Flags: ${flags.map((f) => `${f.title} (${f.source_url})`).join('; ') || 'Suspicious solicitation'}\nNote: Only masked identifiers included.`
        ),
      },
      sebi_scores: {
        title: 'SEBI SCORES Complaint Draft',
        portal_url: 'https://scores.sebi.gov.in/',
        draft: sanitize(
          `Subject: Report of Unregistered Advice / Impersonation / Manipulation\nDate: ${today}\nGroup: ${extraction.group_name || 'Not specified'}\nMasked Senders: ${maskedPhones}\nStocks: ${extraction.stock_symbols.map((s) => s.symbol).join(', ') || 'None'}\nFindings: ${flags.map((f) => f.title).join('; ') || 'Review requested'}`
        ),
      },
      bank_dispute: {
        title: 'Bank / UPI Fraud Dispute Letter',
        portal_url: 'https://www.npci.org.in/what-we-do/upi/dispute-redressal-mechanism',
        draft: sanitize(
          `Subject: Urgent Fraudulent UPI Transfer Dispute\nDate: ${today}\nBeneficiary Masked UPI: ${maskedUpis}\nMasked Counterparty: ${maskedPhones}\nUTR / Amount: [ENTER UTR & AMOUNT]\n1930 Ack No: [ENTER 1930 ACK NO]\nPlease initiate immediate recall / lien mark.`
        ),
      },
    },
    recovery_checklist: [
      {
        id: 'freeze',
        title: '1. Freeze Immediately (Golden Hour)',
        steps: [
          'Call National Cybercrime Helpline 1930 immediately if you transferred money.',
          'Call your bank fraud desk to block UPI / debit card.',
          'Never pay extra "tax" or "unlock" fees to withdraw.',
        ],
      },
      {
        id: 'report',
        title: '2. File Official Complaints',
        steps: [
          'Report on cybercrime.gov.in using the masked draft above.',
          'Report unregistered tips or impersonation on scores.sebi.gov.in.',
          'Report and block the WhatsApp group inside WhatsApp.',
        ],
      },
      {
        id: 'evidence',
        title: '3. Preserve Evidence',
        steps: [
          'Save the WhatsApp chat export, payment receipts, and 12-digit UTR numbers.',
          'Do not delete the group chat until police/bank verification is complete.',
        ],
      },
      {
        id: 'protect',
        title: '4. Secure Phone & Warn Family',
        steps: [
          'Uninstall any .apk downloaded from WhatsApp and run Play Protect.',
          'Share this warning with family members.',
        ],
      },
    ],
  };
}
