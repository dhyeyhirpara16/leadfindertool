import csv
import shutil
import re
import sys
import os
from datetime import datetime
from pathlib import Path

# Ensure project root is importable when running this script directly
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from leadfinder.models import Lead
from leadfinder.utils import (
    normalize_website,
    extract_emails,
    extract_phones,
    extract_name_from_html,
    write_csv,
)


CONTROL_RE = re.compile(r"[\x00-\x1F\uE000-\uF8FF]+")


def clean_text(s: str) -> str:
    if s is None:
        return ""
    s = str(s)
    s = CONTROL_RE.sub("", s)
    s = s.strip()
    s = " ".join(s.split())
    return s


def clean_lead_from_row(row: dict) -> Lead:
    name = clean_text(row.get("name", ""))[:200]
    website = clean_text(row.get("website", ""))
    website = normalize_website(website)

    # email: lowercase + validate using extract_emails
    raw_email = clean_text(row.get("email", "")).lower()
    emails = extract_emails(raw_email)
    email = emails[0] if emails else ""

    # phone: try extract_phones on raw phone field
    raw_phone = clean_text(row.get("phone", ""))
    phones = extract_phones(raw_phone)
    phone = phones[0] if phones else ""

    city = clean_text(row.get("city", ""))
    source = clean_text(row.get("source", ""))
    category = clean_text(row.get("category", ""))

    created_at_raw = clean_text(row.get("created_at", ""))
    try:
        created_at = datetime.fromisoformat(created_at_raw) if created_at_raw else datetime.utcnow()
    except Exception:
        created_at = datetime.utcnow()

    # If name missing, try hostname fallback
    if not name and website:
        name = extract_name_from_html("", website)[:200]

    lead = Lead(
        name=name or "",
        email=email or None,
        phone=phone or None,
        website=website or None,
        city=city or None,
        source=source or None,
        category=category or None,
        raw=row,
        created_at=created_at,
    )
    return lead


def backup_file(path: Path) -> Path:
    dest = path.with_name(path.stem + ".backup" + path.suffix)
    shutil.copy(path, dest)
    return dest


def main():
    src = Path("data/leads.csv")
    if not src.exists():
        print("data/leads.csv not found")
        return

    backup = backup_file(src)
    print(f"Backed up {src} -> {backup}")

    leads = []
    with src.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            lead = clean_lead_from_row(row)
            leads.append(lead)

    out = Path("data/leads.cleaned.csv")
    write_csv(str(out), leads)
    print(f"Wrote cleaned CSV to {out} (rows: {len(leads)})")


if __name__ == "__main__":
    main()
