import { useEffect, useState } from 'react';
import {
  AlertOctagon,
  AlertTriangle,
  Check,
  CheckCircle2,
  Copy,
  Download,
  ExternalLink,
  Share2,
  ShieldCheck,
  Volume2,
  VolumeX,
} from 'lucide-react';
import type { AppLanguage, UiStrings } from '../utils/i18n';
import type { FullAnalysisResponse } from '../utils/verdictEngine';

interface ScamStageInfo {
  id: string;
  step: number;
  en: { label: string; desc: string };
  hi: { label: string; desc: string };
  kn: { label: string; desc: string };
}

interface VerdictReportProps {
  result: FullAnalysisResponse;
  language: AppLanguage;
  ui: UiStrings;
  elderMode: boolean;
}

const DEFAULT_STAGES: ScamStageInfo[] = [
  {
    id: 'hook',
    step: 1,
    en: { label: 'Hook', desc: 'Strangers invite you to a stock group promising big gains.' },
    hi: { label: 'ललचाना', desc: 'अनजान लोग बड़े मुनाफे का वादा करके ग्रुप में जोड़ते हैं।' },
    kn: { label: 'ಆಕರ್ಷಣೆ', desc: 'ಅಪರಿಚಿತರು ದೊಡ್ಡ ಲಾಭದ ಭರವಸೆ ನೀಡಿ ಗುಂಪಿಗೆ ಸೇರಿಸುತ್ತಾರೆ.' },
  },
  {
    id: 'fake_wins',
    step: 2,
    en: { label: 'Fake Wins', desc: 'Repeated profit screenshots create false trust.' },
    hi: { label: 'नकली मुनाफा', desc: 'बार-बार एक जैसे मुनाफे के स्क्रीनशॉट डाले जाते हैं।' },
    kn: { label: 'ನಕಲಿ ಲಾಭ', desc: 'ಒಂದೇ ರೀತಿಯ ಲಾಭದ ಸ್ಕ್ರೀನ್‌ಶಾಟ್ ಹಂಚಿ ನಂಬಿಕೆ ಹುಟ್ಟಿಸುತ್ತಾರೆ.' },
  },
  {
    id: 'vip_group',
    step: 3,
    en: { label: 'VIP Group', desc: 'Move to a VIP group and pay into personal UPI IDs.' },
    hi: { label: 'VIP ग्रुप', desc: 'नए VIP ग्रुप में ले जाकर निजी UPI में पैसे मँगवाते हैं।' },
    kn: { label: 'VIP ಗುಂಪು', desc: 'VIP ಗುಂಪಿಗೆ ಕರೆದೊಯ್ದು ವೈಯಕ್ತಿಕ UPI ಖಾತೆಗೆ ಹಣ ಕೇಳುತ್ತಾರೆ.' },
  },
  {
    id: 'app_download',
    step: 4,
    en: { label: 'App / APK', desc: 'Push an unofficial APK or fake broker website.' },
    hi: { label: 'नकली APK', desc: 'Play Store के बाहर का APK या नकली वेबसाइट खुलवाते हैं।' },
    kn: { label: 'ನಕಲಿ APK', desc: 'Play Store ಹೊರಗಿನ APK ಅಥವಾ ನಕಲಿ ವೆಬ್‌ಸೈಟ್ ಬಳಸಲು ಹೇಳುತ್ತಾರೆ.' },
  },
  {
    id: 'withdrawal_block',
    step: 5,
    en: { label: 'Block', desc: 'Demand extra tax or unlock fees to withdraw.' },
    hi: { label: 'निकासी रोकना', desc: 'पैसे निकालने पर टैक्स या अनलॉक फीस माँगते हैं।' },
    kn: { label: 'ಹಣ ತಡೆ', desc: 'ಹಣ ಹಿಂಪಡೆಯಲು ತೆರಿಗೆ ಅಥವಾ ಶುಲ್ಕ ಕೇಳುತ್ತಾರೆ.' },
  },
];

