"""Unit tests for LukesStuff Gmail Assistant core engine and learning loop."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from gmail_assistant import audit, bookings, career_bridge, deliverables, digest, feedback, gmail_filters, hygiene, knowledge, learner, ledger, promotion, style_learner, sync, trust
from gmail_assistant.sample_data import SAMPLE_EMAILS
from gmail_assistant.triage import (
    NEW_INQUIRY,
    OTHER,
    REAL_CLIENT_THREAD,
    VENDOR_PITCH_NOISE,
    EmailMeta,
    triage_email,
)


class TestTriageKnownCases(unittest.TestCase):
    def _by_id(self, msg_id: str) -> EmailMeta:
        return next(e for e in SAMPLE_EMAILS if e.message_id == msg_id)

    def test_karly_ongoing_thread_drafts_in_same_account(self) -> None:
        res = triage_email(self._by_id("msg-karly-01"))
        self.assertEqual(res.classification, REAL_CLIENT_THREAD)
        self.assertEqual(res.action, "draft_reply")
        self.assertEqual(res.draft_account, "lukeporterfilms@gmail.com")
        self.assertFalse(res.tokens_saved)

    def test_marisa_past_wedding_footage_drafts(self) -> None:
        res = triage_email(self._by_id("msg-marisa-01"))
        self.assertEqual(res.classification, REAL_CLIENT_THREAD)
        self.assertEqual(res.action, "draft_reply")

    def test_new_wedding_inquiry_notifies_only(self) -> None:
        res = triage_email(self._by_id("msg-new-inq-01"))
        self.assertEqual(res.classification, NEW_INQUIRY)
        self.assertEqual(res.action, "notify_only")

    def test_oct12_self_sent_blocked_layer1(self) -> None:
        res = triage_email(self._by_id("msg-self-01"))
        self.assertEqual(res.action, "block")
        self.assertEqual(res.layer, "layer1_zero_token")
        self.assertEqual(res.sender_tier, "self")
        self.assertTrue(res.tokens_saved)

    def test_sep25_cold_outreach_blocked(self) -> None:
        res = triage_email(self._by_id("msg-cold-01"))
        self.assertEqual(res.classification, VENDOR_PITCH_NOISE)
        self.assertEqual(res.action, "block")
        self.assertTrue(res.tokens_saved)

    def test_seo_vendor_blocked_layer1_sales_prefix(self) -> None:
        res = triage_email(self._by_id("msg-seo-01"))
        self.assertEqual(res.action, "block")
        self.assertEqual(res.layer, "layer1_zero_token")
        self.assertTrue(res.tokens_saved)

    def test_job_alert_blocked_layer1(self) -> None:
        res = triage_email(self._by_id("msg-indeed-01"))
        self.assertEqual(res.classification, OTHER)
        self.assertEqual(res.action, "block")
        self.assertEqual(res.layer, "layer1_zero_token")

    def test_newsletter_blocked_layer1(self) -> None:
        res = triage_email(self._by_id("msg-news-01"))
        self.assertEqual(res.action, "block")
        self.assertEqual(res.layer, "layer1_zero_token")

    def test_unwanted_label_blocks_even_with_wedding_keyword(self) -> None:
        em = EmailMeta(
            message_id="m-u1",
            sender="Vendor <hi@spammydomain.com>",
            recipient="lukeporterfilms@gmail.com",
            subject="Wedding video inquiry",
            labels=("Unwanted",),
        )
        res = triage_email(em)
        self.assertEqual(res.classification, VENDOR_PITCH_NOISE)
        self.assertEqual(res.layer, "layer1_zero_token")

    def test_client_inquiries_followup_without_keyword(self) -> None:
        em = EmailMeta(
            message_id="m-c1",
            sender="Sarah <sarah@example.com>",
            recipient="lukeporterfilms@gmail.com",
            subject="Re: Saturday",
            snippet="Sounds great, see you at 2pm!",
            labels=("Client-Inquiries",),
            has_luke_reply=True,
        )
        res = triage_email(em)
        self.assertEqual(res.classification, REAL_CLIENT_THREAD)
        self.assertEqual(res.action, "draft_reply")


class TestLearningAndPromotionLoop(unittest.TestCase):
    def test_learn_promote_and_instant_demote(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            # Add 3 Unwanted emails from the same non-freemail vendor domain
            for i in range(3):
                feedback.record_label_feedback(
                    message_id=f"u-{i}",
                    sender=f"rep{i}@mannireaches.com",
                    subject=f"Quick follow-up {i}",
                    snippet="Want more wedding leads?",
                    label="Unwanted",
                    base=base,
                )

            proposed = learner.propose_from_feedback(base=base)
            self.assertEqual(len(proposed), 1)
            prop = proposed[0]
            self.assertEqual(prop["target_label"], "Unwanted")
            self.assertEqual(prop["match"], {"sender": ["mannireaches.com"]})
            self.assertFalse(promotion.is_live(prop["id"], base=base))

            # Approve -> evaluate -> should promote at 3 right / 0 wrong
            feedback.set_proposal_status(prop["id"], "active", base=base)
            events = promotion.evaluate(base=base)
            self.assertEqual(events[0]["event"], "promote")
            self.assertTrue(promotion.is_live(prop["id"], base=base))

            # Kill-switch pauses live status
            promotion.set_paused(True, base=base)
            self.assertFalse(promotion.is_live(prop["id"], base=base))
            promotion.set_paused(False, base=base)
            self.assertTrue(promotion.is_live(prop["id"], base=base))

            # One wrong outcome immediately demotes
            feedback.record_label_feedback(
                message_id="u-wrong",
                sender="owner@mannireaches.com",
                subject="Actual wedding booking",
                snippet="My sister wants to hire you",
                label="Client-Inquiries",
                base=base,
            )
            events = promotion.evaluate(base=base)
            self.assertEqual(events[0]["event"], "demote")
            self.assertFalse(promotion.is_live(prop["id"], base=base))

    def test_ledger_dedup(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            lp = Path(td) / "seen.json"
            self.assertTrue(ledger.record_seen("abc", classification=NEW_INQUIRY, layer="layer2", path=lp))
            self.assertFalse(ledger.record_seen("abc", classification=NEW_INQUIRY, layer="layer2", path=lp))
            self.assertTrue(ledger.has_seen("abc", path=lp))

    def test_trust_blocked_domain(self) -> None:
        cfg = {"enforce": False, "blocked_domains": ["mannireaches.com"]}
        self.assertEqual(trust.tier_of_sender("Manni <mannikinra@mannireaches.com>", cfg), "blocked")
        self.assertEqual(trust.tier_of_sender("Luke <lukeoporter@gmail.com>", cfg), "self")

    def test_gemini_handoff_contains_key_rules(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            md_path = gmail_filters.write_gemini_handoff(
                Path(td) / "GEMINI_HANDOFF.md",
                base=Path(td) / "fb",
                trust_path=Path(td) / "trust.json",
                knowledge_path=Path(td) / "knowledge.json",
            )
            text = md_path.read_text(encoding="utf-8")
            self.assertIn("-from:lukeoporter@gmail.com", text)
            self.assertIn("-from:lukeporterfilms@gmail.com", text)
            self.assertIn("-label:Unwanted", text)
            self.assertIn("label:Client-Inquiries", text)
            self.assertIn("xLuke", text)
            self.assertIn("VENDOR_PITCH_NOISE", text)
            # Unconfirmed default pricing must NOT appear in live handoff
            self.assertNotIn("$2,800 - $3,800", text)

    def test_knowledge_confirmation_flows_to_handoff_and_audit_logs(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            kp = Path(td) / "knowledge.json"
            ap = Path(td) / "audit.jsonl"
            stats_before = knowledge.completion_stats(kp)
            self.assertGreater(stats_before["needs_review"], 0)

            knowledge.upsert_pricing(
                item_id="pkg-essential",
                name="Essential Wedding Film",
                value="$3,200 - $4,000",
                includes="8 hrs coverage + highlight film",
                status="confirmed",
                path=kp,
            )
            knowledge.answer_question("q-share-pricing", "Quote starting ranges", path=kp)
            stats_after = knowledge.completion_stats(kp)
            self.assertEqual(stats_after["confirmed"], 2)

            md_path = gmail_filters.write_gemini_handoff(
                Path(td) / "GEMINI_HANDOFF.md",
                base=Path(td) / "fb",
                trust_path=Path(td) / "trust.json",
                knowledge_path=kp,
            )
            text = md_path.read_text(encoding="utf-8")
            self.assertIn("$3,200 - $4,000", text)
            self.assertIn("Quote starting ranges", text)

            audit.log_event(kind="triage", message_id="m1", classification=NEW_INQUIRY, tokens_saved=False, path=ap)
            audit.log_event(kind="triage", message_id="m2", classification=OTHER, tokens_saved=True, path=ap)
            summary = audit.summarize_events(path=ap)
            self.assertEqual(summary["total"], 2)
            self.assertEqual(summary["tokens_saved"], 1)

    def test_style_learner_tracks_edits_and_voice_profile(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            slp = Path(td) / "sent_style_log.jsonl"
            tp = Path(td) / "templates.json"
            style_learner.save_templates(style_learner.default_templates(), tp)

            entry = style_learner.record_sent_example(
                scenario="NEW_INQUIRY",
                template_id="tpl-new-inquiry",
                subject="Re: June 2027 Wedding",
                draft_text="Hi Elena! I would love to help with your wedding.\n\nThanks so much!\n\nxLuke",
                sent_text="Hey Elena! So excited for you two — June 19 works great! Let's hop on a quick call this week.\n\nThanks so much!\n\nxLuke",
                note="Shorter, warmer, mention date right away",
                path=slp,
                templates_path=tp,
            )
            self.assertTrue(entry["edited"])
            self.assertGreater(entry["edit_pct"], 0.0)
            self.assertEqual(entry["features"]["greeting"], "Hey")
            self.assertTrue(entry["features"]["has_xluke_signoff"])

            prof = style_learner.compute_voice_profile(path=slp)
            self.assertEqual(prof["count"], 1)
            self.assertEqual(prof["preferred_greeting"], "Hey")
            self.assertEqual(prof["xluke_signoff_rate"], 100.0)
            self.assertIn("Shorter, warmer, mention date right away", prof["notes"])

            tpls = style_learner.load_templates(tp)
            inq = next(t for t in tpls if t["id"] == "tpl-new-inquiry")
            self.assertEqual(inq["uses"], 1)

            md_path = gmail_filters.write_gemini_handoff(
                Path(td) / "GEMINI_HANDOFF.md",
                base=Path(td) / "fb",
                trust_path=Path(td) / "trust.json",
                knowledge_path=Path(td) / "knowledge.json",
                templates_path=tp,
                sent_log_path=slp,
            )
            text = md_path.read_text(encoding="utf-8")
            self.assertIn("Learned Voice Profile", text)
            self.assertIn("Shorter, warmer, mention date right away", text)

    def test_sync_ingest_sent_and_gap_detection(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            ep = Path(td) / "emails.json"
            lp = Path(td) / "ledger.json"
            ap = Path(td) / "audit.jsonl"
            slp = Path(td) / "sent.jsonl"
            kp = Path(td) / "knowledge.json"

            batch = [
                {
                    "id": "g-1",
                    "threadId": "t-1",
                    "from": "Alex <alex@example.com>",
                    "to": "lukeporterfilms@gmail.com",
                    "subject": "Wedding inquiry + second shooter?",
                    "snippet": "Hi Luke, do you offer a second shooter and rush delivery?",
                    "date": "2026-12-30T10:00:00Z",
                },
                {
                    "id": "g-2",
                    "from": "Luke Porter <lukeoporter@gmail.com>",
                    "to": "lukeporterfilms@gmail.com",
                    "subject": "Self note",
                    "snippet": "testing",
                    "date": "2026-12-30T10:01:00Z",
                },
            ]
            res1 = sync.ingest_emails(batch, emails_path=ep, ledger_path=lp, audit_path=ap)
            self.assertEqual(res1["added"], 2)
            self.assertEqual(res1["tokens_saved"], 1)  # self-send blocked at layer 1
            res2 = sync.ingest_emails(batch, emails_path=ep, ledger_path=lp, audit_path=ap)
            self.assertEqual(res2["added"], 0)
            self.assertEqual(res2["skipped"], 2)

            sent_res = sync.ingest_sent_emails(
                [{"id": "s-1", "subject": "Re: Hi", "sent_text": "Hey Alex! Happy to chat.\n\nThanks so much!\n\nxLuke"}],
                sent_log_path=slp,
                ledger_path=lp,
            )
            self.assertEqual(sent_res["added"], 1)
            sent_res_dup = sync.ingest_sent_emails(
                [{"id": "s-1", "subject": "Re: Hi", "sent_text": "Hey Alex! Happy to chat.\n\nThanks so much!\n\nxLuke"}],
                sent_log_path=slp,
                ledger_path=lp,
            )
            self.assertEqual(sent_res_dup["added"], 0)

            gaps = sync.detect_knowledge_gaps(
                [EmailMeta(message_id="g-1", sender="alex@example.com", recipient="lukeporterfilms@gmail.com",
                           subject="Wedding inquiry", snippet="Do you offer a second shooter and rush delivery?")],
                knowledge_path=kp,
            )
            self.assertEqual(len(gaps), 2)

    def test_bookings_pipeline_crud_and_summary(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            bp = Path(td) / "bookings.json"
            created = bookings.upsert_booking(
                client_name="Jordan & Mia",
                email="jordan@example.com",
                event_date="2027-09-10",
                service="Full-Day Cinema",
                value="$4,500",
                stage="inquiry",
                path=bp,
            )
            self.assertEqual(created["stage"], "inquiry")
            moved = bookings.move_stage(created["id"], "retainer_paid", path=bp)
            self.assertEqual(moved["stage"], "retainer_paid")
            summary = bookings.pipeline_summary(bp)
            self.assertEqual(summary["total"], 4)
            self.assertGreaterEqual(summary["active_value"], 4500.0)

    def test_hygiene_protects_receipts_and_sanitizes_filenames(self) -> None:
        self.assertEqual(hygiene.safe_filename(r"..\..\CON.pdf"), "_CON.pdf")
        self.assertEqual(hygiene.safe_filename("bad:name*?.pdf"), "bad_name__.pdf")
        emails = [
            EmailMeta(message_id="h1", sender="Promo <deals@spamshop.com>", recipient="lukeoporter@gmail.com", subject="Flash Sale 70%"),
            EmailMeta(message_id="h2", sender="Promo <deals@spamshop.com>", recipient="lukeoporter@gmail.com", subject="Ending tonight"),
            EmailMeta(message_id="h3", sender="Billing <billing@att.com>", recipient="lukeoporter@gmail.com", subject="Your wireless bill is ready"),
            EmailMeta(message_id="h4", sender="Billing <billing@att.com>", recipient="lukeoporter@gmail.com", subject="Payment confirmation"),
        ]
        with tempfile.TemporaryDirectory() as td:
            rep = hygiene.analyze_hygiene(emails, trust_path=Path(td) / "trust.json")
            doms = [p["domain"] for p in rep["unwanted_proposals"]]
            self.assertIn("spamshop.com", doms)
            self.assertNotIn("att.com", doms)  # billing/receipt domain protected
            self.assertEqual(len(rep["receipt_candidates"]), 2)

            md = digest.build_digest_markdown(
                emails,
                base=Path(td) / "fb",
                trust_path=Path(td) / "trust.json",
                knowledge_path=Path(td) / "knowledge.json",
                bookings_path=Path(td) / "bookings.json",
                sent_log_path=Path(td) / "sent.jsonl",
                audit_path=Path(td) / "audit.jsonl",
            )
            self.assertIn("Weekly Review & Audit Digest", md)
            self.assertIn("spamshop.com", md)

    def test_weekly_diff_and_protected_squarespace_relay(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            sp = Path(td) / "snapshot.json"
            tp = Path(td) / "trust.json"
            kp = Path(td) / "knowledge.json"
            bp = Path(td) / "bookings.json"
            emails = [
                EmailMeta(message_id="sq1", sender="Form <form-submission@squarespace.info>", recipient="lukeporterfilms@gmail.com", subject="Form Submission 1"),
                EmailMeta(message_id="sq2", sender="Form <form-submission@squarespace.info>", recipient="lukeporterfilms@gmail.com", subject="Form Submission 2"),
                EmailMeta(message_id="no1", sender="Promo <hi@badpromo.com>", recipient="lukeoporter@gmail.com", subject="Sale 1"),
                EmailMeta(message_id="no2", sender="Promo <hi@badpromo.com>", recipient="lukeoporter@gmail.com", subject="Sale 2"),
            ]
            # First run establishes snapshot
            md1 = digest.build_digest_markdown(
                emails, base=Path(td) / "fb", trust_path=tp, knowledge_path=kp,
                bookings_path=bp, sent_log_path=Path(td) / "sent.jsonl",
                audit_path=Path(td) / "audit.jsonl", snapshot_path=sp, update_snapshot=True,
            )
            self.assertIn('criteria.from: "badpromo.com"', md1)
            self.assertNotIn('criteria.from: "squarespace.info"', md1)

            # Second run after adding a blocked domain should report the diff
            trust.save_trust_config({"enforce": False, "blocked_domains": ["newspam.io"]}, tp)
            md2 = digest.build_digest_markdown(
                emails, base=Path(td) / "fb", trust_path=tp, knowledge_path=kp,
                bookings_path=bp, sent_log_path=Path(td) / "sent.jsonl",
                audit_path=Path(td) / "audit.jsonl", snapshot_path=sp, update_snapshot=True,
            )
            self.assertIn("`newspam.io`", md2)

    def test_deliverables_and_career_bridge(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            dp = Path(td) / "deliverables.json"
            item = deliverables.upsert_deliverable(
                client_name="Taylor & Sam",
                project="Full Wedding Film",
                status="delivered",
                link="https://example.com/taylor",
                drive_location="Archive / 2026 / Taylor",
                expires_on="2027-06-01",
                path=dp,
            )
            self.assertEqual(item["status"], "delivered")
            self.assertEqual(len(deliverables.load_deliverables(dp)), 3)

            # Missing Pipeline root returns safe unavailable state
            missing = career_bridge.load_career_pulse(pipeline_root=Path(td) / "no_such_dir")
            self.assertFalse(missing["available"])

            # Fake Pipeline report returns exact counts
            pr = Path(td) / "pipe"
            (pr / "data").mkdir(parents=True)
            (pr / "data" / "gmail-connector-reply-report-latest.json").write_text('{"replies": [{}, {}]}', encoding="utf-8")
            (pr / "data" / "gmail-connector-interview-requests-latest.json").write_text('{"interviews": [{}]}', encoding="utf-8")
            pulse = career_bridge.load_career_pulse(pipeline_root=pr)
            self.assertTrue(pulse["available"])
            self.assertEqual(pulse["replies"], 2)
            self.assertEqual(pulse["interviews"], 1)


if __name__ == "__main__":
    unittest.main()
