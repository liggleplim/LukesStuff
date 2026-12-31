"""Merge exported `emails*.json` and `sent*.json` from one or both Gmail accounts into LukesStuff.

Searches:
  1. `c:\\Scripts\\LukesStuff\\data\\`
  2. Any mounted Google Drive `My Drive\\LukesStuff_Sync\\` folder
  3. `~\\Downloads\\` (optional, if `--downloads` flag is passed)

Usage:
    python scripts/import_sync.py
    python scripts/import_sync.py --downloads
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from gmail_assistant import audit, sync  # noqa: E402
from gmail_assistant.config import DATA_DIR  # noqa: E402
from gmail_assistant.triage import EmailMeta  # noqa: E402


def _candidate_dirs(include_downloads: bool = False) -> list[Path]:
    dirs = [DATA_DIR]
    for code in range(ord("D"), ord("Z") + 1):
        md = Path(f"{chr(code)}:\\My Drive\\LukesStuff_Sync")
        if md.is_dir():
            dirs.append(md)
    if include_downloads:
        dl = Path.home() / "Downloads"
        if dl.is_dir():
            dirs.append(dl)
    return dirs


def _load_list(path: Path) -> list[dict]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except (OSError, ValueError):
        return []


def main() -> None:
    include_dl = "--downloads" in sys.argv
    dirs = _candidate_dirs(include_downloads=include_dl)
    email_records: list[dict] = []
    sent_records: list[dict] = []
    seen_files: list[str] = []

    for d in dirs:
        for p in sorted(d.glob("emails*.json")):
            if p.resolve() == sync.DEFAULT_EMAILS_PATH.resolve():
                continue
            email_records.extend(_load_list(p))
            seen_files.append(str(p))
        for p in sorted(d.glob("sent*.json")):
            sent_records.extend(_load_list(p))
            seen_files.append(str(p))

    if not seen_files:
        print("No emails*.json or sent*.json files found.")
        print("Searched:", ", ".join(str(d) for d in dirs))
        return

    res_in = sync.ingest_emails(email_records) if email_records else {"added": 0, "skipped": 0, "tokens_saved": 0, "total": 0}
    res_sent = sync.ingest_sent_emails(sent_records) if sent_records else {"added": 0, "skipped": 0}

    metas = [
        EmailMeta(
            message_id=str(r.get("message_id", "")),
            sender=str(r.get("sender", "")),
            recipient=str(r.get("recipient", "")),
            subject=str(r.get("subject", "")),
            snippet=str(r.get("snippet", "")),
        )
        for r in _load_list(sync.DEFAULT_EMAILS_PATH)
    ]
    gaps = sync.detect_knowledge_gaps(metas)
    audit.log_event(
        kind="sync_import",
        detail=f"files={len(seen_files)} added={res_in['added']} sent={res_sent['added']} gaps={len(gaps)}",
    )
    print(f"Processed {len(seen_files)} file(s):")
    for f in seen_files:
        print("  -", f)
    print(f"Inbox: +{res_in['added']} new ({res_in['skipped']} skipped, {res_in['tokens_saved']} blocked at 0 tokens, {res_in['total']} total)")
    print(f"Sent style learner: +{res_sent['added']} new ({res_sent['skipped']} skipped)")
    print(f"New Improve prompts detected: {len(gaps)}")


if __name__ == "__main__":
    main()
