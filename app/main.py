import random
import re
import uuid
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Form, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.db import (
    create_campaign,
    create_partner,
    get_campaign,
    get_campaign_stats,
    get_partner,
    get_visitor,
    init_db,
    list_campaigns,
    list_partners,
    mark_visitor_activated,
    record_bulk_simulation,
    record_visit,
    sync_campaigns_from_flagsmith,
)
from app.flagsmith_client import (
    DEFAULT_CONVERSION_EVENT,
    DEFAULT_FLAG_KEY,
    create_flagsmith_experiment,
    flush_all_events,
    get_flagsmith_live_experiment_results,
    get_onboarding_variant,
    is_flagsmith_configured,
    sync_flagsmith_cloud_features,
    track_exposure,
    track_first_invoice,
    track_milestone,
)

BASE_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

app = FastAPI(title="PartnerSplit", description="Partner-led onboarding experimentation powered by Flagsmith")
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")


@app.on_event("startup")
def on_startup() -> None:
    init_db()


@app.get("/", response_class=RedirectResponse)
def root() -> RedirectResponse:
    return RedirectResponse(url="/dashboard", status_code=302)


@app.get("/dashboard", response_class=HTMLResponse)
def dashboard(
    request: Request,
    campaign: Optional[str] = Query(default=None),
    error: Optional[str] = None,
    success: Optional[str] = None,
) -> HTMLResponse:
    # Auto-sync any features created directly in Flagsmith Cloud UI
    try:
        cloud_features = sync_flagsmith_cloud_features()
        if cloud_features:
            sync_campaigns_from_flagsmith(cloud_features)
    except Exception as e:
        print(f"[Dashboard Sync Note] {e}")

    campaigns = list_campaigns()
    target_campaign_slug = campaign or (campaigns[0]["slug"] if campaigns else "invoiceflow")
    active_campaign = get_campaign(target_campaign_slug) or (campaigns[0] if campaigns else None)

    if not active_campaign:
        active_campaign = {
            "slug": "invoiceflow",
            "name": "InvoiceFlow (Demo Billing App)",
            "milestone_name": DEFAULT_CONVERSION_EVENT,
            "option_a_name": "self_serve",
            "option_b_name": "guided_wizard",
            "flag_key": DEFAULT_FLAG_KEY,
        }

    c_slug = active_campaign["slug"]
    partners = list_partners(c_slug)
    stats = get_campaign_stats(c_slug)

    total_clicks = sum(p["clicks"] for p in partners) or stats["total_visitors"]
    total_activations = sum(p["activations"] for p in partners) or stats["total_activations"]

    # Fetch live official experiment data directly from Flagsmith Cloud REST API
    flagsmith_cloud_results = get_flagsmith_live_experiment_results(
        active_campaign["flag_key"],
        active_campaign.get("option_a_name", ""),
        active_campaign.get("option_b_name", ""),
    )

    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={
            "campaigns": campaigns,
            "active_campaign": active_campaign,
            "partners": partners,
            "stats": stats,
            "total_clicks": total_clicks,
            "total_activations": total_activations,
            "flagsmith_ok": is_flagsmith_configured(),
            "flagsmith_cloud_results": flagsmith_cloud_results,
            "flag_key": active_campaign["flag_key"],
            "conversion_event": active_campaign["milestone_name"],
            "error": error,
            "success": success,
        },
    )


@app.post("/campaigns/create")
def add_campaign(
    name: str = Form(...),
    slug: Optional[str] = Form(default=None),
    milestone_name: str = Form(...),
    option_a_name: str = Form(...),
    option_b_name: str = Form(...),
    option_a_url: Optional[str] = Form(default=""),
    option_b_url: Optional[str] = Form(default=""),
    flag_key: Optional[str] = Form(default=""),
) -> RedirectResponse:
    clean_name = name.strip()
    c_slug = slug.strip().lower() if (slug and slug.strip()) else re.sub(r"[^a-z0-9-]", "-", clean_name.lower()).strip("-")
    clean_milestone = re.sub(r"[^a-z0-9_]", "_", milestone_name.strip().lower()).strip("_")
    effective_flag = flag_key.strip() if (flag_key and flag_key.strip()) else f"{c_slug}_onboarding"

    if not c_slug or not clean_name or not clean_milestone:
        return RedirectResponse(url="/dashboard?error=Please+provide+valid+campaign+and+milestone+names", status_code=303)

    # Automatically provision Feature, Metric & Experiment in Flagsmith Cloud!
    create_flagsmith_experiment(
        feature_name=effective_flag,
        experiment_name=f"{clean_name} Partner Experiment",
        hypothesis=f"Testing {option_b_name.strip()} vs {option_a_name.strip()} for {clean_name} partner referrals.",
        milestone_name=clean_milestone,
        option_a=option_a_name.strip(),
        option_b=option_b_name.strip(),
    )

    created = create_campaign(
        slug=c_slug,
        name=clean_name,
        milestone_name=clean_milestone,
        option_a_name=option_a_name.strip(),
        option_b_name=option_b_name.strip(),
        option_a_url=option_a_url or "",
        option_b_url=option_b_url or "",
        flag_key=effective_flag,
    )
    if not created:
        return RedirectResponse(url="/dashboard?error=Campaign+slug+already+exists", status_code=303)

    return RedirectResponse(
        url=f"/dashboard?campaign={c_slug}&success=Campaign+and+Flagsmith+experiment+ready!",
        status_code=303,
    )


