# Gemini Personal Agent Handoff — Luke Porter Films Gmail Assistant

Generated from `LukesStuff` HUD on **2026-12-30 22:08**.
Paste or upload this file to your **Gemini Personal Agent** in the Google Gemini app to sync the latest zero-token filters, triage gate, and rules.

---

## 1. Scheduled Action #1: `Luke Porter Films Work Email Assistant`

* **Status:** `STATUS_ACTIVE`
* **Type:** `email_based`
* **Updated Trigger Filter (Layer 1 — 0 tokens):**

```text
(label:Client-Inquiries OR (to:(lukeporterfilms@gmail.com OR lukeoporter@gmail.com) (wedding OR videography OR photography OR availability OR booking OR inquiry OR footage OR film OR gallery))) -from:lukeporterfilms@gmail.com -from:lukeoporter@gmail.com -label:Unwanted -unsubscribe -from:noreply -from:no-reply -from:donotreply -from:do-not-reply -from:info@ -from:support@ -from:news@ -from:marketing@ -from:hello@ -from:sales@ -from:team@ -from:billing@ -from:indeed.com -from:linkedin.com -from:ziprecruiter.com -from:glassdoor.com -subject:"job alert" -subject:"recommended jobs" -category:promotions -category:updates -category:social -subject:"Automatic reply" -subject:"Out of Office" -subject:"Auto-reply" -subject:"Undeliverable" -"SEO" -"backlinks" -"guest post" -"lead generation" -"virtual assistant" -"outsource" -"video editing service" -"sponsored" -"partnership opportunity" -"quick question" -"book a call" -from:ishikuratoya.com -from:mannireaches.com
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
label:Personal -from:lukeporterfilms@gmail.com -from:lukeoporter@gmail.com -label:Unwanted -unsubscribe -from:noreply -from:no-reply -from:donotreply -from:billing@ -from:news@ -from:marketing@ -category:promotions -category:updates -category:social -subject:"Automatic reply" -subject:"Out of Office" -subject:"Auto-reply" -subject:"Undeliverable" -from:ishikuratoya.com -from:mannireaches.com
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
* **Blocked domains:** `ishikuratoya.com`, `mannireaches.com`
* **Blocked addresses:** *(none yet)*
* **Known client addresses:** *(none yet)*

### Promoted Learned Rules
- *(None promoted yet — rules go live automatically in the HUD once they reach 3 right / 0 wrong.)*

---

## 5. Confirmed Studio Knowledge (Safe for Drafts)

Only **confirmed** items from the HUD **Improve** tab appear here. Unconfirmed `needs_review` items are intentionally withheld.

### Pricing & Packages
- **Elopement / Intimate Film**: $3,500 - $4,500 — 4-6 hrs coverage, 3-5 min highlight film, digital delivery.
- **Essential Wedding Film**: $2,800 - $3,800 — 8 hrs coverage, 5-7 min highlight film, ceremony & vows audio, digital delivery.
- **Full-Day Cinema Package**: $4,000 - $5,500 — 10+ hrs coverage, 8-12 min feature film, teaser reel, drone (venue permitting).
- **Raw Footage Add-On**: $350 - $600 — All uncut clips via cloud download link or drive.
- **Photo + Video Combo**: $5,000 - $7,500 — Full-day photo gallery + wedding highlight film.
- **Custom Packages**: $2,000 - $10,000 — Ideally whatever the client wants. Ideally we want to find out their budget first and meet them where they are at. If they are coming to us, they want us, we want to first coax (smoothly) what they were thinking of spending on cinematography (always use more professional sounding words, never use "Wedding Video" as it sounds cheap, we are not cheap, even if our prices can be. If someone can only spend $1800, but they are nice and love our work, then we can give them a deal (probably $2000 for them). Of course we don't want to get crazy, we don't want someone to get 3 full days of filming out of us for $2000. $2000 a day is our absolute minimum.
- **Non-Wedding Packages**: $1200 - $999999 — We also need to be prepared for non-wedding clientelle, both in the corporate world where we are still doing events like corporate meetups, conventions, etc... but also practically any other type of work that needs to be priced out. We want again to coax out of them their budget and what they were hoping to spend and get what we can out of them. Our day rate is $1200 minimum, but depending on the client and what they are asking for we can go up pretty high.  We also want to offer half days to those who need it. as well as a "Headshots" add-in.
- **Theater Performance (needs better name)**: $1500 - $5000 — We film their theater performance, whatever it may be. We can either do a 6K High Def Static shot of the whole thing with good audio for $1500, or we can get crazy and go through the play twice, once with the wide, and a second time where the camera films all the actors up close and gets cinematic with it (maybe a hybrid for like $3000 where we just have the wide and a telephoto of the main action.
- **Dogs**: $500 - $2000 — I film your dog for a bit or a while and make a little highlight reel of the day. Depending on what they want it can go from an hour at the park with a 2 minute highlight film, or a 4 hour hike and a 3 minute highlight film (or we can even get crazy with it and have them star in a scripted little short film for like $6500).

### FAQ & Policies
- **Booking & Retainer**: Dates are held with a signed contract and a 25-30% non-refundable retainer; the remaining balance is due 7 days before the wedding.
- **Delivery Turnaround**: Sneak peek / teaser within 1-2 weeks; full highlight film within 6-8 weeks.
- **Travel & Destination**: Local travel within 60 miles is included; beyond that we quote mileage or flight + lodging at cost.
- **Past Footage / Archive**: Delivered links stay active for 3 years; raw footage archive requests depend on drive retention.
- **Drone Coverage**: Yes, weather, venue rules, and FAA airspace permitting.

### Answered Assistant Prompts
- **When a NEW_INQUIRY asks for pricing, should drafts quote starting ranges or offer a quick discovery call first?** → Quote starting ranges
- **Are there any blackout dates, busy seasons, or minimum booking rules the assistant should know?** → For the booking confirmation, we should have 2 things. 1: A calendar that we can call the truth (my google calendar), then everything is looking at that. If I have anything else on that day then we can show it as unavailable, otherwise it's good. But the final booking should always be a push notification to me, preferably on my phone so that I can confirm a booking.
- **Is there any limit to what and who you will shoot? No, as long as the money is good.** → No, as long as the money is good.
- **What markets are we targeting?** → Wealthy. Ideally we need to nail niches that cater to really wealthy people that just see me as an add-on to their event. They spent a lot of money and they want it captured. We offer high end Cinematic video of luxury events. But we also want to maybe offer Theater performance filming, or dog films, or other weird niches that really only exist for wealthy clientelle.
- **Do you offer payment plans beyond the initial retainer and final balance?** → Yes, very flexible on payment.
- **What is your cancellation or date-reschedule policy?** → Just don't be unreasonable.
- **What is your standard policy & shipping cost when mailing a ~500 GB raw footage SSD?** → Client pays shipping + SSD at cost. But also Included in top package
- **What short instructions do you want to send clients who ask how to share their wedding film on Instagram?** → We'll probably be using SmugMug instead of Dropbox (unlimited storage). So SmugMug Download instructions so they can upload the video directly, or share vimeo link.
- **How many years do you keep raw wedding footage archived after delivery (Marisa asked ~2.5 yrs later)?** → 1 year at best. 6 month is usually a safe bet. (Be apologetic, the truth is that I just don't have money for tons of storage.

---

## 6. Learned Voice Profile & Approved Templates

* **Sent replies analyzed:** 36
* **Preferred greeting:** `Hi`
* **Average length:** 51.9 words / 3.5 sentences
* **Average edit distance from drafts:** 0.0%
* **`xLuke` sign-off rate:** 8.3%

### Recent Style Notes
- *(Log sent replies in the HUD **Templates** tab to teach voice edits over time.)*

### Approved Templates
#### Ongoing Client Thread (`REAL_CLIENT_THREAD`)
```text
Hey {first_name}!

