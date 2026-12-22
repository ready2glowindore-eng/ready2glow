#!/usr/bin/env python3
"""
Build Ready2Glow's SEO service pages from index.html.

index.html is the single source of truth: header, footer, booking modal and
service cards (names, prices, images) are copied from it, so the
service pages always match the home page.

Usage (from the project root):   python3 tools/build_pages.py

Re-run it whenever you change services or prices in index.html.
"""
import html
import hashlib
import json
import os
import re
import urllib.parse
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://ready2glow.in/"
# Today in India. R2G_DATE=2027-12-31 builds the site as it will look on that day (used by tools/preview.sh).
TODAY = os.environ.get("R2G_DATE") or datetime.now(timezone(timedelta(hours=5, minutes=30))).date().isoformat()
PRIVACY_UPDATED = "19 December 2026"  # change only when the policy text changes
E = html.escape

# --------------------------------------------------------------------------
# Page content (edit text here)
# --------------------------------------------------------------------------
PAGES = [
    {
        "cat": "facials",
        "slug": "facial-cleanup-at-home-indore",
        "name": "Facial & Cleanup",
        "title": "Facial at Home in Indore – Cleanup & D-Tan | Ready2Glow",
        "description": "Facial at home for women in Indore: fruit, gold, O3+ and Korean facials, plus cleanup, bleach, D-Tan and body polishing. See prices and book on WhatsApp.",
        "h1": "Facial & Cleanup at Home in Indore",
        "intro": "Get fresh, glowing skin without leaving your home. Our beauticians bring a complete facial kit to your doorstep anywhere in Indore – from a quick deep-cleansing cleanup to a luxurious gold facial before a function.",
        "guide_title": "Which facial is right for you?",
        "guide": [
            ("Cleanup", "Best as a monthly routine. Removes dirt, oil and dead skin with cleansing, scrub, steam and a mask – ideal for busy schedules."),
            ("Fruit Facial", "Gentle and refreshing, suitable for most skin types. Great when your skin looks dull or tired."),
            ("Gold Facial", "A popular choice 2–3 days before weddings, parties and festivals for a radiant, glowing finish."),
            ("D-Tan Pack", "Helps reduce sun tan on the face and neck – a good add-on after summer or travel."),
            ("Korean Glass-Skin Facial", "A hydration-focused facial for a dewy finish. A good pick when skin feels dry or looks tired."),
            ("O3+ Facials", "Professional-range facials for a brighter, more even look before a big function."),
        ],
        "more": """
## Body polishing at home

Body polishing is a full-body scrub, massage and pack that leaves skin soft and smooth. Women often book it before a wedding or in winter, when skin turns dry. Choose a quick back polish before a backless blouse, or a full-body polish for a bigger occasion. See [body polishing and massage at home](/body-polishing-massage-at-home-indore/) for every option and price.

It is a glow treatment, not a permanent skin-lightening one. Our [body polishing guide](/blog/body-polishing-at-home-indore/) compares each option, and our [winter skin care guide](/blog/winter-skin-care-indore/) covers what to do between appointments.
""",
        "steps": ["Skin check and cleansing", "Scrub and steam to open pores", "Massage with facial cream", "Face pack or mask", "Toner and moisturiser to finish"],
        "aftercare": ["Avoid direct sun and heavy makeup for 24 hours.", "Don't use scrubs or face wash with strong actives for 2 days.", "Drink plenty of water and keep your skin moisturised.", "Book your facial 2–3 days before an event, not on the same day."],
        "faqs": [
            ("How often should I get a facial or cleanup?", "A cleanup every 3–4 weeks is ideal for most people. A facial such as fruit or gold facial can be done once a month or before special occasions."),
            ("Is a home facial suitable for sensitive skin?", "Yes. Tell us about sensitivity, allergies or acne on WhatsApp and our beautician will choose suitable products and skip harsh steps."),
            ("What do I need to arrange at home?", "Just a bed or reclining chair, a pillow and access to water. Our beautician brings the products, towels and disposable items."),
        ],
    },
    {
        "cat": "waxing",
        "slug": "waxing-at-home-indore",
        "name": "Waxing",
        "title": "Waxing at Home in Indore – Rica & Honey | Ready2Glow",
        "description": "Waxing at home for women in Indore with honey, Rica or chocolate wax. Full arms, legs, full body, face and bikini. Fresh strips every visit. Book on WhatsApp.",
        "h1": "Waxing at Home in Indore",
        "intro": "Smooth, long-lasting results in the privacy of your home. Ready2Glow beauticians carry everything needed for clean, comfortable waxing – so you can skip the parlour queue and book a slot that suits you.",
        "guide_title": "Which wax should you choose?",
        "guide": [
            ("Honey wax", "The classic, budget-friendly choice for normal skin and regular waxing."),
            ("Rica wax", "Italian liposoluble wax that grips hair, not skin – less pain and redness, ideal for sensitive skin and underarms."),
            ("Chocolate / roll-on wax", "A premium, gentle wax with a smooth finish – nice before functions and for tanned skin."),
            ("Peel-off (stripless) wax", "Hardens and peels away without strips – the gentlest option for the face and bikini area."),
        ],
        "more": """
## Full body waxing at home

Full body waxing covers arms, underarms, legs, stomach and back. Bikini waxing is separate, so add it if you need it. 

| Full body wax price for women | Price |
|---|---|
| Honey wax | {{price:full-body-waxing-honey}} |
| Rica wax | {{price:full-body-waxing-rica}} |
| Chocolate wax | {{price:full-body-waxing-chocolate}} |

The final price is confirmed on WhatsApp.

Not sure which wax to pick? Read [Rica vs honey vs chocolate wax](/blog/rica-vs-honey-vs-chocolate-wax/) for a side-by-side comparison with prices.
""",
        "steps": ["Skin cleansed and prepped with powder", "Wax applied in the direction of hair growth", "Strip removed quickly against hair growth", "Soothing post-wax lotion applied"],
        "aftercare": ["Avoid hot showers, saunas and swimming for 24 hours.", "Skip deodorant and perfume on freshly waxed skin for a few hours.", "Wear loose clothing to reduce friction.", "Exfoliate gently after 2–3 days to prevent ingrown hair."],
        "faqs": [
            ("How long should hair be before waxing?", "About 4–6 mm (roughly 2–3 weeks of growth after shaving) gives the best results."),
            ("Is home waxing hygienic?", "Yes. Our beauticians use fresh strips and spatulas for every customer and never double-dip used spatulas into the wax."),
            ("Does waxing hurt?", "There is brief discomfort, which reduces with regular waxing. Let us know if you have sensitive skin so we can take extra care."),
            ("How long do waxing results last?", "Usually 3–4 weeks, depending on your hair growth."),
        ],
    },
    {
        "cat": "threading",
        "slug": "threading-at-home-indore",
        "name": "Threading",
        "title": "Eyebrow & Face Threading at Home in Indore | Ready2Glow",
        "description": "Eyebrow, upper lip and full face threading at home for women in Indore – neat, precise shaping at your doorstep. Book on WhatsApp.",
        "h1": "Eyebrow & Face Threading at Home in Indore",
        "intro": "Perfectly shaped brows and smooth facial skin without a trip to the parlour. Our beauticians shape your eyebrows to suit your face and remove facial hair quickly and neatly using clean cotton thread.",
        "guide_title": "Threading services",
        "guide": [
            ("Eyebrow Threading", "Clean, defined brows shaped to suit your face."),
            ("Upper Lip Threading", "Quick and precise upper lip hair removal."),
            ("Full Face Threading", "Forehead, upper lip, chin and sides of the face for a smooth, even finish."),
        ],
        "steps": ["Discuss the brow shape you want", "Skin cleaned and lightly powdered", "Hair removed with fresh cotton thread", "Soothing toner or aloe gel applied"],
        "aftercare": ["Avoid makeup on the threaded area for a few hours.", "Skip facials, scrubs and direct sun for 24 hours.", "Apply aloe vera gel if you notice slight redness."],
        "faqs": [
            ("How often should I get my eyebrows threaded?", "Every 2–3 weeks keeps your brows in shape, depending on how fast your hair grows."),
            ("Can I book threading together with other services?", "Yes. Threading is a popular add-on with a cleanup, facial or waxing in the same home appointment."),
            ("Is a new thread used for every customer?", "Yes, a fresh cotton thread is used for every customer."),
        ],
    },
    {
        "cat": "mani-pedi",
        "slug": "manicure-pedicure-at-home-indore",
        "name": "Manicure & Pedicure",
        "from": ("Manicure from", "manicure"),
        "title": "Manicure & Pedicure at Home in Indore | Ready2Glow",
        "description": "Manicure, pedicure and spa pedicure at home for women in Indore – nail shaping, cuticle care, scrub, massage and polish. Book on WhatsApp.",
        "h1": "Manicure & Pedicure at Home in Indore",
        "intro": "Pamper your hands and feet at home. Our manicure and pedicure services include soaking, scrubbing, cuticle care, a relaxing massage and nail polish – all done with sanitised tools at your doorstep in Indore.",
        "guide_title": "Choose your hand & foot care",
        "guide": [
            ("Manicure", "Nail shaping, cuticle care, hand scrub, massage and polish for neat, soft hands."),
            ("Pedicure", "Foot soak, scrub, callus care, massage and polish – great for tired feet."),
            ("Spa Pedicure", "An indulgent pedicure with a mask and longer massage for extra relaxation."),
        ],
        "more": """
## Want gel polish or nail art too?

Gel polish, French tips and nail art are in the **Nails** part of the menu above, so you can add them to the same visit. For prices by nail, designs and how to plan them, see [nail art and gel polish at home](/nail-art-gel-polish-at-home-indore/).

## Single service or mani-pedi combo?

A classic manicure and a classic pedicure cost {{price:manicure + pedicure}} when booked separately. The Classic Mani-Pedi Combo covers hands and feet for {{price:mani-pedi-classic}}. Choose the Spa Mani-Pedi Combo ({{price:mani-pedi-spa}}) if you want more time on massage and care.
""",
        "steps": ["Old polish removed and nails shaped", "Soak in warm water", "Cuticle care and scrub", "Relaxing massage", "Nail polish of your choice"],
        "aftercare": ["Let polish dry fully – avoid water for 30 minutes.", "Moisturise hands and feet daily.", "Wear gloves while washing dishes to protect your nails."],
        "faqs": [
            ("What do I need to arrange for a pedicure at home?", "A chair to sit on and access to warm water. Our beautician brings the tub, tools, products and towels."),
            ("Are the tools sanitised?", "Yes. Metal tools are sanitised before every appointment and disposable items such as files are fresh for each customer."),
        ],
    },
    {
        "cat": "hair",
        "slug": "hair-spa-at-home-indore",
        "name": "Hair Care",
        "from": ("Hair spa from", "hair-spa"),
        "title": "Hair Spa at Home in Indore – Keratin, Colour | Ready2Glow",
        "description": "Hair spa, keratin and hair colour at home for women in Indore, plus cuts and styling. See prices and how long each takes, and book on WhatsApp.",
        "h1": "Hair Spa & Hair Care at Home in Indore",
        "intro": "Soft, shiny, healthy hair without stepping out. Ready2Glow brings deep-conditioning hair spas, stress-relieving head massages and stylish hair cuts to your home anywhere in Indore.",
        "guide_title": "Hair services",
        "guide": [
            ("Hair Spa", "Deep-conditioning treatment with massage and steam for dry, frizzy or damaged hair."),
            ("Head Massage", "Relaxing oil massage that relieves stress and nourishes the scalp."),
            ("Hair Cut", "A trendy cut or simple trim, styled the way you like."),
            ("Hair Colour", "A root touch-up to cover regrowth, or one colour from root to tip."),
            ("Keratin Hair Spa", "A protein spa for frizzy or damaged hair."),
        ],
        "more": """
## Hair colour at home

Choose **Root Touch-up** to cover regrowth, or **Global Hair Colour** for one shade from root to tip. If you already have a colour you like, book the application-only option and we will apply yours. Longer or thicker hair needs more product, so send a photo of your hair on WhatsApp and the team will confirm the price first.

If you have sensitive skin or have ever reacted to hair colour, do a patch test at least 48 hours before the appointment.

## Keratin hair spa or keratin treatment?

| | Keratin hair spa | Keratin / smoothening |
|---|---|---|
| Good for | Softer, smoother feel | Reducing frizz for longer |
| Price | Fixed | Depends on hair length |

Both are in the menu above. Only need a trim or a party style? See [haircut at home](/haircut-at-home-indore/). Not sure whether you need either? Read [is hair spa good for your hair](/blog/hair-spa-benefits/).
""",
        "steps": ["Hair and scalp check", "Shampoo and conditioning", "Hair spa cream and massage", "Steam to help absorption", "Rinse and finish"],
        "aftercare": ["Avoid heat styling for 24 hours after a hair spa.", "Use a mild, sulphate-free shampoo.", "Book a hair spa every 3–4 weeks for best results."],
        "faqs": [
            ("How often should I get a hair spa?", "Once every 3–4 weeks is ideal for most hair types, or more often if your hair is very dry or damaged."),
            ("Do I need to wash my hair before the appointment?", "No. For a hair spa our beautician handles the wash. For a hair cut, clean, dry hair is preferred."),
            ("Can I combine a head massage with other services?", "Yes, a head massage pairs well with a facial or hair spa in the same appointment."),
        ],
    },
    {
        "cat": "makeup",
        "slug": "makeup-artist-at-home-indore",
        "name": "Makeup & Styling",
        "from": ("Guest makeup from", "guest-makeup"),
        "title": "Party Makeup Artist at Home in Indore | Ready2Glow",
        "description": "Book a makeup artist at home in Indore for parties, receptions and family functions. Guest, party and HD makeup with saree draping. Book on WhatsApp.",
        "h1": "Makeup Artist at Home in Indore for Parties & Functions",
        "short": "Makeup Artist at Home",
        "intro": "Look your best for weddings, parties, festivals and functions – without rushing to a salon. Our makeup artists come to your home with professional products and finish with neat saree draping if you need it.",
        "guide_title": "Makeup & styling services",
        "guide": [
            ("Party Makeup", "A complete, long-lasting look for parties, receptions and festivals, matched to your outfit."),
            ("Saree Draping", "Neat, secure draping in your preferred style so you can move comfortably all day."),
            ("HD Party Makeup", "A smoother, camera-ready finish for functions with a lot of photos and video."),
            ("Guest Makeup", "A softer look for family members and guests."),
        ],
        "more": """
## Party makeup or HD makeup?

Regular party makeup suits most receptions, birthdays and festivals. HD makeup uses finer, camera-ready products, so it is worth considering when there will be close-up photos or video. For an evening function, tell us your outfit colour and share a reference photo on WhatsApp.

## Getting ready for a wedding?

- **You are the bride:** see [bridal makeup at home](/bridal-makeup-at-home-indore/) for regular, HD and airbrush looks.
- **You are wearing a saree or lehenga:** add [draping at home](/saree-draping-at-home-indore/) to the same visit.
- **You want mehndi too:** book a [mehndi artist at home](/mehndi-artist-at-home-indore/) a day or two before the function.
- **You need a hairstyle:** party hairstyles, blow dry and curls are on our [haircut and hairstyle page](/haircut-at-home-indore/).

## Engagement and reception makeup

Engagement / Reception Makeup is {{price:engagement-makeup}}. It is a full look with the hairstyle for the bride-to-be, so it sits between party makeup and bridal makeup. Draping is separate: saree draping is {{price:saree-draping}} and lehenga or dupatta draping is {{price:lehenga-draping}}. Share your outfit, jewellery and function time on WhatsApp, and book as soon as the date is fixed.

## Makeup artist price list

| Look | Price |
|---|---|
| Family / Guest Makeup | {{price:guest-makeup}} |
| Party Makeup | {{price:party-makeup}} |
| HD Party Makeup | {{price:hd-party-makeup}} |
| Engagement / Reception Makeup | {{price:engagement-makeup}} |
| Eyelash application | {{price:eyelash-application}} |

The final price is confirmed on WhatsApp.
""",
        "steps": ["Discuss your outfit and the look you want", "Skin prep and base", "Eyes, contour and lips", "Setting for long wear", "Saree draping (if booked)"],
        "aftercare": ["Remove makeup gently with a cleanser or micellar water before sleeping.", "Moisturise well after removing makeup.", "For an event, book 2–3 days ahead so we can confirm your preferred time."],
        "faqs": [
            ("How early should I book a makeup artist?", "For weddings and festival dates, book 3–7 days in advance. For other days, 1–2 days' notice is usually enough."),
            ("Do you use my makeup or yours?", "Our artist brings professional products. If you have allergies or prefer your own products, tell us on WhatsApp."),
            ("Can you do makeup for more than one person?", "Yes. Add the services for each person to your booking and tell us the number of people on WhatsApp."),
        ],
    },
]

