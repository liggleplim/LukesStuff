"""Provider-agnostic Gmail metadata sync, Sent-mail style ingest, and Improve gap detector.

Works identically with:
- Google Apps Script JSON export (`scripts/apps_script_export.gs`)
- Future Python read-only Gmail API OAuth adapter
- Google Takeout / manual JSON drops into `data/emails.json` & `data/sent.json`
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Iterable

from gmail_assistant import audit, knowledge, ledger, style_learner
from gmail_assistant.config import DATA_DIR
from gmail_assistant.triage import EmailMeta, triage_email

DEFAULT_EMAILS_PATH = DATA_DIR / "emails.json"
DEFAULT_SENT_INBOX_PATH = DATA_DIR / "sent.json"

# Topics that frequently require a studio policy/answer when clients ask about them
GAP_TOPIC_PROMPTS: tuple[tuple[str, str], ...] = (
    ("second shooter", "Do you offer a second shooter add-on, and what is the typical price range?"),
    ("rush", "Do you offer rush delivery for wedding films, and what fee/timeline applies?"),
    ("rehearsal", "Do you offer rehearsal dinner coverage as an add-on?"),
    ("music", "How do clients choose music for their wedding film (licensed library vs. custom)?"),
    ("payment plan", "Do you offer payment plans beyond the initial retainer and final balance?"),
    ("cancellation", "What is your cancellation or date-reschedule policy?"),
    ("backup", "How do you back up wedding footage on-site and during editing?"),
    ("super 8", "Do you offer Super 8 / film add-ons?"),
)


def _atomic_write_json(path: Path, payload: Any) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)
    return path


def normalize_email_record(raw: dict[str, Any]) -> dict[str, Any]:
    """Normalize an incoming JSON email record into our EmailMeta dict schema."""
    labels = raw.get("labels", [])
    if isinstance(labels, str):
        labels = [x.strip() for x in labels.split(",") if x.strip()]
    return {
        "message_id": str(raw.get("message_id") or raw.get("id") or "").strip(),
        "thread_id": str(raw.get("thread_id") or raw.get("threadId") or "").strip(),
        "sender": str(raw.get("sender") or raw.get("from") or "").strip(),
        "recipient": str(raw.get("recipient") or raw.get("to") or "").strip(),
        "account": str(raw.get("account") or "").strip().lower(),
        "subject": str(raw.get("subject") or "").strip(),
        "snippet": str(raw.get("snippet") or raw.get("plaintextBody") or "")[:600].strip(),
        "labels": [str(x) for x in labels],
        "has_luke_reply": bool(raw.get("has_luke_reply", False)),
        "has_list_unsubscribe": bool(raw.get("has_list_unsubscribe", False)),
        "history": str(raw.get("history") or "")[:1000],
        "received_at": str(raw.get("received_at") or raw.get("date") or ""),
    }


def ingest_emails(
    records: Iterable[dict[str, Any]],
    *,
    emails_path: Path | None = None,
    ledger_path: Path | None = None,
    audit_path: Path | None = None,
) -> dict[str, int]:
    """Merge incoming email metadata into `data/emails.json`, deduped by message_id."""
    ep = Path(emails_path) if emails_path else DEFAULT_EMAILS_PATH
    existing: list[dict[str, Any]] = []
    if ep.exists():
        try:
            loaded = json.loads(ep.read_text(encoding="utf-8"))
            if isinstance(loaded, list):
                existing = loaded
        except (OSError, ValueError):
            pass

    by_id = {str(r.get("message_id", "")): r for r in existing if r.get("message_id")}
    added = 0
    skipped = 0
    tokens_saved = 0

    for raw in records:
        norm = normalize_email_record(raw)
        mid = norm["message_id"]
        if not mid or mid in by_id:
            skipped += 1
            continue
        by_id[mid] = norm
        em = EmailMeta(
            message_id=mid,
            thread_id=norm["thread_id"],
            sender=norm["sender"],
            recipient=norm["recipient"],
            subject=norm["subject"],
            snippet=norm["snippet"],
            labels=tuple(norm["labels"]),
            has_luke_reply=norm["has_luke_reply"],
            has_list_unsubscribe=norm["has_list_unsubscribe"],
            history=norm["history"],
            received_at=norm["received_at"],
            account=norm["account"],
        )
        res = triage_email(em, log_audit=False)
        if res.tokens_saved:
            tokens_saved += 1
        ledger.record_seen(
            mid,
            classification=res.classification,
            layer=res.layer,
            thread_id=norm["thread_id"],
            tokens_saved=res.tokens_saved,
            path=ledger_path,
        )
        audit.log_event(
            kind="sync_ingest",
            message_id=mid,
            sender=norm["sender"],
            subject=norm["subject"],
            classification=res.classification,
            layer=res.layer,
            action=res.action,
            tokens_saved=res.tokens_saved,
            reasons=res.reasons,
            path=audit_path,
        )
        added += 1

    merged = sorted(by_id.values(), key=lambda r: r.get("received_at", ""), reverse=True)
    _atomic_write_json(ep, merged)
    return {"added": added, "skipped": skipped, "tokens_saved": tokens_saved, "total": len(merged)}


def ingest_sent_emails(
    records: Iterable[dict[str, Any]],
    *,
    sent_log_path: Path | None = None,
    ledger_path: Path | None = None,
) -> dict[str, int]:
    """Auto-ingest Sent emails (personal + freelance) into the style learner."""
    added = 0
    skipped = 0
    for raw in records:
        mid = str(raw.get("message_id") or raw.get("id") or "").strip()
        sent_key = f"sent:{mid}" if mid else ""
        if sent_key and ledger.has_seen(sent_key, path=ledger_path):
            skipped += 1
            continue
        body = str(raw.get("sent_text") or raw.get("plaintextBody") or raw.get("body") or "").strip()
        if not body:
            skipped += 1
            continue
        style_learner.record_sent_example(
            scenario=str(raw.get("scenario") or "sent_sync"),
            subject=str(raw.get("subject") or ""),
            draft_text=str(raw.get("draft_text") or ""),
            sent_text=body,
            note=str(raw.get("note") or ""),
            path=sent_log_path,
        )
        if sent_key:
            ledger.record_seen(sent_key, classification="SENT_STYLE", layer="sync", path=ledger_path)
        added += 1
    return {"added": added, "skipped": skipped}


def detect_knowledge_gaps(
    emails: Iterable[EmailMeta],
    *,
    knowledge_path: Path | None = None,
) -> list[str]:
    """Scan incoming emails for recurring unanswered client questions and add prompts to Improve."""
    kdata = knowledge.load_knowledge(knowledge_path)
    existing_text = " ".join(
        [str(f.get("topic", "")) + " " + str(f.get("question", "")) for f in kdata.get("faqs", [])]
        + [str(q.get("prompt", "")) for q in kdata.get("open_questions", [])]
    ).lower()

    added_prompts: list[str] = []
    for em in emails:
        blob = f"{em.subject} {em.snippet}".lower()
        for keyword, prompt in GAP_TOPIC_PROMPTS:
            if keyword in blob and keyword not in existing_text and prompt not in added_prompts:
                knowledge.add_open_question(prompt, source=f"email:{em.message_id}", path=knowledge_path)
                added_prompts.append(prompt)
                existing_text += " " + keyword
    return added_prompts
