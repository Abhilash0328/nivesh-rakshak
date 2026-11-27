import { useState } from 'react';
import { BookOpen, CheckCircle2, HeartHandshake, TrendingUp, XCircle } from 'lucide-react';
import { type AppLanguage, UI_STRINGS } from '../utils/i18n';
import type { FullAnalysisResponse } from '../utils/verdictEngine';

interface DifferentiatorPanelsProps {
  language: AppLanguage;
  elderMode: boolean;
  result: FullAnalysisResponse | null;
}

const QUIZ_DATA = [
  {
    id: 'q1',
    scenario: {
      en: 'A WhatsApp admin from +44 promises "250% guaranteed returns in 15 days, zero risk" if you pay ₹20,000 to a personal @ybl UPI.',
      hi: '+44 विदेशी नंबर वाला एडमिन @ybl UPI पर ₹20,000 भेजने पर "15 दिन में 250% पक्का मुनाफा, बिना जोखिम" का वादा करता है।',
      kn: '+44 ವಿದೇಶಿ ಸಂಖ್ಯೆಯ ಅಡ್ಮಿನ್ @ybl UPI ಗೆ ₹20,000 ಕಳುಹಿಸಿದರೆ "15 ದಿನದಲ್ಲಿ 250% ಖಚಿತ ಲಾಭ" ಎನ್ನುತ್ತಾನೆ.',
    },
    options: {
      en: ['Genuine SEBI offer', 'HIGH RISK scam — guaranteed returns & personal UPI'],
      hi: ['असली SEBI ऑफर', 'उच्च जोखिम धोखाधड़ी — पक्का मुनाफा और निजी UPI'],
      kn: ['ನಿಜವಾದ SEBI ಆಫರ್', 'ಹೆಚ್ಚಿನ ಅಪಾಯ ವಂಚನೆ — ಖಚಿತ ಲಾಭ ಮತ್ತು ವೈಯಕ್ತಿಕ UPI'],
    },
    correct: 1,
    reason: {
      en: 'SEBI prohibits guaranteed equity returns, and brokers never collect investment money in personal UPI accounts.',
      hi: 'SEBI पक्के मुनाफे के वादे पर रोक लगाता है और असली ब्रोकर निजी UPI में पैसे नहीं लेते।',
      kn: 'SEBI ಖಚಿತ ಲಾಭದ ಭರವಸೆಯನ್ನು ನಿಷಿದ್ಧಗೊಳಿಸಿದೆ ಮತ್ತು ಬ್ರೋಕರ್‌ಗಳು ವೈಯಕ್ತಿಕ UPI ನಲ್ಲಿ ಹಣ ಪಡೆಯುವುದಿಲ್ಲ.',
    },
  },
  {
    id: 'q2',
    scenario: {
      en: 'A polite group says: "Buy GTLINFRA between 10:15 AM and 10:30 AM sharp before upper circuit! Members booked +45% yesterday."',
      hi: 'एक ग्रुप कहता है: "सुबह 10:15 से 10:30 के बीच तुरंत GTLINFRA खरीदें, अपर सर्किट लगने वाला है!"',
      kn: 'ಒಂದು ಗುಂಪು ಹೇಳುತ್ತದೆ: "ಬೆಳಿಗ್ಗೆ 10:15 ರಿಂದ 10:30 ರ ಒಳಗೆ ತಕ್ಷಣ GTLINFRA ಖರೀದಿಸಿ, ಅಪ್ಪರ್ ಸರ್ಕ್ಯೂಟ್ ಆಗಲಿದೆ!"',
    },
    options: {
      en: ['Pump-and-dump coordination on a surveilled low-cap stock', 'Normal long-term SIP advice'],
      hi: ['कम पूँजी वाले शेयर में पंप-एंड-डंप धोखाधड़ी', 'सामान्य दीर्घकालिक निवेश सलाह'],
      kn: ['ಸಣ್ಣ ಕಂಪನಿಯ ಷೇರಿನಲ್ಲಿ ಪಂಪ್-ಆ್ಯಂಡ್-ಡಂಪ್ ವಂಚನೆ', 'ಸಾಮಾನ್ಯ ದೀರ್ಘಕಾಲೀನ SIP ಸಲಹೆ'],
    },
    correct: 0,
    reason: {
      en: 'Fixed buy windows + upper-circuit urgency on a surveilled low-cap stock is a classic pump-and-dump trap.',
      hi: 'निगरानी वाले छोटे शेयर को तय समय पर खरीदने का दबाव पंप-एंड-डंप जाल है।',
      kn: 'ನಿಗಾ ಪಟ್ಟಿಯಲ್ಲಿರುವ ಸಣ್ಣ ಷೇರನ್ನು ನಿಗದಿತ ಸಮಯದಲ್ಲಿ ಖರೀದಿಸಲು ಒತ್ತಡ ಹಾಕುವುದು ಪಂಪ್-ಆ್ಯಂಡ್-ಡಂಪ್ ಬಲೆ.',
    },
  },
];