AREAS = {
    "Central Indore": ["Palasia", "Old Palasia", "New Palasia", "Rajwada", "Sapna Sangeeta", "Tilak Nagar", "Manorama Ganj"],
    "East Indore": ["Vijay Nagar", "Scheme No. 54", "Scheme No. 78", "Nipania", "Khajrana", "Mahalaxmi Nagar", "Bicholi Mardana", "Saket Nagar", "LIG Colony", "MR 10"],
    "West Indore": ["Sudama Nagar", "Annapurna", "Rajendra Nagar", "Bengali Square"],
    "South Indore & AB Road": ["Bhawarkuan", "AB Road", "Rau", "Silicon City"],
}

# Info pages: body is trusted HTML written here. {services_links} is filled in automatically.
INFO_PAGES = [
    {
        "slug": "beauty-offers-indore",
        "name": "Offers",
        "title": "Beauty Combo Offers at Home in Indore | Ready2Glow",
        "description": "Save up to 25% with Ready2Glow combo offers at home in Indore – grooming, glow, party, bridal, mother–daughter and pamper combos. Book on WhatsApp.",
        "h1": "Combo Offers at Home in Indore",
        "intro": "Book two or more services together and pay less than booking them one by one. Pick a combo made for your need – monthly grooming, winter skin, a wedding, or a day with mom – and a trained Ready2Glow beautician comes to your home.",
        "schema_type": "CollectionPage",
        "cards": "offers",
        "body": """
        <h2 class="h-sm">How to book a combo offer</h2>
        <ol class="step-list">
          <li>Tap <strong>Book</strong> on the combo you like, or <strong>Add</strong> it along with other services.</li>
          <li>Fill in your name and address, then press Send in WhatsApp.</li>
          <li>Our team confirms the beautician, time and final price on WhatsApp.</li>
        </ol>
        <h2 class="h-sm">Which combo is right for me?</h2>
        <ul class="tick-list">
          <li><strong>Every month</strong> – Quick Grooming, Student Saver or Sunday Reset cover threading, waxing and cleanup.</li>
          <li><strong>Short on time</strong> – Office Fresh Express fits into a weekday evening.</li>
          <li><strong>Winter and tan</strong> – Winter Skin Rescue for dry skin and cracked heels; Tan-Free for sun tan.</li>
          <li><strong>Weddings</strong> – Backless Blouse Ready, Wedding Guest, Sisters Squad and Complete Bride. For wedding dates, book 3–7 days ahead.</li>
          <li><strong>Family</strong> – Mummy Pamper for your mother, or the Mother–Daughter Combo to glow together.</li>
        </ul>
        <h2 class="h-sm">Good to know</h2>
        <ul class="tick-list">
          <li>A combo is booked for one visit at one address. Group combos say how many people they cover.</li>
          <li>Hair colour and keratin prices are for shoulder-length hair; longer hair costs more. Bridal mehndi price can change with the design.</li>
          <li>You can add more services to any combo – see all {services_links}, or our <a href="../beauty-packages-indore/">beauty packages</a>.</li>
        </ul>
""",
    },
    {
        "slug": "beauty-packages-indore",
        "name": "Packages & Offers",
        "title": "Beauty Packages at Home in Indore | Ready2Glow",
        "description": "Ready2Glow beauty packages at home in Indore – Glow Essentials, Party Ready, Monthly Pamper and Pre-Bridal Glow. Combine services, book on WhatsApp.",
        "h1": "Beauty Packages & Offers at Home in Indore",
        "intro": "Combine your favourite services into one home appointment and save. Every package is done by a trained Ready2Glow beautician at your doorstep in Indore.",
        "schema_type": "WebPage",
        "cards": "packages",
        "body": """
        <h2 class="h-sm">Why book a package?</h2>
        <ul class="tick-list">
          <li><strong>Better value</strong> – packages cost less than booking each service separately.</li>
          <li><strong>One visit</strong> – everything is done in a single home appointment.</li>
          <li><strong>Made for occasions</strong> – party, pre-bridal and monthly grooming packages cover what you need.</li>
        </ul>
        <p>Looking for more ways to save? See our <a href="../beauty-offers-indore/">combo offers</a> – student, winter, wedding, mother–daughter and pamper combos.</p>
        <h2 class="h-sm">Which package should I choose?</h2>
        <ul class="tick-list">
          <li><strong>Glow Essentials</strong> – a quick monthly refresh: cleanup, threading and arms waxing.</li>
          <li><strong>Party Ready</strong> – gold facial, party makeup and saree draping for functions and festivals.</li>
          <li><strong>Monthly Pamper</strong> – facial, legs waxing, manicure and pedicure for complete self-care.</li>
          <li><strong>Pre-Bridal Glow</strong> – a complete pre-wedding routine; book it 2–3 days before the big day. <a href="../pre-bridal-package-indore/">See what the pre-bridal package includes</a>.</li>
        </ul>
        <p>You can also add individual services to any package – see all {services_links}. Planning a wedding? Start with <a href="../bridal-makeup-at-home-indore/">bridal makeup at home</a> and our <a href="../blog/pre-wedding-beauty-timeline/">pre-wedding beauty timeline</a>.</p>
""",
    },
    {
        "slug": "areas-we-serve-indore",
        "name": "Areas We Serve",
        "title": "Home Beautician in Vijay Nagar, Rau & Indore | Ready2Glow",
        "description": "Find a home beautician near you in Indore. We visit Vijay Nagar, Palasia, Nipania, Bhawarkuan, Rau, Annapurna and more, 8 AM to 8 PM, all seven days.",
        "h1": "Home Beautician Service Areas in Indore",
        "intro": "Looking for a beautician at home near you? Ready2Glow beauticians visit homes across Indore. Here are the localities we regularly serve.",
        "schema_type": "WebPage",
        "body": "{areas_html}" + """
        <h2 class="h-sm">Don’t see your area?</h2>
        <p>We are growing across Indore. Send us your locality on WhatsApp and our team will tell you if a beautician is available for your area and time.</p>
        <h2 class="h-sm">How we plan a visit to your area</h2>
        <ul class="tick-list">
          <li><strong>Timings</strong> – appointments run from 8 AM to 8 PM, all seven days.</li>
          <li><strong>Your locality</strong> – add your address in the booking form, or send a landmark on WhatsApp, so the beautician can find you easily.</li>
          <li><strong>Your slot</strong> – the team checks who is available near you and confirms on WhatsApp. If your time is taken, they suggest another.</li>
          <li><strong>Final price</strong> – it is confirmed on WhatsApp before the visit, so there are no surprises at the door.</li>
          <li><strong>Busy dates</strong> – for weddings and festivals, book 3–7 days ahead.</li>
        </ul>
        <h2 class="h-sm">Services available at home</h2>
        <p>All of our {services_links} are available across these areas.</p>
""",
    },
    {
        "slug": "about-us",
        "name": "About Us",
        "title": "About Ready2Glow – Home Beauty Service in Indore",
        "description": "Ready2Glow is a home salon for women in Indore offering facials, waxing, threading, mani-pedi, hair care and makeup at your doorstep.",
        "h1": "About Ready2Glow",
        "intro": "Ready2Glow is a home salon for women in Indore. We bring beauty parlour services to your doorstep – so you can look and feel your best without travelling or waiting at a parlour.",
        "schema_type": "AboutPage",
        "body": """
        <h2 class="h-sm">What we do</h2>
        <p>We offer {services_links} at home. You choose the services you want, agree a date and time with us on WhatsApp, and a trained beautician arrives at your door with everything needed for the appointment.</p>
        <h2 class="h-sm">Who comes to your home?</h2>
        <p>A female beautician. Our team matches your booking to a beautician who does the services you chose, then confirms her visit and time on WhatsApp. If you liked someone who visited before, mention her name on WhatsApp and we will check if she is free.</p>
        <p>First time booking a beautician at home? Read our <a href="../blog/is-home-salon-service-safe/">home salon safety checklist</a> and <a href="../blog/home-beauty-parlour-indore/">first-visit guide</a>.</p>
        <h2 class="h-sm">Our promise</h2>
        <ul class="tick-list">
          <li><strong>Hygiene first</strong> – sanitised tools and single-use items such as wax strips, spatulas and threads for every customer.</li>
          <li><strong>Trained, verified beauticians</strong> – our beauticians are ID-verified and experienced in skin, hair and makeup services.</li>
          <li><strong>Clear pricing</strong> – prices are listed on our website, and your estimated total is shown before you book.</li>
          <li><strong>Your time, your place</strong> – appointments from 8 AM to 8 PM, all seven days.</li>
        </ul>
        <h2 class="h-sm">How booking works</h2>
        <ol class="step-list">
          <li>Add the services you want to your booking.</li>
          <li>Enter your name. You can add your address too.</li>
          <li>WhatsApp opens with your booking request – just press Send.</li>
          <li>Our team replies to fix the date and time and confirm your beautician.</li>
        </ol>
        <h2 class="h-sm">Find us on Google</h2>
        <p>You can see Ready2Glow on <a href="https://maps.app.goo.gl/eJLZRbQXYgYMX61b9" target="_blank" rel="noopener">Google Maps</a>. If we have visited you, an honest review there helps other women in Indore decide.</p>
""",
    },
    {
        "slug": "contact-us",
        "name": "Contact Us",
        "title": "Contact Ready2Glow – Book Home Beauty Services in Indore",
        "description": "Contact Ready2Glow on WhatsApp or call +91 88203 69048 to book home beauty services in Indore. Open 8 AM – 8 PM, all days.",
        "h1": "Contact Ready2Glow",
        "intro": "Questions or bookings – we’re happy to help. The fastest way to reach us is WhatsApp.",
        "schema_type": "ContactPage",
        "body": """
        <div class="contact-cards">
          <a class="contact-card" href="https://wa.me/918820369048" target="_blank" rel="noopener"><span class="contact-ico wa" aria-hidden="true">{wa_svg}</span><strong>WhatsApp</strong><span>+91 88203 69048</span></a>
          <a class="contact-card" href="tel:+918820369048"><span class="contact-ico call" aria-hidden="true">{call_svg}</span><strong>Call</strong><span>+91 88203 69048</span></a>
          <a class="contact-card" href="https://www.instagram.com/ready2gloww/" target="_blank" rel="noopener"><span class="contact-ico ig" aria-hidden="true">{ig_svg}</span><strong>Instagram</strong><span>@ready2gloww</span></a>
        </div>
        <h2 class="h-sm">Timings</h2>
        <p>8:00 AM – 8:00 PM, Monday to Sunday.</p>
        <h2 class="h-sm">Service area</h2>
        <p>We provide home beauty services across Indore, Madhya Pradesh. <a href="../areas-we-serve-indore/">See the areas we serve</a>.</p>
        <h2 class="h-sm">What to send us on WhatsApp</h2>
        <ul class="tick-list">
          <li>The services you want, and how many people they are for</li>
          <li>Your locality in Indore and a nearby landmark</li>
          <li>Your preferred date and time, plus a second choice</li>
          <li>Any allergy, sensitive skin or recent skin treatment</li>
          <li>For bridal makeup or mehndi, the function time and a reference photo</li>
        </ul>
        <h2 class="h-sm">Need to change a booking?</h2>
        <p>Message us on the same WhatsApp chat as early as you can with the new date or time. The team will tell you which slots are open.</p>
        <h2 class="h-sm">Book an appointment</h2>
        <p>Choose from our {services_links}, then tap <strong>Book Now</strong> to send your booking request on WhatsApp.</p>
        <p><button type="button" class="btn-wa js-open-booking">{wa_svg} Book Now on WhatsApp</button></p>
""",
    },
    {
        "slug": "privacy-policy",
        "name": "Privacy Policy",
        "title": "Privacy Policy | Ready2Glow",
        "description": "How Ready2Glow handles the information you share when booking home beauty services in Indore.",
        "h1": "Privacy Policy",
        "intro": "This page explains what information we use when you book with Ready2Glow and how we handle it.",
        "schema_type": "WebPage",
        "body": """
        <p><em>Last updated: {today_long}</em></p>
        <h2 class="h-sm">Information you share</h2>
        <p>When you book, the booking form asks for your name and, if you want to add it, your address. This information is <strong>not sent to or stored on our website’s servers</strong>. It is placed into a WhatsApp message on your own device, and it is only shared with us if you choose to press Send in WhatsApp. When you send it, we also see your WhatsApp number and anything else you write in the chat, such as your preferred date and time.</p>
        <h2 class="h-sm">How we use it</h2>
        <p>We use the details in your WhatsApp messages only to confirm and provide your appointment, contact you about it, and reply to your questions. We do not sell or rent your information.</p>
        <h2 class="h-sm">WhatsApp</h2>
        <p>Messages you send us are delivered through WhatsApp, which is operated by WhatsApp LLC under its own privacy policy and terms.</p>
        <h2 class="h-sm">Information stored in your browser</h2>
        <p>To keep your selected services while you browse, the website stores the list of selected services in your browser’s local storage. It does not include your name or address, and you can clear it at any time by removing the services or clearing your browser data.</p>
        <h2 class="h-sm">Website analytics</h2>
        <p>We use Google Tag Manager and Google Analytics to understand how the website is used, such as which pages are visited, which services are added to a booking request, and whether the WhatsApp or call buttons are tapped. Google Analytics uses cookies and receives technical details such as your device type and approximate location. We do not send it the name or address you enter in the booking form. You can block analytics cookies in your browser settings.</p>
        <h2 class="h-sm">Third-party services</h2>
        <p>The website loads fonts from Google Fonts, which may receive your IP address as part of delivering the font files. The site is hosted on GitHub Pages.</p>
        <h2 class="h-sm">Photo credits</h2>
        <p>Some service photos come from Wikimedia Commons and are cropped for this site: mehndi application by <a href="https://commons.wikimedia.org/wiki/File:Application_of_mehendi_(henna)_design_on_hand_in_India.jpg" rel="nofollow">The open draft</a> (CC BY-SA 4.0); mehndi palm by <a href="https://commons.wikimedia.org/wiki/File:MEHNDI-93.jpg" rel="nofollow">Antony Trivet</a> (CC BY-SA 4.0); bridal eye makeup by <a href="https://commons.wikimedia.org/wiki/File:Indian_bride_with_false_eyelashes.jpg" rel="nofollow">Jodhsingh pabla</a> (CC BY-SA 4.0); foot massage by <a href="https://commons.wikimedia.org/wiki/File:Massage_aux_thermes_de_Digne.jpg" rel="nofollow">Alpes de Haute Provence</a> (CC BY 2.0); pedicured feet by <a href="https://commons.wikimedia.org/wiki/File:Foot_Art_by_@FlexiLexi.jpg" rel="nofollow">FlexiLexi18</a> (CC BY-SA 4.0); bride’s hands by <a href="https://commons.wikimedia.org/wiki/File:Hindu_Bride_from_bihar.jpg" rel="nofollow">Delhi bird</a> (CC BY-SA 4.0). Licences: <a href="https://creativecommons.org/licenses/by-sa/4.0/" rel="nofollow">CC BY-SA 4.0</a>, <a href="https://creativecommons.org/licenses/by/2.0/" rel="nofollow">CC BY 2.0</a>.</p>
        <h2 class="h-sm">Contact</h2>
        <p>For questions about this policy or to ask us to delete your booking messages, contact us on WhatsApp at +91 88203 69048.</p>
""",
    },
]

