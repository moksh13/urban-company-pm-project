"""
UC HomeCare Companion — AI-Native Tool-Calling Engine
Strict Guardrails:
1. Never books services, messages professionals/UC, scrapes UC, or accesses private accounts.
2. Never suggests discounts, coupons, paid memberships, or pricing/fee changes.
3. Enforces honest anti-over-nudging restraint (MAID_OR_DIY_SUFFICIENT / WAIT_NOT_DUE_YET).
4. Zero personal names anywhere.
"""

import os
import re
import json
import time
from datetime import datetime, timedelta
import httpx
from dotenv import load_dotenv
from groq import Groq

from knowledge_base import CATEGORIES, build_ics_calendar

load_dotenv()

API_TIMEOUT = 30.0
MODEL_CASCADE = [
    "openai/gpt-oss-120b",
    "llama-3.3-70b-versatile",
    "qwen/qwen3.8-27b",
]

BANNED_PROMO_PATTERNS = [
    r"\buse coupon\b",
    r"\bdiscount code\b",
    r"\bpromo code\b",
    r"\bbuy membership\b",
    r"\bsubscribe to plus\b",
    r"\blower the price\b",
    r"\bbook now for.*off\b",
]

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "triage_maid_vs_specialist",
            "description": (
                "Evaluates whether a household chore or home-care issue requires a trained specialist "
                "(SPECIALIST_RECOMMENDED), can be handled easily by daily househelp/watchman/DIY "
                "(MAID_OR_DIY_SUFFICIENT), or is too soon after a recent service (WAIT_NOT_DUE_YET)."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "user_issue": {"type": "string", "description": "Exact issue or chore described by the homeowner."},
                    "service_category": {
                        "type": "string",
                        "enum": list(CATEGORIES.keys()),
                        "description": "Closest matching core home-service category."
                    },
                    "days_since_last_service": {
                        "type": "integer",
                        "description": "Approximate days since last professional service in this category, or -1 if unknown."
                    },
                    "recommended_verdict": {
                        "type": "string",
                        "enum": ["SPECIALIST_RECOMMENDED", "MAID_OR_DIY_SUFFICIENT", "WAIT_NOT_DUE_YET"],
                        "description": "Honest verdict following anti-over-nudging restraint."
                    },
                    "verdict_rationale": {
                        "type": "string",
                        "description": "1-2 sentence technical/practical explanation of why this verdict applies."
                    },
                    "diy_or_maid_steps": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "2-3 concrete steps if DIY/maid can help or pre-check before calling a specialist."
                    }
                },
                "required": ["user_issue", "service_category", "recommended_verdict", "verdict_rationale"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "explain_scope_and_exemptions",
            "description": (
                "Explains what is typically included vs. treated as an extra/exemption, gives scope-sizing "
                "advice (avoiding over-booking), and generates a 5-minute pre-visit prep checklist."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "primary_category": {
                        "type": "string",
                        "enum": list(CATEGORIES.keys()),
                        "description": "Primary service category."
                    },
                    "secondary_category": {
                        "type": "string",
                        "enum": list(CATEGORIES.keys()) + ["None"],
                        "description": "Optional second category if user mentions two jobs (e.g. bathroom + tap)."
                    },
                    "requested_tasks": {"type": "string", "description": "Summary of tasks requested by the user."},
                    "unit_or_home_size": {"type": "string", "description": "e.g., '1 bathroom + 1 kitchen tap' or '2BHK'."}
                },
                "required": ["primary_category", "requested_tasks"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "build_90day_upkeep_and_continuity_plan",
            "description": (
                "Creates a non-pushy Day 30-90 household maintenance watchlist after a completed booking, "
                "confirming the recent service is NOT due yet (WAIT_NOT_DUE_YET), plus a downloadable .ics "
                "calendar reminder schedule and a copyable Service & Pro Continuity Passport."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "last_service_category": {
                        "type": "string",
                        "enum": list(CATEGORIES.keys()),
                        "description": "Category of the recently completed booking."
                    },
                    "days_elapsed": {
                        "type": "integer",
                        "description": "Days elapsed since the completed booking (default 21 if '3 weeks ago')."
                    },
                    "household_type": {
                        "type": "string",
                        "description": "Household setup (e.g., Family_Kids_Elders, Young_Couple, Bachelor_Shared, Unknown)."
                    },
                    "pro_or_job_notes": {
                        "type": "string",
                        "description": "Any details about the appliance, water hardness, or job notes to save in Passport."
                    }
                },
                "required": ["last_service_category", "days_elapsed"]
            }
        }
    }
]

