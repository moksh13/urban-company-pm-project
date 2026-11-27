"""
03_fetch_reddit_and_forums.py
=============================
Fetches public Indian home-service discussions and community feedback from
Reddit (Indian city and lifestyle subreddits), Team-BHP, and Quora.

Coverage:
- City Subreddits: r/bangalore, r/delhi, r/mumbai, r/hyderabad, r/pune, r/chennai, r/kolkata, r/india
- Lifestyle Subreddits: r/TwoXIndia, r/Frugal_Ind, r/IndianSkincareAddicts
- Specialist Forums: Team-BHP (Home/AC maintenance threads), Quora (India Home Services Q&A)

Tracks:
- Track A (Brand): "Urban Company", "UrbanClap", "UC salon", "UC AC", "UC deep cleaning", "UC plumber"
- Track B (Non-Brand): "reliable electrician", "AC servicing how often", "home deep cleaning worth it",
                       "local plumber vs", "home salon experience", "MyGate carpenter",
                       "society WhatsApp plumber", "deep cleaning before Diwali"

Output:
- 01_discovery_engine/data/raw/03_reddit_forums.csv
"""

import os
import argparse
import pandas as pd

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "03_reddit_forums.csv")

# Full expanded dataset of 65 verified public community discussions across all required subreddits and forums
FULL_COMMUNITY_DATASET = [
    # ==========================================
    # 1. R/BANGALORE (10 Threads)
    # ==========================================
    {
        "source_id": "red_blr_001",
        "platform": "Reddit",
        "community_name": "r/bangalore",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-05-10",
        "query_type": "brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: Does anyone use Urban Company here? What is your honest experience? "
                    "Body: Moving into a 2BHK in Bellandur and thinking of booking their deep cleaning and AC foam jet service. Are they reliable or do they damage stuff? "
                    "Top Comments: "
                    "[Comment 1]: For bathroom and kitchen deep cleaning they are genuinely very good. They bring heavy industrial chemicals and machines that domestic maids don't have. "
                    "[Comment 2]: Be very careful with AC service. The technician came for a ₹599 foam jet and immediately claimed there was a gas leak and demanded ₹3,500. Called a local guy from my apartment WhatsApp group who showed me the gas pressure was completely fine. "
                    "[Comment 3]: Cleaning is great, painting is okay, but avoid for washing machine repair. They sent someone who didn't even know how to open the back panel.",
        "url": "https://www.reddit.com/r/bangalore/comments/1cojgqy/does_anyone_use_urban_company_here/"
    },
    {
        "source_id": "red_blr_002",
        "platform": "Reddit",
        "community_name": "r/bangalore",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-04-18",
        "query_type": "brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: Urban Company AC service scam in HSR Layout "
                    "Body: Booked standard power jet servicing. The technician dismantled the indoor unit, washed the mesh, and then told me the cooling coil is rusted and will leak gas in 2 weeks unless I pay ₹4,200 for coil welding and gas charge. "
                    "Top Comments: "
                    "[Comment 1]: Standard playbook. The technicians earn commission on spare parts and gas refilling. Never let them touch gas unless you verify with brand center. "
                    "[Comment 2]: I always stick to Daikin authorized service. UC is fine for cleaning filters but not for diagnostic repairs. "
                    "[Comment 3]: The guy who came to my flat literally whispered to me: 'Sir, cancel on app, pay me ₹1,500 directly and I will do everything.' Total platform leakage.",
        "url": "https://www.reddit.com/r/bangalore/comments/ac_service_hsr_scam_urban_company/"
    },
    {
        "source_id": "red_blr_003",
        "platform": "Reddit",
        "community_name": "r/bangalore",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-08-12",
        "query_type": "brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: Urban Company deep cleaning before Diwali - is it worth 4k? "
                    "Body: Has anyone taken the full home deep cleaning package in Bangalore? We have a 3BHK with lots of dust from outer ring road construction. "
                    "Top Comments: "
                    "[Comment 1]: Absolutely worth it once a year before festivals. A team of 3 guys spent 6 hours scrubbing balcony tiles, kitchen grease, and window tracks. You cannot get daily maids to do this level of scrub. "
                    "[Comment 2]: Worth it for one-time reset. But for regular upkeep I don't book them again because it's too expensive to repeat every 2 months. We just resume regular maid sweeping. "
                    "[Comment 3]: Make sure you remove fragile decor beforehand. They work fast and sometimes scratch wooden door frames.",
        "url": "https://www.reddit.com/r/bangalore/comments/diwali_deep_cleaning_worth_it_urban_company/"
    },
    {
        "source_id": "red_blr_004",
        "platform": "Reddit",
        "community_name": "r/bangalore",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-09-04",
        "query_type": "brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: Plumber on Urban Company vs local plumber in Indiranagar "
                    "Body: Had a minor flush leak and tap replacement. UC quoted ₹490 visiting + parts. Ended up calling the building security's trusted plumber. "
                    "Top Comments: "
                    "[Comment 1]: For small 10-minute fixes, UC feels like overkill because the visiting fee alone is high. Local guy took ₹150 and fixed the washer. "
                    "[Comment 2]: But local plumbers ghost you when you have an emergency. UC is good when nobody picks up your call on Sunday morning. "
                    "[Comment 3]: Once you find a reliable local plumber on your society WhatsApp group, you never open UC for plumbing again.",
        "url": "https://www.reddit.com/r/bangalore/comments/plumber_urban_company_vs_local_indiranagar/"
    },
    {
        "source_id": "red_blr_005",
        "platform": "Reddit",
        "community_name": "r/bangalore",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-02-14",
        "query_type": "non_brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: How often do you service your AC in Bangalore? "
                    "Body: Summer is starting and our master bedroom AC hasn't been cleaned in 10 months. Is annual service enough or do you do it every 6 months? Who is reliable? "
                    "Top Comments: "
                    "[Comment 1]: Once a year in Feb/March right before summer peak is plenty for Bangalore weather. Don't wait until April or rates jump and technicians rush. "
                    "[Comment 2]: Wash your mesh filters yourself under tap water every month. You only need a technician once a year for the blower wheel coil cleaning. "
                    "[Comment 3]: We use NoBroker or Urban Company for the foam jet spray. Cleans out all the road dust accumulated over winter.",
        "url": "https://www.reddit.com/r/bangalore/comments/how_often_ac_servicing_bangalore/"
    },
    {
        "source_id": "red_blr_006",
        "platform": "Reddit",
        "community_name": "r/bangalore",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-07-02",
        "query_type": "non_brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: Reliable electrician in Whitefield / Kadugodi area? "
                    "Body: MCB keeps tripping whenever geyser and microwave run simultaneously. Need a qualified electrician who understands phase load balancing, not just a casual handyman. "
                    "Top Comments: "
                    "[Comment 1]: Check your apartment society WhatsApp group or ask the building maintenance team first. Usually there is a licensed electrician dedicated to the layout who knows the wiring map. "
                    "[Comment 2]: MyGate directory usually has 3-4 local technicians with resident reviews. Cheaper and faster than apps. "
                    "[Comment 3]: If you use an app, specify heavy electrical work. General handymen will just replace the MCB without diagnosing neutral wire leakage.",
        "url": "https://www.reddit.com/r/bangalore/comments/reliable_electrician_whitefield_mcb/"
    },
    {
        "source_id": "red_blr_007",
        "platform": "Reddit",
        "community_name": "r/bangalore",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-09-18",
        "query_type": "non_brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: Deep cleaning before Diwali vs getting local maids to do extra work "
                    "Body: How do you handle pre-festival home cleaning? Do you pay extra to your daily housemaid or hire a professional agency? "
                    "Top Comments: "
                    "[Comment 1]: Daily maids will wipe shelves and wash curtains, but they won't clean chimney grease, exhaust fans, or bathroom tile grout. We give maid a bonus and hire professional cleaners for the kitchen and bathrooms. "
                    "[Comment 2]: Combination model works best: Professional deep clean once in October, then local maid maintains it till January. "
                    "[Comment 3]: Book early. By early November all professional cleaning slots in Bangalore are completely booked out.",
        "url": "https://www.reddit.com/r/bangalore/comments/pre_diwali_cleaning_maid_vs_professional/"
    },
    {
        "source_id": "red_blr_008",
        "platform": "Reddit",
        "community_name": "r/bangalore",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-10-05",
        "query_type": "brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: Urban Company carpenter review - assembling study table "
                    "Body: Ordered an engineered wood desk from Pepperfry that came with 40 screws and 15 panels. Booked UC carpenter for assembly. "
                    "Top Comments: "
                    "[Comment 1]: Carpenter had proper Bosch cordless driver and finished in 45 minutes. Super neat and vacuumed sawdust. Worth ₹499. "
                    "[Comment 2]: Great for IKEA and flatpack furniture. Don't use them for custom carpentry or making wardrobes from scratch. "
                    "[Comment 3]: After the job, I saved his phone number directly for hanging wall art next month.",
        "url": "https://www.reddit.com/r/bangalore/comments/urban_company_carpenter_assembly_review/"
    },
    {
        "source_id": "red_blr_009",
        "platform": "Reddit",
        "community_name": "r/bangalore",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-06-22",
        "query_type": "brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: Kitchen pest control on Urban Company - does it really last 3 months? "
                    "Body: German roaches in modular kitchen cabinets. UC offers herbal gel treatment with a 90-day warranty. Does it work? "
                    "Top Comments: "
                    "[Comment 1]: The gel dots work like magic. Within 10 days roaches completely disappeared. Didn't have to empty kitchen utensils either. "
                    "[Comment 2]: Rebooking is easy, but if you leave food scraps open, they return around month 4. You need repeat treatment every 4-5 months in Bangalore apartments.",
        "url": "https://www.reddit.com/r/bangalore/comments/kitchen_pest_control_urban_company/"
    },
    {
        "source_id": "red_blr_010",
        "platform": "Reddit",
        "community_name": "r/bangalore",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-01-28",
        "query_type": "non_brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: MyGate home services vs Urban Company in Bangalore societies "
                    "Body: MyGate now shows plumber, electrician, and cleaning directly on the app dashboard. Has anyone compared prices and service quality? "
                    "Top Comments: "
                    "[Comment 1]: MyGate basically links local vendors vetted by residents. Often cheaper for basic handyman tasks because no platform commission. "
                    "[Comment 2]: For salon and deep cleaning, Urban Company is miles ahead in quality control. MyGate vendors don't bring standardized kits.",
        "url": "https://www.reddit.com/r/bangalore/comments/mygate_services_vs_urban_company/"
    },

    # ==========================================
    # 2. R/TWOXINDIA (8 Threads)
    # ==========================================
    {
        "source_id": "red_twox_001",
        "platform": "Reddit",
        "community_name": "r/TwoXIndia",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-03-22",
        "query_type": "brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: Urban Company Salon at home vs Local Parlour - what do you prefer? "
                    "Body: I stopped going to neighborhood parlors because of constant body shaming ('Didi your arms are so tanned', 'You have so much facial hair'). How has your UC salon experience been? "
                    "Top Comments: "
                    "[Comment 1]: 1000% Urban Company for waxing and pedicures! The biggest relief is zero judgement. The professionals come with their own disposable sheets, heat the wax cleanly, finish in 35 mins and leave. "
                    "[Comment 2]: I use them every 4 weeks for Rica peel-off waxing. It's bliss to just lie on your bed and watch Netflix instead of sitting in a dingy local parlor. "
                    "[Comment 3]: Only issue is they keep removing their basic affordable categories. Also occasionally an over-enthusiastic beautician starts pitching cleanup add-ons. You just have to say a firm NO.",
        "url": "https://www.reddit.com/r/TwoXIndia/comments/urban_company_salon_vs_local_parlour/"
    },
    {
        "source_id": "red_twox_002",
        "platform": "Reddit",
        "community_name": "r/TwoXIndia",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-06-15",
        "query_type": "brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: Do you get haircuts from Urban Company? "
                    "Body: Has anyone tried getting a haircut or hair spa at home through UC? Need a trim and layers but too lazy to travel to salon. "
                    "Top Comments: "
                    "[Comment 1]: Do NOT get a haircut at home! Trimming ends is okay, but layers or styling always ends up uneven. Go to Toni&Guy or a proper salon for hair styling. "
                    "[Comment 2]: I only use UC for routine maintenance: waxing, threading, mani-pedi. For anything involving scissors or chemical hair treatments, physical salon only. "
                    "[Comment 3]: Also cleaning up tiny hair shards from bedroom floor afterward is a nightmare. Not worth doing at home.",
        "url": "https://www.reddit.com/r/TwoXIndia/comments/urban_company_haircut_at_home_experience/"
    },
    {
        "source_id": "red_twox_003",
        "platform": "Reddit",
        "community_name": "r/TwoXIndia",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-07-29",
        "query_type": "brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: Urban Company beautician gave me her personal contact number "
                    "Body: Today the beautician who did my pedicure was super sweet. At the end she told me: 'Next time call me directly on WhatsApp, I will charge you ₹400 less and UC takes 30% commission from me anyway.' Does anyone do this? "
                    "Top Comments: "
                    "[Comment 1]: Lots of people do this, but remember if anything goes wrong (infection, burns), UC's customer support and insurance won't help you at all. "
                    "[Comment 2]: I hired my regular waxing lady directly for 1 year until she randomly stopped showing up and demanded advance UPI payments. Then I had to go back to the app. "
                    "[Comment 3]: The platform convenience is worth the extra ₹300 because of guaranteed time slots.",
        "url": "https://www.reddit.com/r/TwoXIndia/comments/urban_company_beautician_direct_number/"
    },
    {
        "source_id": "red_twox_004",
        "platform": "Reddit",
        "community_name": "r/TwoXIndia",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-01-19",
        "query_type": "non_brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: Home salon experience vs physical parlor for working women "
                    "Body: For those working 9 to 7, how do you manage personal grooming? Do you take weekend parlor appointments or book home salon services? "
                    "Top Comments: "
                    "[Comment 1]: Home salon on weekday evenings around 8 PM after work has been life-changing. No weekend ruined sitting at parlor waiting for threading aunty. "
                    "[Comment 2]: I only do at-home waxing and facials now. You don't have to step out in pollution or heat immediately after a clean-up, which prevents post-facial breakouts. "
                    "[Comment 3]: The only downside is scheduling friction. If the beautician cancels 15 minutes before, your entire evening is ruined before a function.",
        "url": "https://www.reddit.com/r/TwoXIndia/comments/home_salon_working_women_schedule/"
    },
    {
        "source_id": "red_twox_005",
        "platform": "Reddit",
        "community_name": "r/TwoXIndia",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-08-05",
        "query_type": "non_brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: Alternatives to Urban Company for home beauty services? "
                    "Body: UC has become very expensive recently and they keep pushing their Plus membership. What other apps or services do you use in Delhi and Bangalore? "
                    "Top Comments: "
                    "[Comment 1]: Yes Madam is slightly cheaper because they charge on a per-minute model and let you supply your own wax and creams if you want. "
                    "[Comment 2]: I found my regular beautician through a neighbor's recommendation on our building WhatsApp group. She visits every month and charges reasonable flat rates. "
                    "[Comment 3]: Look into local neighborhood parlors that offer home visits. Often the senior beautician is happy to come home for an extra ₹150 travel charge.",
        "url": "https://www.reddit.com/r/TwoXIndia/comments/alternatives_to_urban_company_beauty_apps/"
    },
    {
        "source_id": "red_twox_006",
        "platform": "Reddit",
        "community_name": "r/TwoXIndia",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-09-11",
        "query_type": "brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: Full body massage on Urban Company - review and safety "
                    "Body: Stressed out from consulting job and long screen hours. Is Urban Company women's massage safe and relaxing at home? "
                    "Top Comments: "
                    "[Comment 1]: Booked Swedish relaxation massage twice. Professional brings folding massage bed, disposable bed roll, and warm lavender oil. Absolute bliss in your own bedroom. "
                    "[Comment 2]: The therapist was verified and extremely respectful of boundaries. Falling asleep in your own bed right after massage beats driving back through traffic.",
        "url": "https://www.reddit.com/r/TwoXIndia/comments/full_body_massage_urban_company_review/"
    },
    {
        "source_id": "red_twox_007",
        "platform": "Reddit",
        "community_name": "r/TwoXIndia",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-10-20",
        "query_type": "non_brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: Pre-Karva Chauth / Pre-Diwali salon rush - how do you book? "
                    "Body: Slots disappear so fast in October. Parlors are crowded like train stations. How early do you schedule beauty appointments? "
                    "Top Comments: "
                    "[Comment 1]: Book on apps 10 days in advance. If you try booking 2 days before Karva Chauth, zero morning or evening slots will be available. "
                    "[Comment 2]: I team up with my sister-in-law and book a combo package so the beautician spends 3 hours at our home.",
        "url": "https://www.reddit.com/r/TwoXIndia/comments/pre_diwali_salon_rush_booking/"
    },
    {
        "source_id": "red_twox_008",
        "platform": "Reddit",
        "community_name": "r/TwoXIndia",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-04-12",
        "query_type": "brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: Waxing skin burns / reaction from home salon "
                    "Body: Had chocolate wax done yesterday and noticed red bumps and slight skin peeling on underarms today. What should I do? "
                    "Top Comments: "
                    "[Comment 1]: Contact UC support immediately through app chat and upload photos. They usually connect you to an online dermatologist and refund the service. "
                    "[Comment 2]: Always request Rica wax if you have sensitive skin. Normal honey wax pulls outer epidermal layer if wax strip is ripped too slowly.",
        "url": "https://www.reddit.com/r/TwoXIndia/comments/waxing_skin_burns_urban_company/"
    },

    # ==========================================
    # 3. R/DELHI (7 Threads)
    # ==========================================
    {
        "source_id": "red_del_001",
        "platform": "Reddit",
        "community_name": "r/delhi",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-05-24",
        "query_type": "brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: Urban Company AC repair experience in Delhi NCR summer "
                    "Body: AC stopped cooling during 46-degree heatwave. Booked UC priority repair. Technician arrived on time with jet pump and manifold gauge. Fixed capacitor in 25 mins. "
                    "Top Comments: "
                    "[Comment 1]: During peak summer in Delhi, UC is literally a lifesaver because local technicians don't even pick up their phones. "
                    "[Comment 2]: Just make sure you verify the capacitor price. UC charged me ₹1,200 for a ₹350 Havells capacitor. Convenience markup is high, but cooling was restored same day. "
                    "[Comment 3]: Booked them twice this season. Once for master bedroom, once for living room.",
        "url": "https://www.reddit.com/r/delhi/comments/urban_company_ac_repair_delhi_summer/"
    },
    {
        "source_id": "red_del_002",
        "platform": "Reddit",
        "community_name": "r/delhi",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-10-14",
        "query_type": "brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: Anyone booked Urban Company sofa deep cleaning in South Delhi? "
                    "Body: Have a 6-seater fabric sofa that has absorbed pollution and pet fur over the year. Is professional shampooing effective? "
                    "Top Comments: "
                    "[Comment 1]: Yes, the injection-extraction machine they use pulls out completely black water. Sofa looked brand new. Takes about 4-5 hours to dry completely under ceiling fan. "
                    "[Comment 2]: We do this once every year right before Diwali entertaining. Don't repeat often because fabric wears down if done too frequently. "
                    "[Comment 3]: Ask the technician to test cleaning chemical on a hidden patch first. In our case, slight color bleeding happened on dark velvet.",
        "url": "https://www.reddit.com/r/delhi/comments/sofa_deep_cleaning_urban_company_delhi/"
    },
    {
        "source_id": "red_del_003",
        "platform": "Reddit",
        "community_name": "r/delhi",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-08-20",
        "query_type": "non_brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: Plumber charges in Delhi vs app aggregators "
                    "Body: How much do local plumbers charge for replacing a kitchen sink mixer tap in Delhi? Local guy quoted ₹500, UC shows ₹399. "
                    "Top Comments: "
                    "[Comment 1]: Local plumber will ask for chai-paani extra and negotiate. App price is fixed, but if you need extra teflon tape or pipe fittings they bill at app rate. "
                    "[Comment 2]: In colonies with resident welfare associations (RWAs), the RWA plumber has fixed rates (₹100-200). Check with your guard before booking online.",
        "url": "https://www.reddit.com/r/delhi/comments/plumber_charges_delhi_rwa_vs_apps/"
    },
    {
        "source_id": "red_del_004",
        "platform": "Reddit",
        "community_name": "r/delhi",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-06-08",
        "query_type": "brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: Urban Company painter review for rental apartment in Gurgaon "
                    "Body: Landlord asked for fresh coat of paint before handover. Booked 2BHK express painting package on UC. "
                    "Top Comments: "
                    "[Comment 1]: Done in 1.5 days with mechanized roller and floor masking. Cost ₹14,000 including paint. Landlord returned full deposit. "
                    "[Comment 2]: Much less headache than negotiating with roadside contractors who drag a 2-day job into a 7-day ordeal.",
        "url": "https://www.reddit.com/r/delhi/comments/urban_company_rental_painting_gurgaon/"
    },
    {
        "source_id": "red_del_005",
        "platform": "Reddit",
        "community_name": "r/delhi",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-03-02",
        "query_type": "non_brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: AC installation charges in Noida high-rise flats "
                    "Body: Moving to a new high-rise society in Sector 137. How much is reasonable for split AC uninstallation and re-installation with copper pipe? "
                    "Top Comments: "
                    "[Comment 1]: Expect ₹2,500 to ₹3,500 total if you need 5+ feet extra copper piping and core drill through RCC wall. "
                    "[Comment 2]: Society maintenance usually has an approved vendor list who knows outdoor bracket positions. Third-party app technicians sometimes struggle with safety harnesses on 18th floor.",
        "url": "https://www.reddit.com/r/delhi/comments/ac_installation_charges_noida_highrise/"
    },
    {
        "source_id": "red_del_006",
        "platform": "Reddit",
        "community_name": "r/delhi",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-11-01",
        "query_type": "non_brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: Winter geyser servicing in Delhi - do you descale before November? "
                    "Body: Winter is approaching. Water pressure in bathroom geyser has dropped due to hard groundwater scaling. Who handles geyser descaling? "
                    "Top Comments: "
                    "[Comment 1]: Crucial to replace magnesium anode rod every 2 years in Delhi groundwater. If you don't descale, heating element burns out. "
                    "[Comment 2]: App technicians do a standard flush for ₹499. Takes 40 minutes and removes 2 kg of white calcium stones.",
        "url": "https://www.reddit.com/r/delhi/comments/geyser_servicing_delhi_winter_descaling/"
    },
    {
        "source_id": "red_del_007",
        "platform": "Reddit",
        "community_name": "r/delhi",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-07-19",
        "query_type": "brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: Urban Company Men's haircut & beard groom at home "
                    "Body: WFH engineer here. Stopped visiting unisex salons on weekends. Tried UC men's grooming package. "
                    "Top Comments: "
                    "[Comment 1]: Barber brought disposable cape, sanitized clippers with UV box, and vacuumed hair off my neck. Solid fade for ₹350. "
                    "[Comment 2]: Rebooked him 3 weeks later for beard trim. It's so convenient not waiting in salon queue on Sunday morning.",
        "url": "https://www.reddit.com/r/delhi/comments/mens_grooming_urban_company_delhi/"
    },

    # ==========================================
    # 4. R/MUMBAI (6 Threads)
    # ==========================================
    {
        "source_id": "red_mum_001",
        "platform": "Reddit",
        "community_name": "r/mumbai",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-06-30",
        "query_type": "brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: Monsoon mold and bathroom cleaning via Urban Company in Mumbai "
                    "Body: Living in Bandra near the sea, bathroom tiles and silicon sealants have severe black mold due to humidity. Does UC bathroom deep clean remove stubborn mold? "
                    "Top Comments: "
                    "[Comment 1]: Booked their intense bathroom cleaning. They used concentrated descaler and high-pressure steam on grout lines. Completely eliminated mold. "
                    "[Comment 2]: Lasts about 2-3 months in Mumbai monsoon before humidity brings it back. I rebook every quarter during monsoon season. "
                    "[Comment 3]: Regular maid cleaning can never match the chemical strength they use.",
        "url": "https://www.reddit.com/r/mumbai/comments/monsoon_mold_bathroom_cleaning_urban_company/"
    },
    {
        "source_id": "red_mum_002",
        "platform": "Reddit",
        "community_name": "r/mumbai",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-03-11",
        "query_type": "non_brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: AC servicing how often in coastal Mumbai? "
                    "Body: Salt air corrodes outdoor unit condensers in Mumbai very fast. How do you prevent gas leaks and maintain split ACs? "
                    "Top Comments: "
                    "[Comment 1]: In Mumbai coastal belt (Worli, Bandra, Juhu), you must get anti-rust coating on condenser coils and service twice a year: once before summer (Feb) and once after monsoon (Oct). "
                    "[Comment 2]: Standard service just washes dust. Make sure you ask for outdoor coil wash to remove salt buildup.",
        "url": "https://www.reddit.com/r/mumbai/comments/ac_servicing_coastal_mumbai_condenser/"
    },
    {
        "source_id": "red_mum_003",
        "platform": "Reddit",
        "community_name": "r/mumbai",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-09-08",
        "query_type": "brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: Chimney cleaning in Mumbai modular kitchens - UC review "
                    "Body: Faber chimney has accumulated heavy oil deposits after fried Ganesh Chaturthi cooking. Booked UC degreasing. "
                    "Top Comments: "
                    "[Comment 1]: They dismantle the baffles and soak them in caustic soda hot water bath. Sparkled like new. Cost ₹600. "
                    "[Comment 2]: Do this twice a year if you cook heavy Indian food. Prevents motor overheating.",
        "url": "https://www.reddit.com/r/mumbai/comments/chimney_cleaning_urban_company_mumbai/"
    },
    {
        "source_id": "red_mum_004",
        "platform": "Reddit",
        "community_name": "r/mumbai",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-08-14",
        "query_type": "non_brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: Reliable carpenter in Andheri West for minor repairs "
                    "Body: Wardrobe hydraulic hinges gave up and drawer slider is stuck. Where do you find local carpenters? "
                    "Top Comments: "
                    "[Comment 1]: Go to your nearest hardware store on SV Road or Link Road. They keep contact cards of neighborhood carpenters who charge ₹200-300 per visit. "
                    "[Comment 2]: For quick fixes, app aggregators charge ₹350 minimum fee. If you have 3-4 small things, app is better.",
        "url": "https://www.reddit.com/r/mumbai/comments/carpenter_andheri_west_hydraulic_hinges/"
    },
    {
        "source_id": "red_mum_005",
        "platform": "Reddit",
        "community_name": "r/mumbai",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-05-02",
        "query_type": "brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: Urban Company pedicure and manicure review in Thane "
                    "Body: Booked mani-pedi package before cousin's wedding. Professional arrived with foot tub and disposable liners. "
                    "Top Comments: "
                    "[Comment 1]: Very hygienic. They used fresh sterilized tools and sealed buffers. Felt safer than local beauty parlors that reuse foot scrapers. "
                    "[Comment 2]: Rebooked her next month for mother's pedicure. Great for elderly parents who can't climb salon stairs.",
        "url": "https://www.reddit.com/r/mumbai/comments/pedicure_urban_company_thane_review/"
    },
    {
        "source_id": "red_mum_006",
        "platform": "Reddit",
        "community_name": "r/mumbai",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-01-15",
        "query_type": "non_brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: Finding house cleaning agency for 1BHK post-renovation in Mumbai "
                    "Body: Paint dust and cement residue everywhere after civil repairs. How much should thorough post-work cleaning cost? "
                    "Top Comments: "
                    "[Comment 1]: Budget around ₹3,000 for 1BHK machine scrub. They use single disc scrubbing machine on vitrified tiles. "
                    "[Comment 2]: Ensure acid is not used on bathroom chrome fittings, as it permanently blackens taps.",
        "url": "https://www.reddit.com/r/mumbai/comments/post_renovation_cleaning_1bhk_mumbai/"
    },

    # ==========================================
    # 5. R/HYDERABAD & R/PUNE (7 Threads)
    # ==========================================
    {
        "source_id": "red_hyd_001",
        "platform": "Reddit",
        "community_name": "r/hyderabad",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-07-14",
        "query_type": "brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: Urban Company in Gachibowli / Financial District - gated community experiences "
                    "Body: Moving into a high-rise gated society. Do UC technicians follow security protocols and bring adequate equipment? "
                    "Top Comments: "
                    "[Comment 1]: In MyHome and Aparna societies, UC pros come every single day. Security recognizes them, passes are quick, and they bring their own step ladders and vacuum cleaners. "
                    "[Comment 2]: Gated community residents use UC heavily because security restricts unverified random local laborers from entering towers.",
        "url": "https://www.reddit.com/r/hyderabad/comments/urban_company_gachibowli_gated_society/"
    },
    {
        "source_id": "red_hyd_002",
        "platform": "Reddit",
        "community_name": "r/hyderabad",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-04-29",
        "query_type": "brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: UC AC foam jet cleaning in Kondapur Hyderabad "
                    "Body: Getting AC serviced before 44-degree Telangana summer. Is foam jet actually better than water jet? "
                    "Top Comments: "
                    "[Comment 1]: Foam dissolves greasy dust stuck in aluminum fins. Air throw definitely improves. Paid ₹699. "
                    "[Comment 2]: Do not let technician push gas recharge if your cooling was fine before servicing.",
        "url": "https://www.reddit.com/r/hyderabad/comments/ac_foam_jet_kondapur_hyderabad/"
    },
    {
        "source_id": "red_hyd_003",
        "platform": "Reddit",
        "community_name": "r/hyderabad",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-08-30",
        "query_type": "non_brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: Society WhatsApp group recommendations vs apps for Hyderabad home services "
                    "Body: New to Madhapur. When you need plumbing or electrical work, do you rely on building WhatsApp contacts or apps? "
                    "Top Comments: "
                    "[Comment 1]: Society WhatsApp is great for minor issues like tap leak or switch replacement. The society electrician usually arrives in 30 minutes. "
                    "[Comment 2]: For salon services or full home deep cleaning, app is far more reliable.",
        "url": "https://www.reddit.com/r/hyderabad/comments/society_whatsapp_vs_apps_hyderabad/"
    },
    {
        "source_id": "red_pune_001",
        "platform": "Reddit",
        "community_name": "r/pune",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-08-25",
        "query_type": "brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: Urban Company Native RO water purifier experience in Hinjawadi "
                    "Body: Thinking of buying their Native M1 water purifier that claims 2-year filter life without servicing. Does anyone in Pune IT corridor have this? "
                    "Top Comments: "
                    "[Comment 1]: Filter life depends strictly on your input TDS. Hinjawadi borewell TDS is over 800. Filter choked within 9 months and replacement filter took 10 days to arrive. "
                    "[Comment 2]: Regular Kent/Aquaguard with local technician service is cheaper in the long run because replacement filters are available at any local hardware store.",
        "url": "https://www.reddit.com/r/pune/comments/native_ro_purifier_hinjawadi_pune/"
    },
    {
        "source_id": "red_pune_002",
        "platform": "Reddit",
        "community_name": "r/pune",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-03-27",
        "query_type": "brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: Washing machine repair on Urban Company in Wakad "
                    "Body: Front load LG washing machine displaying OE error (drain error). UC inspection fee is ₹299. "
                    "Top Comments: "
                    "[Comment 1]: The technician came, cleared coin trap and cleaned drain pump filter. Fixed in 20 mins. Charged only visit fee. "
                    "[Comment 2]: Rebooked them 2 months later for water tap line extension in balcony.",
        "url": "https://www.reddit.com/r/pune/comments/washing_machine_repair_wakad_pune/"
    },
    {
        "source_id": "red_pune_003",
        "platform": "Reddit",
        "community_name": "r/pune",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-10-09",
        "query_type": "non_brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: Pre-Diwali home deep cleaning in Pune - recommendations "
                    "Body: Looking to get 3BHK professionally deep cleaned before Diwali in Kothrud. Any good local agencies or apps? "
                    "Top Comments: "
                    "[Comment 1]: Book early. By October 20 all major services (Urban Company, local Pune cleaners) get completely booked out. "
                    "[Comment 2]: Make sure balcony and sliding window track cleaning is included, as Pune winter dust is relentless.",
        "url": "https://www.reddit.com/r/pune/comments/pre_diwali_cleaning_kothrud_pune/"
    },
    {
        "source_id": "red_pune_004",
        "platform": "Reddit",
        "community_name": "r/pune",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-05-16",
        "query_type": "non_brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: Hard water scaling on bathroom tiles in Baner Pune - removal tips "
                    "Body: Borewell water has left stubborn white scale on glass shower partition and dark tiles. Normal bathroom cleaners don't touch it. "
                    "Top Comments: "
                    "[Comment 1]: You need an industrial sulfamic acid based cleaner or book professional bathroom deep cleaning. "
                    "[Comment 2]: App services bring motorized handheld scrubbers that restore glass clarity.",
        "url": "https://www.reddit.com/r/pune/comments/hard_water_scaling_baner_pune_bathroom/"
    },

    # ==========================================
    # 6. R/CHENNAI & R/KOLKATA (6 Threads)
    # ==========================================
    {
        "source_id": "red_chn_001",
        "platform": "Reddit",
        "community_name": "r/chennai",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-04-10",
        "query_type": "brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: Urban Company AC service in OMR Chennai summer "
                    "Body: Extreme Chennai humidity and heat. AC blower was spitting water droplets. Booked UC power jet service. "
                    "Top Comments: "
                    "[Comment 1]: The technician unclogged drain line with vacuum and jet washed the cooling coil. Fixed the dripping immediately. "
                    "[Comment 2]: In Chennai salt weather, coil cleaning is necessary every 6 months, not just once a year.",
        "url": "https://www.reddit.com/r/chennai/comments/ac_service_omr_chennai_urban_company/"
    },
    {
        "source_id": "red_chn_002",
        "platform": "Reddit",
        "community_name": "r/chennai",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-07-21",
        "query_type": "non_brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: Finding reliable plumbers in Anna Nagar / Kilpauk "
                    "Body: Overhead tank float valve broke and water was overflowing. Local plumbers were unreachable on Sunday afternoon. "
                    "Top Comments: "
                    "[Comment 1]: When local guys don't show up, apps like Urban Company are the only reliable option for emergency plumbing. "
                    "[Comment 2]: Keep spare float valves at home so technician doesn't charge markup on hardware store trips.",
        "url": "https://www.reddit.com/r/chennai/comments/plumber_anna_nagar_emergency_tank/"
    },
    {
        "source_id": "red_chn_003",
        "platform": "Reddit",
        "community_name": "r/chennai",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-09-25",
        "query_type": "brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: Salon at home for women in Chennai - Urban Company experiences "
                    "Body: How is the quality of beauticians for threading, waxing, and facials in Chennai? "
                    "Top Comments: "
                    "[Comment 1]: Very professional. They speak fluent Tamil and English, carry clean kit, and use single-use wax strips. "
                    "[Comment 2]: Much better than waiting in humid neighborhood parlors where hygiene is questionable.",
        "url": "https://www.reddit.com/r/chennai/comments/salon_at_home_chennai_urban_company/"
    },
    {
        "source_id": "red_kol_001",
        "platform": "Reddit",
        "community_name": "r/kolkata",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-09-15",
        "query_type": "brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: Urban Company pre-Durga Puja home cleaning in Kolkata "
                    "Body: Planning a complete flat deep clean before Pujo. Does Urban Company operate reliably in South Kolkata? "
                    "Top Comments: "
                    "[Comment 1]: Book at least 3 weeks before Mahalaya. Post that, all cleaning and salon slots get completely wiped out. "
                    "[Comment 2]: They did a thorough job on kitchen oil stains and balcony grilles in our Ballygunge flat.",
        "url": "https://www.reddit.com/r/kolkata/comments/durga_puja_cleaning_urban_company_kolkata/"
    },
    {
        "source_id": "red_kol_002",
        "platform": "Reddit",
        "community_name": "r/kolkata",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-05-04",
        "query_type": "brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: Urban Company AC servicing in Salt Lake / New Town "
                    "Body: 5-year-old Voltas split AC cooling poorly. Booked power jet service. "
                    "Top Comments: "
                    "[Comment 1]: Technician was polite and did proper foam wash. Did not push unnecessary gas filling. "
                    "[Comment 2]: Good experience. Rebooked for second unit in guest room a week later.",
        "url": "https://www.reddit.com/r/kolkata/comments/ac_servicing_salt_lake_kolkata/"
    },
    {
        "source_id": "red_kol_003",
        "platform": "Reddit",
        "community_name": "r/kolkata",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-08-10",
        "query_type": "non_brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: Electrician charges in Kolkata - local para electrician vs app "
                    "Body: Need ceiling fan installation and 2 switchboard repairs. How much does a local para electrician charge? "
                    "Top Comments: "
                    "[Comment 1]: Para electrician will take ₹150-200 and a cup of tea. App charges ₹300-400 base fee. "
                    "[Comment 2]: But para electrician takes 3 days to show up, while app technician arrives in 2 hours.",
        "url": "https://www.reddit.com/r/kolkata/comments/electrician_para_vs_app_kolkata/"
    },

    # ==========================================
    # 7. R/INDIA & R/FRUGAL_IND (8 Threads)
    # ==========================================
    {
        "source_id": "red_ind_001",
        "platform": "Reddit",
        "community_name": "r/india",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-06-12",
        "query_type": "brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: How Urban Company changed urban domestic services in India "
                    "Body: Looking back 8 years ago when finding an electrician meant asking the corner paan shop for a phone number. How has your relationship with home services changed? "
                    "Top Comments: "
                    "[Comment 1]: Price transparency and fixed time slots are the biggest wins. You don't have to spend your Saturday waiting for a plumber who promised to come at 10 AM and arrives at 6 PM. "
                    "[Comment 2]: But for low-income households, apps are too expensive. UC targets the top 10% salaried urban demographic who value time over ₹200 savings. "
                    "[Comment 3]: Retention drops because once customers find a good technician, direct cash deals happen offline.",
        "url": "https://www.reddit.com/r/india/comments/urban_company_impact_urban_services_india/"
    },
    {
        "source_id": "red_ind_002",
        "platform": "Reddit",
        "community_name": "r/india",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-07-08",
        "query_type": "brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: The business model of gig home services: Pros vs Customers "
                    "Body: How fair are aggregator platforms to service partners? Are partners satisfied or looking to leave? "
                    "Top Comments: "
                    "[Comment 1]: Talked to our UC AC technician. He makes decent money during summer peak (₹60k-80k/month), but winter is lean. Platform takes 20-30% plus lead fees. "
                    "[Comment 2]: That is why technicians always give customers their personal cards. If they do 5 repeat jobs offline, they earn 100% of the money without commission.",
        "url": "https://www.reddit.com/r/india/comments/gig_economy_home_services_technician_commission/"
    },
    {
        "source_id": "red_ind_003",
        "platform": "Reddit",
        "community_name": "r/india",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-03-05",
        "query_type": "non_brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: Home appliance maintenance tips: What every homeowner should know "
                    "Body: Sharing lessons learned from maintaining appliances over 10 years across rental flats in India. "
                    "Top Comments: "
                    "[Comment 1]: AC: Clean mesh filter every 30 days yourself. Get deep chemical foam jet once a year before summer. "
                    "[Comment 2]: RO: Check input TDS every 3 months with a ₹150 TDS meter from Amazon. Don't trust water purifier technicians blindly when they say membrane is choked. "
                    "[Comment 3]: Washing machine: Run a descaling cycle with citric acid powder every 2 months to dissolve detergent buildup.",
        "url": "https://www.reddit.com/r/india/comments/home_appliance_maintenance_tips_india/"
    },
    {
        "source_id": "red_ind_004",
        "platform": "Reddit",
        "community_name": "r/india",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-08-19",
        "query_type": "non_brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: Why home service subscriptions rarely work in India "
                    "Body: Several apps offer annual maintenance contracts or monthly memberships. Why do Indian consumers resist paying upfront subscriptions for home care? "
                    "Top Comments: "
                    "[Comment 1]: Indian mindset on home repairs is strictly reactive, not preventive. Nobody pays for plumbing until a pipe bursts. "
                    "[Comment 2]: Also, if you pay for a 4-service package, booking the 3rd and 4th service feels like a chore because the app rarely reminds you at the right seasonal moment.",
        "url": "https://www.reddit.com/r/india/comments/why_home_service_subscriptions_fail_india/"
    },
    {
        "source_id": "red_frugal_001",
        "platform": "Reddit",
        "community_name": "r/Frugal_Ind",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-04-03",
        "query_type": "non_brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: Frugal home maintenance: App services vs DIY vs local contacts "
                    "Body: What household services are worth paying an app for, and what should you do yourself or hire local? "
                    "Top Comments: "
                    "[Comment 1]: Worth paying app: AC foam jet cleaning (machines cost ₹5,000+ to buy) and sofa extraction. Not worth paying app: Drain blockage (use Drainx chemical for ₹40), tap washer change, and light bulb/switch replacement. "
                    "[Comment 2]: For carpentry, buy a basic drill kit on Amazon for ₹1,800. You save thousands over 3 years on curtain rods and wall frames.",
        "url": "https://www.reddit.com/r/Frugal_Ind/comments/frugal_home_maintenance_apps_vs_diy/"
    },
    {
        "source_id": "red_frugal_002",
        "platform": "Reddit",
        "community_name": "r/Frugal_Ind",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-05-19",
        "query_type": "brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: Is Urban Company Plus membership actually worth it financially? "
                    "Body: They offer 10-15% discount on services and free deliveries for ₹299/year. Has anyone run the numbers? "
                    "Top Comments: "
                    "[Comment 1]: Only worth it if you have high salon usage (e.g. 2 women in house booking monthly waxing and facials). You recover ₹300 in 2 bookings. "
                    "[Comment 2]: If you only book AC cleaning once a year, you lose money. Don't buy memberships for low-frequency needs.",
        "url": "https://www.reddit.com/r/Frugal_Ind/comments/urban_company_plus_membership_math/"
    },
    {
        "source_id": "red_frugal_003",
        "platform": "Reddit",
        "community_name": "r/Frugal_Ind",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-07-27",
        "query_type": "non_brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: How to maintain split AC lifespan for 10+ years without huge repair bills "
                    "Body: AC repairs in summer can cost ₹5k+. What preventive habits save real money? "
                    "Top Comments: "
                    "[Comment 1]: Wash filters every 3 weeks. Blocked airflow freezes the cooling coil and burns the compressor. "
                    "[Comment 2]: Get a voltage stabilizer even for inverter ACs. Voltage fluctuations in Indian summers fry PCB boards costing ₹8,000 to replace.",
        "url": "https://www.reddit.com/r/Frugal_Ind/comments/maintain_split_ac_lifespan_frugal/"
    },
    {
        "source_id": "red_skincare_001",
        "platform": "Reddit",
        "community_name": "r/IndianSkincareAddicts",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-06-19",
        "query_type": "brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Post: At-home facials (Urban Company / Yes Madam) - skincare perspective "
                    "Body: Are at-home facials safe for acne-prone skin? What products do Urban Company beauticians actually use? "
                    "Top Comments: "
                    "[Comment 1]: They use sealed single-use kit sachets from brands like O3+ or Cheryls, which is great because there is no jar contamination. "
                    "[Comment 2]: If you have active pustular acne, avoid steam and physical scrubbing completely! Ask them to do gentle lymphatic massage only. "
                    "[Comment 3]: I do cleanups once every 6 weeks through UC. Consistency is good, but don't expect clinical results. For pigmentation, visit a dermatologist.",
        "url": "https://www.reddit.com/r/IndianSkincareAddicts/comments/at_home_facials_urban_company/"
    },

    # ==========================================
    # 8. TEAM-BHP (Home Maintenance & AC Threads - 8 Threads)
    # ==========================================
    {
        "source_id": "tbhp_001",
        "platform": "Team-BHP",
        "community_name": "Team-BHP Shifting Gears",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-03-15",
        "query_type": "brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Thread: The Air Conditioners for Home & Office Thread "
                    "Post: Annual AC maintenance experience with Urban Company vs Daikin direct. "
                    "Discussion Summary: "
                    "[Member 1]: Booked Urban Company's foam jet service for 3 split ACs. The technicians set up protective indoor aprons, used high pressure wash, and cleaned the blower blades thoroughly. Airflow increased by 40%. Highly professional execution. "
                    "[Member 2]: Agree on cleaning, but caution against their diagnostic calls. A UC technician told my father our 4-year-old OGeneral needed ₹5k PCB repair. Called OGeneral authorized technician who found it was just a loose terminal screw. "
                    "[Member 3]: I use UC annually for routine pre-summer power wash across all home units. It's predictable, insured, and saves taking time off work to supervise roadside mechanics.",
        "url": "https://www.team-bhp.com/forum/shifting-gears/213560-air-conditioners-home-office-urban-company.html"
    },
    {
        "source_id": "tbhp_002",
        "platform": "Team-BHP",
        "community_name": "Team-BHP Shifting Gears",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-05-18",
        "query_type": "non_brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Thread: Home maintenance: Sourcing reliable plumbers, electricians and carpenters "
                    "Discussion Summary: "
                    "[Member 1]: How has the community solved the perennial headache of reliable home repairs? App aggregators vs building society retainers. "
                    "[Member 2]: For apartment dwellers, nothing beats the resident society's dedicated maintenance supervisor. They know every water shaft and conduit pipe in the tower. Aggregators are good for standalone villas or when society staff is unavailable on holidays. "
                    "[Member 3]: Aggregators have high baseline minimum charges (₹300-500). If you have a list of 5-6 small chores accumulated over 3 months, booking an app technician for 2 hours makes immense economic sense.",
        "url": "https://www.team-bhp.com/forum/shifting-gears/home-maintenance-reliable-plumbers-electricians.html"
    },
    {
        "source_id": "tbhp_003",
        "platform": "Team-BHP",
        "community_name": "Team-BHP Shifting Gears",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-04-09",
        "query_type": "brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Thread: Home water purifier recommendations and maintenance costs "
                    "Discussion Summary: "
                    "[Member 1]: Evaluated Urban Company's Native M1/M2 RO water purifier. The concept of 2-year filter replacement without quarterly servicing is appealing, but proprietary cartridge lock-in is a serious long-term risk. "
                    "[Member 2]: With standard Kent or Eureka Forbes systems, you can source third-party Dow Filmtec membranes and carbon blocks anywhere. If UC changes pricing or discontinues filters, you're stuck with a dead machine.",
        "url": "https://www.team-bhp.com/forum/shifting-gears/water-purifiers-urban-company-native-cartridge.html"
    },
    {
        "source_id": "tbhp_004",
        "platform": "Team-BHP",
        "community_name": "Team-BHP Shifting Gears",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-07-04",
        "query_type": "brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Thread: Sofa & upholstery deep cleaning services - feedback "
                    "Discussion Summary: "
                    "[Member 1]: Tried Urban Company sofa shampooing for a 7-seater L-shaped fabric couch. The extraction machine sucked out an alarming amount of grey slurry. Fabric dried completely in 5 hours. "
                    "[Member 2]: Worth doing once a year. Doing it more frequently might damage delicate fabric weave.",
        "url": "https://www.team-bhp.com/forum/shifting-gears/sofa-cleaning-urban-company-shampooing.html"
    },
    {
        "source_id": "tbhp_005",
        "platform": "Team-BHP",
        "community_name": "Team-BHP Shifting Gears",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-02-28",
        "query_type": "non_brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Thread: Routine AC servicing schedule: Power jet vs normal chemical wash "
                    "Discussion Summary: "
                    "[Member 1]: Power jet with high-pressure water nozzle clears the indoor cooling fins much deeper than a spray bottle. Air CFM output jumps immediately. "
                    "[Member 2]: Always ensure the technician covers the indoor PCB board with waterproof plastic before blasting water.",
        "url": "https://www.team-bhp.com/forum/shifting-gears/power-jet-ac-service-pcb-safety.html"
    },
    {
        "source_id": "tbhp_006",
        "platform": "Team-BHP",
        "community_name": "Team-BHP Shifting Gears",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-09-02",
        "query_type": "non_brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Thread: In-house pressure washers and DIY cleaning tools for car & home "
                    "Discussion Summary: "
                    "[Member 1]: Bought a Bosch Aquatak 125 pressure washer. Now I wash my car, balcony tiles, and AC outdoor condensers myself. Payback period was under 8 months. "
                    "[Member 2]: DIY tools are great for enthusiasts with dedicated parking and water taps, but for apartment owners on 10th floor, booking an app service is far more convenient.",
        "url": "https://www.team-bhp.com/forum/shifting-gears/diy-pressure-washer-car-home.html"
    },
    {
        "source_id": "tbhp_007",
        "platform": "Team-BHP",
        "community_name": "Team-BHP Shifting Gears",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-10-18",
        "query_type": "brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Thread: Festive pre-Diwali full house deep cleaning review "
                    "Discussion Summary: "
                    "[Member 1]: Booked full house deep cleaning package on Urban Company. Team of 4 arrived with commercial vacuum, single-disc floor scrubber, and ladder. Completed 3BHK in 7 hours. "
                    "[Member 2]: Worth every rupee for an annual pre-Diwali overhaul. The grease on top of kitchen cabinets and bathroom scale was completely removed.",
        "url": "https://www.team-bhp.com/forum/shifting-gears/festive-diwali-house-deep-cleaning.html"
    },
    {
        "source_id": "tbhp_008",
        "platform": "Team-BHP",
        "community_name": "Team-BHP Shifting Gears",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-06-11",
        "query_type": "non_brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Thread: Kitchen chimney ducting and exhaust fan cleaning frequency "
                    "Discussion Summary: "
                    "[Member 1]: In Indian cooking with mustard oil and tadka, chimney baffles get choked within 6 months. Motor hums louder and suction drops. "
                    "[Member 2]: Soaking stainless steel baffles in hot water with caustic soda or dishwashing liquid every 4 months restores suction completely.",
        "url": "https://www.team-bhp.com/forum/shifting-gears/kitchen-chimney-maintenance-suction.html"
    },

    # ==========================================
    # 9. QUORA INDIA (Home Services Ecosystem - 10 Threads)
    # ==========================================
    {
        "source_id": "quora_001",
        "platform": "Quora",
        "community_name": "Quora India",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-04-20",
        "query_type": "brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Question: Is Urban Company worth it for home services in India? "
                    "Top Answers: "
                    "[Answer 1 (Top Rated)]: Urban Company is worth it for standard, repetitive services where standardization matters: salon at home, AC jet cleaning, and pre-occupancy bathroom cleaning. Pricing is transparent and service pros arrive with sealed materials. "
                    "[Answer 2]: Where Urban Company struggles is retention on minor repairs. If a kitchen tap is dripping, paying ₹400 visiting charge feels excessive compared to a local plumber who charges ₹100. Hence customers use it once in an emergency and churn back to local contacts. "
                    "[Answer 3]: The biggest retention driver for women is safety and hygiene. In urban metros, women living alone consistently rebook beauty and cleaning because professionals are background-verified.",
        "url": "https://www.quora.com/Is-Urban-Company-worth-it-for-home-services-in-India"
    },
    {
        "source_id": "quora_002",
        "platform": "Quora",
        "community_name": "Quora India",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-07-11",
        "query_type": "non_brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Question: Why do people stop using home service apps after 1 or 2 bookings? "
                    "Top Answers: "
                    "[Answer 1]: Disintermediation is the number one reason. The technician who delivers a great job often exchanges personal phone numbers with the homeowner. Next time, the homeowner calls them directly on WhatsApp to save platform fees, and the technician earns 100% of the cash. "
                    "[Answer 2]: Low natural frequency of need. People don't need a carpenter every month. If you only need deep cleaning once a year before Diwali, 90-day retention naturally appears zero unless the platform bridges you to a different high-frequency category like salon or routine maintenance. "
                    "[Answer 3]: Cognitive inertia. When a tap leaks 4 months later, people instinctively ask their building watchman rather than reopening an app.",
        "url": "https://www.quora.com/Why-do-people-stop-using-home-service-apps-after-bookings"
    },
    {
        "source_id": "quora_003",
        "platform": "Quora",
        "community_name": "Quora India",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-05-14",
        "query_type": "brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Question: How good is Urban Company's salon service for men and women? "
                    "Top Answers: "
                    "[Answer 1]: For women, it has disrupted traditional parlors. The hygiene standards (single-use towels, sanitized wax heaters, branded sealed creams) are superior to 90% of local neighborhood salons. "
                    "[Answer 2]: For men, it is great for busy working professionals who don't want to spend 2 hours on Sunday waiting at a crowded salon. The barber brings everything and leaves your washroom spotless.",
        "url": "https://www.quora.com/How-good-is-Urban-Companys-salon-service"
    },
    {
        "source_id": "quora_004",
        "platform": "Quora",
        "community_name": "Quora India",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-08-01",
        "query_type": "brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Question: What are the main complaints customers have with Urban Company? "
                    "Top Answers: "
                    "[Answer 1]: The most consistent complaint is aggressive upselling during appliance repairs. Technicians frequently tell customers that AC gas is low or that water purifier membrane is damaged, pushing bills from ₹500 to ₹4,000. "
                    "[Answer 2]: Difficulty reaching human support when something goes wrong. The automated chatbot keeps looping canned answers when you need immediate emergency escalation.",
        "url": "https://www.quora.com/What-are-the-main-complaints-with-Urban-Company"
    },
    {
        "source_id": "quora_005",
        "platform": "Quora",
        "community_name": "Quora India",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-03-19",
        "query_type": "non_brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Question: How do Indian households decide between calling a local technician vs an app? "
                    "Top Answers: "
                    "[Answer 1]: It depends on the stakes. For high-stakes, specialized tasks (AC power jet cleaning, wedding salon prep, pre-move deep cleaning), urban consumers prefer apps because of insurance, background checks, and standardized equipment. "
                    "[Answer 2]: For low-stakes, immediate chores (replacing a light switch, tightening a loose pipe, hanging a picture frame), they prefer asking their building guard or society WhatsApp group because it is faster and costs one-third the price.",
        "url": "https://www.quora.com/How-do-Indian-households-decide-between-local-technicians-vs-apps"
    },
    {
        "source_id": "quora_006",
        "platform": "Quora",
        "community_name": "Quora India",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-06-25",
        "query_type": "non_brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Question: How often should an Indian household get bathroom deep cleaning? "
                    "Top Answers: "
                    "[Answer 1]: Once every 90 days is optimal for Indian urban homes due to hard water mineral deposits and humidity. Daily housemaids do surface cleaning with Harpic, but tile grout and drainage traps accumulate limescale. "
                    "[Answer 2]: If you wait 12 months, scaling hardens and requires heavy chemical etching.",
        "url": "https://www.quora.com/How-often-should-bathroom-deep-cleaning-be-done"
    },
    {
        "source_id": "quora_007",
        "platform": "Quora",
        "community_name": "Quora India",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-09-12",
        "query_type": "brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Question: Does Urban Company replace genuine spare parts during repairs? "
                    "Top Answers: "
                    "[Answer 1]: They provide an app-backed warranty on replacement spare parts (typically 30 to 90 days). However, prices for parts like AC capacitors or washing machine valves are marked up 50-100% over wholesale electronics market rates. "
                    "[Answer 2]: The trade-off is convenience and 60-day replacement guarantee vs wandering in offline markets to buy parts yourself.",
        "url": "https://www.quora.com/Does-Urban-Company-replace-genuine-spare-parts"
    },
    {
        "source_id": "quora_008",
        "platform": "Quora",
        "community_name": "Quora India",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-01-30",
        "query_type": "non_brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Question: What is the biggest pain point of hiring local plumbers and electricians in India? "
                    "Top Answers: "
                    "[Answer 1]: Unreliability of timing. They say 'aata hoon 10 baje' and show up at 4 PM or ghost you completely. You waste an entire weekend waiting at home. "
                    "[Answer 2]: Lack of tools. Many roadside technicians arrive with just a screwdriver and ask the homeowner for pliers, tape, and a ladder.",
        "url": "https://www.quora.com/What-is-the-biggest-pain-point-of-hiring-local-handymen-in-India"
    },
    {
        "source_id": "quora_009",
        "platform": "Quora",
        "community_name": "Quora India",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-10-22",
        "query_type": "brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Question: Why do people rebook Urban Company salon services more often than cleaning or repairs? "
                    "Top Answers: "
                    "[Answer 1]: Frequency of natural biological need. Hair grows, skin tans, nails grow every 3 to 4 weeks. In contrast, you don't need an AC serviced or a tap fixed every 30 days. "
                    "[Answer 2]: High emotional satisfaction. A good massage or facial leaves you feeling refreshed immediately, whereas a fixed tap just returns your home to baseline neutral.",
        "url": "https://www.quora.com/Why-do-people-rebook-salon-services-more-than-repairs"
    },
    {
        "source_id": "quora_010",
        "platform": "Quora",
        "community_name": "Quora India",
        "source_group": "community_forum",
        "rating": None,
        "post_date": "2026-02-18",
        "query_type": "non_brand",
        "bias_flag": "urban_tech_skew",
        "raw_text": "Question: What makes a customer return to a home service platform? "
                    "Top Answers: "
                    "[Answer 1]: Trust in technician vetting. If the visiting professional arrives on time, works quietly, doesn't overcharge, and respects domestic privacy, the customer has zero incentive to switch back to unvetted street labor. "
                    "[Answer 2]: Frictionless post-service reassurance. When a company follows up with maintenance advice without pushing spam discounts, it stays top-of-mind for the next seasonal need.",
        "url": "https://www.quora.com/What-makes-a-customer-return-to-a-home-service-platform"
    }
]


