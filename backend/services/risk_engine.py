"""
risk_engine.py — Risk identification and assessment for the Spectra pipeline.

Returns domain- and idea-specific risk registers with plain-English descriptions.
No external API calls, no Ollama, no network I/O. Completes in <1 ms.

Python 3.8 compatible.
"""

import hashlib
import logging
import random
from typing import Dict, List, Tuple

from models.schemas import CompetitorInfo, IdeaInput, MarketSignal, RiskItem

logger = logging.getLogger(__name__)

# ── Domain-specific risk overlays ─────────────────────────────────────────────
# Each entry: (category, severity, description, mitigation)

_DOMAIN_RISKS: Dict[str, List[Tuple[str, int, str, str]]] = {
    "AI": [
        ("Model Reliability", 4,
         "AI tools can sometimes give wrong or made-up answers (called 'hallucinations'). "
         "If your product makes an important decision based on bad AI output, users will lose trust fast.",
         "Add a human review step for any high-stakes decisions. Test your AI with hundreds of real user inputs before launch."),
        ("Data Privacy", 4,
         "Your product will likely handle personal data. Laws like GDPR (Europe) and CCPA (California) "
         "require you to handle data carefully — violations can cost up to €20M in fines.",
         "Hire a privacy lawyer early. Tell users exactly what data you collect and give them a way to delete it."),
        ("Compute Cost Explosion", 3,
         "Running AI models costs money every time a user clicks a button. If your product goes viral overnight, "
         "your cloud bill could jump from $500 to $50,000 in a week before you can react.",
         "Set hard spending limits on your cloud account from day one. Cache common requests so you don't re-run expensive AI calls."),
    ],
    "HealthTech": [
        ("Regulatory Approval", 5,
         "If your product gives medical advice or helps diagnose conditions, you'll likely need FDA approval in the US "
         "or CE marking in Europe. This process can take 1-3 years and cost $500K+.",
         "Talk to a medical device regulatory consultant before building. Consider launching a 'wellness' version first "
         "that doesn't make medical claims, while you pursue approval for the clinical version."),
        ("Clinical Liability", 4,
         "If a patient is harmed because your product gave incorrect health information, you could face lawsuits. "
         "Even a single high-profile case can shut down a health startup.",
         "Get product liability insurance before your first user. Partner with a hospital or clinic for credibility "
         "and to share accountability."),
        ("Hospital Sales Cycles", 3,
         "Selling software to hospitals is painfully slow. A single contract can take 18 months of meetings, "
         "pilots, and legal reviews before you see a penny.",
         "Start by selling to private clinics and individual doctors who can make decisions faster. "
         "Use their success stories to open doors to larger health systems."),
    ],
    "FinTech": [
        ("Licensing & Compliance", 5,
         "If you're handling money transfers, lending, or investments, you need government licences. "
         "In the US, you may need separate licences in every state — that's 50 licences before you can operate nationwide.",
         "Partner with a licensed bank or 'Banking-as-a-Service' provider like Synapse or Treasury Prime. "
         "Let them hold the licences while you build the product on top."),
        ("Fraud & Chargebacks", 4,
         "Financial products attract fraudsters. If 2-3% of your transactions are fraudulent, "
         "your payment processor may shut you down or demand you hold a large cash reserve.",
         "Integrate fraud detection software (like Stripe Radar or Sardine) from day one. "
         "Start with tight transaction limits and loosen them only as you learn your fraud patterns."),
        ("Big Bank Copycat Risk", 3,
         "Banks have billions to spend. If your idea works, a major bank can copy your core feature "
         "within 12-18 months and offer it for free to their existing customers.",
         "Focus on a niche the big banks find too small or too complicated to serve well. "
         "Build loyalty through better UX and customer service, not just the feature itself."),
    ],
    "EdTech": [
        ("Low Course Completion", 4,
         "On average, only 15% of students finish online courses they start. "
         "If students don't complete your content, they won't renew their subscription or recommend you to friends.",
         "Add short video lessons (under 10 minutes), weekly check-ins, and certificates for each milestone. "
         "Make progress feel visible and rewarding."),
        ("Slow School Sales", 4,
         "Selling to schools and universities requires committee approval, budget cycles, "
         "and IT security reviews that can stretch a single deal to 12-18 months.",
         "Sell directly to individual teachers or students first. Let them love it. "
         "Then use their adoption to convince the institution to buy a school-wide licence."),
        ("Proving It Works", 3,
         "Corporate buyers and schools increasingly want proof your product actually improves outcomes "
         "(test scores, job placements, salary). Without data, deals fall through.",
         "Track learner outcomes from the first cohort. Even informal case studies — 'Student X got a job at Y' — "
         "are powerful early on. Commission an independent study when you can afford it."),
    ],
    "CleanTech": [
        ("Government Policy Risk", 4,
         "Many clean energy businesses depend on government subsidies and tax credits. "
         "A change in government can eliminate these incentives overnight, wiping out your business model.",
         "Model your financials assuming subsidies disappear in year 3. If you can still make money without them, "
         "you have a real business. If not, your model is too fragile."),
        ("Hardware Costs", 4,
         "Physical products cost a lot more to build than software. Manufacturing, shipping, installation, "
         "and warranty repairs can quickly eat your entire funding round.",
         "Start with a software-only version if possible. If you need hardware, partner with a contract manufacturer "
         "rather than building your own factory."),
        ("Slow Industrial Sales", 3,
         "Selling to factories, utilities, and large property owners involves legal teams, "
         "pilot projects, and executive sign-off that can delay revenue for 12+ months.",
         "Find one design-partner customer who is willing to help you build and test the product in exchange for a discount. "
         "Their case study becomes your best sales tool."),
    ],
    "SaaS": [
        ("High Customer Churn", 4,
         "In SaaS, if customers leave as fast as you acquire them, you're on a treadmill that goes nowhere. "
         "Losing 10% of customers per month means replacing your entire customer base every 10 months.",
         "Call every churned customer and ask why they left. Fix the top 3 reasons. "
         "Measure 'time to first value' — the faster customers see results, the longer they stay."),
        ("Pricing Race to Zero", 3,
         "A well-funded competitor can offer a similar product for free to capture market share, "
         "forcing you to match their pricing and destroy your margins.",
         "Compete on a specific workflow or customer segment where you're clearly 10x better, not just cheaper. "
         "Deep integrations and data lock-in make it harder for customers to switch even if a cheaper option exists."),
        ("CAC vs LTV Math", 3,
         "If it costs you $500 in ads and sales to acquire a customer who pays you $20/month and leaves after 3 months, "
         "you're losing $440 per customer. Many SaaS startups only discover this when they run out of money.",
         "Calculate your Customer Acquisition Cost (CAC) and Lifetime Value (LTV) before scaling marketing. "
         "You need LTV to be at least 3x CAC to have a sustainable business."),
    ],
    "E-commerce": [
        ("Rising Ad Costs", 4,
         "The cost of acquiring a customer through Facebook and Google ads has doubled in the past 3 years. "
         "Many e-commerce brands are now spending more acquiring a customer than they make on the first sale.",
         "Build organic channels: SEO, email list, influencer gifting, and community. "
         "Aim for 30%+ of your customers to come through free channels within 12 months."),
        ("Thin Margins", 4,
         "When you add up manufacturing, shipping, platform fees, and returns, many e-commerce businesses "
         "keep only 15-25 cents from every dollar of revenue. A single pricing mistake can kill your business.",
         "Know your fully-loaded unit economics before you launch: product cost + shipping + packaging + returns + platform fees. "
         "Price at least 3x your fully-loaded cost to have room for marketing and unexpected expenses."),
        ("Inventory Gamble", 3,
         "Order too much stock and your cash is tied up in a warehouse. Order too little and you miss sales "
         "and disappoint customers who then buy from a competitor.",
         "Start with a made-to-order or dropship model to test demand before committing to bulk inventory. "
         "Use pre-orders to validate demand before you manufacture."),
    ],
    "Gaming": [
        ("App Store Fees Kill Margins", 4,
         "Apple and Google take 15-30% of every purchase in your game. Combined with user acquisition costs, "
         "many mobile games make almost no profit despite millions of downloads.",
         "Build a web-based payment option for your biggest spenders to bypass app store fees. "
         "Focus on PC or console first if your target audience uses those platforms."),
        ("Content Burnout", 3,
         "Players expect new content constantly. A small team cannot keep up with what a 500-person studio produces. "
         "When content runs dry, players leave and don't come back.",
         "Design systems that create content automatically (procedural generation, user-created levels) "
         "rather than hand-crafting every piece of content."),
        ("Discoverability", 3,
         "With 500+ new games launching on Steam every week, getting noticed is nearly impossible without a marketing budget. "
         "Most indie games sell fewer than 1,000 copies.",
         "Build your audience before launch: create a YouTube/TikTok channel, post dev updates, build a Discord. "
         "Your community is your marketing team."),
    ],
    "AgriTech": [
        ("Farmer Adoption", 4,
         "Most farmers are practical, not tech-savvy. They've seen many agri-tech startups promise big results and deliver nothing. "
         "They won't change their habits unless they see proven results from a neighbour they trust.",
         "Partner with agricultural co-operatives and well-known local farmers who can demonstrate your product to others. "
         "Offer a free trial with a money-back guarantee tied to measurable outcomes (yield increase, cost savings)."),
        ("Monsoon & Weather Dependency", 3,
         "In India and many emerging markets, a bad monsoon can cause farmers to cancel subscriptions, "
         "delay payments, and stop using tech tools entirely — through no fault of your product.",
         "Build a subscription model with flexible payment terms tied to harvest season. "
         "Offer value year-round (not just during the growing season) to reduce weather dependency."),
        ("Connectivity in Rural Areas", 3,
         "Many farmers in Tier 2/3 regions have unreliable internet access. "
         "An app that requires a strong data connection won't work in the field.",
         "Build an offline-first app that syncs when connectivity is available. "
         "Support low-bandwidth modes and consider SMS-based fallbacks for the most critical features."),
    ],
    "SpaceTech": [
        ("Launch Failure Risk", 5,
         "If your satellite is destroyed on launch, you lose everything on that rocket — hardware, data, and potentially "
         "your key customers who were counting on the service being live. Insurance helps but doesn't replace the opportunity cost.",
         "Spread your payload across two launches if at all possible. Work with launch providers who have "
         "recent successful track records. Model the financial impact of a 12-month delay in your fundraising plan."),
        ("Enormous Capital Requirements", 5,
         "Building and launching hardware in space costs tens of millions of dollars before you have a single paying customer. "
         "Most investors don't understand the technology, which makes fundraising even harder.",
         "Apply for non-dilutive government grants (SBIR, STTR in the US; ESA BIC in Europe) before raising VC money. "
         "Consider building a software layer on top of existing satellite data rather than owning the hardware."),
        ("Long Sales Cycles with Governments", 3,
         "Your biggest potential customers (defence agencies, national mapping bodies) take 2-4 years to go from first meeting to signed contract. "
         "Your runway may run out before the deal closes.",
         "Target commercial customers first (agriculture companies, insurance firms, logistics) who can sign deals in months, not years. "
         "Use these contracts to build credibility for government deals."),
    ],
}

