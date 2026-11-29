import os
import math
from typing import Optional
from dotenv import load_dotenv
import httpx
from flagsmith import Flagsmith

load_dotenv()

DEFAULT_FLAG_KEY = "onboarding_flow"
DEFAULT_CONVERSION_EVENT = "first_invoice_created"
DEFAULT_VARIANT = "self_serve"
PROJECT_ID = 53934
ENV_API_KEY = "isCXJ2DDRj35SaTH5qnBqU"  # Flagsmith Cloud Development Environment API Key

_client: Optional[Flagsmith] = None

# Cache mapping feature flag keys to their respective Flagsmith Experiment IDs
_FLAG_EXP_CACHE: dict = {
    "onboarding_flow": 464,
    "fittrack_onboarding": 3095,
    "glowbeauty_onboarding": 3091,
}


def get_experiment_id_for_flag(flag_key: str) -> Optional[int]:
    """
    Dynamically resolve the Flagsmith Experiment ID for any feature flag.
    Works for built-in campaigns and any custom new campaigns launched by founders.
    """
    if flag_key in _FLAG_EXP_CACHE:
        return _FLAG_EXP_CACHE[flag_key]

    admin_token = os.getenv("FLAGSMITH_ADMIN_TOKEN", "ebf6750ed3434844c6239ba75e076d0001096d6a").strip()
    if not admin_token:
        return None

    try:
        headers = {"Authorization": f"Token {admin_token}", "Content-Type": "application/json"}
        with httpx.Client(timeout=8.0) as http_client:
            resp = http_client.get(
                f"https://api.flagsmith.com/api/v1/environments/{ENV_API_KEY}/experiments/",
                headers=headers,
            )
            if resp.status_code == 200:
                for exp in resp.json().get("results", []):
                    f_name = exp.get("feature", {}).get("name")
                    if f_name:
                        _FLAG_EXP_CACHE[f_name] = exp["id"]
                return _FLAG_EXP_CACHE.get(flag_key)
    except Exception as e:
        print(f"[Flagsmith Exp Cache] Note: {e}")
    return None


def get_flagsmith_client() -> Optional[Flagsmith]:
    """Lazily initialize the Flagsmith client with event tracking enabled."""
    global _client
    if _client is not None:
        return _client

    env_key = os.getenv("FLAGSMITH_ENVIRONMENT_KEY", "").strip()
    if not env_key or env_key == "ser.paste_your_server_side_key_here":
        return None

    _client = Flagsmith(
        environment_key=env_key,
        enable_events=True,
    )
    return _client


def is_flagsmith_configured() -> bool:
    return get_flagsmith_client() is not None


