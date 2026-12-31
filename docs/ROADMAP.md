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
   - *Option B:* **Google Apps Script** writing a JSON export to Google Drive / local sync folder (zero OAuth client setup in Google Cloud). *(Currently active on both accounts!)*
2. **Sent-mail privacy scope:** All non-spam Sent replies (up to **180 days**) so the Voice Learner captures Luke's real voice even during quiet months.
3. **Phase order:** Phases 0–5a are live; next specs below define the **Stale-Thread Radar**, **Mobile Booking Confirmation Webhook**, and **Outreach Arm Plug-In Contract**.

---

## Integration Specs (Upcoming Vertical Arms)

### Spec A — Phase 2: Stale-Thread / Follow-Up Radar
* **Goal:** Quietly surface *only* active `Client-Inquiries` threads and pipeline items that have stalled past a threshold — never spam or promotional mail.
* **Triggers (default threshold: `4-5 days`):**
  1. **Waiting on Luke's reply:** Last message in a `Client-Inquiries` thread is *not* from Luke's account and is `>= 4 days` old.
  2. **Promised deliverable / SSD / tracking:** Thread or `deliverables.json` notes contain `SSD`, `tracking`, `shipping`, `drop`, `send over`, or `link` with status `!= delivered` (e.g., Karly & Ryan's ~500 GB raw footage SSD).
  3. **Unreturned quote / contract:** Booking stage is `inquiry` or `contract_sent` with no stage movement for `>= 5 days`.
* **Action (draft-only):** Surface a single calm card in **Pipeline** + optional Gemini briefing line, with a one-click **`Copy Follow-Up Draft`** button ending strictly with `Thanks so much!\n\nxLuke`.
* **Data contract:** Reads `data/emails.json`, `data/bookings.json`, and `data/deliverables.json`; writes zero mutations to Gmail.

---

### Spec B — Phase 3: Two-Way Mobile Booking Confirmation Webhook
* **Goal:** Let Luke approve or decline a requested wedding date from his phone in 2 seconds — backed by **Google Calendar FreeBusy** as the single source of truth, and **Gmail drafts only** (never auto-send).

| Option | Pros | Cons | Best Fit |
| --- | --- | --- | --- |
| **Telegram Bot** (`Approve` / `Decline` inline buttons + free-text reply) | True two-way replies directly inside one chat thread; inline callback buttons; free; zero extra hosting apps on phone; easy to pass a custom note right into the draft. | Requires creating one BotFather bot token (stored in git-ignored `data/`). | **Recommended** for interactive executive-assistant control + custom reply notes. |
| **ntfy + Mobile Approval Card** (push alert linking to a local/tunneled card) | Ultra-fast 1-minute setup; tiny footprint; great for one-way pings. | True two-way text replies require hosting a tiny reachable web callback / tunnel (Cloudflare Tunnel / Tailscale). | Best for simple one-way alerts if you don't want Telegram. |

* **Safe Booking Flow:**
  1. `NEW_INQUIRY` with a parsed event date triggers a **Google Calendar FreeBusy** check across Luke's primary + studio calendars.
  2. Push alert shows: *Couple · Date · Location · Calendar status (`OPEN` / `CONFLICT` / `HOLD`)* + **`[Approve → Draft Yes]`** · **`[Decline → Draft No]`** · **Reply text** (optional custom note).
  3. Pressing a button **never sends mail** — it creates a Gmail draft in the **exact receiving account** (`lukeporterfilms@gmail.com` or `lukeoporter@gmail.com`) and updates `data/bookings.json` stage (`call_booked` or `archived`).
  4. Every decision is idempotent (keyed by `thread_id + event_date`) and logged to `data/audit_log.jsonl`.

---

### Spec C — Outreach Arm Plug-In Contract (Shared Brain)
* **Goal:** Plug the upcoming outbound outreach arm straight into `LukesStuff` without risking account reputation, cross-contaminating `Client-Inquiries`, or triggering false `NEW_INQUIRY` alerts on cold outbound replies.
* **Shared Sources of Truth:**
  * **`data/mail_trust.json`:** Outreach reads `blocked_domains` / `blocked_addresses` as a hard **do-not-contact** list (never pitch anyone already blocked) and registers verified opt-outs directly into `blocked_addresses`.
  * **Gmail Labels:**
    * Keep `Client-Inquiries` (`Label_9`) strictly for **real inbound/ongoing clients** (never auto-apply to cold prospects).
    * Tag outbound threads with a dedicated label (e.g., `Outreach-Active` or `thread_id` listed in `data/outreach_threads.json`) so replies route to **`OUTREACH_REPLY`** instead of triggering false `NEW_INQUIRY` alerts!
    * Unsubscribes / hard "not interested" / spam replies → `Unwanted` (`Label_7`) + added to `data/mail_trust.json`.
  * **Shared Voice & Copy Rules:**
    * Greeting: `Hey {first_name},` or `Hi {first_name},` (never `Dear`).
    * Forbidden phrase: **never** say `"Wedding Video"` (use wedding film / highlight film / cinema).
    * Sign-off: strictly `Thanks so much!\n\nxLuke` (never `Best Regards`, `Best`, or `Sincerely`).
    * Tone: warm, candid, concise (2–4 short paragraphs, em-dash-free casual pacing).
* **Account Reputation Guardrails:**
  * **Drafts only by default** — never bulk auto-send from `lukeporterfilms@gmail.com` or `lukeoporter@gmail.com`.
  * Rate cap when sending manually/semi-automated (e.g., `<= 10–15` new outreach emails/day per account, randomized spacing).
  * Immediately pause outreach on any bounce spike or spam complaint and log to `data/audit_log.jsonl`.