# Bookable landing pages written in tools/content/*.md: (slug, short name, link text)
EXTRA_SERVICES = [
    ("haircut-at-home-indore", "haircuts", "Haircut at Home"),
    ("nail-art-gel-polish-at-home-indore", "nail art and gel polish", "Nail Art & Gel Polish at Home"),
    ("body-polishing-massage-at-home-indore", "body polishing and massage", "Body Polishing & Massage at Home"),
    ("pre-bridal-package-indore", "pre-bridal package", "Pre-Bridal Package at Home"),
    ("bridal-makeup-at-home-indore", "bridal makeup", "Bridal Makeup at Home"),
    ("saree-draping-at-home-indore", "saree draping", "Saree Draping at Home"),
    ("mehndi-artist-at-home-indore", "mehndi", "Mehndi Artist at Home"),
]

CONTENT = []   # released pages from tools/content, filled in at build time
ALL_SLUGS = [p["slug"] for p in PAGES] + [p["slug"] for p in INFO_PAGES]

# Related guides shown on each service page (slug → must exist in tools/content/)
_HOW_OFTEN = ("How often to get a facial, waxing and threading", "blog/how-often-facial-waxing-threading")
_VS = ("Home salon vs beauty parlour", "blog/home-salon-vs-beauty-parlour")
GUIDES = {
    "facials": [("Winter skin care routine", "blog/winter-skin-care-indore"),
                ("Body polishing: steps, prices and timing", "blog/body-polishing-at-home-indore"),
                ("Cleanup vs facial – which one do you need?", "blog/cleanup-vs-facial"),
                ("Gold facial vs fruit facial", "blog/gold-facial-vs-fruit-facial"), _HOW_OFTEN],
    "waxing": [("Rica vs honey vs chocolate wax", "blog/rica-vs-honey-vs-chocolate-wax"),
               ("Waxing: how to prepare and aftercare", "blog/waxing-before-and-after-care"),
               ("Threading vs waxing for the face", "blog/threading-vs-waxing-face"), _HOW_OFTEN],
    "threading": [("Threading vs waxing for upper lip, eyebrows and face", "blog/threading-vs-waxing-face"), _HOW_OFTEN,
                  ("Is home salon service safe?", "blog/is-home-salon-service-safe")],
    "mani-pedi": [("Gel polish vs nail art vs French tips", "blog/gel-polish-nail-art-guide"),
                  ("Manicure vs pedicure vs spa pedicure", "blog/manicure-vs-pedicure-vs-spa-pedicure"), _HOW_OFTEN, _VS],
    "hair": [("Winter skin care routine", "blog/winter-skin-care-indore"), ("Is hair spa good for your hair?", "blog/hair-spa-benefits"), _HOW_OFTEN, _VS],
    "makeup": [("Bridal makeup cost in Indore", "blog/bridal-makeup-cost-indore"),
               ("Wedding mehndi: darker colour and aftercare", "blog/wedding-season-mehndi-guide"),
               ("Wedding guest beauty prep", "blog/wedding-guest-beauty-prep"),
               ("Pre-wedding beauty timeline", "blog/pre-wedding-beauty-timeline")],
}

# --------------------------------------------------------------------------
# Service menu (tools/services.json is the single source of truth)
# --------------------------------------------------------------------------
SERVICES = json.load(open(os.path.join(ROOT, "tools", "services.json"), encoding="utf-8"))
CATS = SERVICES["categories"]
CAT_BY_ID = {c["id"]: c for c in CATS}
PACKAGES = SERVICES["packages"]
WA_LINK = "https://wa.me/918820369048"

REVIEWS = json.load(open(os.path.join(ROOT, "tools", "reviews.json"), encoding="utf-8"))
MAPS_LINK = "https://maps.app.goo.gl/eJLZRbQXYgYMX61b9"

def reviews_block(tag, title="What Customers Say on Google"):
    """Word-for-word Google reviews. No review schema on purpose: Google ignores self-published ratings."""
    rs = [r for r in REVIEWS["reviews"] if tag in r["tags"]]
    if not rs:
        return ""
    cards = "\n".join(f'''          <li class="review"><blockquote lang="{r["lang"]}">{E(r["text"])}</blockquote><p class="review-by">{E(r["name"])} <span>· Google review</span></p></li>''' for r in rs)
    return f'''    <section class="section section-tight" aria-label="Customer reviews">
      <div class="container">
        <h2 class="h-sm">{E(title)}</h2>
        <ul class="reviews">
{cards}
        </ul>
        <p class="areas">Copied word for word in {E(REVIEWS["copied"])}. <a href="{MAPS_LINK}" target="_blank" rel="noopener">See all our reviews on Google</a>.</p>
      </div>
    </section>'''

def rupee(n):
    return "₹" + f"{n:,}"

def img_exists(name):
    return bool(name) and os.path.exists(os.path.join(ROOT, "images", name))

ITEMS, ITEM_BY_ID, OPTION_BY_ID = [], {}, {}
for c in CATS:
    for g in c["groups"]:
        for it in g["items"]:
            if it["id"] in ITEM_BY_ID:
                raise SystemExit(f"services.json: duplicate id {it['id']}")
            it["cat"], it["group"] = c["id"], g["name"]
            # image: the item's own photo ("image" also puts it in the home grid), else "thumb", else the group's, else the category's
            it["img"] = next((x for x in (it.get("image"), it.get("thumb"), g.get("image"), c.get("image")) if img_exists(x)), "cleanup.jpg")
            if it.get("variants"):
                it["options"] = [{"id": f'{it["id"]}-{v["key"]}', "label": v["label"], "price": v["price"],
                                  "name": f'{it["name"]} ({v["label"]})'} for v in it["variants"]]
                d = next((o for o in it["options"] if o["id"] == f'{it["id"]}-{it.get("default")}'), it["options"][0])
            else:
                it["options"] = [{"id": it["id"], "label": "", "price": it["price"], "name": it["name"]}]
                d = it["options"][0]
            it["default_opt"] = d
            it["min_price"] = min(o["price"] for o in it["options"])
            it["max_price"] = max(o["price"] for o in it["options"])
            for o in it["options"]:
                if o["id"] in OPTION_BY_ID:
                    raise SystemExit(f"services.json: duplicate option id {o['id']}")
                OPTION_BY_ID[o["id"]] = dict(o, item=it)
            ITEMS.append(it)
            ITEM_BY_ID[it["id"]] = it
for p in PACKAGES:
    for i in p["includes"]:
        if i not in OPTION_BY_ID:
            raise SystemExit(f"services.json: package {p['id']} includes unknown option '{i}'")
    p["mrp"] = sum(OPTION_BY_ID[i]["price"] for i in p["includes"])
    if p["mrp"] <= p["price"]:
        raise SystemExit(f"services.json: package {p['id']} must cost less than its services (₹{p['mrp']})")
    p["off"] = round((p["mrp"] - p["price"]) * 100 / p["mrp"])
    p["desc"] = " + ".join(OPTION_BY_ID[i]["name"] for i in p["includes"])

# Combo offers (services.json "offers"): shown on the offers page, the home page and the service menu.
# includes: option ids; "party-makeup*3" = three of it; {"id": ..., "label": ...} renames a line.
OFFER_GROUPS = SERVICES.get("offer_groups", [])
OFFERS = SERVICES.get("offers", [])
OFFERS_SLUG = "beauty-offers-indore"
for o in OFFERS:
    o["key"], o["lines"], o["mrp"] = o["id"].removeprefix("offer-"), [], 0
    if o["group"] not in {g["id"] for g in OFFER_GROUPS}:
        raise SystemExit(f"services.json: offer {o['id']} has unknown group '{o['group']}'")
    for inc in o["includes"]:
        oid, label = (inc["id"], inc.get("label")) if isinstance(inc, dict) else (inc, None)
        oid, _, qty = oid.partition("*")
        qty = int(qty or 1)
        if oid not in OPTION_BY_ID:
            raise SystemExit(f"services.json: offer {o['id']} includes unknown option '{oid}'")
        o["mrp"] += OPTION_BY_ID[oid]["price"] * qty
        o["lines"].append((label or OPTION_BY_ID[oid]["name"] + (f" × {qty}" if qty > 1 else ""), OPTION_BY_ID[oid]["price"] * qty))
    if o["mrp"] <= o["price"]:
        raise SystemExit(f"services.json: offer {o['id']} must cost less than its services (₹{o['mrp']})")
    o["off"] = round((o["mrp"] - o["price"]) * 100 / o["mrp"])
    o["desc"] = " + ".join(l for l, _ in o["lines"])

# --------------------------------------------------------------------------
# Prices in page text. Never type a service price by hand; write a token:
#   {{price:gold-facial}}                        one service (types: full-arms-waxing-rica)
#   {{price:manicure + pedicure}}                a total; "-" gives a saving, "10*nail-art" multiplies
#   {{price:pkg-pre-bridal}} / {{price:pkg-pre-bridal.mrp}}   package price / its services booked alone
#   {{market:₹5,000}}                            somebody else's price, shown as typed
# --------------------------------------------------------------------------
PRICE_OF = {k: o["price"] for k, o in OPTION_BY_ID.items()}
for p in PACKAGES:
    PRICE_OF[p["id"]], PRICE_OF[p["id"] + ".mrp"] = p["price"], p["mrp"]
for o in OFFERS:
    PRICE_OF[o["id"]], PRICE_OF[o["id"] + ".mrp"] = o["price"], o["mrp"]