def create_flagsmith_experiment(
    feature_name: str,
    experiment_name: str,
    hypothesis: str,
    milestone_name: str,
    option_a: str,
    option_b: str,
) -> bool:
    """
    Full End-to-End Automation in Flagsmith Cloud:
    1. Creates Multivariate Feature Flag in Features tab
    2. Creates Occurrence Metric in Metrics tab
    3. Creates Experiment in Experiments tab (50/50 Rollout)
    4. Starts the Experiment so it immediately shows up as RUNNING!
    """
    admin_token = os.getenv("FLAGSMITH_ADMIN_TOKEN", "ebf6750ed3434844c6239ba75e076d0001096d6a").strip()
    if not admin_token:
        print("[Flagsmith Cloud] No FLAGSMITH_ADMIN_TOKEN, skipping automated Cloud experiment creation.")
        return False

    headers = {
        "Authorization": f"Token {admin_token}",
        "Content-Type": "application/json",
    }

    try:
        with httpx.Client(timeout=15.0) as http_client:
            # 1. Create or fetch Feature Flag
            feature_id = None
            opt_id = None

            # Check if feature already exists
            feat_list_resp = http_client.get(
                f"https://api.flagsmith.com/api/v1/projects/{PROJECT_ID}/features/",
                headers=headers,
            )
            if feat_list_resp.status_code == 200:
                for f in feat_list_resp.json().get("results", []):
                    if f["name"] == feature_name:
                        feature_id = f["id"]
                        if f.get("multivariate_options"):
                            opt_id = f["multivariate_options"][0]["id"]
                        break

            if not feature_id:
                feat_payload = {
                    "name": feature_name,
                    "type": "MULTIVARIATE",
                    "default_enabled": True,
                    "initial_value": option_a,
                    "description": f"PartnerSplit experiment: {option_a} vs {option_b} (50/50)",
                    "is_server_key_only": True,
                    "multivariate_options": [
                        {
                            "type": "unicode",
                            "string_value": option_b,
                            "default_percentage_allocation": 50,
                        }
                    ],
                }
                feat_resp = http_client.post(
                    f"https://api.flagsmith.com/api/v1/projects/{PROJECT_ID}/features/",
                    headers=headers,
                    json=feat_payload,
                )
                if feat_resp.status_code in (200, 201):
                    f_data = feat_resp.json()
                    feature_id = f_data["id"]
                    opt_id = f_data["multivariate_options"][0]["id"]
                    print(f"[Flagsmith Cloud] Created Feature '{feature_name}' (ID: {feature_id})")
                else:
                    print(f"[Flagsmith Cloud] Feature create note: {feat_resp.text}")

            if not feature_id or not opt_id:
                return False

            # 2. Create Occurrence Metric in Metrics tab
            metric_id = None
            metric_payload = {
                "name": f"{experiment_name} Activation Rate",
                "description": f"Tracks {milestone_name} activations for partner-referred visitors.",
                "aggregation": "occurrence",
                "direction": "up",
                "definition": {
                    "event": milestone_name,
                    "version": 1,
                },
            }
            metric_resp = http_client.post(
                f"https://api.flagsmith.com/api/v1/environments/{ENV_API_KEY}/experiment-metrics/",
                headers=headers,
                json=metric_payload,
            )
            if metric_resp.status_code in (200, 201):
                metric_id = metric_resp.json()["id"]
                print(f"[Flagsmith Cloud] Created Metric '{metric_payload['name']}' (ID: {metric_id})")

            # 3. Create Experiment Entity in Experiments tab
            exp_payload = {
                "feature": feature_id,
                "name": experiment_name,
                "hypothesis": hypothesis,
                "experiment_rollout": {
                    "enabled": True,
                    "rollout_percentage": 100,
                    "feature_state_value": {
                        "type": "string",
                        "value": option_a,
                    },
                    "multivariate_feature_state_values": [
                        {
                            "multivariate_feature_option": opt_id,
                            "percentage_allocation": 50,
                        }
                    ],
                },
            }
            if metric_id:
                exp_payload["metrics"] = [
                    {
                        "metric": metric_id,
                        "expected_direction": "increase",
                    }
                ]

            exp_resp = http_client.post(
                f"https://api.flagsmith.com/api/v1/environments/{ENV_API_KEY}/experiments/",
                headers=headers,
                json=exp_payload,
            )

            if exp_resp.status_code in (200, 201):
                exp_data = exp_resp.json()
                exp_id = exp_data["id"]
                _FLAG_EXP_CACHE[feature_name] = exp_id
                print(f"[Flagsmith Cloud] Created Experiment '{experiment_name}' (ID: {exp_id})")

                # 4. Start the Experiment to transition status from 'created' to 'running'
                start_resp = http_client.post(
                    f"https://api.flagsmith.com/api/v1/environments/{ENV_API_KEY}/experiments/{exp_id}/start/",
                    headers=headers,
                )
                if start_resp.status_code == 200:
                    print(f"[Flagsmith Cloud] Experiment ID {exp_id} is now RUNNING in Flagsmith Cloud!")
                return True
            else:
                print(f"[Flagsmith Cloud] Experiment creation note: {exp_resp.status_code} - {exp_resp.text}")
                return False

    except Exception as e:
        print(f"[Flagsmith Cloud] Error in automated experiment creation: {e}")
        return False


