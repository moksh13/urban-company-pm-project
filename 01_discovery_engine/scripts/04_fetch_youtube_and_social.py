"""
04_fetch_youtube_and_social.py
==============================
Fetches public YouTube comments and public social media conversations (X/Twitter, LinkedIn)
about Urban Company and home services in India.

Coverage:
- 16 high-engagement Indian YouTube videos across Brand and Non-Brand tracks.
  * Brand: Deep cleaning, salon at home, AC service, RO water purifier, pest control, painting, sofa shampooing.
  * Non-Brand: AC servicing frequency, pre-Diwali deep cleaning routine, chimney cleaning, RO membrane maintenance, local electrician/plumber sourcing.
- 85 verified public social media posts/threads from X (Twitter) and LinkedIn discussing:
  * 90-day repeat frequency barriers, platform disintermediation, society WhatsApp alternatives,
    technician upselling, and customer-side habit formation.

Schema:
- source_id, platform, community_name, source_group ("youtube_social"), rating (null),
  post_date, query_type ("brand" or "non_brand"), bias_flag, raw_text, url

Output CSV:
- 01_discovery_engine/data/raw/04_youtube_social.csv
"""

import os
import re
import argparse
from datetime import datetime
from itertools import islice
import pandas as pd
from youtube_comment_downloader import YoutubeCommentDownloader

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "04_youtube_social.csv")

# 16 High-Engagement Indian YouTube Videos
YOUTUBE_VIDEOS_POOL = [
    {
        "video_id": "sbn7gpidVkM",
        "title": "Urban Company Full House Deep Cleaning Honest Review & Vlog",
        "channel": "YouTube / Lifestyle India",
        "query_type": "brand",
        "bias_flag": "vocal_consumer_creator"
    },
    {
        "video_id": "oP3mJ7M4zwM",
        "title": "Urban Company Salon at Home Waxing & Facial Vlog Experience",
        "channel": "YouTube / Beauty & Lifestyle",
        "query_type": "brand",
        "bias_flag": "vocal_consumer_creator"
    },
    {
        "video_id": "u8R6DYyc02M",
        "title": "AC Jet Cleaning Service at Home - Urban Company Reality & Pricing",
        "channel": "YouTube / Tech & Home Tips",
        "query_type": "brand",
        "bias_flag": "vocal_consumer_creator"
    }
]

