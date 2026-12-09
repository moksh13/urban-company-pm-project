import os
import sys
import streamlit as st

# Ensure local sibling imports work cleanly when run from repo root
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from knowledge_base import CATEGORIES
from agent_engine import run_companion_turn, generate_continuity_plan_direct

st.set_page_config(
    page_title="UC HomeCare Companion | AI Post-Service MVP",
    page_icon="🏡",
    layout="wide",
    initial_sidebar_state="collapsed"
)

SCENARIOS = {
    "Scenario A — Family Post-AC Upkeep": (
        "I got my AC serviced on UC 3 weeks ago and it went great. "
        "Nothing else seems urgent—what should I actually keep an eye on over the next 2 months?"
    ),
    "Scenario B — Maid vs. Specialist Check": (
        "My daily maid cleans the bathroom every week, yet glass partitions and taps still look cloudy. "
        "Is it worth booking a deep clean or can my maid fix this?"
    ),
    "Scenario C — Scope & Exemption Clarity": (
        "I only need 1 bathroom deep cleaned and a leaking kitchen tap checked—what is usually included "
        "vs. extra, and what should I keep ready?"
    ),
    "Scenario D — Restraint Test (Minor Chore)": (
        "One cabinet hinge is slightly loose and I just need a bulb changed. Should I book UC?"
    ),
}

BADGE_STYLES = {
    "URGENT_SAFETY_CHECK": ("🔴 Urgent Safety Check — Immediate Action Needed", "error"),
    "SPECIALIST_RECOMMENDED": ("🟢 Specialist Recommended", "success"),
    "UPKEEP_DUE_SOON": ("🟠 Upkeep Window Open", "warning"),
    "MAID_OR_DIY_SUFFICIENT": ("🔵 Maid or DIY Sufficient — No Booking Needed", "info"),
    "WAIT_NOT_DUE_YET": ("🟡 Wait — Not Due Yet (Restraint Enforced)", "warning"),
    "GUARDRAIL_REFUSAL": ("🛡️ Guardrail Enforced — Action Declined", "info"),
    "OUT_OF_SCOPE": ("⛔ Out of Scope", "warning"),
}


def render_result(result):
    trace = result.get("agent_trace", {})
    card = result.get("structured_card")
    verdict = trace.get("nudge_verdict", "INFO")

    # 1. Verdict Badge
    label, level = BADGE_STYLES.get(verdict, (f"ℹ️ {verdict}", "info"))
    if level == "error":
        st.error(f"**Verdict:** {label}")
    elif level == "success":
        st.success(f"**Verdict:** {label}")
    elif level == "warning":
        st.warning(f"**Verdict:** {label}")
    else:
        st.info(f"**Verdict:** {label}")

    # Customer-first Warranty / Re-visit check banner when applicable
    if card and card.get("warranty_check_note"):
        st.warning(f"🛡️ **Warranty Check First:** {card['warranty_check_note']}")

    # 2. Main Conversational Response
    st.markdown(result.get("response_markdown", ""))

    # 3. Structured Tool Card
    if card:
        ctype = card.get("card_type")

        if ctype == "triage":
            c1, c2 = st.columns(2)
            with c1:
                st.markdown("#### ✅ Actionable Steps / DIY Check")
                for s in card.get("recommended_steps", []):
                    st.markdown(f"- {s}")
            with c2:
                st.markdown("#### 🧹 Daily Maid vs. Specialist Boundary")
                st.caption("Handled well by daily househelp / DIY:")
                for m in card.get("maid_can_handle", [])[:2]:
                    st.markdown(f"- {m}")
                st.caption("Requires specialist tools:")
                for sp in card.get("when_specialist_needed", [])[:2]:
                    st.markdown(f"- {sp}")

        elif ctype == "scope":
            c1, c2 = st.columns(2)
            with c1:
                st.markdown("#### ✅ Typically Included")
                for inc in card.get("included_items", []):
                    st.markdown(f"- {inc}")
                st.markdown("#### 📏 Scope-Sizing Tip")
                st.info(card.get("scope_sizing_guidance", ""))
            with c2:
                st.markdown("#### ⚠️ Common Exemptions / Add-Ons")
                for ex in card.get("exemptions_and_addons", []):
                    st.markdown(f"- {ex}")
                st.markdown("#### ⏱️ 5-Minute Pre-Visit Prep Checklist")
                for chk in card.get("pre_visit_5min_checklist", []):
                    st.markdown(f"- [ ] {chk}")

        elif ctype == "continuity_plan":
            milestones = card.get("milestones", [])
            if milestones:
                st.markdown("#### 📅 Upcoming Watchlist (Next 90 Days, Max 2 Reminders)")
                for m in milestones:
                    st.markdown(f"- **{m['window']}:** {m['check_item']}")
            elif card.get("is_on_demand"):
                st.info("ℹ️ **On-demand category** — no routine booking needed until a real issue comes up.")
            else:
                st.info("ℹ️ **Share when your last visit was** (or use **Tab 2** above) to generate exact calendar dates.")

            col_dl, col_pass = st.columns([1, 2])
            with col_dl:
                st.markdown("#### 📆 Calendar Reminders")
                if milestones and card.get("ics_content"):
                    st.download_button(
                        label="⬇️ Download .ics Maintenance Reminders",
                        data=card.get("ics_content", ""),
                        file_name=f"homecare_{card.get('days_elapsed', 0)}d_plan.ics",
                        mime="text/calendar",
                        use_container_width=True
                    )
                else:
                    st.caption("No scheduled reminders generated (on-demand trade).")
            with col_pass:
                st.markdown("#### 🪪 Service & Pro Continuity Passport (Copyable)")
                st.code(card.get("continuity_passport", ""), language="text")

    # 4. Expandable Agent Tool & Restraint Trace
    with st.expander("🔍 Agent Tool & Restraint Trace (Part 7 Audit View)"):
        t1, t2, t3, t4, t5 = st.columns(5)
        t1.metric("Selected Tool", trace.get("selected_tool", "N/A"))
        t2.metric("Notes Class", trace.get("notes_classification", "N/A (Chat)"))
        t3.metric("Nudge Verdict", trace.get("nudge_verdict", "N/A"))
        t4.metric("Restraint Check", "PASSED ✅" if trace.get("restraint_check_passed") else "FLAGGED ⚠️")
        t5.metric("Latency", f"{trace.get('latency_ms', 0)} ms")
        st.caption(f"**Routing Rationale:** {trace.get('routing_rationale')} | **Model:** `{trace.get('model_used')}`")


