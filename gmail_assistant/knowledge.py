"""Progressive executive-assistant knowledge store (pricing, FAQs, voice, open prompts).

Follows the Pipeline_Logistics 'Improve' philosophy:
- Seeds helpful RECOMMENDED starting ranges/answers with status 'needs_review'.
- Nothing unconfirmed is ever injected into live Gemini replies or handoff quotes.
- As Luke confirms/edits items, they earn improvement points and flow into GEMINI_HANDOFF.md.
- Incoming emails can automatically flag new gaps as 'open_questions'.
"""
from __future__ import annotations

import json
import os
import time
import uuid
from pathlib import Path
from typing import Any

from gmail_assistant.config import DATA_DIR, SIGN_OFF

DEFAULT_KNOWLEDGE_PATH = DATA_DIR / "knowledge.json"


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def default_knowledge() -> dict[str, Any]:
    """Recommended starter blueprint for Luke Porter Films (all marked needs_review)."""
    return {
        "updated_at": _now(),
        "voice": {
            "brand_name": "Luke Porter Films",
            "sign_off": SIGN_OFF,
            "reply_style": "Warm, concise (3-4 sentences), professional, never pushy.",
            "never_auto_send": True,
            "notes": "",
            "status": "confirmed",
        },
        "pricing": [
            {
                "id": "pkg-elopement",
                "name": "Elopement / Intimate Film",
                "recommended_range": "$1,500 - $2,500",
                "value": "",
                "includes": "4-6 hrs coverage, 3-5 min highlight film, licensed music, digital delivery.",
                "status": "needs_review",
            },
            {
                "id": "pkg-essential",
                "name": "Essential Wedding Film",
                "recommended_range": "$2,800 - $3,800",
                "value": "",
                "includes": "8 hrs coverage, 5-7 min highlight film, ceremony & vows audio, digital delivery.",
                "status": "needs_review",
            },
            {
                "id": "pkg-full-day",
                "name": "Full-Day Cinema Package",
                "recommended_range": "$4,000 - $5,500",
                "value": "",
                "includes": "10+ hrs coverage, 8-12 min feature film, teaser reel, drone (venue permitting).",
                "status": "needs_review",
            },
            {
                "id": "pkg-raw-addon",
                "name": "Raw Footage Add-On",
                "recommended_range": "$350 - $600",
                "value": "",
                "includes": "All uncut clips via cloud download link or drive.",
                "status": "needs_review",
            },
            {
                "id": "pkg-photo-video",
                "name": "Photo + Video Combo",
                "recommended_range": "$5,000 - $7,500",
                "value": "",
                "includes": "Full-day photo gallery + wedding highlight film.",
                "status": "needs_review",
            },
        ],
        "faqs": [
            {
                "id": "faq-retainer",
                "topic": "Booking & Retainer",
                "question": "How do couples reserve their date?",
                "recommended_answer": "Dates are held with a signed contract and a 25-30% non-refundable retainer; the remaining balance is due 30 days before the wedding.",
                "answer": "",
                "status": "needs_review",
            },
            {
                "id": "faq-turnaround",
                "topic": "Delivery Turnaround",
                "question": "How long until we get our wedding video?",
                "recommended_answer": "Sneak peek / teaser within 1-2 weeks; full highlight film within 6-8 weeks.",
                "answer": "",
                "status": "needs_review",
            },
            {
                "id": "faq-travel",
                "topic": "Travel & Destination",
                "question": "Do you travel outside your home area?",
                "recommended_answer": "Local travel within 60 miles is included; beyond that we quote mileage or flight + lodging at cost.",
                "answer": "",
                "status": "needs_review",
            },
            {
                "id": "faq-raw-archive",
                "topic": "Past Footage / Archive",
                "question": "How long do you keep past wedding footage?",
                "recommended_answer": "Delivered links stay active for 6-12 months; raw footage archive requests depend on drive retention.",
                "answer": "",
                "status": "needs_review",
            },
            {
                "id": "faq-drone",
                "topic": "Drone Coverage",
                "question": "Is drone footage included?",
                "recommended_answer": "Yes, weather, venue rules, and FAA airspace permitting.",
                "answer": "",
                "status": "needs_review",
            },
        ],
        "open_questions": [
            {
                "id": "q-share-pricing",
                "prompt": "When a NEW_INQUIRY asks for pricing, should drafts quote starting ranges or offer a quick discovery call first?",
                "options": ["Quote starting ranges", "Offer a quick call first", "Share a pricing guide link"],
                "answer": "",
                "source": "starter",
                "status": "open",
            },
            {
                "id": "q-season-blocks",
                "prompt": "Are there any blackout dates, busy seasons, or minimum booking rules the assistant should know?",
                "options": [],
                "answer": "",
                "source": "starter",
                "status": "open",
            },
        ],
    }


