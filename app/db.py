import sqlite3
from pathlib import Path
from typing import Optional

DB_PATH = Path(__file__).resolve().parent.parent / "partnersplit.db"


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Create tables and seed default demo partners & campaign if empty."""
    conn = get_connection()
    cur = conn.cursor()

    # 1. Campaigns table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS campaigns (
            slug TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            milestone_name TEXT NOT NULL,
            option_a_name TEXT NOT NULL,
            option_a_url TEXT DEFAULT '',
            option_b_name TEXT NOT NULL,
            option_b_url TEXT DEFAULT '',
            flag_key TEXT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        """
    )

    # 2. Partners table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS partners (
            slug TEXT NOT NULL,
            name TEXT NOT NULL,
            channel TEXT NOT NULL,
            clicks INTEGER NOT NULL DEFAULT 0,
            activations INTEGER NOT NULL DEFAULT 0,
            campaign_slug TEXT NOT NULL DEFAULT 'invoiceflow',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (slug, campaign_slug)
        )
        """
    )

    # Ensure campaign_slug exists in existing partners table if upgraded
    cur.execute("PRAGMA table_info(partners)")
    partner_cols = [r[1] for r in cur.fetchall()]
    if "campaign_slug" not in partner_cols:
        cur.execute("ALTER TABLE partners ADD COLUMN campaign_slug TEXT NOT NULL DEFAULT 'invoiceflow'")

    # 3. Visitors table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS visitors (
            visitor_id TEXT PRIMARY KEY,
            partner_slug TEXT NOT NULL,
            variant TEXT NOT NULL,
            activated INTEGER NOT NULL DEFAULT 0,
            campaign_slug TEXT NOT NULL DEFAULT 'invoiceflow',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        """
    )

    cur.execute("PRAGMA table_info(visitors)")
    visitor_cols = [r[1] for r in cur.fetchall()]
    if "campaign_slug" not in visitor_cols:
        cur.execute("ALTER TABLE visitors ADD COLUMN campaign_slug TEXT NOT NULL DEFAULT 'invoiceflow'")

    # Clean up test campaigns if present
    cur.execute("DELETE FROM campaigns WHERE slug IN ('gympro', 'kapoor-and-son-wood')")
    cur.execute("DELETE FROM partners WHERE campaign_slug IN ('gympro', 'kapoor-and-son-wood')")
    cur.execute("DELETE FROM visitors WHERE campaign_slug IN ('gympro', 'kapoor-and-son-wood')")

    # Seed default campaigns
    default_campaigns = [
        (
            "invoiceflow",
            "InvoiceFlow (B2B Billing SaaS)",
            "first_invoice_created",
            "self_serve",
            "/invoice-app",
            "guided_wizard",
            "/invoice-app",
            "onboarding_flow",
        ),
        (
            "fittrack",
            "FitTrack Pro (Fitness SaaS)",
            "first_workout_logged",
            "Simple Pricing Page",
            "/preview?campaign=fittrack&variant=Simple+Pricing+Page",
            "Interactive Calorie Calculator",
            "/preview?campaign=fittrack&variant=Interactive+Calorie+Calculator",
            "fittrack_onboarding",
        ),
        (
            "glowbeauty",
            "GlowSkin Beauty (D2C Skincare)",
            "first_order_completed",
            "Direct Catalog & Store",
            "/preview?campaign=glowbeauty&variant=Direct+Catalog+%26+Store",
            "Skin Quiz & Routine Builder",
            "/preview?campaign=glowbeauty&variant=Skin+Quiz+%26+Routine+Builder",
            "glowbeauty_onboarding",
        ),
    ]

    for camp in default_campaigns:
        cur.execute(
            """
            INSERT OR IGNORE INTO campaigns (slug, name, milestone_name, option_a_name, option_a_url, option_b_name, option_b_url, flag_key)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            camp,
        )

    # Seed default partners per campaign
    default_partners = [
        # InvoiceFlow (B2B SaaS)
        ("accountant-raj", "Raj & Co. Accountants", "accountant", "invoiceflow"),
        ("ca-priya", "Priya Tax Advisory", "accountant", "invoiceflow"),
        ("growth-agency", "ScaleUp Agency", "agency", "invoiceflow"),
        # FitTrack Pro (Fitness SaaS)
        ("iron-core-gym", "IronCore Gym Trainers", "trainer", "fittrack"),
        ("coach-alex", "Coach Alex Fitness", "creator", "fittrack"),
        ("city-runners", "City Runners Club", "community", "fittrack"),
        # GlowSkin Beauty (D2C Skincare)
        ("zoya-skincare", "Zoya Skincare Reviews", "creator", "glowbeauty"),
        ("luxe-spa", "Luxe Salon & Spa", "salon", "glowbeauty"),
        ("campus-beauty", "Campus Beauty Ambassadors", "community", "glowbeauty"),
    ]

    cur.executemany(
        "INSERT OR IGNORE INTO partners (slug, name, channel, campaign_slug) VALUES (?, ?, ?, ?)",
        default_partners,
    )

    conn.commit()
    conn.close()


def list_campaigns() -> list[dict]:
    conn = get_connection()
    rows = conn.execute("SELECT * FROM campaigns ORDER BY created_at ASC").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_campaign(slug: str) -> Optional[dict]:
    conn = get_connection()
    row = conn.execute("SELECT * FROM campaigns WHERE slug = ?", (slug,)).fetchone()
    conn.close()
    return dict(row) if row else None


def create_campaign(
    slug: str,
    name: str,
    milestone_name: str,
    option_a_name: str,
    option_b_name: str,
    option_a_url: str = "",
    option_b_url: str = "",
    flag_key: str = "",
) -> bool:
    conn = get_connection()
    try:
        effective_flag = flag_key.strip() if flag_key.strip() else f"exp_{slug}"
        conn.execute(
            """
            INSERT INTO campaigns (slug, name, milestone_name, option_a_name, option_a_url, option_b_name, option_b_url, flag_key)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                slug,
                name,
                milestone_name,
                option_a_name,
                option_a_url.strip(),
                option_b_name,
                option_b_url.strip(),
                effective_flag,
            ),
        )

        # Automatically seed a sample default partner for this new campaign
        sample_partners = [
            (f"affiliate-pro", "Growth Affiliate", "agency", slug),
            (f"founder-community", "Community Partner", "community", slug),
        ]
        conn.executemany(
            "INSERT OR IGNORE INTO partners (slug, name, channel, campaign_slug) VALUES (?, ?, ?, ?)",
            sample_partners,
        )

        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def list_partners(campaign_slug: str = "invoiceflow") -> list[dict]:
    conn = get_connection()
    rows = conn.execute(
        "SELECT slug, name, channel, clicks, activations, created_at, campaign_slug FROM partners WHERE campaign_slug = ? ORDER BY created_at DESC",
        (campaign_slug,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_partner(slug: str, campaign_slug: Optional[str] = None) -> Optional[dict]:
    conn = get_connection()
    if campaign_slug:
        row = conn.execute(
            "SELECT slug, name, channel, clicks, activations, campaign_slug FROM partners WHERE slug = ? AND campaign_slug = ?",
            (slug, campaign_slug),
        ).fetchone()
    else:
        # Fallback to any partner matching slug
        row = conn.execute(
            "SELECT slug, name, channel, clicks, activations, campaign_slug FROM partners WHERE slug = ? ORDER BY created_at DESC",
            (slug,),
        ).fetchone()
    conn.close()
    return dict(row) if row else None


def create_partner(slug: str, name: str, channel: str, campaign_slug: str = "invoiceflow") -> bool:
    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO partners (slug, name, channel, campaign_slug) VALUES (?, ?, ?, ?)",
            (slug, name, channel, campaign_slug),
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def record_visit(visitor_id: str, partner_slug: str, variant: str, campaign_slug: str = "invoiceflow") -> None:
    """Record a unique visitor and increment partner click count."""
    conn = get_connection()
    existing = conn.execute(
        "SELECT visitor_id FROM visitors WHERE visitor_id = ?",
        (visitor_id,),
    ).fetchone()

    if not existing:
        conn.execute(
            "INSERT INTO visitors (visitor_id, partner_slug, variant, activated, campaign_slug) VALUES (?, ?, ?, 0, ?)",
            (visitor_id, partner_slug, variant, campaign_slug),
        )
        conn.execute(
            "UPDATE partners SET clicks = clicks + 1 WHERE slug = ? AND campaign_slug = ?",
            (partner_slug, campaign_slug),
        )
        conn.commit()
    conn.close()


def get_visitor(visitor_id: str) -> Optional[dict]:
    conn = get_connection()
    row = conn.execute(
        "SELECT visitor_id, partner_slug, variant, activated, campaign_slug FROM visitors WHERE visitor_id = ?",
        (visitor_id,),
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def mark_visitor_activated(visitor_id: str) -> bool:
    """Deduplicate activation per visitor and increment partner activation count."""
    conn = get_connection()
    row = conn.execute(
        "SELECT partner_slug, activated, campaign_slug FROM visitors WHERE visitor_id = ?",
        (visitor_id,),
    ).fetchone()

    if not row or row["activated"] == 1:
        conn.close()
        return False

    campaign_slug = row["campaign_slug"] if "campaign_slug" in row.keys() else "invoiceflow"
    conn.execute("UPDATE visitors SET activated = 1 WHERE visitor_id = ?", (visitor_id,))
    conn.execute(
        "UPDATE partners SET activations = activations + 1 WHERE slug = ? AND campaign_slug = ?",
        (row["partner_slug"], campaign_slug),
    )
    conn.commit()
    conn.close()
    return True


def record_bulk_simulation(campaign_slug: str, records: list[dict]) -> None:
    """Efficiently insert N visitors and update partner counts in a single atomic SQLite transaction."""
    conn = get_connection()
    cur = conn.cursor()

    partner_clicks = {}
    partner_activations = {}
    visitor_rows = []

    for r in records:
        visitor_rows.append((
            r["visitor_id"],
            r["partner_slug"],
            r["variant"],
            r["activated"],
            campaign_slug,
        ))
        p = r["partner_slug"]
        partner_clicks[p] = partner_clicks.get(p, 0) + 1
        if r["activated"]:
            partner_activations[p] = partner_activations.get(p, 0) + 1

    cur.executemany(
        """
        INSERT INTO visitors (visitor_id, partner_slug, variant, activated, campaign_slug)
        VALUES (?, ?, ?, ?, ?)
        """,
        visitor_rows,
    )

    for p, clicks in partner_clicks.items():
        acts = partner_activations.get(p, 0)
        cur.execute(
            """
            UPDATE partners 
            SET clicks = clicks + ?, activations = activations + ? 
            WHERE slug = ? AND campaign_slug = ?
            """,
            (clicks, acts, p, campaign_slug),
        )

    conn.commit()
    conn.close()


def get_campaign_stats(campaign_slug: str = "invoiceflow") -> dict:
    """Aggregate exposures, activations, and variant performance for a campaign."""
    conn = get_connection()
    visitors = conn.execute(
        "SELECT variant, activated FROM visitors WHERE campaign_slug = ?",
        (campaign_slug,),
    ).fetchall()
    conn.close()

    total_visitors = len(visitors)
    total_activations = sum(1 for v in visitors if v["activated"] == 1)

    variant_stats = {}
    for v in visitors:
        var = v["variant"]
        if var not in variant_stats:
            variant_stats[var] = {"exposures": 0, "activations": 0}
        variant_stats[var]["exposures"] += 1
        if v["activated"] == 1:
            variant_stats[var]["activations"] += 1

    return {
        "total_visitors": total_visitors,
        "total_activations": total_activations,
        "variant_stats": variant_stats,
    }


def sync_campaigns_from_flagsmith(features: list) -> None:
    """Sync any new features created in Flagsmith Cloud directly into SQLite campaigns."""
    if not features:
        return
    conn = get_connection()
    cur = conn.cursor()
    existing_flags = {r[0] for r in cur.execute("SELECT flag_key FROM campaigns").fetchall()}

    for f in features:
        flag_key = f.get("flag_key")
        if not flag_key or flag_key in existing_flags:
            continue
        slug = re.sub(r"[^a-z0-9-]", "-", flag_key.replace("_onboarding", "").lower()).strip("-")
        name = f.get("name") or slug.title()
        opt_a = f.get("option_a_name") or "Option 1 (Control)"
        opt_b = f.get("option_b_name") or "Option 2 (Treatment)"

        cur.execute(
            """
            INSERT OR IGNORE INTO campaigns (slug, name, milestone_name, option_a_name, option_a_url, option_b_name, option_b_url, flag_key)
            VALUES (?, ?, ?, ?, '', ?, '', ?)
            """,
            (slug, name, f"{slug}_activation", opt_a, opt_b, flag_key),
        )
        cur.execute(
            """
            INSERT OR IGNORE INTO partners (slug, name, channel, clicks, activations, campaign_slug)
            VALUES (?, ?, ?, 0, 0, ?), (?, ?, ?, 0, 0, ?)
            """,
            (
                f"{slug}-affiliate-1", "Lead Affiliate Partner", "affiliate", slug,
                f"{slug}-creator-1", "Featured Creator", "creator", slug,
            ),
        )
        print(f"[PartnerSplit DB] Auto-synced new Flagsmith Cloud feature: '{flag_key}' as campaign '{slug}'")

    conn.commit()
    conn.close()


