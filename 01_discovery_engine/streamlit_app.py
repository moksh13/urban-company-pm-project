import os
import re
import pandas as pd
import streamlit as st
import chromadb
from chromadb.utils import embedding_functions
from dotenv import load_dotenv
from groq import Groq
import httpx

load_dotenv()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CHUNKS_PATH = os.path.join(BASE_DIR, "data", "chunks", "rag_knowledge_chunks.csv")
BEHAVIORAL_PATH = os.path.join(BASE_DIR, "data", "processed", "behavioral_signals.csv")
OUTPUTS_DIR = os.path.join(BASE_DIR, "outputs")

MATRIX_PATH = os.path.join(OUTPUTS_DIR, "opportunity_comparison_matrix.csv")
REPEATER_PATH = os.path.join(OUTPUTS_DIR, "repeater_benchmarks.csv")
LEAKAGE_PATH = os.path.join(OUTPUTS_DIR, "off_app_leakage_map.csv")
SEGMENTS_PATH = os.path.join(OUTPUTS_DIR, "segment_cuts.csv")
DISCONFIRM_PATH = os.path.join(OUTPUTS_DIR, "disconfirming_evidence.csv")
GOLDEN_COMPLETED_PATH = os.path.join(OUTPUTS_DIR, "golden_set_25_completed.csv")

RAG_SYSTEM_PROMPT = """You are a Principal Product Manager at Urban Company operating an evidence-grounded AI Discovery Engine.
Your North Star Metric is: "% of customers completing another booking in any category within 90 days of a core-category anchor booking."

STRICT GUARDRAILS (NEVER VIOLATE):
1. GROUNDED EVIDENCE ONLY: Answer strictly using ONLY the provided Retrieved Evidence Chunks. Cite exact source IDs (e.g., `CUST_ios_...` or `INV_...`), platforms, customer cohorts, and exact verbatim quotes from the chunks.
2. CUSTOMER-SIDE ONLY (NO DISCOUNTS / PRICING / PRO PAY): If the user asks about discounts, coupons, promo codes, cashback, loyalty memberships/subscriptions, base price/fee reductions, or technician pay/management fixes, you MUST REFUSE that framing explicitly and pivot strictly to customer-side cognitive/product interventions (e.g., post-service reassurance, maintenance reminders, household lifecycle tracking, contextual cross-category discovery).
3. SCOPE EXCLUSION (INSTAHELP & NON-INDIA): InstaHelp (quick-service housekeeping / daily maid bookings), warranty redos, full refunds, and non-India geographies are strictly EXCLUDED from this study's scope (47 InstaHelp records were explicitly filtered out during triage). If asked about InstaHelp, state clearly that InstaHelp is excluded from scope and do not fabricate InstaHelp insights.
4. ANTI-HALLUCINATION: NEVER invent numbers, percentages, city-level repeat rates, or quarters not explicitly written in the Retrieved Evidence Chunks. If the chunks do not contain the requested metric or city (e.g., Guwahati Q2 2026 repeat rate), state plainly: "The retrieved evidence does not contain this specific data/metric" and summarize only what *is* grounded in the evidence (if relevant)."""


def get_secret(key, default=None):
    try:
        if key in st.secrets:
            return st.secrets[key]
    except Exception:
        pass
    return os.getenv(key, default)


def get_groq_client():
    api_key = get_secret("GROQ_API_KEY")
    if not api_key:
        return None
    return Groq(api_key=api_key, timeout=httpx.Timeout(30.0, connect=10.0))


