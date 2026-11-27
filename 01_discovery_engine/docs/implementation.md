# Step-by-Step Implementation Roadmap: AI-Powered Discovery Engine

**Document Version:** 1.0  
**Target Milestone:** Part 1 of 8 (Urban Company PM Case Study)  
**Execution Target:** Local Windows CLI + Public Streamlit Community Cloud  
**Target User:** Non-Coder Product Manager (Evidence-driven, rigorous verification)

---

## 1. Roadmap Overview & Verification Protocol

This document details the step-by-step technical implementation of the Part 1 Discovery Engine. Every phase is broken down into:
1. **Objective & Rationale:** Why this phase exists and what PM guardrail it enforces.
2. **Files Created or Modified:** Explicit paths for scripts, configurations, and data artifacts.
3. **Execution Steps:** Single-command CLI instructions designed for non-coders.
4. **Verification Gate:** Exact check (file size, CSV headers in Excel, terminal outputs) required before moving to the next phase.

```
+-----------------------------------------------------------------------------------------------------+
|                                      IMPLEMENTATION PHASES                                          |
+-----------------------------------------------------------------------------------------------------+
| Phase 1: Environment & Tooling Setup                                                               |
|   ├── .venv, requirements.txt, .env.example, .gitignore, clean directory structure                  |
|                                                                                                     |
| Phase 2: Multi-Source Permitted Public Data Ingestion                                               |
|   ├── Play/App Store reviews, Reddit discussions, YouTube comments, UC Shareholder Reports        |
|                                                                                                     |
| Phase 3: Scope Filtering, Deduplication & Dual-Bias Balancing                                      |
|   ├── Deduplicate, exclude non-India/InstaHelp/redos, enforce complaint-bias caps                   |
|                                                                                                     |
| Phase 4: Two-Stage Groq LLM Triage & Deep Behavioral Extraction                                     |
|   ├── Stage 1: Fast relevance screening (openai/gpt-oss-20b / llama-3.1-8b-instant)                 |
|   └── Stage 2: Deep retention root-cause extraction (openai/gpt-oss-120b / llama-3.3-70b-versatile) |
|                                                                                                     |
| Phase 5: Lightweight Vector Store Indexing (ChromaDB + ONNX)                                        |
|   ├── Local 384-dim ONNX embeddings (Zero PyTorch overhead, under 1GB RAM)                          |
|                                                                                                     |
| Phase 6: Analytical Matrix & 25-Item Golden Set Audit                                               |
|   ├── Opportunity Matrix CSV, hand-labeled ground-truth evaluation, 2-3 documented AI overrides     |
|                                                                                                     |
| Phase 7: Interactive 3-Tab Streamlit Web Application                                                |
|   ├── Tab 1: Live Post Analyzer | Tab 2: Opportunity Matrix | Tab 3: Grounded RAG "Ask Evidence"    |
|                                                                                                     |
| Phase 8: Streamlit Community Cloud Deployment & Public Testing                                      |
|   ├── Streamlit secrets setup, public URL generation, evaluator query validation                    |
+-----------------------------------------------------------------------------------------------------+
```

---

## 2. Phase-by-Phase Execution Plan

### Phase 1: Environment & Project Setup (Current Phase)
* **Goal:** Establish a clean, isolated Python environment, establish strict Git secrecy, and construct the modular directory hierarchy.
* **Files Created:**
  * `requirements.txt` (Repo root — lightweight, no PyTorch or sentence-transformers).
  * `.env.example` (Config template with Groq model identifiers).
  * `.gitignore` (Protects API keys, virtual environment, and ephemeral vector databases).
  * Folder tree under `01_discovery_engine/`.
* **Execution:**
  ```powershell
  python -m venv .venv
  .\.venv\Scripts\Activate.ps1
  pip install --upgrade pip
  pip install -r requirements.txt
  ```
* **Verification Gate:**
  * `python --version` returns Python 3.10+.
  * `.venv` folder is active.
  * Running `python -c "import streamlit, chromadb, groq, pandas; print('Phase 1 dependencies verified!')"` prints success with zero errors.

---

