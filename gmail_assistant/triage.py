"""Zero-token Layer 1 filter + Layer 2 metadata triage + structured rule matcher.

Patterns adapted from Pipeline_Logistics (trigger_rules.py, mail_trust.py) and
Pipeline (studio_intake_filter.py).
"""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from typing import Any, Iterable, Mapping

from gmail_assistant.config import (
    AUTO_REPLY_SUBJECTS,
    AUTOMATED_PREFIXES,
    JOB_ALERT_DOMAINS,
    JOB_ALERT_TERMS,
    OWN_ACCOUNTS,
    VENDOR_PITCH_TERMS,
    WORK_INQUIRY_KEYWORDS,
)
from gmail_assistant.trust import extract_address, extract_domain, trust_verdict

# Classification buckets matching the Gemini Assistant system prompt
REAL_CLIENT_THREAD = "REAL_CLIENT_THREAD"
NEW_INQUIRY = "NEW_INQUIRY"
VENDOR_PITCH_NOISE = "VENDOR_PITCH_NOISE"
OTHER = "OTHER"

MATCH_KEYS = ("any", "all", "none", "subject", "sender", "thread", "replying_to")


@dataclass(frozen=True)
class EmailMeta:
    """Minimal/metadata-only view of an email (no HTML body required)."""

    message_id: str
    sender: str
    recipient: str
    subject: str
    snippet: str = ""
    thread_id: str = ""
    labels: tuple[str, ...] = ()
    has_luke_reply: bool = False
    has_list_unsubscribe: bool = False
    history: str = ""
    received_at: str = ""
    account: str = ""


@dataclass(frozen=True)
class TriageResult:
    classification: str
    layer: str              # "layer1_zero_token" | "layer2_triage"
    action: str             # "block" | "notify_only" | "draft_reply"
    tokens_saved: bool      # True when stopped before fetching full body / LLM
    draft_account: str      # Exact receiving account (for ongoing threads)
    sender_tier: str
    reasons: tuple[str, ...]
    matched_rules: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def phrase_regex(phrase: str) -> re.Pattern[str]:
    """Case-insensitive whole-word phrase regex where '*' matches up to 40 chars."""
    parts = [re.escape(x.strip()) for x in phrase.split("*")]
    body = r".{0,40}?".join(p for p in parts)
    prefix = r"(?<!\w)" if phrase[:1].isalnum() else ""
    suffix = r"(?!\w)" if phrase[-1:].isalnum() else ""
    return re.compile(prefix + body + suffix, re.IGNORECASE | re.DOTALL)


def evaluate_rule_match(
    match: Mapping[str, Iterable[str]],
    *,
    subject: str = "",
    text: str = "",
    sender: str = "",
    history: str = "",
) -> bool:
    """Structured AND-of-clauses rule evaluation (adapted from trigger_rules.py)."""
    if not any(list(match.get(k, ())) for k in MATCH_KEYS if k != "none"):
        return False
    whole = f"{subject}\n{text}"
    sender_l = (sender or "").lower()

    any_terms = [p for p in match.get("any", ()) if p.strip("* ")]
    if any_terms and not any(phrase_regex(p).search(whole) for p in any_terms):
        return False

    for p in match.get("all", ()):
        if p.strip("* ") and not phrase_regex(p).search(whole):
            return False

    for p in match.get("none", ()):
        if p.strip("* ") and phrase_regex(p).search(whole):
            return False

    subj_terms = [p for p in match.get("subject", ()) if p.strip("* ")]
    if subj_terms and not any(phrase_regex(p).search(subject or "") for p in subj_terms):
        return False

    sender_terms = [p.lower() for p in match.get("sender", ()) if p.strip()]
    if sender_terms and not any(p in sender_l for p in sender_terms):
        return False

    thread_terms = [p for p in match.get("thread", ()) if p.strip("* ")]
    if thread_terms and not any(phrase_regex(p).search(history or "") for p in thread_terms):
        return False

    return True


