"""Sender tiering & shadow-mode trust gate (adapted from Pipeline_Logistics mail_trust.py)."""
from __future__ import annotations

import json
import re
from datetime import datetime
from email.utils import parseaddr
from pathlib import Path
from typing import Any

from gmail_assistant.config import DATA_DIR, OWN_ACCOUNTS

DEFAULT_CONFIG_PATH = DATA_DIR / "mail_trust.json"
DEFAULT_AUDIT_PATH = DATA_DIR / "trust_audit.jsonl"

_EMAIL_RE = re.compile(r"[^@\s<>]+@[^@\s<>]+\.[^@\s<>]+")


def extract_address(sender: str) -> str:
    """Return the normalized SMTP address (never trust display name)."""
    _, addr = parseaddr(sender or "")
    addr = addr.strip().lower()
    if "@" in addr:
        return addr
    m = _EMAIL_RE.search(sender or "")
    return m.group(0).lower() if m else ""


def extract_domain(sender: str) -> str:
    addr = extract_address(sender)
    return addr.rsplit("@", 1)[1] if "@" in addr else ""


def load_trust_config(path: Path | None = None) -> dict[str, Any]:
    p = Path(path) if path else DEFAULT_CONFIG_PATH
    try:
        if p.exists():
            data = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
    except (OSError, ValueError):
        pass
    return {
        "enforce": False,  # shadow mode by default
        "known_client_domains": [],
        "known_client_addresses": [],
        "blocked_domains": [],
        "blocked_addresses": [],
    }


def save_trust_config(cfg: dict[str, Any], path: Path | None = None) -> Path:
    p = Path(path) if path else DEFAULT_CONFIG_PATH
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(cfg, indent=2, sort_keys=True), encoding="utf-8")
    tmp.replace(p)
    return p


def _matches_domain(domain: str, candidates: set[str]) -> bool:
    return domain in candidates or any(domain.endswith("." + d) for d in candidates if d)


def tier_of_sender(sender: str, cfg: dict[str, Any] | None = None) -> str:
    """Return one of: 'self', 'blocked', 'known_client', 'unknown'."""
    addr = extract_address(sender)
    if not addr:
        return "unknown"
    if addr in {a.lower() for a in OWN_ACCOUNTS}:
        return "self"

    c = load_trust_config() if cfg is None else cfg
    domain = addr.rsplit("@", 1)[1]

    blocked_a = {str(a).strip().lower() for a in c.get("blocked_addresses", [])}
    blocked_d = {str(d).strip().lower() for d in c.get("blocked_domains", [])}
    if addr in blocked_a or _matches_domain(domain, blocked_d):
        return "blocked"

    known_a = {str(a).strip().lower() for a in c.get("known_client_addresses", [])}
    known_d = {str(d).strip().lower() for d in c.get("known_client_domains", [])}
    if addr in known_a or _matches_domain(domain, known_d):
        return "known_client"

    return "unknown"


def trust_verdict(
    sender: str,
    *,
    subject: str = "",
    cfg: dict[str, Any] | None = None,
    audit_path: Path | None = None,
    log_audit: bool = True,
) -> dict[str, Any]:
    """Evaluate sender trust.

    - 'self' and 'blocked' are always flagged with block=True when enforced (and 'self' is always blocked).
    - 'unknown' is logged in shadow mode; only hard-blocked if enforce=True is explicitly enabled.
    """
    c = load_trust_config() if cfg is None else cfg
    addr = extract_address(sender)
    tier = tier_of_sender(sender, c)
    enforce = bool(c.get("enforce", False))

    if tier == "self":
        block = True
        would_block = True
    elif tier == "blocked":
        block = True
        would_block = True
    elif tier == "known_client":
        block = False
        would_block = False
    else:
        would_block = False
        block = False

    if log_audit and tier != "self":
        ap = Path(audit_path) if audit_path else DEFAULT_AUDIT_PATH
        try:
            ap.parent.mkdir(parents=True, exist_ok=True)
            entry = {
                "ts": datetime.now().isoformat(timespec="seconds"),
                "tier": tier,
                "address": addr,
                "subject": (subject or "")[:120],
                "enforced": enforce and would_block,
            }
            with open(ap, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
        except OSError:
            pass

    return {
        "tier": tier,
        "address": addr,
        "domain": extract_domain(sender),
        "would_block": would_block,
        "block": block,
        "enforce_mode": enforce,
    }