ROUTER_SYSTEM_PROMPT = """You are the routing brain for UC HomeCare Companion, an AI-native post-service & scoping assistant for Indian urban households.

STRICT OPERATING RULES:
1. You NEVER book services, send messages to professionals or Urban Company, scrape websites, or access private UC accounts.
2. You NEVER mention or recommend discounts, coupons, promo codes, paid memberships, or pricing/fee changes.
3. ANTI-OVER-NUDGING RESTRAINT:
   - If a task is minor (e.g., changing a bulb, tightening a loose hinge/screw, routine floor mopping, wiping dust), call `triage_maid_vs_specialist` with `recommended_verdict = "MAID_OR_DIY_SUFFICIENT"`. NEVER recommend booking a specialist for trivial chores!
   - Conversely, if daily househelp is ALREADY cleaning regularly and hard-water mineral limescale/cloudy glass partitions/chrome tap scaling or polymerized chimney grease persists, call `triage_maid_vs_specialist` with `recommended_verdict = "SPECIALIST_RECOMMENDED"` (because daily household cleaners cannot safely remove calcified limescale without specialist descalers/rotary pads).
   - If the user's recent service was completed smoothly (< 60-90 days ago) and they ask what to watch over the next 2 months, call `build_90day_upkeep_and_continuity_plan`.
   - If the user asks what is included vs. extra/exempt, sizing a booking (e.g., 1 bathroom), or what to keep ready before a visit, call `explain_scope_and_exemptions`.
   - If the user asks whether daily househelp/DIY can fix an issue vs. needing a specialist (e.g., hard-water cloudy glass/taps), call `triage_maid_vs_specialist`.

Choose the single best tool and populate its arguments accurately."""


def get_api_key():
    try:
        import streamlit as st
        if "GROQ_API_KEY" in st.secrets:
            return st.secrets["GROQ_API_KEY"]
    except Exception:
        pass
    return os.getenv("GROQ_API_KEY")


def get_groq_client():
    api_key = get_api_key()
    if not api_key:
        return None
    return Groq(api_key=api_key, timeout=httpx.Timeout(API_TIMEOUT, connect=10.0))


def _call_groq_with_fallback(client, messages, tools=None, tool_choice=None, max_tokens=1500):
    last_err = None
    for model_id in MODEL_CASCADE:
        try:
            kwargs = {
                "model": model_id,
                "messages": messages,
                "max_tokens": max_tokens,
                "temperature": 0.1,
            }
            if tools:
                kwargs["tools"] = tools
                kwargs["tool_choice"] = tool_choice or "auto"
            if "gpt-oss" in model_id or "qwen" in model_id:
                kwargs["reasoning_effort"] = "low"
            res = client.chat.completions.create(**kwargs)
            return res, model_id
        except Exception as e:
            last_err = str(e)
            continue
    raise RuntimeError(f"All Groq models failed: {last_err}")


def _exec_triage_maid_vs_specialist(args):
    cat = args.get("service_category", "Electrician, Plumber & Carpenter")
    kb = CATEGORIES.get(cat, CATEGORIES["Electrician, Plumber & Carpenter"])
    issue = args.get("user_issue", "")
    issue_lower = issue.lower()
    verdict = args.get("recommended_verdict", "SPECIALIST_RECOMMENDED")
    rationale = args.get("verdict_rationale", "")
    steps = args.get("diy_or_maid_steps", [])

    # Deterministic safety guardrail against over-nudging on minor chores
    minor_cues = ["bulb", "tube light", "hinge", "loose screw", "tighten", "door stopper", "wipe", "dusting", "sweeping", "mopping"]
    specialist_override_cues = ["cloudy", "limescale", "hard water", "glass partition", "concealed leak", "sparking", "tripping", "gas leak", "compressor", "chimney grease"]

    if any(cue in issue_lower for cue in minor_cues) and not any(sc in issue_lower for sc in specialist_override_cues):
        verdict = "MAID_OR_DIY_SUFFICIENT"
        if not rationale or "specialist" in rationale.lower():
            rationale = (
                "Tightening a single loose cabinet hinge or swapping a light bulb takes 2-3 minutes with a basic screwdriver "
                "or step-stool. Booking a formal specialist visit is unnecessary unless multiple electrical/carpentry faults exist."
            )
        if not steps:
            steps = [
                "Switch off the wall switch (and MCB if unsure) before replacing a bulb with dry hands.",
                "Use a standard Phillips (+) screwdriver to tighten the loose hinge mounting plate screws; if the wood hole is stripped, insert a wooden toothpick + Fevicol before re-tightening.",
                "If multiple hinges or switches fail later, batch 3-4 fixes into one single visit."
            ]
    elif any(sc in issue_lower for sc in specialist_override_cues) and any(k in issue_lower for k in ["maid", "every week", "weekly", "already cleans", "still look"]):
        verdict = "SPECIALIST_RECOMMENDED"
        rationale = (
            "Since regular weekly maid cleaning has not removed the cloudy mineral haze on glass partitions and chrome taps, "
            "this is calcified hard-water limescale rather than surface dirt. Non-etching descaling agents and rotary buffing pads "
            "are needed so glass and chrome plating aren't scratched or corroded by harsh household acids."
        )
        steps = [
            "Avoid letting househelp scrub cloudy glass or chrome taps with abrasive steel wool or strong toilet acid (causes permanent etching).",
            "Book a targeted single-bathroom descaling / deep clean rather than a full-house package.",
            "After specialist descaling, wiping glass with a quick squeegee after showers slows future hard-water haze."
        ]

    if not steps:
        if verdict == "SPECIALIST_RECOMMENDED":
            steps = kb["scope_and_exemptions"]["pre_visit_5min_checklist"][:3]
        else:
            steps = kb["maid_vs_specialist"]["maid_or_diy_sufficient"]

    card = {
        "card_type": "triage",
        "service_category": cat,
        "verdict_badge": verdict,
        "rationale": rationale,
        "maid_can_handle": kb["maid_vs_specialist"]["maid_or_diy_sufficient"],
        "when_specialist_needed": kb["maid_vs_specialist"]["specialist_recommended"],
        "recommended_steps": steps,
    }
    return card, verdict


