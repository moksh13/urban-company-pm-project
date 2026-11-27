# Product Requirements Document (PRD): AI-Powered Discovery Engine

**Document Version:** 1.0  
**Project:** Urban Company Retention Strategy (Part 1 of 8)  
**Target Delivery:** Streamlit Community Cloud Web Application + Evidence Log  
**Operating Persona:** Consumer Growth PM (Non-coder, evidence-driven)

---

## 1. Product Goal & Strategic Context

### 1.1 High-Level Goal
Build and deploy an **AI-Powered Discovery Engine** that systematically analyzes public user feedback, uncovers the underlying drivers of 90-day repeat booking behavior on Urban Company (India), and provides case study evaluators and mentors with an interactive, auditable web application to test hypotheses in real time.

### 1.2 Core Business Metric & Focus
* **Metric:** `% of customers completing another booking in any category within 90 days of a core-category anchor booking.`
* **Core Strategic Nuance:** Urban Company generates ~84% of Net Transaction Value from repeat users. However, public feedback is inherently skewed. The Discovery Engine must not merely summarize negative reviews or run generic sentiment analysis. It must identify, quantify, and compare high-leverage **opportunity areas** that drive repeat bookings strictly from the **customer side**—without relying on discounts, coupons, memberships, pricing adjustments, or professional management interventions.
* **The "Flawless Service" Paradox:** The engine must specifically uncover why satisfied customers who encountered zero service defects fail to book again within 90 days.

---

## 2. Target Users & Evaluator Personas

1. **Case Study Mentors & Evaluators:**
   * *Needs:* Wants to stress-test the PM candidate's analytical depth by querying the live Streamlit URL with exploratory questions (e.g., *"Why do AC service customers avoid booking deep cleaning?"* or *"Show me what customers do when an appliance breaks 2 months after an Urban Company visit"*).
   * *Expectation:* Immediate, cited, well-categorized evidence with transparent AI logs, confidence scores, and raw quote drill-downs.
2. **The Product Manager (Candidate):**
   * *Needs:* An interactive intelligence workbench to synthesize thousands of messy qualitative comments across India into structured opportunity spaces that inform Part 2 (Metric Tree Decomposition) and Part 3 (Primary User Research Script).
   * *Expectation:* CSV export capability to inspect data in Excel/Google Sheets, plain-English logs, and rigorous quality audit mechanisms.

---

## 3. Scope Boundaries

### 3.1 In-Scope Features
* **Public Multi-Source Ingestion Pipeline:**
  * Public Play Store & App Store reviews for Urban Company India.
  * Public Reddit discussions from Indian city and lifestyle subreddits (`r/bangalore`, `r/delhi`, `r/mumbai`, `r/india`, `r/hyderabad`, `r/pune`).
  * Public consumer complaint portals (e.g., ConsumerComplaints.in, Trustpilot India).
  * Public YouTube comments on home improvement, cleaning, and appliance servicing videos.
  * Urban Company public shareholder letters, investor presentations, and earnings-call transcripts.
* **Semantic Tagging & Categorization Engine:**
  * Categorization by Service Category (Salon for Women/Men, AC & Appliance Repair, Home Cleaning, Plumbing/Electrician/Carpentry).
  * Categorization by City Tier / Geography (Bangalore, Delhi-NCR, Mumbai, Hyderabad, Tier-2 cities).
  * Categorization by Customer Journey Stage (Post-Service Window [Days 1–15], Dormancy Window [Days 16–60], Renewal/Re-need Trigger [Days 61–90+]).
* **Dual-Bias Mitigation Filter:** Dedicated algorithms to filter complaint noise and surface "silent churn" patterns (see Section 5).
* **Interactive Streamlit Web Dashboard:**
  * Search bar with natural language intent understanding.
  * Faceted filters: Category, City, Sentiment, Journey Stage, and Churn Mechanism.
  * Opportunity Comparison Matrix: Visual comparison of friction points across categories.
  * Verbatim Evidence Drawer: Direct public quotes with source attribution.
  * One-click CSV export of filtered insight sets for Excel/Google Sheets.
