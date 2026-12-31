# LukesStuff — Personal & Freelance Automation Hub

A lightweight, zero-dependency Python toolkit and local **HUD** for Luke's personal and freelance workflows (starting with the **Luke Porter Films Gmail Assistant**).

Inspired by the battle-tested patterns from `Pipeline_Logistics` (`category_rules.py`, `mail_trust.py`, `trigger_rules.py`, `feedback.py`, `promotion.py`), rebuilt cleanly for personal & freelance use:

* **Zero-token filtering first** (`gmail_assistant/triage.py`, `gmail_assistant/trust.py`) — self-send exclusions, automated sender prefixes, job-board exclusions, `Unwanted` blocklist, and `Client-Inquiries` allowlist.
* **Human-in-the-loop learning loop** (`gmail_assistant/feedback.py`, `gmail_assistant/learner.py`, `gmail_assistant/promotion.py`) — rules start as `proposed`, go live at **3 right / 0 wrong**, and **demote immediately on the first wrong outcome**.
* **Never auto-sends** — drafts only, in the exact receiving account, with strict sign-off (`Thanks so much!\n\nxLuke`).
* **Local HUD home base** (`hud/server.py`) — dark/gold dashboard for inspecting triage decisions, giving one-click feedback, managing rules/trust lists, and exporting the handoff doc back to the Gemini Personal Agent.

## Quick Start

```powershell
# Launch the HUD (opens browser at http://127.0.0.1:8787)
.\run_hud.bat

# Run tests
python -m unittest discover -s tests -v

# Regenerate docs/GEMINI_HANDOFF.md
python -c "from gmail_assistant import gmail_filters; print(gmail_filters.write_gemini_handoff())"
```

## Layout

```text
gmail_assistant/
  config.py          # Accounts, labels, keywords, sign-off rule, thresholds
  trust.py           # Sender tiering + shadow-mode audit log
  triage.py          # Layer 1 (0-token) + Layer 2 metadata triage + rule matcher
  ledger.py          # Message-ID deduplication ledger
  feedback.py        # Corrections, misses, improvement points, rule proposals
  learner.py         # Greedy precision/support rule learner
  promotion.py       # Per-rule promotion (3/0) & instant demotion + kill-switch
  gmail_filters.py   # Trigger query, prompt, and Gemini handoff generator
  sample_data.py     # Audit-based sample emails (no credentials needed)
hud/
  server.py          # Stdlib HTTP API + static server
  static/index.html  # Single-page dark/gold HUD
docs/
  GEMINI_HANDOFF.md  # Paste/upload back to the Gemini Personal Agent
tests/
  test_gmail_assistant.py
```

## Syncing Back to Gemini Personal Agent

Open the **Gemini Handoff** tab in the HUD (or read `docs/GEMINI_HANDOFF.md`) and paste/upload it to your Gemini Personal Agent in the Google Gemini app whenever you update filters or promote new rules.
