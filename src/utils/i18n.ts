export type AppLanguage = 'en' | 'hi' | 'kn';

export interface UiStrings {
  brandTagline: string;
  heroTitle: string;
  heroSubtitle: string;
  elderModeOn: string;
  elderModeOff: string;
  numbersHiddenLabel: string;
  noNumbersYet: string;
  uploadChatBtn: string;
  uploadImageBtn: string;
  analyzeBtn: string;
  analyzingBtn: string;
  sampleLabel: string;
  pipelineSteps: [string, string, string, string, string];
  readAloudBtn: string;
  stopReadingBtn: string;
  shareFamilyBtn: string;
  downloadCardBtn: string;
  evidenceHeading: string;
  scamStageHeading: string;
  complaintsHeading: string;
  recoveryHeading: string;
  copyDraftBtn: string;
  copiedBtn: string;
  referenceHonestyTitle: string;
  offlineReadyBadge: string;
  codesKeptLabel: string;
  tabs: Record<'text' | 'image' | 'url' | 'upi' | 'app', string>;
  presetLabels: Record<string, string>;
  panelTabs: { learn: string; trends: string; guardian: string };
}

export const UI_STRINGS: Record<AppLanguage, UiStrings> = {
  en: {
    brandTagline: 'SEBI-Cited WhatsApp Scam Checker',
    heroTitle: 'Check any stock tip, link, UPI or APK before you invest',
    heroSubtitle:
      'Phone numbers are masked in your browser before anything is checked. Every warning is backed by a cited SEBI, NSE/BSE, or NPCI source.',
    elderModeOn: 'Elder Mode: ON',
    elderModeOff: 'Elder Mode',
    numbersHiddenLabel: 'phone number(s) hidden locally before upload',
    noNumbersYet: 'In-browser phone masking active (no chat text is stored)',
    uploadChatBtn: 'Upload .txt / .zip Chat',
    uploadImageBtn: 'Upload Screenshot / QR',
    analyzeBtn: 'Check for Scam Red Flags',
    analyzingBtn: 'Checking...',
    sampleLabel: 'Try a sample:',
    pipelineSteps: [
      'Mask Numbers',
      'Extract Signals',
      'Verify SEBI/NSE',
      'Rules Verdict',
      'Explain & Drafts',
    ],
    readAloudBtn: 'Listen (Voice Readout)',
    stopReadingBtn: 'Stop Voice',
    shareFamilyBtn: 'Share with Family',
    downloadCardBtn: 'Save Evidence Card',
    evidenceHeading: 'Cited Red Flags & Evidence',
    scamStageHeading: 'Scam Playbook Stage',
    complaintsHeading: 'Ready-to-Send Complaint Drafts (Masked Only)',
    recoveryHeading: 'Immediate Recovery Checklist',
    copyDraftBtn: 'Copy Draft',
    copiedBtn: 'Copied!',
    referenceHonestyTitle: 'Data Sources & Snapshot Dates (Honesty Ledger)',
    offlineReadyBadge: 'Offline Explainers Cached',
    codesKeptLabel: 'Codes kept',
    tabs: {
      text: 'WhatsApp Chat',
      image: 'Screenshot / QR',
      url: 'Link / Domain',
      upi: 'UPI / QR String',
      app: 'App / APK Name',
    },
    presetLabels: {
      foreign_admin: 'Foreign Admin Scam',
      pump_dump: 'Pump & Dump',
      fake_fii_apk: 'Fake FII + APK',
      group_migration: 'Group Migration',
    },
    panelTabs: {
      learn: 'Spot the Red Flag Quiz',
      trends: 'Anonymous Scam Trends',
      guardian: 'Family Guardian Mode',
    },
  },
  hi: {
    brandTagline: 'SEBI-प्रमाणित व्हाट्सऐप धोखाधड़ी जाँचकर्ता',
    heroTitle: 'पैसे लगाने से पहले शेयर टिप, लिंक, UPI या APK की जाँच करें',
    heroSubtitle:
      'जाँच से पहले आपके ब्राउज़र में ही फोन नंबर छिपा दिए जाते हैं। हर चेतावनी के साथ SEBI, NSE/BSE या NPCI का स्रोत दिया जाता है।',
    elderModeOn: 'वरिष्ठ मोड: चालू',
    elderModeOff: 'वरिष्ठ मोड',
    numbersHiddenLabel: 'फोन नंबर ब्राउज़र में ही छिपा दिए गए हैं',
    noNumbersYet: 'ब्राउज़र नंबर मास्किंग चालू (कोई चैट सेव नहीं होती)',
    uploadChatBtn: '.txt / .zip चैट अपलोड',
    uploadImageBtn: 'स्क्रीनशॉट / QR अपलोड',
    analyzeBtn: 'धोखाधड़ी की जाँच करें',
    analyzingBtn: 'जाँच हो रही है...',
    sampleLabel: 'उदाहरण आज़माएँ:',
    pipelineSteps: [
      'नंबर छिपाना',
      'संकेत निकालना',
      'SEBI/NSE जाँच',
      'नियम निर्णय',
      'विवरण व शिकायत',
    ],
    readAloudBtn: 'सुनें (आवाज़ में)',
    stopReadingBtn: 'आवाज़ रोकें',
    shareFamilyBtn: 'परिवार को भेजें',
    downloadCardBtn: 'सबूत कार्ड सेव करें',
    evidenceHeading: 'स्रोत सहित चेतावनी के संकेत',
    scamStageHeading: 'धोखाधड़ी का चरण',
    complaintsHeading: 'शिकायत ड्राफ्ट (केवल छिपे हुए नंबर)',
    recoveryHeading: 'तुरंत बचाव चेकलिस्ट',
    copyDraftBtn: 'ड्राफ्ट कॉपी करें',
    copiedBtn: 'कॉपी हो गया!',
    referenceHonestyTitle: 'डेटा स्रोत और अपडेट तिथि',
    offlineReadyBadge: 'ऑफ़लाइन गाइड उपलब्ध',
    codesKeptLabel: 'देश कोड',
    tabs: {
      text: 'व्हाट्सऐप चैट',
      image: 'स्क्रीनशॉट / QR',
      url: 'लिंक / डोमेन',
      upi: 'UPI / QR कोड',
      app: 'ऐप / APK नाम',
    },
    presetLabels: {
      foreign_admin: 'विदेशी एडमिन ठगी',
      pump_dump: 'पंप-एंड-डंप',
      fake_fii_apk: 'नकली FII + APK',
      group_migration: 'ग्रुप बदलाव ठगी',
    },
    panelTabs: {
      learn: 'धोखाधड़ी पहचान क्विज़',
      trends: 'अनाम ठगी रुझान',
      guardian: 'परिवार सुरक्षा मोड',
    },
  },
  kn: {
    brandTagline: 'SEBI-ಆಧಾರಿತ ವಾಟ್ಸಾಪ್ ವಂಚನೆ ತಪಾಸಕ',
    heroTitle: 'ಹಣ ಹೂಡುವ ಮೊದಲು ಷೇರು ಸಲಹೆ, ಲಿಂಕ್, UPI ಅಥವಾ APK ಪರಿಶೀಲಿಸಿ',
    heroSubtitle:
      'ಪರಿಶೀಲಿಸುವ ಮೊದಲು ನಿಮ್ಮ ಬ್ರೌಸರ್‌ನಲ್ಲೇ ಫೋನ್ ಸಂಖ್ಯೆಗಳನ್ನು ಮರೆಮಾಡಲಾಗುತ್ತದೆ. ಪ್ರತಿ ಎಚ್ಚರಿಕೆಗೂ SEBI, NSE/BSE ಅಥವಾ NPCI ಮೂಲ ಲಿಂಕ್ ಇರುತ್ತದೆ.',
    elderModeOn: 'ಹಿರಿಯರ ಮೋಡ್: ಚಾಲೂ',
    elderModeOff: 'ಹಿರಿಯರ ಮೋಡ್',
    numbersHiddenLabel: 'ಫೋನ್ ಸಂಖ್ಯೆ(ಗಳು) ಬ್ರೌಸರ್‌ನಲ್ಲಿ ಮರೆಮಾಡಲಾಗಿದೆ',
    noNumbersYet: 'ಬ್ರೌಸರ್ ಸಂಖ್ಯೆ ಮರೆಮಾಡುವಿಕೆ ಸಕ್ರಿಯವಾಗಿದೆ',
    uploadChatBtn: '.txt / .zip ಚಾಟ್ ಅಪ್‌ಲೋಡ್',
    uploadImageBtn: 'ಸ್ಕ್ರೀನ್‌ಶಾಟ್ / QR ಅಪ್‌ಲೋಡ್',
    analyzeBtn: 'ವಂಚನೆ ಲಕ್ಷಣಗಳನ್ನು ಪರಿಶೀಲಿಸಿ',
    analyzingBtn: 'ಪರಿಶೀಲಿಸಲಾಗುತ್ತಿದೆ...',
    sampleLabel: 'ಮಾದರಿ ಪರೀಕ್ಷಿಸಿ:',
    pipelineSteps: [
      'ಸಂಖ್ಯೆ ಮರೆಮಾಡಿ',
      'ಅಂಶ ಗುರುತಿಸಿ',
      'SEBI/NSE ತಪಾಸಣೆ',
      'ನಿಯಮ ತೀರ್ಪು',
      'ವಿವರಣೆ ಮತ್ತು ದೂರು',
    ],
    readAloudBtn: 'ಧ್ವನಿಯಲ್ಲಿ ಕೇಳಿ',
    stopReadingBtn: 'ಧ್ವನಿ ನಿಲ್ಲಿಸಿ',
    shareFamilyBtn: 'ಕುಟುಂಬಕ್ಕೆ ಹಂಚಿಕೊಳ್ಳಿ',
    downloadCardBtn: 'ಸಾಕ್ಷ್ಯ ಕಾರ್ಡ್ ಉಳಿಸಿ',
    evidenceHeading: 'ಮೂಲ ಸಹಿತ ಎಚ್ಚರಿಕೆ ಲಕ್ಷಣಗಳು',
    scamStageHeading: 'ವಂಚನೆಯ ಹಂತ',
    complaintsHeading: 'ದೂರು ಕರಡುಗಳು (ಮರೆಮಾಡಿದ ಸಂಖ್ಯೆಗಳು ಮಾತ್ರ)',
    recoveryHeading: 'ತಕ್ಷಣದ ರಕ್ಷಣಾ ಪಟ್ಟಿ',
    copyDraftBtn: 'ಕರಡು ನಕಲಿಸಿ',
    copiedBtn: 'ನಕಲಿಸಲಾಗಿದೆ!',
    referenceHonestyTitle: 'ಮಾಹಿತಿ ಮೂಲಗಳು ಮತ್ತು ನವೀಕರಣ ದಿನಾಂಕ',
    offlineReadyBadge: 'ಆಫ್‌ಲೈನ್ ಮಾರ್ಗದರ್ಶಿ ಲಭ್ಯ',
    codesKeptLabel: 'ದೇಶದ ಕೋಡ್',
    tabs: {
      text: 'ವಾಟ್ಸಾಪ್ ಚಾಟ್',
      image: 'ಸ್ಕ್ರೀನ್‌ಶಾಟ್ / QR',
      url: 'ಲಿಂಕ್ / ವೆಬ್‌ಸೈಟ್',
      upi: 'UPI / QR ಸ್ಟ್ರಿಂಗ್',
      app: 'ಆ್ಯಪ್ / APK ಹೆಸರು',
    },
    presetLabels: {
      foreign_admin: 'ವಿದೇಶಿ ಅಡ್ಮಿನ್ ವಂಚನೆ',
      pump_dump: 'ಪಂಪ್ ಮತ್ತು ಡಂಪ್',
      fake_fii_apk: 'ನಕಲಿ FII + APK',
      group_migration: 'ಗುಂಪು ಬದಲಾವಣೆ ವಂಚನೆ',
    },
    panelTabs: {
      learn: 'ವಂಚನೆ ಗುರುತಿಸುವ ಕ್ವಿಜ್',
      trends: 'ಅನಾಮಧೇಯ ವಂಚನೆ ಟ್ರೆಂಡ್ಸ್',
      guardian: 'ಕುಟುಂಬ ರಕ್ಷಕ ಮೋಡ್',
    },
  },
};
