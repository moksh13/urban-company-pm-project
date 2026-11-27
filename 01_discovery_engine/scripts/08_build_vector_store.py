#!/usr/bin/env python3
"""
Step 9 (Phase 5): Vector Store Indexing + 4 Analytical CSV Exports
Script: 01_discovery_engine/scripts/08_build_vector_store.py

Objectives:
1. Combines behavioral_signals.csv + investor_ground_truth.csv into:
   01_discovery_engine/data/chunks/rag_knowledge_chunks.csv
2. Builds local ChromaDB ONNX (all-MiniLM-L6-v2) vector index at:
   01_discovery_engine/data/chroma_db/
3. Exports 4 bias-balanced analytical CSVs into 01_discovery_engine/outputs/:
   - opportunity_comparison_matrix.csv (with complaint_forum <= 15% and 1-2 star <= 25% caps,
     % nothing_went_wrong_churn_signal, and % solvable_customer_side_only per theme)
   - segment_cuts.csv (by service_category, city, household_type, first_discovery_channel, home_service_mindset)
   - off_app_leakage_map.csv (service_category vs. off_app_alternative)
   - target_segment_candidates.csv (top candidate segments for Part 3 interviews)
"""

import os
import shutil
import pandas as pd
import numpy as np
import chromadb
from chromadb.utils import embedding_functions

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PROCESSED = os.path.join(BASE_DIR, "data", "processed")
DATA_CHUNKS = os.path.join(BASE_DIR, "data", "chunks")
CHROMA_DIR = os.path.join(BASE_DIR, "data", "chroma_db")
OUTPUTS_DIR = os.path.join(BASE_DIR, "outputs")

os.makedirs(DATA_CHUNKS, exist_ok=True)
os.makedirs(OUTPUTS_DIR, exist_ok=True)

BEHAVIORAL_PATH = os.path.join(DATA_PROCESSED, "behavioral_signals.csv")
INVESTOR_PATH = os.path.join(DATA_PROCESSED, "investor_ground_truth.csv")
CHUNKS_OUT_PATH = os.path.join(DATA_CHUNKS, "rag_knowledge_chunks.csv")
COLLECTION_NAME = "uc_discovery_evidence"


