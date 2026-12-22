"""Idempotent realistic synthetic data generator for ClientIQ.

DISCLOSURE: All generated accounts, contacts, tickets, revenue figures, and
feedback entries are strictly synthetic demonstration data designed for
portfolio evaluation and Customer Success ML modeling.

Generates:
- 6 users (admin, manager, 3 CSMs, analyst)
- 165 B2B clients (~120 active/at_risk/onboarding + ~45 churned for balanced ML)
- ~360 client contacts
- 165+ contracts
- ~1,600+ monthly revenue records
- ~1,500+ client activity logs
- ~650+ support tickets
- ~650+ NLP-analyzed feedback entries (CSAT + NPS + realistic comments)
- Historical + current explainable health scores
- ~190 follow-up tasks (including overdue & upcoming)
- Trained Scikit-learn churn model predictions + K-Means segments
"""

import random
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import List

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models.entities import (
    Client,
    ClientActivity,
    ClientContact,
    ClientHealthScore,
    ClientRevenue,
    Contract,
    Feedback,
    SupportTicket,
    Task,
    User,
)
from app.services.ai_assistant import generate_ai_recommendation
from app.services.churn_ml import train_and_persist_churn_model
from app.services.health_scoring import compute_health_components, recalculate_client_health
from app.services.sentiment_nlp import analyze_lexicon_sentiment

RNG = random.Random(20261222)

INDUSTRIES = [
    "AdTech & MarTech",
    "SaaS & Cloud",
    "E-Commerce & Retail",
    "FinTech",
    "Digital Agency",
    "Healthcare Tech",
    "EdTech",
    "Logistics & Supply Chain",
    "Media & Streaming",
    "Travel & Hospitality",
]

COUNTRIES = ["India", "India", "India", "United States", "United States", "United Kingdom", "Singapore", "UAE", "Germany"]

COMPANY_PREFIXES = [
    "Apex", "Vanguard", "Meridian", "Stratos", "Pulse", "Aether", "Cobalt", "Nimbus",
    "Velox", "Kinetix", "Solstice", "Brightline", "Zephyr", "Vertex", "Horizon", "Quantum",
    "Orbit", "Crest", "Atlas", "Catalyst", "Helios", "Prism", "Beacon", "Aurora",
    "Elevate", "Summit", "Core", "Foundry", "Mosaic", "Harbor", "Lattice", "Vector",
    "Sterling", "Lumina", "Nexus", "Bridge", "Verve", "Ignite", "Compass", "Keystone",
]

COMPANY_SUFFIXES = [
    "Digital", "Media", "Labs", "Commerce", "Analytics", "Technologies", "Systems", "Interactive",
    "Networks", "Ventures", "Retail", "Health", "Cloud", "Group", "Solutions", "Dynamics",
    "Studio", "Logistics", "Capital", "Partners", "Works", "Platforms", "Global", "AdWorks",
]

FIRST_NAMES = [
    "Aarav", "Ananya", "Rohan", "Priya", "Vikram", "Neha", "Karthik", "Ishita", "Siddharth", "Meera",
    "Aditya", "Kavya", "Arjun", "Divya", "Rahul", "Pooja", "Alex", "Sarah", "Daniel", "Maya",
    "Liam", "Chloe", "Noah", "Elena", "Marcus", "Hannah", "Omar", "Zara", "Kenji", "Sonia",
]

LAST_NAMES = [
    "Sharma", "Patel", "Verma", "Nair", "Mehta", "Reddy", "Kulkarni", "Joshi", "Gupta", "Menon",
    "Iyer", "Kapoor", "Rao", "Desai", "Sen", "Malhotra", "Bennett", "Carter", "Hayes", "Brooks",
    "Chen", "Tan", "Kim", "Al-Mansoor", "Foster", "Reed", "Singh", "Bhat", "Das", "Chawla",
]

