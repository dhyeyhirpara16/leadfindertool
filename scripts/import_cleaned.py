import argparse
import shutil
import sys
from pathlib import Path

# Ensure project root is importable
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from leadfinder.models import Lead
from leadfinder.db import LeadStore
from leadfinder.utils import _clean_text
import csv
from datetime import datetime
import yaml


def backup_db(path: Path) -> Path:
    dest = path.with_name(path.stem + ".backup" + path.suffix)
    shutil.copy(path, dest)
    return dest


def load_config_db_path(cfg_path: Path) -> str:
    if not cfg_path.exists():
        return "data/leads.db"
    data = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}
    return data.get("app", {}).get("db_path", "data/leads.db")


def row_to_lead(row: dict) -> Lead:
    name = _clean_text(row.get("name", ""))[:200]
    email = _clean_text(row.get("email", "")) or None
    phone = _clean_text(row.get("phone", "")) or None
    website = _clean_text(row.get("website", "")) or None
    city = _clean_text(row.get("city", "")) or None
    source = _clean_text(row.get("source", "")) or None
    category = _clean_text(row.get("category", "")) or None
    ca = _clean_text(row.get("created_at", ""))
    try:
        created_at = datetime.fromisoformat(ca) if ca else datetime.utcnow()
    except Exception:
        created_at = datetime.utcnow()

    return Lead(
        name=name,
        email=email,
        phone=phone,
        website=website,
        city=city,
        source=source,
        category=category,
        raw=row,
        created_at=created_at,
    )


def main():
    p = argparse.ArgumentParser(description="Import cleaned CSV into DB")
    p.add_argument("--csv", default="data/leads.cleaned.csv")
    p.add_argument("--config", default="config.yaml")
    p.add_argument("--db", default=None)
    args = p.parse_args()

    cfg_path = Path(args.config)
    db_path = Path(args.db) if args.db else Path(load_config_db_path(cfg_path))

    if not db_path.exists():
        print(f"DB not found at {db_path}, creating new DB.")

    backup = None
    if db_path.exists():
        backup = backup_db(db_path)
        print(f"Backed up DB: {backup}")

    store = LeadStore(str(db_path))
    store.init_db()

    csvp = Path(args.csv)
    if not csvp.exists():
        print(f"CSV not found: {csvp}")
        return

    count = 0
    with csvp.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            lead = row_to_lead(row)
            store.upsert(lead)
            count += 1

    print(f"Imported {count} leads into {db_path}")


if __name__ == "__main__":
    main()
