# Nivesh Rakshak Reference Data

Every dataset in this directory carries an explicit `source_url`, `snapshot_date`, and `is_seeded_snapshot` flag so the UI and API can honestly display **Last Updated** dates and clearly label seeded snapshots.

## Data-Source Honesty Table

| Dataset | File | Official Source | Snapshot Date | Mode |
| --- | --- | --- | --- | --- |
| SEBI Intermediaries | `sebi_intermediaries.json` | [SEBI Intermediaries Portal](https://www.sebi.gov.in/sebiweb/other/OtherAction.do?doRecognisedFpi=yes&intmId=13) | `2026-11-27` | Seeded snapshot (major SEBI-registered brokers) |
| NSE & BSE Surveillance | `nse_bse_surveillance.json` | [NSE ASM](https://www.nseindia.com/reports/asm) / [BSE ASM](https://www.bseindia.com/markets/equity/EQReports/asm.aspx) | `2026-11-27` | Seeded snapshot; refreshed daily via Cloud Run job |
| SEBI Warnings & Cautions | `sebi_warnings.json` | [SEBI Press Releases & Orders](https://www.sebi.gov.in/media/press-releases.html) | `2026-11-27` | Seeded snapshot of official SEBI scam cautions |
| Known Scam Domains | `scam_domains.json` | [National Cybercrime Portal](https://cybercrime.gov.in/) | `2026-11-27` | Seeded snapshot + optional live RDAP lookup |
| UPI PSP Handles | `upi_psp_handles.json` | [NPCI UPI 3rd-Party Apps](https://www.npci.org.in/what-we-do/upi/3rd-party-apps) | `2026-11-27` | Seeded snapshot of verified NPCI handles + `@valid` |
| Stock Profiles | `stock_profiles.json` | [NSE Live Equity Market](https://www.nseindia.com/market-data/live-equity-market) | `2026-11-27` | Seeded snapshot for offline pump-and-dump profiling |

## Daily Refresh Job

Run locally (dry-run validation):
```bash
python -m backend.jobs.refresh_reference_data --dry-run
```

In production, Cloud Scheduler triggers `backend/jobs/refresh_reference_data.py` daily as a Cloud Run Job to update Firestore collections (`sebi_advisers`, `nse_surveillance`, `bse_surveillance`).