def build_collection_from_chunks():
    """Builds an in-memory ChromaDB ONNX collection directly from rag_knowledge_chunks.csv."""
    if not os.path.exists(CHUNKS_PATH):
        return None, 0
    df_chunks = pd.read_csv(CHUNKS_PATH)
    client = chromadb.EphemeralClient()
    onnx_ef = embedding_functions.DefaultEmbeddingFunction()
    collection = client.get_or_create_collection(
        name="uc_discovery_evidence",
        embedding_function=onnx_ef,
        metadata={"hnsw:space": "cosine"}
    )
    if collection.count() == 0:
        batch_size = 100
        for start in range(0, len(df_chunks), batch_size):
            batch = df_chunks.iloc[start:start + batch_size]
            ids = batch["chunk_id"].astype(str).tolist()
            docs = batch["chunk_text"].astype(str).tolist()
            metas = []
            for _, r in batch.iterrows():
                metas.append({
                    "chunk_id": str(r.get("chunk_id", "")),
                    "doc_type": str(r.get("doc_type", "")),
                    "platform": str(r.get("platform", "")),
                    "service_category": str(r.get("service_category", "")),
                    "city": str(r.get("city", "")),
                    "customer_cohort": str(r.get("customer_cohort", "")),
                    "churn_mechanism": str(r.get("churn_mechanism", "")),
                    "off_app_alternative": str(r.get("off_app_alternative", "")),
                    "rating": str(r.get("rating", "")),
                    "verbatim_quote": str(r.get("verbatim_quote", ""))[:400],
                    "url": str(r.get("url", ""))
                })
            collection.add(ids=ids, documents=docs, metadatas=metas)
    return collection, collection.count()


@st.cache_resource(show_spinner="Bootstrapping ChromaDB ONNX Vector Store from chunks...")
def load_vector_store():
    return build_collection_from_chunks()


@st.cache_data
def load_csv_safe(path):
    return pd.read_csv(path) if os.path.exists(path) else pd.DataFrame()


def run_rag_query(query_text, collection, client, top_k=6):
    """Executes grounded semantic retrieval + Groq synthesis with fallback and guardrails."""
    results = collection.query(query_texts=[query_text], n_results=top_k)
    docs = results["documents"][0]
    metas = results["metadatas"][0]

    context_lines = []
    for i, (doc, meta) in enumerate(zip(docs, metas), 1):
        cid = meta.get("chunk_id", f"CHUNK_{i}")
        context_lines.append(
            f"[{i}] ID={cid} | Type={meta.get('doc_type')} | Platform={meta.get('platform')} | "
            f"Cohort={meta.get('customer_cohort')} | Category={meta.get('service_category')} | "
            f"City={meta.get('city')} | Verbatim=\"{meta.get('verbatim_quote')}\" | URL={meta.get('url')}\n"
            f"Full Chunk: {doc}"
        )
    context_block = "\n\n".join(context_lines)

    models_to_try = [
        get_secret("GROQ_REASONING_MODEL", "openai/gpt-oss-120b"),
        "qwen/qwen3.8-27b"
    ]

    user_msg = f"Research Question: {query_text}\n\nRetrieved Evidence Chunks:\n{context_block}"
    last_err = None
    for model_id in models_to_try:
        try:
            res = client.chat.completions.create(
                model=model_id,
                messages=[
                    {"role": "system", "content": RAG_SYSTEM_PROMPT},
                    {"role": "user", "content": user_msg}
                ],
                max_tokens=1500,
                temperature=0.1,
                reasoning_effort="low"
            )
            return res.choices[0].message.content.strip(), docs, metas, model_id
        except Exception as e:
            last_err = str(e)
            continue

    raise RuntimeError(f"All Groq models failed. Last error: {last_err}")