* **Audit & AI Evidence Log:**
  * Live Golden Set verification panel (20–25 hand-labeled ground truth queries).
  * Documented AI override logs showing PM human-in-the-loop corrections.

### 3.2 Out-of-Scope Features
* Direct scraping of private, authenticated, or logged-in Urban Company user sessions or mobile app APIs.
* Automated booking, messaging, or transactional operations on any customer or partner account.
* Paid third-party enterprise tools, paid SaaS subscriptions, or paid vector database infrastructure.
* Inclusion of InstaHelp (quick-service housekeeping), warranty redos, or non-India geographic data.

---

## 4. The 8 Core Research Questions

The Discovery Engine must ingest, tag, and answer all 8 core research questions defined in the project charter:

| # | Core Research Question | Target Insight / Output Expected from Engine |
| :--- | :--- | :--- |
| **Q1** | **Post-Booking Expectations:** What do customers expect once a booking is complete? | Post-service reassurance, warranty clarity, clean-up hygiene, maintenance tips, receipt transparency, and psychological closure. |
| **Q2** | **Need Recognition & Timing:** How do they decide that a home service is needed, and when? | Reactive breakdown triggers vs. seasonal schedules (e.g., pre-summer AC, pre-Diwali deep clean) vs. ad-hoc household emergencies. |
| **Q3** | **Repeat & Cross-Category Triggers:** Who or what do they turn to when they need the same service again, or a different one? | App recall vs. WhatsApp history vs. local building security/apartment society apps (MyGate) vs. search engines. |
| **Q4** | **Voice of Customer on Churn:** How do customers describe why they did or did not book again, in their own words? | Raw customer vocabulary: *"Too expensive for a small fix"*, *"Forgot which app I used"*, *"Took the pro's personal phone number"*, *"Didn't think UC does plumbing"*. |
| **Q5** | **Off-App Alternatives & Workarounds:** What do they do outside the app: local providers, neighbours, family, WhatsApp groups? | Offline disintermediation dynamics: paying the visiting professional cash/UPI directly, building association resident lists, local neighborhood handymen. |
| **Q6** | **The Repeat vs. One-and-Done Divide:** What separates customers who return from customers who do not, in their own accounts? | Behavioral traits of high-frequency households (e.g., pet owners, dual-income couples without domestic help) vs. transactional single-need users. |
| **Q7** | **Segment & Category Variance:** How do these patterns differ by service category, city, household type, and acquisition channel? | High-frequency salon visits (30–45 day cycles) vs. low-frequency deep cleaning (180–365 day cycles); nuclear families vs. bachelors; organic vs. ad-driven users. |
| **Q8** | **Systemic Unmet Needs:** What unmet needs emerge consistently across conversations? | Recurring structural gaps: lack of cross-category mental bridge, fear of overcharging on spare parts, lack of ongoing maintenance predictability. |

---

## 5. Dual-Bias Mitigation Framework

Public home-services datasets suffer from two severe structural distortions. The Discovery Engine implements specific architectural mitigations for each:

```mermaid
flowchart TD
    RawData["Raw Public Data Stream"] --> BiasSplit{"Dual-Bias Filter"}
    
    BiasSplit -->|"Skew 1: Outlier Rants"| ComplaintEngine["Complaint Bias Damper"]
    ComplaintEngine --> FilterOps["Filter Out Operational Delivery Failures (Late arrival, rude pro, app crash)"]
    FilterOps --> ExtractStruct["Isolate Structural & Cognitive Churn Drivers"]
    
    BiasSplit -->|"Skew 2: Invisible Non-Complainers"| SilentEngine["Silent Churn Invisibility Probe"]
    SilentEngine --> QueryComm["Mine Indirect Community Forums (Reddit r/bangalore, r/delhi, society advice)"]
    QueryComm --> MineShareholder["Extract Shareholder Disclosures & Retention Metrics"]
    MineShareholder --> SurfaceHabit["Surface Passive Offline Workarounds & Habit Lapses"]
    
    ExtractStruct --> UnifiedDB["Balanced Opportunity Synthesis Matrix"]
    SurfaceHabit --> UnifiedDB
```

