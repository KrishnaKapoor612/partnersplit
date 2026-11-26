"""
Automated Traffic & Cohort Simulator for PartnerSplit.

Simulates N unique partner-referred visitors hitting the live FastAPI server,
getting bucketed by Flagsmith (`onboarding_flow`), and completing their first
invoice based on realistic variant conversion probabilities.
"""

import argparse
import random
import uuid
import httpx

PARTNERS = ["accountant-raj", "ca-priya", "growth-agency"]

# Realistic completion probabilities for simulated cohort testing
CONVERSION_PROBABILITY = {
    "self_serve": 0.14,
    "guided_wizard": 0.28,
}


def run_simulation(base_url: str, count: int) -> None:
    stats = {
        "self_serve": {"exposures": 0, "conversions": 0},
        "guided_wizard": {"exposures": 0, "conversions": 0},
    }

    headers = {"Accept": "application/json"}

    with httpx.Client(base_url=base_url, timeout=15.0) as client:
        for i in range(1, count + 1):
            visitor_id = f"sim_{uuid.uuid4().hex[:10]}"
            partner_slug = random.choice(PARTNERS)

            # 1. Hit partner referral link -> Flagsmith evaluates variant & logs exposure
            resp = client.get(
                f"/r/{partner_slug}",
                params={"visitor_id": visitor_id},
                headers=headers,
            )
            resp.raise_for_status()
            data = resp.json()
            variant = data["variant"]
            stats[variant]["exposures"] += 1

            # 2. Simulate whether visitor completes first invoice
            prob = CONVERSION_PROBABILITY.get(variant, 0.15)
            if random.random() < prob:
                conv = client.post(
                    "/api/complete-invoice",
                    data={
                        "visitor_id": visitor_id,
                        "client_name": f"Sim Client {i}",
                        "service_desc": "Simulated Consulting",
                        "amount": "5000",
                    },
                    headers=headers,
                )
                conv.raise_for_status()
                stats[variant]["conversions"] += 1

            if i % 20 == 0 or i == count:
                print(f"Processed {i}/{count} simulated visitors...")

    print("\n=== Simulation Summary (Sent to Flagsmith) ===")
    for variant, s in stats.items():
        rate = (s["conversions"] / s["exposures"] * 100) if s["exposures"] else 0.0
        print(
            f"  {variant:15s} | Exposures: {s['exposures']:4d} | Conversions: {s['conversions']:4d} | Rate: {rate:.1f}%"
        )
    print("\nOpen https://app.flagsmith.com -> Experiments to view Bayesian results.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Simulate partner referral traffic for PartnerSplit.")
    parser.add_argument("--url", default="http://127.0.0.1:8000", help="Base URL of running PartnerSplit app")
    parser.add_argument("--count", type=int, default=100, help="Number of simulated visitors to generate")
    args = parser.parse_args()

    run_simulation(base_url=args.url, count=args.count)