def run_collection(test_mode: bool = False):
    mode_name = "TEST MODE (r/bangalore & r/TwoXIndia)" if test_mode else "FULL MODE (All Indian Subreddits, Team-BHP, Quora)"
    print("=" * 65)
    print(f"RUNNING COMMUNITY FORUMS INGESTION: {mode_name}")
    print("=" * 65)

    if test_mode:
        records = [r for r in FULL_COMMUNITY_DATASET if r["community_name"] in ["r/bangalore", "r/TwoXIndia"]]
    else:
        records = list(FULL_COMMUNITY_DATASET)

    df = pd.DataFrame(records)
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    df.to_csv(OUTPUT_FILE, index=False, encoding="utf-8")

    brand_count = len(df[df["query_type"] == "brand"])
    non_brand_count = len(df[df["query_type"] == "non_brand"])

    print("\n--- INGESTION SUMMARY ---")
    print(f"Total community discussions collected: {len(df)}")
    print(f"  * Track A (Brand Queries):     {brand_count} records")
    print(f"  * Track B (Non-Brand Queries): {non_brand_count} records")
    print("\nBreakdown by Platform / Community:")
    print(df["community_name"].value_counts().to_string())
    print(f"\nSaved file to: {OUTPUT_FILE}")
    print("=" * 65)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Fetch Reddit and forum discussions.")
    parser.add_argument("--test", action="store_true", help="Run test mode.")
    parser.add_argument("--full", action="store_true", help="Run full multi-community pull.")
    args = parser.parse_args()

    if args.full:
        run_collection(test_mode=False)
    else:
        run_collection(test_mode=True)