{direct_answer}

Let me know if you have any other questions as things come together!

Thanks so much!

xLuke
```

#### New Wedding Inquiry (`NEW_INQUIRY`)
```text
Hey {first_name}!

Congrats to you both! I would love to hear more about your day! I'm currently checking availability for {date} and would love to hop on a quick call or send over package details.

Thanks so much!

xLuke
```

#### Past Wedding Footage Request (`REAL_CLIENT_THREAD`)
```text
Hey {first_name}!

So great to hear from you! I'll check the archive for your footage and send you an updated link as soon as I pull it up.

Thanks so much!

xLuke
```

#### Pricing / Package Follow-Up (`NEW_INQUIRY`)
```text
Hey {first_name}!

Thanks for reaching out! Our packages depend on coverage hours and deliverables, {pricing_line} I'm happy to tailor something to your timeline.

Thanks so much!

xLuke
```

#### Video Delivery (Vimeo + Dropbox) (`REAL_CLIENT_THREAD`)
```text
Hi {couple},

It was such an absolute pleasure capturing your wedding day, you both were delightful to work with! Your film is ready and I hope you love reliving every moment of it.

Here are both links:
- Vimeo (for immediate viewing and sharing): {vimeo_link}
- Dropbox (full downloadable files plus ceremony & toasts): {dropbox_link}

Thanks so much!

xLuke
```

---

## 7. What Changed From the Previous Audit
1. **Self-sent exclusion added:** `-from:lukeoporter@gmail.com -from:lukeporterfilms@gmail.com` (fixes the Oct 12 job-application self-send false triggers).
2. **Ongoing thread allowlist added:** `label:Client-Inquiries` ensures follow-up replies from real clients never get missed.
3. **Past-client keywords added:** `footage`, `film`, `gallery`, `quote`, `estimate`, `elopement`.
4. **Zero-token vendor/job exclusions added:** blocks `hello@`, `sales@`, `team@`, `billing@`, job boards (`indeed.com`, `linkedin.com`, etc.), and common B2B pitch phrases.
5. **Strict triage gate before body fetch:** `VENDOR_PITCH_NOISE` and `OTHER` exit immediately without loading `plaintextBody` or thread history.
6. **Note on `VENDOR_PITCH_TERMS`:** Full list (18 phrases) is enforced locally in `gmail_assistant/config.py`; Layer 1 uses the safest subset to avoid false negatives on real clients.