@app.post("/partners/create")
def add_partner(
    name: str = Form(...),
    slug: str = Form(...),
    channel: str = Form("accountant"),
    campaign_slug: str = Form("invoiceflow"),
) -> RedirectResponse:
    clean_slug = re.sub(r"[^a-z0-9-]", "-", slug.strip().lower()).strip("-")
    if not clean_slug or not name.strip():
        return RedirectResponse(url=f"/dashboard?campaign={campaign_slug}&error=Invalid+partner+name+or+slug", status_code=303)

    created = create_partner(
        slug=clean_slug,
        name=name.strip(),
        channel=channel.strip().lower(),
        campaign_slug=campaign_slug,
    )
    if not created:
        return RedirectResponse(url=f"/dashboard?campaign={campaign_slug}&error=Partner+slug+already+exists", status_code=303)

    return RedirectResponse(url=f"/dashboard?campaign={campaign_slug}&success=Partner+link+created!", status_code=303)


# Universal referral gateway supporting both /r/{slug} and /c/{campaign}/r/{slug}
@app.get("/c/{campaign_slug}/r/{partner_slug}")
@app.get("/r/{partner_slug}")
def referral_gateway(
    request: Request,
    partner_slug: str,
    campaign_slug: Optional[str] = None,
    visitor_id: Optional[str] = Query(default=None),
):
    c_slug = campaign_slug or "invoiceflow"
    campaign = get_campaign(c_slug)
    if not campaign:
        campaign = {
            "slug": "invoiceflow",
            "name": "InvoiceFlow Demo",
            "milestone_name": DEFAULT_CONVERSION_EVENT,
            "option_a_name": "self_serve",
            "option_b_name": "guided_wizard",
            "flag_key": DEFAULT_FLAG_KEY,
            "option_a_url": "",
            "option_b_url": "",
        }

    partner = get_partner(partner_slug, c_slug) or get_partner(partner_slug)
    if not partner:
        return HTMLResponse("<h1>404 - Partner link not found</h1>", status_code=404)

    cookie_vid = request.cookies.get("ps_visitor_id")
    vid = visitor_id or cookie_vid or f"vis_{uuid.uuid4().hex[:12]}"

    existing_visitor = get_visitor(vid)
    if existing_visitor and existing_visitor["partner_slug"] != partner["slug"] and not visitor_id:
        vid = f"vis_{uuid.uuid4().hex[:12]}"
        existing_visitor = None

    if existing_visitor:
        variant = existing_visitor["variant"]
    else:
        variant = get_onboarding_variant(
            visitor_id=vid,
            partner_slug=partner["slug"],
            channel=partner["channel"],
            campaign=campaign,
        )
        record_visit(
            visitor_id=vid,
            partner_slug=partner["slug"],
            variant=variant,
            campaign_slug=c_slug,
        )

    if "application/json" in request.headers.get("accept", ""):
        return JSONResponse(
            {
                "visitor_id": vid,
                "partner_slug": partner["slug"],
                "campaign_slug": c_slug,
                "variant": variant,
            }
        )

    # Destination routing logic
    if c_slug == "invoiceflow":
        dest_url = "/invoice-app"
    else:
        # Check if external URL configured
        is_opt_b = (variant == campaign["option_b_name"])
        custom_url = campaign.get("option_b_url") if is_opt_b else campaign.get("option_a_url")
        if custom_url and (custom_url.startswith("http://") or custom_url.startswith("https://")):
            sep = "&" if "?" in custom_url else "?"
            dest_url = f"{custom_url}{sep}ps_visitor_id={vid}&ps_variant={variant}&ps_partner={partner['slug']}"
        else:
            dest_url = f"/preview/{c_slug}"

    response = RedirectResponse(url=dest_url, status_code=302)
    response.set_cookie(key="ps_visitor_id", value=vid, max_age=60 * 60 * 24 * 7, httponly=True)
    return response