def fill_prices(text, where):
    def value(m):
        total = 0
        for n, term in enumerate(re.split(r"\s+(?=[+-]\s)", m.group(1).strip())):
            t = re.fullmatch(r"(?:([+-])\s+)?(?:(\d+)\*)?([a-z0-9][a-z0-9.-]*)", term)
            if not t or (n > 0) != bool(t.group(1)) or t.group(3) not in PRICE_OF:
                raise SystemExit(f"{where}: cannot read price '{m.group(0)}'")
            total += (-1 if t.group(1) == "-" else 1) * int(t.group(2) or 1) * PRICE_OF[t.group(3)]
        if total <= 0:
            raise SystemExit(f"{where}: '{m.group(0)}' is not a positive amount")
        return rupee(total)
    typed = re.search(r"₹\s?\d[\d,]*", re.sub(r"\{\{market:[^}]*\}\}", "", text))
    if typed:
        raise SystemExit(f"{where}: '{typed.group(0)}' is typed by hand – use {{{{price:service-id}}}} so it follows tools/services.json")
    text = re.sub(r"\{\{price:([^}]*)\}\}", value, text)
    return re.sub(r"\{\{market:([^}]*)\}\}", r"\1", text)

def fill_all(v, where):
    if isinstance(v, str):
        return fill_prices(v, where)
    if isinstance(v, (list, tuple)):
        return type(v)(fill_all(x, where) for x in v)
    return {k: fill_all(x, where) for k, x in v.items()} if isinstance(v, dict) else v

PAGES[:] = [fill_all(p, p["slug"]) for p in PAGES]
INFO_PAGES[:] = [fill_all(p, p["slug"]) for p in INFO_PAGES]

def cats_for_page(p):
    cs = [c for c in CATS if c.get("page") == p["slug"]]
    return sorted(cs, key=lambda c: c["id"] != p["cat"])   # the page's main category first

def price_label(it):
    return ("from " if it.get("from") else "") + rupee(it["default_opt"]["price"])

def search_text(it):
    c = CAT_BY_ID[it["cat"]]
    bits = [it["name"], it["desc"], c["name"], it["group"], it.get("keywords", "")] + [o["label"] for o in it["options"]]
    return E(" ".join(b for b in bits if b).lower())

def variant_select(it, cls):
    if len(it["options"]) < 2:
        return ""
    label = "Wax type" if it["cat"] == "waxing" else "Type"
    opts = "".join(
        f'<option value="{o["id"]}" data-name="{E(o["name"])}" data-price="{o["price"]}"'
        f'{" selected" if o is it["default_opt"] else ""}>{E(o["label"])} · {rupee(o["price"])}</option>'
        for o in it["options"])
    return (f'<label class="{cls}"><span class="visually-hidden">{label} for {E(it["name"])}</span>'
            f'<select class="js-variant">{opts}</select></label>')

def svc_attrs(it):
    d = it["default_opt"]
    return f'data-id="{d["id"]}" data-name="{E(d["name"])}" data-price="{d["price"]}" data-cat="{it["cat"]}"'

TONES = ("lilac", "pink")

def render_card(it, n=0, extra=False):
    """Photo card (home page grid, blog pages)."""
    return f'''        <article class="svc{" is-extra" if extra else ""}" {svc_attrs(it)}>
          <div class="svc-media tone-{TONES[n % 2]}">
            <img src="images/{it["img"]}" alt="{E(it["name"])} at home in Indore" width="300" height="300" loading="lazy" decoding="async">
            <span class="svc-added" aria-hidden="true">✓ Added</span>
          </div>
          <h3 class="svc-name">{E(it["name"])}</h3>
          <p class="svc-desc">{E(it["desc"])}</p>
          {variant_select(it, "svc-variant")}
          <p class="svc-price">{price_label(it)}</p>
          <div class="svc-actions">
            <button type="button" class="pill pill-outline js-toggle" aria-pressed="false">Add</button>
            <button type="button" class="pill pill-solid js-book">Book</button>
          </div>
          <button type="button" class="svc-remove js-remove">Remove</button>
        </article>'''

def render_pkg_card(p):
    return f'''        <article class="svc deal" data-id="{p["id"]}" data-name="{E(p["name"])}" data-price="{p["price"]}" data-cat="packages">
          <div class="svc-media tone-warm">
            <img src="images/{p["image"]}" alt="{E(p["name"].replace(" Package", ""))} beauty package at home in Indore" width="300" height="300" loading="lazy" decoding="async">
            <span class="deal-tag">{p["off"]}% OFF</span><span class="svc-added" aria-hidden="true">✓ Added</span>
          </div>
          <h3 class="svc-name">{E(p["name"])}</h3>
          <p class="svc-desc">{E(p["desc"])}</p>
          <p class="svc-price">{rupee(p["price"])} <s>{rupee(p["mrp"])}</s></p>
          <div class="svc-actions">
            <button type="button" class="pill pill-outline js-toggle" aria-pressed="false">Add</button>
            <button type="button" class="pill pill-solid js-book">Book</button>
          </div>
          <button type="button" class="svc-remove js-remove">Remove</button>
        </article>'''

def render_offer_card(o, up=""):
    """Picture-led offer card: photo collage with name and % off, then price and buttons.
    The list of services folds away under "What's included"."""
    photos = [x for x in o.get("photos", []) if img_exists(x)][:3] or [o["image"]]
    imgs = "".join(f'<img class="oc-p{n + 1}" src="{up}images/{x}" alt="" width="300" height="300" loading="lazy" decoding="async">'
                   for n, x in enumerate(photos))
    lines = "".join(f'<li><span>{E(l)}</span><span>{rupee(pr)}</span></li>' for l, pr in o["lines"])
    note = f'<p class="oc-note">{E(o["note"])}</p>' if o.get("note") else ""
    return f'''        <article class="svc offer-card" data-id="{o["id"]}" data-name="{E(o["name"])}" data-price="{o["price"]}" data-cat="offers" data-group="{o["group"]}">
          <div class="oc-media oc-n{len(photos)}">
            {imgs}
            <span class="oc-tag">{E(o["tag"])}</span>
            <span class="oc-off"><b>{o["off"]}%</b>OFF</span>
            <div class="oc-title">
              <h3 class="oc-name">{E(o["name"])}</h3>
              <p class="oc-for">{E(o["tagline"])}</p>
            </div>
            <span class="svc-added" aria-hidden="true">✓ Added</span>
          </div>
          <div class="oc-body">
            <div class="oc-price"><p><strong>{rupee(o["price"])}</strong> <s>{rupee(o["mrp"])}</s></p><span class="oc-save">You save {rupee(o["mrp"] - o["price"])}</span></div>
            <details class="oc-inc">
              <summary>What’s included · {len(o["lines"])} services</summary>
              <ul>{lines}</ul>{note}
            </details>
            <div class="oc-actions">
              <button type="button" class="pill pill-outline js-toggle" aria-pressed="false">Add</button>
              <button type="button" class="pill pill-solid js-book">Book Now</button>
            </div>
          </div>
          <button type="button" class="svc-remove js-remove">Remove</button>
        </article>'''

def render_offers_sections(up="../"):
    out = []
    chips = ('<div class="chips offer-chips" role="group" aria-label="Filter offers">'
             '<button type="button" class="chip is-active" data-offer-filter="all" aria-pressed="true">All Offers</button>'
             + "".join(f'<button type="button" class="chip" data-offer-filter="{g["id"]}" aria-pressed="false">{E(g["name"])}</button>' for g in OFFER_GROUPS)
             + "</div>")
    for g in OFFER_GROUPS:
        cards = "\n".join(render_offer_card(o, up) for o in OFFERS if o["group"] == g["id"])
        out.append(f'''      <div class="offer-group" id="offers-{g["id"]}" data-group="{g["id"]}">
        <h2 class="h-sm offer-group-title">{E(g["name"])}</h2>
        <p class="offer-group-note">{E(g["note"])}</p>
        <div class="offer-grid">
{cards}
        </div>
      </div>''')
    return f'''
    <section class="section" id="services" aria-label="Combo offers">
      <div class="container">
        {chips}
{chr(10).join(out)}
        <p class="offer-small">Savings are against booking the same services one by one at our <a href="{up}home-salon-price-list-indore/">listed prices</a>. The final price is confirmed on WhatsApp.</p>
      </div>
    </section>
'''

def home_offers_block():
    feat = [o for o in OFFERS if o.get("featured")][:4] or OFFERS[:4]
    return "\n".join(render_offer_card(o) for o in feat)

def offers_cta_block():
    """Home page banner that sends visitors to the offers page (no cards on the home page)."""
    if not OFFERS:
        return ""
    best = max(o["off"] for o in OFFERS)
    cheapest = min(OFFERS, key=lambda o: o["price"])
    pics = [o["photos"][0] for o in OFFERS if o.get("featured") and o.get("photos")][:3]
    imgs = "".join(f'<img src="images/{x}" alt="" width="300" height="300" loading="lazy" decoding="async">' for x in pics)
    links = "".join(f'<a class="ocb-chip" href="{OFFERS_SLUG}/#offers-{g["id"]}">{E(g["name"].replace(" Combos", ""))}</a>' for g in OFFER_GROUPS)
    return f'''        <div class="offers-cta">
          <div class="ocb-text">
            <p class="ocb-eyebrow">{len(OFFERS)} Combo Offers</p>
            <h2 class="ocb-title">Book More, Save up to {best}%</h2>
            <p class="ocb-sub">Combos for grooming, glow, weddings and pamper days – from just {rupee(cheapest["price"])}.</p>
            <div class="ocb-chips">{links}</div>
            <a class="ocb-btn" href="{OFFERS_SLUG}/">View All Offers <span aria-hidden="true">→</span></a>
          </div>
          <a class="ocb-pics" href="{OFFERS_SLUG}/" aria-label="See all combo offers">{imgs}<span class="ocb-badge"><b>{best}%</b>OFF</span></a>
        </div>'''

def render_offer_row(o, up):
    s = E(" ".join([o["name"], o["tagline"], o["desc"], "combo offer deal package"]).lower())
    return f'''            <article class="svc menu-item" data-id="{o["id"]}" data-name="{E(o["name"])}" data-price="{o["price"]}" data-cat="packages" data-search="{s}">
              <img class="mi-img" src="{up}images/{o["image"]}" alt="" width="64" height="64" loading="lazy" decoding="async">
              <div class="mi-info">
                <h4 class="mi-name">{E(o["name"])} <span class="mi-off">{o["off"]}% OFF</span></h4>
                <p class="mi-desc">{E(o["desc"])}</p>
              </div>
              <div class="mi-buy">
                <p class="svc-price mi-price">{rupee(o["price"])} <s>{rupee(o["mrp"])}</s></p>
                <button type="button" class="pill pill-outline js-toggle" aria-pressed="false">Add</button>
              </div>
            </article>'''

def render_row(it, up):
    return f'''            <article class="svc menu-item" {svc_attrs(it)} data-search="{search_text(it)}">
              <img class="mi-img" src="{up}images/{it["img"]}" alt="" width="64" height="64" loading="lazy" decoding="async">
              <div class="mi-info">
                <h4 class="mi-name">{E(it["name"])}</h4>
                <p class="mi-desc">{E(it["desc"])}</p>
              </div>
              <div class="mi-buy">
                {variant_select(it, "mi-variant")}
                <p class="svc-price mi-price">{price_label(it)}</p>
                <button type="button" class="pill pill-outline js-toggle" aria-pressed="false">Add</button>
              </div>
            </article>'''

def render_pkg_row(p, up):
    s = E(" ".join([p["name"], p["desc"], "package combo offer deal"]).lower())
    return f'''            <article class="svc menu-item" data-id="{p["id"]}" data-name="{E(p["name"])}" data-price="{p["price"]}" data-cat="packages" data-search="{s}">
              <img class="mi-img" src="{up}images/{p["image"]}" alt="" width="64" height="64" loading="lazy" decoding="async">
              <div class="mi-info">
                <h4 class="mi-name">{E(p["name"])} <span class="mi-off">{p["off"]}% OFF</span></h4>
                <p class="mi-desc">{E(p["desc"])}</p>
              </div>
              <div class="mi-buy">
                <p class="svc-price mi-price">{rupee(p["price"])} <s>{rupee(p["mrp"])}</s></p>
                <button type="button" class="pill pill-outline js-toggle" aria-pressed="false">Add</button>
              </div>
            </article>'''

SEARCH_SVG = '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M10 2a8 8 0 0 1 6.3 12.9l5.4 5.4-1.4 1.4-5.4-5.4A8 8 0 1 1 10 2Zm0 2a6 6 0 1 0 0 12 6 6 0 0 0 0-12Z"/></svg>'

SEARCH_EXAMPLES = {"waxing": "rica, full legs", "threading": "eyebrow, upper lip", "facials": "gold facial, cleanup",
                   "bleach-detan": "d-tan", "body-care": "body polishing", "mani-pedi": "spa pedicure", "nails": "gel polish",
                   "hair": "hair spa, keratin", "makeup": "bridal makeup", "mehndi": "mehndi"}

