"""Generate copy-pasteable Gmail trigger queries, system prompt, and Gemini handoff markdown."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

from gmail_assistant import feedback, knowledge, promotion, style_learner
from gmail_assistant.config import (
    AUTO_REPLY_SUBJECTS,
    AUTOMATED_PREFIXES,
    DOCS_DIR,
    OWN_ACCOUNTS,
    SIGN_OFF,
    VENDOR_PITCH_TERMS,
    WORK_INQUIRY_KEYWORDS,
)
from gmail_assistant.trust import load_trust_config


def build_work_trigger_query(*, base: Path | None = None, trust_path: Path | None = None) -> str:
    """Build the Layer 1 zero-token Gmail search trigger for Luke Porter Films."""
    trust_cfg = load_trust_config(trust_path)
    self_excl = " ".join(f"-from:{acct}" for acct in OWN_ACCOUNTS)
    prefix_excl = " ".join(f"-from:{p}" for p in AUTOMATED_PREFIXES[:12])
    blocked_terms = [
        "SEO", "backlinks", "guest post", "lead generation", "virtual assistant",
        "outsource", "video editing service", "sponsored", "partnership opportunity",
        "quick question", "book a call",
    ]
    phrase_excl = " ".join(f'-"{t}"' for t in blocked_terms)
    auto_subj_excl = " ".join(f'-subject:"{s}"' for s in AUTO_REPLY_SUBJECTS)
    job_excl = "-from:indeed.com -from:linkedin.com -from:ziprecruiter.com -from:glassdoor.com -subject:\"job alert\" -subject:\"recommended jobs\""

    extra_blocked = []
    for d in sorted(set(trust_cfg.get("blocked_domains", []))):
        extra_blocked.append(f"-from:{d}")
    for a in sorted(set(trust_cfg.get("blocked_addresses", []))):
        extra_blocked.append(f"-from:{a}")

    # Include any promoted live Unwanted sender rules
    for rule in feedback.active_rules(target_label="Unwanted", base=base):
        if promotion.is_live(rule["id"], base=base):
            for s in (rule.get("match") or {}).get("sender", []):
                tok = f"-from:{s}"
                if tok not in extra_blocked:
                    extra_blocked.append(tok)

    kw_clause = " OR ".join(WORK_INQUIRY_KEYWORDS[:9])
    to_clause = " OR ".join(OWN_ACCOUNTS)
    parts = [
        f"(label:Client-Inquiries OR (to:({to_clause}) ({kw_clause})))",
        self_excl,
        "-label:Unwanted",
        "-unsubscribe",
        prefix_excl,
        job_excl,
        "-category:promotions -category:updates -category:social",
        auto_subj_excl,
        phrase_excl,
        *extra_blocked,
    ]
    return " ".join(p for p in parts if p).strip()


def build_personal_trigger_query(*, trust_path: Path | None = None) -> str:
    """Build the Layer 1 zero-token Gmail search trigger for Personal mail."""
    trust_cfg = load_trust_config(trust_path)
    self_excl = " ".join(f"-from:{acct}" for acct in OWN_ACCOUNTS)
    auto_subj_excl = " ".join(f'-subject:"{s}"' for s in AUTO_REPLY_SUBJECTS)
    extra_blocked = [f"-from:{d}" for d in sorted(set(trust_cfg.get("blocked_domains", [])))]
    extra_blocked += [f"-from:{a}" for a in sorted(set(trust_cfg.get("blocked_addresses", [])))]
    parts = [
        "label:Personal",
        self_excl,
        "-label:Unwanted",
        "-unsubscribe",
        "-from:noreply -from:no-reply -from:donotreply -from:billing@ -from:news@ -from:marketing@",
        "-category:promotions -category:updates -category:social",
        auto_subj_excl,
        *extra_blocked,
    ]
    return " ".join(p for p in parts if p).strip()


def build_system_prompt() -> str:
    """Return the upgraded minimal-token system prompt for the Gemini Personal Agent."""
    return (
        "TOKEN OPTIMIZATION RULE: Always start in metadata-only / MINIMAL format "
        "(sender address, subject, snippet, labels, and whether the thread already has a sent message from Luke). "
        "Do NOT fetch plaintextBody or full thread history until the email passes triage below.\n\n"
        "Step 1 — Cheap Triage (sender + subject + snippet only):\n"
        "Classify the email into exactly one bucket:\n"
        "- REAL_CLIENT_THREAD: ongoing conversation with a real client/couple/venue that Luke has already participated in or replied to (including past clients asking about footage/galleries).\n"
        "- NEW_INQUIRY: a real prospective client asking Luke Porter Films for wedding/video/photo availability, pricing, booking, or a project.\n"
        "- VENDOR_PITCH_NOISE: anyone trying to sell Luke a service, software, editing, SEO, leads, sponsorships, partnerships, or B2B cold follow-ups (including 'bumping this', 'quick question', 'book a call', or automated/self-sent emails).\n"
        "- OTHER: newsletters, receipts, job alerts, self-sent applications, or non-client mail.\n\n"
        "EXIT RULE: If classified as VENDOR_PITCH_NOISE or OTHER, STOP IMMEDIATELY. "
        "Do not fetch plaintextBody, do not load thread history, do not create a draft, and do not send a notification.\n\n"
        "Step 2 — Action (only if REAL_CLIENT_THREAD or NEW_INQUIRY):\n"
        "Fetch plaintextBody (never HTML/CSS) and thread history as needed.\n"
        "- IF REAL_CLIENT_THREAD:\n"
        "  Draft a concise 3-4 sentence reply on behalf of Luke Porter Films answering their questions.\n"
        "  CRITICAL ACCOUNT RULE: Create the draft in the EXACT same receiving account/address (lukeporterfilms@gmail.com or lukeoporter@gmail.com). Never auto-send.\n"
        "  CRITICAL SIGN-OFF RULE: Never use 'Best Regards', 'Best', or 'Sincerely'. ALWAYS end the draft email body strictly with:\n"
        f"  {SIGN_OFF.replace(chr(10), chr(10) + '  ')}\n"
        "  Then send a notification in Gemini Chat with a 2-sentence summary and note that the draft is ready in Gmail.\n"
        "- IF NEW_INQUIRY:\n"
        "  Do NOT create a draft email yet. Send an instant notification in Gemini Chat with a 2-sentence briefing "
        "(who sent it, requested date/service, and key question) and ask: 'Would you like me to draft a response for this inquiry?'"
    )


def render_gemini_handoff_md(
    *,
    base: Path | None = None,
    trust_path: Path | None = None,
    knowledge_path: Path | None = None,
    templates_path: Path | None = None,
    sent_log_path: Path | None = None,
) -> str:
    """Render the complete markdown handoff to paste/upload back to the Gemini Personal Agent."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    work_q = build_work_trigger_query(base=base, trust_path=trust_path)
    personal_q = build_personal_trigger_query(trust_path=trust_path)
    prompt = build_system_prompt()
    trust_cfg = load_trust_config(trust_path)
    live_rules = [
        r for r in feedback.active_rules(base=base)
        if promotion.is_live(r["id"], base=base)
    ]
    confirmed = knowledge.confirmed_summary(knowledge_path)
    voice_prof = style_learner.compute_voice_profile(path=sent_log_path)
    templates = [t for t in style_learner.load_templates(templates_path) if t.get("status") == "active"]
    tpl_lines = (
        "\n\n".join(
            f"#### {t['name']} (`{t['scenario']}`)\n```text\n{t['body']}\n```"
            for t in templates
        )
        if templates
        else "*(No active templates yet.)*"
    )
    voice_note_lines = (
        "\n".join(f"- {n}" for n in voice_prof.get("notes", []))
        if voice_prof.get("notes")
        else "- *(Log sent replies in the HUD **Templates** tab to teach voice edits over time.)*"
    )

    pricing_lines = (
        "\n".join(
            f"- **{p['name']}**: {p.get('value') or p.get('recommended_range')} — {p.get('includes', '')}".rstrip(" — ")
            for p in confirmed["pricing"]
        )
        if confirmed["pricing"]
        else "- *(No confirmed pricing yet — review the recommended ranges in the HUD **Improve** tab before Gemini quotes prices.)*"
    )
    faq_lines = (
        "\n".join(
            f"- **{f['topic']}**: {f.get('answer') or f.get('recommended_answer')}"
            for f in confirmed["faqs"]
        )
        if confirmed["faqs"]
        else "- *(No confirmed FAQs yet — confirm answers in the HUD **Improve** tab.)*"
    )
    ans_lines = (
        "\n".join(f"- **{q['prompt']}** → {q['answer']}" for q in confirmed["answers"])
        if confirmed["answers"]
        else "- *(No answered prompts yet.)*"
    )

    rule_lines = (
        "\n".join(f"- **{r['name']}** → `{r['target_label']}` (`match`: `{r['match']}`)" for r in live_rules)
        if live_rules
        else "- *(None promoted yet — rules go live automatically in the HUD once they reach 3 right / 0 wrong.)*"
    )

    blocked_d = ", ".join(f"`{d}`" for d in trust_cfg.get("blocked_domains", [])) or "*(none yet)*"
    blocked_a = ", ".join(f"`{a}`" for a in trust_cfg.get("blocked_addresses", [])) or "*(none yet)*"
    known_a = ", ".join(f"`{a}`" for a in trust_cfg.get("known_client_addresses", [])) or "*(none yet)*"

    return f"""# Gemini Personal Agent Handoff — Luke Porter Films Gmail Assistant

Generated from `LukesStuff` HUD on **{now}**.
Paste or upload this file to your **Gemini Personal Agent** in the Google Gemini app to sync the latest zero-token filters, triage gate, and rules.

---

## 1. Scheduled Action #1: `Luke Porter Films Work Email Assistant`

* **Status:** `STATUS_ACTIVE`
* **Type:** `email_based`
* **Updated Trigger Filter (Layer 1 — 0 tokens):**

```text
{work_q}
```

* **Updated Prompt (Layers 2 & 3):**

```text
{prompt}
```

---

## 2. Scheduled Action #2: `Luke Porter Personal Email Assistant`

* **Status:** `STATUS_ACTIVE`
* **Type:** `email_based`
* **Updated Trigger Filter (Layer 1 — 0 tokens):**

```text
{personal_q}
```

* **Prompt Rules:** Same metadata-first triage rule, exact receiving-account draft rule, never-auto-send rule, and strict `'Thanks so much!\\n\\nxLuke'` sign-off rule above.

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
* **Blocked domains:** {blocked_d}
* **Blocked addresses:** {blocked_a}
* **Known client addresses:** {known_a}

### Promoted Learned Rules
{rule_lines}

---

## 5. Confirmed Studio Knowledge (Safe for Drafts)

Only **confirmed** items from the HUD **Improve** tab appear here. Unconfirmed `needs_review` items are intentionally withheld.

### Pricing & Packages
{pricing_lines}

### FAQ & Policies
{faq_lines}

### Answered Assistant Prompts
{ans_lines}

---

## 6. Learned Voice Profile & Approved Templates

* **Sent replies analyzed:** {voice_prof['count']}
* **Preferred greeting:** `{voice_prof['preferred_greeting']}`
* **Average length:** {voice_prof['avg_words']} words / {voice_prof['avg_sentences']} sentences
* **Average edit distance from drafts:** {voice_prof['avg_edit_pct']}%
* **`xLuke` sign-off rate:** {voice_prof['xluke_signoff_rate']}%

### Recent Style Notes
{voice_note_lines}

### Approved Templates
{tpl_lines}

---

## 7. What Changed From the Previous Audit
1. **Self-sent exclusion added:** `-from:lukeoporter@gmail.com -from:lukeporterfilms@gmail.com` (fixes the Oct 12 job-application self-send false triggers).
2. **Ongoing thread allowlist added:** `label:Client-Inquiries` ensures follow-up replies from real clients never get missed.
3. **Past-client keywords added:** `footage`, `film`, `gallery`, `quote`, `estimate`, `elopement`.
4. **Zero-token vendor/job exclusions added:** blocks `hello@`, `sales@`, `team@`, `billing@`, job boards (`indeed.com`, `linkedin.com`, etc.), and common B2B pitch phrases.
5. **Strict triage gate before body fetch:** `VENDOR_PITCH_NOISE` and `OTHER` exit immediately without loading `plaintextBody` or thread history.
6. **Note on `VENDOR_PITCH_TERMS`:** Full list ({len(VENDOR_PITCH_TERMS)} phrases) is enforced locally in `gmail_assistant/config.py`; Layer 1 uses the safest subset to avoid false negatives on real clients.
"""


def write_gemini_handoff(
    output_path: Path | None = None,
    *,
    base: Path | None = None,
    trust_path: Path | None = None,
    knowledge_path: Path | None = None,
    templates_path: Path | None = None,
    sent_log_path: Path | None = None,
) -> Path:
    target = Path(output_path) if output_path else (DOCS_DIR / "GEMINI_HANDOFF.md")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        render_gemini_handoff_md(
            base=base,
            trust_path=trust_path,
            knowledge_path=knowledge_path,
            templates_path=templates_path,
            sent_log_path=sent_log_path,
        ),
        encoding="utf-8",
    )
    return target
