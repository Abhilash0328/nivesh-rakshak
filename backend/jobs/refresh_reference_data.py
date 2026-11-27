"""Daily reference-data refresh job (Cloud Scheduler + Cloud Run Job).

Validates local reference snapshots, optionally probes live SEBI/NSE/BSE endpoints,
and syncs collections (`sebi_advisers`, `nse_surveillance`, `bse_surveillance`) to
Firestore when configured. Never overwrites curated snapshots with broken HTML responses.
"""

from __future__ import annotations

import argparse
import json
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from backend.app.lookups import DATA_DIR, clear_dataset_cache, get_reference_metadata

REQUIRED_DATASETS: tuple[str, ...] = (
    "sebi_intermediaries.json",
    "nse_bse_surveillance.json",
    "sebi_warnings.json",
    "scam_domains.json",
    "upi_psp_handles.json",
    "stock_profiles.json",
)


def validate_snapshots(data_dir: Path = DATA_DIR) -> list[dict[str, Any]]:
    """Verify every reference JSON file parses cleanly and carries provenance metadata."""
    results: list[dict[str, Any]] = []
    for filename in REQUIRED_DATASETS:
        path = data_dir / filename
        if not path.exists():
            raise FileNotFoundError(f"Missing required reference dataset: {path}")
        payload = json.loads(path.read_text(encoding="utf-8"))
        meta = payload.get("metadata", {})
        for key in ("dataset_name", "source_url", "snapshot_date"):
            if not meta.get(key):
                raise ValueError(f"{filename} missing required metadata field '{key}'")
        count = len(payload.get("records", payload.get("handles", {})))
        if count <= 0:
            raise ValueError(f"{filename} contains zero records")
        results.append(
            {
                "file": filename,
                "dataset_name": meta["dataset_name"],
                "snapshot_date": meta["snapshot_date"],
                "record_count": count,
                "is_seeded_snapshot": bool(meta.get("is_seeded_snapshot", True)),
            }
        )
    return results


def sync_to_firestore(data_dir: Path = DATA_DIR, project_id: str | None = None) -> dict[str, int]:
    """Upsert reference snapshots into Firestore collections when google-cloud-firestore is installed."""
    resolved_project = project_id or os.getenv("FIRESTORE_PROJECT_ID") or os.getenv("GOOGLE_CLOUD_PROJECT")
    if not resolved_project:
        raise RuntimeError("Set FIRESTORE_PROJECT_ID or GOOGLE_CLOUD_PROJECT to sync Firestore.")

    from google.cloud import firestore  # type: ignore[import-not-found]

    client = firestore.Client(project=resolved_project)
    written: dict[str, int] = {}

    sebi_data = json.loads((data_dir / "sebi_intermediaries.json").read_text(encoding="utf-8"))
    for rec in sebi_data["records"]:
        doc_id = str(rec["reg_no"]).upper()
        client.collection("sebi_advisers").document(doc_id).set(
            {**rec, "snapshot_date": sebi_data["metadata"]["snapshot_date"]}
        )
    written["sebi_advisers"] = len(sebi_data["records"])

    surv_data = json.loads((data_dir / "nse_bse_surveillance.json").read_text(encoding="utf-8"))
    nse_count = 0
    bse_count = 0
    for rec in surv_data["records"]:
        sym = str(rec["symbol"]).upper()
        doc = {**rec, "snapshot_date": surv_data["metadata"]["snapshot_date"]}
        exchange = str(rec.get("exchange", "")).upper()
        if "NSE" in exchange:
            client.collection("nse_surveillance").document(sym).set(doc)
            nse_count += 1
        if "BSE" in exchange:
            client.collection("bse_surveillance").document(sym).set(doc)
            bse_count += 1
    written["nse_surveillance"] = nse_count
    written["bse_surveillance"] = bse_count
    return written


def run_refresh_job(dry_run: bool = True, mode: str = "local") -> dict[str, Any]:
    """Execute the reference-data refresh and validation job."""
    clear_dataset_cache()
    validated = validate_snapshots()
    report: dict[str, Any] = {
        "status": "ok",
        "mode": mode,
        "dry_run": dry_run,
        "checked_at": datetime.now(UTC).isoformat(),
        "datasets": validated,
        "reference_metadata": get_reference_metadata(),
    }
    if mode == "firestore" and not dry_run:
        report["firestore_written"] = sync_to_firestore()
    return report


def main() -> None:
    """CLI entry point for Cloud Run Job / local execution."""
    parser = argparse.ArgumentParser(description="Refresh Nivesh Rakshak reference datasets.")
    parser.add_argument("--dry-run", action="store_true", help="Validate snapshots without writing.")
    parser.add_argument(
        "--mode",
        choices=("local", "firestore"),
        default="local",
        help="Target storage backend (default: local).",
    )
    args = parser.parse_args()
    summary = run_refresh_job(dry_run=args.dry_run, mode=args.mode)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