### 5.1 Bias #1: Complaint Bias (Outlier Vocal Minority)
* **The Problem:** Public app store reviews and consumer forums over-represent customers with severe negative experiences (delays, damages, rude service professionals). This creates a false impression that operational quality is the primary cause of low 90-day repeat rates.
* **Mitigation Strategy:**
  1. *Operational Defect Suppression:* The engine classifies and filters out purely operational execution failures (e.g., *"pro was 30 mins late"*, *"pro asked for extra cash"*) when analyzing repeat propensity.
  2. *Isolation of High-Rating Churners:* Specifically filter for 4-star and 5-star reviews containing hesitation phrases (e.g., *"great work but won't use again for small jobs"*, *"good service, but for regular cleaning my local maid is fine"*).
  3. *Sentiment-Neutral Thematic Clustering:* Clusters comments by underlying consumer intent (mental model, price-to-effort perception, habit friction) rather than emotional polarity.

### 5.2 Bias #2: Silent Churn Invisibility (The Unheard Leavers)
* **The Problem:** Customers who were reasonably satisfied but simply never opened the app again leave zero reviews on app stores. Their exit is silent and invisible in primary store ratings.
* **Mitigation Strategy:**
  1. *Targeted Community Sourcing:* Mine open Indian lifestyle subreddits (`r/bangalore`, `r/delhi`, `r/mumbai`, `r/hyderabad`, `r/personalfinanceindia`) for unprompted discussions on home maintenance:
     * Query patterns: *"How do you guys clean your sofa?"*, *"Electrician charges in Bangalore"*, *"Urban Company vs local technician"*, *"Why I stopped using Urban Company"*.
  2. *Disintermediation & Offline Leakage Detection:* Ingest conversations discussing off-platform arrangements (e.g., *"The UC guy gave me his personal number and charges 30% less"*).
  3. *Category Mental Model Analysis:* Detect unprompted consumer admissions of category blindness (e.g., *"I only use UC for waxing; I didn't know they do microwave repair"*).
  4. *Shareholder Letter Triangulation:* Ingest Urban Company’s published annual metrics and shareholder letters to benchmark stated cohort retention figures against qualitative user commentary.

---

## 6. Example Evaluator Test Queries

Evaluators testing the live Streamlit URL can run targeted natural language queries. The engine returns structured evidence cards containing:
- Direct Quote & Source Link (Permitted public URL)
- Service Category & City Tag
- Underlying Behavioral Mechanism
- Strategic Opportunity Area

### Sample Test Queries:
1. *"Show me reasons why customers who rated 5 stars for AC service never booked another service within 3 months."*
2. *"What do Reddit users in Bangalore say about getting electrical or plumbing work done offline vs. Urban Company?"*
3. *"Why do women who use Urban Company Salon at home not consider booking home cleaning before festivals?"*
4. *"Identify quotes where customers explicitly mention saving the technician's direct phone number for next time."*
5. *"What happens in the customer's mind between Day 30 and Day 90 after a flawless deep-cleaning service?"*
6. *"How do nuclear families describe their routine home maintenance decisions compared to young working professionals living in shared flats?"*

---

## 7. Quality Validation & Success Criteria

The Discovery Engine must prove its analytical rigor through an auditable evaluation framework:

