# Technical Architecture: AI-Powered Discovery Engine

**Document Version:** 1.0  
**Target Milestone:** Part 1 of 8 (Urban Company PM Case Study)  
**Execution Target:** Local Windows CLI + Public Streamlit Community Cloud Deployment  
**Audience:** Case Study Evaluators, Mentors, and Non-Coder PM Operator

---

## 1. Architectural Overview & System Purpose

The **AI-Powered Discovery Engine** bridges the gap between massive, messy public feedback and high-conviction product strategy. It ingests thousands of unprompted customer voices across Indian home-service ecosystems, eliminates complaint/operational noise, extracts root-cause behavioral mechanisms behind 90-day retention/churn, and serves both structured analytical matrices and grounded conversational retrieval (RAG) through a single, responsive Streamlit web application.

```
+---------------------------------------------------------------------------------------------------+
|                                     DISCOVERY ENGINE ECOSYSTEM                                    |
+---------------------------------------------------------------------------------------------------+
|                                                                                                   |
|   [ OFFLINE DISCOVERY PIPELINE ]                                                                  |
|   Multi-Source Public Ingestion (App Stores, Reddit, Complaint Forums, YouTube, UC Reports)       |
|                                |                                                                  |
|                                v                                                                  |
|   Deduplication, Scope Filtering & Dual-Bias Balancing                                            |
|                                |                                                                  |
|                                v                                                                  |
|   Two-Stage LLM Intelligence (Groq Llama 3.3 70B: Fast Triage -> Deep Behavioral Extraction)      |
|                                |                                                                  |
|                                v                                                                  |
|   Lightweight Vector Indexing (ChromaDB + Built-in ONNX all-MiniLM-L6-v2: Zero PyTorch)           |
|                                |                                                                  |
|                                v                                                                  |
|   Analytical Syntheses & Audit Artefacts (Clean CSVs, 25-Item Golden Set, AI Overrides)           |
|                                |                                                                  |
|                                +--------------------------+                                       |
|                                                           | (Committed Processed CSVs / Artifacts)|
|                                                           v                                       |
|   [ LIVE TESTABLE WEB APPLICATION (Streamlit Community Cloud) ]                                   |
|   Auto-builds ChromaDB in memory via @st.cache_resource on initial boot                           |
|   +---------------------------------+---------------------------------+-----------------------+   |
|   | Tab 1: Live Post Analyzer       | Tab 2: Opportunity Matrix       | Tab 3: Grounded RAG   |   |
|   | (Pasted Text -> Stage 1 & 2)    | (Faceted Explorer & Leakage)    | ("Ask the Evidence")  |   |
|   +---------------------------------+---------------------------------+-----------------------+   |
+---------------------------------------------------------------------------------------------------+
```

---

## 2. Connected Data Flows

The system operates across two tightly connected environments: an **Offline Discovery Pipeline** that cleans, classifies, and indexes data, and a **Live Testable Streamlit App** that allows evaluators to interact with the intelligence in real time.

```
                              DATA FLOW RELATIONSHIP
                              
  [Public Web Sources]
           |
           v
  +-------------------------------------------------------------+
  |               OFFLINE DISCOVERY PIPELINE                    |
  |  1. Ingestion -> 2. Dedupe & Exclusions -> 3. Stage 1 Groq  |
  |  -> 4. Stage 2 Groq -> 5. ONNX ChromaDB -> 6. Matrix & CSVs |
  +-------------------------------------------------------------+
                                |
                                | (Outputs: data/processed/*.csv)
                                v
  +-------------------------------------------------------------+
  |              LIVE STREAMLIT COMMUNITY CLOUD APP             |
  |  On First Cloud Boot: @st.cache_resource builds ChromaDB    |
  |  from committed cleaned CSVs (No build-command needed)      |
  |                                                             |
  |   Tab 1: Live Single-Post Analyzer                          |
  |   Tab 2: Interactive Opportunity Matrix & Leakage Explorer  |
  |   Tab 3: Grounded RAG "Ask the Evidence" (Top-k + Groq)     |
  +-------------------------------------------------------------+
```