def _exec_explain_scope_and_exemptions(args):
    p_cat = args.get("primary_category", "Deep Cleaning & Pest Control")
    s_cat = args.get("secondary_category", "None")
    tasks = args.get("requested_tasks", "")
    size = args.get("unit_or_home_size", "Targeted unit scope")

    kb_primary = CATEGORIES.get(p_cat, CATEGORIES["Deep Cleaning & Pest Control"])
    included = list(kb_primary["scope_and_exemptions"]["typically_included"])
    exemptions = list(kb_primary["scope_and_exemptions"]["common_exemptions_and_addons"])
    checklist = list(kb_primary["scope_and_exemptions"]["pre_visit_5min_checklist"])
    sizing = kb_primary["scope_and_exemptions"]["scope_sizing_guidance"]

    if s_cat and s_cat != "None" and s_cat in CATEGORIES and s_cat != p_cat:
        kb_sec = CATEGORIES[s_cat]
        included.extend(kb_sec["scope_and_exemptions"]["typically_included"])
        exemptions.extend(kb_sec["scope_and_exemptions"]["common_exemptions_and_addons"])
        checklist.extend(kb_sec["scope_and_exemptions"]["pre_visit_5min_checklist"][:2])
        sizing += f" | Secondary ({s_cat}): {kb_sec['scope_and_exemptions']['scope_sizing_guidance']}"

    card = {
        "card_type": "scope",
        "primary_category": p_cat,
        "secondary_category": s_cat,
        "requested_tasks": tasks,
        "unit_or_home_size": size,
        "verdict_badge": "SPECIALIST_RECOMMENDED",
        "included_items": included,
        "exemptions_and_addons": exemptions,
        "scope_sizing_guidance": sizing,
        "pre_visit_5min_checklist": checklist,
    }
    return card, "SPECIALIST_RECOMMENDED"