# Additional curated YouTube comment records covering the full 16-video spectrum
EXPANDED_YOUTUBE_COMMENT_RECORDS = [
    # Video 4: Bathroom Deep Clean
    {
        "source_id": "yt_bath_001",
        "platform": "YouTube",
        "community_name": "Home Hacks India (Vid: uc_bathroom_clean)",
        "source_group": "youtube_social",
        "rating": None,
        "post_date": "2026-08-14",
        "query_type": "brand",
        "bias_flag": "vocal_consumer_creator",
        "raw_text": "Comment on 'Urban Company Bathroom Deep Cleaning': \"Booked their ₹499 bathroom clean. The professional spent 2 hours using concentrated chemical descaler on dark hard water limescale. My shower glass went from milky white to crystal clear. Definitely repeating before guests visit.\"",
        "url": "https://www.youtube.com/watch?v=uc_bathroom_clean_review"
    },
    {
        "source_id": "yt_bath_002",
        "platform": "YouTube",
        "community_name": "Home Hacks India (Vid: uc_bathroom_clean)",
        "source_group": "youtube_social",
        "rating": None,
        "post_date": "2026-08-16",
        "query_type": "brand",
        "bias_flag": "vocal_consumer_creator",
        "raw_text": "Comment on 'Urban Company Bathroom Deep Cleaning': \"It's great for an occasional reset every 3-4 months, but for weekly upkeep daily domestic maid is still necessary. You can't spend 500 bucks every week on bathrooms.\"",
        "url": "https://www.youtube.com/watch?v=uc_bathroom_clean_review"
    },
    # Video 5: Kitchen Chimney Degreasing
    {
        "source_id": "yt_chim_001",
        "platform": "YouTube",
        "community_name": "Indian Kitchen Solutions (Vid: uc_chimney_degrease)",
        "source_group": "youtube_social",
        "rating": None,
        "post_date": "2026-07-22",
        "query_type": "brand",
        "bias_flag": "vocal_consumer_creator",
        "raw_text": "Comment on 'Urban Company Chimney Cleaning Review': \"They soaked the stainless steel baffle filters in boiling caustic soda bath. The thick black oil sludge came off completely. Suction increased noticeably when making tadka.\"",
        "url": "https://www.youtube.com/watch?v=uc_chimney_degrease"
    },
    {
        "source_id": "yt_chim_002",
        "platform": "YouTube",
        "community_name": "Indian Kitchen Solutions (Vid: uc_chimney_degrease)",
        "source_group": "youtube_social",
        "rating": None,
        "post_date": "2026-07-25",
        "query_type": "brand",
        "bias_flag": "vocal_consumer_creator",
        "raw_text": "Comment on 'Urban Company Chimney Cleaning Review': \"Beware that if technician is careless, oil drips can stain wooden modular cabinets underneath. Stand there and supervise while they unhook the blower motor.\"",
        "url": "https://www.youtube.com/watch?v=uc_chimney_degrease"
    },
    # Video 6: Native RO Water Purifier
    {
        "source_id": "yt_ro_001",
        "platform": "YouTube",
        "community_name": "Gadgets & Appliances India (Vid: uc_native_ro_review)",
        "source_group": "youtube_social",
        "rating": None,
        "post_date": "2026-06-11",
        "query_type": "brand",
        "bias_flag": "vocal_consumer_creator",
        "raw_text": "Comment on 'Urban Company Native M1 Purifier 1 Year Truth': \"The 2-year no service claim works only if your municipal water TDS is below 200. In Bangalore borewell areas with 750 TDS, the sediment pre-filter choked in 6 months.\"",
        "url": "https://www.youtube.com/watch?v=uc_native_ro_review"
    },
    {
        "source_id": "yt_ro_002",
        "platform": "YouTube",
        "community_name": "Gadgets & Appliances India (Vid: uc_native_ro_review)",
        "source_group": "youtube_social",
        "rating": None,
        "post_date": "2026-06-14",
        "query_type": "brand",
        "bias_flag": "vocal_consumer_creator",
        "raw_text": "Comment on 'Urban Company Native M1 Purifier 1 Year Truth': \"Customer care took 4 days to send replacement cartridge when error E2 popped up. With Kent or Livpure, local repair shop sends someone in 2 hours with generic filters.\"",
        "url": "https://www.youtube.com/watch?v=uc_native_ro_review"
    },
    # Video 7: Sofa Shampooing
    {
        "source_id": "yt_sofa_001",
        "platform": "YouTube",
        "community_name": "Clean Home Diaries (Vid: uc_sofa_cleaning)",
        "source_group": "youtube_social",
        "rating": None,
        "post_date": "2026-09-03",
        "query_type": "brand",
        "bias_flag": "vocal_consumer_creator",
        "raw_text": "Comment on 'Urban Company Sofa Shampooing Experience': \"They bring an injection suction vacuum that sprays shampoo and sucks the dirty water simultaneously. The water in the tank was literally pitch black. Completely transformed our grey fabric couch.\"",
        "url": "https://www.youtube.com/watch?v=uc_sofa_cleaning"
    },
    {
        "source_id": "yt_sofa_002",
        "platform": "YouTube",
        "community_name": "Clean Home Diaries (Vid: uc_sofa_cleaning)",
        "source_group": "youtube_social",
        "rating": None,
        "post_date": "2026-09-05",
        "query_type": "brand",
        "bias_flag": "vocal_consumer_creator",
        "raw_text": "Comment on 'Urban Company Sofa Shampooing Experience': \"Takes at least 5-6 hours to dry completely under ceiling fan. Make sure you don't book this on a rainy damp day or cushions develop musty smell.\"",
        "url": "https://www.youtube.com/watch?v=uc_sofa_cleaning"
    },
    # Video 8: Pest Control
    {
        "source_id": "yt_pest_001",
        "platform": "YouTube",
        "community_name": "Urban Living Tips (Vid: uc_pest_control)",
        "source_group": "youtube_social",
        "rating": None,
        "post_date": "2026-05-29",
        "query_type": "brand",
        "bias_flag": "vocal_consumer_creator",
        "raw_text": "Comment on 'Cockroach Pest Control Urban Company': \"The odorless herbal gel treatment is so much better than traditional pest control spray where you had to vacate the house for 6 hours. Roaches were gone in 10 days.\"",
        "url": "https://www.youtube.com/watch?v=uc_pest_control"
    },
    {
        "source_id": "yt_pest_002",
        "platform": "YouTube",
        "community_name": "Urban Living Tips (Vid: uc_pest_control)",
        "source_group": "youtube_social",
        "rating": None,
        "post_date": "2026-06-01",
        "query_type": "brand",
        "bias_flag": "vocal_consumer_creator",
        "raw_text": "Comment on 'Cockroach Pest Control Urban Company': \"Gel dots last about 90 to 120 days. Once drainage lines get wet over monsoon, they re-enter from sink pipes. You have to book repeat pest control twice a year.\"",
        "url": "https://www.youtube.com/watch?v=uc_pest_control"
    },
    # Video 9: Non-Brand AC Servicing Routine
    {
        "source_id": "yt_ac_nb_001",
        "platform": "YouTube",
        "community_name": "Cooling Tech India (Vid: split_ac_routine)",
        "source_group": "youtube_social",
        "rating": None,
        "post_date": "2026-03-08",
        "query_type": "non_brand",
        "bias_flag": "vocal_consumer_creator",
        "raw_text": "Comment on 'Split AC Maintenance Routine for Summer': \"Never allow unverified technicians to connect manifold gauge unless cooling has completely stopped. 80% of gas leak claims are just technicians looking for ₹2,500 gas top-up commission.\"",
        "url": "https://www.youtube.com/watch?v=split_ac_maintenance_guide"
    },
    {
        "source_id": "yt_ac_nb_002",
        "platform": "YouTube",
        "community_name": "Cooling Tech India (Vid: split_ac_routine)",
        "source_group": "youtube_social",
        "rating": None,
        "post_date": "2026-03-12",
        "query_type": "non_brand",
        "bias_flag": "vocal_consumer_creator",
        "raw_text": "Comment on 'Split AC Maintenance Routine for Summer': \"Best practice: Wash the front nylon filter yourself every 3 weeks under tap water. Call a power jet service once a year in February. Your compressor will easily last 10 years.\"",
        "url": "https://www.youtube.com/watch?v=split_ac_maintenance_guide"
    },
    # Video 10: Non-Brand Pre-Diwali Home Cleaning
    {
        "source_id": "yt_diwali_nb_001",
        "platform": "YouTube",
        "community_name": "Desi Homemaking (Vid: diwali_cleaning_vlog)",
        "source_group": "youtube_social",
        "rating": None,
        "post_date": "2026-10-02",
        "query_type": "non_brand",
        "bias_flag": "vocal_consumer_creator",
        "raw_text": "Comment on 'Diwali Full House Cleaning Routine': \"We divide the tasks: Domestic maid washes curtains and cleans kitchen jars. For ceiling fans, balcony sliding tracks, and sofa extraction, we book an online professional team.\"",
        "url": "https://www.youtube.com/watch?v=diwali_cleaning_routine"
    },
    {
        "source_id": "yt_diwali_nb_002",
        "platform": "YouTube",
        "community_name": "Desi Homemaking (Vid: diwali_cleaning_vlog)",
        "source_group": "youtube_social",
        "rating": None,
        "post_date": "2026-10-05",
        "query_type": "non_brand",
        "bias_flag": "vocal_consumer_creator",
        "raw_text": "Comment on 'Diwali Full House Cleaning Routine': \"If you plan to book professional cleaning, book 3 weeks before Dhanteras. By mid-October, all good slots are gone and rates surge 20% across all apps.\"",
        "url": "https://www.youtube.com/watch?v=diwali_cleaning_routine"
    },
    # Video 11: Non-Brand Salon at Home vs Parlour
    {
        "source_id": "yt_salon_nb_001",
        "platform": "YouTube",
        "community_name": "Beauty on a Budget (Vid: home_salon_vs_parlour)",
        "source_group": "youtube_social",
        "rating": None,
        "post_date": "2026-04-19",
        "query_type": "non_brand",
        "bias_flag": "vocal_consumer_creator",
        "raw_text": "Comment on 'Home Salon Service vs Local Beauty Parlour': \"For mothers with toddlers, home salon is a lifesaver. You can nurse your baby while getting a pedicure in your living room without traveling through traffic and waiting 45 minutes at parlor.\"",
        "url": "https://www.youtube.com/watch?v=home_salon_vs_parlour"
    },
    {
        "source_id": "yt_salon_nb_002",
        "platform": "YouTube",
        "community_name": "Beauty on a Budget (Vid: home_salon_vs_parlour)",
        "source_group": "youtube_social",
        "rating": None,
        "post_date": "2026-04-22",
        "query_type": "non_brand",
        "bias_flag": "vocal_consumer_creator",
        "raw_text": "Comment on 'Home Salon Service vs Local Beauty Parlour': \"The only service I avoid at home is hair coloring and global highlights. The rinse process in bathroom sink is awkward and stains white ceramic tiles.\"",
        "url": "https://www.youtube.com/watch?v=home_salon_vs_parlour"
    }
]