---

### 2.1 Offline Discovery Pipeline

The offline pipeline processes raw data in sequential, deterministic stages. Every intermediate and final dataset is saved as an Excel/Google Sheets-readable CSV with human-readable logging.

```
+---------------------------------------------------------------------------------------------+
|                                OFFLINE PIPELINE SEQUENCE                                    |
+---------------------------------------------------------------------------------------------+

 1. MULTI-SOURCE INGESTION
    - Google Play Store & Apple App Store (Public India reviews)
    - Consumer Complaint Forums (ConsumerComplaints.in, Trustpilot India)
    - Reddit Communities (r/bangalore, r/delhi, r/mumbai, r/india, r/hyderabad, r/pune)
    - YouTube Public Comments (Home cleaning, AC servicing, appliance repairs)
    - Urban Company Public Shareholder Letters, Annual Reports & Investor Transcripts
    |
    v
 2. DEDUPLICATION & SCOPE EXCLUSIONS
    - Drop duplicate texts, promotional spam, bot submissions, and blank entries.
    - Exclude non-India locations (UAE, Singapore, Australia).
    - Exclude quick-service housekeeping (InstaHelp) and clear warranty/redo claims.
    |
    v
 3. STAGE-1 FAST TRIAGE (Groq API: Llama-3.3-70b-versatile)
    - Rapid screening of relevance to the 90-day repeat booking problem.
    - Sieve out trivial UI complaints or superficial ratings with no substance.
    - Classify category (Salon, AC/Appliance, Cleaning, Handyman) and city.
    - Tag high-level sentiment and whether an operational delivery failure occurred.
    |
    v
 4. STAGE-2 DEEP BEHAVIORAL EXTRACTION (Groq API: Llama-3.3-70b-versatile)
    - Deep qualitative analysis of retained records:
      * Trigger mechanism: Reactive breakdown vs. Scheduled maintenance vs. Social/Festival.
      * Post-service mental model: Reassurance, anxiety, confusion, indifference.
      * Alternative channel used: Local technician, building WhatsApp, maid, offline direct.
      * Disintermediation risk: Pro offered direct contact, cash discount offline.
      * Cross-category blindness: Unaware UC does other services.
      * Customer verbatim quote extraction: Exact phrases describing repeat/churn friction.
      * Customer-Side constraint check: Confirm driver is non-pricing and non-discount.
    |
    v
 5. EMBEDDINGS & VECTOR DATABASE (ChromaDB + ONNX all-MiniLM-L6-v2)
    - Generate 384-dimensional dense vector embeddings locally using ONNX runtime.
    - Zero external embedding API cost; zero PyTorch overhead.
    - Store records with rich metadata filters (category, city, journey stage, churn driver).
    |
    v
 6. BIAS-CAPPED CLUSTERING, SEGMENT CUTS & OPPORTUNITY MATRIX
    - Apply complaint-damping weights (cap operational rants at max 25% of total volume).
    - Aggregate opportunity clusters across service categories and household archetypes.
    - Generate structured summaries for Part 2 Metric Tree decomposition.
    |
    v
 7. 25-ITEM GOLDEN SET AUDIT & AI EVIDENCE LOG
    - Compare engine predictions against 25 manually audited ground-truth entries.
    - Track precision, recall, and categorical agreement score (Target >= 80%).
    - Document 2-3 explicit PM human-in-the-loop overrides with strategic rationales.
```

---

### 2.2 Live Testable App (Streamlit Community Cloud)

Streamlit Community Cloud does not offer custom post-install shell build hooks or background worker queues. The application is designed to be **completely self-initializing, lightweight, and stateless**.