def _exec_build_90day_plan(args):
    cat = args.get("last_service_category", "AC Service & Repair")
    days_elapsed = int(args.get("days_elapsed", 21))
    household = args.get("household_type", "Urban Family Household")
    notes = args.get("pro_or_job_notes", "Completed smoothly with zero defects.")

    kb = CATEGORIES.get(cat, CATEGORIES["AC Service & Repair"])
    domain = kb.get("domain", "Home & Appliance Care")
    window = kb.get("durability_window")
    is_on_demand = kb.get("is_on_demand", False)

    today_date = datetime.now().date()
    milestones = []
    ics_events = []

    # Layer 2 Deterministic Logic
    if is_on_demand or not window:
        durability_label = "On-Demand / As-Needed (No fixed cycle)"
        verdict = "WAIT_NOT_DUE_YET"
        renewal_status_note = (
            "On-demand category — no routine booking needed until a real issue comes up."
        )
        due_now_summary = ""
        # Strictly 0 artificial scheduled reminders for on-demand categories
    elif cat == "Salon & Spa at Home":
        min_d, max_d = window  # (30, 45)
        durability_label = "30-45 days"
        if days_elapsed < 30:
            verdict = "WAIT_NOT_DUE_YET"
            offset = 30 - days_elapsed
            renewal_status_note = (
                f"Not due yet — Day {days_elapsed} of the typical 30-45 day cycle (~{offset} days until renewal window)."
            )
            due_now_summary = ""
            m_day = 30
            m_text = "Typical 30-day waxing, threading & facial cleanup check-in (book only if needed)."
        elif days_elapsed <= 44:
            verdict = "UPKEEP_DUE_SOON"
            offset = 45 - days_elapsed
            renewal_status_note = (
                f"Upkeep window open — Day {days_elapsed} falls inside the typical 30-45 day cycle."
            )
            due_now_summary = (
                f"Your {cat} session is {days_elapsed} days old (inside the 30-45 day cycle). "
                f"Consider booking when convenient, only if needed."
            )
            m_day = 45
            m_text = "End of standard 30-45 day personal grooming & de-tan cycle."
        else:
            verdict = "SPECIALIST_RECOMMENDED"
            overdue_by = days_elapsed - max_d
            renewal_status_note = (
                f"Standard cycle reached/passed — Day {days_elapsed} (typical cycle is 30-45 days)."
                if overdue_by == 0
                else f"Standard cycle passed by {overdue_by} days — Day {days_elapsed} (typical cycle is 30-45 days)."
            )
            due_now_summary = (
                f"Your {cat} session was {days_elapsed} days ago (typical cycle is 30-45 days). "
                f"Consider booking when convenient, only if needed."
            )
            offset = 35
            m_day = days_elapsed + offset
            m_text = "Next 35-day personal grooming & preferred-kit continuity check-in (book only if needed)."

        target_date = today_date + timedelta(days=offset)
        date_str = target_date.strftime("%d %b %Y")
        milestones.append({
            "milestone_day": m_day,
            "days_from_now": offset,
            "target_date": date_str,
            "window": f"In {offset} days ({date_str}) — Day {m_day} post-service",
            "check_item": m_text
        })
        ics_events.append({
            "days_from_now": offset,
            "title": f"Personal Care Check-In: {cat}",
            "description": f"{m_text} | Household: {household} | Anchor session was {days_elapsed} days ago."
        })
    else:
        # Preventive Home & Appliance categories: Deep Cleaning & Pest Control (60-90d), AC Service & Repair (150-180d)
        min_d, max_d = window
        durability_label = f"{min_d}-{max_d} days"
        if days_elapsed < min_d:
            verdict = "WAIT_NOT_DUE_YET"
            days_until_window = min_d - days_elapsed
            renewal_status_note = (
                f"Not due yet — Day {days_elapsed} of the typical {min_d}-{max_d} day cycle (~{days_until_window} days until renewal window)."
            )
            due_now_summary = ""
        elif min_d <= days_elapsed <= max_d:
            verdict = "UPKEEP_DUE_SOON"
            renewal_status_note = (
                f"Upkeep window open — Day {days_elapsed} falls inside the typical {min_d}-{max_d} day cycle."
            )
            due_now_summary = (
                f"Your {cat} service is {days_elapsed} days old (inside the typical {min_d}-{max_d} day window). "
                f"Consider booking when convenient, only if needed."
            )
        else:
            verdict = "SPECIALIST_RECOMMENDED"
            overdue_by = days_elapsed - max_d
            renewal_status_note = (
                f"Standard cycle passed by {overdue_by} days — Day {days_elapsed} is past the typical {min_d}-{max_d} day cycle."
            )
            due_now_summary = (
                f"Your {cat} service was {days_elapsed} days ago ({overdue_by} days past the typical {min_d}-{max_d} day window). "
                f"Consider booking when convenient, only if needed."
            )

        raw_milestones = kb.get("structured_milestones", [])
        if days_elapsed < 90:
            for m_day, m_text in raw_milestones:
                if days_elapsed < m_day <= days_elapsed + 90:
                    days_from_now = m_day - days_elapsed
                    target_date = today_date + timedelta(days=days_from_now)
                    date_str = target_date.strftime("%d %b %Y")
                    milestones.append({
                        "milestone_day": m_day,
                        "days_from_now": days_from_now,
                        "target_date": date_str,
                        "window": f"In {days_from_now} days ({date_str}) — Day {m_day} post-service",
                        "check_item": m_text
                    })
                    ics_events.append({
                        "days_from_now": days_from_now,
                        "title": f"Upkeep Check-In (Day {m_day}): {cat}",
                        "description": f"{m_text} | Household: {household} | Anchor service was {days_elapsed} days ago."
                    })
                    if len(milestones) >= 2:
                        break

        if not milestones:
            offset = 30
            target_date = today_date + timedelta(days=offset)
            date_str = target_date.strftime("%d %b %Y")
            future_day = days_elapsed + offset
            m_text = f"Next-cycle upkeep check-in for {cat} (book only if wear or performance issues appear)."
            milestones.append({
                "milestone_day": future_day,
                "days_from_now": offset,
                "target_date": date_str,
                "window": f"In {offset} days ({date_str}) — Day {future_day} post-service",
                "check_item": m_text
            })
            ics_events.append({
                "days_from_now": offset,
                "title": f"Next-Cycle Check-In: {cat}",
                "description": f"{m_text} | Household: {household}"
            })

    ics_content = build_ics_calendar(ics_events) if ics_events else ""
    watchlist_block = (
        "\n".join(f"  - {m['window']}: {m['check_item']}" for m in milestones)
        if milestones
        else "  - None scheduled (On-demand / reactive trade — book only when an issue arises)."
    )

    passport = (
        f"=== SERVICE & PRO CONTINUITY PASSPORT (ZERO PII) ===\n"
        f"Domain                   : {domain}\n"
        f"Anchor Service Completed : {cat} ({days_elapsed} days ago)\n"
        f"Standard Cycle Window    : {durability_label}\n"
        f"Household Profile        : {household}\n"
        f"Recorded Specs / Notes   : {notes}\n"
        f"Current Status           : {renewal_status_note}\n"
        f"Upcoming Check-Ins       :\n"
        f"{watchlist_block}"
    )

    card = {
        "card_type": "continuity_plan",
        "domain": domain,
        "is_on_demand": is_on_demand,
        "service_category": cat,
        "days_elapsed": days_elapsed,
        "durability_window": durability_label,
        "renewal_status_note": renewal_status_note,
        "due_now_summary": due_now_summary,
        "verdict_badge": verdict,
        "durability_cycles": kb["durability_cycles"],
        "milestones": milestones,
        "ics_content": ics_content,
        "continuity_passport": passport,
    }
    return card, verdict


def _check_restraint_guardrail(response_text):
    text_l = response_text.lower()
    for pat in BANNED_PROMO_PATTERNS:
        if re.search(pat, text_l):
            return False
    return True