def load_knowledge(path: Path | None = None) -> dict[str, Any]:
    p = Path(path) if path else DEFAULT_KNOWLEDGE_PATH
    if p.exists():
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except (OSError, ValueError):
            pass
    return default_knowledge()


def save_knowledge(data: dict[str, Any], path: Path | None = None) -> Path:
    p = Path(path) if path else DEFAULT_KNOWLEDGE_PATH
    p.parent.mkdir(parents=True, exist_ok=True)
    data["updated_at"] = _now()
    tmp = p.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, p)
    return p


def upsert_pricing(
    *,
    item_id: str = "",
    name: str,
    value: str = "",
    recommended_range: str = "",
    includes: str = "",
    status: str = "confirmed",
    path: Path | None = None,
) -> dict[str, Any]:
    data = load_knowledge(path)
    items = data.setdefault("pricing", [])
    if item_id:
        for it in items:
            if it.get("id") == item_id:
                it["name"] = name or it.get("name", "")
                if recommended_range:
                    it["recommended_range"] = recommended_range
                it["value"] = value
                it["includes"] = includes
                it["status"] = status
                save_knowledge(data, path)
                return data
    new_item = {
        "id": item_id or ("pkg-" + uuid.uuid4().hex[:6]),
        "name": name.strip(),
        "recommended_range": recommended_range.strip(),
        "value": value.strip(),
        "includes": includes.strip(),
        "status": status,
    }
    items.append(new_item)
    save_knowledge(data, path)
    return data


def upsert_faq(
    *,
    item_id: str = "",
    topic: str,
    question: str = "",
    answer: str = "",
    recommended_answer: str = "",
    status: str = "confirmed",
    path: Path | None = None,
) -> dict[str, Any]:
    data = load_knowledge(path)
    items = data.setdefault("faqs", [])
    if item_id:
        for it in items:
            if it.get("id") == item_id:
                if topic:
                    it["topic"] = topic
                if question:
                    it["question"] = question
                if recommended_answer:
                    it["recommended_answer"] = recommended_answer
                it["answer"] = answer
                it["status"] = status
                save_knowledge(data, path)
                return data
    items.append({
        "id": item_id or ("faq-" + uuid.uuid4().hex[:6]),
        "topic": topic.strip(),
        "question": question.strip(),
        "recommended_answer": recommended_answer.strip(),
        "answer": answer.strip(),
        "status": status,
    })
    save_knowledge(data, path)
    return data


def answer_question(question_id: str, answer: str, path: Path | None = None) -> dict[str, Any]:
    data = load_knowledge(path)
    for q in data.setdefault("open_questions", []):
        if q.get("id") == question_id:
            q["answer"] = answer.strip()
            q["status"] = "answered" if answer.strip() else "open"
            q["answered_at"] = _now()
            break
    save_knowledge(data, path)
    return data


def add_open_question(prompt: str, *, source: str = "email_gap", options: list[str] | None = None, path: Path | None = None) -> dict[str, Any]:
    data = load_knowledge(path)
    qs = data.setdefault("open_questions", [])
    if any(q.get("prompt", "").strip().lower() == prompt.strip().lower() for q in qs):
        return data
    qs.append({
        "id": "q-" + uuid.uuid4().hex[:6],
        "prompt": prompt.strip(),
        "options": options or [],
        "answer": "",
        "source": source,
        "status": "open",
        "created_at": _now(),
    })
    save_knowledge(data, path)
    return data


def confirmed_summary(path: Path | None = None) -> dict[str, Any]:
    """Return ONLY confirmed pricing, FAQs, and answered questions (safe for live prompts)."""
    data = load_knowledge(path)
    return {
        "voice": data.get("voice", {}),
        "pricing": [p for p in data.get("pricing", []) if p.get("status") == "confirmed" and (p.get("value") or p.get("recommended_range"))],
        "faqs": [f for f in data.get("faqs", []) if f.get("status") == "confirmed" and (f.get("answer") or f.get("recommended_answer"))],
        "answers": [q for q in data.get("open_questions", []) if q.get("status") == "answered" and q.get("answer")],
    }


def completion_stats(path: Path | None = None) -> dict[str, int]:
    data = load_knowledge(path)
    pricing = data.get("pricing", [])
    faqs = data.get("faqs", [])
    qs = data.get("open_questions", [])
    confirmed = sum(1 for p in pricing if p.get("status") == "confirmed") + sum(1 for f in faqs if f.get("status") == "confirmed") + sum(1 for q in qs if q.get("status") == "answered")
    total = len(pricing) + len(faqs) + len(qs)
    needs_review = total - confirmed
    return {"confirmed": confirmed, "needs_review": needs_review, "total": total}