def render_menu(cats, up, packages=False, show_titles=True):
    """Searchable, filterable service menu (full menu page and category pages)."""
    total = sum(len(g["items"]) for c in cats for g in c["groups"]) + (len(PACKAGES) + len(OFFERS) if packages else 0)
    placeholder = ("Search waxing, facial, mehndi…" if len(cats) > 3
                   else "Search e.g. " + ", ".join(SEARCH_EXAMPLES[c["id"]] for c in cats[:2]))
    chip_list = [(c["id"], c["name"]) for c in cats] + ([("packages", "Packages")] if packages else [])
    chips = ""
    if len(chip_list) > 1:
        chips = ('\n          <div class="chips menu-chips" role="group" aria-label="Filter by category">'
                 '<button type="button" class="chip is-active" data-menu-filter="all" aria-pressed="true">All</button>'
                 + "".join(f'<button type="button" class="chip" data-menu-filter="{cid}" aria-pressed="false">{E(nm)}</button>' for cid, nm in chip_list)
                 + "</div>")
    sections = []
    for c in cats:
        groups = []
        for g in c["groups"]:
            note = f'\n            <p class="menu-note">{E(g["note"])}</p>' if g.get("note") else ""
            rows = "\n".join(render_row(it, up) for it in g["items"])
            groups.append(f'''          <details class="menu-group" open>
            <summary><h3 class="menu-group-title">{E(g["name"])}</h3><span class="menu-group-count js-group-count">{len(g["items"])}</span></summary>{note}
            <div class="menu-list">
{rows}
            </div>
          </details>''')
        title = f'\n          <h2 class="menu-cat-title" id="cat-{c["id"]}-title">{E(c["name"])}</h2>' if show_titles else ""
        sections.append(f'''        <section class="menu-cat" id="cat-{c["id"]}" data-cat="{c["id"]}" aria-label="{E(c["name"])}">{title}
{chr(10).join(groups)}
        </section>''')
    if packages:
        rows = "\n".join(render_pkg_row(p, up) for p in PACKAGES)
        offer_rows = "\n".join(render_offer_row(o, up) for o in OFFERS)
        sections.append(f'''        <section class="menu-cat" id="cat-packages" data-cat="packages" aria-label="Packages">
          <h2 class="menu-cat-title">Packages &amp; Offers</h2>
          <details class="menu-group" open>
            <summary><h3 class="menu-group-title">Value Packages</h3><span class="menu-group-count js-group-count">{len(PACKAGES)}</span></summary>
            <p class="menu-note">Several services in one visit, for less than booking them separately.</p>
            <div class="menu-list">
{rows}
            </div>
          </details>
          <details class="menu-group" open>
            <summary><h3 class="menu-group-title">Combo Offers</h3><span class="menu-group-count js-group-count">{len(OFFERS)}</span></summary>
            <p class="menu-note">Combos for every need – grooming, glow, party, wedding and pamper. <a href="{up}{OFFERS_SLUG}/">See all offers with posters</a>.</p>
            <div class="menu-list">
{offer_rows}
            </div>
          </details>
        </section>''')
    return f'''        <div class="menu js-menu">
          <div class="menu-tools">
            <div class="search-box">{SEARCH_SVG}<input type="search" class="js-menu-search" placeholder="{E(placeholder)}" aria-label="Search services" autocomplete="off" enterkeyhint="search"></div>{chips}
          </div>
          <p class="menu-status js-menu-status" aria-live="polite"></p>
{chr(10).join(sections)}
          <div class="menu-empty js-menu-empty" hidden>
            <p>No services match “<span class="js-menu-q"></span>”.</p>
            <p>Tell us what you need and we’ll arrange it. <a class="btn-wa btn-wa-sm" href="{WA_LINK}" target="_blank" rel="noopener">Ask on WhatsApp</a></p>
          </div>
        </div>'''

def price_rows(it):
    """(name, price text) rows for price tables – one row per variant."""
    if len(it["options"]) > 1:
        return [(o["name"], rupee(o["price"])) for o in it["options"]]
    return [(it["name"], price_label(it))]

def offers_ld(items):
    out = []
    for it in items:
        svc = {"@type": "Service", "name": it["name"], "description": it["desc"]}
        if len(it["options"]) > 1:
            out.append({"@type": "AggregateOffer", "lowPrice": str(it["min_price"]), "highPrice": str(it["max_price"]),
                        "offerCount": str(len(it["options"])), "priceCurrency": "INR", "itemOffered": svc})
        else:
            out.append({"@type": "Offer", "price": str(it["min_price"]), "priceCurrency": "INR", "itemOffered": svc})
    return out

def page_items(p):
    return [it for c in cats_for_page(p) for g in c["groups"] for it in g["items"]]

def page_start_price(p):
    """(label, price) shown in the page hero and on the home tile.
    "from" in PAGES picks a representative service, so a small add-on never sets the headline price."""
    if p.get("from"):
        label, item_id = p["from"]
        return label, ITEM_BY_ID[item_id]["min_price"]
    return "Starting at", min(it["min_price"] for g in cats_for_page(p)[0]["groups"] for it in g["items"])

# --------------------------------------------------------------------------
# Generated blocks inside index.html (between <!-- GEN:x --> markers)
# --------------------------------------------------------------------------
INDEX_PATH = os.path.join(ROOT, "index.html")
index = open(INDEX_PATH, encoding="utf-8").read()

def gen_block(text, name, content):
    pat = re.compile(rf"(<!-- GEN:{name} -->\n).*?(\s*<!-- /GEN:{name} -->)", re.S)
    if not pat.search(text):
        raise SystemExit(f"index.html: missing <!-- GEN:{name} --> markers")
    return pat.sub(lambda m: m.group(1) + content + m.group(2), text, count=1)

def home_services_block():
    photo = [it for it in ITEMS if it.get("image") and img_exists(it["image"])]
    # Curated order (services.json "home_order"): variety and popular services first, the rest after
    rank = {i: n for n, i in enumerate(SERVICES.get("home_order", []))}
    photo.sort(key=lambda it: rank.get(it["id"], len(rank)))
    first_seen = [it["cat"] for it in photo]
    cats_with = sorted((c for c in CATS if c["id"] in first_seen), key=lambda c: first_seen.index(c["id"]))
    chips = "\n".join(f'          <button type="button" class="chip" data-filter="{c["id"]}" aria-pressed="false">{E(c["name"])}</button>' for c in cats_with)
    cards_html = "\n".join(render_card(it, n, extra=n >= 12) for n, it in enumerate(photo))
    total = len(ITEMS) + len(PACKAGES)
    return f'''        <form class="search-box search-home" action="services/" method="get" role="search">
          {SEARCH_SVG}<input type="search" name="q" placeholder="Search waxing, facial, mehndi…" aria-label="Search all services" autocomplete="off" enterkeyhint="search">
          <button type="submit" class="search-go">Search</button>
        </form>
        <div class="chips" role="group" aria-label="Filter by category">
          <button type="button" class="chip is-active" data-filter="all" aria-pressed="true">All</button>
{chips}
        </div>
        <div class="grid js-services-grid">
{cards_html}
        </div>
        <div class="center center-gap"><button type="button" class="btn-ghost js-view-all" aria-expanded="false">View All</button> <a class="btn-pink" href="services/">Full Menu &amp; Prices ({total} services) →</a></div>'''

def tile_price(text, slug, label, price):
    return re.sub(rf'(<a class="cat-tile" href="{slug}/">.*?<span class="cat-from">)[^<]*<b>₹[\d,]+(</b>)',
                  lambda m: f"{m.group(1)}{E(label)} <b>{rupee(price)}{m.group(2)}", text, count=1, flags=re.S)

def asset_versions(text):
    """Add ?v=<hash of the file> to the stylesheet and script links, so browsers fetch new files after a change."""
    def fix(m):
        path = os.path.join(ROOT, m.group(2))
        if not os.path.exists(path):
            return m.group(0)
        v = hashlib.md5(open(path, "rb").read()).hexdigest()[:8]
        return f'{m.group(1)}{m.group(2)}?v={v}"'
    return re.sub(r'((?:href|src)=")((?:css|js)/[\w.-]+\.(?:css|js))(?:\?v=\w+)?"', fix, text)

def patch_index(text):
    text = asset_versions(text)
    text = gen_block(text, "reviews", reviews_block("home"))
    text = gen_block(text, "services", home_services_block())
    text = gen_block(text, "deals", "\n".join(render_pkg_card(p) for p in PACKAGES))
    text = gen_block(text, "offers", home_offers_block())
    text = gen_block(text, "popular", "\n".join(render_card(ITEM_BY_ID[i], n + 1) for n, i in enumerate(SERVICES["home_popular"])))
    # "Starting at" prices on the category tiles
    for p in PAGES:
        text = tile_price(text, p["slug"], *page_start_price(p))
    for slug, item_id in (("bridal-makeup-at-home-indore", "bridal-makeup"), ("saree-draping-at-home-indore", "saree-draping"),
                          ("mehndi-artist-at-home-indore", "guest-mehndi"), ("haircut-at-home-indore", "hair-cut"),
                          ("nail-art-gel-polish-at-home-indore", "gel-polish-feet"), ("body-polishing-massage-at-home-indore", "back-polishing")):
        text = tile_price(text, slug, "Starting at", ITEM_BY_ID[item_id]["min_price"])
    pk = {p["id"]: p for p in PACKAGES}
    if "pkg-pre-bridal" in pk:
        text = tile_price(text, "pre-bridal-package-indore", "Package at", pk["pkg-pre-bridal"]["price"])
    text = re.sub(r'(<span class="hero-box">)₹[\d,]+', lambda m: m.group(1) + rupee(min(p["price"] for p in PACKAGES)), text, count=1)
    if "pkg-party-ready" in pk:
        p = pk["pkg-party-ready"]
        text = re.sub(r'<p class="promo-price">.*?</p>', f'<p class="promo-price">{rupee(p["price"])} <s>{rupee(p["mrp"])}</s></p>', text, count=1)
        text = re.sub(r'(<p class="promo-inc">).*?(</p>)', lambda m: m.group(1) + E(p["desc"]) + m.group(2), text, count=1)
    for pid, title in (("pkg-pre-bridal", "Pre-Bridal Glow"), ("pkg-monthly-pamper", "Monthly Pamper")):
        if pid in pk:
            text = re.sub(rf'({re.escape(title)}</h2>\s*<p class="promo-big">)\d+%', lambda m: m.group(1) + f'{pk[pid]["off"]}%', text, count=1)
    # Business schema: full offer catalogue
    def fix_ld(m):
        data = json.loads(m.group(1))
        if data.get("@type") != "BeautySalon" or "hasOfferCatalog" not in data:
            return m.group(0)
        data["hasOfferCatalog"] = {"@type": "OfferCatalog", "name": "Home Beauty Services", "itemListElement":
            [{"@type": "OfferCatalog", "name": c["name"], "itemListElement": offers_ld([it for g in c["groups"] for it in g["items"]])} for c in CATS]
            + [{"@type": "OfferCatalog", "name": "Packages", "itemListElement": [
                {"@type": "Offer", "price": str(p["price"]), "priceCurrency": "INR",
                 "itemOffered": {"@type": "Service", "name": p["name"], "description": p["desc"]}} for p in PACKAGES]},
               {"@type": "OfferCatalog", "name": "Combo Offers", "itemListElement": [
                {"@type": "Offer", "price": str(o["price"]), "priceCurrency": "INR",
                 "itemOffered": {"@type": "Service", "name": o["name"], "description": o["desc"]}} for o in OFFERS]}]}
        return '<script type="application/ld+json">\n' + json.dumps(data, ensure_ascii=False, indent=2).replace("</", "<\\/") + "\n  </script>"
    text = re.sub(r'<script type="application/ld\+json">\n(.*?)\n  </script>', fix_ld, text, count=1, flags=re.S)
    return text

new_index = patch_index(index)
INDEX_CHANGED = new_index != index
if INDEX_CHANGED:
    open(INDEX_PATH, "w", encoding="utf-8").write(new_index)
index = new_index

# --------------------------------------------------------------------------
# Extract shared parts from index.html
# --------------------------------------------------------------------------

def between(start, end, text=index, include_end=True):
    i = text.index(start)
    j = text.index(end, i) + (len(end) if include_end else 0)
    return text[i:j]

# Google Tag Manager: edit it in index.html; every generated page copies it from there
gtm_head = between("  <!-- Google Tag Manager -->", "<!-- End Google Tag Manager -->")
gtm_body = between("  <!-- Google Tag Manager (noscript) -->", "<!-- End Google Tag Manager (noscript) -->")
header = between('  <header class="site-header">', "  </header>")
tail = between("  <!-- ============ FOOTER ============ -->", "</body>", include_end=False)
head_assets = between('  <link rel="icon" href="favicon.ico"', re.search(r'  <link rel="stylesheet" href="css/style\.css[^"]*">', index).group(0))

HOME_ANCHORS = ("services", "deals", "offers", "popular", "faq", "contact", "book", "about")

def relink(block, up="../"):
    """Make shared HTML (written for the site root) work from a page `up` levels deep."""
    def fix(m):
        attr, val = m.group(1), m.group(2)
        if re.match(r"(https?:|mailto:|tel:|data:|/|\.\./)", val):
            return m.group(0)
        if val == "#top":
            val = up
        elif val.startswith("#"):
            if val[1:] not in HOME_ANCHORS:
                return m.group(0)
            val = up + val
        elif val.startswith("./"):
            val = up + val[2:]
        else:
            val = up + val
        return f'{attr}="{val}"'
    return re.sub(r'\b(href|src)="([^"]*)"', fix, block)

page_header = relink(header)
# The booking modal's "+ Add more services" link should stay on the current page
page_tail = relink(tail).replace('href="../#services" class="link-add js-add-more"', 'href="#services" class="link-add js-add-more"')
page_head_assets = relink(head_assets)
WA_SVG = re.search(r'<svg class="wa-icon".*?</svg>', index, re.S).group(0)
IG_SVG = re.search(r'<svg class="ig-icon".*?</svg>', index, re.S).group(0)
CALL_SVG = ('<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M6.6 10.8a15.1 15.1 0 0 0 6.6 6.6l2.2-2.2c.3-.3.7-.4 1-.2 1.1.4 2.3.6 3.6.6.6 0 1 .4 1 1V20c0 .6-.4 1-1 1A17 17 0 0 1 3 4c0-.6.4-1 1-1h3.5c.6 0 1 .4 1 1 0 1.3.2 2.5.6 3.6.1.3 0 .7-.2 1l-2.3 2.2Z"/></svg>')

def rupee(n):
    return "₹" + f"{n:,}"

def ld(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2).replace("</", "<\\/")