```
+---------------------------------------------------------------------------------------------+
|                            STREAMLIT COMMUNITY CLOUD ARCHITECTURE                           |
+---------------------------------------------------------------------------------------------+

 1. COLD-START AUTO-INITIALIZATION (@st.cache_resource)
    - Checks if in-memory/ephemeral ChromaDB index exists.
    - If absent, reads pre-processed CSVs committed in `data/processed/` and `data/chunks/`.
    - Automatically builds the vector index using local ONNX `all-MiniLM-L6-v2` (384-dim).
    - Initialization completes within 10–15 seconds on free-tier 1GB RAM without memory leaks.
    |
    +-----------------------------------------------------------------------------------------+
    |
    +---> TAB 1: LIVE SINGLE-POST ANALYZER
    |     - Purpose: Lets mentors paste any raw review, tweet, or Reddit comment.
    |     - Pipeline Execution: Runs live Stage-1 Triage -> Stage-2 Deep Extraction.
    |     - Verbatim Quote Check: Extracts and highlights exact behavioral phrases.
    |     - Project Constraint Validation: Flags if solution relies on discounts/pricing.
    |     - Output: Clean UI card displaying Category, Churn Mechanism, and Opportunity Area.
    |
    +---> TAB 2: INTERACTIVE OPPORTUNITY MATRIX & LEAKAGE EXPLORER
    |     - Purpose: Macro-level portfolio intelligence across categories and geographies.
    |     - Faceted Filters: Category, City, Journey Stage, Churn Mechanism.
    |     - Opportunity Comparison Grid: Heatmap of friction points (e.g., Post-service drop-off vs.
    |       Disintermediation vs. Category Blindness).
    |     - Off-App Leakage Explorer: Direct quotes detailing WhatsApp groups, personal pro numbers,
    |       and local technician trade-offs.
    |     - Export: One-click "Download Filtered Dataset as CSV" for Excel/Google Sheets.
    |
    +---> TAB 3: GROUNDED RAG ("ASK THE EVIDENCE")
          - Purpose: Natural language question-answering strictly grounded in public data.
          - Step 1: Evaluator submits natural language query (e.g., "Why do AC customers avoid cleaning?").
          - Step 2: Query embedded via local ONNX `all-MiniLM-L6-v2`.
          - Step 3: Top-k (k=5 to 8) semantically relevant text chunks retrieved from ChromaDB.
          - Step 4: Guardrailed prompt sent to Groq LLM (enforcing customer-side constraints & zero PII).
          - Step 5: Plain-English answer rendered with collapsible "View Sources & Quotes" expander.
```

---

## 3. Technology Stack & Design Decisions

Every technology chosen balances **zero financial cost, lightning-fast execution, and seamless deployment on free-tier cloud environments**:

| Layer | Component | Technical Justification | Non-Coder / Deployment Benefit |
| :--- | :--- | :--- | :--- |
| **Language** | Python 3.10+ | Standard data science & PM scripting ecosystem. | Compatible with modern packages on Windows & Linux. |
| **LLM Inference** | **Groq Cloud API** (`llama-3.3-70b-versatile`) | Ultra-fast token generation (~250-300 tokens/sec) on LPUs with a generous free tier. | Near-instant responses for live app evaluators; no waiting 30s per query. |
| **API Key Security** | `python-dotenv` & `st.secrets` | Local `.env` file (git-ignored); Streamlit Secrets dashboard in production. | Zero risk of leaking credentials to public GitHub repositories. |
| **Vector DB** | **ChromaDB** (`chromadb`) | Lightweight, embedded vector store running entirely in-process. | No Docker, external server, or paid cloud DB needed. |
| **Embeddings** | **ONNX `all-MiniLM-L6-v2`** (Chroma default) | 384-dimensional dense vectors running on lightweight CPU-optimized ONNX runtime. | **Eliminates PyTorch and `sentence-transformers`** (saves 1.5GB+ disk and avoids Streamlit Cloud RAM crash). |
| **Web Frontend** | **Streamlit** (`streamlit>=1.35.0`) | Declarative, pure Python web UI framework. | Interactive tabs, filters, and downloads without writing HTML/JS/CSS. |
| **Data Format** | UTF-8 Clean CSV (`pandas`) | Universal tabular storage for all raw, intermediate, and processed datasets. | Directly openable in Microsoft Excel and Google Sheets by non-coders. |