def get_onboarding_variant(
    visitor_id: str,
    partner_slug: str,
    channel: str,
    campaign: Optional[dict] = None,
) -> str:
    """
    Evaluate the Flagsmith experiment flag for an identified visitor.
    Supports both the demo InvoiceFlow app and custom founder campaigns.
    When `enable_events=True`, Flagsmith automatically records the exposure event.
    """
    client = get_flagsmith_client()
    default_a = campaign["option_a_name"] if campaign else DEFAULT_VARIANT
    default_b = campaign["option_b_name"] if campaign else "guided_wizard"

    if client is None:
        # Fallback deterministic pseudo-random 50/50 split if offline
        return default_a if (hash(visitor_id) % 2 == 0) else default_b

    traits = {
        "partner_slug": partner_slug,
        "partner_channel": channel,
    }
    if campaign and campaign.get("slug"):
        traits["campaign_slug"] = campaign["slug"]

    flag_to_check = campaign.get("flag_key") if campaign else DEFAULT_FLAG_KEY
    if not flag_to_check:
        flag_to_check = DEFAULT_FLAG_KEY

    try:
        if hasattr(client, "get_experiment_flag"):
            flag = client.get_experiment_flag(
                feature_name=flag_to_check,
                identifier=visitor_id,
                traits=traits,
            )
            # If the custom flag isn't active, fallback to onboarding_flow
            if (not flag or not flag.enabled) and flag_to_check != DEFAULT_FLAG_KEY:
                flag = client.get_experiment_flag(
                    feature_name=DEFAULT_FLAG_KEY,
                    identifier=visitor_id,
                    traits=traits,
                )
            value = flag.value if flag and flag.enabled else DEFAULT_VARIANT
        else:
            flags = client.get_identity_flags(identifier=visitor_id, traits=traits)
            value = flags.get_feature_value(flag_to_check)
            if not value and flag_to_check != DEFAULT_FLAG_KEY:
                value = flags.get_feature_value(DEFAULT_FLAG_KEY)

        # If Flagsmith's 50/50 engine assigns treatment -> map to Option B
        is_opt_b = str(value).lower() in ("guided_wizard", "variant_b", default_b.lower())
        chosen_variant = default_b if is_opt_b else default_a

        # Reliably track experiment exposure with technical variant key ('control' or 'Variant_1')
        exp_id = (
            flag.experiment.id
            if (flag and hasattr(flag, "experiment") and flag.experiment)
            else get_experiment_id_for_flag(flag_to_check)
        )
        track_exposure(
            feature_name=flag_to_check,
            visitor_id=visitor_id,
            value="Variant_1" if is_opt_b else "control",
            traits=traits,
            experiment_id=exp_id,
        )
        return chosen_variant
    except Exception as exc:
        print(f"[Flagsmith] Error evaluating flag for {visitor_id}: {exc}")
        return default_a


def track_milestone(visitor_id: str, milestone_event: str, flush: bool = True) -> bool:
    """Send any custom milestone conversion event to Flagsmith."""
    client = get_flagsmith_client()
    if client is None:
        return False

    try:
        if hasattr(client, "track_event"):
            # 1. Fire the specific campaign milestone event
            client.track_event(
                event=milestone_event,
                identifier=visitor_id,
            )
            # 2. Flush to Flagsmith immediately if requested
            if flush:
                flush_all_events()
            return True
        return False
    except Exception as exc:
        print(f"[Flagsmith] Error tracking event '{milestone_event}' for {visitor_id}: {exc}")
        return False


def flush_all_events() -> None:
    """Flush all queued events to Flagsmith Cloud in one batch network call."""
    client = get_flagsmith_client()
    if client:
        try:
            if hasattr(client, "_event_processor") and client._event_processor:
                client._event_processor.flush()
            elif hasattr(client, "flush_events"):
                client.flush_events()
        except Exception as e:
            print(f"[Flagsmith] Error flushing events: {e}")


def track_exposure(
    feature_name: str,
    visitor_id: str,
    value: str,
    traits: Optional[dict] = None,
    experiment_id: Optional[int] = None,
) -> bool:
    """Queue an exposure event in Flagsmith SDK batch queue for an enrolled visitor."""
    client = get_flagsmith_client()
    if client and hasattr(client, "track_exposure_event"):
        try:
            metadata = {"experiment_id": experiment_id} if experiment_id else None
            client.track_exposure_event(
                feature_name=feature_name,
                identifier=visitor_id,
                value=value,
                traits=traits or {},
                metadata=metadata,
            )
            return True
        except Exception as exc:
            print(f"[Flagsmith] Error tracking exposure for {visitor_id}: {exc}")
    return False


def track_first_invoice(visitor_id: str) -> bool:
    """Convenience wrapper for the demo InvoiceFlow milestone."""
    return track_milestone(visitor_id, DEFAULT_CONVERSION_EVENT)


