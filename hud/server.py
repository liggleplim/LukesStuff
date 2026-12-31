"""Local web HUD server for Luke's Personal & Freelance home base (stdlib Python only)."""
from __future__ import annotations

import json
import mimetypes
import sys
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from gmail_assistant import audit, bookings, career_bridge, deliverables, digest, feedback, gmail_filters, hygiene, knowledge, learner, promotion, style_learner, sync, trust  # noqa: E402
from gmail_assistant.config import OWN_ACCOUNTS, SIGN_OFF  # noqa: E402
from gmail_assistant.sample_data import SAMPLE_EMAILS  # noqa: E402
from gmail_assistant.triage import EmailMeta, triage_email  # noqa: E402

STATIC_DIR = Path(__file__).resolve().parent / "static"


def _load_emails() -> list[EmailMeta]:
    """Load imported emails from data/emails.json if present, else audit-based samples."""
    custom = ROOT / "data" / "emails.json"
    if custom.exists():
        try:
            raw = json.loads(custom.read_text(encoding="utf-8"))
            if isinstance(raw, list) and raw:
                return [
                    EmailMeta(
                        message_id=str(item.get("message_id", "")),
                        thread_id=str(item.get("thread_id", "")),
                        sender=str(item.get("sender", "")),
                        recipient=str(item.get("recipient", "")),
                        subject=str(item.get("subject", "")),
                        snippet=str(item.get("snippet", "")),
                        labels=tuple(item.get("labels", ())),
                        has_luke_reply=bool(item.get("has_luke_reply", False)),
                        has_list_unsubscribe=bool(item.get("has_list_unsubscribe", False)),
                        history=str(item.get("history", "")),
                        received_at=str(item.get("received_at", "")),
                        account=str(item.get("account", "")),
                    )
                    for item in raw
                ]
        except (OSError, ValueError):
            pass
    return list(SAMPLE_EMAILS)


def build_state() -> dict[str, Any]:
    trust_cfg = trust.load_trust_config()
    proposals = feedback.load_proposals()
    active_rules = [p for p in proposals if p.get("status") == "active"]
    promo_state = promotion.load_state().get("rules", {})

    emails = _load_emails()
    items = []
    counts = {
        "total": len(emails),
        "new_inquiry": 0,
        "ongoing_thread": 0,
        "blocked": 0,
        "tokens_saved": 0,
        "points": feedback.total_points(),
    }

    for em in emails:
        res = triage_email(em, trust_cfg=trust_cfg, active_rules=active_rules, log_audit=False)
        if res.classification == "NEW_INQUIRY":
            counts["new_inquiry"] += 1
        elif res.classification == "REAL_CLIENT_THREAD":
            counts["ongoing_thread"] += 1
        if res.action == "block":
            counts["blocked"] += 1
        if res.tokens_saved:
            counts["tokens_saved"] += 1
        items.append({
            "message_id": em.message_id,
            "thread_id": em.thread_id,
            "sender": em.sender,
            "recipient": em.recipient,
            "account": em.account or res.draft_account,
            "subject": em.subject,
            "snippet": em.snippet,
            "labels": list(em.labels),
            "has_luke_reply": em.has_luke_reply,
            "received_at": em.received_at,
            "triage": res.to_dict(),
        })

    enriched_proposals = []
    for p in proposals:
        ps = promo_state.get(p["id"], {})
        enriched_proposals.append({
            **p,
            "live": promotion.is_live(p["id"]),
            "right": int(ps.get("right", 0)),
            "wrong": int(ps.get("wrong", 0)),
            "promo_reason": ps.get("reason", ""),
        })

    k_data = knowledge.load_knowledge()
    k_stats = knowledge.completion_stats()
    audit_events = audit.read_events(limit=40)
    audit_summary = audit.summarize_events()
    templates = style_learner.load_templates()
    voice_profile = style_learner.compute_voice_profile()
    sent_examples = style_learner.load_sent_examples(limit=20)
    booking_items = bookings.load_bookings()
    booking_summary = bookings.pipeline_summary()
    hygiene_report = hygiene.analyze_hygiene(emails)
    deliverable_items = deliverables.load_deliverables()
    career_pulse = career_bridge.load_career_pulse()

    return {
        "counts": {**counts, "needs_review": k_stats["needs_review"], "knowledge_confirmed": k_stats["confirmed"]},
        "accounts": list(OWN_ACCOUNTS),
        "sign_off": SIGN_OFF,
        "using_sample_data": not (ROOT / "data" / "emails.json").exists(),
        "emails": items,
        "proposals": enriched_proposals,
        "promotion_paused": promotion.is_paused(),
        "trust": trust_cfg,
        "knowledge": k_data,
        "knowledge_stats": k_stats,
        "templates": templates,
        "voice_profile": voice_profile,
        "sent_examples": sent_examples,
        "bookings": booking_items,
        "booking_summary": booking_summary,
        "booking_stages": [{"id": s, "label": bookings.STAGE_LABELS[s]} for s in bookings.STAGES],
        "deliverables": deliverable_items,
        "career_pulse": career_pulse,
        "hygiene": hygiene_report,
        "audit": {"events": audit_events, "summary": audit_summary},
        "review_notes": feedback.load_review_notes(limit=30),
        "submissions": list(reversed(feedback.submissions()[-30:])),
        "submissions_count": len(feedback.submissions()),
        "filters": {
            "work_query": gmail_filters.build_work_trigger_query(),
            "personal_query": gmail_filters.build_personal_trigger_query(),
            "system_prompt": gmail_filters.build_system_prompt(),
            "handoff_md": gmail_filters.render_gemini_handoff_md(),
        },
    }


class HudHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return  # quiet console

    def _send_json(self, payload: dict[str, Any], status: int = HTTPStatus.OK) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _read_json(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0") or 0)
        if length <= 0:
            return {}
        try:
            data = json.loads(self.rfile.read(length).decode("utf-8"))
            return data if isinstance(data, dict) else {}
        except ValueError:
            return {}

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path == "/api/state":
            self._send_json(build_state())
            return

        rel = "index.html" if parsed.path in ("/", "") else parsed.path.lstrip("/")
        target = (STATIC_DIR / rel).resolve()
        if not str(target).startswith(str(STATIC_DIR.resolve())) or not target.is_file():
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        mime, _ = mimetypes.guess_type(str(target))
        data = target.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", (mime or "application/octet-stream") + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        body = self._read_json()

        if parsed.path == "/api/feedback":
            label = str(body.get("label", "")).strip()
            if not label:
                self._send_json({"ok": False, "error": "label required"}, HTTPStatus.BAD_REQUEST)
                return
            doc = feedback.record_label_feedback(
                message_id=str(body.get("message_id", "")),
                sender=str(body.get("sender", "")),
                subject=str(body.get("subject", "")),
                snippet=str(body.get("snippet", "")),
                label=label,
                predicted_label=str(body.get("predicted_label", "")),
                note=str(body.get("note", "")),
            )
            # Optional: add sender directly to blocklist/allowlist if requested
            addr = trust.extract_address(str(body.get("sender", "")))
            if body.get("update_trust") and addr:
                cfg = trust.load_trust_config()
                if label.lower() == "unwanted":
                    cfg["blocked_addresses"] = sorted(set(cfg.get("blocked_addresses", [])) | {addr})
                elif label.lower() == "client-inquiries":
                    cfg["known_client_addresses"] = sorted(set(cfg.get("known_client_addresses", [])) | {addr})
                trust.save_trust_config(cfg)
            events = promotion.evaluate()
            audit.log_event(
                kind="feedback",
                message_id=doc["message_id"],
                sender=doc["sender"],
                subject=doc["subject"],
                classification=label,
                detail=f"labeled {label} (predicted {doc['predicted_label'] or 'none'})",
            )
            self._send_json({"ok": True, "submission": doc, "events": events, "state": build_state()})
            return

        if parsed.path == "/api/learn":
            created = learner.propose_from_feedback()
            events = promotion.evaluate()
            self._send_json({"ok": True, "proposed": len(created), "events": events, "state": build_state()})
            return

        if parsed.path == "/api/proposal/status":
            rid = str(body.get("id", "")).strip()
            status = str(body.get("status", "")).strip()
            try:
                updated = feedback.set_proposal_status(rid, status)
            except ValueError as exc:
                self._send_json({"ok": False, "error": str(exc)}, HTTPStatus.BAD_REQUEST)
                return
            if not updated:
                self._send_json({"ok": False, "error": "proposal not found"}, HTTPStatus.NOT_FOUND)
                return
            events = promotion.evaluate()
            self._send_json({"ok": True, "proposal": updated, "events": events, "state": build_state()})
            return

        if parsed.path == "/api/promotion/pause":
            paused = promotion.set_paused(bool(body.get("paused", False)))
            self._send_json({"ok": True, "promotion_paused": paused, "state": build_state()})
            return

        if parsed.path == "/api/trust":
            cfg = trust.load_trust_config()
            for key in ("blocked_domains", "blocked_addresses", "known_client_domains", "known_client_addresses"):
                if key in body and isinstance(body[key], list):
                    cfg[key] = sorted({str(v).strip().lower() for v in body[key] if str(v).strip()})
            if "enforce" in body:
                cfg["enforce"] = bool(body["enforce"])
            trust.save_trust_config(cfg)
            self._send_json({"ok": True, "state": build_state()})
            return

        if parsed.path == "/api/knowledge/pricing":
            knowledge.upsert_pricing(
                item_id=str(body.get("id", "")),
                name=str(body.get("name", "")).strip() or "Custom Package",
                value=str(body.get("value", "")),
                recommended_range=str(body.get("recommended_range", "")),
                includes=str(body.get("includes", "")),
                status=str(body.get("status", "confirmed")),
            )
            audit.log_event(kind="knowledge", detail=f"pricing updated: {body.get('name', body.get('id', ''))}")
            self._send_json({"ok": True, "state": build_state()})
            return

        if parsed.path == "/api/knowledge/faq":
            knowledge.upsert_faq(
                item_id=str(body.get("id", "")),
                topic=str(body.get("topic", "")).strip() or "General",
                question=str(body.get("question", "")),
                answer=str(body.get("answer", "")),
                recommended_answer=str(body.get("recommended_answer", "")),
                status=str(body.get("status", "confirmed")),
            )
            audit.log_event(kind="knowledge", detail=f"faq updated: {body.get('topic', body.get('id', ''))}")
            self._send_json({"ok": True, "state": build_state()})
            return

        if parsed.path == "/api/knowledge/answer":
            qid = str(body.get("id", "")).strip()
            ans = str(body.get("answer", "")).strip()
            if not qid:
                self._send_json({"ok": False, "error": "id required"}, HTTPStatus.BAD_REQUEST)
                return
            knowledge.answer_question(qid, ans)
            audit.log_event(kind="knowledge", detail=f"answered prompt {qid}")
            self._send_json({"ok": True, "state": build_state()})
            return

        if parsed.path == "/api/knowledge/question":
            prompt = str(body.get("prompt", "")).strip()
            if not prompt:
                self._send_json({"ok": False, "error": "prompt required"}, HTTPStatus.BAD_REQUEST)
                return
            knowledge.add_open_question(prompt, source=str(body.get("source", "manual")))
            self._send_json({"ok": True, "state": build_state()})
            return

        if parsed.path == "/api/templates/save":
            style_learner.upsert_template(
                template_id=str(body.get("id", "")),
                name=str(body.get("name", "")).strip() or "Custom Template",
                scenario=str(body.get("scenario", "REAL_CLIENT_THREAD")),
                subject_hint=str(body.get("subject_hint", "")),
                body=str(body.get("body", "")),
                status=str(body.get("status", "active")),
            )
            audit.log_event(kind="template", detail=f"saved template: {body.get('name', body.get('id', ''))}")
            self._send_json({"ok": True, "state": build_state()})
            return

        if parsed.path == "/api/style/record":
            sent_text = str(body.get("sent_text", "")).strip()
            if not sent_text:
                self._send_json({"ok": False, "error": "sent_text required"}, HTTPStatus.BAD_REQUEST)
                return
            entry = style_learner.record_sent_example(
                scenario=str(body.get("scenario", "custom")),
                template_id=str(body.get("template_id", "")),
                subject=str(body.get("subject", "")),
                draft_text=str(body.get("draft_text", "")),
                sent_text=sent_text,
                note=str(body.get("note", "")),
            )
            audit.log_event(
                kind="style_learn",
                subject=entry["subject"],
                detail=f"logged sent reply ({entry['edit_pct']}% edited, {entry['features']['word_count']} words)",
            )
            self._send_json({"ok": True, "entry": entry, "state": build_state()})
            return

        if parsed.path == "/api/bookings/save":
            try:
                item = bookings.upsert_booking(
                    booking_id=str(body.get("id", "")),
                    client_name=str(body.get("client_name", "")),
                    email=str(body.get("email", "")),
                    event_date=str(body.get("event_date", "")),
                    service=str(body.get("service", "")),
                    value=str(body.get("value", "")),
                    stage=str(body.get("stage", "inquiry")),
                    account=str(body.get("account", "lukeporterfilms@gmail.com")),
                    deliverable_link=str(body.get("deliverable_link", "")),
                    notes=str(body.get("notes", "")),
                )
            except ValueError as exc:
                self._send_json({"ok": False, "error": str(exc)}, HTTPStatus.BAD_REQUEST)
                return
            audit.log_event(kind="booking", detail=f"saved booking: {item['client_name']} ({item['stage']})")
            self._send_json({"ok": True, "booking": item, "state": build_state()})
            return

        if parsed.path == "/api/bookings/stage":
            bid = str(body.get("id", "")).strip()
            stage = str(body.get("stage", "")).strip()
            try:
                item = bookings.move_stage(bid, stage)
            except ValueError as exc:
                self._send_json({"ok": False, "error": str(exc)}, HTTPStatus.BAD_REQUEST)
                return
            if not item:
                self._send_json({"ok": False, "error": "booking not found"}, HTTPStatus.NOT_FOUND)
                return
            audit.log_event(kind="booking", detail=f"moved {item['client_name']} -> {stage}")
            self._send_json({"ok": True, "booking": item, "state": build_state()})
            return

        if parsed.path == "/api/sync/scan":
            emails = _load_emails()
            gaps = sync.detect_knowledge_gaps(emails)
            sent_res = {"added": 0, "skipped": 0}
            if sync.DEFAULT_SENT_INBOX_PATH.exists():
                try:
                    raw_sent = json.loads(sync.DEFAULT_SENT_INBOX_PATH.read_text(encoding="utf-8"))
                    if isinstance(raw_sent, list):
                        sent_res = sync.ingest_sent_emails(raw_sent)
                except (OSError, ValueError):
                    pass
            audit.log_event(
                kind="sync_scan",
                detail=f"gaps found: {len(gaps)}, sent ingested: {sent_res['added']}",
            )
            self._send_json({"ok": True, "gaps_added": len(gaps), "sent_ingested": sent_res["added"], "state": build_state()})
            return

        if parsed.path == "/api/review-notes/add":
            text = str(body.get("note", "")).strip()
            if not text:
                self._send_json({"ok": False, "error": "note required"}, HTTPStatus.BAD_REQUEST)
                return
            item = feedback.add_review_note(text, category=str(body.get("category", "general")))
            audit.log_event(kind="review_note", detail=f"[{item['category']}] {text[:120]}")
            self._send_json({"ok": True, "note": item, "state": build_state()})
            return

        if parsed.path == "/api/deliverables/save":
            try:
                item = deliverables.upsert_deliverable(
                    item_id=str(body.get("id", "")),
                    client_name=str(body.get("client_name", "")),
                    project=str(body.get("project", "")),
                    status=str(body.get("status", "editing")),
                    link=str(body.get("link", "")),
                    drive_location=str(body.get("drive_location", "")),
                    expires_on=str(body.get("expires_on", "")),
                    notes=str(body.get("notes", "")),
                )
            except ValueError as exc:
                self._send_json({"ok": False, "error": str(exc)}, HTTPStatus.BAD_REQUEST)
                return
            audit.log_event(kind="deliverable", detail=f"saved deliverable: {item['client_name']} ({item['status']})")
            self._send_json({"ok": True, "deliverable": item, "state": build_state()})
            return

        if parsed.path == "/api/hygiene/block-domain":
            dom = str(body.get("domain", "")).strip().lower()
            if not dom:
                self._send_json({"ok": False, "error": "domain required"}, HTTPStatus.BAD_REQUEST)
                return
            cfg = trust.load_trust_config()
            cfg["blocked_domains"] = sorted(set(cfg.get("blocked_domains", [])) | {dom})
            trust.save_trust_config(cfg)
            audit.log_event(kind="hygiene", detail=f"blocked domain: {dom}")
            self._send_json({"ok": True, "state": build_state()})
            return

        if parsed.path == "/api/digest/generate":
            emails = _load_emails()
            out = digest.write_digest(emails)
            md = out.read_text(encoding="utf-8")
            audit.log_event(kind="digest", detail=f"generated {out.name}")
            self._send_json({"ok": True, "path": str(out), "markdown": md, "state": build_state()})
            return

        if parsed.path == "/api/weekly-review/run":
            emails = _load_emails()
            gaps = sync.detect_knowledge_gaps(emails)
            proposed = learner.propose_from_feedback()
            promo_events = promotion.evaluate()
            digest_path = digest.write_digest(emails)
            handoff_path = gmail_filters.write_gemini_handoff()
            audit.log_event(
                kind="weekly_review",
                detail=f"emails={len(emails)} gaps={len(gaps)} proposed={len(proposed)} promo_events={len(promo_events)}",
            )
            self._send_json({
                "ok": True,
                "summary": {
                    "emails": len(emails),
                    "gaps": len(gaps),
                    "proposed": len(proposed),
                    "promo_events": len(promo_events),
                    "digest_path": str(digest_path),
                    "handoff_path": str(handoff_path),
                },
                "markdown": digest_path.read_text(encoding="utf-8"),
                "state": build_state(),
            })
            return

        if parsed.path == "/api/export-handoff":
            out = gmail_filters.write_gemini_handoff()
            audit.log_event(kind="export", detail=f"exported {out.name}")
            self._send_json({"ok": True, "path": str(out), "state": build_state()})
            return

        self._send_json({"ok": False, "error": "not found"}, HTTPStatus.NOT_FOUND)


def serve(host: str = "127.0.0.1", port: int = 8787, open_browser: bool = False) -> None:
    url = f"http://{host}:{port}"
    try:
        server = ThreadingHTTPServer((host, port), HudHandler)
    except OSError:
        print(f"Luke's HUD is already running at {url}")
        if open_browser:
            webbrowser.open(url)
        return
    print(f"Luke's Personal & Freelance HUD running at {url}  (Ctrl+C to stop)")
    if open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    no_open = "--no-browser" in sys.argv
    port_num = 8787
    for arg in sys.argv[1:]:
        if arg.startswith("--port="):
            port_num = int(arg.split("=", 1)[1])
    serve(port=port_num, open_browser=not no_open)