### 7.1 Golden Set Audit (20–25 Hand-Labeled Benchmarks)
* The candidate manually labels 20–25 diverse public feedback items across categories (AC, Salon, Cleaning, Plumbing, Appliance).
* Each benchmark item includes:
  * Raw Text Snippet & Source URL
  * Ground Truth Category & City
  * Ground Truth Journey Stage (Immediate / Dormant / Trigger)
  * Ground Truth Churn Mechanism (Habit lapse, Disintermediation, Category unawareness, Perceived friction)
  * True Strategic Opportunity Label
* **Success Target:** Discovery Engine automated semantic tagging must achieve **≥ 80% agreement** with the hand-labeled Golden Set. Where it diverges, the failure taxonomy must be explicitly categorized (e.g., Sarcasm misinterpretation, Multi-category ambiguity, Regional slang).

### 7.2 Human-in-the-Loop AI Overrides (2–3 Documented Cases)
The PRD mandates documenting at least 2 to 3 specific instances where the AI engine's unsupervised output was rejected or corrected by the PM, with detailed rationales:
* *Example Override 1 (Complaint Bias vs. Structural Issue):* AI tagged a 1-star review as *"Pricing too high"*; PM override corrected to *"Customer anchored price against daily maid wages rather than skilled technician rate (Mental Model Mismatch)"*.
* *Example Override 2 (Disintermediation Nuance):* AI classified a comment as *"Positive Pro Review"*; PM override corrected to *"Platform Leakage Risk (Customer explicitly stated pro shared personal phone card)"*.
* *Example Override 3 (Silent Churn Misclassification):* AI tagged comment as *"Low Purchase Intent"*; PM override corrected to *"Category Unawareness (Customer expressed need for sofa sanitization unaware that UC provides it)"*.

### 7.3 Performance & Usability Criteria
* **Streamlit Query Latency:** Under 3.0 seconds for cached filtered views; under 6.0 seconds for real-time semantic synthesis.
* **Export Reliability:** 100% of queries can be exported to clean `.csv` format compatible with Excel and Google Sheets without encoding glitches.
* **Zero Technical Jargon for Non-Coder PM:** Terminal outputs and Streamlit UI display clean plain-English status messages.

---

## 8. Technical Architecture & Hosting Constraints

```mermaid
flowchart LR
    subgraph DataCollection["Data Collection (Local/Free APIs)"]
        A["Public Play/App Store Scraper"] --> CSV["Clean Preprocessed CSVs"]
        B["Public Reddit/YouTube API/Dumps"] --> CSV
        C["Shareholder Letters / Transcripts"] --> CSV
    end
    
    subgraph EngineCore["Discovery Engine Core (Python)"]
        CSV --> Preproc["Dual-Bias Filter & Normalizer"]
        Preproc --> Embed["Semantic Tagging & Embeddings (Free Tier API)"]
        Embed --> Index["Lightweight Query Index"]
    end
    
    subgraph Delivery["Interactive Web Presentation"]
        Index --> Streamlit["Streamlit UI (streamlit_app.py)"]
        Streamlit --> Deploy["Streamlit Community Cloud (Public Free URL)"]
        Streamlit --> Export["CSV Export for Excel / Sheets"]
    end
```

### 8.1 Technical Guardrails & Free-Tier Specifications
* **Programming Environment:** Python 3.10+ running locally on Windows with virtual environment isolation.
* **LLM & Embeddings Stack:** Zero-cost tier (e.g., Google AI Studio Gemini API free tier / HuggingFace free inference / local open-weights embeddings).
* **Application Framework:** Streamlit (pure Python frontend, zero HTML/JS required).
* **Hosting Platform:** **Streamlit Community Cloud** (free tier):
  * RAM limit: Under 1.0 GB active footprint.
  * Secrets Management: Secure `.streamlit/secrets.toml` for API keys (never committed to GitHub).
  * Public Access: Permanent, publicly sharable URL for case study evaluators.
* **Data Storage:** Lightweight, file-based storage (`.csv` and lightweight SQLite/JSON cache), eliminating expensive cloud database setups.
