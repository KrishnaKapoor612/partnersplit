import sqlite3
from pathlib import Path
from typing import Optional

DB_PATH = Path(__file__).resolve().parent.parent / "partnersplit.db"


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Create tables and seed default demo partners if empty."""
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS partners (
            slug TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            channel TEXT NOT NULL,
            clicks INTEGER NOT NULL DEFAULT 0,
            activations INTEGER NOT NULL DEFAULT 0,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS visitors (
            visitor_id TEXT PRIMARY KEY,
            partner_slug TEXT NOT NULL,
            variant TEXT NOT NULL,
            activated INTEGER NOT NULL DEFAULT 0,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (partner_slug) REFERENCES partners(slug)
        )
        """
    )

    cur.execute("SELECT COUNT(*) FROM partners")
    if cur.fetchone()[0] == 0:
        seed_partners = [
            ("accountant-raj", "Raj & Co. Accountants", "accountant"),
            ("ca-priya", "Priya Tax Advisory", "accountant"),
            ("growth-agency", "ScaleUp Agency", "agency"),
        ]
        cur.executemany(
            "INSERT INTO partners (slug, name, channel) VALUES (?, ?, ?)",
            seed_partners,
        )

    conn.commit()
    conn.close()


def list_partners() -> list[dict]:
    conn = get_connection()
    rows = conn.execute(
        "SELECT slug, name, channel, clicks, activations, created_at FROM partners ORDER BY created_at DESC"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_partner(slug: str) -> Optional[dict]:
    conn = get_connection()
    row = conn.execute(
        "SELECT slug, name, channel, clicks, activations FROM partners WHERE slug = ?",
        (slug,),
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def create_partner(slug: str, name: str, channel: str) -> bool:
    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO partners (slug, name, channel) VALUES (?, ?, ?)",
            (slug, name, channel),
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def record_visit(visitor_id: str, partner_slug: str, variant: str) -> None:
    """Record a unique visitor and increment partner click count."""
    conn = get_connection()
    existing = conn.execute(
        "SELECT visitor_id FROM visitors WHERE visitor_id = ?",
        (visitor_id,),
    ).fetchone()

    if not existing:
        conn.execute(
            "INSERT INTO visitors (visitor_id, partner_slug, variant, activated) VALUES (?, ?, ?, 0)",
            (visitor_id, partner_slug, variant),
        )
        conn.execute(
            "UPDATE partners SET clicks = clicks + 1 WHERE slug = ?",
            (partner_slug,),
        )
        conn.commit()
    conn.close()


def get_visitor(visitor_id: str) -> Optional[dict]:
    conn = get_connection()
    row = conn.execute(
        "SELECT visitor_id, partner_slug, variant, activated FROM visitors WHERE visitor_id = ?",
        (visitor_id,),
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def mark_visitor_activated(visitor_id: str) -> bool:
    """Deduplicate activation per visitor and increment partner activation count."""
    conn = get_connection()
    row = conn.execute(
        "SELECT partner_slug, activated FROM visitors WHERE visitor_id = ?",
        (visitor_id,),
    ).fetchone()

    if not row or row["activated"] == 1:
        conn.close()
        return False

    conn.execute("UPDATE visitors SET activated = 1 WHERE visitor_id = ?", (visitor_id,))
    conn.execute(
        "UPDATE partners SET activations = activations + 1 WHERE slug = ?",
        (row["partner_slug"],),
    )
    conn.commit()
    conn.close()
    return True
