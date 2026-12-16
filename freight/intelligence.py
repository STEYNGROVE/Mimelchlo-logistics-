"""Private freight intelligence report."""
import argparse
import sqlite3
import json
from pathlib import Path
from datetime import datetime, timezone
from contextlib import closing

def report(db):
    db.row_factory = sqlite3.Row

    def rows(sql):
        return [dict(r) for r in db.execute(sql)]

    return {
        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),

        "total_opportunities": db.execute(
            "SELECT COUNT(*) FROM opportunities"
        ).fetchone()[0],

        "province_coverage": rows("""
            SELECT province, COUNT(*) AS total
            FROM opportunities
            GROUP BY province
            ORDER BY total DESC
        """),

        "review_status": rows("""
            SELECT tender_state, status,
                   COUNT(*) AS total
            FROM freight_review_queue
            GROUP BY tender_state, status
        """),

        "verified_pending_tenders": rows("""
            SELECT reference, title, province,
                   source_url, closes_at
            FROM freight_review_queue
            WHERE status='VERIFIED'
              AND tender_state='deadline_pending'
            ORDER BY julianday(closes_at)
            LIMIT 100
        """),

        "requires_review": rows("""
            SELECT reference, title, province,
                   source_url, closes_at
            FROM freight_review_queue
            WHERE COALESCE(status,'UNVERIFIED')
                  ='UNVERIFIED'
              AND tender_state='deadline_pending'
            ORDER BY julianday(closes_at)
            LIMIT 100
        """),

        "discovery_health": rows("""
            SELECT source, starts, ends,
                   outcome, pages, rejected, error
            FROM freight_runs
            ORDER BY id DESC LIMIT 10
        """),

        "coverage_limitations": [
            "Procurement notices are not confirmed loads",
            "Verified tenders are not confirmed bookings",
            "Commercial freight feeds not integrated",
            "National coverage not guaranteed"
        ]
    }

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--db", required=True, type=Path)
    args = p.parse_args()

    path = args.db.resolve(strict=True)

    with closing(sqlite3.connect(
        path.as_uri() + "?mode=ro", uri=True
    )) as db:
        print(json.dumps(report(db), indent=2))

if __name__ == "__main__":
    main()