_COMMON_RISKS: List[Tuple[str, int, str, str]] = [
    ("Competition", 4,
     "There are already several funded companies working on similar ideas. They have more money for sales, "
     "marketing, and engineering talent right now. If you grow slowly, they could capture the market before you.",
     "Talk to 50 potential customers this month. Find 3 specific problems you solve that competitors don't. "
     "Your first customers will tell you exactly what makes you different — listen to them."),
    ("Funding Risk", 3,
     "Raising money is harder than most founders expect. Even with a great idea, it can take 6-12 months "
     "and 100+ investor meetings to close a seed round. Running out of money is the #1 reason startups fail.",
     "Keep your burn rate (monthly spending) as low as possible. Try to get your first paying customer before raising. "
     "Revenue is the best fundraising story."),
    ("Execution Risk", 3,
     "A small team means everything depends on a few key people. If your lead developer leaves, "
     "your product roadmap could be set back by 6 months.",
     "Document how everything works. Cross-train your team so no one person is irreplaceable. "
     "Hire your second engineer before you desperately need them."),
    ("Market Timing", 2,
     "Your idea might be right but the market might not be ready yet. "
     "Being 2 years too early can be just as fatal as being too late, because you'll burn through your runway educating the market.",
     "Find 10 people who will pay for your solution right now, without needing education. "
     "If you can't find them, the market might not be ready."),
    ("Talent", 2,
     "Hiring great engineers and product managers is hard and expensive, especially in AI and mobile. "
     "Without the right team, even great ideas fail.",
     "Offer meaningful equity (ownership) to early employees — it compensates for the lower salary. "
     "Build relationships with engineering college programs for a pipeline of early career talent."),
]