const SEEDED_TOP_STOCKS = [
  { symbol: 'GTLINFRA', reports: 18, measure: 'ASM Long-Term Stage I' },
  { symbol: 'RPOWER', reports: 14, measure: 'ASM Short-Term Stage I' },
  { symbol: 'URJA', reports: 11, measure: 'GSM Stage II' },
];

export function DifferentiatorPanels({ language, elderMode, result }: DifferentiatorPanelsProps) {
  const [activePanel, setActivePanel] = useState<'learn' | 'trends' | 'guardian'>('learn');
  const [answers, setAnswers] = useState<Record<string, number>>({});
  const [guardianName, setGuardianName] = useState('');
  const [consent, setConsent] = useState(false);
  const [guardianSent, setGuardianSent] = useState<string | null>(null);
  const ui = UI_STRINGS[language];

  const handleSendGuardian = () => {
    if (!consent) return;
    const target = guardianName.trim() || 'Family Member';
    const verdict = result?.verdict ?? 'CAUTION';
    const summary =
      result?.explanation.badge ?? 'Checking a suspicious WhatsApp stock message on Nivesh Rakshak.';
    const msg = `Hi ${target}, Nivesh Rakshak Family Guardian Alert (${verdict}): ${summary}. Privacy: No raw phone numbers or chat text were shared. Helpline: 1930.`;
    setGuardianSent(msg);
  };

  return (
    <section
      aria-label="Learn Mode, Trend Dashboard, and Family Guardian"
      className="bg-white border border-slate-200 rounded-2xl p-4 sm:p-6 space-y-4"
    >
      <div className="flex flex-wrap gap-2" role="tablist" aria-label="Additional protection tools">
        <button
          type="button"
          role="tab"
          aria-selected={activePanel === 'learn'}
          onClick={() => setActivePanel('learn')}
          className={`inline-flex items-center gap-1.5 min-h-[40px] px-3.5 py-1.5 rounded-xl text-xs sm:text-sm font-semibold border transition ${
            activePanel === 'learn'
              ? 'bg-teal-700 text-white border-teal-700'
              : 'bg-slate-50 text-slate-700 border-slate-200 hover:bg-slate-100'
          }`}
        >
          <BookOpen className="w-4 h-4" aria-hidden="true" />
          <span>{ui.panelTabs.learn}</span>
        </button>

        <button
          type="button"
          role="tab"
          aria-selected={activePanel === 'trends'}
          onClick={() => setActivePanel('trends')}
          className={`inline-flex items-center gap-1.5 min-h-[40px] px-3.5 py-1.5 rounded-xl text-xs sm:text-sm font-semibold border transition ${
            activePanel === 'trends'
              ? 'bg-teal-700 text-white border-teal-700'
              : 'bg-slate-50 text-slate-700 border-slate-200 hover:bg-slate-100'
          }`}
        >
          <TrendingUp className="w-4 h-4" aria-hidden="true" />
          <span>{ui.panelTabs.trends}</span>
        </button>

        <button
          type="button"
          role="tab"
          aria-selected={activePanel === 'guardian'}
          onClick={() => setActivePanel('guardian')}
          className={`inline-flex items-center gap-1.5 min-h-[40px] px-3.5 py-1.5 rounded-xl text-xs sm:text-sm font-semibold border transition ${
            activePanel === 'guardian'
              ? 'bg-teal-700 text-white border-teal-700'
              : 'bg-slate-50 text-slate-700 border-slate-200 hover:bg-slate-100'
          }`}
        >
          <HeartHandshake className="w-4 h-4" aria-hidden="true" />
          <span>{ui.panelTabs.guardian}</span>
        </button>
      </div>

      {activePanel === 'learn' && (
        <div className="space-y-4">
          {QUIZ_DATA.map((q) => {
            const picked = answers[q.id];
            const isCorrect = picked === q.correct;
            return (
              <div key={q.id} className="rounded-xl border border-slate-200 bg-slate-50/70 p-4 space-y-3">
                <p className={`font-medium text-slate-900 ${elderMode ? 'text-lg' : 'text-sm'}`}>
                  {q.scenario[language]}
                </p>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                  {q.options[language].map((opt, idx) => (
                    <button
                      key={opt}
                      type="button"
                      onClick={() => setAnswers((prev) => ({ ...prev, [q.id]: idx }))}
                      className={`text-left min-h-[44px] px-3.5 py-2 rounded-xl border text-xs sm:text-sm font-medium transition ${
                        picked === idx
                          ? idx === q.correct
                            ? 'bg-emerald-50 border-emerald-400 text-emerald-900'
                            : 'bg-rose-50 border-rose-400 text-rose-900'
                          : 'bg-white border-slate-200 hover:bg-slate-100 text-slate-800'
                      }`}
                    >
                      {opt}
                    </button>
                  ))}
                </div>
                {picked !== undefined && (
                  <div
                    className={`flex items-start gap-2 rounded-lg p-2.5 text-xs sm:text-sm ${
                      isCorrect
                        ? 'bg-emerald-50 text-emerald-900 border border-emerald-200'
                        : 'bg-amber-50 text-amber-900 border border-amber-200'
                    }`}
                  >
                    {isCorrect ? (
                      <CheckCircle2 className="w-4 h-4 shrink-0 mt-0.5 text-emerald-700" aria-hidden="true" />
                    ) : (
                      <XCircle className="w-4 h-4 shrink-0 mt-0.5 text-rose-700" aria-hidden="true" />
                    )}
                    <span>{q.reason[language]}</span>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}

      {activePanel === 'trends' && (
        <div className="space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-slate-600">
            <span>Anonymous aggregated counts — zero chat text or PII stored.</span>
            <span className="font-mono bg-slate-100 px-2 py-0.5 rounded">
              Seeded Snapshot: 2026-11-27
            </span>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            {SEEDED_TOP_STOCKS.map((stk) => (
              <div key={stk.symbol} className="rounded-xl border border-slate-200 bg-slate-50 p-3.5">
                <div className="font-mono font-bold text-slate-900">{stk.symbol}</div>
                <div className="text-xs text-rose-800 font-semibold mt-1">{stk.measure}</div>
                <div className="text-xs text-slate-600 mt-1">
                  {stk.reports} anonymous reports in snapshot
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {activePanel === 'guardian' && (
        <div className="space-y-3">
          <p className={`text-slate-700 ${elderMode ? 'text-base' : 'text-sm'}`}>
            Consent-based alert: notify a trusted family member when a high-risk investment message
            is detected. Only the verdict summary is shared—never raw chat text or phone numbers.
          </p>
          <div className="flex flex-col sm:flex-row gap-2.5">
            <label htmlFor="guardian-name" className="sr-only">
              Trusted relative name
            </label>
            <input
              id="guardian-name"
              type="text"
              value={guardianName}
              onChange={(e) => setGuardianName(e.target.value)}
              placeholder="Relative's name (e.g. Son / Daughter / Spouse)"
              className="flex-1 min-h-[44px] rounded-xl border border-slate-300 px-3.5 text-sm"
            />
            <button
              type="button"
              disabled={!consent}
              onClick={handleSendGuardian}
              className="min-h-[44px] px-4 rounded-xl bg-teal-700 text-white font-semibold text-sm disabled:opacity-50 hover:bg-teal-800 transition"
            >
              Generate Guardian Alert
            </button>
          </div>
          <label className="flex items-start gap-2 text-xs sm:text-sm text-slate-700 cursor-pointer">
            <input
              type="checkbox"
              checked={consent}
              onChange={(e) => setConsent(e.target.checked)}
              className="mt-0.5 h-4 w-4 rounded border-slate-300 text-teal-700"
            />
            <span>I give consent to share a masked verdict summary with my linked family member.</span>
          </label>
          {guardianSent && (
            <div className="rounded-xl bg-teal-50 border border-teal-200 p-3.5 text-xs sm:text-sm text-teal-950 space-y-2">
              <p className="font-mono whitespace-pre-wrap">{guardianSent}</p>
              <a
                href={`https://wa.me/?text=${encodeURIComponent(guardianSent)}`}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-block font-semibold text-teal-800 underline"
              >
                Send via WhatsApp →
              </a>
            </div>
          )}
        </div>
      )}
    </section>
  );
}
