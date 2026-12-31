"""Phase 4b: Deliverables & Archive Tracker for wedding films & past-client footage."""
from __future__ import annotations

import json
import os
import time
import uuid
from pathlib import Path
from typing import Any

from gmail_assistant.config import DATA_DIR

DEFAULT_DELIVERABLES_PATH = DATA_DIR / "deliverables.json"
DELIVERABLE_STATUSES = ("editing", "delivered", "link_expired", "archived")


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def default_deliverables() -> list[dict[str, Any]]:
    return [
        {
            "id": "dlv-karly",
            "client_name": "Karly & Sam Perry",
            "project": "Essential Wedding Film + Drone Exit",
            "status": "editing",
            "link": "",
            "drive_location": "Archive Drive / 2026 / Perry",
            "expires_on": "",
            "notes": "Adding ceremony exit drone clip.",
            "updated_at": _now(),
        },
        {
            "id": "dlv-marisa",
            "client_name": "Marisa Bradley",
            "project": "Full Wedding + Raw Footage Archive",
            "status": "link_expired",
            "link": "",
            "drive_location": "Archive Drive / 2025 / Bradley",
            "expires_on": "2026-10-04",
            "notes": "Client asked for refreshed raw footage link.",
            "updated_at": _now(),
        },
    ]


def load_deliverables(path: Path | None = None) -> list[dict[str, Any]]:
    p = Path(path) if path else DEFAULT_DELIVERABLES_PATH
    if p.exists():
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(data, list):
                return data
        except (OSError, ValueError):
            pass
    return default_deliverables()


def save_deliverables(items: list[dict[str, Any]], path: Path | None = None) -> Path:
    p = Path(path) if path else DEFAULT_DELIVERABLES_PATH
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(items, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, p)
    return p


def upsert_deliverable(
    *,
    item_id: str = "",
    client_name: str,
    project: str = "",
    status: str = "editing",
    link: str = "",
    drive_location: str = "",
    expires_on: str = "",
    notes: str = "",
    path: Path | None = None,
) -> dict[str, Any]:
    if status not in DELIVERABLE_STATUSES:
        raise ValueError(f"invalid deliverable status: {status}")
    items = load_deliverables(path)
    if item_id:
        for it in items:
            if it.get("id") == item_id:
                it.update(
                    client_name=client_name.strip() or it.get("client_name", ""),
                    project=project.strip(),
                    status=status,
                    link=link.strip(),
                    drive_location=drive_location.strip(),
                    expires_on=expires_on.strip(),
                    notes=notes.strip(),
                    updated_at=_now(),
                )
                save_deliverables(items, path)
                return it
    created = {
        "id": item_id or ("dlv-" + uuid.uuid4().hex[:6]),
        "client_name": client_name.strip() or "Client Project",
        "project": project.strip(),
        "status": status,
        "link": link.strip(),
        "drive_location": drive_location.strip(),
        "expires_on": expires_on.strip(),
        "notes": notes.strip(),
        "updated_at": _now(),
    }
    items.append(created)
    save_deliverables(items, path)
    return created