---

## 4. Repository & Folder Structure

Inside the repository, all Part 1 assets reside within `01_discovery_engine/` to keep subsequent parts (Part 2 Metric Decomposition, Part 3 User Research, Part 5 MVP) completely modular:

```
urban-company-pm-project/
│
├── PROJECT_RULES.md                         <-- Global non-negotiable project guardrails
├── ProblemStatement.txt                     <-- Original assignment brief
├── README.md                                <-- High-level repo overview & quickstart
│
└── 01_discovery_engine/
    │
    ├── docs/
    │   ├── PRD.md                           <-- Product Requirements Document
    │   └── architecture.md                  <-- This technical architecture document
    │
    ├── scripts/
    │   ├── 01_ingest_app_reviews.py         <-- Fetches & formats Play/App Store reviews
    │   ├── 02_ingest_reddit_forums.py       <-- Ingests Reddit & public forum discussions
    │   ├── 03_ingest_investor_reports.py    <-- Chunks & formats UC shareholder letters
    │   ├── 04_dedupe_and_filter.py          <-- Enforces scope rules & removes duplicates
    │   ├── 05_groq_triage_and_extract.py    <-- Stage 1 Triage & Stage 2 Deep Extraction
    │   ├── 06_build_vector_store.py         <-- Generates ONNX embeddings into ChromaDB
    │   └── 07_evaluate_golden_set.py        <-- Audits 25-item Golden Set & logs overrides
    │
    ├── data/
    │   ├── raw/                             <-- Raw ingested dumps from public sources
    │   │   ├── play_store_reviews_raw.csv
    │   │   ├── app_store_reviews_raw.csv
    │   │   ├── reddit_discussions_raw.csv
    │   │   ├── complaint_forums_raw.csv
    │   │   └── youtube_comments_raw.csv
    │   │
    │   ├── investor_docs/                   <-- Public shareholder letters & PDF/TXT extracts
    │   │   └── uc_annual_reports_extracts.txt
    │   │
    │   ├── processed/                       <-- Deduplicated, filtered, and LLM-enriched CSVs
    │   │   ├── unified_feedback_cleaned.csv
    │   │   └── deep_behavioral_extracted.csv
    │   │
    │   ├── chunks/                          <-- Granular semantic chunks for RAG indexing
    │   │   └── rag_knowledge_chunks.csv
    │   │
    │   └── chroma_db/                       <-- Local ChromaDB store (rebuilt in cloud if needed)
    │
    ├── outputs/
    │   ├── opportunity_matrix.csv           <-- Aggregated cross-category retention matrix
    │   ├── golden_set_audit.csv             <-- 25 ground-truth items vs. AI predictions
    │   └── ai_evidence_log.md               <-- Formal evidence log & 2-3 documented overrides
    │
    ├── streamlit_app.py                     <-- Main 3-Tab interactive web application
    └── requirements.txt                     <-- Minimal dependencies for Streamlit Cloud
```

---

## 5. Data Schemas & Pipeline Contract

To guarantee that every step is auditable and viewable in Excel, all pipeline scripts adhere to strict tabular column contracts:

### 5.1 Cleaned Data Schema (`unified_feedback_cleaned.csv`)
* `feedback_id`: Unique identifier (e.g., `REV_GP_0142`, `RED_BLR_0089`).
* `source`: `PlayStore` | `AppStore` | `Reddit` | `ComplaintForum` | `YouTube` | `InvestorDoc`.
* `source_url`: Permitted public URL or discussion thread identifier.
* `date`: ISO timestamp or publication year/month.
* `city`: Detected Indian city (`Bangalore`, `Delhi-NCR`, `Mumbai`, `Hyderabad`, `Pune`, `Tier-2`, `Unknown`).
* `service_category`: `Salon`, `AC_Appliance`, `Cleaning`, `Handyman_Plumbing`, `General`.
* `star_rating`: Numeric (1–5) or `N/A` for forum posts.
* `raw_text`: Verbatim customer text snippet.

