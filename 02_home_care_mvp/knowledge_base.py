"""
UC HomeCare Companion — Public-Domain Home Maintenance & Scoping Knowledge Base
Strictly curated from public household maintenance norms & service scoping guides.
Zero private Urban Company account data, zero pricing/discount rules, zero PII.
"""

from datetime import datetime, timedelta
import uuid

CATEGORIES = {
    "Deep Cleaning & Pest Control": {
        "domain": "Home & Appliance Care",
        "is_on_demand": False,
        "durability_window": (60, 90),
        "is_reactive": False,
        "durability_cycles": [
            {
                "item": "Bathroom Hard-Water Limescale & Grout Care",
                "cycle_days": "60-90 days (hard-water metros like Bangalore, Pune, Noida, Gurgaon) / 120 days (soft water)",
                "why_it_fades": "Daily mopping removes surface dirt, not mineral calcium/magnesium buildup on glass partitions, shower heads, and chrome fixtures.",
            },
            {
                "item": "Kitchen Chimney, Exhaust & Degreasing",
                "cycle_days": "90-120 days (daily Indian cooking)",
                "why_it_fades": "Vaporized cooking oil polymerizes inside baffle filters and upper cabinet edges where routine wet wiping smears grease.",
            },
            {
                "item": "Sofa, Mattress & Upholstery Extraction",
                "cycle_days": "9-12 months",
                "why_it_fades": "Deep dust mites and trapped allergens accumulate gradually; vacuuming + enzyme extraction is rarely needed under 6 months.",
            },
            {
                "item": "Gel Cockroach / Ant Pest Control",
                "cycle_days": "90-120 days",
                "why_it_fades": "Gel bait efficacy wears down after 3-4 months, especially across shared apartment shafts and monsoon humidity.",
            },
        ],
        "maid_vs_specialist": {
            "maid_or_diy_sufficient": [
                "Daily floor sweeping/mopping, dishwashing, countertop wiping, dusting fans within reach.",
                "Light weekly bathroom tile rinse and toilet bowl maintenance using standard store cleaners.",
                "Spot-cleaning fresh tea/coffee spills on washable cushion covers."
            ],
            "specialist_recommended": [
                "Cloudy white limescale crust on glass shower cubicles, chrome mixers, and tile grout (requires non-etching descalers + rotary scrubbing pads).",
                "Sticky polymerized oil inside kitchen chimney blowers, loft tops, and exhaust fans.",
                "Post-renovation paint/cement residue or deep upholstery/mattress wet vacuum extraction."
            ],
        },
        "scope_and_exemptions": {
            "typically_included": [
                "Bathroom: Machine/manual scrubbing of floor & wall tiles, pot, basin, exhaust fan exterior, mirror, and hard-water tap descaling.",
                "Kitchen: Exterior wiping of cabinets, stovetop, backsplash degreasing, sink descaling, and accessible exhaust exterior.",
            ],
            "common_exemptions_and_addons": [
                "Inside cabinets/wardrobes filled with personal utensils, jars, or clothes (must be emptied beforehand or booked as an empty-cabinet add-on).",
                "High exterior facade windows, false-ceiling electrical dismantling, or extreme biohazard/post-construction debris.",
                "Dedicated chimney motor internal dismantling (often a separate appliance-cleaning scope from general kitchen clean)."
            ],
            "scope_sizing_guidance": (
                "Avoid booking a full-home 2BHK/3BHK deep clean when only wet zones need work. "
                "Count exact bathrooms needing treatment (e.g., 1 bathroom vs. 2) and pair targeted Kitchen/Bathroom scopes rather than over-sizing."
            ),
            "pre_visit_5min_checklist": [
                "Clear shampoos, buckets, and floor mats out of the bathroom before arrival.",
                "If cabinets/shelves are part of the scope, empty fragile jars and utensils onto the dining table.",
                "Keep running water supply, a working power socket nearby, and 1-2 old dry floor cloths handy.",
                "Secure pets in a separate room so ventilation and safe drying aren't interrupted."
            ],
        },
        "adjacent_90day_triggers": [
            "Day 30: Quick check on kitchen sink trap & chimney baffle filter grease.",
            "Day 60: Inspect glass shower partitions & RO/geyser outlets for early hard-water scaling.",
            "Day 75-90: Check under-sink kitchen corners for seasonal pest activity before monsoon/festivals."
        ],
        "structured_milestones": [
            (30, "Quick check on kitchen sink trap & chimney baffle filter grease."),
            (60, "Inspect glass shower partitions & RO/geyser outlets for early hard-water scaling."),
            (90, "Check under-sink kitchen corners for seasonal pest activity & bathroom grout limescale."),
            (120, "Full 4-month hard-water limescale & gel pest-control refresh check."),
            (180, "Semi-annual kitchen degreasing & wet-zone deep-clean check."),
        ],
    },
    "AC Service & Repair": {
        "domain": "Home & Appliance Care",
        "is_on_demand": False,
        "durability_window": (150, 180),
        "is_reactive": False,
        "durability_cycles": [
            {
                "item": "AC Mesh Filter Dust Rinse",
                "cycle_days": "30-45 days during peak summer/dusty months (DIY 5-minute rinse)",
                "why_it_fades": "Indoor unit plastic mesh traps lint and fine dust, cutting airflow even after a recent professional service.",
            },
            {
                "item": "Full Foam-Jet / Power-Jet Coil & Drain Wash",
                "cycle_days": "180 days (pre-summer and post-monsoon, max twice a year)",
                "why_it_fades": "Deep fin mold and drain-line sludge only build up over full cooling seasons; rebooking within 90 days is usually unnecessary unless water leaks.",
            },
        ],
        "maid_vs_specialist": {
            "maid_or_diy_sufficient": [
                "Lifting the indoor AC flap, pulling out the 2 washable mesh filters, rinsing under tap water, and drying in shade (every 30-45 days).",
                "Checking remote batteries, mode settings (Cool vs. Dry/Fan), and ensuring curtains don't block airflow."
            ],
            "specialist_recommended": [
                "Water dripping from the indoor unit onto the wall (blocked drain pipe requiring pressurized flush).",
                "Ice formation on copper pipes, burning smell, weak compressor kick-in, or seasonal pressurized foam-jet wash after 6+ months."
            ],
        },
        "scope_and_exemptions": {
            "typically_included": [
                "Foam-jet / power-jet washing of indoor cooling coils, blower, filter, drain tray flush, and outdoor condenser unit wash.",
                "Checking airflow temperature differential and drain pipe clearance."
            ],
            "common_exemptions_and_addons": [
                "Refrigerant gas top-up/refill (only genuinely needed if a nitrogen/soap pressure leak test finds a leak—AC gas is a closed loop and does not 'get used up').",
                "Extra copper piping beyond standard kit length, PCB board repairs, capacitor replacements, or core wall drilling.",
                "Unreachable outdoor compressor brackets without safe balcony/ledge access."
            ],
            "scope_sizing_guidance": (
                "If your AC was serviced smoothly <90 days ago, DO NOT book another AC service. "
                "For cooling checkups, specify Split vs. Window AC accurately and ask for a leak pressure reading before approving any gas top-up."
            ),
            "pre_visit_5min_checklist": [
                "Keep a sturdy step-ladder or stool ready if the indoor unit is mounted high.",
                "Clear bedsheets, electronics, or wall art directly underneath the indoor split unit.",
                "Confirm easy access to the outdoor condenser unit (balcony door unlocked) and nearby water tap/power socket."
            ],
        },
        "adjacent_90day_triggers": [
            "Day 30: 5-minute DIY mesh filter rinse; check RO purifier pre-filter sediment if city water is hard.",
            "Day 60: Check bathroom geyser descaling (before winter) and kitchen chimney grease buildup.",
            "Day 90: Inspect bathroom exhaust fan and window track dust before seasonal change."
        ],
        "structured_milestones": [
            (30, "5-minute DIY AC mesh filter rinse; check RO purifier pre-filter sediment if city water is hard."),
            (60, "Second DIY mesh filter dust rinse + check bathroom geyser / kitchen chimney grease buildup."),
            (90, "Inspect indoor AC drain line flow, bathroom exhaust fan, and window track dust."),
            (150, "Approaching 5-month cooling cycle: inspect indoor coil fins & airflow ahead of next peak season."),
            (180, "Full 6-month seasonal AC foam-jet wash window."),
        ],
    },
    "Electrician, Plumber & Carpenter": {
        "domain": "Home & Appliance Care",
        "is_on_demand": True,
        "durability_window": None,
        "is_reactive": True,
        "durability_cycles": [
            {
                "item": "Minor Hardware Adjustments (Loose Hinge, Bulb, Door Stopper)",
                "cycle_days": "Ad-hoc (handled via DIY / building watchman / househelp)",
                "why_it_fades": "Single screw tightening or bulb swaps take under 3 minutes and do not justify scheduling a formal specialist slot.",
            },
            {
                "item": "Concealed Plumbing Seals, Washers & Wardrobe Hydraulic Hinges",
                "cycle_days": "12-24 months",
                "why_it_fades": "Rubber cartridges, angle-cock seals, and soft-close hydraulic pistons wear out silently until dripping or misalignment appears.",
            },
        ],
        "maid_vs_specialist": {
            "maid_or_diy_sufficient": [
                "Changing a standard LED bulb/tube light, tightening a single loose cabinet handle screw with a Philips screwdriver, or oiling a squeaky door hinge.",
                "Plunging a slow bathroom floor drain hair trap or replacing a worn-out shower hose washer."
            ],
            "specialist_recommended": [
                "Concealed wall seepage, leaking ceramic tap spindle/mixer cartridge replacement, or overhead tank float-valve failure.",
                "Frequent MCB tripping, burnt main switchboard sockets, inverter/ceiling fan wiring, or heavy wardrobe hinge/channel re-drilling."
            ],
        },
        "scope_and_exemptions": {
            "typically_included": [
                "Inspection/diagnosis and labor for specified fixture installation, tap cartridge swap, switchboard module replacement, or hinge alignment.",
            ],
            "common_exemptions_and_addons": [
                "Spare hardware parts (ceramic cartridges, angle valves, MCBs, Teflon tape, soft-close hydraulic hinges, LED fixtures) unless pre-bought by homeowner.",
                "Tile breaking/civil masonry work for concealed pipe leaks, or painting touch-ups after wall drilling."
            ],
            "scope_sizing_guidance": (
                "Batch 2-3 small minor electrical/plumbing/carpentry tasks within the SAME trade in one single visit rather than calling for 1 tiny fix, "
                "and skip formal specialist bookings altogether if it's just a single bulb or loose screw."
            ),
            "pre_visit_5min_checklist": [
                "Take 1 clear photo of the broken tap/switch/hinge brand so the right spare spec is clear.",
                "If you already bought replacement parts (tap cartridge, bulbs, hinges), keep them on the counter.",
                "Know where your apartment's main water shut-off valve and MCB distribution box are located."
            ],
        },
        "adjacent_90day_triggers": [
            "Day 30: Check under-sink P-trap joints and washing machine inlet hose for silent slow drips.",
            "Day 60: Test all bathroom exhaust fans and MCB trip switches before heavy monsoon/summer load.",
            "Day 90: Batch any accumulated minor hinge alignments or curtain rod loose plugs into one tidy checklist."
        ],
        "structured_milestones": [
            (30, "Check under-sink P-trap joints and washing machine inlet hose for silent slow drips."),
            (60, "Test all bathroom exhaust fans and MCB trip switches before heavy seasonal load."),
            (90, "Batch any accumulated minor hinge alignments or loose fittings into one checklist (skip if none)."),
            (150, "Check balcony/window sealant & overhead tank float-valve condition."),
        ],
    },
    "Appliance Repair": {
        "domain": "Home & Appliance Care",
        "is_on_demand": True,
        "durability_window": None,
        "is_reactive": True,
        "durability_cycles": [
            {
                "item": "RO Water Purifier Pre-Filter / Sediment Cartridge",
                "cycle_days": "90-120 days (high-TDS municipal/borewell water)",
                "why_it_fades": "External spun sediment filter clogs silently with mud/rust, dropping water flow and straining the internal RO membrane.",
            },
            {
                "item": "Washing Machine Drum & Inlet Filter Descaling",
                "cycle_days": "60-90 days (tub-clean cycle DIY / inlet mesh rinse)",
                "why_it_fades": "Detergent scum and hard-water lime coat the drum heater and inlet solenoid mesh.",
            },
            {
                "item": "Geyser (Water Heater) Tank & Anode Descaling",
                "cycle_days": "12 months (hard-water cities)",
                "why_it_fades": "Hard-water scale blankets the heating element, slowing heating and tripping thermal cut-offs."
            },
        ],
        "dry_electronics_cycles": [
            {
                "item": "Dry Electronics (TV, Microwave, Oven, Chimney Motor, Induction, Mixer, Inverter)",
                "cycle_days": "On-demand only (Repair/part warranty typically 90-180 days)",
                "why_it_fades": "No water-line or descaling cycle applies; keep invoice/part warranty saved and ensure clean vents and surge protection."
            },
        ],
        "maid_vs_specialist": {
            "maid_or_diy_sufficient": [
                "Running an empty 60°C 'Tub Clean' wash cycle with washing machine descaling powder every 60 days.",
                "Wiping refrigerator door rubber gaskets and cleaning accessible lint/coin traps at the bottom front flap."
            ],
            "specialist_recommended": [
                "RO TDS reading rising noticeably or persistent tank-full/low-pressure error after outer sediment filter swap.",
                "Washing machine drum banging/drain pump failure, microwave sparking/no-heating, or fridge compressor failing to cool."
            ],
        },
        "scope_and_exemptions": {
            "typically_included": [
                "Multi-point diagnostic check of electrical input, sensor/thermostat, drain/inlet valves, and fault isolation."
            ],
            "common_exemptions_and_addons": [
                "Replacement spare parts (capacitors, drain pumps, RO membranes/filters, magnetrons, PCBs).",
                "Gas refilling on sealed refrigerators (requires leak test confirmation first) or deep concealed wall mounting."
            ],
            "scope_sizing_guidance": (
                "Check if your appliance is still under manufacturer warranty first (brand-authorized repair avoids voiding warranty). "
                "Keep model number and symptom notes ready before arrival."
            ),
            "pre_visit_5min_checklist": [
                "Note the appliance brand, model sticker (usually inside door frame or back panel), and approximate age.",
                "Clear items off the fridge top/microwave counter and leave 2 feet of pull-out space for washing machines.",
                "Keep a bucket and old towel ready if water needs to be drained from a washer or RO."
            ],
        },
        "adjacent_90day_triggers": [
            "Day 30: Clean washing machine lint/coin trap and rinse inlet hose mesh.",
            "Day 60: Check RO water taste/flow (external sediment spun filter typically due around Day 90).",
            "Day 90: Inspect bathroom geyser hot-water pressure and microwave mica sheet for grease spots."
        ],
        "structured_milestones": [
            (30, "Clean washing machine lint/coin trap and rinse inlet hose mesh (DIY 5 mins)."),
            (60, "Run washing machine 60C Tub Clean cycle; check RO water flow & taste."),
            (90, "Check RO external spun sediment filter (typically due every 90-120 days in hard-water areas)."),
            (180, "Semi-annual check on bathroom geyser hot-water pressure & fridge door rubber gasket seal."),
            (270, "9-month RO membrane / internal filter & geyser descaling evaluation."),
        ],
    },
    "Salon & Spa at Home": {
        "domain": "Personal Care",
        "is_on_demand": False,
        "durability_window": (30, 45),
        "is_reactive": False,
        "durability_cycles": [
            {
                "item": "Waxing, Threading & Basic Grooming",
                "cycle_days": "30-45 days",
                "why_it_fades": "Natural hair regrowth cycle; hygiene and single-use sealed kits are key repeat drivers."
            },
            {
                "item": "Facial Cleanup / De-Tan & Pedicure",
                "cycle_days": "30-45 days",
                "why_it_fades": "Skin turnover and sun/pollution exposure cycle (~4-6 weeks)."
            },
        ],
        "mens_grooming_cycles": [
            {
                "item": "Men's Haircut, Neckline & Sideburn Tidy-Up",
                "cycle_days": "21-35 days (3-5 weeks)",
                "why_it_fades": "Hair around ears and neckline loses clean edges after 3-5 weeks; noting clipper guard numbers keeps results consistent."
            },
            {
                "item": "Beard Trim & Shaping",
                "cycle_days": "14-28 days (2-4 weeks)",
                "why_it_fades": "Cheek/neck lines grow out evenly; maintaining preferred guard settings and stylist continuity saves explanation time."
            },
        ],
        "maid_vs_specialist": {
            "maid_or_diy_sufficient": [
                "Weekly sheet masks, simple body exfoliation scrubs, basic nail trimming/polish removal.",
            ],
            "specialist_recommended": [
                "Hygienic hot-waxing (Rica/roll-on with single-use cartridges), multi-step facials (O3+/Kanpeki), pedicure cuticle/heel care, and deep-tissue massage."
            ],
        },
        "scope_and_exemptions": {
            "typically_included": [
                "Single-use disposable sheets, sealed mono-dose sachets, therapist setup kit, and full post-session cleanup of bed/floor."
            ],
            "common_exemptions_and_addons": [
                "Complex precision hair coloring/chemical keratin straightening or layered salon styling (often safer at a studio).",
                "Specific branded peel-off masks or nail extensions unless explicitly selected in package."
            ],
            "scope_sizing_guidance": (
                "Verify exact brand kit name in your booking summary (e.g., O3+ vs. Kanpeki de-tan, Rica vs. honey wax) before session starts."
            ),
            "pre_visit_5min_checklist": [
                "Keep a clean bath towel, warm water access, and a nearby 3-pin power socket (for wax heater) ready.",
                "Clear a small space near natural light/bed and avoid heavy body lotion right before waxing."
            ],
        },
        "adjacent_90day_triggers": [
            "Day 30: Typical waxing, threading & facial cleanup check-in (book only if needed).",
            "Day 45: End of standard 30-45 day personal grooming & de-tan cycle.",
            "Day 60: Personal-care check-in: note preferred stylist/beautician & kit brand for easy future rebooking.",
        ],
        "structured_milestones": [
            (30, "Typical 30-day waxing, threading & facial cleanup check-in (book only if needed)."),
            (45, "End of standard 30-45 day personal grooming & de-tan cycle."),
            (60, "Mid-quarter personal grooming check-in & preferred-kit continuity note."),
            (75, "Optional pre-event/travel grooming check-in (if hair regrowth or skin dullness is noticeable)."),
            (90, "Quarterly personal-care & stylist continuity check-in."),
        ],
    },
}


