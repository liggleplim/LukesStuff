"""Phase 4a: Freelance Lead & Booking Pipeline store.

Stages follow a real wedding/video studio workflow:
    inquiry -> call_booked -> contract_sent -> retainer_paid -> shot -> editing -> delivered
"""
from __future__ import annotations

import json
import os
import re
import time
import uuid
from pathlib import Path
from typing import Any

from gmail_assistant.config import DATA_DIR

DEFAULT_BOOKINGS_PATH = DATA_DIR / "bookings.json"

STAGES: tuple[str, ...] = (
    "inquiry",
    "call_booked",
    "contract_sent",
    "retainer_paid",
    "shot",
    "editing",
    "delivered",
    "archived",
)

STAGE_LABELS: dict[str, str] = {
    "inquiry": "Inquiry",
    "call_booked": "Call Booked",
    "contract_sent": "Contract Sent",
    "retainer_paid": "Retainer Paid",
    "shot": "Shot",
    "editing": "Editing",
    "delivered": "Delivered",
    "archived": "Archived",
}

_MONEY_RE = re.compile(r"\$?\s*([0-9][0-9,]*(?:\.[0-9]{1,2})?)")


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def default_bookings() -> list[dict[str, Any]]:
    return [
        {
            "id": "bk-karly",
            "client_name": "Karly & Sam Perry",
            "email": "karly.perry@example.com",
            "event_date": "2026-08-15",
            "service": "Essential Wedding Film",
            "value": "$3,400",
            "stage": "editing",
            "account": "lukeporterfilms@gmail.com",
            "deliverable_link": "",
            "notes": "Adding drone clip from ceremony exit to highlight film.",
            "updated_at": _now(),
        },
        {
            "id": "bk-marisa",
            "client_name": "Marisa Bradley",
            "email": "marisa.bradley@example.com",
            "event_date": "2025-10-04",
            "service": "Past Wedding Footage",
            "value": "$3,200",
            "stage": "delivered",
            "account": "lukeporterfilms@gmail.com",
            "deliverable_link": "",
            "notes": "Requested refreshed download link for raw footage archive.",
            "updated_at": _now(),
        },
        {
            "id": "bk-elena",
            "client_name": "Elena Alvarez",
            "email": "elena.alvarez@example.com",
            "event_date": "2027-06-19",
            "service": "Wedding Videography (Sundance)",
            "value": "$3,800",
            "stage": "inquiry",
            "account": "lukeporterfilms@gmail.com",
            "deliverable_link": "",
            "notes": "Checking availability and booking packages.",
            "updated_at": _now(),
        },
    ]


def load_bookings(path: Path | None = None) -> list[dict[str, Any]]:
    p = Path(path) if path else DEFAULT_BOOKINGS_PATH
    if p.exists():
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(data, list):
                return data
        except (OSError, ValueError):
            pass
    return default_bookings()


def save_bookings(bookings: list[dict[str, Any]], path: Path | None = None) -> Path:
    p = Path(path) if path else DEFAULT_BOOKINGS_PATH
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(bookings, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, p)
    return p


def upsert_booking(
    *,
    booking_id: str = "",
    client_name: str,
    email: str = "",
    event_date: str = "",
    service: str = "",
    value: str = "",
    stage: str = "inquiry",
    account: str = "lukeporterfilms@gmail.com",
    deliverable_link: str = "",
    notes: str = "",
    path: Path | None = None,
) -> dict[str, Any]:
    if stage not in STAGES:
        raise ValueError(f"invalid stage: {stage}")
    items = load_bookings(path)
    if booking_id:
        for it in items:
            if it.get("id") == booking_id:
                it.update(
                    client_name=client_name.strip() or it.get("client_name", ""),
                    email=email.strip(),
                    event_date=event_date.strip(),
                    service=service.strip(),
                    value=value.strip(),
                    stage=stage,
                    account=account.strip(),
                    deliverable_link=deliverable_link.strip(),
                    notes=notes.strip(),
                    updated_at=_now(),
                )
                save_bookings(items, path)
                return it
    # Avoid duplicate lead for same email + event_date when created from inbox
    if not booking_id and email:
        em_l = email.strip().lower()
        for it in items:
            if str(it.get("email", "")).lower() == em_l and it.get("stage") != "archived":
                return it
    created = {
        "id": booking_id or ("bk-" + uuid.uuid4().hex[:6]),
        "client_name": client_name.strip() or "New Lead",
        "email": email.strip(),
        "event_date": event_date.strip(),
        "service": service.strip(),
        "value": value.strip(),
        "stage": stage,
        "account": account.strip() or "lukeporterfilms@gmail.com",
        "deliverable_link": deliverable_link.strip(),
        "notes": notes.strip(),
        "updated_at": _now(),
    }
    items.append(created)
    save_bookings(items, path)
    return created


def move_stage(booking_id: str, stage: str, *, path: Path | None = None) -> dict[str, Any] | None:
    if stage not in STAGES:
        raise ValueError(f"invalid stage: {stage}")
    items = load_bookings(path)
    for it in items:
        if it.get("id") == booking_id:
            it["stage"] = stage
            it["updated_at"] = _now()
            save_bookings(items, path)
            return it
    return None


def _parse_money(raw: str) -> float:
    m = _MONEY_RE.search(str(raw or ""))
    if not m:
        return 0.0
    try:
        return float(m.group(1).replace(",", ""))
    except ValueError:
        return 0.0


def pipeline_summary(path: Path | None = None) -> dict[str, Any]:
    items = load_bookings(path)
    by_stage = {s: 0 for s in STAGES}
    active_value = 0.0
    booked_count = 0
    for it in items:
        st = str(it.get("stage", "inquiry"))
        if st in by_stage:
            by_stage[st] += 1
        if st != "archived":
            active_value += _parse_money(str(it.get("value", "")))
        if st in ("retainer_paid", "shot", "editing"):
            booked_count += 1
    return {
        "total": len(items),
        "by_stage": by_stage,
        "inquiries": by_stage["inquiry"],
        "booked": booked_count,
        "editing": by_stage["editing"],
        "delivered": by_stage["delivered"],
        "active_value": round(active_value, 2),
    }