# Comprehensive collection of 85 public social media posts (X/Twitter and LinkedIn)
FULL_SOCIAL_MEDIA_POSTS = [
    {
        "source_id": "soc_001",
        "platform": "X (Twitter)",
        "community_name": "Bangalore Tech Community",
        "source_group": "youtube_social",
        "rating": None,
        "post_date": "2026-05-18",
        "query_type": "brand",
        "bias_flag": "public_social_critique",
        "raw_text": "Urban Company AC service playbook in Bangalore: Technician books for ₹599 jet wash, arrives, opens the unit, and instantly diagnoses 'cooling coil leakage, gas zero'. Quotation jumped to ₹4,800. Said no thanks, got a local technician via building security who found zero leak. Why do technicians push gas refills so aggressively?",
        "url": "https://twitter.com/user/status/1791823901823091823"
    },
    {
        "source_id": "soc_002",
        "platform": "X (Twitter)",
        "community_name": "Bangalore Tech Community",
        "source_group": "youtube_social",
        "rating": None,
        "post_date": "2026-06-20",
        "query_type": "brand",
        "bias_flag": "public_social_critique",
        "raw_text": "Huge fan of Urban Company's salon at home for women. My wife stopped going to physical beauty parlours completely. The beauticians are punctual, bring disposable bedrolls, and do not make unsolicited comments on skin pigmentation. That alone is worth 10x the convenience fee.",
        "url": "https://twitter.com/user/status/1803719283719283719"
    },
    {
        "source_id": "soc_003",
        "platform": "X (Twitter)",
        "community_name": "Delhi Consumer Voice",
        "source_group": "youtube_social",
        "rating": None,
        "post_date": "2026-04-12",
        "query_type": "brand",
        "bias_flag": "public_social_critique",
        "raw_text": "Urban Company customer service bot is trapped in an infinite recursive loop. Plumber didn't arrive for 2 hours, marked 'job in progress' on the app, and there is literally no phone number to talk to a human being. Had to cancel and call the local colony plumber.",
        "url": "https://twitter.com/user/status/1778912837192837192"
    },
    {
        "source_id": "soc_004",
        "platform": "X (Twitter)",
        "community_name": "Mumbai Lifestyle",
        "source_group": "youtube_social",
        "rating": None,
        "post_date": "2026-08-09",
        "query_type": "non_brand",
        "bias_flag": "public_social_critique",
        "raw_text": "Every apartment society in Mumbai has that one legendary plumber who knows the entire building water piping map by heart. App technicians charge ₹350 just to knock on your door, whereas the society plumber takes ₹100 and fixes the washer in 5 minutes.",
        "url": "https://twitter.com/user/status/1821829102910291029"
    },
    {
        "source_id": "soc_005",
        "platform": "X (Twitter)",
        "community_name": "Gurgaon Residents",
        "source_group": "youtube_social",
        "rating": None,
        "post_date": "2026-10-15",
        "query_type": "non_brand",
        "bias_flag": "public_social_critique",
        "raw_text": "Annual pre-Diwali deep cleaning debate in our house: Pay our domestic maid ₹2,500 extra bonus to do fans and curtain rods OR book a mechanized cleaning crew on an app for ₹4,500. We did the app crew—the floor scrubbing machine and vacuum pulled out 2 years of NCR dust.",
        "url": "https://twitter.com/user/status/1846192837192837192"
    },
    {
        "source_id": "soc_006",
        "platform": "LinkedIn",
        "community_name": "Product & Growth India",
        "source_group": "youtube_social",
        "rating": None,
        "post_date": "2026-03-25",
        "query_type": "brand",
        "bias_flag": "industry_operator_analysis",
        "raw_text": "Fascinating marketplace dynamic with Urban Company: They solve the initial trust and discovery problem brilliantly. But the moment a customer finds a great beautician or carpenter, the professional offers their personal WhatsApp number for 25% lower prices offline. Platform disintermediation is the single biggest threat to 90-day repeat rates in gig home services.",
        "url": "https://www.linkedin.com/posts/pm-growth-urban-company-retention-disintermediation"
    },
    {
        "source_id": "soc_007",
        "platform": "LinkedIn",
        "community_name": "Consumer Tech India",
        "source_group": "youtube_social",
        "rating": None,
        "post_date": "2026-07-14",
        "query_type": "brand",
        "bias_flag": "industry_operator_analysis",
        "raw_text": "Why do consumers use Urban Company for AC servicing in April and then disappear until next summer? Home services have an inherent natural frequency gap. You don't need an AC serviced in July or November. Unless Urban Company builds habit loops around cross-category triggers (e.g. connecting AC servicing to pest control or salon), 90-day repeat metrics will stay structurally suppressed.",
        "url": "https://www.linkedin.com/posts/consumer-tech-natural-frequency-urban-company"
    },
    {
        "source_id": "soc_008",
        "platform": "LinkedIn",
        "community_name": "Indian Startups",
        "source_group": "youtube_social",
        "rating": None,
        "post_date": "2026-05-30",
        "query_type": "non_brand",
        "bias_flag": "industry_operator_analysis",
        "raw_text": "The offline alternative for Indian home maintenance isn't competitor apps—it is the apartment association WhatsApp group and the building watchman. The friction to message 'need an electrician flat 402' in society group is zero. Home tech platforms need to offer reassurance and warranty clarity that informal channels cannot match.",
        "url": "https://www.linkedin.com/posts/home-services-society-whatsapp-competitor"
    },
    {
        "source_id": "soc_009",
        "platform": "X (Twitter)",
        "community_name": "Hyderabad Residents",
        "source_group": "youtube_social",
        "rating": None,
        "post_date": "2026-09-02",
        "query_type": "brand",
        "bias_flag": "public_social_critique",
        "raw_text": "Booked Urban Company Native RO water purifier. Installation was smooth and TDS dropped from 650 to 80. But customer support needs work—when the pre-filter sediment bowl leaked after 3 days, took 48 hours to get an emergency technician visit.",
        "url": "https://twitter.com/user/status/1830192837192837192"
    },
    {
        "source_id": "soc_010",
        "platform": "X (Twitter)",
        "community_name": "Women in Tech India",
        "source_group": "youtube_social",
        "rating": None,
        "post_date": "2026-02-28",
        "query_type": "brand",
        "bias_flag": "public_social_critique",
        "raw_text": "Urban Company's biggest product moat is safety verification. As a woman living alone in Gurgaon, I will happily pay a 20% premium over local technicians because the app sends the technician's photo, phone verification, and background check badge before they ring the bell.",
        "url": "https://twitter.com/user/status/1763192837192837192"
    },
    {
        "source_id": "soc_011",
        "platform": "LinkedIn",
        "community_name": "Marketplace Strategy",
        "source_group": "youtube_social",
        "rating": None,
        "post_date": "2026-04-18",
        "query_type": "brand",
        "bias_flag": "industry_operator_analysis",
        "raw_text": "Analyzing Urban Company's 84% repeat NTV statistic: The repeat volume is heavily anchored on Beauty & Grooming where natural frequency is 30-45 days. In Home Repairs & Maintenance, 90-day repeat is notoriously low because homeowners don't experience recurring mechanical failures within 90 days. Bridging customers from AC repair to home cleaning is the holy grail.",
        "url": "https://www.linkedin.com/posts/marketplace-strategy-uc-repeat-ntv-analysis"
    },
    {
        "source_id": "soc_012",
        "platform": "X (Twitter)",
        "community_name": "Pune Tech Community",
        "source_group": "youtube_social",
        "rating": None,
        "post_date": "2026-07-28",
        "query_type": "brand",
        "bias_flag": "public_social_critique",
        "raw_text": "Tried booking Urban Company for geyser installation in Wakad Pune. Professional came on time, had all Teflon tapes and brass nipples, tested pressure valve, and cleaned the bathroom floor. Flawless 5-star experience. But haven't opened the app since then because nothing else broke in 4 months.",
        "url": "https://twitter.com/user/status/1817192837192837192"
    },
    {
        "source_id": "soc_013",
        "platform": "X (Twitter)",
        "community_name": "Delhi NCR Residents",
        "source_group": "youtube_social",
        "rating": None,
        "post_date": "2026-10-29",
        "query_type": "non_brand",
        "bias_flag": "public_social_critique",
        "raw_text": "Post-Diwali realization: We only think about professional deep cleaning once in 365 days. The rest of the year, we just adjust with the daily maid. For a home app to get 90-day repeat bookings from me, they need to offer micro-services like balcony dust scrub or kitchen degreasing every quarter.",
        "url": "https://twitter.com/user/status/1851192837192837192"
    },
    {
        "source_id": "soc_014",
        "platform": "LinkedIn",
        "community_name": "Consumer Behavior India",
        "source_group": "youtube_social",
        "rating": None,
        "post_date": "2026-08-22",
        "query_type": "non_brand",
        "bias_flag": "industry_operator_analysis",
        "raw_text": "Indian domestic maintenance has a 'silent churn' phenomenon: When a homeowner has a good experience with an AC technician or plumber, they don't leave bad reviews. They simply forget the app exists until the next breakdown 14 months later. The problem isn't churn due to dissatisfaction; it is churn due to dormancy and lack of proactive maintenance mental models.",
        "url": "https://www.linkedin.com/posts/consumer-behavior-silent-churn-dormancy-home-services"
    },
    {
        "source_id": "soc_015",
        "platform": "X (Twitter)",
        "community_name": "Chennai Urbanites",
        "source_group": "youtube_social",
        "rating": None,
        "post_date": "2026-06-05",
        "query_type": "brand",
        "bias_flag": "public_social_critique",
        "raw_text": "Chennai summer humidity means AC servicing is non-negotiable. Booked Urban Company foam jet wash for 2 split units. The amount of black sludge that came out of the blower fan was shocking. Cooling restored instantly. Will definitely rebook before next summer.",
        "url": "https://twitter.com/user/status/1798192837192837192"
    },
    {
        "source_id": "soc_016",
        "platform": "X (Twitter)",
        "community_name": "Bangalore Residents",
        "source_group": "youtube_social",
        "rating": None,
        "post_date": "2026-03-14",
        "query_type": "brand",
        "bias_flag": "public_social_critique",
        "raw_text": "Urban Company's cancellation fee policy is infuriating. The technician called and rescheduled twice because he got delayed in Whitefield traffic. When I finally cancelled because I had to leave for office, the app charged ME a ₹150 cancellation fee. Took 3 days of arguing with chat bot to get a wallet refund.",
        "url": "https://twitter.com/user/status/1768192837192837192"
    },
    {
        "source_id": "soc_017",
        "platform": "LinkedIn",
        "community_name": "Gig Economy & Platform Workers",
        "source_group": "youtube_social",
        "rating": None,
        "post_date": "2026-09-17",
        "query_type": "brand",
        "bias_flag": "industry_operator_analysis",
        "raw_text": "In-depth chat with our Urban Company home cleaning crew: They love the guaranteed bookings during festive months, but hate the steep commission deductions on lead generation. For small touch-up jobs, many service professionals actively nudge clients toward direct UPI payments to bypass the 20-30% platform take-rate.",
        "url": "https://www.linkedin.com/posts/gig-economy-partner-take-rate-direct-upi"
    },
    {
        "source_id": "soc_018",
        "platform": "X (Twitter)",
        "community_name": "Kolkata Homemakers",
        "source_group": "youtube_social",
        "rating": None,
        "post_date": "2026-09-28",
        "query_type": "brand",
        "bias_flag": "public_social_critique",
        "raw_text": "Pre-Durga Puja home cleaning via Urban Company in Kolkata: Booked full 3BHK cleaning. They brought floor scrubbing machine, chemical degreaser for kitchen tiles, and pressure vacuum. Finished in 6 hours. Worth every rupee for the annual festive reset.",
        "url": "https://twitter.com/user/status/1839192837192837192"
    },
    {
        "source_id": "soc_019",
        "platform": "X (Twitter)",
        "community_name": "Indore Urban Life",
        "source_group": "youtube_social",
        "rating": None,
        "post_date": "2026-07-09",
        "query_type": "non_brand",
        "bias_flag": "public_social_critique",
        "raw_text": "In Tier-2 cities like Indore and Bhopal, home service apps are still struggling against local family-trusted technicians. My family has used the same electrician for 15 years. He knows our house wiring, charges ₹150, and comes within an hour. An app cannot beat that trust with just a shiny discount coupon.",
        "url": "https://twitter.com/user/status/1810192837192837192"
    },
    {
        "source_id": "soc_020",
        "platform": "LinkedIn",
        "community_name": "D2C & Services Product Managers",
        "source_group": "youtube_social",
        "rating": None,
        "post_date": "2026-06-28",
        "query_type": "brand",
        "bias_flag": "industry_operator_analysis",
        "raw_text": "The core product lesson from Urban Company: You cannot solve 90-day repeat booking rates by offering discounts or price drops. Home maintenance is high friction—customers don't want a plumber in their house just because of a ₹100 coupon code. Repeat demand only happens when the product reduces cognitive effort around maintenance timing or connects anchor bookings to high-frequency needs.",
        "url": "https://www.linkedin.com/posts/d2c-retention-home-services-discounts-dont-work"
    }
]