# --------------------------------------------------------------------------
# Render
# --------------------------------------------------------------------------
def render(p):
    cat, url = p["cat"], SITE + p["slug"] + "/"
    items = page_items(p)
    start_label, start = page_start_price(p)
    others = [o for o in PAGES if o is not p]

    breadcrumb = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE},
        {"@type": "ListItem", "position": 2, "name": p["h1"], "item": url}]}
    service = {"@context": "https://schema.org", "@type": "Service", "name": p["h1"], "serviceType": p["name"],
               "description": p["description"], "url": url,
               "provider": {"@type": "BeautySalon", "@id": SITE + "#business", "name": "Ready2Glow", "url": SITE, "telephone": "+91-8820369048"},
               "areaServed": {"@type": "City", "name": "Indore"},
               "hasOfferCatalog": {"@type": "OfferCatalog", "name": p["name"] + " services", "itemListElement": [
                   *offers_ld(items)]}}
    faq = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in p["faqs"]]}

    rows = "\n".join(f'              <tr><td>{E(n)}</td><td class="num">{E(pr)}</td></tr>' for i in items for n, pr in price_rows(i))
    guide = "\n".join(f'            <li><strong>{E(t)}</strong> – {E(d)}</li>' for t, d in p["guide"])
    steps = "\n".join(f'            <li>{E(s)}</li>' for s in p["steps"])
    after = "\n".join(f'            <li>{E(s)}</li>' for s in p["aftercare"])
    faqs = "\n".join(f'''        <details class="faq-item">
          <summary>{E(q)}</summary>
          <p>{E(a)}</p>
        </details>''' for q, a in p["faqs"])
    other_links = "\n".join(f'          <li><a href="../{o["slug"]}/">{E(o.get("short") or o["h1"].replace(" in Indore", ""))}</a></li>' for o in others)
    other_links += "\n" + "\n".join(f'          <li><a href="../{s}/">{E(t)}</a></li>' for s, _, t in EXTRA_SERVICES)
    more_html = ""
    if p.get("more"):
        more_html = f'''
    <section class="section">
      <div class="container prose">
{md_to_html(p["more"].strip())}
      </div>
    </section>
'''
    menu_html = render_menu(cats_for_page(p), "../", show_titles=len(cats_for_page(p)) > 1)
    guides = [("Full home salon price list", "home-salon-price-list-indore")] + GUIDES.get(cat, [])
    guide_links = ('          <h2 class="h-sm">Helpful Guides</h2>\n          <ul class="other-links">\n'
                   + "\n".join(f'          <li><a href="../{s}/">{E(t)}</a></li>' for t, s in guides)
                   + "\n          </ul>\n")

    return f'''<!doctype html>
<html lang="en-IN">
<head>
  <meta charset="utf-8">
{gtm_head}
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{E(p["title"])}</title>
  <meta name="description" content="{E(p["description"])}">
  <meta name="robots" content="index, follow, max-image-preview:large">
  <link rel="canonical" href="{url}">
  <meta name="theme-color" content="#e6007e">
  <meta name="geo.region" content="IN-MP">
  <meta name="geo.placename" content="Indore">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="Ready2Glow">
  <meta property="og:title" content="{E(p["title"])}">
  <meta property="og:description" content="{E(p["description"])}">
  <meta property="og:url" content="{url}">
  <meta property="og:image" content="{SITE}images/cat-{cat}.jpg">
  <meta property="og:locale" content="en_IN">
  <meta name="twitter:card" content="summary_large_image">
{page_head_assets}

  <script type="application/ld+json">
{ld(breadcrumb)}
  </script>
  <script type="application/ld+json">
{ld(service)}
  </script>
  <script type="application/ld+json">
{ld(faq)}
  </script>
</head>
<body>
{gtm_body}
  <a class="skip-link" href="#main">Skip to content</a>

{page_header}

  <main id="main">
    <section class="page-hero" aria-labelledby="page-title">
      <div class="container page-hero-inner">
        <div class="page-hero-copy">
          <nav class="breadcrumb" aria-label="Breadcrumb"><a href="../">Home</a> <span aria-hidden="true">›</span> <span aria-current="page">{E(p["name"])}</span></nav>
          <h1 id="page-title">{E(p["h1"])}</h1>
          <p class="page-hero-sub">{E(p["intro"])}</p>
          <p class="page-hero-from">{E(start_label)} <b>{rupee(start)}</b></p>
          <div class="page-hero-cta">
            <a class="btn-yellow" href="#services">Choose Services</a>
          </div>
        </div>
        <div class="page-hero-art"><img src="../images/cat-{cat}.jpg" alt="{E(p["h1"])} – Ready2Glow" width="300" height="420" fetchpriority="high"></div>
      </div>
    </section>

    <section class="section" id="services" aria-labelledby="svc-title">
      <div class="container">
        <header class="sec-head">
          <p class="sec-eyebrow">Book at Home</p>
          <h2 id="svc-title">{E(p["name"])} Services &amp; Prices</h2>
        </header>
{menu_html}
        <p class="center"><a class="btn-ghost" href="../services/">See the full services menu</a></p>
      </div>
    </section>

    <section class="section band-soft" aria-labelledby="guide-title">
      <div class="container two-col">
        <div class="prose">
          <h2 id="guide-title" class="h-sm">{E(p["guide_title"])}</h2>
          <ul class="tick-list">
{guide}
          </ul>
          <h2 class="h-sm">Price List</h2>
          <div class="table-wrap"><table class="price-table">
            <thead><tr><th scope="col">Service</th><th scope="col" class="num">Price</th></tr></thead>
            <tbody>
{rows}
            </tbody>
          </table></div>
          <p class="fine-print left">Prices are estimates. The final price is confirmed on WhatsApp.</p>
        </div>
        <div class="prose">
          <h2 class="h-sm">How It Works at Home</h2>
          <ol class="step-list">
{steps}
          </ol>
          <h2 class="h-sm">Aftercare Tips</h2>
          <ul class="tick-list">
{after}
          </ul>
        </div>
      </div>
    </section>

{more_html}{children_html(p["slug"])}
{reviews_block(cat)}
    <section class="section" id="book" aria-labelledby="book-title">
      <div class="container book-wrap book-wrap-page">
        <div class="book-main">
          <h2 id="book-title">Book {E(p["name"])} at Home</h2>
          <p class="book-sub">Add services above, then send your booking request on WhatsApp. Our team confirms your beautician and time.</p>
          <div class="book-summary">
            <div class="js-summary-list" data-variant="panel"></div>
            <div class="summary-total">Estimated Total: <strong class="js-total">₹0</strong></div>
          </div>
          <button type="button" class="btn-wa js-open-booking">{WA_SVG} Book Now on WhatsApp</button>
        </div>
        <ul class="trust">
          <li><div><strong>Verified Beauticians</strong><span>Every Ready2Glow beautician is ID-verified and background-checked.</span></div><span class="trust-ico" aria-hidden="true">🛡️</span></li>
          <li><div><strong>Hygienic Kits</strong><span>Sanitised tools and single-use items at every appointment.</span></div><span class="trust-ico" aria-hidden="true">🧴</span></li>
          <li><div><strong>All Over Indore</strong><span>Vijay Nagar, Palasia, Bhawarkuan, Nipania, Rau and more.</span></div><span class="trust-ico" aria-hidden="true">📍</span></li>
        </ul>
      </div>
    </section>

    <section class="section band-soft" id="faq" aria-labelledby="faq-title">
      <div class="container two-col">
        <div>
          <h2 id="faq-title" class="h-sm">{E(p["name"])} at Home – FAQs</h2>
{faqs}
        </div>
        <div>
          <h2 class="h-sm">Other Services at Home</h2>
          <ul class="other-links">
{other_links}
          </ul>
{guide_links}          <p class="areas">Ready2Glow serves homes across Indore. <a href="../areas-we-serve-indore/">See all areas we serve</a>.</p>
        </div>
      </div>
    </section>
  </main>

{page_tail}</body>
</html>
'''

def services_links_html():
    links = [f'<a href="../{p["slug"]}/">{E(p["name"].lower())}</a>' for p in PAGES]
    links += [f'<a href="../{s}/">{E(n)}</a>' for s, n, _ in EXTRA_SERVICES]
    return "services – " + ", ".join(links[:-1]) + " and " + links[-1]

def areas_html():
    out = []
    for region, names in AREAS.items():
        def item(n):   # an area with its own page (tools/content/beauty-parlour-<area>-indore.md) becomes a link
            slug = "beauty-parlour-" + re.sub(r"[^a-z0-9]+", "-", n.lower()).strip("-") + "-indore"
            return f'<li><a href="../{slug}/">{E(n)}</a></li>' if any(c["slug"] == slug for c in CONTENT) else f"<li>{E(n)}</li>"
        items = "".join(item(n) for n in names)
        out.append(f'        <h2 class="h-sm">{E(region)}</h2>\n        <ul class="area-list">{items}</ul>')
    return "\n".join(out)

def render_info(p):
    url = SITE + p["slug"] + "/"
    today_long = PRIVACY_UPDATED
    body = (p["body"].replace("{areas_html}", areas_html())
            .replace("{services_links}", services_links_html())
            .replace("{today_long}", today_long)
            .replace("{wa_svg}", WA_SVG).replace("{ig_svg}", IG_SVG).replace("{call_svg}", CALL_SVG))
    breadcrumb = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE},
        {"@type": "ListItem", "position": 2, "name": p["name"], "item": url}]}
    page_ld = {"@context": "https://schema.org", "@type": p["schema_type"], "name": p["h1"], "url": url,
               "description": p["description"],
               "about": {"@type": "BeautySalon", "@id": SITE + "#business", "name": "Ready2Glow"}}
    if p["slug"] == "areas-we-serve-indore":
        page_ld["about"]["areaServed"] = [{"@type": "Place", "name": n + ", Indore"} for ns in AREAS.values() for n in ns]
    cards_block = ""
    if p.get("cards") == "offers":
        cards_block = render_offers_sections()
        page_ld["mainEntity"] = {"@type": "OfferCatalog", "name": "Ready2Glow combo offers", "itemListElement": [
            {"@type": "Offer", "price": str(o["price"]), "priceCurrency": "INR", "url": url + "#services",
             "itemOffered": {"@type": "Service", "name": o["name"], "description": o["desc"]}} for o in OFFERS]}
    elif p.get("cards"):
        card_html = "\n".join(relink(render_pkg_card(pk)) for pk in PACKAGES)
        cards_block = f'''
    <section class="section" id="services" aria-label="{E(p["name"])}">
      <div class="container">
        <div class="grid grid-deals">
{card_html}
        </div>
      </div>
    </section>
'''
    robots = "noindex, follow" if p["slug"] == "privacy-policy" else "index, follow, max-image-preview:large"
    return f'''<!doctype html>
<html lang="en-IN">
<head>
  <meta charset="utf-8">
{gtm_head}
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{E(p["title"])}</title>
  <meta name="description" content="{E(p["description"])}">
  <meta name="robots" content="{robots}">
  <link rel="canonical" href="{url}">
  <meta name="theme-color" content="#e6007e">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="Ready2Glow">
  <meta property="og:title" content="{E(p["title"])}">
  <meta property="og:description" content="{E(p["description"])}">
  <meta property="og:url" content="{url}">
  <meta property="og:image" content="{SITE}images/og-image.jpg">
  <meta property="og:locale" content="en_IN">
  <meta name="twitter:card" content="summary_large_image">
{page_head_assets}

  <script type="application/ld+json">
{ld(breadcrumb)}
  </script>
  <script type="application/ld+json">
{ld(page_ld)}
  </script>
</head>
<body>
{gtm_body}
  <a class="skip-link" href="#main">Skip to content</a>

{page_header}

  <main id="main">
    <section class="page-hero page-hero-slim" aria-labelledby="page-title">
      <div class="container">
        <nav class="breadcrumb" aria-label="Breadcrumb"><a href="../">Home</a> <span aria-hidden="true">›</span> <span aria-current="page">{E(p["name"])}</span></nav>
        <h1 id="page-title">{E(p["h1"])}</h1>
        <p class="page-hero-sub">{E(p["intro"])}</p>
      </div>
    </section>
{cards_block}
    <section class="section">
      <div class="container prose">
{body}
      </div>
    </section>
{reviews_block("about") if p["slug"] == "about-us" else ""}
{children_html(p["slug"])}  </main>

{page_tail}</body>
</html>
'''

def build_404():
    return f'''<!doctype html>
<html lang="en-IN">
<head>
  <meta charset="utf-8">
{gtm_head}
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Page Not Found | Ready2Glow</title>
  <meta name="robots" content="noindex">
  <base href="/">
{head_assets}
</head>
<body>
{gtm_body}
{header}
  <main id="main" class="section">
    <div class="container prose center-text">
      <h1 class="h-sm">Sorry, this page doesn’t exist</h1>
      <p>The page you’re looking for may have moved. Explore our home beauty services in Indore instead:</p>
      <ul class="other-links">
{chr(10).join(f'        <li><a href="{p["slug"]}/">{E(p.get("short") or p["h1"])}</a></li>' for p in PAGES)}
{chr(10).join(f'        <li><a href="{s}/">{E(t)}</a></li>' for s, _, t in EXTRA_SERVICES)}
      </ul>
      <p><a class="btn-ghost" href="./">Go to Home</a></p>
    </div>
  </main>
{tail}</body>
</html>
'''

# --------------------------------------------------------------------------
# Content pages (blog articles + extra landing pages) from tools/content/*.md
# --------------------------------------------------------------------------
CONTENT_DIR = os.path.join(ROOT, "tools", "content")
WA_BASE = "https://wa.me/918820369048?text="
cards_by_id = {it["id"]: render_card(it, n) for n, it in enumerate(ITEMS)}
cards_by_id.update({pk["id"]: render_pkg_card(pk) for pk in PACKAGES})

