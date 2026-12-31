# Gemini Personal Agent Handoff — Luke Porter Films Gmail Assistant

Generated from `LukesStuff` HUD on **2026-12-30 20:34**.
Paste or upload this file to your **Gemini Personal Agent** in the Google Gemini app to sync the latest zero-token filters, triage gate, and rules.

---

## 1. Scheduled Action #1: `Luke Porter Films Work Email Assistant`

* **Status:** `STATUS_ACTIVE`
* **Type:** `email_based`
* **Updated Trigger Filter (Layer 1 — 0 tokens):**

```text
(label:Client-Inquiries OR (to:(lukeporterfilms@gmail.com OR lukeoporter@gmail.com) (wedding OR videography OR photography OR availability OR booking OR inquiry OR footage OR film OR gallery))) -from:lukeporterfilms@gmail.com -from:lukeoporter@gmail.com -label:Unwanted -unsubscribe -from:noreply -from:no-reply -from:donotreply -from:do-not-reply -from:info@ -from:support@ -from:news@ -from:marketing@ -from:hello@ -from:sales@ -from:team@ -from:billing@ -from:indeed.com -from:linkedin.com -from:ziprecruiter.com -from:glassdoor.com -subject:"job alert" -subject:"recommended jobs" -category:promotions -category:updates -category:social -subject:"Automatic reply" -subject:"Out of Office" -subject:"Auto-reply" -subject:"Undeliverable" -"SEO" -"backlinks" -"guest post" -"lead generation" -"virtual assistant" -"outsource" -"video editing service" -"sponsored" -"partnership opportunity" -"quick question" -"book a call"
```

* **Updated Prompt (Layers 2 & 3):**

```text
TOKEN OPTIMIZATION RULE: Always start in metadata-only / MINIMAL format (sender address, subject, snippet, labels, and whether the thread already has a sent message from Luke). Do NOT fetch plaintextBody or full thread history until the email passes triage below.

Step 1 — Cheap Triage (sender + subject + snippet only):
Classify the email into exactly one bucket:
- REAL_CLIENT_THREAD: ongoing conversation with a real client/couple/venue that Luke has already participated in or replied to (including past clients asking about footage/galleries).
- NEW_INQUIRY: a real prospective client asking Luke Porter Films for wedding/video/photo availability, pricing, booking, or a project.
- VENDOR_PITCH_NOISE: anyone trying to sell Luke a service, software, editing, SEO, leads, sponsorships, partnerships, or B2B cold follow-ups (including 'bumping this', 'quick question', 'book a call', or automated/self-sent emails).
- OTHER: newsletters, receipts, job alerts, self-sent applications, or non-client mail.

EXIT RULE: If classified as VENDOR_PITCH_NOISE or OTHER, STOP IMMEDIATELY. Do not fetch plaintextBody, do not load thread history, do not create a draft, and do not send a notification.

Step 2 — Action (only if REAL_CLIENT_THREAD or NEW_INQUIRY):
Fetch plaintextBody (never HTML/CSS) and thread history as needed.
- IF REAL_CLIENT_THREAD:
  Draft a concise 3-4 sentence reply on behalf of Luke Porter Films answering their questions.
  CRITICAL ACCOUNT RULE: Create the draft in the EXACT same receiving account/address (lukeporterfilms@gmail.com or lukeoporter@gmail.com). Never auto-send.
  CRITICAL SIGN-OFF RULE: Never use 'Best Regards', 'Best', or 'Sincerely'. ALWAYS end the draft email body strictly with:
  Thanks so much!
  
  xLuke
  Then send a notification in Gemini Chat with a 2-sentence summary and note that the draft is ready in Gmail.
- IF NEW_INQUIRY:
  Do NOT create a draft email yet. Send an instant notification in Gemini Chat with a 2-sentence briefing (who sent it, requested date/service, and key question) and ask: 'Would you like me to draft a response for this inquiry?'
```

---

## 2. Scheduled Action #2: `Luke Porter Personal Email Assistant`

* **Status:** `STATUS_ACTIVE`
* **Type:** `email_based`
* **Updated Trigger Filter (Layer 1 — 0 tokens):**

```text
label:Personal -from:lukeporterfilms@gmail.com -from:lukeoporter@gmail.com -label:Unwanted -unsubscribe -from:noreply -from:no-reply -from:donotreply -from:billing@ -from:news@ -from:marketing@ -category:promotions -category:updates -category:social -subject:"Automatic reply" -subject:"Out of Office" -subject:"Auto-reply" -subject:"Undeliverable"
```

* **Prompt Rules:** Same metadata-first triage rule, exact receiving-account draft rule, never-auto-send rule, and strict `'Thanks so much!\n\nxLuke'` sign-off rule above.

---

## 3. Older Duplicate Scheduled Actions

Keep these paused (or delete them) so only the two active actions above run:
* `Luke Porter Films Smart AI Email Assistant` (`STATUS_PAUSED`)
* Older duplicate `Luke Porter Personal Email Assistant` (`STATUS_PAUSED`)

---

## 4. Gmail Labels & Feedback Loop

| Label | ID | Role |
| --- | --- | --- |
| `Client-Inquiries` | `Label_9` | Positive allowlist — threads labeled here always trigger even if follow-ups drop keywords. |
| `Unwanted` | `Label_7` | Feedback blocklist — applying this label drops AI token spend to 0 for that sender/thread. |
| `Personal` | `Label_2` | Personal assistant trigger label. |

### Current Synced Blocklist / Allowlist
* **Blocked domains:** *(none yet)*
* **Blocked addresses:** *(none yet)*
* **Known client addresses:** *(none yet)*

### Promoted Learned Rules
- *(None promoted yet — rules go live automatically in the HUD once they reach 3 right / 0 wrong.)*

---

## 5. Confirmed Studio Knowledge (Safe for Drafts)

Only **confirmed** items from the HUD **Improve** tab appear here. Unconfirmed `needs_review` items are intentionally withheld.

### Pricing & Packages
- *(No confirmed pricing yet — review the recommended ranges in the HUD **Improve** tab before Gemini quotes prices.)*

### FAQ & Policies
- *(No confirmed FAQs yet — confirm answers in the HUD **Improve** tab.)*

### Answered Assistant Prompts
- *(No answered prompts yet.)*

---

## 6. What Changed From the Previous Audit
1. **Self-sent exclusion added:** `-from:lukeoporter@gmail.com -from:lukeporterfilms@gmail.com` (fixes the Oct 12 job-application self-send false triggers).
2. **Ongoing thread allowlist added:** `label:Client-Inquiries` ensures follow-up replies from real clients never get missed.
3. **Past-client keywords added:** `footage`, `film`, `gallery`, `quote`, `estimate`, `elopement`.
4. **Zero-token vendor/job exclusions added:** blocks `hello@`, `sales@`, `team@`, `billing@`, job boards (`indeed.com`, `linkedin.com`, etc.), and common B2B pitch phrases.
5. **Strict triage gate before body fetch:** `VENDOR_PITCH_NOISE` and `OTHER` exit immediately without loading `plaintextBody` or thread history.
6. **Note on `VENDOR_PITCH_TERMS`:** Full list (18 phrases) is enforced locally in `gmail_assistant/config.py`; Layer 1 uses the safest subset to avoid false negatives on real clients.