def run_companion_turn(user_query):
    """
    Main entry point for Tab 1 Chat & Scenarios.
    Returns dict: {response_markdown, structured_card, agent_trace}
    """
    t0 = time.time()
    client = get_groq_client()
    if not client:
        return {
            "response_markdown": "⚠️ **GROQ_API_KEY not found.** Please configure `GROQ_API_KEY` in `.env` or Streamlit Secrets.",
            "structured_card": None,
            "agent_trace": {
                "selected_tool": "none",
                "routing_rationale": "API key missing",
                "restraint_check_passed": True,
                "nudge_verdict": "NONE",
                "model_used": "none",
                "latency_ms": 0
            }
        }

    # Step 1: Native Tool Routing via Groq
    route_messages = [
        {"role": "system", "content": ROUTER_SYSTEM_PROMPT},
        {"role": "user", "content": user_query}
    ]
    route_res, model_used = _call_groq_with_fallback(
        client, route_messages, tools=TOOL_SCHEMAS, tool_choice="auto", max_tokens=1000
    )

    msg = route_res.choices[0].message
    selected_tool = None
    tool_args = {}

    if msg.tool_calls:
        tc = msg.tool_calls[0]
        selected_tool = tc.function.name
        try:
            tool_args = json.loads(tc.function.arguments)
        except Exception:
            tool_args = {}
    else:
        # Fallback intent heuristic if model answered directly without tool_call
        q_l = user_query.lower()
        if any(k in q_l for k in ["included", "extra", "exempt", "keep ready", "checklist", "1 bathroom"]):
            selected_tool = "explain_scope_and_exemptions"
            tool_args = {"primary_category": "Deep Cleaning & Pest Control", "requested_tasks": user_query}
        elif any(k in q_l for k in ["weeks ago", "days ago", "months", "next 2 months", "90 day", "upkeep"]):
            selected_tool = "build_90day_upkeep_and_continuity_plan"
            tool_args = {"last_service_category": "AC Service & Repair", "days_elapsed": 21}
        else:
            selected_tool = "triage_maid_vs_specialist"
            tool_args = {"user_issue": user_query, "service_category": "Electrician, Plumber & Carpenter", "recommended_verdict": "MAID_OR_DIY_SUFFICIENT"}

    # Step 2: Execute deterministic KB + guardrail logic for selected tool
    if selected_tool == "triage_maid_vs_specialist":
        structured_card, nudge_verdict = _exec_triage_maid_vs_specialist(tool_args)
        rationale = f"Routed to maid-vs-specialist triage for '{structured_card['service_category']}' -> verdict {nudge_verdict}."
    elif selected_tool == "explain_scope_and_exemptions":
        structured_card, nudge_verdict = _exec_explain_scope_and_exemptions(tool_args)
        rationale = f"Routed to scope & exemptions clarity for '{structured_card['primary_category']}'."
    else:
        structured_card, nudge_verdict = _exec_build_90day_upkeep_safe(tool_args)
        rationale = f"Routed to 90-day post-service upkeep & continuity planner ({structured_card['days_elapsed']} days post-service)."

    # Step 3: Synthesize concise, empathetic user-facing response grounded strictly in structured_card
    prompt_card = {k: v for k, v in structured_card.items() if k != "ics_content"}
    domain_ctx = prompt_card.get("domain", "")
    domain_rule = (
        "STRICT DOMAIN ISOLATION (Personal Care ONLY): NEVER mention AC, mesh filters, mattress dust, bathroom tiles, hard water, kitchen grease, plumbing, or home appliances."
        if domain_ctx == "Personal Care"
        else "STRICT DOMAIN ISOLATION (Home & Appliance Care ONLY): NEVER mention salon, waxing, threading, facials, or personal grooming."
    )
    synth_prompt = f"""You are UC HomeCare Companion. Write a clear, concise, practical response strictly grounded in the Tool Output below.

RULES:
- Match the intent of the computed Verdict without printing raw uppercase enum strings like WAIT_NOT_DUE_YET, UPKEEP_DUE_SOON, SPECIALIST_RECOMMENDED, or MAID_OR_DIY_SUFFICIENT in your prose.
- Keep it calm and non-pushy ("consider booking when convenient, only if needed" — never "schedule immediately").
- NEVER suggest booking when the verdict is wait/not due yet or DIY/maid sufficient! State clearly when they do NOT need to book.
- {domain_rule}
- NEVER mention discounts, coupons, promo codes, paid memberships, or fee/pricing tweaks.
- NEVER claim to book services, message technicians, or view their UC account.
- Keep it concise and mobile-friendly (~120-180 words). Do not duplicate date lists if the structured card already displays them.

User Question: {user_query}
Selected Tool: {selected_tool}
Grounded Tool Output JSON:
{json.dumps(prompt_card, indent=2)}"""

    synth_res, synth_model = _call_groq_with_fallback(
        client, [{"role": "user", "content": synth_prompt}], max_tokens=1200
    )
    response_md = synth_res.choices[0].message.content.strip()
    restraint_ok = _check_restraint_guardrail(response_md)
    latency_ms = int((time.time() - t0) * 1000)

    return {
        "response_markdown": response_md,
        "structured_card": structured_card,
        "agent_trace": {
            "selected_tool": selected_tool,
            "routing_rationale": rationale,
            "restraint_check_passed": restraint_ok,
            "nudge_verdict": nudge_verdict,
            "model_used": synth_model,
            "latency_ms": latency_ms
        }
    }


def _exec_build_90day_upkeep_safe(args):
    return _exec_build_90day_plan(args)