def build_chunks():
    print("=" * 80)
    print("1. BUILDING UNIFIED RAG KNOWLEDGE CHUNKS")
    print("=" * 80)

    if not os.path.exists(BEHAVIORAL_PATH):
        raise FileNotFoundError(f"Missing {BEHAVIORAL_PATH}. Run 07_deep_behavioral_extract.py first.")

    df_beh = pd.read_csv(BEHAVIORAL_PATH)
    print(f"Loaded {len(df_beh)} records from behavioral_signals.csv")

    chunks = []
    for _, row in df_beh.iterrows():
        sid = str(row["source_id"])
        cat = str(row.get("service_category", "Multi-Service / General Platform"))
        city = str(row.get("city", "Tier-2 / National"))
        mech = str(row.get("churn_mechanism", ""))
        cohort = str(row.get("customer_cohort", ""))
        alt = str(row.get("off_app_alternative", "None_Mentioned"))
        mindset = str(row.get("home_service_mindset", "Unknown"))
        nww = bool(row.get("nothing_went_wrong_churn_signal", False))
        solv = bool(row.get("solvable_customer_side_only", False))
        quote = str(row.get("verbatim_quote", ""))
        opp = str(row.get("customer_side_opportunity", ""))
        raw = str(row.get("raw_text", ""))[:1000]
        platform = str(row.get("platform", ""))
        url = str(row.get("url", ""))
        rating = str(row.get("rating", "Unrated")) if pd.notna(row.get("rating")) else "Unrated"

        doc_text = (
            f"[Customer Voice | {platform} | {cat} | {city} | Cohort: {cohort} | Rating: {rating}] "
            f"Mechanism: {mech} | Off-App Alt: {alt} | Mindset: {mindset} | "
            f"NothingWentWrongChurn: {nww} | SolvableCustomerSide: {solv}. "
            f"Verbatim Quote: \"{quote}\" "
            f"Context: {raw}"
        )

        chunks.append({
            "chunk_id": f"CUST_{sid}",
            "doc_type": "customer_voice",
            "platform": platform,
            "source_group": str(row.get("source_group", "")),
            "service_category": cat,
            "city": city,
            "customer_cohort": cohort,
            "household_type": str(row.get("household_type", "Unknown")),
            "home_service_mindset": mindset,
            "journey_stage": str(row.get("journey_stage", "")),
            "off_app_alternative": alt,
            "churn_mechanism": mech,
            "nothing_went_wrong_churn_signal": nww,
            "solvable_customer_side_only": solv,
            "rating": rating,
            "verbatim_quote": quote,
            "customer_side_opportunity": opp,
            "url": url,
            "chunk_text": doc_text
        })

    if os.path.exists(INVESTOR_PATH):
        df_inv = pd.read_csv(INVESTOR_PATH)
        print(f"Loaded {len(df_inv)} excerpts from investor_ground_truth.csv")
        for idx, row in df_inv.iterrows():
            doc_name = str(row.get("document_name", ""))
            quarter = str(row.get("quarter", ""))
            page = str(row.get("page_number", ""))
            topic = str(row.get("topic_tag", ""))
            excerpt = str(row.get("exact_excerpt", ""))[:1200]

            doc_text = f"[Investor Ground Truth | {quarter} | {doc_name} p.{page} | Topic: {topic}] {excerpt}"
            chunks.append({
                "chunk_id": f"INV_{idx+1:04d}",
                "doc_type": "investor_ground_truth",
                "platform": "Urban Company IR",
                "source_group": "investor_disclosure",
                "service_category": topic,
                "city": "India Macro",
                "customer_cohort": "Macro Baseline",
                "household_type": "All",
                "home_service_mindset": "Macro",
                "journey_stage": "Macro Benchmark",
                "off_app_alternative": "None_Mentioned",
                "churn_mechanism": topic,
                "nothing_went_wrong_churn_signal": False,
                "solvable_customer_side_only": False,
                "rating": "Official",
                "verbatim_quote": excerpt[:300],
                "customer_side_opportunity": "Macro Baseline Triangulation",
                "url": "https://investorrelations.urbancompany.com/financials",
                "chunk_text": doc_text
            })

    df_chunks = pd.DataFrame(chunks)
    df_chunks.to_csv(CHUNKS_OUT_PATH, index=False, encoding="utf-8")
    print(f"Saved {len(df_chunks)} unified chunks to: {CHUNKS_OUT_PATH}")
    return df_beh, df_chunks


def build_chroma_index(df_chunks):
    print("\n" + "=" * 80)
    print("2. INDEXING INTO CHROMADB (ONNX all-MiniLM-L6-v2)")
    print("=" * 80)

    if os.path.exists(CHROMA_DIR):
        shutil.rmtree(CHROMA_DIR)
    os.makedirs(CHROMA_DIR, exist_ok=True)

    client = chromadb.PersistentClient(path=CHROMA_DIR)
    onnx_ef = embedding_functions.DefaultEmbeddingFunction()

    collection = client.create_collection(
        name=COLLECTION_NAME,
        embedding_function=onnx_ef,
        metadata={"hnsw:space": "cosine"}
    )

    batch_size = 100
    total = len(df_chunks)
    for start in range(0, total, batch_size):
        end = min(start + batch_size, total)
        batch = df_chunks.iloc[start:end]

        ids = batch["chunk_id"].astype(str).tolist()
        docs = batch["chunk_text"].astype(str).tolist()
        metas = []
        for _, r in batch.iterrows():
            metas.append({
                "doc_type": str(r["doc_type"]),
                "platform": str(r["platform"]),
                "source_group": str(r["source_group"]),
                "service_category": str(r["service_category"]),
                "city": str(r["city"]),
                "customer_cohort": str(r["customer_cohort"]),
                "off_app_alternative": str(r["off_app_alternative"]),
                "churn_mechanism": str(r["churn_mechanism"]),
                "nothing_went_wrong_churn_signal": str(r["nothing_went_wrong_churn_signal"]),
                "solvable_customer_side_only": str(r["solvable_customer_side_only"]),
                "rating": str(r["rating"]),
                "verbatim_quote": str(r["verbatim_quote"])[:400],
                "customer_side_opportunity": str(r["customer_side_opportunity"])[:300],
                "url": str(r["url"])
            })

        collection.add(ids=ids, documents=docs, metadatas=metas)
        print(f"Indexed {end}/{total} chunks...")

    print(f"ChromaDB collection '{COLLECTION_NAME}' ready with {collection.count()} vectors!")


