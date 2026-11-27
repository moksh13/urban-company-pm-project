#!/usr/bin/env python3
"""
Helper Script: Generate Excel Labeling Workbook with Dropdowns
Script: 01_discovery_engine/scripts/09a_make_golden_excel.py

Reads:
- 01_discovery_engine/outputs/golden_set_25.csv

Outputs:
- 01_discovery_engine/outputs/golden_set_25_labeling.xlsx
  - Sheet 1 ("Golden_Set"): Frozen header, wrapped text, wide raw_text (~65), auto row heights,
    color-coded header groups (Context vs AI_* vs Human_*), and Data Validation dropdowns on rows 2-26.
  - Sheet 2 ("Allowed_Values"): Exact allowed value lists for the 5 Human_* columns.
"""

import os
import math
import pandas as pd
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUTS_DIR = os.path.join(BASE_DIR, "outputs")
GOLDEN_CSV = os.path.join(OUTPUTS_DIR, "golden_set_25.csv")
EXCEL_OUT = os.path.join(OUTPUTS_DIR, "golden_set_25_labeling.xlsx")

ALLOWED_VALUES = {
    "customer_cohort": [
        "Multi_Category_Repeater",
        "Single_Category_Repeater",
        "Satisfied_One_Timer_Inertia",
        "Off_App_Switcher",
        "Bad_Experience_Churner",
        "Non_User_Category_Chatter",
    ],
    "churn_mechanism": [
        "PostService_Dropoff",
        "Disintermediation",
        "Category_Blindness",
        "Price_Mental_Anchor",
        "Upsell_Trust_Erosion",
        "Positive_Repeat_Habit",
    ],
    "off_app_alternative": [
        "Direct_UC_Pro_Bypass",
        "Local_Known_Vendor",
        "Society_WhatsApp_MyGate",
        "Neighbour_Family_Referral",
        "Maid_Househelp",
        "DIY",
        "Competitor_App",
        "None_Mentioned",
    ],
    "nothing_went_wrong_churn_signal": ["True", "False"],
    "solvable_customer_side_only": ["True", "False"],
}


def main():
    df = pd.read_csv(GOLDEN_CSV)
    wb = openpyxl.Workbook()

    # Sheet 1: Golden_Set
    ws = wb.active
    ws.title = "Golden_Set"

    # Sheet 2: Allowed_Values
    ws_val = wb.create_sheet(title="Allowed_Values")

    # Populate Allowed_Values
    header_fill_val = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")
    bold_font = Font(bold=True, size=11)
    thin_border = Border(
        left=Side(style="thin", color="D9D9D9"),
        right=Side(style="thin", color="D9D9D9"),
        top=Side(style="thin", color="D9D9D9"),
        bottom=Side(style="thin", color="D9D9D9"),
    )

    val_ranges = {}
    for col_idx, (field, options) in enumerate(ALLOWED_VALUES.items(), start=1):
        col_letter = get_column_letter(col_idx)
        cell = ws_val.cell(row=1, column=col_idx, value=field)
        cell.font = bold_font
        cell.fill = header_fill_val
        cell.alignment = Alignment(horizontal="center", vertical="center")
        ws_val.column_dimensions[col_letter].width = 32

        for r_idx, opt in enumerate(options, start=2):
            c = ws_val.cell(row=r_idx, column=col_idx, value=opt)
            c.alignment = Alignment(vertical="center")

        end_row = 1 + len(options)
        val_ranges[field] = f"=Allowed_Values!${col_letter}$2:${col_letter}${end_row}"

    # Header group fills for Golden_Set
    fill_context = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")  # Soft Blue
    fill_ai = PatternFill(start_color="FCE4D6", end_color="FCE4D6", fill_type="solid")       # Soft Peach/Amber
    fill_human = PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid")    # Soft Mint Green

    headers = list(df.columns)
    for col_idx, col_name in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=col_idx, value=col_name)
        cell.font = bold_font
        cell.border = thin_border
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

        if col_name.startswith("AI_"):
            cell.fill = fill_ai
        elif col_name.startswith("Human_") or col_name == "Where_AI_Failed_Notes":
            cell.fill = fill_human
        else:
            cell.fill = fill_context

    ws.row_dimensions[1].height = 30

    # Write data rows (rows 2 to 26)
    col_widths = {
        "source_id": 18,
        "platform": 18,
        "rating": 8,
        "query_type": 12,
        "raw_text": 65,
        "url": 30,
        "Where_AI_Failed_Notes": 38,
    }

    for r_idx, (_, row) in enumerate(df.iterrows(), start=2):
        raw_len = len(str(row.get("raw_text", "")))
        # Estimate wrapped lines at width ~65 (approx 58 chars per line safely)
        est_lines = max(3, math.ceil(raw_len / 56) + 1)
        ws.row_dimensions[r_idx].height = min(max(est_lines * 14.5, 42), 320)

        for col_idx, col_name in enumerate(headers, start=1):
            val = row[col_name]
            if pd.isna(val):
                val = ""
            # Convert booleans to clean True/False strings so dropdowns match exactly
            if col_name in ["AI_nothing_went_wrong_churn_signal", "AI_solvable_customer_side_only"] and val != "":
                val = str(bool(val))
            c = ws.cell(row=r_idx, column=col_idx, value=val)
            c.alignment = Alignment(vertical="top", wrap_text=True)
            c.border = thin_border

    # Set column widths
    for col_idx, col_name in enumerate(headers, start=1):
        col_letter = get_column_letter(col_idx)
        ws.column_dimensions[col_letter].width = col_widths.get(col_name, 28)

    # Freeze top header row
    ws.freeze_panes = "A2"

    # Attach Excel Data Validation dropdowns to the 5 Human_* columns (rows 2-26)
    human_to_field = {
        "Human_customer_cohort": "customer_cohort",
        "Human_churn_mechanism": "churn_mechanism",
        "Human_off_app_alternative": "off_app_alternative",
        "Human_nothing_went_wrong_churn_signal": "nothing_went_wrong_churn_signal",
        "Human_solvable_customer_side_only": "solvable_customer_side_only",
    }

    last_row = 1 + len(df)  # 26
    for h_col, field in human_to_field.items():
        if h_col in headers:
            col_idx = headers.index(h_col) + 1
            col_letter = get_column_letter(col_idx)
            dv = DataValidation(
                type="list",
                formula1=val_ranges[field],
                allow_blank=True,
                showDropDown=False,  # False in openpyxl means DO show the dropdown arrow in Excel
            )
            dv.promptTitle = f"Select {field}"
            dv.prompt = "Choose one of the allowed values from the dropdown."
            dv.errorTitle = "Invalid Value"
            dv.error = "Please pick a value from the Allowed_Values dropdown."
            ws.add_data_validation(dv)
            dv.add(f"{col_letter}2:{col_letter}{last_row}")

    wb.save(EXCEL_OUT)
    print(f"Saved Excel workbook: {EXCEL_OUT}")
    print("\n=== EXACT ALLOWED VALUES (Also on 'Allowed_Values' sheet) ===")
    for field, opts in ALLOWED_VALUES.items():
        print(f"- {field}: {', '.join(opts)}")


if __name__ == "__main__":
    main()
