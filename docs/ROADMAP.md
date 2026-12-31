# LukesStuff — Architecture & Phased Roadmap

> Goal: Grow `LukesStuff` into a personal & freelance executive-assistant hub that gets measurably smarter over time — grounded in real hard data, zero vendor lock-in, and safe-first automation (never auto-sends, shadow-mode before enforce).

---

## Guiding Architecture

```text
  ┌────────────────────────────────────────────────────────────────┐
  │                 LukesStuff Local Hub (Source of Truth)         │
  │  http://127.0.0.1:8787  ·  Desktop + Startup Windowless Host   │
  │                                                                │
  │  ┌──────────┐  ┌──────────┐  ┌───────────┐  ┌───────────────┐  │
  │  │  Triage  │  │ Improve  │  │ Templates │  │  Audit &      │  │
  │  │  & Trust │  │ Knowledge│  │ & Voice   │  │  Rule Engine  │  │
  │  └────┬─────┘  └────┬─────┘  └─────┬─────┘  └───────┬───────┘  │
  │       └─────────────┴──────────────┴────────────────┘          │
  │                     data/ (git-ignored)                        │
  └───────────────┬────────────────────────────────┬───────────────┘
                  │ read-only metadata sync        │ docs/GEMINI_HANDOFF.md
                  ▼                                ▼
     Gmail (lukeporterfilms + lukeoporter)   Gemini Personal Agent
     + future: Drive / Calendar / Receipts   (always-on mobile runner)
```

### Non-Negotiable Safety Invariants (Inherited from `Pipeline_Logistics`)
1. **Never auto-send** — every outbound email stays a draft in the exact receiving account, ending with `Thanks so much!\n\nxLuke`.
2. **Read-only / shadow-mode first** — log *would-block* and *would-file* decisions before enabling real enforcement.
3. **Human-approved learning** — rules start as `proposed`, go `LIVE` at **3 right / 0 wrong**, and **demote immediately on the first miss**.
4. **Only confirmed knowledge reaches live prompts** — unconfirmed `needs_review` items never leak into replies.
5. **No secrets or personal mail in Git** — all tokens, logs, and raw mail state stay inside git-ignored `data/`.

---

## Phase Breakdown

### Phase 0 — Foundation & Permanent Home Base ✅ Done
- Private repo `liggleplim/LukesStuff` initialized locally at `c:\Scripts\LukesStuff`.
- Windowless permanent launcher (`hud/launch_hud.pyw`), single-instance port guard, Desktop + Startup shortcuts (`http://127.0.0.1:8787`).
- Dark-mode halation/glow HUD design system.

### Phase 1 — Gmail Assistant v1 (Zero-Token + Learning Core) ✅ Done
- Layer 1 zero-token filters + Layer 2 metadata triage (`triage.py`, `trust.py`, `ledger.py`).
- Feedback store, greedy precision/support learner, per-rule promotion & instant demotion (`feedback.py`, `learner.py`, `promotion.py`).
- **Improve** tab with progressive knowledge builder (`knowledge.py`, **18/18 confirmed**).
- **Templates & Voice** tab with draft-vs-sent diffing and voice profile (`style_learner.py`).
- Audit log (`audit.py`) and live export to `docs/GEMINI_HANDOFF.md`.
- 16/16 offline unit tests passing.

### Phase 2 — Live Read-Only Gmail Feed & Real Sent-Mail Learning *(Next)*
- Connect `lukeporterfilms@gmail.com` and `lukeoporter@gmail.com` **read-only**.
- Scheduled incremental sync writing metadata (`MINIMAL` format) into `data/emails.json`.
- Auto-ingest **Sent** replies into `sent_style_log.jsonl` (so the voice profile learns automatically without manual copy-paste).
- **Gap detector**: scan new client inquiries for unanswered topics (e.g., rush fees, travel, raw archive) and auto-add prompts to **Improve → Open Prompts for Luke**.
- **Duplicate/reply dedup** by stable `message_id` / `thread_id`.

### Phase 3 — Attachment Intake, Sorting & Mailbox Cleaning Arms
- **Safe attachment downloader**: contracts, timelines, shot lists, and receipts routed to structured local folders with leaf-safe filename sanitization (matching `mail_trust.py`).
- **Cleaning & sorting proposals (shadow mode first)**: newsletter/promo cleanup, receipt auto-labeling (`Receipts`), and repeat-offender `Unwanted` filter suggestions — every bulk action logged with an undo list.

### Phase 4 — Studio Ops (Bookings, Deliverables & Invoices)
- **Lead & Booking Pipeline** tab: `New Inquiry → Call Booked → Contract Sent → Retainer Paid → Shot → Editing → Delivered`.
- **Deliverables & Archive Tracker**: track delivered gallery/footage links, drive retention, and expiry dates (answers past-client emails like Marisa Bradley's in seconds).
- **Invoice & Retainer Nudges**: detect unpaid balances or overdue follow-ups and stage reminder drafts (never auto-sent).

### Phase 5 — Weekly Review / Audit Loop & Unified Personal HUD
- **Weekly Audit Digest** powered by `data/audit_log.jsonl`: precision report, promoted/demoted rules, top noise senders, unanswered prompts, and token savings.
- **One-click Handoff Refresh**: keep `docs/GEMINI_HANDOFF.md` synced cleanly with the Gemini Personal Agent.
- **Optional read-only career bridge**: surface a compact summary card from `c:\Scripts\Pipeline` (job-application replies/interviews) inside the same HUD so you have one true home base.

---

## Decisions to Lock Before Starting Phase 2

1. **Live Gmail connector:**
   - *Option A (Recommended):* Python read-only **Gmail API OAuth** script in `LukesStuff` (fastest, cleanest, handles both accounts + Sent mail + attachments later).
   - *Option B:* **Google Apps Script** writing a JSON export to Google Drive / local sync folder (zero OAuth client setup in Google Cloud).
2. **Sent-mail privacy scope:** Only ingest Sent replies in threads matching `Client-Inquiries` / studio keywords, or all non-`Personal` Sent mail?
3. **Phase order:** Go straight into **Phase 2 (Live Read-Only Gmail Feed)**, or also add a lightweight **Phase 4a (Lead/Booking Pipeline tracker)** right alongside it?