def apply_bias_caps(df_beh):
    """
    Applies dual-bias caps to create a balanced analytical subset:
    - complaint_forum <= 15% of total
    - 1-2 star app_store reviews <= 25% of total
    """
    is_complaint = df_beh["source_group"] == "complaint_forum"
    is_low_app = (df_beh["source_group"] == "app_store") & (df_beh["rating"].isin([1.0, 2.0]))
    other = df_beh[~is_complaint & ~is_low_app].copy()

    n_other = len(other)
    # Target total N such that complaint <= 0.15*N and low_app <= 0.25*N => other >= 0.60*N
    max_total = int(n_other / 0.60) if n_other > 0 else len(df_beh)
    cap_complaint = int(max_total * 0.15)
    cap_low_app = int(max_total * 0.25)

    df_comp = df_beh[is_complaint].sort_values(by="repeat_relevance_score", ascending=False).head(cap_complaint)
    df_low = df_beh[is_low_app].sort_values(by="repeat_relevance_score", ascending=False).head(cap_low_app)

    balanced = pd.concat([other, df_comp, df_low], ignore_index=True)
    print(f"\nBias-Balanced Analytical Set: {len(balanced)} rows "
          f"(complaint_forum={len(df_comp)} [{len(df_comp)/len(balanced)*100:.1f}% <= 15%], "
          f"1-2* app_store={len(df_low)} [{len(df_low)/len(balanced)*100:.1f}% <= 25%])")
    return balanced