### Phase 2: Multi-Source Permitted Public Data Ingestion
* **Goal:** Collect real, unprompted Indian home-service customer feedback from permitted public sources across diverse categories (Salon, AC, Cleaning, Handyman).
* **Files to Create:**
  * `01_discovery_engine/scripts/01_ingest_app_reviews.py` (Fetches public reviews using `google-play-scraper` and App Store RSS).
  * `01_discovery_engine/scripts/02_ingest_reddit_forums.py` (Ingests public Reddit threads across `r/bangalore`, `r/delhi`, `r/mumbai`, `r/india`).
  * `01_discovery_engine/scripts/03_ingest_investor_reports.py` (Extracts retention/cohort commentary from UC annual reports and earnings calls).
* **Target Data Outputs:**
  * `01_discovery_engine/data/raw/play_store_reviews_raw.csv`
  * `01_discovery_engine/data/raw/app_store_reviews_raw.csv`
  * `01_discovery_engine/data/raw/reddit_discussions_raw.csv`
  * `01_discovery_engine/data/investor_docs/uc_annual_reports_extracts.txt`
* **Verification Gate:**
  * Open each raw `.csv` in Excel or Google Sheets.
  * Verify columns: `source`, `date`, `city`, `category`, `star_rating`, `raw_text`.
  * Ensure at least 400–600 combined multi-source records are collected without scraping private pages.

---

### Phase 3: Scope Filtering, Deduplication & Dual-Bias Balancing
* **Goal:** Enforce project rules by scrubbing invalid data, balancing complaints, and isolating the "silent churn" customer voice.
* **Files to Create:**
  * `01_discovery_engine/scripts/04_dedupe_and_filter.py`
* **Rules Enforced in Script:**
  * Remove exact and near duplicates across sources.
  * Filter out international reviews (Dubai, Singapore, Australia).
  * Exclude InstaHelp quick-housekeeping, warranty redo tickets, and refunded jobs.
  * **Dual-Bias Balancing:** Cap operational delivery rants (late arrival, rude pro) at $\le 25\%$ of total dataset. Oversample 4-star and 5-star reviews to focus on the "Flawless Service" churn paradox.
* **Target Data Outputs:**
  * `01_discovery_engine/data/processed/unified_feedback_cleaned.csv`
* **Verification Gate:**
  * Open `unified_feedback_cleaned.csv` in Excel.
  * Confirm all records belong to Indian cities or national scope.
  * Confirm total row count and review category distributions.

---

### Phase 4: Two-Stage Groq LLM Triage & Deep Behavioral Extraction
* **Goal:** Apply fast triage and deep qualitative AI extraction to identify root-cause behavioral mechanisms behind 90-day repeat decisions.
* **Files to Create:**
  * `01_discovery_engine/scripts/05_groq_triage_and_extract.py`
* **Pipeline Mechanism:**
  * **Stage 1 (Fast Screening):** Uses `GROQ_FAST_MODEL` (`openai/gpt-oss-20b` or `llama-3.1-8b-instant`) to assess repeat-booking relevance and assign high-level category/city tags.
  * **Stage 2 (Deep Extraction):** Uses `GROQ_REASONING_MODEL` (`openai/gpt-oss-120b` or `llama-3.3-70b-versatile`) to extract:
    1. Journey Stage (`PostService_Immediate`, `Dormant_Window`, `Trigger_Renewal`).
    2. Need Type (`Reactive_Breakdown`, `Scheduled_Routine`, `Emergency`).
    3. Off-App Channel (`Local_Technician`, `Society_WhatsApp`, `Maid_Informal`, `Direct_Pro_Leakage`).
    4. Churn Mechanism (`PostService_Dropoff`, `Disintermediation`, `Category_Blindness`, `Price_Mental_Anchor`).
    5. Verbatim Customer Quote.
    6. Customer-Side Opportunity Area (strictly non-discount, non-pricing).
* **Target Data Outputs:**
  * `01_discovery_engine/data/processed/deep_behavioral_extracted.csv`
* **Verification Gate:**
  * Inspect `deep_behavioral_extracted.csv` in Excel.
  * Confirm that verbatim quotes match real snippets from the raw text.
  * Confirm zero references to discounts or pro pay reductions in the opportunity column.

---

### Phase 5: Lightweight Vector Store Indexing (ChromaDB + ONNX)
* **Goal:** Generate dense semantic embeddings and index qualitative chunks into ChromaDB for low-latency retrieval.
* **Files to Create:**
  * `01_discovery_engine/scripts/06_build_vector_store.py`
