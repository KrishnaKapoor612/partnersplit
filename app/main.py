import re
import uuid
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Form, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.db import (
    create_partner,
    get_partner,
    get_visitor,
    init_db,
    list_partners,
    mark_visitor_activated,
    record_visit,
)
from app.flagsmith_client import (
    CONVERSION_EVENT,
    FLAG_KEY,
    get_onboarding_variant,
    is_flagsmith_configured,
    track_first_invoice,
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
def dashboard(request: Request, error: Optional[str] = None) -> HTMLResponse:
    partners = list_partners()
    total_clicks = sum(p["clicks"] for p in partners)
    total_activations = sum(p["activations"] for p in partners)

    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={
            "partners": partners,
            "total_clicks": total_clicks,
            "total_activations": total_activations,
            "flagsmith_ok": is_flagsmith_configured(),
            "flag_key": FLAG_KEY,
            "conversion_event": CONVERSION_EVENT,
            "error": error,
        },
    )


@app.post("/partners/create")
def add_partner(
    name: str = Form(...),
    slug: str = Form(...),
    channel: str = Form("accountant"),
) -> RedirectResponse:
    clean_slug = re.sub(r"[^a-z0-9-]", "-", slug.strip().lower()).strip("-")
    if not clean_slug or not name.strip():
        return RedirectResponse(url="/dashboard?error=Invalid+partner+name+or+slug", status_code=303)

    created = create_partner(slug=clean_slug, name=name.strip(), channel=channel.strip().lower())
    if not created:
        return RedirectResponse(url="/dashboard?error=Partner+slug+already+exists", status_code=303)

    return RedirectResponse(url="/dashboard", status_code=303)


@app.get("/r/{partner_slug}")
def referral_gateway(
    request: Request,
    partner_slug: str,
    visitor_id: Optional[str] = Query(default=None),
):
    partner = get_partner(partner_slug)
    if not partner:
        return HTMLResponse("<h1>404 - Partner link not found</h1>", status_code=404)

    # Use explicit query param (for simulator), existing cookie (if same partner), or generate a new durable UUID
    cookie_vid = request.cookies.get("ps_visitor_id")
    vid = visitor_id or cookie_vid or f"vis_{uuid.uuid4().hex[:12]}"

    existing_visitor = get_visitor(vid)
    if existing_visitor and existing_visitor["partner_slug"] != partner["slug"] and not visitor_id:
        # Visitor clicked a different partner's link -> start a fresh attributed session for this partner
        vid = f"vis_{uuid.uuid4().hex[:12]}"
        existing_visitor = None

    if existing_visitor:
        variant = existing_visitor["variant"]
    else:
        variant = get_onboarding_variant(
            visitor_id=vid,
            partner_slug=partner["slug"],
            channel=partner["channel"],
        )
        record_visit(visitor_id=vid, partner_slug=partner["slug"], variant=variant)

    # If caller wants JSON (e.g. automated traffic simulator), return JSON directly
    if "application/json" in request.headers.get("accept", ""):
        return JSONResponse(
            {
                "visitor_id": vid,
                "partner_slug": partner["slug"],
                "variant": variant,
            }
        )

    response = RedirectResponse(url="/invoice-app", status_code=302)
    response.set_cookie(key="ps_visitor_id", value=vid, max_age=60 * 60 * 24 * 7, httponly=True)
    return response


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
            "flag_key": FLAG_KEY,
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
                "event_name": CONVERSION_EVENT,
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
            "conversion_event": CONVERSION_EVENT,
        },
    )