def main():
    st.title("🏡 UC HomeCare Companion")
    st.caption(
        "AI-Native Post-Service Upkeep, Scope Clarity & Continuity Assistant • "
        "Zero UC account access • Never books or messages pros • No discounts or pricing nudges • "
        "Honest restraint when DIY or househelp is enough"
    )

    with st.sidebar:
        st.header("Guardrails & Scope")
        st.markdown(
            "- **Read-Only Advisory:** Works solely from user inputs & public home-care norms.\n"
            "- **Anti-Over-Nudging:** Explicitly recommends `MAID_OR_DIY_SUFFICIENT` or `WAIT_NOT_DUE_YET` when booking isn't warranted.\n"
            "- **Zero Discounts / Pricing:** Never suggests coupons, promo codes, or paid memberships.\n"
            "- **Zero PII:** Do not enter names, phone numbers, or addresses."
        )

    tab1, tab2 = st.tabs([
        "💬 Tab 1 — AI Companion & Quick Scenarios",
        "📆 Tab 2 — 90-Day Home & Pro Continuity Planner"
    ])

    # ==========================================================================
    # TAB 1: CONVERSATIONAL COMPANION + 1-CLICK QUICK-START SCENARIOS
    # ==========================================================================
    with tab1:
        st.subheader("Quick-Start Real-Task Scenarios (1-Click Presets)")
        cols = st.columns(4)
        if "active_prompt" not in st.session_state:
            st.session_state["active_prompt"] = ""
        if "last_result" not in st.session_state:
            st.session_state["last_result"] = None

        for idx, (label, prompt_text) in enumerate(SCENARIOS.items()):
            if cols[idx].button(label, use_container_width=True):
                st.session_state["active_prompt"] = prompt_text
                with st.spinner("Running HomeCare tool routing & restraint check..."):
                    st.session_state["last_result"] = run_companion_turn(prompt_text)

        st.markdown("---")
        user_input = st.text_area(
            "Or ask your own home-care, scoping, or post-service upkeep question:",
            value=st.session_state["active_prompt"],
            height=90,
            placeholder="e.g., My RO water purifier was installed 3 months ago in Bangalore—what needs attention?"
        )

        if st.button("Ask HomeCare Companion", type="primary"):
            if not user_input.strip():
                st.warning("Please enter a question or click one of the Quick-Start scenarios above.")
            else:
                st.session_state["active_prompt"] = user_input
                with st.spinner("Analyzing scope, durability cycle, and restraint check..."):
                    st.session_state["last_result"] = run_companion_turn(user_input)

        if st.session_state["last_result"]:
            st.markdown("---")
            render_result(st.session_state["last_result"])

    # ==========================================================================
    # TAB 2: 90-DAY HOME & PRO CONTINUITY PLANNER (INTERACTIVE FORM)
    # ==========================================================================
    with tab2:
        st.subheader("90-Day Home & Pro Continuity Planner")
        st.markdown(
            "Enter your last completed core service to generate a non-pushy 30–90 day household watchlist, "
            "downloadable `.ics` calendar reminders, and a reusable **Service & Pro Continuity Passport**."
        )

        with st.form("continuity_form"):
            c1, c2 = st.columns(2)
            last_cat = c1.selectbox("Last Completed Core Category", list(CATEGORIES.keys()))
            days_elapsed = c2.slider("Days Elapsed Since Booking", min_value=1, max_value=180, value=21)

            c3, c4 = st.columns(2)
            household_type = c3.selectbox(
                "Household Profile",
                ["Family_Kids_Elders", "Young_Couple", "Bachelor_Shared", "Tenant_Moving"]
            )
            city_context = c4.selectbox(
                "Water & Climate Context",
                [
                    "Bangalore (Hard Water / Humid Monsoon)",
                    "Delhi NCR (Extreme Summer Dust / Hard Borewell)",
                    "Mumbai (Coastal Humidity / Mold Risk)",
                    "Pune / Hyderabad (Hard Water)",
                    "Other Indian Metro"
                ]
            )

            pro_notes = st.text_input(
                "Optional Job / Appliance Continuity Notes (No PII)",
                placeholder="e.g., 1.5T split AC; prefers morning slot — OR describe any active issue (e.g., 'fridge stopped cooling')"
            )
            submitted = st.form_submit_button("Generate 90-Day Plan & Continuity Passport", type="primary")

        if "tab2_result" not in st.session_state:
            st.session_state["tab2_result"] = None

        if submitted:
            with st.spinner(f"Building personalized plan for Day {int(days_elapsed)} & .ics calendar..."):
                st.session_state["tab2_result"] = generate_continuity_plan_direct(
                    last_cat, int(days_elapsed), household_type, pro_notes, city_context
                )

        if st.session_state["tab2_result"]:
            st.markdown("---")
            render_result(st.session_state["tab2_result"])


if __name__ == "__main__":
    main()
