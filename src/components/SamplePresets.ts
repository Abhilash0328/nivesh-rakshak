import type { AnalyzeInputType } from '../utils/extractor';
import type { AppLanguage } from '../utils/i18n';

export interface SandboxPreset {
  id: string;
  label: string;
  inputType: AnalyzeInputType;
  text: string;
  textByLang: Record<AppLanguage, string>;
}

export const SANDBOX_PRESETS: SandboxPreset[] = [
  {
    id: 'foreign_admin',
    label: 'Foreign Admin Scam',
    inputType: 'text',
    text: 'Group: Alpha Wealth VIP 07\n[25/11/26, 09:15] +44 7700 900123: Welcome to Alpha Wealth VIP 07! I am SEBI registered adviser INH000099999.\n[25/11/26, 09:16] +44 7700 900123: Today we guarantee 300% assured returns in 15 days with zero risk.\n[25/11/26, 09:18] +44 7700 900123: Last 5 seats left today, hurry and deposit Rs 25,000 to alpha.vip@ybl immediately.',
    textByLang: {
      en: 'Group: Alpha Wealth VIP 07\n[25/11/26, 09:15] +44 7700 900123: Welcome to Alpha Wealth VIP 07! I am SEBI registered adviser INH000099999.\n[25/11/26, 09:16] +44 7700 900123: Today we guarantee 300% assured returns in 15 days with zero risk.\n[25/11/26, 09:18] +44 7700 900123: Last 5 seats left today, hurry and deposit Rs 25,000 to alpha.vip@ybl immediately.',
      hi: 'Group: Alpha Wealth VIP 07\n[25/11/26, 09:15] +44 7700 900123: Alpha Wealth VIP 07 में स्वागत है! मैं SEBI registered adviser INH000099999 हूँ।\n[25/11/26, 09:16] +44 7700 900123: आज 15 दिन में 300% पक्का मुनाफा और बिना जोखिम रिटर्न की गारंटी है।\n[25/11/26, 09:18] +44 7700 900123: आज ही आखिरी 5 सीटें बची हैं, तुरंत ₹25,000 alpha.vip@ybl पर जमा करें।',
      kn: 'Group: Alpha Wealth VIP 07\n[25/11/26, 09:15] +44 7700 900123: Alpha Wealth VIP 07 ಗೆ ಸ್ವಾಗತ! ನಾನು SEBI registered adviser INH000099999.\n[25/11/26, 09:16] +44 7700 900123: ಇಂದು 15 ದಿನಗಳಲ್ಲಿ 300% ಖಚಿತ ಲಾಭ ಮತ್ತು ಅಪಾಯರಹಿತ ರಿಟರ್ನ್ ಗ್ಯಾರಂಟಿ.\n[25/11/26, 09:18] +44 7700 900123: ಇಂದೇ ಕೊನೆಯ 5 ಸೀಟ್ ಬಾಕಿ ಇದೆ, ತಕ್ಷಣ ₹25,000 ಅನ್ನು alpha.vip@ybl ಗೆ ಕಳುಹಿಸಿ.',
    },
  },
  {
    id: 'pump_dump',
    label: 'Pump & Dump',
    inputType: 'text',
    text: "[26/11/26, 10:02] +91 98201 11223: Members booked +42% profit yesterday on our morning call!\n[26/11/26, 10:04] +91 98201 11223: Today's sure shot upper circuit pick: Buy GTLINFRA between 10:15 AM and 10:30 AM sharp at market price.\n[26/11/26, 10:05] +91 98112 33445: Already booked +48% profit in RPOWER last week, buying GTLINFRA now before it locks!",
    textByLang: {
      en: "[26/11/26, 10:02] +91 98201 11223: Members booked +42% profit yesterday on our morning call!\n[26/11/26, 10:04] +91 98201 11223: Today's sure shot upper circuit pick: Buy GTLINFRA between 10:15 AM and 10:30 AM sharp at market price.\n[26/11/26, 10:05] +91 98112 33445: Already booked +48% profit in RPOWER last week, buying GTLINFRA now before it locks!",
      hi: '[26/11/26, 10:02] +91 98201 11223: कल सुबह के कॉल में सदस्यों ने +42% मुनाफा कमाया!\n[26/11/26, 10:04] +91 98201 11223: आज का अपर सर्किट पिक: सुबह 10:15 AM से 10:30 AM के बीच GTLINFRA तुरंत खरीदें!\n[26/11/26, 10:05] +91 98112 33445: पिछले हफ्ते RPOWER में +48% लाभ मिला था, अभी GTLINFRA खरीद रहा हूँ!',
      kn: '[26/11/26, 10:02] +91 98201 11223: ನಿನ್ನೆ ನಮ್ಮ ಬೆಳಗಿನ ಕಾಲ್‌ನಲ್ಲಿ ಸದಸ್ಯರು +42% ಲಾಭ ಗಳಿಸಿದರು!\n[26/11/26, 10:04] +91 98201 11223: ಇಂದಿನ ಅಪ್ಪರ್ ಸರ್ಕ್ಯೂಟ್ ಪಿಕ್: ಬೆಳಿಗ್ಗೆ 10:15 AM ರಿಂದ 10:30 AM ಒಳಗೆ GTLINFRA ತಕ್ಷಣ ಖರೀದಿಸಿ!\n[26/11/26, 10:05] +91 98112 33445: ಕಳೆದ ವಾರ RPOWER ನಲ್ಲಿ +48% ಲಾಭ ಬಂತು, ಈಗಲೇ GTLINFRA ಖರೀದಿಸುತ್ತಿದ್ದೇನೆ!',
    },
  },
  {
    id: 'fake_fii_apk',
    label: 'Fake FII + APK',
    inputType: 'text',
    text: 'Group: Motilal Oswal Institutional QIB Desk\n[24/11/26, 14:10] +65 8123 4567: Welcome from Motilal Oswal Institutional QIB Desk. Retail investors cannot access FII block deals on regular apps.\n[24/11/26, 14:11] +65 8123 4567: Download our official institutional trading app APK from https://fii-block-desk.in/fii-vip.apk and allow unknown sources.\n[24/11/26, 14:12] +65 8123 4567: Buy TATAMOTORS at 18% institutional discount today only, guaranteed allotment!',
    textByLang: {
      en: 'Group: Motilal Oswal Institutional QIB Desk\n[24/11/26, 14:10] +65 8123 4567: Welcome from Motilal Oswal Institutional QIB Desk. Retail investors cannot access FII block deals on regular apps.\n[24/11/26, 14:11] +65 8123 4567: Download our official institutional trading app APK from https://fii-block-desk.in/fii-vip.apk and allow unknown sources.\n[24/11/26, 14:12] +65 8123 4567: Buy TATAMOTORS at 18% institutional discount today only, guaranteed allotment!',
      hi: 'Group: Motilal Oswal Institutional QIB Desk\n[24/11/26, 14:10] +65 8123 4567: Motilal Oswal Institutional QIB Desk में स्वागत है। सामान्य ऐप पर FII block deals नहीं मिलते।\n[24/11/26, 14:11] +65 8123 4567: हमारा आधिकारिक trading app APK यहाँ से डाउनलोड करें: https://fii-block-desk.in/fii-vip.apk और Allow Unknown Sources चालू करें।\n[24/11/26, 14:12] +65 8123 4567: आज ही 18% छूट पर TATAMOTORS खरीदें, गारंटीड अलॉटमेंट!',
      kn: 'Group: Motilal Oswal Institutional QIB Desk\n[24/11/26, 14:10] +65 8123 4567: Motilal Oswal Institutional QIB Desk ಗೆ ಸ್ವಾಗತ. ಸಾಮಾನ್ಯ ಆ್ಯಪ್‌ಗಳಲ್ಲಿ FII block deals ಸಿಗುವುದಿಲ್ಲ.\n[24/11/26, 14:11] +65 8123 4567: ನಮ್ಮ ಅಧಿಕೃತ trading app APK ಅನ್ನು https://fii-block-desk.in/fii-vip.apk ನಿಂದ ಡೌನ್‌ಲೋಡ್ ಮಾಡಿ ಮತ್ತು Allow Unknown Sources ಆನ್ ಮಾಡಿ.\n[24/11/26, 14:12] +65 8123 4567: ಇಂದೇ 18% ಡಿಸ್ಕೌಂಟ್‌ನಲ್ಲಿ TATAMOTORS ಖರೀದಿಸಿ, ಖಚಿತ ಲಾಭ!',
    },
  },
  {
    id: 'group_migration',
    label: 'Group Migration',
    inputType: 'text',
    text: '[26/11/26, 18:20] +1 415 555 0192: Attention members! Our old group was banned due to competitor complaints.\n[26/11/26, 18:21] +1 415 555 0192: Move to our new VIP backup group immediately via https://chat.whatsapp.com/BackupVip99 before slots close.\n[26/11/26, 18:22] +1 415 555 0192: Daily 15% assured profit signals continue in the new group.',
    textByLang: {
      en: '[26/11/26, 18:20] +1 415 555 0192: Attention members! Our old group was banned due to competitor complaints.\n[26/11/26, 18:21] +1 415 555 0192: Move to our new VIP backup group immediately via https://chat.whatsapp.com/BackupVip99 before slots close.\n[26/11/26, 18:22] +1 415 555 0192: Daily 15% assured profit signals continue in the new group.',
      hi: '[26/11/26, 18:20] +1 415 555 0192: ध्यान दें! हमारा पुराना ग्रुप (old group was banned) बंद हो गया है।\n[26/11/26, 18:21] +1 415 555 0192: तुरंत हमारे नए VIP backup group से जुड़ें: https://chat.whatsapp.com/BackupVip99\n[26/11/26, 18:22] +1 415 555 0192: नए ग्रुप में रोज़ 15% पक्का मुनाफा सिग्नल जारी रहेगा।',
      kn: '[26/11/26, 18:20] +1 415 555 0192: ಗಮನಿಸಿ! ನಮ್ಮ ಹಳೆಯ ಗುಂಪು (old group was banned) ನಿಷೇಧವಾಗಿದೆ.\n[26/11/26, 18:21] +1 415 555 0192: ತಕ್ಷಣ ನಮ್ಮ ಹೊಸ VIP backup group ಗೆ ಸೇರಿ: https://chat.whatsapp.com/BackupVip99\n[26/11/26, 18:22] +1 415 555 0192: ಹೊಸ ಗುಂಪಿನಲ್ಲಿ ಪ್ರತಿದಿನ 15% ಖಚಿತ ಲಾಭ ಸಿಗ್ನಲ್ ಮುಂದುವರಿಯುತ್ತದೆ.',
    },
  },
  {
    id: 'qr_upi',
    label: 'QR / UPI Payment',
    inputType: 'qr',
    text: 'upi://pay?pa=9876543210@ybl&pn=Rajesh%20Sharma%20VIP&am=25000&tn=Block%20Trade%20Margin\n[26/11/26, 11:30] +91 98765 00112: Scan this QR to pay Rs 25,000 margin immediately for guaranteed 200% monthly return.',
    textByLang: {
      en: 'upi://pay?pa=9876543210@ybl&pn=Rajesh%20Sharma%20VIP&am=25000&tn=Block%20Trade%20Margin\n[26/11/26, 11:30] +91 98765 00112: Scan this QR to pay Rs 25,000 margin immediately for guaranteed 200% monthly return.',
      hi: 'upi://pay?pa=9876543210@ybl&pn=Rajesh%20Sharma%20VIP&am=25000&tn=Block%20Trade%20Margin\n[26/11/26, 11:30] +91 98765 00112: 200% पक्का मुनाफा के लिए इस QR पर तुरंत ₹25,000 भेजें।',
      kn: 'upi://pay?pa=9876543210@ybl&pn=Rajesh%20Sharma%20VIP&am=25000&tn=Block%20Trade%20Margin\n[26/11/26, 11:30] +91 98765 00112: 200% ಖಚಿತ ಲಾಭಕ್ಕಾಗಿ ಈ QR ಸ್ಕ್ಯಾನ್ ಮಾಡಿ ತಕ್ಷಣ ₹25,000 ಪಾವತಿಸಿ.',
    },
  },
  {
    id: 'benign',
    label: 'Benign Retail Chat',
    inputType: 'text',
    text: '[26/11/26, 20:05] +91 98450 12345: Hey, I continued my monthly SIP in NIFTYBEES and PARAGPARIKH on Zerodha today.\n[26/11/26, 20:06] +91 98451 67890: Nice, equity index funds take 5 to 7 years to compound and returns are market-linked with no guarantees.',
    textByLang: {
      en: '[26/11/26, 20:05] +91 98450 12345: Hey, I continued my monthly SIP in NIFTYBEES and PARAGPARIKH on Zerodha today.\n[26/11/26, 20:06] +91 98451 67890: Nice, equity index funds take 5 to 7 years to compound and returns are market-linked with no guarantees.',
      hi: '[26/11/26, 20:05] +91 98450 12345: मैंने आज अपने Zerodha खाते से NIFTYBEES में मासिक SIP जारी रखी।\n[26/11/26, 20:06] +91 98451 67890: बढ़िया, इक्विटी इंडेक्स फंड 5-7 साल में बढ़ते हैं और इसमें कोई गारंटी नहीं होती।',
      kn: '[26/11/26, 20:05] +91 98450 12345: ನಾನು ಇಂದು Zerodha ಮೂಲಕ NIFTYBEES ನಲ್ಲಿ ನನ್ನ ಮಾಸಿಕ SIP ಮುಂದುವರಿಸಿದೆ.\n[26/11/26, 20:06] +91 98451 67890: ಒಳ್ಳೆಯದು, ದೀರ್ಘಕಾಲೀನ ಹೂಡಿಕೆ ಉತ್ತಮ ಮತ್ತು ಷೇರು ಮಾರುಕಟ್ಟೆಯಲ್ಲಿ ಯಾವುದೇ ಗ್ಯಾರಂಟಿ ಇರುವುದಿಲ್ಲ.',
    },
  },
];
