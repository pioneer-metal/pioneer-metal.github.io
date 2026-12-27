"""Summarize manually recorded GEO searches and qualified inquiries."""
import argparse
import csv
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "site/geo"


def read_rows(path, fields):
    with path.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        if not set(fields) <= set(reader.fieldnames or []):
            raise ValueError(f"{path}: missing columns")
        rows = list(reader)
        if any(row.get(field) is None for row in rows for field in fields):
            raise ValueError(f"{path}: incomplete row")
        return rows


def read_bank(path):
    bank = {}
    for row in read_rows(path, ("bank_version", "query_id", "language", "kind", "weekly", "prompt")):
        key = row["bank_version"], row["query_id"]
        if key in bank or row["kind"] not in ("discovery", "accuracy") or not row["prompt"]:
            raise ValueError(f"{path}: invalid or duplicate query {key}")
        bank[key] = row
    return bank


def period_start(day, period):
    if period == "week":
        return day - timedelta(days=day.weekday())
    if period == "month":
        return day.replace(day=1)
    raise ValueError("Period must be week or month")


def summarize_runs(bank, rows, period="month"):
    groups = defaultdict(list)
    seen = set()
    for row in rows:
        key = row["bank_version"], row["query_id"]
        if key not in bank:
            raise ValueError(f"Unknown query {key}")
        for field in ("platform", "model", "search_mode", "location", "run_at"):
            if not row[field].strip():
                raise ValueError(f"{key}: missing {field}")
        timestamp = datetime.fromisoformat(row["run_at"])
        if timestamp.tzinfo is None:
            raise ValueError(f"{key}: run_at needs a UTC offset")
        identity = (*key, row["platform"], row["model"], row["search_mode"], row["location"], timestamp)
        if identity in seen:
            raise ValueError(f"Duplicate run {key} at {timestamp}")
        seen.add(identity)
        if row["status"] not in ("valid", "failed"):
            raise ValueError(f"{key}: status must be valid or failed")
        if row["status"] == "valid":
            for field in ("mentioned", "shortlisted", "cited"):
                if row[field] not in ("yes", "no"):
                    raise ValueError(f"{key}: {field} must be yes or no")
            if row["shortlisted"] == "yes" and row["mentioned"] != "yes":
                raise ValueError(f"{key}: a shortlist must mention the company")
            if row["cited"] == "yes" and not any(
                urlsplit(url).hostname == "pioneer-metal.github.io" for url in row["citations"].split()
            ):
                raise ValueError(f"{key}: record the official citation URL")
            allowed = ("yes", "no", "unknown") if row["mentioned"] == "yes" else ("",)
            if row["accurate"] not in allowed:
                raise ValueError(f"{key}: invalid accuracy assessment")
        elif any(row[field] for field in ("mentioned", "shortlisted", "cited", "accurate")):
            raise ValueError(f"{key}: failed runs must leave result fields blank")
        query = bank[key]
        day = timestamp.astimezone(timezone.utc).date()
        group = (period_start(day, period).isoformat(), row["bank_version"], row["platform"], row["model"], row["search_mode"],
                 row["location"], query["language"], query["kind"])
        groups[group].append(row)

    result = {}
    for group, entries in sorted(groups.items()):
        valid = [row for row in entries if row["status"] == "valid"]
        mentions = [row for row in valid if row["mentioned"] == "yes"]
        result[group] = {
            "valid": len(valid), "failed": len(entries) - len(valid),
            "mentioned": len(mentions),
            "shortlisted": sum(row["shortlisted"] == "yes" for row in valid),
            "cited": sum(row["cited"] == "yes" for row in valid),
            "accurate": sum(row["accurate"] == "yes" for row in mentions),
            "unassessed": sum(row["accurate"] == "unknown" for row in mentions),
        }
    return result


def count_inquiries(rows):
    seen = set()
    qualified_ai = 0
    for row in rows:
        if not row["reference"] or row["reference"] in seen:
            raise ValueError("Inquiry references must be unique and nonempty")
        seen.add(row["reference"])
        date.fromisoformat(row["date"])
        if row["source"] not in ("ai", "search", "referral", "other", "unknown"):
            raise ValueError("Invalid inquiry source")
        if row["qualified"] not in ("yes", "no"):
            raise ValueError("Inquiry qualified must be yes or no")
        qualified_ai += row["source"] == "ai" and row["qualified"] == "yes"
    return qualified_ai


def summarize_inquiries(rows, period):
    count_inquiries(rows)
    groups = defaultdict(lambda: {"qualified_ai": 0, "unknown_source": 0})
    for row in rows:
        group = groups[period_start(date.fromisoformat(row["date"]), period).isoformat()]
        group["qualified_ai"] += row["source"] == "ai" and row["qualified"] == "yes"
        group["unknown_source"] += row["source"] == "unknown"
    return dict(sorted(groups.items()))


def rate(count, total):
    return f"{count / total:.1%}" if total else "N/A"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--queries", type=Path, default=DATA / "queries.csv")
    parser.add_argument("--runs", type=Path, default=DATA / "runs.example.csv")
    parser.add_argument("--inquiries", type=Path, default=DATA / "inquiries.example.csv")
    parser.add_argument("--period", choices=("week", "month"), default="month")
    args = parser.parse_args()
    try:
        bank = read_bank(args.queries)
        runs = read_rows(args.runs, ("bank_version", "query_id", "platform", "model", "search_mode",
                                     "location", "run_at", "status", "mentioned", "shortlisted",
                                     "cited", "accurate", "citations"))
        groups = summarize_runs(bank, runs, args.period)
        inquiries = read_rows(args.inquiries, ("reference", "date", "source", "qualified"))
        inquiry_groups = summarize_inquiries(inquiries, args.period)
    except (OSError, ValueError, KeyError) as error:
        parser.error(str(error))

    if not groups:
        print("No search runs recorded.")
    for group, counts in groups.items():
        total = counts["valid"]
        accuracy = "N/A" if counts["unassessed"] else rate(counts["accurate"], counts["mentioned"])
        print(" / ".join(group))
        print(f"  Valid {total}, failed {counts['failed']}; "
              f"mention {rate(counts['mentioned'], total)}, "
              f"shortlist {rate(counts['shortlisted'], total)}, "
              f"citation {rate(counts['cited'], total)}, accuracy {accuracy}")
    if not inquiry_groups:
        print("No inquiries recorded.")
    for period, counts in inquiry_groups.items():
        print(f"{period}: qualified AI inquiries {counts['qualified_ai']}, "
              f"unknown-source inquiries {counts['unknown_source']}")


if __name__ == "__main__":
    main()