def price_tables_md():
    """Markdown price tables for every category (used by {{price_tables}} in tools/content)."""
    out = []
    for c in CATS:
        page = c.get("own_page") or c.get("page")   # own_page: a dedicated landing page in tools/content
        out.append(f"## {c['name']} at home\n")
        for g in c["groups"]:
            if len(c["groups"]) > 1:
                out.append(f"### {g['name']}\n")
            out.append("| Service | Price |\n|---|---|")
            for it in g["items"]:
                for n, pr in price_rows(it):
                    out.append(f"| {n} | {pr} |")
            out.append("")
        if page:
            out.append(f"Book these on our [{c['name'].lower()} page](/{page}/) or the [full service menu](/services/).\n")
    out.append("## Beauty packages\n")
    out.append("| Package | Includes | Price |\n|---|---|---|")
    for pk in PACKAGES:
        out.append(f"| {pk['name']} | {pk['desc']} | {rupee(pk['price'])} (save {pk['off']}%) |")
    out.append("")
    if OFFERS:
        out.append("## Combo offers\n")
        out.append(f"See every combo with its poster on our [offers page](/{OFFERS_SLUG}/).\n")
        out.append("| Combo | Includes | Price |\n|---|---|---|")
        for o in OFFERS:
            out.append(f"| {o['name']} | {o['desc']} | {rupee(o['price'])} (save {o['off']}%) |")
        out.append("")
    return "\n".join(out)

HIDDEN = set()   # slugs whose release date has not come yet: not built, and links to them show as plain text

def load_content():
    """All pages in tools/content/. A page with "release: YYYY-MM-DD" stays hidden until that date.
    "parent: <slug>" lists the page on its parent page, and the parent and sister pages on it."""
    pages = []
    names = sorted(os.listdir(CONTENT_DIR)) if os.path.isdir(CONTENT_DIR) else []
    for fn in names:
        if not fn.endswith(".md"):
            continue
        raw = fill_prices(open(os.path.join(CONTENT_DIR, fn), encoding="utf-8").read(), fn).replace("{{price_tables}}", price_tables_md())
        m = re.match(r"---\n(.*?)\n---\n(.*)", raw, re.S)
        if not m:
            raise SystemExit(f"{fn}: missing front matter")
        meta = {}
        for line in m.group(1).splitlines():
            if ": " in line:
                k, v = line.split(": ", 1)
                meta[k.strip()] = v.strip()
        for k in ("slug", "type", "title", "description", "h1", "crumb", "intro", "image", "image_alt", "wa_text"):
            if not meta.get(k):
                raise SystemExit(f"{fn}: missing '{k}'")
        if not (meta.get("published") or meta.get("release")):
            raise SystemExit(f"{fn}: missing 'published' or 'release'")
        if "[CONFIRM" in raw:
            raise SystemExit(f"{fn}: still contains a [CONFIRM] placeholder – resolve it before publishing")
        if meta.get("release"):
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", meta["release"]):
                raise SystemExit(f"{fn}: release must look like 2026-12-15")
            meta["published"] = meta["release"]
        image_size(meta["image"])
        meta["body"] = m.group(2).strip()
        meta["cards"] = [c.strip() for c in meta.get("cards", "").split(",") if c.strip()]
        meta["related"] = [c.strip() for c in meta.get("related", "").split(",") if c.strip()]
        for c in meta["cards"]:
            if c not in cards_by_id:
                raise SystemExit(f"{fn}: unknown card id '{c}'")
        pages.append(meta)
    slugs = {p["slug"] for p in pages}
    for p in pages:
        for r in p["related"]:
            if r not in slugs or r == p["slug"]:
                raise SystemExit(f"{p['slug']}: bad related slug '{r}'")
        if p.get("parent") and p["parent"] not in slugs | set(ALL_SLUGS):
            raise SystemExit(f"{p['slug']}: unknown parent '{p['parent']}'")
    if len(slugs) != len(pages):
        raise SystemExit("two pages in tools/content share a slug")
    HIDDEN.update(p["slug"] for p in pages if p.get("release", "") > TODAY)
    pages = [p for p in pages if p["slug"] not in HIDDEN]
    for p in pages:
        p["related"] = [r for r in p["related"] if r not in HIDDEN]
    # articles in a stable, sensible order: oldest first, then by name
    return sorted(pages, key=lambda p: (p["type"] != "landing", p["published"], p["slug"]))

def parent_crumb(p):
    """Breadcrumb step for the parent service page, if any."""
    slug = p.get("parent")
    names = {x["slug"]: x["name"] for x in PAGES + INFO_PAGES} | {x["slug"]: x["crumb"] for x in CONTENT}
    return [(names[slug], SITE + slug + "/", "/" + slug + "/")] if slug in names else []

def children_of(slug):
    return [p for p in CONTENT if p.get("parent") == slug]

def children_html(slug, prefix="/"):
    """Links to the released pages that sit under this page."""
    kids = children_of(slug)
    if not kids:
        return ""
    items = "\n".join(f'          <li><a href="{prefix}{k["slug"]}/">{E(k.get("link") or k["crumb"])}</a></li>' for k in kids)
    return f'''
    <section class="section section-tight">
      <div class="container prose">
        <h2 class="h-sm">Explore More</h2>
        <ul class="other-links">
{items}
        </ul>
      </div>
    </section>
'''

def image_size(rel):
    """(width, height) of a JPEG or PNG under the site root, read with the standard library."""
    path = os.path.join(ROOT, rel.lstrip("/"))
    if not os.path.isfile(path):
        if os.environ.get("R2G_DRAFT"):
            print(f"warning: missing image {rel}")
            return 960, 540
        raise SystemExit(f"missing image {rel}")
    with open(path, "rb") as f:
        data = f.read()
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")
    i = 2
    while i < len(data):
        if data[i] != 0xFF:
            i += 1; continue
        marker, size = data[i + 1], int.from_bytes(data[i + 2:i + 4], "big")
        if marker in (0xC0, 0xC1, 0xC2):
            return int.from_bytes(data[i + 7:i + 9], "big"), int.from_bytes(data[i + 5:i + 7], "big")
        i += 2 + size
    raise SystemExit(f"cannot read the size of {rel}")

IMG_TOKEN = re.compile(r'!\[([^\]]*)\]\(/(images/[^)\s]+)(?:\s+"([^"]*)")?\)')

def figure_html(alt, src, caption, indent):
    w, h = image_size(src)
    cap = f"<figcaption>{md_inline(caption)}</figcaption>" if caption else ""
    return (f'{indent}<figure class="article-fig"><a class="js-zoom" href="/{src}">'
            f'<img src="/{src}" alt="{E(alt)}" width="{w}" height="{h}" loading="lazy" decoding="async"></a>{cap}</figure>')

def toc_html(md):
    """Clickable contents list for long pages (4 or more sections)."""
    heads = [h.strip() for h in re.findall(r"^## (.+)$", md, re.M)]
    if len(heads) < 4:
        return ""
    items = "".join(f'<li><a href="#{anchor_id(h)}">{md_inline(h)}</a></li>' for h in heads)
    return f'        <details class="toc" open><summary>In this guide</summary><ol>{items}</ol></details>\n'

def md_inline(t):
    t = E(t, quote=False)
    def link(m):
        target = m.group(2).split("#")[0].strip("/")
        return m.group(1) if target in HIDDEN else f'<a href="{m.group(2)}">{m.group(1)}</a>'
    t = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", t)
    return t