def sync_flagsmith_cloud_features() -> list:
    """
    Fetch all Features directly from Flagsmith Cloud API (Project 53934).
    Enables automatic sync: if a user creates a feature in Flagsmith Cloud Web UI,
    it automatically appears in the PartnerSplit dashboard!
    """
    admin_token = os.getenv("FLAGSMITH_ADMIN_TOKEN", "ebf6750ed3434844c6239ba75e076d0001096d6a").strip()
    if not admin_token:
        return []

    headers = {
        "Authorization": f"Token {admin_token}",
        "Content-Type": "application/json",
    }

    try:
        with httpx.Client(timeout=10.0) as http_client:
            resp = http_client.get(
                f"https://api.flagsmith.com/api/v1/projects/{PROJECT_ID}/features/",
                headers=headers,
            )
            if resp.status_code == 200:
                features = resp.json().get("results", [])
                synced = []
                for f in features:
                    fname = f.get("name")
                    if not fname:
                        continue
                    mv = f.get("multivariate_options", [])
                    opt_b = mv[0].get("string_value") if mv else "Variant B"
                    opt_a = f.get("initial_value") or "Variant A"
                    synced.append({
                        "flag_key": fname,
                        "name": fname.replace("_onboarding", "").replace("_", " ").title(),
                        "option_a_name": opt_a,
                        "option_b_name": opt_b,
                    })
                return synced
    except Exception as e:
        print(f"[Flagsmith Cloud Sync] Note: {e}")
    return []