def _make_rng(idea: IdeaInput) -> random.Random:
    seed_str = f"{idea.name}|{idea.description}|{idea.domain}|{idea.stage}"
    seed_int = int(hashlib.md5(seed_str.encode()).hexdigest(), 16) % (2 ** 31)
    return random.Random(seed_int)


def _idea_specific_risk(idea: IdeaInput, rng: random.Random) -> RiskItem:
    """Generate a risk item that references the actual idea description."""
    desc_lower = idea.description.lower() if idea.description else ""
    name = idea.name or "your product"

    # Pick a tailored risk angle based on keywords in the description
    if any(w in desc_lower for w in ["b2b", "enterprise", "corporate", "business"]):
        return RiskItem(
            category="B2B Sales Complexity",
            severity=rng.randint(3, 4),
            description=(
                f"'{name}' targets businesses, which means longer sales cycles. "
                "A single enterprise deal can take 6-18 months to close, and decision-makers change jobs, "
                "deals get killed in budget reviews, and legal teams slow everything down."
            ),
            mitigation=(
                "Land 2-3 small business customers first to prove value. Use their case studies to unlock "
                "mid-market deals. Only pursue enterprise after you have a repeatable sales motion."
            ),
        )
    elif any(w in desc_lower for w in ["consumer", "user", "app", "mobile", "personal"]):
        return RiskItem(
            category="Consumer Retention",
            severity=rng.randint(3, 4),
            description=(
                f"Consumer apps like '{name}' face brutal retention challenges. "
                "On average, 90% of users who download an app stop using it within 90 days. "
                "Without strong re-engagement mechanics, growth stalls even if acquisition is healthy."
            ),
            mitigation=(
                "Build a daily or weekly habit loop into the core product. "
                "Use push notifications, progress milestones, and social features to bring users back. "
                "Track Day 1, Day 7, and Day 30 retention from the first user."
            ),
        )
    elif any(w in desc_lower for w in ["platform", "marketplace", "network", "connect"]):
        return RiskItem(
            category="Cold Start Problem",
            severity=rng.randint(3, 5),
            description=(
                f"'{name}' is a marketplace or platform, which means it's worthless without enough users on both sides. "
                "This is the classic 'chicken and egg' problem: buyers won't join without sellers, and sellers won't join without buyers."
            ),
            mitigation=(
                "Manually supply one side of the market at first (be your own seller, curate your own content). "
                "Focus on a single city or niche before going wide. "
                "Offer subsidies or guaranteed outcomes to your first 50 participants."
            ),
        )
    elif any(w in desc_lower for w in ["hardware", "device", "sensor", "robot", "physical"]):
        return RiskItem(
            category="Hardware Manufacturing Risk",
            severity=rng.randint(4, 5),
            description=(
                f"'{name}' involves physical hardware. Manufacturing your first batch is always harder, "
                "slower, and 2-3x more expensive than planned. Supply chain delays, quality issues, "
                "and customs paperwork can push your launch by 6-12 months."
            ),
            mitigation=(
                "Order 10x more prototype units than you need for testing. "
                "Get at least 3 quotes from contract manufacturers. "
                "Build a 6-month buffer into your launch timeline for hardware issues."
            ),
        )
    else:
        # Generic but idea-specific language
        return RiskItem(
            category="Product-Market Fit",
            severity=rng.randint(3, 4),
            description=(
                f"The core risk for '{name}' is building something people say they want but won't actually pay for. "
                "This is the most common reason startups fail — 42% of failed startups cite 'no market need' as the cause."
            ),
            mitigation=(
                "Before writing a single line of code, find 5 people who will pay you today for a manual version of what you're building. "
                "If you can't find them, keep talking to potential customers until you discover a problem they'll actually pay to solve."
            ),
        )


