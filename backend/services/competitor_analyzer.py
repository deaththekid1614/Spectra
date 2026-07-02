"""
competitor_analyzer.py — Competitor discovery for the Spectra intelligence pipeline.

Returns domain-specific, real-company competitor profiles with per-idea
similarity-score variation. No external API calls, no Ollama, no network I/O.
Completes in <1 ms.

Python 3.8 compatible.
"""

import hashlib
import logging
import random
from typing import Dict, List, Tuple

from models.schemas import CompetitorInfo, IdeaInput

logger = logging.getLogger(__name__)

# ── Domain competitor database (real companies) ────────────────────────────────
# Each entry: (name, website, base_similarity, funding_stage, description)

_DOMAIN_COMPETITORS: Dict[str, List[Tuple[str, str, float, str, str]]] = {
    "AI": [
        ("OpenAI",       "https://openai.com",      0.91, "Public/Microsoft-backed", "The creator of ChatGPT and GPT-4 — the most widely used AI platform in the world, with over 100M users. Any AI product will be compared to them first."),
        ("Anthropic",    "https://anthropic.com",   0.83, "Series D",               "Built Claude, a safety-focused AI assistant backed by Google and Amazon. Strong enterprise traction and a reputation for reliability over raw capability."),
        ("Cohere",       "https://cohere.com",      0.75, "Series C",               "Enterprise NLP platform offering text generation, classification, and search. Focused on large-company deployments rather than consumer apps."),
        ("Stability AI", "https://stability.ai",    0.66, "Series A",               "Known for Stable Diffusion. Competes in generative image and multimodal AI. Has had leadership turmoil but retains a massive open-source community."),
        ("Jasper",       "https://jasper.ai",       0.57, "Series A",               "AI writing assistant for marketing teams. Over $125M raised, 100K+ customers. Directly threatened by ChatGPT but surviving through workflow integrations."),
    ],
    "HealthTech": [
        ("Teladoc",      "https://teladoc.com",     0.88, "Public (NYSE: TDOC)",    "Largest telehealth company globally with 60M+ members. Offers virtual care, mental health, and chronic condition management at scale."),
        ("Amwell",       "https://amwell.com",      0.80, "Public (NYSE: AMWL)",    "Telehealth platform focused on hospital and health system partnerships. Competes on enterprise integrations and clinical credibility."),
        ("Ro",           "https://ro.co",           0.72, "Series D",               "Direct-to-patient healthcare platform offering prescriptions, labs, and pharmacy delivery. Strong brand with $876M raised."),
        ("Hims & Hers",  "https://forhims.com",     0.63, "Public (NYSE: HIMS)",    "Consumer telehealth targeting men's and women's health. $200M+ revenue, known for bold DTC marketing and pharmacy partnerships."),
        ("Zocdoc",       "https://zocdoc.com",      0.54, "Series D",               "Online doctor appointment booking platform with 10M+ monthly users. Monetises through provider subscriptions rather than patient fees."),
    ],
    "FinTech": [
        ("Stripe",       "https://stripe.com",      0.89, "Pre-IPO (valued $70B)",  "The world's leading payments infrastructure company. Powers 1M+ businesses. Any payment or financial product will be benchmarked against Stripe's developer experience."),
        ("Plaid",        "https://plaid.com",       0.81, "Series D",               "Bank connectivity layer used by 8,000+ apps to link user bank accounts. Near-monopoly on open banking data in the US. $13.4B peak valuation."),
        ("Robinhood",    "https://robinhood.com",   0.72, "Public (NASDAQ: HOOD)",  "Commission-free retail investing app with 23M users. Disrupted brokerage fees and now expanding into crypto, banking, and retirement."),
        ("Klarna",       "https://klarna.com",      0.63, "Pre-IPO",                "Europe's biggest BNPL (buy-now-pay-later) company with 150M users. Competes in checkout financing and consumer credit."),
        ("Brex",         "https://brex.com",        0.54, "Series D",               "Corporate cards and spend management for startups and enterprises. $12.3B valuation. Known for fast onboarding and startup-friendly terms."),
    ],
    "EdTech": [
        ("Coursera",     "https://coursera.org",    0.87, "Public (NYSE: COUR)",    "Online learning platform with 140M+ registered learners and 7,000+ courses from 300+ universities. The default benchmark for credentialed online education."),
        ("Duolingo",     "https://duolingo.com",    0.79, "Public (NASDAQ: DUOL)",  "World's most downloaded education app with 575M users. Gamified language learning. A cautionary tale: competing on engagement vs pure content."),
        ("Khan Academy", "https://khanacademy.org", 0.70, "Non-profit",             "Free education platform used by 135M learners in 190 countries. Non-commercial but sets the baseline for accessible, quality content."),
        ("Udemy",        "https://udemy.com",       0.61, "Public (NASDAQ: UDMY)",  "Marketplace with 220K courses and 62M learners. Instructor-led model with variable quality. Strong in professional skills and coding."),
        ("Byju's",       "https://byjus.com",       0.52, "Series F",               "India's most valuable edtech startup ($22B peak). Struggling financially but has 150M students and strong K-12 brand in South Asia."),
    ],
    "SaaS": [
        ("Salesforce",   "https://salesforce.com",  0.88, "Public (NYSE: CRM)",     "The world's #1 CRM platform with $35B in annual revenue. If your SaaS touches sales, marketing, or customer data, you'll be compared to Salesforce."),
        ("HubSpot",      "https://hubspot.com",     0.80, "Public (NYSE: HUBS)",    "All-in-one marketing, sales, and CRM platform with 200K+ customers. Known for freemium model and SMB-friendly pricing. $2B+ revenue."),
        ("Notion",       "https://notion.so",       0.72, "Series C",               "Collaborative workspace tool with 35M+ users. Competes on flexibility and all-in-one appeal. $10B valuation at peak."),
        ("Slack",        "https://slack.com",       0.63, "Public/Salesforce-owned","Business messaging platform with 38M daily users. Now part of Salesforce. A reference point for any team collaboration SaaS."),
        ("Zoom",         "https://zoom.us",         0.54, "Public (NASDAQ: ZM)",    "Video conferencing platform with 300M+ daily meeting participants. Expanded into phone, events, and AI-powered workflows post-pandemic."),
    ],
    "E-commerce": [
        ("Shopify",      "https://shopify.com",     0.90, "Public (NYSE: SHOP)",    "Powers 4.6M+ online stores globally. The default e-commerce infrastructure. $10B+ revenue. Any e-commerce tooling will be compared to Shopify's app ecosystem."),
        ("Amazon",       "https://amazon.com",      0.83, "Public (NASDAQ: AMZN)",  "Dominates 40%+ of US e-commerce. A competitor, customer, and partner simultaneously. Also the cloud infrastructure many startups run on."),
        ("Flipkart",     "https://flipkart.com",    0.74, "Walmart-owned",          "India's largest e-commerce marketplace with 450M+ registered users. The dominant force for Indian market entry strategies."),
        ("Meesho",       "https://meesho.com",      0.65, "Series F",               "Social commerce platform enabling small businesses in India. 140M+ transacting users, focused on Tier 2/3 cities. $4.9B valuation."),
        ("Nykaa",        "https://nykaa.com",       0.56, "Public (NSE: NYKAA)",    "India's leading beauty and fashion e-commerce platform. $500M+ revenue. Strong brand loyalty in a high-repeat-purchase category."),
    ],
    "AgriTech": [
        ("DeHaat",       "https://dehaat.com",      0.86, "Series F",               "End-to-end agri platform in India connecting 1.8M+ farmers to inputs, advisory, and market access. $200M+ raised."),
        ("Ninjacart",    "https://ninjacart.com",   0.78, "Series D",               "Fresh produce supply chain startup moving 2,500+ tonnes daily from farmers to retailers across India. Walmart-backed."),
        ("WayCool",      "https://waycoolfoods.com",0.69, "Series E",               "Integrated food supply chain company in South India with farm-to-fork operations and $200M+ revenue."),
        ("CropIn",       "https://cropin.com",      0.60, "Series C",               "Agri-intelligence SaaS platform used in 56 countries. Helps agribusinesses track crop lifecycle and optimise yield with satellite data."),
        ("Bijak",        "https://bijak.in",        0.51, "Series B",               "B2B commodity trading platform for agricultural produce in India. Enables price discovery and digital payments for 4M+ traders."),
    ],
    "SpaceTech": [
        ("SpaceX",       "https://spacex.com",      0.92, "Private (valued $350B+)", "The world's leading rocket company with 90%+ of the commercial launch market. Starlink has 3M+ subscribers. Sets the price floor for launch."),
        ("Planet Labs",  "https://planet.com",      0.83, "Public (NYSE: PL)",      "Operates the largest constellation of Earth-imaging satellites (200+). Sells data subscriptions to governments, agriculture, and defence."),
        ("Rocket Lab",   "https://rocketlabusa.com",0.74, "Public (NASDAQ: RKLB)",  "Small satellite launch provider and spacecraft manufacturer. 40+ missions flown. The go-to for sub-300 kg payloads under $8M."),
        ("ISRO",         "https://isro.gov.in",     0.65, "Government",             "India's national space agency. Known for cost-efficient missions ($74M Moon mission). Increasingly enabling commercial ventures through IN-SPACe."),
        ("Agnikul",      "https://agnikul.in",      0.56, "Series B",               "Indian space startup building the world's first single-piece 3D-printed rocket engine. $26M raised. Targets 100 kg to LEO payloads."),
    ],
    "Gaming": [
        ("Unity",        "https://unity.com",       0.87, "Public (NYSE: U)",       "The most widely used game engine globally, powering 70% of mobile games. $2B+ revenue. Any gaming tooling or platform competes with Unity's ecosystem."),
        ("Epic Games",   "https://epicgames.com",   0.79, "Private (valued $32B)",  "Creator of Unreal Engine and Fortnite. Controls the Epic Games Store and increasingly invests in metaverse infrastructure."),
        ("Roblox",       "https://roblox.com",      0.70, "Public (NYSE: RBLX)",    "User-generated gaming platform with 88M daily active users, mostly under 17. A reference for any gaming or virtual-world startup targeting young audiences."),
        ("Dream11",      "https://dream11.com",     0.61, "Unicorn ($8B valuation)","India's largest fantasy sports platform with 200M+ users. Dominant in cricket and football. The benchmark for any sports-gaming startup in South Asia."),
        ("MPL",          "https://mpl.live",        0.52, "Series E",               "Mobile gaming and esports platform with 100M+ users in India and Indonesia. Offers skill-based games with real-money prizes."),
    ],
    "CleanTech": [
        ("Tesla Energy",  "https://tesla.com/energy",   0.90, "Public (NASDAQ: TSLA)", "Tesla's energy division sells Powerwall, Powerpack, and Megapack batteries plus solar. Sets the consumer and commercial benchmark for clean energy products."),
        ("Sunrun",        "https://sunrun.com",          0.81, "Public (NASDAQ: RUN)",  "America's largest residential solar company with 900K+ customers and a $14B valuation. Monetises through leases and power-purchase agreements."),
        ("Enphase",       "https://enphase.com",         0.73, "Public (NASDAQ: ENPH)", "Microinverter and battery storage manufacturer with $2B+ revenue. Dominates the residential solar inverter market in North America."),
        ("Ola Electric",  "https://olaelectric.com",     0.64, "Pre-IPO",               "India's largest EV two-wheeler maker with 500K+ deliveries. Government-backed and vertically integrated with its own battery cell plant."),
        ("Ather Energy",  "https://atherenergy.com",     0.55, "Pre-IPO",               "Premium EV scooter brand in India with 140K+ units sold. Strong brand loyalty, fast-charging network (Ather Grid), and a focus on software."),
    ],
}