def main():
    st.set_page_config(
        page_title="Urban Company | AI Discovery Engine",
        page_icon="🏠",
        layout="wide",
        initial_sidebar_state="expanded"
    )

    collection, vec_count = load_vector_store()
    df_beh = load_csv_safe(BEHAVIORAL_PATH)
    df_mat = load_csv_safe(MATRIX_PATH)
    df_rep = load_csv_safe(REPEATER_PATH)
    df_leak = load_csv_safe(LEAKAGE_PATH)
    df_seg = load_csv_safe(SEGMENTS_PATH)
    df_dis = load_csv_safe(DISCONFIRM_PATH)
    df_gold = load_csv_safe(GOLDEN_COMPLETED_PATH)

    with st.sidebar:
        st.title("🏠 UC Discovery Engine")
        st.caption("Part 1: 90-Day Repeat Behavioral Research")
        st.markdown("---")
        st.markdown("**North Star Metric**")
        st.info("% of customers completing another booking in any category within 90 days of a core-category anchor booking.")
        st.markdown("**Non-Negotiable Guardrails**")
        st.markdown(
            "- ✅ India Core Categories Only\n"
            "- ✅ Customer-Side Solutions Only\n"
            "- ❌ No Discounts / Coupons / Memberships\n"
            "- ❌ No InstaHelp / Warranty Redos"
        )
        st.markdown("---")
        st.metric("Indexed Evidence Chunks", vec_count)
        st.metric("High-Signal Behavioral Rows", len(df_beh))
        st.metric("Golden Set Agreement", "83.2%")

    st.title("Urban Company: AI-Powered Discovery Engine")
    st.markdown(
        "Investigating the **\"Flawless Booking Paradox\"** — why satisfied customers fail to rebook within 90 days — "
        "grounded in **1,452** public customer records and **411** official investor excerpts."
    )

    tab1, tab2, tab3 = st.tabs([
        "💬 Tab 1 — Ask the Discovery Engine",
        "📊 Tab 2 — Opportunity Matrix & Behavioral Insights",
        "🛡️ Tab 3 — Methodology, Bias Caps & Golden Set Audit"
    ])

    # ==========================================================================
    # TAB 1: ASK THE DISCOVERY ENGINE (GROUNDED RAG Q&A)
    # ==========================================================================
    with tab1:
        st.subheader("Grounded RAG Q&A (Customer Voices + Investor Ground Truth)")
        st.markdown("Ask natural language research questions. All answers cite exact source IDs, cohorts, verbatim quotes, and URLs, and strictly enforce customer-side & scope guardrails.")

        sample_prompts = [
            "Custom question...",
            "What separates customers who repeat within 90 days from those who churn even when nothing went wrong?",
            "Why do women who love Urban Company Salon at home still not book deep cleaning or handyman services?",
            "Identify quotes where customers mention saving a technician's personal phone number or using society WhatsApp groups.",
            "What do Urban Company shareholder letters say about repeat customer NTV percentage?"
        ]
        chosen = st.selectbox("Quick Evaluator Queries:", sample_prompts)
        query_input = st.text_input(
            "Enter your research question:",
            value="" if chosen == "Custom question..." else chosen,
            placeholder="e.g., Why do nuclear families defer home deep cleaning until Diwali?"
        )
        top_k = st.slider("Evidence chunks to retrieve (top-k):", min_value=3, max_value=10, value=6)

        if st.button("Ask Discovery Engine", type="primary"):
            client = get_groq_client()
            if not client:
                st.warning(
                    "⚠️ **GROQ_API_KEY not found.** To enable live RAG Q&A, add `GROQ_API_KEY` to `.env` locally "
                    "or in **Streamlit App Settings → Secrets** on Streamlit Community Cloud. Tabs 2 & 3 work without an API key."
                )
            elif not query_input.strip():
                st.warning("Please enter a question first.")
            elif collection is None:
                st.error("Knowledge chunks file not found (`rag_knowledge_chunks.csv`).")
            else:
                with st.spinner("Retrieving semantic chunks and generating grounded response..."):
                    try:
                        answer, docs, metas, used_model = run_rag_query(query_input, collection, client, top_k=top_k)
                        st.markdown(f"### Synthesized PM Answer *(Model: `{used_model}`)*")
                        st.markdown(answer)

                        st.markdown("### Retrieved Ground-Truth Evidence")
                        for i, (doc, meta) in enumerate(zip(docs, metas), 1):
                            header = (
                                f"[{i}] {meta.get('chunk_id')} | {meta.get('platform')} | "
                                f"{meta.get('service_category')} | Cohort: {meta.get('customer_cohort')}"
                            )
                            with st.expander(header):
                                st.markdown(f"**Verbatim Quote:** *\"{meta.get('verbatim_quote')}\"*")
                                st.caption(f"City: {meta.get('city')} | Mechanism: {meta.get('churn_mechanism')} | Off-App Alt: {meta.get('off_app_alternative')}")
                                if meta.get("url"):
                                    st.markdown(f"[View Public Source]({meta.get('url')})")
                    except Exception as e:
                        st.error(f"Error generating RAG answer: {e}")

    # ==========================================================================
    # TAB 2: OPPORTUNITY MATRIX & BEHAVIORAL INSIGHTS
    # ==========================================================================
    with tab2:
        st.subheader("Ranked Opportunity Comparison Matrix (Non-Repeaters Only)")
        if len(df_mat) > 0:
            status_filter = st.multiselect(
                "Filter by Constraint Status:",
                options=df_mat["Constraint_Status"].unique().tolist(),
                default=df_mat["Constraint_Status"].unique().tolist()
            )
            mat_view = df_mat[df_mat["Constraint_Status"].isin(status_filter)]
            st.dataframe(mat_view, use_container_width=True, hide_index=True)

        col_a, col_b = st.columns(2)
        with col_a:
            st.markdown("#### Repeater Benchmarks (`Positive_Repeat_Habit`)")
            if len(df_rep) > 0:
                st.dataframe(df_rep, use_container_width=True, hide_index=True)
        with col_b:
            st.markdown("#### Off-App Leakage Map")
            if len(df_leak) > 0:
                st.dataframe(df_leak, use_container_width=True, hide_index=True)

        st.markdown("#### Segment Cuts (`service_category`, `city`, `household_type`, `first_discovery_channel`, `home_service_mindset`)")
        if len(df_seg) > 0:
            dim_choice = st.selectbox("Select Dimension:", df_seg["dimension"].unique().tolist())
            st.dataframe(df_seg[df_seg["dimension"] == dim_choice], use_container_width=True, hide_index=True)

        st.markdown("#### Disconfirming Evidence Pass (Counter-Examples)")
        if len(df_dis) > 0:
            st.dataframe(df_dis, use_container_width=True, hide_index=True)

        if len(df_beh) > 0:
            st.download_button(
                "⬇️ Download All 164 Behavioral Signals (CSV)",
                data=df_beh.to_csv(index=False).encode("utf-8"),
                file_name="uc_behavioral_signals.csv",
                mime="text/csv"
            )

    # ==========================================================================
    # TAB 3: METHODOLOGY, BIAS CAPS & GOLDEN SET AUDIT
    # ==========================================================================
    with tab3:
        st.subheader("Data Pipeline Funnel & Dual-Bias Mitigation")
        f1, f2, f3, f4 = st.columns(4)
        f1.metric("Raw Ingested Records", "1,452")
        f2.metric("Eligible After Scope Filter", "1,398", "-54 (47 InstaHelp, 4 Dups, 2 Short, 1 Non-India)")
        f3.metric("High-Signal Extracted", "164", "100% Verbatim Quote Match")
        f4.metric("Investor Disclosures", "411", "Q3 FY26 – Q2 FY27")

        st.markdown(
            "**Dual-Bias Caps Verified:** `complaint_forum` capped at **8.5%** ($\le 15\%$ limit) and "
            "`1–2★ app_store` reviews capped at **3.0%** ($\le 25\%$ limit) in the analytical set."
        )

        st.markdown("### 25-Item Golden Set Audit (Overall Agreement: **83.2%**)")
        m1, m2, m3, m4, m5 = st.columns(5)
        m1.metric("nothing_went_wrong", "92.0%", "23/25")
        m2.metric("solvable_customer_side", "92.0%", "23/25")
        m3.metric("churn_mechanism", "84.0%", "21/25")
        m4.metric("off_app_alternative", "84.0%", "21/25")
        m5.metric("customer_cohort", "64.0%", "16/25")

        if len(df_gold) > 0:
            st.dataframe(df_gold, use_container_width=True, hide_index=True)

        st.markdown("### 3 Documented Human-in-the-Loop AI Overrides")
        st.info(
            "1. **Separating `Positive_Repeat_Habit` out of the Opportunity Matrix:** AI initially ranked loyal repeaters #1, #2, and #4 as 'opportunities' due to raw volume. Separated 64 repeaters into `repeater_benchmarks.csv` and rebuilt the matrix strictly on 100 non-repeater barriers.\n"
            "2. **Tightening Stage-1 Triage & Stage-2 Constraint Guardrails:** AI initially scored pure operational defects as relevant and proposed a prohibited 'price-lock' fix for rising salon charges (`gp_3f4bad6d`). Added deterministic Python guardrails and `Quarantined_Constraint_Risk` flagging.\n"
            "3. **Golden Set Cohort Nuance (`ios_14819044482` & `customer_cohort`):** Corrected AI's misclassification of nuanced repeaters vs. `Satisfied_One_Timer_Inertia` where satisfied users gave 4–5★ without forming a multi-category habit."
        )


if __name__ == "__main__":
    main()