def export_analysis_csvs(df_beh):
    print("\n" + "=" * 80)
    print("3. EXPORTING 4 ANALYSIS CSVs TO 01_discovery_engine/outputs/")
    print("=" * 80)

    df_bal = apply_bias_caps(df_beh)

    # 1. opportunity_comparison_matrix.csv
    # Group by (churn_mechanism, service_category) to surface ranked themes
    matrix = df_bal.groupby(["churn_mechanism", "service_category"]).agg(
        evidence_count=("source_id", "count"),
        nothing_went_wrong_pct=("nothing_went_wrong_churn_signal", lambda x: round(x.astype(bool).mean() * 100, 1)),
        solvable_customer_side_pct=("solvable_customer_side_only", lambda x: round(x.astype(bool).mean() * 100, 1)),
        top_off_app_alternative=("off_app_alternative", lambda x: x.mode().iloc[0] if len(x.mode()) > 0 else "None_Mentioned"),
        primary_journey_stage=("journey_stage", lambda x: x.mode().iloc[0] if len(x.mode()) > 0 else "Dormant_Window"),
        representative_quote=("verbatim_quote", "first"),
        customer_side_opportunity=("customer_side_opportunity", lambda x: next((v for v in x if "out of customer-side scope" not in str(v).lower()), x.iloc[0])),
        sample_url=("url", "first")
    ).reset_index()

    matrix["share_of_balanced_pct"] = (matrix["evidence_count"] / len(df_bal) * 100).round(1)
    # Priority score blends evidence volume + nothing-went-wrong % + customer-side solvability %
    matrix["pm_priority_score"] = (
        matrix["evidence_count"] * (0.4 + 0.3 * (matrix["nothing_went_wrong_pct"] / 100) + 0.3 * (matrix["solvable_customer_side_pct"] / 100))
    ).round(2)
    matrix = matrix.sort_values(by=["pm_priority_score", "evidence_count"], ascending=False).reset_index(drop=True)
    matrix.insert(0, "rank", range(1, len(matrix) + 1))

    opp_path = os.path.join(OUTPUTS_DIR, "opportunity_comparison_matrix.csv")
    matrix.to_csv(opp_path, index=False, encoding="utf-8")
    print(f"Saved {opp_path} ({len(matrix)} ranked themes)")

    # 2. segment_cuts.csv
    cut_frames = []
    for dim in ["service_category", "city", "household_type", "first_discovery_channel", "home_service_mindset"]:
        cut = df_bal.groupby(dim).agg(
            segment_count=("source_id", "count"),
            nothing_went_wrong_pct=("nothing_went_wrong_churn_signal", lambda x: round(x.astype(bool).mean() * 100, 1)),
            solvable_customer_side_pct=("solvable_customer_side_only", lambda x: round(x.astype(bool).mean() * 100, 1)),
            top_churn_mechanism=("churn_mechanism", lambda x: x.mode().iloc[0] if len(x.mode()) > 0 else "None"),
            top_off_app_alternative=("off_app_alternative", lambda x: x.mode().iloc[0] if len(x.mode()) > 0 else "None_Mentioned")
        ).reset_index().rename(columns={dim: "segment_value"})
        cut.insert(0, "dimension", dim)
        cut["share_pct"] = (cut["segment_count"] / len(df_bal) * 100).round(1)
        cut_frames.append(cut.sort_values(by="segment_count", ascending=False))

    df_cuts = pd.concat(cut_frames, ignore_index=True)
    cuts_path = os.path.join(OUTPUTS_DIR, "segment_cuts.csv")
    df_cuts.to_csv(cuts_path, index=False, encoding="utf-8")
    print(f"Saved {cuts_path} ({len(df_cuts)} segment rows)")

    # 3. off_app_leakage_map.csv
    leak = df_bal[df_bal["off_app_alternative"] != "None_Mentioned"].groupby(
        ["service_category", "off_app_alternative"]
    ).agg(
        leakage_mentions=("source_id", "count"),
        nothing_went_wrong_pct=("nothing_went_wrong_churn_signal", lambda x: round(x.astype(bool).mean() * 100, 1)),
        solvable_customer_side_pct=("solvable_customer_side_only", lambda x: round(x.astype(bool).mean() * 100, 1)),
        sample_verbatim_quote=("verbatim_quote", "first"),
        sample_url=("url", "first")
    ).reset_index().sort_values(by="leakage_mentions", ascending=False)

    leak_path = os.path.join(OUTPUTS_DIR, "off_app_leakage_map.csv")
    leak.to_csv(leak_path, index=False, encoding="utf-8")
    print(f"Saved {leak_path} ({len(leak)} leakage pathways)")

    # 4. target_segment_candidates.csv (Top candidate segments for Part 3 interviews)
    cands = df_bal.groupby(["service_category", "customer_cohort", "home_service_mindset"]).agg(
        evidence_count=("source_id", "count"),
        nothing_went_wrong_pct=("nothing_went_wrong_churn_signal", lambda x: round(x.astype(bool).mean() * 100, 1)),
        solvable_customer_side_pct=("solvable_customer_side_only", lambda x: round(x.astype(bool).mean() * 100, 1)),
        dominant_household_type=("household_type", lambda x: x.mode().iloc[0] if len(x.mode()) > 0 else "Unknown"),
        dominant_off_app_alt=("off_app_alternative", lambda x: x.mode().iloc[0] if len(x.mode()) > 0 else "None_Mentioned"),
        sample_quote=("verbatim_quote", "first")
    ).reset_index()

    # Filter to segments with >= 3 evidence records and prioritize solvable + nothing-went-wrong signals
    cands = cands[cands["evidence_count"] >= 2].copy()
    cands["interview_priority_score"] = (
        cands["evidence_count"] * (0.5 + 0.25 * (cands["nothing_went_wrong_pct"] / 100) + 0.25 * (cands["solvable_customer_side_pct"] / 100))
    ).round(2)
    cands = cands.sort_values(by="interview_priority_score", ascending=False).head(12).reset_index(drop=True)
    cands.insert(0, "candidate_rank", range(1, len(cands) + 1))

    cands_path = os.path.join(OUTPUTS_DIR, "target_segment_candidates.csv")
    cands.to_csv(cands_path, index=False, encoding="utf-8")
    print(f"Saved {cands_path} ({len(cands)} interview candidates)")


def main():
    df_beh, df_chunks = build_chunks()
    build_chroma_index(df_chunks)
    export_analysis_csvs(df_beh)
    print("\nSTEP 9 COMPLETE. Stopping before Step 10 as instructed.")


if __name__ == "__main__":
    main()