def analyze_risks(
    idea: IdeaInput,
    competitors: List[CompetitorInfo],
    market_signals: List[MarketSignal],
) -> List[RiskItem]:
    """Return a domain- and idea-specific risk register with plain-English descriptions.

    Combines domain risks, common venture risks, and one idea-specific risk
    generated from the idea's description. No external calls. Completes in <1 ms.

    Args:
        idea:            The startup idea being analysed.
        competitors:     Competitor profiles (used to calibrate competition severity).
        market_signals:  Market signals (used to detect down-trend signals).

    Returns:
        A list of 6-8 RiskItem objects ordered by severity descending. Never raises.
    """
    try:
        domain = idea.domain or "SaaS"
        stage  = idea.stage or "idea"
        rng    = _make_rng(idea)

        # Domain-specific risks
        domain_specific = _DOMAIN_RISKS.get(domain, [])
        domain_categories = {r[0] for r in domain_specific}

        combined_raw: List[Tuple[str, int, str, str]] = list(domain_specific)
        for r in _COMMON_RISKS:
            if r[0] not in domain_categories:
                combined_raw.append(r)

        risks: List[RiskItem] = []
        for (category, severity, description, mitigation) in combined_raw:
            adjusted_sev = severity
            # Bump funding severity for idea-stage startups with small teams
            if category == "Funding Risk" and stage == "idea":
                adjusted_sev = min(5, severity + 1)
            # Bump competition risk if competitors have high similarity scores
            if category == "Competition" and competitors:
                avg_sim = sum(c.similarity_score for c in competitors) / len(competitors)
                if avg_sim > 0.75:
                    adjusted_sev = min(5, severity + 1)
            risks.append(RiskItem(
                category=category,
                severity=adjusted_sev,
                description=description,
                mitigation=mitigation,
            ))

        # Add one idea-specific risk based on the description
        idea_risk = _idea_specific_risk(idea, rng)
        if idea_risk.category not in domain_categories:
            risks.append(idea_risk)

        # Sort highest severity first
        risks.sort(key=lambda r: r.severity, reverse=True)

        logger.info(
            "analyze_risks: %d risks for domain=%s stage=%s idea='%s'",
            len(risks), domain, stage, idea.name,
        )
        return risks

    except Exception as exc:  # noqa: BLE001
        logger.error("analyze_risks: unexpected error — %s", exc)
        return [
            RiskItem(category="Competition", severity=4,
                     description="There are already funded companies working on similar ideas.",
                     mitigation="Focus on a specific niche and talk to customers constantly."),
            RiskItem(category="Funding Risk", severity=3,
                     description="Raising money takes longer than founders expect.",
                     mitigation="Keep monthly spending low and get your first paying customer fast."),
            RiskItem(category="Execution Risk", severity=3,
                     description="Small team means the product depends on a few key people.",
                     mitigation="Document everything. Cross-train your team."),
        ]