function drawEvidenceCardPng(result: FullAnalysisResponse): string {
  const canvas = document.createElement('canvas');
  canvas.width = 960;
  canvas.height = 560;
  const ctx = canvas.getContext('2d');
  if (!ctx) return '';

  const palette =
    result.verdict === 'HIGH_RISK'
      ? { bg: '#fff1f2', banner: '#be123c', text: '#881337' }
      : result.verdict === 'CAUTION'
        ? { bg: '#fffbeb', banner: '#b45309', text: '#78350f' }
        : { bg: '#ecfdf5', banner: '#047857', text: '#064e3b' };

  ctx.fillStyle = palette.bg;
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  ctx.fillStyle = palette.banner;
  ctx.fillRect(0, 0, canvas.width, 118);

  ctx.fillStyle = '#ffffff';
  ctx.font = 'bold 34px sans-serif';
  ctx.fillText('NIVESH RAKSHAK — SCAM EVIDENCE CARD', 36, 52);
  ctx.font = 'bold 26px sans-serif';
  ctx.fillText(`${result.verdict} (Risk Score: ${result.risk_score}/100)`, 36, 94);

  ctx.fillStyle = palette.text;
  ctx.font = 'bold 22px sans-serif';
  ctx.fillText(result.explanation.badge, 36, 162);

  ctx.fillStyle = '#1e293b';
  ctx.font = '18px sans-serif';
  const flags = result.explanation.flag_explanations.slice(0, 5);
  let y = 212;
  if (flags.length === 0) {
    ctx.fillText('• No known red flags found. Always verify on sebi.gov.in before paying.', 36, y);
  } else {
    for (const f of flags) {
      ctx.fillText(`• ${f.title.slice(0, 76)}`, 36, y);
      ctx.fillStyle = '#475569';
      ctx.font = '14px monospace';
      ctx.fillText(`  Source: ${f.source_url} (Snapshot: ${f.snapshot_date})`, 36, y + 22);
      ctx.fillStyle = '#1e293b';
      ctx.font = '18px sans-serif';
      y += 58;
    }
  }

  ctx.fillStyle = '#334155';
  ctx.font = '15px sans-serif';
  ctx.fillText(
    'Privacy: Phone numbers masked locally. Cybercrime Helpline: 1930 | cybercrime.gov.in | scores.sebi.gov.in',
    36,
    528
  );
  return canvas.toDataURL('image/png');
}