_DEFAULT_COMPETITORS = _DOMAIN_COMPETITORS["SaaS"]


def _make_rng(idea: IdeaInput) -> random.Random:
    """Deterministic RNG seeded from idea content."""
    seed_str = f"{idea.name}|{idea.description}|{idea.domain}"
    seed_int = int(hashlib.md5(seed_str.encode()).hexdigest(), 16) % (2 ** 31)
    return random.Random(seed_int)


def find_competitors(idea: IdeaInput) -> List[CompetitorInfo]:
    """Return domain-specific real-company competitors with per-idea similarity variation.

    Similarity scores are jittered deterministically so the same idea always
    gets the same scores but different ideas see different values.
    No external calls. Completes in under 1 ms.

    Args:
        idea: The startup idea to analyse.

    Returns:
        A list of five CompetitorInfo objects ordered by similarity descending.
        Never raises.
    """
    try:
        domain = idea.domain or "SaaS"
        rng = _make_rng(idea)
        raw = _DOMAIN_COMPETITORS.get(domain, _DEFAULT_COMPETITORS)

        competitors: List[CompetitorInfo] = []
        for (name, website, base_sim, funding_stage, description) in raw:
            # Per-idea jitter: ±0.08 on each score
            jittered = round(min(0.99, max(0.10, base_sim + rng.uniform(-0.08, 0.08))), 2)
            competitors.append(CompetitorInfo(
                name=name,
                website=website,
                similarity_score=jittered,
                funding_stage=funding_stage,
                description=description,
            ))

        competitors.sort(key=lambda c: c.similarity_score, reverse=True)

        logger.info(
            "find_competitors: %d competitors for domain=%s idea='%s'",
            len(competitors), domain, idea.name,
        )
        return competitors

    except Exception as exc:  # noqa: BLE001
        logger.error("find_competitors: unexpected error — %s", exc)
        return [
            CompetitorInfo(name="Market Leader A", website="https://example.com",
                           similarity_score=0.7, funding_stage="Series B",
                           description="A well-funded direct competitor in this space."),
            CompetitorInfo(name="Market Leader B", website="https://example.com",
                           similarity_score=0.5, funding_stage="Series A",
                           description="An indirect competitor with overlapping features."),
        ]