### 5.2 Deep Behavioral Extracted Schema (`deep_behavioral_extracted.csv`)
* `feedback_id`: Foreign key matching cleaned feedback record.
* `stage1_is_relevant`: Boolean (`True`/`False`) for 90-day repeat relevance.
* `is_operational_failure`: Boolean (`True`/`False`) identifying delivery rants.
* `journey_stage`: `PostService_Immediate` (Days 1–15) | `Dormant_Window` (Days 16–60) | `Trigger_Renewal` (Days 61–90+).
* `perceived_need_type`: `Reactive_Breakdown` | `Scheduled_Routine` | `Social_Aesthetic` | `Emergency`.
* `off_app_channel`: `Local_Technician` | `Society_WhatsApp` | `Maid_Informal` | `Direct_Pro_Leakage` | `None`.
* `churn_root_mechanism`: `PostService_Dropoff` | `Disintermediation` | `Category_Blindness` | `Effort_Friction` | `Price_Mental_Anchor`.
* `customer_verbatim_quote`: Exact unedited sentence encapsulating their decision.
* `customer_side_opportunity`: Plain-English opportunity space adhering to project rules.

---

## 6. Cold-Start Cloud Ingestion Mechanics

Streamlit Community Cloud terminates and recreates container instances during deployments and updates. It does not provide persistent local disk writes across re-boots.

### The Problem
If a vector database is not committed to Git (e.g., due to file size or binary locks), a fresh cloud deployment will start empty, causing Tab 3 (Grounded RAG) to fail.

### The Solution: `@st.cache_resource` Bootstrapping
1. The cleaned text chunks (`data/chunks/rag_knowledge_chunks.csv`) are committed directly to Git (under 10 MB total).
2. `streamlit_app.py` implements a cached bootstrap function:
```python
# Conceptual architecture pattern (not implementation code)
@st.cache_resource(show_spinner="Initializing Discovery Vector Store...")
def load_or_build_vector_store():
    # 1. Initialize in-memory / local Chroma client
    # 2. Check if collection is populated
    # 3. If empty, read 'data/chunks/rag_knowledge_chunks.csv'
    # 4. Ingest and embed rows using ONNX all-MiniLM-L6-v2 in batches
    # 5. Return vector store instance
```
3. **Outcome:**
   * Eliminates the need for any build-step or external database.
   * Runs in **< 15 seconds** on cloud boot.
   * Stays safely within Streamlit Cloud’s 1.0 GB RAM constraint.
   * Remains completely free of charge.

---

## 7. Compliance & Constraint Verification

| Constraint | Architectural Defense |
| :--- | :--- |
| **No Logged-In Scraping** | Pipeline scripts only fetch public review feeds, open Reddit API/RSS, and public investor docs. Zero private endpoints. |
| **Customer-Side Interventions Only** | Stage-2 LLM system prompt and Streamlit Tab 1 analyzer programmatically reject discount/coupon/pricing hypotheses. |
| **Flawless Booking Paradox** | The extraction pipeline filters out operational delivery rants, intentionally oversampling 4-star and 5-star churners. |
| **Zero PII Exposure** | Raw text ingestion scrubs phone numbers, names, and emails before saving to CSV. |
| **Non-Coder Usability** | Every script has single-command CLI execution, writes directly to CSV, and outputs plain-English progress logs. |
| **Zero Cost & Fast Cloud Boot** | Relies solely on Groq free-tier Llama 3.3, local CPU ONNX embeddings, and free Streamlit Community Cloud. |