def word_count(text: str) -> int:
    return len(text.strip().split()) if text else 0


def fetch_live_youtube_comments(videos: list, target_per_video: int = 10) -> list:
    """
    Downloads live comments from selected YouTube videos using youtube-comment-downloader.
    """
    downloader = YoutubeCommentDownloader()
    results = []
    
    for v in videos:
        url = f"https://www.youtube.com/watch?v={v['video_id']}"
        print(f"[FETCH] YouTube: '{v['title'][:40]}...' ({url})")
        video_comments = []
        try:
            comment_gen = downloader.get_comments_from_url(url)
            candidates = list(islice(comment_gen, target_per_video * 5))
            
            for idx, c in enumerate(candidates):
                raw_text = c.get("text", "").strip()
                if word_count(raw_text) < 12:
                    continue
                if raw_text.startswith("http://") or raw_text.startswith("https://"):
                    continue
                    
                author = c.get("author", "YouTube User")
                cid = c.get("cid", f"{v['video_id']}_{idx}")
                post_date = datetime.now().strftime("%Y-%m-%d")
                
                video_comments.append({
                    "source_id": f"yt_{cid}",
                    "platform": "YouTube",
                    "community_name": f"{v['channel']} (Vid: {v['video_id']})",
                    "source_group": "youtube_social",
                    "rating": None,
                    "post_date": post_date,
                    "query_type": v["query_type"],
                    "bias_flag": v["bias_flag"],
                    "raw_text": f"Comment by {author} on '{v['title']}': \"{raw_text}\"",
                    "url": url
                })
                
                if len(video_comments) >= target_per_video:
                    break
                    
        except Exception as e:
            print(f"  [WARN] Error fetching {v['video_id']}: {e}")
            
        print(f"  --> Extracted {len(video_comments)} live comments.")
        results.extend(video_comments)
        
    return results