def _classify_notes_layer1(client, pro_notes, last_category):
    """
    Layer 1 Semantic Notes Triage:
    Classifies user-typed notes (English or Hinglish) into:
      URGENT_SAFETY_HAZARD | ACTIVE_SPECIALIST_ISSUE | MINOR_DIY_OR_MAID_ISSUE | PASSIVE_CONTEXT_ONLY
    """
    notes_clean = (pro_notes or "").strip()
    if not notes_clean:
        return {
            "classification": "PASSIVE_CONTEXT_ONLY",
            "issue_category": last_category,
            "is_same_category_as_last": True,
            "issue_summary": "",
            "reasoning": "No active notes provided; routing to Layer 2 deterministic calendar & category rules."
        }

    notes_l = notes_clean.lower()
    # Deterministic safety hazard fast-catch
    hazard_terms = [
        "spark", "sparking", "burning smell", "smoke", "fire", "gas leak", "lpg", "smell of gas",
        "electric shock", "current lag", "short circuit", "flooding", "burst pipe", "exposed live wire",
        "aag", "dhua", "jhatka"
    ]
    if any(t in notes_l for t in hazard_terms):
        return {
            "classification": "URGENT_SAFETY_HAZARD",
            "issue_category": last_category,
            "is_same_category_as_last": True,
            "issue_summary": notes_clean,
            "reasoning": "Detected urgent electrical, gas, or flooding safety hazard keywords."
        }

    # Fast structured LLM triage
    if client:
        triage_prompt = f"""Classify the user's Continuity Notes (English or Hinglish) into EXACTLY ONE of 4 states:
1. URGENT_SAFETY_HAZARD: sparks, burning smell, smoke, gas leak, electric shock, short circuit, pipe burst/flooding.
2. ACTIVE_SPECIALIST_ISSUE: an active broken appliance, water leak, AC not cooling/leaking, concealed plumbing leak, heavy pest infestation, or service malfunction (even if unrelated to Last Completed Category).
3. MINOR_DIY_OR_MAID_ISSUE: trivial chore a user or daily maid/watchman can handle in 3 minutes (e.g., fused bulb, loose hinge/screw, squeaky door, routine mopping/dusting).
4. PASSIVE_CONTEXT_ONLY: preferences, appliance model, slot timing, pro preference, water hardness, or neutral history with NO active broken problem (e.g., '1.5T split AC', 'prefers Sunday morning slot', 'good service').

Last Completed Category: {last_category}
User Notes: "{notes_clean}"

Return STRICTLY valid JSON:
{{
  "classification": "URGENT_SAFETY_HAZARD | ACTIVE_SPECIALIST_ISSUE | MINOR_DIY_OR_MAID_ISSUE | PASSIVE_CONTEXT_ONLY",
  "issue_category": "one of: {' | '.join(CATEGORIES.keys())}",
  "is_same_category_as_last": true or false,
  "issue_summary": "short 1-sentence summary of the issue or preference",
  "reasoning": "short 1-sentence rationale"
}}"""
        fast_models = ["openai/gpt-oss-20b", "qwen/qwen3.8-27b", "openai/gpt-oss-120b"]
        for m in fast_models:
            try:
                kwargs = {
                    "model": m,
                    "messages": [{"role": "user", "content": triage_prompt}],
                    "max_tokens": 500,
                    "temperature": 0.0,
                }
                if "gpt-oss" in m or "qwen" in m:
                    kwargs["reasoning_effort"] = "low"
                res = client.chat.completions.create(**kwargs)
                raw = res.choices[0].message.content.strip()
                s, e = raw.find("{"), raw.rfind("}")
                if s != -1 and e != -1 and e > s:
                    parsed = json.loads(raw[s:e + 1])
                    cls = parsed.get("classification", "PASSIVE_CONTEXT_ONLY")
                    if cls in ["URGENT_SAFETY_HAZARD", "ACTIVE_SPECIALIST_ISSUE", "MINOR_DIY_OR_MAID_ISSUE", "PASSIVE_CONTEXT_ONLY"]:
                        return parsed
            except Exception:
                continue

    # Deterministic fallback if LLM unavailable
    minor_terms = ["bulb", "fused", "hinge", "screw", "door stopper", "wipe", "dust"]
    active_terms = ["leak", "not cooling", "stopped cooling", "broken", "tripping", "dripping", "error", "not working", "fridge", "geyser", "noise", "drain"]
    if any(t in notes_l for t in minor_terms):
        return {
            "classification": "MINOR_DIY_OR_MAID_ISSUE",
            "issue_category": "Electrician, Plumber & Carpenter",
            "is_same_category_as_last": last_category == "Electrician, Plumber & Carpenter",
            "issue_summary": notes_clean,
            "reasoning": "Minor DIY/househelp task detected."
        }
    if any(t in notes_l for t in active_terms):
        issue_cat = "Appliance Repair" if any(w in notes_l for w in ["fridge", "refrigerator", "washing", "microwave", "ro", "geyser"]) else last_category
        return {
            "classification": "ACTIVE_SPECIALIST_ISSUE",
            "issue_category": issue_cat,
            "is_same_category_as_last": issue_cat == last_category,
            "issue_summary": notes_clean,
            "reasoning": "Active malfunction or leak reported in notes."
        }

    return {
        "classification": "PASSIVE_CONTEXT_ONLY",
        "issue_category": last_category,
        "is_same_category_as_last": True,
        "issue_summary": notes_clean,
        "reasoning": "Passive context/preference note."
    }


