# Gemini Personal Agent Setup Instructions — Luke Porter Gmail Assistant

Give this file directly to your **Gemini Personal Agent** in the Google Gemini app. It tells the agent *exactly* what to configure in `lukeporterfilms@gmail.com` and `lukeoporter@gmail.com` (and clearly marks the one optional step only a human can do).

---

## Agent Task Checklist

Please perform the following steps across **both** accounts (`lukeporterfilms@gmail.com` and `lukeoporter@gmail.com`):

### Step 1 — Verify / Create Gmail Labels
Confirm these labels exist (create any that are missing):
* `Client-Inquiries` (existing ID `Label_9` — positive allowlist for real client threads)
* `Unwanted` (existing ID `Label_7` — feedback blocklist for spam/cold outreach/vendor pitches)
* `Personal` (existing ID `Label_2` — personal assistant trigger label)
* `Receipts` (optional — for future receipt sorting)

---

### Step 2 — Pause / Clean Up Older Duplicate Scheduled Actions
Keep these older duplicates **paused** (do not delete unless Luke approves):
* `Luke Porter Films Smart AI Email Assistant` (`STATUS_PAUSED`)
* Older duplicate `Luke Porter Personal Email Assistant` (`STATUS_PAUSED`)

---

### Step 3 — Update Active Scheduled Action #1: `Luke Porter Films Work Email Assistant`

* **Status:** `STATUS_ACTIVE`
* **Type:** `email_based`
* **Set Trigger Filter to EXACTLY:**

```text
(label:Client-Inquiries OR (to:(lukeporterfilms@gmail.com OR lukeoporter@gmail.com) (wedding OR videography OR photography OR availability OR booking OR inquiry OR footage OR film OR gallery))) -from:lukeoporter@gmail.com -from:lukeporterfilms@gmail.com -label:Unwanted -unsubscribe -from:noreply -from:no-reply -from:donotreply -from:info@ -from:support@ -from:news@ -from:marketing@ -from:hello@ -from:sales@ -from:team@ -from:billing@ -from:indeed.com -from:linkedin.com -from:ziprecruiter.com -from:glassdoor.com -subject:"job alert" -subject:"recommended jobs" -category:promotions -category:updates -category:social -subject:"Automatic reply" -subject:"Out of Office" -subject:"Auto-reply" -subject:"Undeliverable" -"SEO" -"backlinks" -"guest post" -"lead generation" -"virtual assistant" -"outsource" -"video editing service" -"sponsored" -"partnership opportunity" -"quick question" -"book a call"
```

* **Set Prompt to EXACTLY:**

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

### Step 4 — Update Active Scheduled Action #2: `Luke Porter Personal Email Assistant`

* **Status:** `STATUS_ACTIVE`
* **Type:** `email_based`
* **Set Trigger Filter to EXACTLY:**

```text
label:Personal -from:lukeoporter@gmail.com -from:lukeporterfilms@gmail.com -label:Unwanted -unsubscribe -from:noreply -from:no-reply -from:donotreply -from:billing@ -from:news@ -from:marketing@ -category:promotions -category:updates -category:social -subject:"Automatic reply" -subject:"Out of Office" -subject:"Auto-reply" -subject:"Undeliverable"
```

* **Prompt Rules:** Same metadata-first triage rule, exact receiving-account draft rule, **never auto-send**, and strict `'Thanks so much!\n\nxLuke'` sign-off.

---

### Step 5 — Gmail Filter Rules (Zero-Token Blocklist)
If you have permission to create native Gmail filters, add:
* Known cold-outreach sender `mannikinra@mannireaches.com` (and domain `@mannireaches.com`) → Apply label `Unwanted` (Skip Inbox optional — **ask Luke first before skipping inbox or archiving**).
* Do **NOT** create auto-delete filters. Never delete mail automatically.

---

### Step 6 — Reference Luke's Confirmed Studio Knowledge
When drafting replies, use **only** the confirmed pricing, FAQs, answered prompts, and approved templates from `docs/GEMINI_HANDOFF.md` (which Luke exports from his local HUD).

---

### Step 7 — Confirm Back to Luke
Reply with a short checklist showing:
1. Labels verified/created.
2. Scheduled Action #1 & #2 updated (and old duplicates confirmed paused).
3. Any Gmail filters created or skipped.
4. Any step you could **not** perform due to permissions.

---

## Optional Human-Only Step (for Local HUD Sync)
The Gemini app cannot open `script.google.com` or create Apps Script time triggers. If you want your local HUD (`http://127.0.0.1:8787`) to automatically receive live `emails.json` and `sent.json` exports:
1. Open [script.google.com](https://script.google.com) on each Gmail account.
2. Paste `scripts/apps_script_export.gs` from `LukesStuff`.
3. Run `exportLukesStuffSync()` once to authorize.
4. Add a 30-minute time-driven trigger and sync/copy `emails.json` + `sent.json` from Drive folder `LukesStuff_Sync` into `c:\Scripts\LukesStuff\data\`.