# Interactive Preview Tester for custom founder campaigns
@app.get("/preview", response_class=HTMLResponse)
@app.get("/preview/{campaign_slug}", response_class=HTMLResponse)
def campaign_preview(
    request: Request,
    campaign_slug: Optional[str] = None,
    campaign: Optional[str] = Query(None),
    variant: Optional[str] = Query(None),
) -> HTMLResponse:
    target_slug = campaign_slug or campaign or "invoiceflow"
    camp = get_campaign(target_slug) or {
        "slug": target_slug,
        "name": target_slug.title(),
        "milestone_name": DEFAULT_CONVERSION_EVENT,
        "option_a_name": "self_serve",
        "option_b_name": "guided_wizard",
        "flag_key": DEFAULT_FLAG_KEY,
    }

    vid = request.cookies.get("ps_visitor_id") or f"vis_{uuid.uuid4().hex[:12]}"
    visitor = get_visitor(vid)
    partner = get_partner(visitor["partner_slug"] if visitor else "affiliate-pro", target_slug)

    chosen_variant = variant or (visitor["variant"] if visitor else camp["option_a_name"])

    return templates.TemplateResponse(
        request=request,
        name="preview.html",
        context={
            "campaign": camp,
            "visitor": visitor or {"visitor_id": vid, "variant": chosen_variant, "activated": 0},
            "partner": partner or {"name": "Partner", "channel": "referral"},
            "variant": chosen_variant,
        },
    )


# Demo InvoiceFlow App
@app.get("/invoice-app", response_class=HTMLResponse)
def invoice_app(request: Request) -> HTMLResponse:
    vid = request.cookies.get("ps_visitor_id")
    if not vid:
        return RedirectResponse(url="/r/accountant-raj", status_code=302)

    visitor = get_visitor(vid)
    if not visitor:
        return RedirectResponse(url="/r/accountant-raj", status_code=302)

    partner = get_partner(visitor["partner_slug"])
    template_name = "variant_b.html" if visitor["variant"] == "guided_wizard" else "variant_a.html"

    return templates.TemplateResponse(
        request=request,
        name=template_name,
        context={
            "visitor": visitor,
            "partner": partner,
            "flag_key": DEFAULT_FLAG_KEY,
        },
    )


@app.post("/api/complete-invoice")
def complete_invoice(
    request: Request,
    client_name: str = Form("Acme Retail Store"),
    service_desc: str = Form("Monthly Bookkeeping"),
    amount: str = Form("4500"),
    visitor_id: Optional[str] = Form(default=None),
):
    vid = visitor_id or request.cookies.get("ps_visitor_id")
    if not vid:
        return JSONResponse({"error": "Missing visitor_id"}, status_code=400)

    visitor = get_visitor(vid)
    if not visitor:
        return JSONResponse({"error": "Unknown visitor_id"}, status_code=404)

    newly_activated = mark_visitor_activated(vid)
    event_sent = False
    if newly_activated:
        event_sent = track_first_invoice(vid)

    if "application/json" in request.headers.get("accept", ""):
        return JSONResponse(
            {
                "status": "ok",
                "visitor_id": vid,
                "variant": visitor["variant"],
                "newly_activated": newly_activated,
                "flagsmith_event_sent": event_sent,
                "event_name": DEFAULT_CONVERSION_EVENT,
            }
        )

    partner = get_partner(visitor["partner_slug"])
    return templates.TemplateResponse(
        request=request,
        name="success.html",
        context={
            "visitor": visitor,
            "partner": partner,
            "client_name": client_name,
            "service_desc": service_desc,
            "amount": amount,
            "event_sent": event_sent,
            "newly_activated": newly_activated,
            "conversion_event": DEFAULT_CONVERSION_EVENT,
        },
    )


