import {
  type ChangeEvent,
  type ClipboardEvent,
  type DragEvent,
  useCallback,
  useEffect,
  useMemo,
  useState,
} from 'react';
import {
  Accessibility,
  CheckCircle2,
  Database,
  FileUp,
  Image as ImageIcon,
  Lock,
  SearchCheck,
  ShieldCheck,
} from 'lucide-react';
import { DifferentiatorPanels } from './components/DifferentiatorPanels';
import { ExtractionResults } from './components/ExtractionResults';
import { SANDBOX_PRESETS } from './components/SamplePresets';
import { VerdictReport } from './components/VerdictReport';
import type { AnalyzeInputType } from './utils/extractor';
import { type AppLanguage, UI_STRINGS } from './utils/i18n';
import { maskPhoneNumbers } from './utils/masking';
import type { FullAnalysisResponse } from './utils/verdictEngine';
import { readWhatsAppUploadFile } from './utils/whatsappParser';

const INPUT_TABS: Array<{ id: AnalyzeInputType; label: string; placeholder: string }> = [
  {
    id: 'text',
    label: 'WhatsApp Chat',
    placeholder:
      'Paste exported WhatsApp chat text or upload a .txt/.zip export. Phone numbers are masked in your browser before sending.',
  },
  {
    id: 'image',
    label: 'Screenshot / QR',
    placeholder:
      'Optional context alongside your uploaded trading profit screenshot or payment QR image...',
  },
  {
    id: 'url',
    label: 'Link / Domain',
    placeholder: 'https://fii-block-desk.in/fii-vip.apk',
  },
  {
    id: 'upi',
    label: 'UPI / QR String',
    placeholder: 'upi://pay?pa=9876543210@ybl&pn=Rajesh%20Sharma%20VIP&am=25000',
  },
  {
    id: 'app',
    label: 'App / APK Name',
    placeholder: 'AngelOne_QIB_Pro_v4.apk or Institutional Block Desk App',
  },
];

interface ReferenceDatasetMeta {
  dataset_name: string;
  source_name: string;
  source_url: string;
  snapshot_date: string;
  is_seeded_snapshot: boolean;
  record_count: number;
}