POSITIVE_COMMENTS = [
    "The executive reporting dashboard is intuitive and saved our marketing team hours every week. Strong ROI on our last campaign.",
    "Great support from our account manager during the quarterly rollout. Attribution insights are clear and actionable.",
    "Seamless API integration and reliable uptime throughout peak sale season. Very happy with the value delivered.",
    "Our team loves the automated campaign tracking. Response time on questions has been impressively fast and proactive.",
    "Exceeded expectations on onboarding process and training. Highly recommend the platform for multi-channel optimization.",
    "Transparent analytics and solid conversion tracking helped improve ROAS significantly this quarter.",
    "Really pleased with the latest product improvements. Smooth workflow and very supportive CSM team.",
    "Best reporting clarity we have used so far. QBR review highlighted clear revenue growth from adoption.",
]

NEUTRAL_COMMENTS = [
    "Core analytics work well, though the custom export workflow takes a few extra clicks to configure.",
    "Good overall reliability, but we would appreciate more documentation on the attribution model settings.",
    "Onboarding process was fine; waiting on a few feature requests before expanding seat count next quarter.",
    "Platform delivers decent value for the price, however reporting load times can vary slightly during month-end.",
    "Support team is helpful when reached, although ticket turnaround on integration tweaks could be a bit faster.",
    "Dashboard meets our current weekly needs. Considering deeper automation after our internal team finishes training.",
]

NEGATIVE_COMMENTS = [
    "Frustrated with repeated data sync delays and slow dashboard load times during critical campaign launches.",
    "Unacceptable SLA breach on our high priority escalation ticket last week. Support felt unresponsive.",
    "Pricing feels too expensive compared to realized ROI; leadership is questioning renewal value this quarter.",
    "Still hitting bugs with the API integration after onboarding. Our analysts are spending too much time fixing errors.",
    "Disappointed by inaccurate attribution numbers and confusing setup. We are concerned about reliability.",
    "Billing discrepancy took weeks to resolve and communication was unclear. Risk of switching to a competitor.",
    "Workflow is overly complicated and several key reporting features are missing. Hard to drive team adoption.",
    "Downtime incident disrupted our weekend launch. Poor escalation response has made stakeholders uneasy about renewal.",
]

ACTIVITY_TEMPLATES = {
    "call": [
        ("Weekly Check-in Call", "Reviewed active campaign metrics, login trends, and upcoming milestones.", "Aligned"),
        ("Stakeholder Alignment Call", "Discussed adoption blockers and team enablement needs with VP Marketing.", "Action items set"),
        ("Renewal Alignment Call", "Walked through commercial terms, usage value, and renewal timeline.", "Follow-up scheduled"),
    ],
    "email": [
        ("Monthly Health Summary Sent", "Shared usage scorecard, open ticket status, and feature recommendations.", "Delivered"),
        ("ROI Benchmark Snapshot", "Sent industry benchmark comparisons highlighting optimization opportunities.", "Positive reply"),
        ("Billing & Invoice Reminder", "Followed up on pending invoice status and payment terms with finance lead.", "Pending response"),
    ],
    "meeting": [
        ("Product Enablement Workshop", "Trained 8 client analysts on automated reports and dashboard filters.", "Completed"),
        ("Integration Technical Sync", "Reviewed API sync logs and troubleshooting steps with engineering.", "Resolved"),
        ("Executive Strategy Session", "Aligned platform roadmap with client FY27 growth goals.", "Strong engagement"),
    ],
    "qbr": [
        ("Quarterly Business Review (QBR)", "Presented attribution ROI, SLA metrics, and expansion recommendations.", "Renewing / Expanding"),
        ("Executive QBR & Roadmap Brief", "Reviewed quarterly KPIs, adoption milestones, and next-quarter priorities.", "Needs follow-up"),
    ],
    "note": [
        ("Internal Account Risk Note", "Noted leadership change on client side; champion transition plan required.", "Monitoring"),
        ("Expansion Signal Logged", "Client requested sandbox seats for two additional regional teams.", "Upsell candidate"),
    ],
    "escalation": [
        ("Executive Escalation Review", "Coordinated engineering war-room to address critical SLA ticket delay.", "Escalated"),
        ("Reliability Incident Brief", "Delivered post-incident RCA summary and remediation commitments.", "Under review"),
    ],
    "feedback": [
        ("Post-Onboarding Survey Follow-up", "Discussed CSAT survey comments and prioritized quick-win workflow fixes.", "Acknowledged"),
    ],
}