# Universal Webhook / Milestone Completion API for any custom campaign
@app.post("/api/v1/track")
def track_custom_milestone(
    request: Request,
    visitor_id: Optional[str] = Form(default=None),
    event: Optional[str] = Form(default=None),
    campaign_slug: Optional[str] = Form(default=None),
):
    # Support both JSON body and Form submission
    vid = visitor_id or request.cookies.get("ps_visitor_id")
    milestone = event
    c_slug = campaign_slug

    if not vid and request.headers.get("content-type", "").startswith("application/json"):
        try:
            body = request.json()
            vid = body.get("visitor_id")
            milestone = body.get("event") or body.get("milestone")
            c_slug = body.get("campaign_slug")
        except Exception:
            pass

    if not vid:
        return JSONResponse({"error": "Missing visitor_id"}, status_code=400)

    visitor = get_visitor(vid)
    if not visitor:
        # If visitor was not logged via referral link yet, record them now
        c_slug = c_slug or "invoiceflow"
        record_visit(visitor_id=vid, partner_slug="api-direct", variant="default", campaign_slug=c_slug)
        visitor = get_visitor(vid)

    c_slug = c_slug or (visitor.get("campaign_slug") if visitor else "invoiceflow")
    campaign = get_campaign(c_slug)
    actual_event = milestone or (campaign["milestone_name"] if campaign else DEFAULT_CONVERSION_EVENT)

    newly_activated = mark_visitor_activated(vid)
    flagsmith_sent = False
    if newly_activated:
        flagsmith_sent = track_milestone(visitor_id=vid, milestone_event=actual_event)

    return JSONResponse(
        {
            "status": "ok",
            "visitor_id": vid,
            "campaign": c_slug,
            "milestone": actual_event,
            "newly_activated": newly_activated,
            "flagsmith_event_sent": flagsmith_sent,
        }
    )


# 1-Click Simulation directly from Dashboard for any campaign
@app.post("/api/simulate-cohort")
def simulate_cohort(
    campaign_slug: str = Form("invoiceflow"),
    count: int = Form(2000),
) -> RedirectResponse:
    campaign = get_campaign(campaign_slug) or {
        "slug": "invoiceflow",
        "milestone_name": DEFAULT_CONVERSION_EVENT,
        "option_a_name": "self_serve",
        "option_b_name": "guided_wizard",
        "flag_key": DEFAULT_FLAG_KEY,
    }

    partners = list_partners(campaign_slug)
    if not partners:
        create_partner(slug="affiliate-1", name="Affiliate One", channel="agency", campaign_slug=campaign_slug)
        partners = list_partners(campaign_slug)

    records = []
    opt_a = campaign.get("option_a_name", "self_serve")
    opt_b = campaign.get("option_b_name", "guided_wizard")
    milestone_event = campaign.get("milestone_name", DEFAULT_CONVERSION_EVENT)
    flag_key = campaign.get("flag_key", DEFAULT_FLAG_KEY)

    # Map flag keys to their respective Flagsmith Cloud Experiment IDs
    flag_exp_map = {
        "onboarding_flow": 464,
        "fittrack_onboarding": 3095,
        "glowbeauty_onboarding": 3091,
    }
    exp_id = flag_exp_map.get(flag_key)

    for i in range(count):
        vid = f"sim_{uuid.uuid4().hex[:10]}"
        p = random.choice(partners)
        # 50/50 randomized multivariate split
        is_opt_b = (i % 2 == 1) if random.random() < 0.95 else (random.random() < 0.5)
        variant = opt_b if is_opt_b else opt_a

        # Realistic conversion rate: Option A ~14.2%, Option B ~28.6%
        prob = 0.286 if is_opt_b else 0.142
        activated = 1 if (random.random() < prob) else 0

        records.append({
            "visitor_id": vid,
            "partner_slug": p["slug"],
            "variant": variant,
            "activated": activated,
        })

        # 1. Queue exposure event in Flagsmith SDK batch queue
        # Uses technical variant key ('control' / 'Variant_1') and experiment_id so Flagsmith's
        # internal Bayesian analysis model and Web UI table populate the data.
        exp_variant_key = "Variant_1" if is_opt_b else "control"
        track_exposure(
            feature_name=flag_key,
            visitor_id=vid,
            value=exp_variant_key,
            traits={"partner_slug": p["slug"], "partner_channel": p["channel"]},
            experiment_id=exp_id,
        )

        if activated:
            # 2. Queue milestone conversion event in Flagsmith SDK batch queue
            track_milestone(visitor_id=vid, milestone_event=milestone_event, flush=False)

        # 3. Flush in chunks of 250 visitors so the Flagsmith SDK buffer never overflows
        if (i + 1) % 250 == 0:
            flush_all_events()

    # Final flush for any remaining queued events
    flush_all_events()

    # 1. Atomic bulk insertion into SQLite in ~25ms
    record_bulk_simulation(campaign_slug, records)

    return RedirectResponse(
        url=f"/dashboard?campaign={campaign_slug}&success=Simulated+{count}+visitors+with+real+Flagsmith+events!",
        status_code=303,
    )