export default function App() {
  const [language, setLanguage] = useState<AppLanguage>('en');
  const [elderMode, setElderMode] = useState<boolean>(false);
  const [inputType, setInputType] = useState<AnalyzeInputType>('text');
  const [rawInput, setRawInput] = useState<string>(SANDBOX_PRESETS[0].text);
  const [imageBase64, setImageBase64] = useState<string | null>(null);
  const [imageMimeType, setImageMimeType] = useState<string | null>(null);
  const [imagePreviewUrl, setImagePreviewUrl] = useState<string | null>(null);
  const [uploadNotice, setUploadNotice] = useState<string | null>(null);

  const [analyzing, setAnalyzing] = useState<boolean>(false);
  const [pipelineStep, setPipelineStep] = useState<number>(0);
  const [analyzeError, setAnalyzeError] = useState<string | null>(null);
  const [result, setResult] = useState<FullAnalysisResponse | null>(null);
  const [referenceDatasets, setReferenceDatasets] = useState<ReferenceDatasetMeta[]>([]);

  const ui = UI_STRINGS[language];

  // Real-time in-browser phone masking runs locally before any network request
  const liveMasking = useMemo(() => maskPhoneNumbers(rawInput), [rawInput]);

  useEffect(() => {
    document.documentElement.lang = language === 'hi' ? 'hi' : language === 'kn' ? 'kn' : 'en';
  }, [language]);

  const loadReferenceStatus = useCallback(async () => {
    try {
      const resp = await fetch('/api/reference-status', { cache: 'no-store' });
      if (resp.ok) {
        const data = (await resp.json()) as { datasets?: ReferenceDatasetMeta[] };
        if (Array.isArray(data.datasets)) {
          setReferenceDatasets(data.datasets);
        }
      }
    } catch {
      // Offline fallback: leave empty gracefully
    }
  }, []);

  useEffect(() => {
    void loadReferenceStatus();
  }, [loadReferenceStatus]);

  const handleChatFileUpload = async (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;
    setUploadNotice(null);
    setAnalyzeError(null);
    try {
      const extractedText = await readWhatsAppUploadFile(file);
      setInputType('text');
      setRawInput(extractedText);
      setUploadNotice(`Loaded ${file.name} locally — phone numbers masked in browser.`);
    } catch (err) {
      setAnalyzeError(err instanceof Error ? err.message : 'Unable to read chat file.');
    }
  };

  const handleLanguageChange = (nextLang: AppLanguage) => {
    setLanguage(nextLang);
    // If the textarea currently shows one of our sample presets, switch it to the selected language too
    const matchedPreset = SANDBOX_PRESETS.find((p) =>
      Object.values(p.textByLang).includes(rawInput)
    );
    if (matchedPreset) {
      setRawInput(matchedPreset.textByLang[nextLang]);
      setResult(null);
      setPipelineStep(0);
    }
  };

  const handleTabSwitch = (nextTab: AnalyzeInputType) => {
    if (nextTab === inputType) return;
    setInputType(nextTab);
    setRawInput('');
    setResult(null);
    setPipelineStep(0);
    setUploadNotice(null);
    setAnalyzeError(null);
    if (nextTab !== 'image') {
      setImageBase64(null);
      setImageMimeType(null);
      setImagePreviewUrl(null);
    }
  };

  const attachImageFile = (file: File) => {
    setAnalyzeError(null);
    setUploadNotice(null);
    const reader = new FileReader();
    reader.onload = () => {
      const dataUrl = typeof reader.result === 'string' ? reader.result : '';
      const commaIdx = dataUrl.indexOf(',');
      if (commaIdx > -1) {
        setImagePreviewUrl(dataUrl);
        setImageBase64(dataUrl.slice(commaIdx + 1));
        setImageMimeType(file.type || 'image/png');
        if (inputType !== 'image') {
          setRawInput('');
        }
        setInputType('image');
        setUploadNotice(`Attached ${file.name || 'clipboard screenshot'} for Vision OCR / QR extraction.`);
      }
    };
    reader.readAsDataURL(file);
  };

  const handleImageUpload = (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;
    attachImageFile(file);
  };

  const handlePaste = (event: ClipboardEvent<HTMLElement>) => {
    const items = event.clipboardData?.items;
    if (!items) return;
    for (const item of Array.from(items)) {
      if (item.type.startsWith('image/')) {
        const file = item.getAsFile();
        if (file) {
          event.preventDefault();
          attachImageFile(file);
          return;
        }
      }
    }
  };

  const handleDrop = async (event: DragEvent<HTMLElement>) => {
    event.preventDefault();
    const file = event.dataTransfer.files?.[0];
    if (!file) return;
    if (file.type.startsWith('image/')) {
      attachImageFile(file);
      return;
    }
    if (file.name.endsWith('.txt') || file.name.endsWith('.zip')) {
      try {
        const extractedText = await readWhatsAppUploadFile(file);
        setInputType('text');
        setRawInput(extractedText);
        setUploadNotice(`Loaded ${file.name} locally — phone numbers masked in browser.`);
      } catch (err) {
        setAnalyzeError(err instanceof Error ? err.message : 'Unable to read dropped file.');
      }
    }
  };

  const handleAnalyze = async () => {
    setAnalyzeError(null);
    setAnalyzing(true);
    setPipelineStep(1);

    const stepTimer = window.setInterval(() => {
      setPipelineStep((prev) => (prev < 4 ? prev + 1 : prev));
    }, 320);

    try {
      const bodyPayload: Record<string, unknown> = {
        input_type: inputType,
        text: liveMasking.maskedText,
        language,
      };
      if (imageBase64 && imageMimeType) {
        bodyPayload.image_base64 = imageBase64;
        bodyPayload.image_mime_type = imageMimeType;
      }

      const response = await fetch('/api/analyze', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(bodyPayload),
      });
      const data = (await response.json()) as FullAnalysisResponse & { error?: string };
      if (!response.ok) {
        throw new Error(data.error || `Request failed (${response.status})`);
      }
      setPipelineStep(5);
      setResult(data);
    } catch (err) {
      setAnalyzeError(err instanceof Error ? err.message : 'Analysis failed. Please try again.');
      setPipelineStep(0);
    } finally {
      window.clearInterval(stepTimer);
      setAnalyzing(false);
    }
  };

  const activeTab = INPUT_TABS.find((t) => t.id === inputType) ?? INPUT_TABS[0];

  return (
    <div
      className={`min-h-screen bg-slate-50 text-slate-900 overflow-x-hidden ${
        elderMode ? 'text-lg' : 'text-base'
      }`}
    >
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-50 focus:px-4 focus:py-2 focus:rounded-lg focus:bg-teal-800 focus:text-white"
      >
        Skip to main content
      </a>

      {/* Header */}
      <header className="sticky top-0 z-30 bg-white/95 backdrop-blur border-b border-slate-200">
        <div className="max-w-5xl mx-auto px-3 sm:px-6 py-3 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2.5 min-w-0">
            <div className="w-9 h-9 rounded-xl bg-teal-700 text-white flex items-center justify-center shrink-0">
              <ShieldCheck className="w-5 h-5" aria-hidden="true" />
            </div>
            <div className="min-w-0">
              <div className="font-display font-bold text-slate-900 text-base sm:text-lg leading-tight truncate">
                Nivesh Rakshak
              </div>
              <div className="text-xs text-slate-600 truncate">{ui.brandTagline}</div>
            </div>
          </div>

          {/* Language Toggle + Elder Mode */}
          <div className="flex flex-wrap items-center gap-2">
            <div
              className="inline-flex rounded-xl border border-slate-200 bg-slate-100 p-0.5"
              role="group"
              aria-label="Select language"
            >
              {(
                [
                  ['en', 'EN'],
                  ['hi', 'हिन्दी'],
                  ['kn', 'ಕನ್ನಡ'],
                ] as const
              ).map(([code, label]) => (
                <button
                  key={code}
                  type="button"
                  onClick={() => handleLanguageChange(code)}
                  aria-pressed={language === code}
                  className={`min-h-[36px] px-2.5 rounded-lg text-xs font-semibold transition ${
                    language === code
                      ? 'bg-teal-700 text-white shadow-xs'
                      : 'text-slate-700 hover:bg-white'
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>

            <button
              type="button"
              onClick={() => setElderMode((v) => !v)}
              aria-pressed={elderMode}
              className={`inline-flex items-center gap-1.5 min-h-[36px] px-3 rounded-xl border text-xs font-semibold transition ${
                elderMode
                  ? 'bg-slate-900 text-white border-slate-900'
                  : 'bg-white text-slate-800 border-slate-300 hover:bg-slate-50'
              }`}
            >
              <Accessibility className="w-4 h-4" aria-hidden="true" />
              <span>{elderMode ? ui.elderModeOn : ui.elderModeOff}</span>
            </button>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main id="main-content" className="max-w-5xl mx-auto px-3 sm:px-6 py-6 sm:py-8 space-y-6">
        <section className="space-y-2">
          <h1
            className={`font-display font-bold text-slate-900 tracking-tight ${
              elderMode ? 'text-2xl sm:text-4xl' : 'text-xl sm:text-3xl'
            }`}
          >
            {ui.heroTitle}
          </h1>
          <p className={`text-slate-600 max-w-3xl ${elderMode ? 'text-lg' : 'text-sm sm:text-base'}`}>
            {ui.heroSubtitle}
          </p>
        </section>

        {/* Upload & Input Card (supports Ctrl+V paste & drag-and-drop without opening OS dialog) */}
        <section
          aria-label="Submit chat, screenshot, link, UPI, or app name"
          onPaste={handlePaste}
          onDragOver={(e) => e.preventDefault()}
          onDrop={(e) => void handleDrop(e)}
          className="bg-white border border-slate-200 rounded-2xl p-4 sm:p-6 shadow-xs space-y-4"
        >
          {/* Input Type Tabs (scroll-safe on 360px screens) */}
          <div
            className="flex flex-wrap gap-1.5"
            role="tablist"
            aria-label="Submission input type"
          >
            {INPUT_TABS.map((tab) => (
              <button
                key={tab.id}
                type="button"
                role="tab"
                aria-selected={inputType === tab.id}
                onClick={() => handleTabSwitch(tab.id)}
                className={`min-h-[40px] px-3 py-1.5 rounded-xl text-xs sm:text-sm font-semibold border transition ${
                  inputType === tab.id
                    ? 'bg-teal-700 text-white border-teal-700'
                    : 'bg-slate-50 text-slate-700 border-slate-200 hover:bg-slate-100'
                }`}
              >
                {ui.tabs[tab.id as keyof typeof ui.tabs] ?? tab.label}
              </button>
            ))}
          </div>

          {/* Sample Presets */}
          <div className="flex flex-wrap items-center gap-2 text-xs">
            <span className="font-semibold text-slate-600">{ui.sampleLabel}</span>
            {SANDBOX_PRESETS.slice(0, 4).map((preset) => (
              <button
                key={preset.id}
                type="button"
                onClick={() => {
                  setInputType(preset.inputType);
                  setRawInput(preset.textByLang[language]);
                  setResult(null);
                  setPipelineStep(0);
                }}
                className="min-h-[34px] px-2.5 py-1 rounded-lg bg-slate-100 hover:bg-teal-50 text-slate-800 hover:text-teal-900 border border-slate-200 font-medium transition"
              >
                {ui.presetLabels[preset.id] ?? preset.label}
              </button>
            ))}
          </div>

          {/* Textarea */}
          <div>
            <label htmlFor="scam-input" className="sr-only">
              {activeTab.label}
            </label>
            <textarea
              id="scam-input"
              rows={elderMode ? 6 : 5}
              value={rawInput}
              onChange={(e) => setRawInput(e.target.value)}
              placeholder={activeTab.placeholder}
              className={`w-full rounded-xl border border-slate-300 bg-slate-50/50 p-3.5 text-slate-900 focus:bg-white focus:border-teal-600 focus:outline-none focus:ring-2 focus:ring-teal-500/30 font-mono ${
                elderMode ? 'text-base' : 'text-xs sm:text-sm'
              }`}
            />
          </div>

          {/* In-Browser Masking Confirmation Banner */}
          <div
            role="status"
            className="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-emerald-50 border border-emerald-200 px-3.5 py-2.5 text-xs sm:text-sm text-emerald-950"
          >
            <div className="flex items-center gap-2 font-medium">
              <Lock className="w-4 h-4 text-emerald-700 shrink-0" aria-hidden="true" />
              <span>
                {liveMasking.maskedCount > 0
                  ? `${liveMasking.maskedCount} ${ui.numbersHiddenLabel}`
                  : ui.noNumbersYet}
              </span>
            </div>
            {liveMasking.detectedCountryCodes.length > 0 && (
              <span className="font-mono text-xs text-emerald-800">
                {ui.codesKeptLabel}: {liveMasking.detectedCountryCodes.join(', ')}
              </span>
            )}
          </div>

          {/* Upload Buttons + Analyze CTA */}
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap items-center gap-2">
              <label className="inline-flex items-center gap-2 min-h-[44px] px-3.5 py-2 rounded-xl border border-slate-300 bg-white hover:bg-slate-50 text-xs sm:text-sm font-semibold text-slate-800 cursor-pointer">
                <FileUp className="w-4 h-4 text-teal-700" aria-hidden="true" />
                <span>{ui.uploadChatBtn}</span>
                <input
                  type="file"
                  accept=".txt,.zip"
                  onChange={(e) => void handleChatFileUpload(e)}
                  className="sr-only"
                />
              </label>

              <label className="inline-flex items-center gap-2 min-h-[44px] px-3.5 py-2 rounded-xl border border-slate-300 bg-white hover:bg-slate-50 text-xs sm:text-sm font-semibold text-slate-800 cursor-pointer">
                <ImageIcon className="w-4 h-4 text-teal-700" aria-hidden="true" />
                <span>{ui.uploadImageBtn}</span>
                <input
                  type="file"
                  accept="image/*"
                  onChange={handleImageUpload}
                  className="sr-only"
                />
              </label>
            </div>

            <button
              type="button"
              disabled={analyzing || (!rawInput.trim() && !imageBase64)}
              onClick={() => void handleAnalyze()}
              className="w-full sm:w-auto inline-flex items-center justify-center gap-2 min-h-[48px] px-6 py-2.5 rounded-xl bg-teal-700 hover:bg-teal-800 disabled:opacity-50 text-white font-semibold text-sm sm:text-base shadow-xs focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-teal-600 transition"
            >
              <SearchCheck className="w-5 h-5" aria-hidden="true" />
              <span>{analyzing ? ui.analyzingBtn : ui.analyzeBtn}</span>
            </button>
          </div>

          {uploadNotice && (
            <p className="text-xs text-teal-800 bg-teal-50 border border-teal-200 rounded-lg px-3 py-2">
              {uploadNotice}
            </p>
          )}
          {imagePreviewUrl && (
            <div className="flex items-center gap-3">
              <img
                src={imagePreviewUrl}
                alt="Attached screenshot preview"
                className="h-16 w-16 rounded-lg object-cover border border-slate-200"
              />
              <button
                type="button"
                onClick={() => {
                  setImageBase64(null);
                  setImageMimeType(null);
                  setImagePreviewUrl(null);
                }}
                className="text-xs font-semibold text-rose-700 underline"
              >
                Remove image
              </button>
            </div>
          )}
          {analyzeError && (
            <div
              role="alert"
              className="text-sm text-rose-900 bg-rose-50 border border-rose-200 rounded-xl px-4 py-3"
            >
              {analyzeError}
            </div>
          )}

          {/* 5-Step Pipeline Progress */}
          {(analyzing || pipelineStep > 0) && (
            <ol
              aria-label="5-step verification pipeline progress"
              className="grid grid-cols-2 sm:grid-cols-5 gap-2 pt-2 border-t border-slate-100"
            >
              {ui.pipelineSteps.map((stepLabel, idx) => {
                const stepNum = idx + 1;
                const done = pipelineStep >= stepNum;
                return (
                  <li
                    key={stepLabel}
                    className={`flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-xs font-medium border ${
                      done
                        ? 'bg-teal-50 border-teal-300 text-teal-900'
                        : 'bg-slate-50 border-slate-200 text-slate-500'
                    }`}
                  >
                    <CheckCircle2
                      className={`w-3.5 h-3.5 shrink-0 ${done ? 'text-teal-700' : 'text-slate-300'}`}
                      aria-hidden="true"
                    />
                    <span className="truncate">{stepLabel}</span>
                  </li>
                );
              })}
            </ol>
          )}
        </section>

        {/* Verdict, Citations, Scam Stage, Complaints & Recovery */}
        {result && (
          <>
            <VerdictReport
              result={result}
              language={language}
              ui={ui}
              elderMode={elderMode}
            />
            <ExtractionResults result={result} />
          </>
        )}

        {/* Phase 6 Differentiators: Learn Quiz, Anonymous Trends, Family Guardian */}
        <DifferentiatorPanels language={language} elderMode={elderMode} result={result} />

        {/* Reference List Honesty Footer */}
        <footer className="bg-white border border-slate-200 rounded-2xl p-4 sm:p-5 space-y-3">
          <div className="flex items-center gap-2 text-sm font-semibold text-slate-900">
            <Database className="w-4 h-4 text-teal-700" aria-hidden="true" />
            <span>{ui.referenceHonestyTitle}</span>
          </div>
          {referenceDatasets.length > 0 ? (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2.5 text-xs">
              {referenceDatasets.map((ds) => (
                <div
                  key={ds.dataset_name}
                  className="rounded-xl border border-slate-200 bg-slate-50 p-3 space-y-1"
                >
                  <div className="font-semibold text-slate-900">{ds.source_name}</div>
                  <div className="font-mono text-slate-600">
                    Last Updated: {ds.snapshot_date} · {ds.record_count} entries
                  </div>
                  <a
                    href={ds.source_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-teal-800 underline"
                  >
                    Official source
                  </a>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-xs text-slate-600">
              Seeded reference snapshots (SEBI Intermediaries, NSE/BSE ASM/GSM, NPCI UPI handles,
              known scam domains) dated <span className="font-mono">2026-11-27</span>. No chat text
              is stored or logged.
            </p>
          )}
        </footer>
      </main>
    </div>
  );
}
