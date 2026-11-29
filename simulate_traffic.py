"""
Automated Traffic & Cohort Simulator for PartnerSplit.

Simulates N unique partner-referred visitors hitting the live FastAPI server,
getting bucketed by Flagsmith for any campaign (InvoiceFlow, FitTrack, GlowSkin Beauty, or Custom),
and completing the downstream conversion milestone based on realistic variant probabilities.
"""

import argparse
import random
import uuid
import httpx

CAMPAIGN_CONFIGS = {
    "invoiceflow": {
        "name": "InvoiceFlow (B2B Billing SaaS)",
        "partners": ["accountant-raj", "ca-priya", "growth-agency"],
        "milestone_event": "first_invoice_created",
        "option_a": "self_serve",
        "option_b": "guided_wizard",
    },
    "fittrack": {
        "name": "FitTrack Pro (Fitness SaaS)",
        "partners": ["iron-core-gym", "coach-alex", "city-runners"],
        "milestone_event": "first_workout_logged",
        "option_a": "Simple Pricing Page",
        "option_b": "Interactive Calorie Calculator",
    },
    "glowbeauty": {
        "name": "GlowSkin Beauty (D2C Skincare)",
        "partners": ["zoya-skincare", "luxe-spa", "campus-beauty"],
        "milestone_event": "first_order_completed",
        "option_a": "Direct Catalog & Store",
        "option_b": "Skin Quiz & Routine Builder",
    },
}

# Realistic completion probabilities for simulated cohort testing
# Treatment (guided/interactive) typically achieves ~2x conversion rate over blank Control
CONVERSION_PROBABILITY = {
    "control": 0.14,
    "treatment": 0.28,
}


def run_simulation(base_url: str, campaign_slug: str, count: int) -> None:
    cfg = CAMPAIGN_CONFIGS.get(campaign_slug, {
        "name": campaign_slug.title(),
        "partners": ["affiliate-1"],
        "milestone_event": "first_milestone_completed",
        "option_a": "Option A (Control)",
        "option_b": "Option B (Treatment)",
    })

    print(f"\n========================================================")
    print(f"Starting Simulation: {count} Visitors for '{cfg['name']}'")
    print(f"Target URL: {base_url} | Milestone: {cfg['milestone_event']}")
    print(f"========================================================\n")

    stats = {}
    headers = {"Accept": "application/json"}

    with httpx.Client(base_url=base_url, timeout=20.0) as client:
        for i in range(1, count + 1):
            visitor_id = f"sim_{uuid.uuid4().hex[:10]}"
            partner_slug = random.choice(cfg["partners"])

            # 1. Hit partner referral link -> Flagsmith evaluates variant & logs exposure
            if campaign_slug == "invoiceflow":
                url = f"/r/{partner_slug}"
            else:
                url = f"/c/{campaign_slug}/r/{partner_slug}"

            resp = client.get(
                url,
                params={"visitor_id": visitor_id},
                headers=headers,
            )
            resp.raise_for_status()
            data = resp.json()
            variant = data.get("variant", cfg["option_a"])

            if variant not in stats:
                stats[variant] = {"exposures": 0, "conversions": 0}
            stats[variant]["exposures"] += 1

            # 2. Simulate realistic conversion behavior: Treatment converts at ~28%, Control at ~14%
            is_treatment = (variant == cfg["option_b"])
            prob = CONVERSION_PROBABILITY["treatment"] if is_treatment else CONVERSION_PROBABILITY["control"]

            if random.random() < prob:
                conv_resp = client.post(
                    "/api/v1/track",
                    data={
                        "visitor_id": visitor_id,
                        "event": cfg["milestone_event"],
                        "campaign_slug": campaign_slug,
                    },
                    headers=headers,
                )
                conv_resp.raise_for_status()
                stats[variant]["conversions"] += 1

            if i % 25 == 0 or i == count:
                print(f"Processed {i}/{count} simulated visitors...")

    print("\n========================================================")
    print(f"Simulation Summary for '{cfg['name']}' (Sent to Flagsmith)")
    print("========================================================")
    for variant, s in stats.items():
        rate = (s["conversions"] / s["exposures"] * 100) if s["exposures"] else 0.0
        print(f"  {variant:32s} | Exposures: {s['exposures']:4d} | Conversions: {s['conversions']:4d} | Rate: {rate:.1f}%")

    print("\nResults delivered to Flagsmith Cloud and live dashboard.")
    print("Check https://partnersplit.onrender.com/dashboard or https://app.flagsmith.com\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Simulate partner referral traffic for PartnerSplit.")
    parser.add_argument(
        "--campaign",
        choices=["invoiceflow", "fittrack", "glowbeauty"],
        default="invoiceflow",
        help="Target business / campaign: invoiceflow (default), fittrack, or glowbeauty",
    )
    parser.add_argument("--url", default="https://partnersplit.onrender.com", help="Base URL of running PartnerSplit app (default: Render)")
    parser.add_argument("--count", type=int, default=50, help="Number of simulated visitors to generate (default: 50)")
    args = parser.parse_args()

    run_simulation(base_url=args.url, campaign_slug=args.campaign, count=args.count)