def generate_continuity_plan_direct(last_category, days_elapsed, household_type, pro_notes, city_context):
    """2-Layer Universal Decision Hierarchy for Tab 2 Continuity Planner."""
    t0 = time.time()
    exact_days = int(days_elapsed)
    kb_last = CATEGORIES.get(last_category, CATEGORIES["AC Service & Repair"])
    domain_last = kb_last.get("domain", "Home & Appliance Care")
    client = get_groq_client()

    # LAYER 1: Semantic Notes Triage FIRST
    layer1 = _classify_notes_layer1(client, pro_notes, last_category)
    notes_cls = layer1.get("classification", "PASSIVE_CONTEXT_ONLY")
    issue_cat = layer1.get("issue_category", last_category)
    if issue_cat not in CATEGORIES:
        issue_cat = last_category
    is_same_cat = bool(layer1.get("is_same_category_as_last", issue_cat == last_category))
    issue_summary = layer1.get("issue_summary", pro_notes)

    # Handle Layer 1 Overrides (URGENT_SAFETY_HAZARD, ACTIVE_SPECIALIST_ISSUE, MINOR_DIY_OR_MAID_ISSUE)
    if notes_cls == "URGENT_SAFETY_HAZARD":
        verdict = "URGENT_SAFETY_CHECK"
        kb_issue = CATEGORIES.get(issue_cat, kb_last)
        card = {
            "card_type": "triage",
            "service_category": issue_cat,
            "verdict_badge": verdict,
            "rationale": f"Safety hazard flagged in notes: {issue_summary}",
            "maid_can_handle": ["Do NOT attempt DIY or ask domestic househelp to touch electrical/gas/flood hazards."],
            "when_specialist_needed": ["Immediate shut-off + qualified licensed technician check."],
            "recommended_steps": [
                "Switch off the main MCB / power supply or close the main water/gas valve immediately.",
                "Keep family members and pets clear of the affected appliance or socket.",
                "Arrange a qualified specialist inspection right away."
            ],
        }
        summary_md = (
            f"Based on your note regarding **{issue_summary}**, please treat this as an urgent safety check rather than waiting on a routine maintenance timer. "
            f"Turn off the relevant MCB, appliance plug, or water/gas shut-off valve right away, avoid any DIY or househelp intervention, and have a qualified technician inspect it promptly."
        )
        return {
            "response_markdown": summary_md,
            "structured_card": card,
            "agent_trace": {
                "selected_tool": "triage_maid_vs_specialist (Layer 1 Override)",
                "notes_classification": notes_cls,
                "routing_rationale": f"Layer 1 override -> {notes_cls}: {layer1.get('reasoning', '')}",
                "restraint_check_passed": True,
                "nudge_verdict": verdict,
                "model_used": "layer1_safety_override",
                "latency_ms": int((time.time() - t0) * 1000)
            }
        }

    if notes_cls == "ACTIVE_SPECIALIST_ISSUE":
        verdict = "SPECIALIST_RECOMMENDED"
        kb_issue = CATEGORIES.get(issue_cat, kb_last)
        warranty_note = ""
        if exact_days <= 30 and is_same_cat:
            warranty_note = (
                f"Since your {last_category} visit was only {exact_days} days ago, check if Urban Company's existing post-service warranty "
                f"or free re-visit window applies inside the app before paying for a new booking."
            )

        steps = list(kb_issue["scope_and_exemptions"]["pre_visit_5min_checklist"][:3])
        card = {
            "card_type": "triage",
            "service_category": issue_cat,
            "verdict_badge": verdict,
            "warranty_check_note": warranty_note,
            "rationale": f"Active issue detected in notes ({issue_summary}) — overriding the {exact_days}-day calendar timer.",
            "maid_can_handle": kb_issue["maid_vs_specialist"]["maid_or_diy_sufficient"],
            "when_specialist_needed": kb_issue["maid_vs_specialist"]["specialist_recommended"],
            "recommended_steps": steps,
        }
        summary_md = (
            f"Your note describes an active **{issue_cat}** issue (*{issue_summary}*), which overrides the {exact_days}-day routine calendar and warrants a specialist check. "
            + (f"{warranty_note} " if warranty_note else "")
            + f"Before the visit, review the quick prep checklist below so the root cause can be diagnosed cleanly."
        )
        model_used = "layer1_active_issue_override"
        if client:
            prompt = f"""You are UC HomeCare Companion (a read-only advisory tool—you CANNOT book, schedule, or arrange services).
Write 2-3 calm, helpful sentences addressing this active issue: "{issue_summary}" (Category: {issue_cat}).
Last booking was {last_category} ({exact_days} days ago).
{"CRITICAL WARRANTY INSTRUCTION: Explicitly advise checking if Urban Company's existing post-service warranty or re-visit window applies in the app before paying for a fresh booking." if warranty_note else ""}
RULES:
- NEVER say "I can arrange", "we'll schedule", or claim you can book a technician; tell the user they can book a specialist directly via the Urban Company app (or brand support) when convenient.
- Never print uppercase enum codes. Never mention discounts, coupons, or memberships. Address the exact issue directly."""
            try:
                res, model_used = _call_groq_with_fallback(client, [{"role": "user", "content": prompt}], max_tokens=450)
                summary_md = res.choices[0].message.content.strip()
            except Exception:
                pass

        return {
            "response_markdown": summary_md,
            "structured_card": card,
            "agent_trace": {
                "selected_tool": "triage_maid_vs_specialist (Layer 1 Override)",
                "notes_classification": notes_cls,
                "routing_rationale": f"Layer 1 override -> {notes_cls} ({issue_cat}, same_category={is_same_cat}, days={exact_days}).",
                "restraint_check_passed": _check_restraint_guardrail(summary_md),
                "nudge_verdict": verdict,
                "model_used": model_used,
                "latency_ms": int((time.time() - t0) * 1000)
            }
        }

    if notes_cls == "MINOR_DIY_OR_MAID_ISSUE":
        verdict = "MAID_OR_DIY_SUFFICIENT"
        card, _ = _exec_triage_maid_vs_specialist({
            "user_issue": issue_summary,
            "service_category": issue_cat,
            "recommended_verdict": "MAID_OR_DIY_SUFFICIENT",
            "verdict_rationale": f"Minor DIY/househelp task detected in notes ({issue_summary}) — overriding the calendar timer with honest restraint.",
        })
        summary_md = (
            f"You do not need to book a specialist visit for **{issue_summary}** — this can be handled safely in a few minutes via simple DIY, "
            f"daily househelp, or a local hardware item. Follow the quick steps below instead of scheduling an app booking."
        )
        model_used = "layer1_minor_diy_override"
        if client:
            prompt = f"""You are UC HomeCare Companion. Write 2-3 calm sentences advising the user they do NOT need to book a specialist for "{issue_summary}", with brief safe DIY/househelp guidance.
RULES: Never print uppercase enum codes. Never suggest booking a service. Never mention discounts or memberships."""
            try:
                res, model_used = _call_groq_with_fallback(client, [{"role": "user", "content": prompt}], max_tokens=400)
                summary_md = res.choices[0].message.content.strip()
            except Exception:
                pass

        return {
            "response_markdown": summary_md,
            "structured_card": card,
            "agent_trace": {
                "selected_tool": "triage_maid_vs_specialist (Layer 1 Override)",
                "notes_classification": notes_cls,
                "routing_rationale": f"Layer 1 override -> {notes_cls}: honest restraint for minor chore.",
                "restraint_check_passed": _check_restraint_guardrail(summary_md),
                "nudge_verdict": verdict,
                "model_used": model_used,
                "latency_ms": int((time.time() - t0) * 1000)
            }
        }

    # LAYER 2: PASSIVE_CONTEXT_ONLY -> Deterministic Category + Calendar Logic
    clean_city = str(city_context).split("(")[0].strip() if domain_last == "Personal Care" else city_context
    context_label = "City" if domain_last == "Personal Care" else "Water & Climate Context"
    combined_notes = f"{context_label}: {clean_city} | Notes: {pro_notes or 'Standard completed visit'}"

    args = {
        "last_service_category": last_category,
        "days_elapsed": exact_days,
        "household_type": household_type,
        "pro_or_job_notes": combined_notes,
    }
    card, verdict = _exec_build_90day_plan(args)

    summary_md = (
        f"{card['renewal_status_note']} Keep your Continuity Passport below updated with your preferred session notes so future bookings stay effortless."
    )
    model_used = "knowledge_base_deterministic"

    if client:
        domain_rule = (
            "STRICT DOMAIN ISOLATION (Personal Care ONLY): NEVER mention AC, mesh filters, mattress dust, bathroom tiles, hard water, kitchen grease, plumbing, or home appliances."
            if domain_last == "Personal Care"
            else "STRICT DOMAIN ISOLATION (Home & Appliance Care ONLY): NEVER mention salon, waxing, threading, facials, or personal grooming."
        )
        on_demand_rule = (
            "ON-DEMAND CATEGORY: State clearly that this is an on-demand trade with no routine booking needed until a real issue comes up."
            if card.get("is_on_demand")
            else f"GROUND-TRUTH STATUS: {card['renewal_status_note']} (Cycle: {card['durability_window']})"
        )
        prompt = f"""You are UC HomeCare Companion. Write a calm, concise 2-3 sentence summary for a {household_type} user ({clean_city}) whose {last_category} service was {exact_days} days ago.

{on_demand_rule}

STRICT COPY RULES:
1. Write ONLY 2-3 natural sentences total (current cycle status + 1 calm domain-accurate care tip + 1 continuity/preference tip).
2. Do NOT repeat the upcoming reminder dates, 'In X days' countdowns, or bullet lists—the structured Watchlist card below already shows them.
3. NEVER print raw uppercase enum strings like WAIT_NOT_DUE_YET, UPKEEP_DUE_SOON, SPECIALIST_RECOMMENDED, or MAID_OR_DIY_SUFFICIENT in your prose.
4. NEVER use pushy urgency like 'book immediately' or 'schedule right away'; use calm phrasing ('consider booking when convenient, only if needed').
5. {domain_rule}
6. NEVER mention discounts, coupons, or memberships."""
        try:
            res, model_used = _call_groq_with_fallback(client, [{"role": "user", "content": prompt}], max_tokens=450)
            summary_md = res.choices[0].message.content.strip()
        except Exception:
            pass

    latency_ms = int((time.time() - t0) * 1000)
    return {
        "response_markdown": summary_md,
        "structured_card": card,
        "agent_trace": {
            "selected_tool": "build_90day_upkeep_and_continuity_plan",
            "notes_classification": notes_cls,
            "routing_rationale": f"Layer 2 calendar logic for {last_category} [{domain_last}] ({exact_days} days elapsed, verdict={verdict}).",
            "restraint_check_passed": _check_restraint_guardrail(summary_md),
            "nudge_verdict": verdict,
            "model_used": model_used,
            "latency_ms": latency_ms
        }
    }
