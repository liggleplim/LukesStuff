"""Greedy precision/support rule learner (adapted from Pipeline_Logistics category_rules.py).

Learns sender-domain and subject-phrase rules from Luke's labeled submissions.
Never activates rules automatically — outputs proposals for human review.
"""
from __future__ import annotations

import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable

from gmail_assistant import feedback
from gmail_assistant.config import (
    MIN_PRECISION,
    MIN_SUPPORT_DOMAIN,
    MIN_SUPPORT_SUBJECT,
    OWN_ACCOUNTS,
)
from gmail_assistant.trust import extract_domain

_WORD_RE = re.compile(r"[a-z]{3,}")
_STOP_WORDS = frozenset({
    "the", "and", "for", "with", "you", "your", "from", "this", "that",
    "have", "are", "was", "were", "will", "would", "can", "about", "our",
    "fwd", "re", "hey", "hello", "thanks", "thank",
})
MAX_RULES_PER_LABEL = 10
MAX_LABELS_PER_FEATURE = 2
FREE_MAIL_DOMAINS = frozenset({"gmail.com", "yahoo.com", "outlook.com", "hotmail.com", "icloud.com", "aol.com"})


def _subject_candidates(subject: str) -> set[str]:
    words = [w for w in _WORD_RE.findall((subject or "").lower()) if w not in _STOP_WORDS]
    out = {w for w in words if len(w) >= 4}
    out |= {f"{a} {b}" for a, b in zip(words, words[1:])}
    return out


def learn_rules(
    examples: Iterable[dict[str, Any]],
    *,
    min_support_domain: int = MIN_SUPPORT_DOMAIN,
    min_support_subject: int = MIN_SUPPORT_SUBJECT,
    min_precision: float = MIN_PRECISION,
) -> list[dict[str, Any]]:
    """Return candidate rule dicts sorted by support descending."""
    rows = []
    own_domains = {a.split("@", 1)[1].lower() for a in OWN_ACCOUNTS}
    for ex in examples:
        label = str(ex.get("label", "")).strip()
        if not label:
            continue
        domain = extract_domain(str(ex.get("sender", "")))
        subject = str(ex.get("subject", "")).lower()
        # Never turn gmail.com or Luke's own domain into a blanket block rule
        if domain in FREE_MAIL_DOMAINS or domain in own_domains:
            domain = ""
        rows.append({"domain": domain, "subject": subject, "label": label})

    if not rows:
        return []

    feat_msgs: dict[tuple[str, str], set[int]] = defaultdict(set)
    for i, r in enumerate(rows):
        if r["domain"]:
            feat_msgs[("sender", r["domain"])].add(i)
        for phrase in _subject_candidates(r["subject"]):
            feat_msgs[("subject", phrase)].add(i)

    # Recount subject features by substring match (matching live filter behavior)
    for feat in list(feat_msgs.keys()):
        if feat[0] == "subject":
            val = feat[1]
            feat_msgs[feat] = {i for i, r in enumerate(rows) if val in r["subject"]}

    label_counts = Counter(r["label"] for r in rows)
    passing_labels: dict[tuple[str, str], set[str]] = defaultdict(set)
    per_label: dict[str, tuple[set[int], list[tuple[tuple[str, str], set[int], float]]]] = {}

    for label, total in label_counts.items():
        need_min = min(min_support_domain, min_support_subject)
        if total < need_min:
            continue
        positives = {i for i, r in enumerate(rows) if r["label"] == label}
        good = []
        for feat, msgs in feat_msgs.items():
            need = min_support_subject if feat[0] == "subject" else min_support_domain
            sup = len(msgs)
            if sup < need:
                continue
            hit = len(msgs & positives)
            prec = hit / sup if sup else 0.0
            if hit >= need and prec >= min_precision:
                good.append((feat, msgs & positives, prec))
                passing_labels[feat].add(label)
        per_label[label] = (positives, good)

    candidates: list[dict[str, Any]] = []
    for label, (positives, good) in per_label.items():
        good = [g for g in good if len(passing_labels[g[0]]) <= MAX_LABELS_PER_FEATURE]
        uncovered = set(positives)
        picked = 0
        while good and picked < MAX_RULES_PER_LABEL:
            good.sort(key=lambda g: (len(g[1] & uncovered), -len(g[0][1])), reverse=True)
            feat, pos, prec = good.pop(0)
            gain = len(pos & uncovered)
            if gain < 2:
                break
            uncovered -= pos
            picked += 1
            ftype, fval = feat
            match = {"sender": [fval]} if ftype == "sender" else {"subject": [fval]}
            candidates.append({
                "name": f"{label}: {ftype} '{fval}'",
                "target_label": label,
                "match": match,
                "support": len(feat_msgs[feat]),
                "precision": round(prec, 3),
                "reason": f"Learned from {len(feat_msgs[feat])} labeled emails ({prec * 100:.0f}% precision).",
            })

    candidates.sort(key=lambda c: (-c["support"], -c["precision"], c["name"]))
    return candidates


def propose_from_feedback(*, base: Path | None = None) -> list[dict[str, Any]]:
    """Mine feedback submissions and add any new candidate rules as 'proposed'."""
    subs = feedback.submissions(base=base)
    cands = learn_rules(subs)
    created = []
    for c in cands:
        prop = feedback.add_proposal(
            name=c["name"],
            target_label=c["target_label"],
            match=c["match"],
            support=c["support"],
            precision=c["precision"],
            reason=c["reason"],
            status="proposed",
            base=base,
        )
        created.append(prop)
    return created
