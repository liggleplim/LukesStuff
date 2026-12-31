"""Phase 3: Shadow-mode mailbox hygiene, repeat-sender filter proposals & safe attachment naming.

Strictly read-only on Gmail: analyzes local `data/emails.json` metadata to propose
zero-token Gmail filters (Unwanted / Receipts) for Luke's approval.
"""
from __future__ import annotations

import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable

from gmail_assistant.config import OWN_ACCOUNTS
from gmail_assistant.triage import EmailMeta
from gmail_assistant.trust import extract_address, extract_domain, load_trust_config

_RECEIPT_TERMS = ("receipt", "invoice", "bill is ready", "wireless bill", "payment", "order confirmation", "statement")
_ILLEGAL_WIN = re.compile(r'[\\/:*?"<>|\x00-\x1f]')
_RESERVED_WIN = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}
_FREE_MAIL = frozenset({"gmail.com", "yahoo.com", "outlook.com", "hotmail.com", "icloud.com", "aol.com"})


def safe_filename(name: str, *, max_len: int = 90, default: str = "attachment") -> str:
    """Leaf-only Windows-safe attachment filename (adapted from Pipeline_Logistics mail_trust.py)."""
    s = str(name or "").replace("\\", "/").split("/")[-1]
    s = _ILLEGAL_WIN.sub("_", s).strip().rstrip(". ")
    base, dot, ext = s.rpartition(".")
    if not dot or len(ext) > 8 or not base:
        base, ext = s, ""
    else:
        ext = "." + ext
    base = base.rstrip(". ") or default
    if base.split(".")[0].upper() in _RESERVED_WIN:
        base = "_" + base
    if len(base) + len(ext) > max_len:
        base = base[: max(1, max_len - len(ext))].rstrip(". ") or default
    return base + ext


def analyze_hygiene(
    emails: Iterable[EmailMeta],
    *,
    trust_path: Path | None = None,
    min_repeat: int = 2,
) -> dict[str, Any]:
    """Return shadow-mode filter proposals from real email metadata."""
    trust_cfg = load_trust_config(trust_path)
    blocked_d = {str(d).lower() for d in trust_cfg.get("blocked_domains", [])}
    own_addrs = {a.lower() for a in OWN_ACCOUNTS}

    domain_counts: Counter[str] = Counter()
    domain_samples: dict[str, list[str]] = defaultdict(list)
    domain_receipts: Counter[str] = Counter()
    receipt_candidates: list[dict[str, str]] = []

    for em in emails:
        addr = extract_address(em.sender)
        dom = extract_domain(em.sender)
        if not addr or addr in own_addrs or dom in _FREE_MAIL or not dom:
            continue
        domain_counts[dom] += 1
        if len(domain_samples[dom]) < 2 and em.subject:
            domain_samples[dom].append(em.subject[:80])
        blob = f"{em.subject} {em.snippet}".lower()
        if any(term in blob for term in _RECEIPT_TERMS):
            domain_receipts[dom] += 1
            receipt_candidates.append({
                "message_id": em.message_id,
                "sender": em.sender,
                "domain": dom,
                "subject": em.subject[:100],
                "gmail_query": f"from:{dom}",
                "suggested_label": "Receipts",
            })

    unwanted_proposals = []
    for dom, count in domain_counts.most_common(15):
        if count < min_repeat:
            continue
        if domain_receipts[dom] > 0:
            # Never propose blocking a billing/receipt domain
            continue
        unwanted_proposals.append({
            "domain": dom,
            "count": count,
            "already_blocked": dom in blocked_d,
            "suggested_label": "Unwanted",
            "gmail_query": f"from:{dom}",
            "samples": domain_samples[dom],
        })

    return {
        "unwanted_proposals": unwanted_proposals,
        "receipt_candidates": receipt_candidates[:15],
        "unique_domains": len(domain_counts),
    }
