"""Central configuration for Luke's Personal & Freelance Gmail Assistant."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
FEEDBACK_DIR = DATA_DIR / "feedback"
DOCS_DIR = ROOT / "docs"

# Connected accounts (exact receiving account must match draft account)
OWN_ACCOUNTS = (
    "lukeporterfilms@gmail.com",
    "lukeoporter@gmail.com",
)
PRIMARY_BUSINESS_ACCOUNT = "lukeporterfilms@gmail.com"
PERSONAL_ACCOUNT = "lukeoporter@gmail.com"

# Existing Gmail labels (verified from audit)
LABELS = {
    "Client-Inquiries": "Label_9",
    "Unwanted": "Label_7",
    "Personal": "Label_2",
    "Work": "Label_5",
    "Receipts": "Receipts",
    "Travel": "Travel",
    "Notes": "Notes",
    "Jupiter": "Jupiter",
}

# Critical sign-off rule (never 'Best Regards', 'Best', or 'Sincerely')
SIGN_OFF = "Thanks so much!\n\nxLuke"
FORBIDDEN_SIGN_OFFS = ("best regards", "best,", "best\n", "sincerely")

# Zero-token automated / sales sender prefixes
AUTOMATED_PREFIXES = (
    "noreply",
    "no-reply",
    "donotreply",
    "do-not-reply",
    "info@",
    "support@",
    "news@",
    "marketing@",
    "hello@",
    "sales@",
    "team@",
    "billing@",
    "notifications@",
)

# Job-board / recruiting alert domains (reused from Pipeline's studio_intake_filter.py)
JOB_ALERT_DOMAINS = frozenset({
    "indeed.com",
    "match.indeed.com",
    "linkedin.com",
    "jobs.linkedin.com",
    "ziprecruiter.com",
    "glassdoor.com",
    "talent.com",
    "careerbuilder.com",
    "monster.com",
})

JOB_ALERT_TERMS = (
    "job alert",
    "recommended jobs",
    "new jobs for you",
    "jobs matching",
    "career opportunity",
)

# B2B vendor / cold outreach phrases (people selling Luke a service)
VENDOR_PITCH_TERMS = (
    "seo",
    "backlinks",
    "guest post",
    "lead generation",
    "virtual assistant",
    "outsource",
    "video editing service",
    "sponsored",
    "partnership opportunity",
    "quick question",
    "book a call",
    "bumping this",
    "circling back",
    "cold email",
    "grow your business",
    "free audit",
    "scale your studio",
    "editor for hire",
)

# Positive client / freelance inquiry keywords
WORK_INQUIRY_KEYWORDS = (
    "wedding",
    "videography",
    "photography",
    "availability",
    "booking",
    "inquiry",
    "footage",
    "film",
    "gallery",
    "quote",
    "estimate",
    "elopement",
)

AUTO_REPLY_SUBJECTS = (
    "Automatic reply",
    "Out of Office",
    "Auto-reply",
    "Undeliverable",
)

# Learner / promotion thresholds (adapted from Pipeline_Logistics)
MIN_SUPPORT_DOMAIN = 3       # Lower than Outlook's 8 since freelance volume is smaller
MIN_SUPPORT_SUBJECT = 5
MIN_PRECISION = 0.90
PROMOTION_MIN_RIGHT = 3      # Promote after 3 right and 0 wrong; demote on first wrong