def build_ics_calendar(events):
    """
    Generates a clean, standards-compliant .ics calendar string using Python stdlib only.
    Each event dict expects: {'days_from_now': int, 'title': str, 'description': str}
    Uses exact real future dates computed from today's local date.
    """
    now_utc = datetime.utcnow()
    dtstamp = now_utc.strftime("%Y%m%dT%H%M%SZ")
    today_date = datetime.now().date()

    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//UC HomeCare Companion//Post-Service Continuity Planner//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
    ]

    for ev in events:
        days = max(1, int(ev.get("days_from_now", 30)))
        event_date = today_date + timedelta(days=days)
        target_dt = datetime.combine(event_date, datetime.min.time()).replace(hour=10, minute=0, second=0)
        dtstart = target_dt.strftime("%Y%m%dT%H%M%S")
        dtend = (target_dt + timedelta(minutes=30)).strftime("%Y%m%dT%H%M%S")
        uid = f"{uuid.uuid4()}@homecare-companion.local"
        title = str(ev.get("title", "Home Care Check-In")).replace("\n", " ")
        desc = str(ev.get("description", "")).replace("\n", "\\n")

        lines.extend([
            "BEGIN:VEVENT",
            f"UID:{uid}",
            f"DTSTAMP:{dtstamp}",
            f"DTSTART:{dtstart}",
            f"DTEND:{dtend}",
            f"SUMMARY:{title}",
            f"DESCRIPTION:{desc}",
            "END:VEVENT",
        ])

    lines.append("END:VCALENDAR")
    return "\r\n".join(lines)


DRY_ELECTRONICS_KEYWORDS = [
    "tv", "television", "sony", "oled", "led tv", "qled", "screen repair", "microwave",
    "oven", "otg", "chimney", "induction", "mixer", "grinder", "toaster", "inverter",
    "ups", "stabilizer", "speaker", "monitor"
]

WET_APPLIANCE_KEYWORDS = [
    " ro ", "ro water", "purifier", "water filter", "washing machine", "washer", "geyser",
    "water heater", "dishwasher", "water dispenser", "spun filter", "sediment", "aquaguard",
    "kent"
]


def detect_appliance_subdomain(text):
    """Distinguishes dry electronics from wet/water-line appliances for Appliance Repair."""
    t = f" {str(text or '').lower()} "
    has_dry = any(k in t for k in DRY_ELECTRONICS_KEYWORDS)
    has_wet = any(k in t for k in WET_APPLIANCE_KEYWORDS)
    if has_dry and not has_wet:
        return "dry_electronics"
    if has_wet:
        return "wet_appliances"
    return "standard"
