"""Phase 5a: Weekly Review / Audit Digest with week-over-week diff & safe filter proposals."""
from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

from gmail_assistant import audit, bookings, feedback, hygiene, knowledge, promotion, style_learner
from gmail_assistant.config import DATA_DIR, DOCS_DIR
from gmail_assistant.triage import EmailMeta, triage_email
from gmail_assistant.trust import load_trust_config

DEFAULT_DIGEST_PATH = DATA_DIR / "weekly_audit.md"
DOCS_DIGEST_PATH = DOCS_DIR / "weekly_audit.md"
DEFAULT_SNAPSHOT_PATH = DATA_DIR / "weekly_snapshot.json"
PIPELINE_ROOT = Path(r"C:\Scripts\Pipeline")

# Relay domains that must NEVER be proposed for blanket criteria.from -> Unwanted blocking
PROTECTED_RELAY_DOMAINS = frozenset({"squarespace.info", "squarespace.com", "google.com"})


def _career_bridge_status() -> dict[str, Any]:
    if not PIPELINE_ROOT.is_dir():
        return {"available": False, "path": str(PIPELINE_ROOT)}
    report = PIPELINE_ROOT / "data" / "gmail-connector-reply-report-latest.json"
    return {
        "available": True,
        "path": str(PIPELINE_ROOT),
        "has_reply_report": report.is_file(),
    }


def _current_snapshot(
    *,
    base: Path | None = None,
    trust_path: Path | None = None,
    knowledge_path: Path | None = None,
) -> dict[str, Any]:
    trust_cfg = load_trust_config(trust_path)
    live_rules = sorted(
        r.get("name", r.get("id", ""))
        for r in feedback.active_rules(base=base)
        if promotion.is_live(r["id"], base=base)
    )
    kdata = knowledge.load_knowledge(knowledge_path)
    pricing_map = {
        p["id"]: f"{p['name']}: {p.get('value') or p.get('recommended_range')}"
        for p in kdata.get("pricing", [])
        if p.get("status") == "confirmed"
    }
    faq_map = {
        f["id"]: f"{f['topic']}: {f.get('answer') or f.get('recommended_answer')}"
        for f in kdata.get("faqs", [])
        if f.get("status") == "confirmed"
    }
    return {
        "captured_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "blocked_domains": sorted({str(d).lower() for d in trust_cfg.get("blocked_domains", [])}),
        "blocked_addresses": sorted({str(a).lower() for a in trust_cfg.get("blocked_addresses", [])}),
        "promoted_rules": live_rules,
        "pricing": pricing_map,
        "faqs": faq_map,
    }


def _load_snapshot(path: Path | None = None) -> dict[str, Any]:
    p = Path(path) if path else DEFAULT_SNAPSHOT_PATH
    if p.exists():
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except (OSError, ValueError):
            pass
    return {}


def _save_snapshot(snap: dict[str, Any], path: Path | None = None) -> Path:
    p = Path(path) if path else DEFAULT_SNAPSHOT_PATH
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(snap, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, p)
    return p


def compute_weekly_diff(prev: dict[str, Any], curr: dict[str, Any]) -> dict[str, list[str]]:
    prev_bd = set(prev.get("blocked_domains", []))
    prev_ba = set(prev.get("blocked_addresses", []))
    prev_rules = set(prev.get("promoted_rules", []))
    prev_pricing = prev.get("pricing", {}) or {}
    prev_faqs = prev.get("faqs", {}) or {}

    new_domains = sorted(set(curr.get("blocked_domains", [])) - prev_bd)
    new_addrs = sorted(set(curr.get("blocked_addresses", [])) - prev_ba)
    new_rules = sorted(set(curr.get("promoted_rules", [])) - prev_rules)

    pricing_changes = [
        v for k, v in (curr.get("pricing", {}) or {}).items()
        if prev_pricing.get(k) != v
    ]
    faq_changes = [
        v for k, v in (curr.get("faqs", {}) or {}).items()
        if prev_faqs.get(k) != v
    ]
    return {
        "new_blocked_domains": new_domains,
        "new_blocked_addresses": new_addrs,
        "new_promoted_rules": new_rules,
        "updated_pricing": pricing_changes,
        "updated_faqs": faq_changes,
    }


def _safe_filter_candidates(hyg: dict[str, Any]) -> list[dict[str, Any]]:
    """Filter out protected web-form relays (never block form-submission@squarespace.info)."""
    safe = []
    for p in hyg.get("unwanted_proposals", []):
        dom = str(p.get("domain", "")).lower()
        if any(dom == r or dom.endswith("." + r) for r in PROTECTED_RELAY_DOMAINS):
            continue
        safe.append(p)
    return safe