TICKET_SUBJECTS = {
    "technical": ["Webhook timeout on event stream", "SSO login loop for regional team", "Scheduled report PDF formatting issue"],
    "integration": ["Meta Ads connector sync lag", "CRM field mapping mismatch", "BigQuery export schema error"],
    "billing": ["Invoice PO number update required", "Duplicate seat charge inquiry", "Payment portal reconciliation question"],
    "performance": ["Dashboard slowness on 90d query", "API rate limit spike during ETL", "Delayed metric refresh on overview"],
    "onboarding": ["New workspace user permissions setup", "Tracking pixel validation assistance", "Sandbox tenant provisioning"],
    "feature_request": ["Custom cohort export columns", "Slack alert digest customization", "Role-based executive dashboard view"],
}

TASK_TEMPLATES = [
    ("Send QBR recap and ROI deck", "qbr_prep"),
    ("Follow up on open high-priority ticket", "escalation"),
    ("Conduct adoption check-in call", "check_in"),
    ("Confirm renewal signature timeline", "renewal"),
    ("Coordinate finance invoice clearance", "follow_up"),
    ("Schedule team enablement refresher", "onboarding"),
    ("Review CSAT detractors with champion", "follow_up"),
]


def _pick_company_name(used: set) -> str:
    for _ in range(100):
        name = f"{RNG.choice(COMPANY_PREFIXES)} {RNG.choice(COMPANY_SUFFIXES)}"
        if name not in used:
            used.add(name)
            return name
    name = f"{RNG.choice(COMPANY_PREFIXES)} {RNG.choice(COMPANY_SUFFIXES)} {len(used) + 1}"
    used.add(name)
    return name