export function VerdictReport({ result, language, ui, elderMode }: VerdictReportProps) {
  const [speaking, setSpeaking] = useState(false);
  const [activeDraft, setActiveDraft] = useState<'cybercrime_1930' | 'sebi_scores' | 'bank_dispute'>(
    'cybercrime_1930'
  );
  const [copiedKey, setCopiedKey] = useState<string | null>(null);
  const [checkedSteps, setCheckedSteps] = useState<Record<string, boolean>>({});
  const [stages, setStages] = useState<ScamStageInfo[]>(DEFAULT_STAGES);

  // Load offline-cached scam-stage explainers (served by sw.js when offline)
  useEffect(() => {
    fetch('/offline-scam-stages.json')
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => {
        if (data?.stages && Array.isArray(data.stages)) {
          setStages(data.stages as ScamStageInfo[]);
        }
      })
      .catch(() => {
        // Fallback already populated in DEFAULT_STAGES
      });
  }, []);

  const verdictStyle =
    result.verdict === 'HIGH_RISK'
      ? {
          card: 'bg-rose-50 border-rose-300 text-rose-950',
          badge: 'bg-rose-700 text-white',
          icon: <AlertOctagon className="w-7 h-7 text-rose-700 shrink-0" aria-hidden="true" />,
        }
      : result.verdict === 'CAUTION'
        ? {
            card: 'bg-amber-50 border-amber-300 text-amber-950',
            badge: 'bg-amber-700 text-white',
            icon: <AlertTriangle className="w-7 h-7 text-amber-700 shrink-0" aria-hidden="true" />,
          }
        : {
            card: 'bg-emerald-50 border-emerald-300 text-emerald-950',
            badge: 'bg-emerald-700 text-white',
            icon: <ShieldCheck className="w-7 h-7 text-emerald-700 shrink-0" aria-hidden="true" />,
          };

  const handleVoiceReadout = () => {
    if (typeof window === 'undefined' || !('speechSynthesis' in window)) return;
    if (speaking) {
      window.speechSynthesis.cancel();
      setSpeaking(false);
      return;
    }
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(result.explanation.voice_script);
    utterance.lang = language === 'hi' ? 'hi-IN' : language === 'kn' ? 'kn-IN' : 'en-IN';
    utterance.rate = elderMode ? 0.88 : 0.96;
    utterance.onend = () => setSpeaking(false);
    utterance.onerror = () => setSpeaking(false);
    setSpeaking(true);
    window.speechSynthesis.speak(utterance);
  };

  const handleShareFamily = async () => {
    const shareText = `Nivesh Rakshak Alert (${result.verdict}): ${result.explanation.badge}\n${result.explanation.summary}\nTop Red Flags: ${result.explanation.flag_explanations.map((f) => f.title).join('; ') || 'None'}\nVerify before investing: https://www.sebi.gov.in/ | Helpline 1930`;
    if (typeof navigator !== 'undefined' && typeof navigator.share === 'function') {
      try {
        await navigator.share({ title: 'Nivesh Rakshak Scam Alert', text: shareText });
        return;
      } catch {
        // Fall through to WhatsApp share URL
      }
    }
    const waUrl = `https://wa.me/?text=${encodeURIComponent(shareText)}`;
    window.open(waUrl, '_blank', 'noopener,noreferrer');
  };

  const handleDownloadCard = () => {
    const dataUrl = drawEvidenceCardPng(result);
    if (!dataUrl) return;
    const link = document.createElement('a');
    link.href = dataUrl;
    link.download = `nivesh-rakshak-${result.verdict.toLowerCase()}.png`;
    link.click();
  };

  const handleCopyDraft = async (key: string, text: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedKey(key);
      setTimeout(() => setCopiedKey(null), 2000);
    } catch {
      // Clipboard blocked in non-HTTPS context
    }
  };

  const activeStageIndex = stages.findIndex((s) => s.id === result.scam_stage);
  const currentDraft = result.complaints[activeDraft];

  return (
    <section
      aria-label="Verification Verdict and Evidence"
      aria-live="polite"
      className="space-y-6"
    >
      {/* 1. Verdict Card */}
      <div className={`rounded-2xl border-2 p-5 sm:p-6 shadow-sm ${verdictStyle.card}`}>
        <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-4">
          <div className="flex items-start gap-3">
            {verdictStyle.icon}
            <div className="space-y-2">
              <div className="flex flex-wrap items-center gap-2">
                <span
                  className={`inline-flex items-center px-3 py-1 rounded-full text-xs font-bold tracking-wide ${verdictStyle.badge}`}
                >
                  {result.verdict}
                </span>
                <span className="text-xs font-mono font-semibold px-2.5 py-1 rounded-full bg-white/80 text-slate-800 border border-slate-300/80">
                  Risk Score: {result.risk_score}/100
                </span>
              </div>
              <h2
                className={`font-display font-bold leading-snug ${elderMode ? 'text-2xl sm:text-3xl' : 'text-xl sm:text-2xl'}`}
              >
                {result.explanation.badge}
              </h2>
              <p className={`leading-relaxed ${elderMode ? 'text-lg sm:text-xl' : 'text-base'}`}>
                {result.explanation.summary}
              </p>
            </div>
          </div>
        </div>

        {/* Action bar: Voice Readout, Share to Family, Evidence Card PNG */}
        <div className="mt-5 flex flex-wrap gap-2.5">
          <button
            type="button"
            onClick={handleVoiceReadout}
            className="inline-flex items-center gap-2 min-h-[44px] px-4 py-2 rounded-xl bg-slate-900 text-white hover:bg-slate-800 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-teal-600 text-sm font-semibold transition"
          >
            {speaking ? (
              <VolumeX className="w-4 h-4" aria-hidden="true" />
            ) : (
              <Volume2 className="w-4 h-4" aria-hidden="true" />
            )}
            <span>{speaking ? ui.stopReadingBtn : ui.readAloudBtn}</span>
          </button>

          <button
            type="button"
            onClick={() => void handleShareFamily()}
            className="inline-flex items-center gap-2 min-h-[44px] px-4 py-2 rounded-xl bg-white text-slate-900 border border-slate-300 hover:bg-slate-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-teal-600 text-sm font-semibold transition"
          >
            <Share2 className="w-4 h-4 text-teal-700" aria-hidden="true" />
            <span>{ui.shareFamilyBtn}</span>
          </button>

          <button
            type="button"
            onClick={handleDownloadCard}
            className="inline-flex items-center gap-2 min-h-[44px] px-4 py-2 rounded-xl bg-white text-slate-900 border border-slate-300 hover:bg-slate-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-teal-600 text-sm font-semibold transition"
          >
            <Download className="w-4 h-4 text-teal-700" aria-hidden="true" />
            <span>{ui.downloadCardBtn}</span>
          </button>
        </div>
      </div>

      {/* 2. 5-Stage Scam Playbook Indicator */}
      <div className="bg-white border border-slate-200 rounded-2xl p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className={`font-display font-semibold text-slate-900 ${elderMode ? 'text-xl' : 'text-base'}`}>
            {ui.scamStageHeading}
          </h3>
          <span className="text-xs font-medium text-teal-800 bg-teal-50 border border-teal-200 rounded-full px-2.5 py-0.5">
            {ui.offlineReadyBadge}
          </span>
        </div>

        <ol className="grid grid-cols-1 sm:grid-cols-5 gap-2.5">
          {stages.map((stage, idx) => {
            const isCurrent = idx === activeStageIndex;
            const isPassed = activeStageIndex >= 0 && idx < activeStageIndex;
            const copy = stage[language];
            return (
              <li
                key={stage.id}
                className={`rounded-xl border p-3 transition ${
                  isCurrent
                    ? 'bg-rose-50 border-rose-400 ring-2 ring-rose-200'
                    : isPassed
                      ? 'bg-amber-50/60 border-amber-200'
                      : 'bg-slate-50 border-slate-200'
                }`}
              >
                <div className="flex items-center gap-1.5 text-xs font-bold text-slate-700">
                  <span
                    className={`w-5 h-5 rounded-full inline-flex items-center justify-center text-[11px] ${
                      isCurrent
                        ? 'bg-rose-700 text-white'
                        : isPassed
                          ? 'bg-amber-600 text-white'
                          : 'bg-slate-200 text-slate-700'
                    }`}
                  >
                    {stage.step}
                  </span>
                  <span>{copy.label}</span>
                </div>
                <p className={`mt-1.5 text-slate-700 leading-snug ${elderMode ? 'text-sm' : 'text-xs'}`}>
                  {copy.desc}
                </p>
              </li>
            );
          })}
        </ol>
      </div>

      {/* 3. Cited Evidence List */}
      <div className="bg-white border border-slate-200 rounded-2xl p-5 space-y-4">
        <h3 className={`font-display font-semibold text-slate-900 ${elderMode ? 'text-xl' : 'text-base'}`}>
          {ui.evidenceHeading} ({result.explanation.flag_explanations.length})
        </h3>

        {result.explanation.flag_explanations.length === 0 ? (
          <p className={`text-slate-600 ${elderMode ? 'text-lg' : 'text-sm'}`}>
            {result.explanation.summary}
          </p>
        ) : (
          <ul className="space-y-3">
            {result.explanation.flag_explanations.map((flag) => (
              <li
                key={flag.rule_id}
                className="rounded-xl border border-slate-200 bg-slate-50/70 p-4 space-y-2"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h4 className={`font-semibold text-slate-900 ${elderMode ? 'text-lg' : 'text-sm'}`}>
                    {flag.title}
                  </h4>
                  <span
                    className={`text-xs font-bold uppercase px-2 py-0.5 rounded-full ${
                      flag.severity === 'high'
                        ? 'bg-rose-100 text-rose-800'
                        : 'bg-amber-100 text-amber-800'
                    }`}
                  >
                    {flag.severity}
                  </span>
                </div>
                <p className={`text-slate-700 leading-relaxed ${elderMode ? 'text-base' : 'text-sm'}`}>
                  {flag.explanation}
                </p>
                <div className="flex flex-wrap items-center gap-3 text-xs text-slate-600 pt-1">
                  <a
                    href={flag.source_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1 font-medium text-teal-800 underline hover:text-teal-950"
                  >
                    <span>Source: {flag.source_name}</span>
                    <ExternalLink className="w-3.5 h-3.5" aria-hidden="true" />
                  </a>
                  <span className="font-mono text-slate-500">
                    Snapshot: {flag.snapshot_date}
                  </span>
                </div>
              </li>
            ))}
          </ul>
        )}
      </div>

      {/* 4. Complaint Drafts + 4-Step Recovery Checklist */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="bg-white border border-slate-200 rounded-2xl p-5 space-y-4">
          <h3 className={`font-display font-semibold text-slate-900 ${elderMode ? 'text-xl' : 'text-base'}`}>
            {ui.complaintsHeading}
          </h3>
          <div className="flex flex-wrap gap-2" role="tablist" aria-label="Complaint draft type">
            {(
              [
                ['cybercrime_1930', 'Cybercrime 1930'],
                ['sebi_scores', 'SEBI SCORES'],
                ['bank_dispute', 'Bank / UPI Dispute'],
              ] as const
            ).map(([key, label]) => (
              <button
                key={key}
                type="button"
                role="tab"
                aria-selected={activeDraft === key}
                onClick={() => setActiveDraft(key)}
                className={`min-h-[40px] px-3 py-1.5 rounded-lg text-xs font-semibold border transition ${
                  activeDraft === key
                    ? 'bg-teal-700 text-white border-teal-700'
                    : 'bg-slate-50 text-slate-700 border-slate-200 hover:bg-slate-100'
                }`}
              >
                {label}
              </button>
            ))}
          </div>

          <pre className="whitespace-pre-wrap break-words rounded-xl bg-slate-900 text-slate-100 p-4 text-xs font-mono leading-relaxed overflow-x-auto">
            {currentDraft.draft}
          </pre>

          <div className="flex flex-wrap items-center justify-between gap-2">
            <a
              href={currentDraft.portal_url}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1 text-xs font-semibold text-teal-800 underline"
            >
              <span>Open Official Portal</span>
              <ExternalLink className="w-3.5 h-3.5" aria-hidden="true" />
            </a>
            <button
              type="button"
              onClick={() => void handleCopyDraft(activeDraft, currentDraft.draft)}
              className="inline-flex items-center gap-1.5 min-h-[40px] px-3.5 py-1.5 rounded-lg bg-teal-700 text-white hover:bg-teal-800 text-xs font-semibold transition"
            >
              {copiedKey === activeDraft ? (
                <Check className="w-4 h-4" aria-hidden="true" />
              ) : (
                <Copy className="w-4 h-4" aria-hidden="true" />
              )}
              <span>{copiedKey === activeDraft ? ui.copiedBtn : ui.copyDraftBtn}</span>
            </button>
          </div>
        </div>

        <div className="bg-white border border-slate-200 rounded-2xl p-5 space-y-4">
          <h3 className={`font-display font-semibold text-slate-900 ${elderMode ? 'text-xl' : 'text-base'}`}>
            {ui.recoveryHeading}
          </h3>
          <div className="space-y-3">
            {result.recovery_checklist.map((stage) => (
              <div key={stage.id} className="rounded-xl border border-slate-200 p-3.5 space-y-2">
                <h4 className={`font-semibold text-slate-900 ${elderMode ? 'text-base' : 'text-sm'}`}>
                  {stage.title}
                </h4>
                <ul className="space-y-2">
                  {stage.steps.map((step, sIdx) => {
                    const key = `${stage.id}-${sIdx}`;
                    const done = Boolean(checkedSteps[key]);
                    return (
                      <li key={key}>
                        <label className="flex items-start gap-2.5 cursor-pointer">
                          <input
                            type="checkbox"
                            checked={done}
                            onChange={() =>
                              setCheckedSteps((prev) => ({ ...prev, [key]: !prev[key] }))
                            }
                            className="mt-1 h-4 w-4 rounded border-slate-300 text-teal-700 focus:ring-teal-600"
                          />
                          <span
                            className={`leading-snug ${elderMode ? 'text-base' : 'text-xs'} ${
                              done ? 'line-through text-slate-400' : 'text-slate-700'
                            }`}
                          >
                            {step}
                          </span>
                        </label>
                      </li>
                    );
                  })}
                </ul>
              </div>
            ))}
          </div>
          <div className="flex items-center gap-2 text-xs text-emerald-800 bg-emerald-50 border border-emerald-200 rounded-lg px-3 py-2">
            <CheckCircle2 className="w-4 h-4 shrink-0" aria-hidden="true" />
            <span>National Cybercrime Helpline: Dial 1930 immediately if money was transferred.</span>
          </div>
        </div>
      </div>
    </section>
  );
}