def anchor_id(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")

def md_to_html(md, indent="        "):
    """Tiny Markdown subset: ## / ### headings, paragraphs, - and 1. lists, pipe tables, **b**, *i*, [a](url)."""
    out, para, lines, i = [], [], md.splitlines(), 0

    def flush():
        if para:
            out.append(f"{indent}<p>{md_inline(' '.join(para))}</p>")
            para.clear()

    def cell(tag, c, num=False):
        cls = ' class="num"' if num else ""
        scope = ' scope="col"' if tag == "th" else ""
        return f"<{tag}{scope}{cls}>{md_inline(c)}</{tag}>"

    while i < len(lines):
        ln = lines[i].rstrip()
        if not ln.strip():
            flush(); i += 1; continue
        imgs = IMG_TOKEN.findall(ln)
        if imgs and not IMG_TOKEN.sub("", ln).strip():
            # ![alt](/images/file.jpg "optional caption") alone on a line; two or more on one line make a gallery
            flush()
            if len(imgs) == 1:
                out.append(figure_html(*imgs[0], indent))
            else:
                out.append(f'{indent}<div class="article-gallery">\n' + "\n".join(figure_html(*x, indent + "  ") for x in imgs) + f"\n{indent}</div>")
            i += 1; continue
        if ln.startswith("## "):
            flush(); t = ln[3:].strip()
            out.append(f'{indent}<h2 class="h-sm" id="{anchor_id(t)}">{md_inline(t)}</h2>'); i += 1; continue
        if ln.startswith("### "):
            flush(); out.append(f'{indent}<h3 class="h-xs">{md_inline(ln[4:].strip())}</h3>'); i += 1; continue
        if re.match(r"([-*]|\d+\.) ", ln):
            flush(); ordered = bool(re.match(r"\d+\. ", ln)); items = []
            while i < len(lines) and re.match(r"([-*]|\d+\.) ", lines[i]):
                items.append(re.sub(r"^([-*]|\d+\.) ", "", lines[i].strip())); i += 1
            tag, cls = ("ol", "step-list") if ordered else ("ul", "dot-list")
            out.append(f'{indent}<{tag} class="{cls}">' + "".join(f"<li>{md_inline(x)}</li>" for x in items) + f"</{tag}>")
            continue
        if ln.lstrip().startswith("|"):
            flush(); rows = []
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")]); i += 1
            head = rows[0]
            body = [r for r in rows[1:] if not all(re.fullmatch(r":?-+:?", c) for c in r)]
            num_cols = {j for j in range(len(head)) if body and all(j < len(r) and re.match(r"((from )?₹|–$)", r[j]) for r in body) and any("₹" in r[j] for r in body if j < len(r))}
            out.append(f'{indent}<div class="table-wrap"><table class="price-table"><thead><tr>'
                       + "".join(cell("th", c, j in num_cols) for j, c in enumerate(head)) + "</tr></thead><tbody>"
                       + "".join("<tr>" + "".join(cell("td", c, j in num_cols) for j, c in enumerate(r)) + "</tr>" for r in body)
                       + "</tbody></table></div>")
            continue
        para.append(ln.strip()); i += 1
    flush()
    return "\n".join(out)

def split_faq(md):
    parts = re.split(r"^## Frequently asked questions\s*$", md, flags=re.M)
    if len(parts) == 1:
        return md, []
    faqs = []
    for chunk in re.split(r"^### ", parts[1], flags=re.M)[1:]:
        q, _, a = chunk.partition("\n")
        faqs.append((q.strip(), a.strip()))
    return parts[0].strip(), faqs

def plain(md):
    md = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", md).replace("**", "").replace("*", "")
    return re.sub(r"\s+", " ", md).strip()

def card_price(c):
    if c in ITEM_BY_ID:
        return ITEM_BY_ID[c]["min_price"]   # cheapest type, e.g. honey wax
    return int(re.search(r'data-price="(\d+)"', cards_by_id[c]).group(1))

def head_html(title, desc, url, image, up, og_type="website"):
    return f'''<!doctype html>
<html lang="en-IN">
<head>
  <meta charset="utf-8">
{gtm_head}
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{E(title)}</title>
  <meta name="description" content="{E(desc)}">
  <meta name="robots" content="index, follow, max-image-preview:large">
  <link rel="canonical" href="{url}">
  <meta name="theme-color" content="#e6007e">
  <meta property="og:type" content="{og_type}">
  <meta property="og:site_name" content="Ready2Glow">
  <meta property="og:title" content="{E(title)}">
  <meta property="og:description" content="{E(desc)}">
  <meta property="og:url" content="{url}">
  <meta property="og:image" content="{SITE}{image}">
  <meta property="og:locale" content="en_IN">
  <meta name="twitter:card" content="summary_large_image">
{relink(head_assets, up)}
'''

def render_content(p, all_content):
    depth = p["slug"].count("/") + 1
    up, url, is_article = "../" * depth, SITE + p["slug"] + "/", p["type"] == "article"
    body_md, faqs = split_faq(p["body"])
    crumbs = [("Home", SITE, up)] + ([("Blog", SITE + "blog/", up + "blog/")] if is_article else parent_crumb(p)) + [(p["crumb"], url, "")]

    breadcrumb = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": n + 1, "name": nm, "item": it} for n, (nm, it, _) in enumerate(crumbs)]}
    business = {"@type": "BeautySalon", "@id": SITE + "#business", "name": "Ready2Glow", "url": SITE}
    if is_article:
        main_ld = {"@context": "https://schema.org", "@type": "Article", "headline": p["h1"], "description": p["description"],
                   "image": SITE + p["image"], "datePublished": p["published"], "dateModified": p.get("updated", p["published"]),
                   "author": {"@type": "Organization", "name": "Ready2Glow", "url": SITE},
                   "publisher": {"@type": "Organization", "name": "Ready2Glow",
                                 "logo": {"@type": "ImageObject", "url": SITE + "images/logo.png"}},
                   "mainEntityOfPage": url, "inLanguage": "en-IN"}
    elif p["cards"]:
        main_ld = {"@context": "https://schema.org", "@type": "Service", "name": p["h1"], "description": p["description"], "url": url,
                   "provider": dict(business, telephone="+91-8820369048"), "areaServed": {"@type": "City", "name": "Indore"},
                   "audience": {"@type": "PeopleAudience", "suggestedGender": "female"},
                   "offers": [{"@type": "Offer", "price": str(card_price(c)), "priceCurrency": "INR",
                               "itemOffered": {"@type": "Service",
                                               "name": html.unescape(re.search(r'data-name="([^"]+)"', cards_by_id[c]).group(1))}}
                              for c in p["cards"]]}
    else:
        main_ld = {"@context": "https://schema.org", "@type": "WebPage", "name": p["h1"], "url": url,
                   "description": p["description"], "about": business}
    lds = [breadcrumb, main_ld]
    if faqs:
        lds.append({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": plain(a)}} for q, a in faqs]})
    ld_html = "\n".join(f'  <script type="application/ld+json">\n{ld(o)}\n  </script>' for o in lds)

    crumb_html = " ".join(f'<a href="{href}">{E(nm)}</a> <span aria-hidden="true">›</span>' for nm, _, href in crumbs[:-1])
    crumb_html += f' <span aria-current="page">{E(p["crumb"])}</span>'
    from_html = hero_cta = cards_block = faq_html = ""
    if p["cards"]:
        from_html = f'\n          <p class="page-hero-from">Starting at <b>{rupee(card_price(p["from_card"]) if p.get("from_card") else min(card_price(c) for c in p["cards"]))}</b></p>'
        hero_cta = '\n          <div class="page-hero-cta"><a class="btn-yellow" href="#services">Choose Services</a></div>'
        card_html = "\n".join(relink(cards_by_id[c], up) for c in p["cards"])
        cards_block = f'''
    <section class="section" id="services" aria-labelledby="svc-title">
      <div class="container">
        <header class="sec-head">
          <p class="sec-eyebrow">Book at Home</p>
          <h2 id="svc-title">Add to Your Booking</h2>
        </header>
        <div class="grid grid-page">
{card_html}
        </div>
        <div class="center"><button type="button" class="btn-wa js-open-booking">{WA_SVG} Book Now on WhatsApp</button></div>
      </div>
    </section>
'''
    if faqs:
        items = "\n".join(f'''        <details class="faq-item">
          <summary>{md_inline(q)}</summary>
{md_to_html(a, "          ")}
        </details>''' for q, a in faqs)
        faq_html = f'''
    <section class="section band-soft" id="faq" aria-labelledby="faq-title">
      <div class="container prose">
        <h2 id="faq-title" class="h-sm">Frequently Asked Questions</h2>
{items}
      </div>
    </section>
'''
    by_slug = {o["slug"]: o for o in all_content}
    rel = [by_slug[s] for s in p["related"]]
    family = [o for o in children_of(p.get("parent")) if o is not p and o not in rel] if p.get("parent") else []
    # parent page first, then the nearest sister pages
    rel = ([by_slug[p["parent"]]] if p.get("parent") in by_slug and by_slug[p["parent"]] not in rel else []) + rel + family[:4]
    guides = (rel + [o for o in all_content if o["type"] == "article" and o is not p and o not in rel])[:max(5, min(8, len(rel)))]
    guide_items = "\n".join(f'          <li><a href="/{o["slug"]}/">{E(o["h1"])}</a></li>' for o in guides)
    svc_items = "\n".join(f'          <li><a href="/{s["slug"]}/">{E(s.get("short") or s["h1"].replace(" in Indore", ""))}</a></li>' for s in PAGES)
    svc_items += "\n" + "\n".join(f'          <li><a href="/{s}/">{E(t)}</a></li>' for s, _, t in EXTRA_SERVICES if s != p["slug"])
    wa = WA_BASE + urllib.parse.quote(p["wa_text"])
    page_tail = relink(tail, up).replace(f'href="{up}#services" class="link-add js-add-more"', 'href="#services" class="link-add js-add-more"')

    return head_html(p["title"], p["description"], url, p["image"], up, "article" if is_article else "website") + f'''
{ld_html}
</head>
<body>
{gtm_body}
  <a class="skip-link" href="#main">Skip to content</a>

{relink(header, up)}

  <main id="main">
    <section class="page-hero" aria-labelledby="page-title">
      <div class="container page-hero-inner">
        <div class="page-hero-copy">
          <nav class="breadcrumb" aria-label="Breadcrumb">{crumb_html}</nav>
          <h1 id="page-title">{E(p["h1"])}</h1>
          <p class="page-hero-sub">{E(p["intro"])}</p>{from_html}{hero_cta}
        </div>
        <div class="page-hero-art page-hero-art-sq"><img src="{up}{p["image"]}" alt="{E(p["image_alt"])}" width="300" height="300" fetchpriority="high"></div>
      </div>
    </section>
{cards_block}
    <section class="section">
      <div class="container prose article">
{toc_html(body_md)}{md_to_html(body_md)}
      </div>
    </section>

    <section class="section section-tight" aria-labelledby="cta-title">
      <div class="container prose cta-box">
        <h2 id="cta-title" class="h-sm">Book a Home Salon Appointment in Indore</h2>
        <p>Ready2Glow is a home salon for women in Indore. Message us on WhatsApp and our team will confirm your beautician and time.</p>
        <p class="cta-actions"><a class="btn-wa" href="{E(wa)}" target="_blank" rel="noopener">{WA_SVG} Book on WhatsApp</a> <a class="btn-ghost" href="tel:+918820369048">Call +91 88203 69048</a></p>
        <p class="fine-print left">Open 8:00 AM – 8:00 PM, all seven days · Instagram <a href="https://www.instagram.com/ready2gloww/" target="_blank" rel="noopener">@ready2gloww</a></p>
      </div>
    </section>
{children_html(p["slug"])}{reviews_block(p.get("reviews", ""))}
{faq_html}
    <section class="section">
      <div class="container two-col">
        <div>
          <h2 class="h-sm">{"More Beauty Guides" if is_article else "Beauty Guides"}</h2>
          <ul class="other-links">
{guide_items}
          </ul>
        </div>
        <div>
          <h2 class="h-sm">Services at Home</h2>
          <ul class="other-links">
{svc_items}
          </ul>
        </div>
      </div>
    </section>
  </main>

{page_tail}</body>
</html>
'''

def render_blog_index(articles):
    up, url = "../", SITE + "blog/"
    title = "Beauty Guides & Tips | Ready2Glow Blog"
    desc = "Practical guides on facials, waxing, threading, pre-wedding prep and booking a home salon for women in Indore."
    items = "\n".join(f'''        <article class="post-card">
          <a class="post-thumb" href="{a["slug"][len("blog/"):]}/" tabindex="-1" aria-hidden="true"><img src="../{a["image"]}" alt="" width="320" height="180" loading="lazy" decoding="async"></a>
          <h2 class="h-xs"><a href="{a["slug"][len("blog/"):]}/">{E(a["h1"])}</a></h2>
          <p>{E(a["description"])}</p>
        </article>''' for a in articles)
    page_ld = {"@context": "https://schema.org", "@type": "Blog", "name": "Ready2Glow Beauty Guides", "url": url, "description": desc,
               "blogPost": [{"@type": "BlogPosting", "headline": a["h1"], "url": SITE + a["slug"] + "/",
                             "datePublished": a["published"]} for a in articles]}
    breadcrumb = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE},
        {"@type": "ListItem", "position": 2, "name": "Blog", "item": url}]}
    return head_html(title, desc, url, "images/og-image.jpg", up) + f'''
  <script type="application/ld+json">
{ld(breadcrumb)}
  </script>
  <script type="application/ld+json">
{ld(page_ld)}
  </script>
</head>
<body>
{gtm_body}
  <a class="skip-link" href="#main">Skip to content</a>

{relink(header, up)}

  <main id="main">
    <section class="page-hero page-hero-slim" aria-labelledby="page-title">
      <div class="container">
        <nav class="breadcrumb" aria-label="Breadcrumb"><a href="../">Home</a> <span aria-hidden="true">›</span> <span aria-current="page">Blog</span></nav>
        <h1 id="page-title">Beauty Guides &amp; Tips</h1>
        <p class="page-hero-sub">Simple, practical guides to help you choose and prepare for home salon services in Indore.</p>
      </div>
    </section>
    <section class="section">
      <div class="container post-list">
{items}
      </div>
    </section>
  </main>

{relink(tail, up)}</body>
</html>
'''

def render_services_page():
    up, url = "../", SITE + "services/"
    title = "Home Beauty Services Menu in Indore | Ready2Glow"
    desc = (f"See {len(ITEMS)} home beauty services for women in Indore: waxing, facials, threading, mani-pedi, hair, "
            "makeup and mehndi. Pick what you need and book on WhatsApp.")
    breadcrumb = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE},
        {"@type": "ListItem", "position": 2, "name": "All Services", "item": url}]}
    catalog = {"@context": "https://schema.org", "@type": "OfferCatalog", "name": "Ready2Glow home salon services", "url": url,
               "itemListElement": [{"@type": "OfferCatalog", "name": c["name"],
                                    "itemListElement": offers_ld([it for g in c["groups"] for it in g["items"]])} for c in CATS]}
    tail_html = relink(tail, up).replace(f'href="{up}#services" class="link-add js-add-more"', 'href="#services" class="link-add js-add-more"')
    return head_html(title, desc, url, "images/og-image.jpg", up) + f'''
  <script type="application/ld+json">
{ld(breadcrumb)}
  </script>
  <script type="application/ld+json">
{ld(catalog)}
  </script>
</head>
<body>
{gtm_body}
  <a class="skip-link" href="#main">Skip to content</a>

{relink(header, up)}

  <main id="main">
    <section class="page-hero page-hero-slim" aria-labelledby="page-title">
      <div class="container">
        <nav class="breadcrumb" aria-label="Breadcrumb"><a href="../">Home</a> <span aria-hidden="true">›</span> <span aria-current="page">All Services</span></nav>
        <h1 id="page-title">Our Home Beauty Services Menu</h1>
        <p class="page-hero-sub">Every Ready2Glow home salon service for women in Indore. Search or pick a category, choose the type (for example Honey, Rica or Chocolate wax), tap <strong>Add</strong>, then book on WhatsApp. Only want the rates? See the <a href="../home-salon-price-list-indore/">price list</a>.</p>
      </div>
    </section>

    <section class="section" id="services" aria-label="Service menu">
      <div class="container">
{render_menu(CATS, up, packages=True)}
      </div>
    </section>

    <section class="section band-soft" id="book" aria-labelledby="book-title">
      <div class="container book-wrap book-wrap-page">
        <div class="book-main">
          <h2 id="book-title">Your Booking</h2>
          <p class="book-sub">Add services above, then send your booking request on WhatsApp. Our team confirms your beautician and time.</p>
          <div class="book-summary">
            <div class="js-summary-list" data-variant="panel"></div>
            <div class="summary-total">Estimated Total: <strong class="js-total">₹0</strong></div>
          </div>
          <button type="button" class="btn-wa js-open-booking">{WA_SVG} Book Now on WhatsApp</button>
          <p class="fine-print left">Prices are estimates. The final price is confirmed on WhatsApp.</p>
        </div>
        <ul class="trust">
          <li><div><strong>Women Beauticians</strong><span>Trained, ID-verified female beauticians only.</span></div><span class="trust-ico" aria-hidden="true">🛡️</span></li>
          <li><div><strong>Hygienic Kits</strong><span>Sanitised tools and single-use items at every appointment.</span></div><span class="trust-ico" aria-hidden="true">🧴</span></li>
          <li><div><strong>All Over Indore</strong><span>Vijay Nagar, Palasia, Bhawarkuan, Nipania, Rau and more.</span></div><span class="trust-ico" aria-hidden="true">📍</span></li>
        </ul>
      </div>
    </section>
  </main>

{tail_html}</body>
</html>
'''

# --------------------------------------------------------------------------
# Sitemap: a page's lastmod only moves when its HTML actually changes
# --------------------------------------------------------------------------
def read_lastmods():
    try:
        sm = open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8").read()
    except FileNotFoundError:
        return {}
    return dict(re.findall(r"<loc>(.*?)</loc>\s*<lastmod>(.*?)</lastmod>", sm))

def write_page(rel_path, content, changed):
    path = os.path.join(ROOT, rel_path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    old = open(path, encoding="utf-8").read() if os.path.exists(path) else None
    if old != content:
        open(path, "w", encoding="utf-8").write(content)
        changed.add(rel_path)

def build_sitemap(entries, lastmods, changed):
    body = "\n".join(f'''  <url>
    <loc>{u}</loc>
    <lastmod>{TODAY if (path in changed or u not in lastmods) else lastmods[u]}</lastmod>
  </url>''' for u, path in entries)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{body}\n</urlset>\n'

if __name__ == "__main__":
    lastmods, changed = read_lastmods(), set()
    sm_path = os.path.join(ROOT, "sitemap.xml")
    # index.html is edited by hand: count it as changed when it is newer than the last sitemap
    if INDEX_CHANGED or not os.path.exists(sm_path) or (not os.environ.get("CI") and os.path.getmtime(os.path.join(ROOT, "index.html")) > os.path.getmtime(sm_path)):
        changed.add("index.html")
    CONTENT = load_content()
    entries = [(SITE, "index.html")]
    for p in PAGES:
        rel = p["slug"] + "/index.html"
        write_page(rel, render(p), changed)
        entries.append((SITE + p["slug"] + "/", rel))
        print("built", p["slug"] + "/", f'({len(page_items(p))} services)')
    for p in INFO_PAGES:
        rel = p["slug"] + "/index.html"
        write_page(rel, render_info(p), changed)
        if p["slug"] != "privacy-policy":
            entries.append((SITE + p["slug"] + "/", rel))
        print("built", p["slug"] + "/")
    content = CONTENT
    for p in content:
        rel = p["slug"] + "/index.html"
        write_page(rel, render_content(p, content), changed)
        entries.append((SITE + p["slug"] + "/", rel))
        print("built", p["slug"] + "/")
    articles = sorted((p for p in content if p["type"] == "article"), key=lambda p: p["published"], reverse=True)  # newest first
    if articles:
        write_page("blog/index.html", render_blog_index(articles), changed)
        entries.append((SITE + "blog/", "blog/index.html"))
        print("built blog/")
    write_page("services/index.html", render_services_page(), changed)
    entries.insert(1, (SITE + "services/", "services/index.html"))
    print("built services/", f"({len(ITEMS)} services, {len(PACKAGES)} packages)")
    write_page("404.html", build_404(), changed)
    open(sm_path, "w", encoding="utf-8").write(build_sitemap(entries, lastmods, changed))
    print(f"built 404.html, sitemap.xml ({len(entries)} URLs, {len(changed)} files changed)")
    if HIDDEN:
        print(f"{len(HIDDEN)} pages waiting for their release date")
