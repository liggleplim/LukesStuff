"""Automated vertical-integration review runner for LukesStuff.

Runs the full local improvement loop in one safe, offline-capable pass:
  1. Re-scans `data/emails.json` for knowledge gaps -> queues Open Prompts in Improve
  2. Runs the precision/support rule learner on labeled feedback
  3. Evaluates per-rule promotion (3 right / 0 wrong) & instant demotion
  4. Generates `data/weekly_audit.md` (git-ignored)
  5. Refreshes `docs/GEMINI_HANDOFF.md` with only confirmed knowledge & live rules

Usage:
    python scripts/weekly_review.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from gmail_assistant import audit, digest, gmail_filters, learner, promotion, sync  # noqa: E402
from gmail_assistant.sample_data import SAMPLE_EMAILS  # noqa: E402
from gmail_assistant.triage import EmailMeta  # noqa: E402


def _load_emails() -> list[EmailMeta]:
    p = sync.DEFAULT_EMAILS_PATH
    if p.exists():
        try:
            raw = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(raw, list) and raw:
                return [
                    EmailMeta(
                        message_id=str(r.get("message_id", "")),
                        thread_id=str(r.get("thread_id", "")),
                        sender=str(r.get("sender", "")),
                        recipient=str(r.get("recipient", "")),
                        subject=str(r.get("subject", "")),
                        snippet=str(r.get("snippet", "")),
                        labels=tuple(r.get("labels", ())),
                        has_luke_reply=bool(r.get("has_luke_reply", False)),
                        has_list_unsubscribe=bool(r.get("has_list_unsubscribe", False)),
                        history=str(r.get("history", "")),
                        received_at=str(r.get("received_at", "")),
                        account=str(r.get("account", "")),
                    )
                    for r in raw
                ]
        except (OSError, ValueError):
            pass
    return list(SAMPLE_EMAILS)


def main() -> None:
    emails = _load_emails()
    gaps = sync.detect_knowledge_gaps(emails)
    proposed = learner.propose_from_feedback()
    promo_events = promotion.evaluate()
    digest_path = digest.write_digest(emails, also_write_docs=True, update_snapshot=True)
    handoff_path = gmail_filters.write_gemini_handoff()

    audit.log_event(
        kind="weekly_review",
        detail=f"emails={len(emails)} gaps={len(gaps)} proposed={len(proposed)} promo_events={len(promo_events)}",
    )
    print(f"Weekly review complete (synced for Gemini Sunday 9:30 AM check):")
    print(f"  Emails analyzed : {len(emails)}")
    print(f"  New gaps found  : {len(gaps)}")
    print(f"  Rules proposed  : {len(proposed)}")
    print(f"  Promo events    : {len(promo_events)}")
    print(f"  Audit digest    : {digest_path} + docs/weekly_audit.md")
    print(f"  Gemini handoff  : {handoff_path}")


if __name__ == "__main__":
    main()