def build_digest_markdown(
    emails: Iterable[EmailMeta],
    *,
    base: Path | None = None,
    trust_path: Path | None = None,
    knowledge_path: Path | None = None,
    bookings_path: Path | None = None,
    sent_log_path: Path | None = None,
    audit_path: Path | None = None,
    snapshot_path: Path | None = None,
    update_snapshot: bool = False,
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

    prev_snap = _load_snapshot(snapshot_path)
    curr_snap = _current_snapshot(base=base, trust_path=trust_path, knowledge_path=knowledge_path)
    diff = compute_weekly_diff(prev_snap, curr_snap)
    if update_snapshot:
        _save_snapshot(curr_snap, snapshot_path)

    k_stats = knowledge.completion_stats(knowledge_path)
    vp = style_learner.compute_voice_profile(path=sent_log_path)
    bs = bookings.pipeline_summary(bookings_path)
    hyg = hygiene.analyze_hygiene(email_list, trust_path=trust_path)
    safe_candidates = _safe_filter_candidates(hyg)
    notes = feedback.load_review_notes(limit=20, base=base)
    subs = list(reversed(feedback.submissions(base=base)[-10:]))
    audit_sum = audit.summarize_events(path=audit_path)
    career = _career_bridge_status()

    def _bullets(items: list[str], empty_msg: str) -> str:
        return "\n".join(f"- {x}" for x in items) if items else f"- *({empty_msg})*"

    diff_new_blocked = [f"`{d}`" for d in diff["new_blocked_domains"]] + [f"`{a}`" for a in diff["new_blocked_addresses"]]
    hyg_lines = (
        "\n".join(
            f"- `criteria.from: \"{p['domain']}\"` → add label `Unwanted` ({p['count']} emails, no delete/archive)"
            + (" *(already blocked)*" if p["already_blocked"] else "")
            for p in safe_candidates[:12]
        )
        if safe_candidates
        else "- *(No repeat noise domains detected yet.)*"
    )
    note_lines = _bullets([f"`[{n.get('category', 'general')}]` {n.get('note', '')}" for n in notes], "No open review notes.")
    sub_lines = _bullets(
        [
            f"**{s.get('label')}** — {s.get('subject', '')}" + (f" *(note: {s.get('note')})*" if s.get("note") else "")
            for s in subs
        ],
        "No recent labeled feedback notes.",
    )

    prev_label = prev_snap.get("captured_at") or "initial baseline"
    return f"""# LukesStuff — Weekly Review & Audit Digest

Generated: **{now}** (compared against snapshot: **{prev_label}**)  
**Safety Policy:** Label-only filters (`Unwanted` / `Receipts`). **Never delete or archive mail. Never block `form-submission@squarespace.info`.**

---

## 1. Week-over-Week Diff (for Gemini Sunday 9:30 AM Check)

### New Blocked Domains / Senders
{_bullets(diff_new_blocked, "No new blocked domains/senders since last snapshot.")}

### Newly Promoted Learned Rules (3 right / 0 wrong)
{_bullets([f"`{r}`" for r in diff["new_promoted_rules"]], "No newly promoted rules since last snapshot.")}

### Updated Confirmed Pricing
{_bullets(diff["updated_pricing"], "No pricing changes since last snapshot.")}

### Updated Confirmed FAQ / Policies
{_bullets(diff["updated_faqs"], "No FAQ/policy changes since last snapshot.")}

---

## 2. Candidate `criteria.from` → `Unwanted` Filters (Shadow Mode)
{hyg_lines}
* **Protected relay domains (never block):** `form-submission@squarespace.info`, `squarespace.com`, `google.com`.
* **Receipt/billing emails protected from blocking:** {len(hyg['receipt_candidates'])}.

---

## 3. Inbox Triage Snapshot
* **Total emails analyzed:** {len(email_list)}
* **New inquiries:** {counts['NEW_INQUIRY']} · **Ongoing threads:** {counts['REAL_CLIENT_THREAD']}
* **Blocked at 0 body tokens:** {saved} · **Audit events logged:** {audit_sum['total']}

## 4. Studio Knowledge & Voice Profile
* **Improve completion:** {k_stats['confirmed']} / {k_stats['total']} confirmed (`{k_stats['needs_review']}` needs review)
* **Sent replies learned:** {vp['count']} (avg {vp['avg_words']} words, preferred greeting `{vp['preferred_greeting']}`)

## 5. Booking Pipeline Pulse
* **Open inquiries:** {bs['inquiries']} · **Booked:** {bs['booked']} · **Editing:** {bs['editing']} · **Delivered:** {bs['delivered']}
* **Estimated active value:** ${bs['active_value']:,.0f}

## 6. Open Notes for Next Automated Review
{note_lines}

## 7. Recent Per-Email Feedback Context
{sub_lines}

## 8. Vertical Integration Bridges
* **Career Pipeline (`c:\\Scripts\\Pipeline`):** {'Connected (read-only detected)' if career['available'] else 'Not found'}
"""


def write_digest(
    emails: Iterable[EmailMeta],
    output_path: Path | None = None,
    *,
    also_write_docs: bool = True,
    update_snapshot: bool = False,
    **kwargs: Any,
) -> Path:
    md = build_digest_markdown(emails, update_snapshot=update_snapshot, **kwargs)
    target = Path(output_path) if output_path else DEFAULT_DIGEST_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(md, encoding="utf-8")
    if also_write_docs and output_path is None:
        DOCS_DIGEST_PATH.parent.mkdir(parents=True, exist_ok=True)
        DOCS_DIGEST_PATH.write_text(md, encoding="utf-8")
    return target