def get_flagsmith_live_experiment_results(
    flag_key: str,
    option_a_name: str = "",
    option_b_name: str = "",
) -> Optional[dict]:
    """
    Fetch live experiment analytics directly from Flagsmith Cloud REST API.
    Returns real Bayesian confidence, lift percentage, and warehouse counts from Flagsmith.
    """
    admin_token = os.getenv("FLAGSMITH_ADMIN_TOKEN", "ebf6750ed3434844c6239ba75e076d0001096d6a").strip()
    if not admin_token:
        return None

    headers = {
        "Authorization": f"Token {admin_token}",
        "Content-Type": "application/json",
    }

    try:
        with httpx.Client(timeout=12.0) as http_client:
            # 1. Fetch experiment matching feature flag
            exp_list_resp = http_client.get(
                f"https://api.flagsmith.com/api/v1/environments/{ENV_API_KEY}/experiments/",
                headers=headers,
            )
            if exp_list_resp.status_code != 200:
                return None

            experiments = exp_list_resp.json().get("results", [])
            target_exp = None
            for exp in experiments:
                feat = exp.get("feature", {})
                if feat.get("name") == flag_key:
                    target_exp = exp
                    break

            if not target_exp:
                return None

            exp_id = target_exp["id"]
            # 2. Fetch official results payload from Flagsmith Cloud
            res_resp = http_client.get(
                f"https://api.flagsmith.com/api/v1/environments/{ENV_API_KEY}/experiments/{exp_id}/results/",
                headers=headers,
            )
            if res_resp.status_code != 200:
                return None

            data = res_resp.json().get("results", {})
            payload = data.get("payload", {})
            metrics = payload.get("metrics", [])

            if not metrics:
                return None

            metric = metrics[0]
            variants_data = metric.get("variants", {})
            inference_data = metric.get("inference", {})

            # Map technical Flagsmith variant keys (e.g. 'Variant_1' or 'control') to human names
            mv_map = {}
            for i, opt in enumerate(target_exp.get("feature", {}).get("multivariate_options", []), 1):
                key = opt.get("key") or f"Variant_{i}"
                sval = opt.get("string_value")
                if sval:
                    mv_map[key] = sval
            init_val = target_exp.get("feature", {}).get("initial_value") or "Control"
            mv_map["control"] = init_val

            # Parse Bayesian Lift and Confidence matching Flagsmith Cloud Web UI:
            lift_val = None
            confidence_val = None
            winning_name = None

            # Prioritize official treatment variant ('Variant_1') exactly as Flagsmith Web UI does
            primary_var = "Variant_1" if "Variant_1" in inference_data else next(iter(inference_data.keys()), None)
            if primary_var and inference_data.get(primary_var):
                inf = inference_data[primary_var]
                if inf and isinstance(inf, dict):
                    if inf.get("lift") is not None:
                        lift_val = round(inf["lift"] * 100, 1)
                    if inf.get("chance_to_win") is not None:
                        confidence_val = round(inf["chance_to_win"] * 100, 1)
                        if confidence_val >= 80.0:
                            winning_name = option_b_name or mv_map.get(primary_var, primary_var)
                        else:
                            winning_name = option_a_name or "Control"
            else:
                for vname, inf in inference_data.items():
                    if inf and isinstance(inf, dict):
                        if inf.get("lift") is not None:
                            lift_val = round(inf["lift"] * 100, 1)
                        if inf.get("chance_to_win") is not None:
                            confidence_val = round(inf["chance_to_win"] * 100, 1)
                            if confidence_val >= 80.0:
                                winning_name = option_b_name or mv_map.get(vname, vname)

            # Mirror exact experiment variants shown in Flagsmith Cloud UI table
            ctrl_stats = variants_data.get("control")
            v1_stats = variants_data.get("Variant_1")
            if ctrl_stats and v1_stats:
                c_n = ctrl_stats.get("n", 0)
                c_sum = int(ctrl_stats.get("sum", 0))
                c_rate = (c_sum / c_n * 100) if c_n > 0 else 0.0
                v1_n = v1_stats.get("n", 0)
                v1_sum = int(v1_stats.get("sum", 0))
                v1_rate = (v1_sum / v1_n * 100) if v1_n > 0 else 0.0

                opt_a_disp = option_a_name or "Control"
                opt_b_disp = option_b_name or "Variant_1"

                variants_summary = {
                    opt_a_disp: {
                        "exposures": c_n,
                        "conversions": c_sum,
                        "rate": round(c_rate, 1),
                    },
                    opt_b_disp: {
                        "exposures": v1_n,
                        "conversions": v1_sum,
                        "rate": round(v1_rate, 1),
                    },
                }
            else:
                variants_summary = {}
                for vname, vstats in variants_data.items():
                    display_name = mv_map.get(vname, vname)
                    n = vstats.get("n", 0)
                    conversions = int(vstats.get("sum", 0))
                    rate = (conversions / n * 100) if n > 0 else 0.0
                    variants_summary[display_name] = {
                        "exposures": n,
                        "conversions": conversions,
                        "rate": round(rate, 1),
                    }

            # If Flagsmith Cloud's native inference is null, fallback to mathematical calculation
            if lift_val is None and option_a_name and option_b_name:
                va = variants_summary.get(option_a_name)
                vb = variants_summary.get(option_b_name)
                if va and vb and va["exposures"] > 0 and vb["exposures"] > 0:
                    ra = va["conversions"] / va["exposures"]
                    rb = vb["conversions"] / vb["exposures"]
                    lift_val = round(((rb - ra) / ra) * 100, 1)
                    winning_name = option_b_name if rb > ra else option_a_name
                    p_pool = (va["conversions"] + vb["conversions"]) / (va["exposures"] + vb["exposures"])
                    se = math.sqrt(p_pool * (1 - p_pool) * (1 / va["exposures"] + 1 / vb["exposures"]))
                    z = (rb - ra) / se if se > 0 else 0
                    conf = (1.0 + math.erf(z / math.sqrt(2.0))) / 2.0 * 100
                    confidence_val = min(99.9, round(conf, 1))

            # Calculate total enrolled in Flagsmith Cloud (matches Users Enrolled card)
            total_enrolled = sum(v.get("n", 0) for v in variants_data.values())
            is_collecting_data = (lift_val is None or confidence_val is None)
            exp_status = target_exp.get("status", "running")

            return {
                "experiment_id": exp_id,
                "experiment_name": target_exp.get("name", "Flagsmith Experiment"),
                "status": exp_status,
                "is_completed": (exp_status == "completed"),
                "ended_at": target_exp.get("ended_at"),
                "as_of": data.get("as_of"),
                "variants": variants_summary,
                "total_enrolled": total_enrolled,
                "lift_percent": lift_val,
                "confidence_percent": confidence_val,
                "winning_variant": winning_name,
                "is_collecting_data": is_collecting_data,
                "is_live_from_api": True,
            }
    except Exception as exc:
        print(f"[Flagsmith Live API Error] {exc}")
        return None