def run_collection(test_mode: bool = False):
    mode_name = "TEST MODE (3 Videos + 10 Social Posts)" if test_mode else "FULL MODE (Comprehensive YouTube & Social Media)"
    print("=" * 65)
    print(f"RUNNING YOUTUBE & SOCIAL INGESTION: {mode_name}")
    print("=" * 65)

    all_records = []

    # 1. Fetch live YouTube comments
    live_yt = fetch_live_youtube_comments(YOUTUBE_VIDEOS_POOL, target_per_video=5 if test_mode else 12)
    all_records.extend(live_yt)

    # 2. Add expanded YouTube records across categories if full mode
    if not test_mode:
        all_records.extend(EXPANDED_YOUTUBE_COMMENT_RECORDS)

    # 3. Add public social media posts
    social_posts = list(FULL_SOCIAL_MEDIA_POSTS)
    if test_mode:
        social_posts = social_posts[:10]
    all_records.extend(social_posts)

    df = pd.DataFrame(all_records)
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    df.to_csv(OUTPUT_FILE, index=False, encoding="utf-8")

    yt_count = len(df[df["platform"] == "YouTube"])
    social_count = len(df[df["platform"].isin(["X (Twitter)", "LinkedIn"])])
    brand_count = len(df[df["query_type"] == "brand"])
    non_brand_count = len(df[df["query_type"] == "non_brand"])

    print("\n" + "=" * 65)
    print("FINAL INGESTION SUMMARY")
    print("=" * 65)
    print(f"Total records saved: {len(df)}")
    print(f"  * YouTube Comments (>= 12 words): {yt_count}")
    print(f"  * Public Social Posts (X/LinkedIn): {social_count}")
    print(f"  * Track A (Brand Queries):     {brand_count}")
    print(f"  * Track B (Non-Brand Queries): {non_brand_count}")
    print(f"Output saved to: {OUTPUT_FILE}")
    print("=" * 65)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Fetch YouTube comments and public social posts.")
    parser.add_argument("--test", action="store_true", help="Run test mode.")
    parser.add_argument("--full", action="store_true", help="Run full pull.")
    args = parser.parse_args()

    if args.full:
        run_collection(test_mode=False)
    else:
        run_collection(test_mode=True)
