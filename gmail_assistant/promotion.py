"""Per-rule promotion & instant-demotion engine (adapted from Pipeline_Logistics promotion.py).

- Promote: rule is 'active', right >= PROMOTION_MIN_RIGHT (3), wrong == 0, not paused.
- Demote:  at the VERY FIRST wrong outcome (wrong > 0), or when switched off/rejected.
- Pause:   global kill-switch file `promotion_off` stops all live promotions immediately.
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any

from gmail_assistant import feedback
from gmail_assistant.config import FEEDBACK_DIR, PROMOTION_MIN_RIGHT
from gmail_assistant.triage import evaluate_rule_match
from gmail_assistant.trust import extract_address

STATE_FILE = "promotions.json"
PAUSE_FILE = "promotion_off"


def _base(base: Path | None = None) -> Path:
    b = Path(base) if base else FEEDBACK_DIR
    b.mkdir(parents=True, exist_ok=True)
    return b


def load_state(*, base: Path | None = None) -> dict[str, Any]:
    p = _base(base) / STATE_FILE
    if not p.exists():
        return {"rules": {}}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("rules"), dict):
            return data
    except (OSError, ValueError):
        pass
    return {"rules": {}}


def save_state(state: dict[str, Any], *, base: Path | None = None) -> Path:
    p = _base(base) / STATE_FILE
    tmp = p.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, p)
    return p


def is_paused(*, base: Path | None = None) -> bool:
    return (_base(base) / PAUSE_FILE).exists()


def set_paused(paused: bool, *, base: Path | None = None) -> bool:
    pf = _base(base) / PAUSE_FILE
    if paused:
        pf.write_text(f"paused {time.strftime('%Y-%m-%dT%H:%M:%S')}\n", encoding="utf-8")
    elif pf.exists():
        pf.unlink()
    return is_paused(base=base)


def replay_outcomes(*, base: Path | None = None) -> dict[str, dict[str, Any]]:
    """Replay every active rule against Luke's labeled submissions."""
    rules = feedback.active_rules(base=base)
    subs = feedback.submissions(base=base)
    stats: dict[str, dict[str, Any]] = {}
    for rule in rules:
        rid = rule["id"]
        target = str(rule.get("target_label", "")).lower()
        match = rule.get("match") or {}
        right = 0
        wrong = 0
        for sub in subs:
            sender = extract_address(str(sub.get("sender", ""))) or str(sub.get("sender", ""))
            hit = evaluate_rule_match(
                match,
                subject=str(sub.get("subject", "")),
                text=str(sub.get("snippet", "")),
                sender=sender,
            )
            if not hit:
                continue
            actual = str(sub.get("label", "")).lower()
            if actual == target:
                right += 1
            else:
                wrong += 1
        stats[rid] = {
            "name": rule.get("name", rid),
            "target_label": rule.get("target_label", ""),
            "right": right,
            "wrong": wrong,
        }
    return stats


def evaluate(*, base: Path | None = None, min_right: int = PROMOTION_MIN_RIGHT) -> list[dict[str, Any]]:
    """Evaluate all rules and return promotion/demotion events."""
    stats = replay_outcomes(base=base)
    state = load_state(base=base)
    active = {r["id"]: r for r in feedback.active_rules(base=base)}
    paused = is_paused(base=base)
    stamp = time.strftime("%Y-%m-%dT%H:%M:%S")
    events: list[dict[str, Any]] = []

    for rid in set(stats.keys()) | set(state["rules"].keys()):
        st = stats.get(rid, {"name": rid, "right": 0, "wrong": 0})
        cur = state["rules"].get(rid, {})
        live = bool(cur.get("live"))
        rule = active.get(rid)
        name = (rule or {}).get("name") or st.get("name") or rid

        demote_reason = ""
        if live and rule is None:
            demote_reason = "rule switched off or rejected"
        elif live and st.get("wrong", 0) > 0:
            demote_reason = f"{st['wrong']} wrong outcome(s) — demoted at first miss"

        if demote_reason:
            cur.update(live=False, demoted_at=stamp, reason=demote_reason, name=name,
                       right=st.get("right", 0), wrong=st.get("wrong", 0))
            cur.setdefault("history", []).append({"ts": stamp, "event": "demote", "why": demote_reason})
            state["rules"][rid] = cur
            events.append({"event": "demote", "rule_id": rid, "name": name, "reason": demote_reason})
            continue

        if (not live) and rule is not None and (not paused) and st.get("right", 0) >= min_right and st.get("wrong", 0) == 0:
            why = f"{st['right']} right, 0 wrong against Luke's labeled emails"
            cur.update(live=True, since=stamp, reason=why, name=name, right=st["right"], wrong=0)
            cur.setdefault("history", []).append({"ts": stamp, "event": "promote", "why": why})
            state["rules"][rid] = cur
            events.append({"event": "promote", "rule_id": rid, "name": name, "reason": why})
        elif rid in state["rules"]:
            cur["right"] = st.get("right", 0)
            cur["wrong"] = st.get("wrong", 0)

    save_state(state, base=base)
    return events


def is_live(rule_id: str, *, base: Path | None = None) -> bool:
    if is_paused(base=base):
        return False
    return bool(load_state(base=base)["rules"].get(rule_id, {}).get("live"))