* **Architecture Rules:**
  * Split qualitative feedback and investor extracts into contextual chunks with rich metadata.
  * Embed using ChromaDB's built-in ONNX runtime (`all-MiniLM-L6-v2`, 384 dimensions).
  * Save semantic chunks to a lightweight CSV for cold-start cloud bootstrapping.
* **Target Data Outputs:**
  * `01_discovery_engine/data/chunks/rag_knowledge_chunks.csv`
  * `01_discovery_engine/data/chroma_db/` (local vector store).
* **Verification Gate:**
  * Run a test semantic query from terminal: `python -c "import chromadb; client = chromadb.PersistentClient(path='01_discovery_engine/data/chroma_db'); print(client.get_collection('uc_feedback').count())"`.
  * Returns indexed count matching chunk rows.

---

### Phase 6: Analytical Matrix & 25-Item Golden Set Audit
* **Goal:** Produce the core analytical deliverables required by the assignment and formally audit AI accuracy against human evaluation.
* **Files to Create:**
  * `01_discovery_engine/scripts/07_evaluate_golden_set.py`
* **Target Artifacts:**
  * `01_discovery_engine/outputs/opportunity_matrix.csv` (Cross-category breakdown of retention friction points).
  * `01_discovery_engine/outputs/golden_set_audit.csv` (25 hand-labeled ground-truth samples vs. AI predictions).
  * `01_discovery_engine/outputs/ai_evidence_log.md` (Formal documentation of sources, data volume, Golden Set accuracy score [target $\ge 80\%$], failure taxonomy, and 2–3 documented AI overrides).
* **Verification Gate:**
  * Open `golden_set_audit.csv` in Excel; verify agreement percentage calculation.
  * Verify `ai_evidence_log.md` details why specific AI classifications were overridden by the PM.

---

### Phase 7: Interactive 3-Tab Streamlit Web Application
* **Goal:** Build the unified interactive web interface for case study mentors and evaluators.
* **Files to Create:**
  * `01_discovery_engine/streamlit_app.py`
* **App Capabilities:**
  * **Auto-Initialization:** `@st.cache_resource` builds ChromaDB from `rag_knowledge_chunks.csv` on cold start in under 15 seconds.
  * **Tab 1: Live Single-Post Analyzer:** Evaluators paste any raw feedback; engine executes live Stage 1 & Stage 2 extraction and constraint validation.
  * **Tab 2: Opportunity Matrix & Leakage Explorer:** Interactive filters (Category, City, Churn Mechanism), friction comparison cards, off-app leakage quotes, and 1-click CSV export.
  * **Tab 3: Grounded RAG "Ask the Evidence":** Natural language query box connecting to ChromaDB top-k and Groq LLM with citations and verbatim quotes.
* **Verification Gate:**
  * Run locally: `streamlit run 01_discovery_engine/streamlit_app.py`.
  * Test all 3 tabs in browser (`http://localhost:8501`).
  * Verify CSV download button functions properly.

---

### Phase 8: Streamlit Community Cloud Deployment
* **Goal:** Deploy the application to a public, permanent URL accessible to recruiters, mentors, and evaluators.
* **Execution:**
  1. Commit all cleaned datasets, chunks, app code, and root `requirements.txt` to GitHub.
  2. Connect repository to Streamlit Community Cloud (`https://share.streamlit.io`).
  3. Configure App Settings:
     * Main file path: `01_discovery_engine/streamlit_app.py`.
     * Add `GROQ_API_KEY`, `GROQ_FAST_MODEL`, and `GROQ_REASONING_MODEL` in Streamlit App Secrets.
  4. Deploy and verify cold boot.
* **Verification Gate:**
  * App boots cleanly on the public Streamlit URL within 60 seconds without memory crashes.
  * Evaluators can run test queries on Tab 1, Tab 2, and Tab 3 without requiring logins or credentials.

---

## 3. Non-Coder Quick Reference Commands

| Task | Command |
| :--- | :--- |
| **Activate Virtual Env (Windows)** | `.\.venv\Scripts\Activate.ps1` |
| **Install / Update Packages** | `pip install -r requirements.txt` |
| **Run Streamlit App Locally** | `streamlit run 01_discovery_engine/streamlit_app.py` |
| **Check Git Status (Ensure Secrets Hidden)** | `git status` |