def _receiving_account(email: EmailMeta) -> str:
    if email.account and email.account.lower() in {a.lower() for a in OWN_ACCOUNTS}:
        return email.account.lower()
    recip = extract_address(email.recipient)
    if recip in {a.lower() for a in OWN_ACCOUNTS}:
        return recip
    return ""


def _label_set(email: EmailMeta) -> set[str]:
    return {lbl.strip().lower() for lbl in email.labels if lbl}


def _has_keyword(text: str, keywords: Iterable[str]) -> list[str]:
    hits = []
    for kw in keywords:
        if phrase_regex(kw).search(text):
            hits.append(kw)
    return hits


def triage_email(
    email: EmailMeta,
    *,
    trust_cfg: dict[str, Any] | None = None,
    active_rules: Iterable[dict[str, Any]] = (),
    log_audit: bool = False,
) -> TriageResult:
    """Classify an email using Layer 1 (0-token rules) then Layer 2 (metadata triage)."""
    sender_addr = extract_address(email.sender)
    sender_domain = extract_domain(email.sender)
    labels = _label_set(email)
    subj_l = (email.subject or "").lower()
    combined = f"{email.subject} {email.snippet}".lower()
    draft_account = _receiving_account(email)

    verdict = trust_verdict(email.sender, subject=email.subject, cfg=trust_cfg, log_audit=log_audit)
    tier = verdict["tier"]

    # --- Layer 1: Zero-token hard exclusions ---
    if "unwanted" in labels:
        return TriageResult(
            classification=VENDOR_PITCH_NOISE,
            layer="layer1_zero_token",
            action="block",
            tokens_saved=True,
            draft_account=draft_account,
            sender_tier=tier,
            reasons=("labeled Unwanted (feedback blocklist)",),
        )

    if tier == "self":
        return TriageResult(
            classification=OTHER,
            layer="layer1_zero_token",
            action="block",
            tokens_saved=True,
            draft_account=draft_account,
            sender_tier=tier,
            reasons=(f"self-sent from own account ({sender_addr})",),
        )

    if tier == "blocked":
        return TriageResult(
            classification=VENDOR_PITCH_NOISE,
            layer="layer1_zero_token",
            action="block",
            tokens_saved=True,
            draft_account=draft_account,
            sender_tier=tier,
            reasons=(f"sender in blocked trust list ({sender_addr})",),
        )

    if any(prefix in sender_addr for prefix in AUTOMATED_PREFIXES):
        return TriageResult(
            classification=OTHER,
            layer="layer1_zero_token",
            action="block",
            tokens_saved=True,
            draft_account=draft_account,
            sender_tier=tier,
            reasons=(f"automated/sales sender prefix ({sender_addr})",),
        )

    if any(subj_term.lower() in subj_l for subj_term in AUTO_REPLY_SUBJECTS):
        return TriageResult(
            classification=OTHER,
            layer="layer1_zero_token",
            action="block",
            tokens_saved=True,
            draft_account=draft_account,
            sender_tier=tier,
            reasons=("auto-reply or bounce subject",),
        )

    if email.has_list_unsubscribe or "unsubscribe" in combined:
        return TriageResult(
            classification=OTHER,
            layer="layer1_zero_token",
            action="block",
            tokens_saved=True,
            draft_account=draft_account,
            sender_tier=tier,
            reasons=("bulk/newsletter unsubscribe signal",),
        )

    if sender_domain in JOB_ALERT_DOMAINS:
        return TriageResult(
            classification=OTHER,
            layer="layer1_zero_token",
            action="block",
            tokens_saved=True,
            draft_account=draft_account,
            sender_tier=tier,
            reasons=(f"job-board alert domain ({sender_domain})",),
        )

    job_hits = _has_keyword(combined, JOB_ALERT_TERMS)
    if job_hits:
        return TriageResult(
            classification=OTHER,
            layer="layer1_zero_token",
            action="block",
            tokens_saved=True,
            draft_account=draft_account,
            sender_tier=tier,
            reasons=(f"job-alert language: {', '.join(job_hits)}",),
        )

    # Check approved learned rules (Unwanted rules block; Client rules boost)
    matched_rules: list[str] = []
    boosted_client = False
    for rule in active_rules:
        if rule.get("status") not in ("active", "live"):
            continue
        match = rule.get("match") or {}
        if evaluate_rule_match(
            match,
            subject=email.subject,
            text=email.snippet,
            sender=sender_addr or email.sender,
            history=email.history,
        ):
            rid = str(rule.get("id", rule.get("name", "rule")))
            matched_rules.append(rid)
            target = str(rule.get("target_label", "")).lower()
            if target == "unwanted":
                return TriageResult(
                    classification=VENDOR_PITCH_NOISE,
                    layer="layer1_zero_token",
                    action="block",
                    tokens_saved=True,
                    draft_account=draft_account,
                    sender_tier=tier,
                    reasons=(f"matched learned Unwanted rule '{rule.get('name', rid)}'",),
                    matched_rules=tuple(matched_rules),
                )
            if target in ("client-inquiries", "client"):
                boosted_client = True

    # --- Layer 1 positive allowlist: ongoing Client-Inquiries or known client ---
    is_labeled_client = "client-inquiries" in labels or tier == "known_client" or boosted_client

    # --- Layer 2: Cheap metadata triage (vendor pitch detection before body fetch) ---
    pitch_hits = _has_keyword(combined, VENDOR_PITCH_TERMS)
    if pitch_hits and not (is_labeled_client and email.has_luke_reply):
        return TriageResult(
            classification=VENDOR_PITCH_NOISE,
            layer="layer2_triage",
            action="block",
            tokens_saved=True,
            draft_account=draft_account,
            sender_tier=tier,
            reasons=(f"vendor/cold-outreach signal: {', '.join(pitch_hits)}",),
            matched_rules=tuple(matched_rules),
        )

    # Ongoing client thread (Luke already replied)
    if email.has_luke_reply and (is_labeled_client or _has_keyword(combined, WORK_INQUIRY_KEYWORDS)):
        return TriageResult(
            classification=REAL_CLIENT_THREAD,
            layer="layer2_triage",
            action="draft_reply",
            tokens_saved=False,
            draft_account=draft_account,
            sender_tier=tier,
            reasons=("ongoing thread with Luke's prior reply",),
            matched_rules=tuple(matched_rules),
        )

    # New inquiry (positive keyword or client label)
    kw_hits = _has_keyword(combined, WORK_INQUIRY_KEYWORDS)
    if is_labeled_client or kw_hits:
        reasons = []
        if is_labeled_client:
            reasons.append("Client-Inquiries label or known client sender")
        if kw_hits:
            reasons.append(f"inquiry keywords: {', '.join(kw_hits)}")
        return TriageResult(
            classification=NEW_INQUIRY,
            layer="layer2_triage",
            action="notify_only",
            tokens_saved=False,
            draft_account=draft_account,
            sender_tier=tier,
            reasons=tuple(reasons),
            matched_rules=tuple(matched_rules),
        )

    # Personal label fallback
    if "personal" in labels:
        return TriageResult(
            classification=REAL_CLIENT_THREAD if email.has_luke_reply else OTHER,
            layer="layer2_triage",
            action="draft_reply" if email.has_luke_reply else "notify_only",
            tokens_saved=not email.has_luke_reply,
            draft_account=draft_account,
            sender_tier=tier,
            reasons=("labeled Personal",),
            matched_rules=tuple(matched_rules),
        )

    return TriageResult(
        classification=OTHER,
        layer="layer2_triage",
        action="block",
        tokens_saved=True,
        draft_account=draft_account,
        sender_tier=tier,
        reasons=("missing positive client-inquiry or thread signal",),
        matched_rules=tuple(matched_rules),
    )
