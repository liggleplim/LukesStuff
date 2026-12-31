"""Phase 5a: Weekly Review / Audit Digest (vertical integration across all LukesStuff arms)."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

from gmail_assistant import audit, bookings, feedback, hygiene, knowledge, style_learner
from gmail_assistant.config import DATA_DIR
from gmail_assistant.triage import EmailMeta, triage_email

DEFAULT_DIGEST_PATH = DATA_DIR / "weekly_audit.md"
PIPELINE_ROOT = Path(r"C:\Scripts\Pipeline")


def _career_bridge_status() -> dict[str, Any]:
    """Read-only check for optional vertical integration with c:\\Scripts\\Pipeline."""
    if not PIPELINE_ROOT.is_dir():
        return {"available": False, "path": str(PIPELINE_ROOT)}
    report = PIPELINE_ROOT / "data" / "gmail-connector-reply-report-latest.json"
    return {
        "available": True,
        "path": str(PIPELINE_ROOT),
        "has_reply_report": report.is_file(),
    }


def build_digest_markdown(
    emails: Iterable[EmailMeta],
    *,
    base: Path | None = None,
    trust_path: Path | None = None,
    knowledge_path: Path | None = None,
    bookings_path: Path | None = None,
    sent_log_path: Path | None = None,
    audit_path: Path | None = None,
) -> str:
    email_list = list(emails)
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    counts = {"NEW_INQUIRY": 0, "REAL_CLIENT_THREAD": 0, "VENDOR_PITCH_NOISE": 0, "OTHER": 0}
    saved = 0
    for em in email_list:
        res = triage_email(em, log_audit=False)
        counts[res.classification] = counts.get(res.classification, 0) + 1
        if res.tokens_saved:
            saved += 1

    k_stats = knowledge.completion_stats(knowledge_path)
    vp = style_learner.compute_voice_profile(path=sent_log_path)
    bs = bookings.pipeline_summary(bookings_path)
    hyg = hygiene.analyze_hygiene(email_list, trust_path=trust_path)
    notes = feedback.load_review_notes(limit=20, base=base)
    subs = list(reversed(feedback.submissions(base=base)[-10:]))
    audit_sum = audit.summarize_events(path=audit_path)
    career = _career_bridge_status()

    note_lines = (
        "\n".join(f"- `[{n.get('category', 'general')}]` {n.get('note', '')}" for n in notes)
        if notes
        else "- *(No open review notes.)*"
    )
    sub_lines = (
        "\n".join(f"- **{s.get('label')}** — {s.get('subject', '')}" + (f" *(note: {s.get('note')})*" if s.get("note") else "") for s in subs)
        if subs
        else "- *(No recent labeled feedback notes.)*"
    )
    hyg_lines = (
        "\n".join(
            f"- `{p['gmail_query']}` ({p['count']} emails) → `{p['suggested_label']}`" + (" *(already blocked)*" if p["already_blocked"] else "")
            for p in hyg["unwanted_proposals"][:10]
        )
        if hyg["unwanted_proposals"]
        else "- *(No repeat noise domains detected yet.)*"
    )

    return f"""# LukesStuff — Weekly Review & Audit Digest

Generated: **{now}**  
*(Stored in git-ignored `data/weekly_audit.md` so private email data never commits to Git.)*

---

## 1. Inbox Triage Snapshot
* **Total emails analyzed:** {len(email_list)}
* **New inquiries:** {counts['NEW_INQUIRY']}
* **Ongoing client threads:** {counts['REAL_CLIENT_THREAD']}
* **Blocked at 0 body tokens:** {saved}
* **Audit events logged:** {audit_sum['total']}

## 2. Studio Knowledge & Voice Profile
* **Improve completion:** {k_stats['confirmed']} / {k_stats['total']} confirmed (`{k_stats['needs_review']}` needs review)
* **Sent replies learned:** {vp['count']} (avg {vp['avg_words']} words, preferred greeting `{vp['preferred_greeting']}`)

## 3. Booking Pipeline Pulse
* **Open inquiries:** {bs['inquiries']} · **Booked:** {bs['booked']} · **Editing:** {bs['editing']} · **Delivered:** {bs['delivered']}
* **Estimated active value:** ${bs['active_value']:,.0f}

## 4. Mailbox Hygiene Proposals (Shadow Mode)
{hyg_lines}
* **Receipt candidates detected:** {len(hyg['receipt_candidates'])}

## 5. Open Notes for Next Automated Review
{note_lines}

## 6. Recent Per-Email Feedback Context
{sub_lines}

## 7. Vertical Integration Bridges
* **Career Pipeline (`c:\\Scripts\\Pipeline`):** {'Connected (read-only detected)' if career['available'] else 'Not found'}
"""


def write_digest(
    emails: Iterable[EmailMeta],
    output_path: Path | None = None,
    **kwargs: Any,
) -> Path:
    target = Path(output_path) if output_path else DEFAULT_DIGEST_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(build_digest_markdown(emails, **kwargs), encoding="utf-8")
    return target