def seed_database() -> None:
    settings = get_settings()
    db = SessionLocal()
    try:
        if db.query(Client).count() >= 150:
            print("Database already seeded (>=150 clients). Skipping duplicate seed.")
            return

        today = date.today()
        now = datetime.now(timezone.utc)

        # 1. Users
        user_specs = [
            (settings.demo_admin_email, "Tuhin Das", "admin", "Head of Customer Success", "TD", settings.demo_admin_password),
            (settings.demo_csm_email, "Ananya Sharma", "csm", "Senior Client Success Associate", "AS", settings.demo_csm_password),
            ("priya.nair@clientiq.demo", "Priya Nair", "manager", "Customer Success Manager Lead", "PN", "ClientIQ!Lead2026"),
            ("rohan.mehta@clientiq.demo", "Rohan Mehta", "csm", "Client Success Associate", "RM", "ClientIQ!Csm2026"),
            ("maya.chen@clientiq.demo", "Maya Chen", "csm", "Enterprise CSM", "MC", "ClientIQ!Csm2026"),
            ("vikram.rao@clientiq.demo", "Vikram Rao", "analyst", "CS Operations Analyst", "VR", "ClientIQ!Anl2026"),
        ]
        users: List[User] = []
        for email, name, role, title, initials, pw in user_specs:
            u = db.query(User).filter(User.email == email).first()
            if not u:
                u = User(
                    email=email,
                    full_name=name,
                    hashed_password=hash_password(pw),
                    role=role,
                    title=title,
                    avatar_initials=initials,
                    is_active=True,
                )
                db.add(u)
                db.flush()
            users.append(u)

        csm_users = [u for u in users if u.role in ("csm", "manager")]

        # 2. Generate 165 realistic clients with balanced churn (~27%) and overlapping behavioral noise
        total_clients = 165
        num_churned = 45
        used_names = set()
        clients_meta = []

        for idx in range(total_clients):
            is_churned = idx < num_churned
            # Latent archetype drives correlated signals WITH realistic overlap/noise
            if is_churned:
                # 75% truly distressed pre-churn, 25% "surprise/commercial" churners with middling metrics
                archetype = "distressed" if RNG.random() < 0.72 else "mixed"
                status = "churned"
                churn_date = today - timedelta(days=RNG.randint(15, 290))
                onboarding_date = churn_date - timedelta(days=RNG.randint(150, 720))
                renewal_date = churn_date + timedelta(days=RNG.randint(-10, 45))
            else:
                roll = RNG.random()
                if roll < 0.56:
                    archetype = "healthy"
                    status = "active"
                elif roll < 0.80:
                    archetype = "mixed"
                    status = "onboarding" if RNG.random() < 0.16 else "active"
                else:
                    archetype = "distressed"
                    status = "at_risk" if RNG.random() < 0.75 else "paused"
                churn_date = None
                onboarding_date = today - timedelta(days=RNG.randint(60, 900))
                renewal_date = today + timedelta(days=RNG.randint(10, 320))

            segment = RNG.choices(
                ["Enterprise", "Mid-Market", "Growth", "SMB"],
                weights=[0.18, 0.34, 0.30, 0.18],
            )[0]

            mrr_ranges = {
                "Enterprise": (14000, 36000),
                "Mid-Market": (5500, 13500),
                "Growth": (2000, 5200),
                "SMB": (650, 1900),
            }
            lo, hi = mrr_ranges[segment]
            mrr = round(RNG.uniform(lo, hi), 2)
            acv = round(mrr * 12.0, 2)

            login_base = {"Enterprise": 38, "Mid-Market": 24, "Growth": 16, "SMB": 10}[segment]

            if archetype == "healthy":
                adoption = RNG.gauss(82, 9)
                engagement = RNG.gauss(84, 8)
                logins = RNG.gauss(login_base * 1.15, login_base * 0.22)
                pay_status = RNG.choices(["current", "delayed_15"], weights=[0.90, 0.10])[0]
            elif archetype == "mixed":
                adoption = RNG.gauss(63, 12)
                engagement = RNG.gauss(64, 11)
                logins = RNG.gauss(login_base * 0.78, login_base * 0.25)
                pay_status = RNG.choices(["current", "delayed_15", "delayed_30"], weights=[0.62, 0.26, 0.12])[0]
            else:  # distressed
                adoption = RNG.gauss(40, 13)
                engagement = RNG.gauss(42, 12)
                logins = RNG.gauss(login_base * 0.42, login_base * 0.20)
                pay_status = RNG.choices(["current", "delayed_15", "delayed_30", "overdue_60"], weights=[0.22, 0.25, 0.30, 0.23])[0]

            adoption = round(max(12.0, min(98.0, adoption)), 1)
            engagement = round(max(15.0, min(99.0, engagement)), 1)
            logins = round(max(1.0, logins), 1)

            company_name = _pick_company_name(used_names)
            emp_ranges = {"Enterprise": (500, 4500), "Mid-Market": (120, 600), "Growth": (35, 160), "SMB": (8, 50)}
            e_lo, e_hi = emp_ranges[segment]
            slug = company_name.lower().replace(" ", "").replace("&", "")
            owner = RNG.choice(csm_users)

            client = Client(
                code=f"CLQ-{idx + 1001}",
                company_name=company_name,
                industry=RNG.choice(INDUSTRIES),
                segment=segment,
                status=status,
                website=f"https://www.{slug}.example.com",
                country=RNG.choice(COUNTRIES),
                employee_count=RNG.randint(e_lo, e_hi),
                annual_contract_value=Decimal(str(acv)),
                monthly_recurring_revenue=Decimal(str(mrr)),
                payment_status=pay_status,
                avg_weekly_logins=logins,
                feature_adoption_rate=adoption,
                engagement_score=engagement,
                onboarding_date=onboarding_date,
                renewal_date=renewal_date,
                churn_date=churn_date,
                owner_id=owner.id,
                notes=f"Synthetic {segment} account in {owner.full_name}'s portfolio.",
            )
            db.add(client)
            clients_meta.append((client, archetype, mrr, acv))

        db.flush()

        # 3. Contacts, Contracts, Monthly Revenue, Activities, Tickets, Feedback, Tasks
        ticket_seq = 1000
        total_activities = 0
        total_tickets = 0
        total_feedback = 0

        for client, archetype, mrr, acv in clients_meta:
            obs_end = (client.churn_date - timedelta(days=1)) if client.churn_date else today
            obs_end_dt = datetime.combine(obs_end, datetime.min.time(), tzinfo=timezone.utc) + timedelta(hours=14)

            # Contacts (2-3 per client)
            num_contacts = RNG.randint(2, 3)
            client_contacts: List[ClientContact] = []
            domain = client.company_name.lower().replace(" ", "").replace("&", "") + ".example.com"
            titles = ["VP Marketing", "Head of Growth", "Director of Analytics", "Marketing Ops Lead", "CMO"]
            for ci in range(num_contacts):
                fn = RNG.choice(FIRST_NAMES)
                ln = RNG.choice(LAST_NAMES)
                ct = ClientContact(
                    client_id=client.id,
                    full_name=f"{fn} {ln}",
                    email=f"{fn.lower()}.{ln.lower()}@{domain}",
                    phone=f"+91-98{RNG.randint(10000000, 99999999)}",
                    job_title=titles[ci % len(titles)],
                    is_primary=(ci == 0),
                    is_champion=(ci == 0 and archetype != "distressed") or (ci == 1 and RNG.random() < 0.3),
                )
                db.add(ct)
                client_contacts.append(ct)
            db.flush()

            # Contract
            plan_map = {"Enterprise": "Enterprise Plus", "Mid-Market": "Business Pro", "Growth": "Growth", "SMB": "Starter"}
            billing_cycle = RNG.choices(["annual", "quarterly", "monthly"], weights=[0.68, 0.20, 0.12])[0]
            c_status = (
                "terminated" if client.status == "churned"
                else ("pending_renewal" if (client.renewal_date - today).days <= 45 else "active")
            )
            contract = Contract(
                client_id=client.id,
                contract_number=f"CNT-{client.code.split('-')[1]}-01",
                plan_tier=plan_map[client.segment],
                billing_cycle=billing_cycle,
                start_date=client.onboarding_date,
                end_date=client.renewal_date,
                renewal_date=client.renewal_date,
                contract_value=Decimal(str(acv)),
                auto_renew=(archetype == "healthy"),
                status=c_status,
                payment_terms_days=30 if client.segment in ("Enterprise", "Mid-Market") else 15,
            )
            db.add(contract)
            db.flush()

            # Monthly Revenue (up to 12 months ending at obs_end month)
            cur_y, cur_m = obs_end.year, obs_end.month
            for mi in range(12):
                p_month = date(cur_y, cur_m, 1)
                if p_month < client.onboarding_date.replace(day=1):
                    break
                exp_amt = Decimal(str(round(mrr * RNG.uniform(0.05, 0.15), 2))) if (archetype == "healthy" and RNG.random() < 0.12) else Decimal("0.00")
                con_amt = Decimal(str(round(mrr * RNG.uniform(0.05, 0.12), 2))) if (archetype == "distressed" and RNG.random() < 0.18) else Decimal("0.00")
                if archetype == "distressed" and mi < 3:
                    inv_status = RNG.choices(["paid", "pending", "overdue"], weights=[0.35, 0.25, 0.40])[0]
                    d_late = RNG.randint(12, 65) if inv_status == "overdue" else (RNG.randint(1, 10) if inv_status == "pending" else RNG.randint(0, 6))
                elif archetype == "mixed" and mi < 2:
                    inv_status = RNG.choices(["paid", "pending", "overdue"], weights=[0.74, 0.16, 0.10])[0]
                    d_late = RNG.randint(5, 25) if inv_status != "paid" else RNG.randint(0, 4)
                else:
                    inv_status = RNG.choices(["paid", "pending"], weights=[0.94, 0.06])[0]
                    d_late = RNG.randint(0, 3)

                db.add(
                    ClientRevenue(
                        client_id=client.id,
                        contract_id=contract.id,
                        period_month=p_month,
                        mrr_amount=Decimal(str(mrr)),
                        expansion_amount=exp_amt,
                        contraction_amount=con_amt,
                        invoice_status=inv_status,
                        days_late=d_late,
                        paid_at=datetime.combine(p_month + timedelta(days=min(27, 5 + d_late)), datetime.min.time(), tzinfo=timezone.utc) if inv_status == "paid" else None,
                    )
                )
                cur_m -= 1
                if cur_m == 0:
                    cur_m = 12
                    cur_y -= 1

            # Client Activities (strictly before obs_end; healthy gets more touchpoints, distressed sparser or older)
            n_acts = RNG.randint(10, 14) if archetype == "healthy" else (RNG.randint(8, 12) if archetype == "mixed" else RNG.randint(5, 9))
            for _ in range(n_acts):
                if archetype == "distressed":
                    days_back = RNG.randint(14, 175)
                    atype = RNG.choices(["email", "call", "note", "escalation", "meeting"], weights=[0.35, 0.2, 0.18, 0.17, 0.1])[0]
                    s_hint = RNG.choices(["negative", "neutral", "positive"], weights=[0.55, 0.35, 0.10])[0]
                elif archetype == "mixed":
                    days_back = RNG.randint(4, 150)
                    atype = RNG.choices(["call", "email", "meeting", "note", "qbr", "feedback"], weights=[0.28, 0.28, 0.2, 0.1, 0.08, 0.06])[0]
                    s_hint = RNG.choices(["positive", "neutral", "negative"], weights=[0.4, 0.42, 0.18])[0]
                else:
                    days_back = RNG.randint(1, 130)
                    atype = RNG.choices(["call", "email", "meeting", "qbr", "note", "feedback"], weights=[0.26, 0.22, 0.22, 0.16, 0.08, 0.06])[0]
                    s_hint = RNG.choices(["positive", "neutral"], weights=[0.75, 0.25])[0]

                subj, summ, outc = RNG.choice(ACTIVITY_TEMPLATES[atype])
                occ = obs_end_dt - timedelta(days=days_back, hours=RNG.randint(0, 6))
                db.add(
                    ClientActivity(
                        client_id=client.id,
                        user_id=client.owner_id,
                        activity_type=atype,
                        subject=subj,
                        summary=summ,
                        outcome=outc,
                        sentiment_hint=s_hint,
                        duration_minutes=RNG.choice([15, 30, 45, 60]) if atype in ("call", "meeting", "qbr") else None,
                        occurred_at=occ,
                    )
                )
                total_activities += 1

            # Support Tickets (distressed get higher volume, higher priority, more SLA breaches)
            n_tks = RNG.randint(1, 3) if archetype == "healthy" else (RNG.randint(3, 5) if archetype == "mixed" else RNG.randint(5, 9))
            for _ in range(n_tks):
                ticket_seq += 1
                cat = RNG.choice(list(TICKET_SUBJECTS.keys()))
                subj = RNG.choice(TICKET_SUBJECTS[cat])
                days_back = RNG.randint(1, 120)
                opened_at = obs_end_dt - timedelta(days=days_back, hours=RNG.randint(0, 12))
                if archetype == "distressed":
                    prio = RNG.choices(["low", "medium", "high", "critical"], weights=[0.08, 0.24, 0.40, 0.28])[0]
                    sla = RNG.random() < 0.36
                    t_stat = RNG.choices(["open", "in_progress", "resolved", "closed"], weights=[0.28, 0.22, 0.28, 0.22])[0]
                elif archetype == "mixed":
                    prio = RNG.choices(["low", "medium", "high", "critical"], weights=[0.20, 0.45, 0.25, 0.10])[0]
                    sla = RNG.random() < 0.12
                    t_stat = RNG.choices(["open", "in_progress", "resolved", "closed"], weights=[0.14, 0.14, 0.38, 0.34])[0]
                else:
                    prio = RNG.choices(["low", "medium", "high"], weights=[0.42, 0.44, 0.14])[0]
                    sla = RNG.random() < 0.03
                    t_stat = RNG.choices(["open", "resolved", "closed"], weights=[0.08, 0.42, 0.50])[0]

                res_hrs = round(RNG.uniform(2.0, 72.0 if sla else 28.0), 1) if t_stat in ("resolved", "closed") else None
                res_at = opened_at + timedelta(hours=res_hrs) if res_hrs else None
                db.add(
                    SupportTicket(
                        client_id=client.id,
                        assigned_to_id=client.owner_id,
                        ticket_number=f"TKT-{ticket_seq}",
                        subject=subj,
                        description=f"Reported by {client.company_name} team under {cat} queue. Priority: {prio}.",
                        category=cat,
                        priority=prio,
                        status=t_stat,
                        sla_breached=sla,
                        resolution_hours=res_hrs,
                        opened_at=opened_at,
                        resolved_at=res_at,
                    )
                )
                total_tickets += 1

            # Feedback (3-5 responses per client -> 650+ total!)
            n_fb = RNG.randint(3, 5)
            for _ in range(n_fb):
                days_back = RNG.randint(3, 210)
                sub_at = obs_end_dt - timedelta(days=days_back)
                if archetype == "healthy":
                    mood = RNG.choices(["pos", "neu", "neg"], weights=[0.80, 0.16, 0.04])[0]
                elif archetype == "mixed":
                    mood = RNG.choices(["pos", "neu", "neg"], weights=[0.35, 0.42, 0.23])[0]
                else:
                    mood = RNG.choices(["pos", "neu", "neg"], weights=[0.10, 0.25, 0.65])[0]

                if mood == "pos":
                    comment = RNG.choice(POSITIVE_COMMENTS)
                    csat = RNG.choices([4, 5], weights=[0.35, 0.65])[0]
                    nps = RNG.randint(8, 10)
                elif mood == "neu":
                    comment = RNG.choice(NEUTRAL_COMMENTS)
                    csat = RNG.choices([3, 4], weights=[0.68, 0.32])[0]
                    nps = RNG.randint(6, 8)
                else:
                    comment = RNG.choice(NEGATIVE_COMMENTS)
                    csat = RNG.choices([1, 2, 3], weights=[0.38, 0.44, 0.18])[0]
                    nps = RNG.randint(0, 5)

                nlp = analyze_lexicon_sentiment(comment, csat_score=csat, nps_score=nps)
                db.add(
                    Feedback(
                        client_id=client.id,
                        contact_id=RNG.choice(client_contacts).id if client_contacts else None,
                        channel=RNG.choices(["survey", "qbr", "email", "support_followup", "in_app"], weights=[0.35, 0.2, 0.18, 0.15, 0.12])[0],
                        nps_score=nps,
                        csat_score=csat,
                        comment=comment,
                        category=nlp["category"],
                        sentiment_label=nlp["sentiment_label"],
                        sentiment_score=nlp["sentiment_score"],
                        sentiment_engine=nlp["sentiment_engine"],
                        key_phrases_json=nlp["key_phrases"],
                        submitted_at=sub_at,
                    )
                )
                total_feedback += 1

            # Follow-up tasks (for non-churned clients mainly, 1-2 per account)
            if client.status != "churned":
                n_tasks = 2 if archetype == "distressed" else (1 if RNG.random() < 0.82 else 0)
                for ti in range(n_tasks):
                    t_title, t_type = RNG.choice(TASK_TEMPLATES)
                    if ti == 0 and archetype == "distressed":
                        due = today + timedelta(days=RNG.randint(-8, 7))
                        t_prio = RNG.choices(["high", "urgent"], weights=[0.5, 0.5])[0]
                        t_status = RNG.choices(["pending", "in_progress"], weights=[0.65, 0.35])[0]
                    else:
                        due = today + timedelta(days=RNG.randint(-5, 25))
                        t_prio = RNG.choices(["low", "medium", "high"], weights=[0.2, 0.5, 0.3])[0]
                        t_status = RNG.choices(["pending", "in_progress", "completed"], weights=[0.48, 0.22, 0.30])[0]
                    db.add(
                        Task(
                            client_id=client.id,
                            assigned_to_id=client.owner_id,
                            created_by_id=users[0].id,
                            title=f"{t_title} — {client.company_name}",
                            description=f"Action linked to {client.company_name} ({client.segment} · renewal {client.renewal_date.isoformat()}).",
                            task_type=t_type,
                            priority=t_prio,
                            status=t_status,
                            due_date=due,
                            completed_at=(now - timedelta(days=RNG.randint(0, 6))) if t_status == "completed" else None,
                        )
                    )

        db.commit()

        # 4. Generate historical + current explainable health scores for every client
        all_clients = db.query(Client).all()
        for c in all_clients:
            acts = db.query(ClientActivity).filter(ClientActivity.client_id == c.id).all()
            tks = db.query(SupportTicket).filter(SupportTicket.client_id == c.id).all()
            fbs = db.query(Feedback).filter(Feedback.client_id == c.id).all()
            revs = db.query(ClientRevenue).filter(ClientRevenue.client_id == c.id).all()

            # 4 historical monthly snapshots strictly before today
            for back_days in (90, 60, 30):
                snap = today - timedelta(days=back_days)
                if snap < c.onboarding_date:
                    continue
                hist = compute_health_components(c, acts, tks, fbs, revs, as_of=snap)
                db.add(ClientHealthScore(client_id=c.id, is_current=False, **hist))
            db.flush()
            recalculate_client_health(db, c.id, as_of=today, commit=False)
        db.commit()

        # 5. Train actual Scikit-learn churn model + K-Means segmentation
        ml_result = train_and_persist_churn_model(db)

        # 6. Pre-seed 3 deterministic AI insights so AI Assistant page has rich history on first visit
        sample_risk = db.query(Client).filter(Client.status == "at_risk").first() or all_clients[0]
        generate_ai_recommendation(db, action_type="dissatisfied_scan", user=users[0], client_id=None)
        generate_ai_recommendation(db, action_type="retention_strategy", user=users[0], client_id=sample_risk.id)
        generate_ai_recommendation(db, action_type="meeting_brief", user=users[1], client_id=sample_risk.id)

        print(
            f"SEED COMPLETE: {len(all_clients)} clients ({num_churned} churned), "
            f"{total_activities} activities, {total_tickets} tickets, {total_feedback} feedback records."
        )
        m = ml_result["metrics"]
        print(
            f"CHURN MODEL ({m['selected_model']}): ROC-AUC={m['roc_auc']}, CV-AUC={m['cv_roc_auc_mean']}, "
            f"F1={m['f1_score']}, Precision={m['precision']}, Recall={m['recall']}"
        )
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
