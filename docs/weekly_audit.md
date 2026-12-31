# LukesStuff — Weekly Review & Audit Digest

Generated: **2026-12-30 21:51** (compared against snapshot: **initial baseline**)  
**Safety Policy:** Label-only filters (`Unwanted` / `Receipts`). **Never delete or archive mail. Never block `form-submission@squarespace.info`.**

---

## 1. Week-over-Week Diff (for Gemini Sunday 9:30 AM Check)

### New Blocked Domains / Senders
- `ishikuratoya.com`
- `mannireaches.com`

### Newly Promoted Learned Rules (3 right / 0 wrong)
- *(No newly promoted rules since last snapshot.)*

### Updated Confirmed Pricing
- Elopement / Intimate Film: $3,500 - $4,500
- Essential Wedding Film: $2,800 - $3,800
- Full-Day Cinema Package: $4,000 - $5,500
- Raw Footage Add-On: $350 - $600
- Photo + Video Combo: $5,000 - $7,500
- Custom Packages: $2,000 - $10,000
- Non-Wedding Packages: $1200 - $999999
- Theater Performance (needs better name): $1500 - $5000
- Dogs: $500 - $2000

### Updated Confirmed FAQ / Policies
- Booking & Retainer: Dates are held with a signed contract and a 25-30% non-refundable retainer; the remaining balance is due 7 days before the wedding.
- Delivery Turnaround: Sneak peek / teaser within 1-2 weeks; full highlight film within 6-8 weeks.
- Travel & Destination: Local travel within 60 miles is included; beyond that we quote mileage or flight + lodging at cost.
- Past Footage / Archive: Delivered links stay active for 3 years; raw footage archive requests depend on drive retention.
- Drone Coverage: Yes, weather, venue rules, and FAA airspace permitting.

---

## 2. Candidate `criteria.from` → `Unwanted` Filters (Shadow Mode)
- `criteria.from: "match.indeed.com"` → add label `Unwanted` (9 emails, no delete/archive)
- `criteria.from: "mail.instagram.com"` → add label `Unwanted` (5 emails, no delete/archive)
- `criteria.from: "p.email-promo.surlatable.com"` → add label `Unwanted` (3 emails, no delete/archive)
- `criteria.from: "creator.patreon.com"` → add label `Unwanted` (3 emails, no delete/archive)
- `criteria.from: "birds.cornell.edu"` → add label `Unwanted` (2 emails, no delete/archive)
- `criteria.from: "wholesome.co"` → add label `Unwanted` (2 emails, no delete/archive)
- `criteria.from: "mail.blinkist.com"` → add label `Unwanted` (2 emails, no delete/archive)
- `criteria.from: "lists.wnyc.org"` → add label `Unwanted` (2 emails, no delete/archive)
- `criteria.from: "jimmyjohns.com"` → add label `Unwanted` (2 emails, no delete/archive)
- `criteria.from: "glassdoor.com"` → add label `Unwanted` (2 emails, no delete/archive)
- `criteria.from: "facebookmail.com"` → add label `Unwanted` (2 emails, no delete/archive)
* **Protected relay domains (never block):** `form-submission@squarespace.info`, `squarespace.com`, `google.com`.
* **Receipt/billing emails protected from blocking:** 6.

---

## 3. Inbox Triage Snapshot
* **Total emails analyzed:** 81
* **New inquiries:** 0 · **Ongoing threads:** 0
* **Blocked at 0 body tokens:** 81 · **Audit events logged:** 146

## 4. Studio Knowledge & Voice Profile
* **Improve completion:** 23 / 23 confirmed (`0` needs review)
* **Sent replies learned:** 2 (avg 6.0 words, preferred greeting `Hey`)

## 5. Booking Pipeline Pulse
* **Open inquiries:** 1 · **Booked:** 0 · **Editing:** 0 · **Delivered:** 2
* **Estimated active value:** $3,800

## 6. Open Notes for Next Automated Review
- `[filtering]` Audit showed 22 of 30 threads under Client-Inquiries (Label_9) are mislabeled automated mail (Disney+, AT&T, AA, Google, Logitech, Sam Harris, U.S. Bank, USAA). Remove Client-Inquiries from those 22 threads so the allowlist stays pure.
- `[filtering]` Gmail filter #25 (from:mannireaches.com -> Unwanted) stored the rule in criteria.containWords instead of criteria.from — recreate using dedicated From field and apply retroactively to Sep 25 thread.

## 7. Recent Per-Email Feedback Context
- **Other** — Security alert

## 8. Vertical Integration Bridges
* **Career Pipeline (`c:\Scripts\Pipeline`):** Connected (read-only detected)
