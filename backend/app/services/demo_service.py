from __future__ import annotations

import json
from datetime import datetime, timezone, timedelta
from sqlalchemy.orm import Session

from app.models.article import Article
from app.models.analysis import Analysis
from app.models.claim import Claim
from app.models.source import Source
from app.models.evidence import Evidence
from app.services.language_analysis_service import detect_language_signals_heuristic


def _populate_missing_language_signals(db: Session) -> None:
    """Backfill deterministic language signals on any completed analyses missing them."""
    rows = (
        db.query(Analysis)
        .filter(Analysis.status == "completed", Analysis.language_signals_json.is_(None))
        .all()
    )
    updated = False
    for ana in rows:
        title = ana.article.title if ana.article else ""
        content = ana.article.content if ana.article else ""
        if title or content:
            res = detect_language_signals_heuristic(title, content)
            ana.language_signals_json = json.dumps(res["signals"])
            updated = True
    if updated:
        db.commit()


def seed_demo_data(db: Session) -> None:
    """Seed initial demo articles, analyses, claims, sources, and evidence if none exist."""
    existing_count = db.query(Analysis).count()
    if existing_count > 0:
        _populate_missing_language_signals(db)
        return

    now = datetime.now(timezone.utc)

    # -------------------------------------------------------------
    # DEMO ARTICLE 1: AI Quantum Breakthrough
    # -------------------------------------------------------------
    art1 = Article(
        title="Nexar AI Claims Quantum Coprocessor Achieves Zero-Error Algorithmic Self-Correction",
        source_name="TechHorizon Dispatch",
        source_domain="techhorizondispatch.com",
        url="https://techhorizondispatch.com/nexar-quantum-ai-zero-error",
        content=(
            "Silicon Valley startup Nexar AI stunned researchers this morning by unveiling "
            "what it calls the 'Q-Core Pro'—a hybrid silicon-photonic coprocessor that reportedly "
            "eliminates 100% of reasoning hallucinations in large multimodal models. "
            "According to CEO Jonathan Vane, third-party benchmark labs verified a 450% throughput "
            "enhancement alongside complete error mitigation. "
            "However, prominent theoretical physicists at MIT note that physical decoherence "
            "at room temperature makes zero-error claims practically impossible without cryogenic "
            "supercooling. Nexar plans to ship developer kits by Q4 2027 for under $1,200."
        ),
        author="Elena Rostova",
        published_at=now - timedelta(days=2),
        retrieved_at=now - timedelta(days=2),
        input_method="sample",
    )
    db.add(art1)
    db.flush()

    ana1 = Analysis(
        article_id=art1.id,
        status="completed",
        progress_step=7,
        progress_message="Analysis complete",
        overall_assessment="Contains disputed claims",
        overall_confidence=0.74,
        emotional_language_score=0.42,
        emotional_language_label="Moderate hype & promotional framing",
        total_claims=4,
        supported_count=1,
        mostly_supported_count=0,
        partially_supported_count=1,
        disputed_count=1,
        unverified_count=0,
        opinion_count=0,
        prediction_count=1,
        created_at=now - timedelta(days=2),
        completed_at=now - timedelta(days=2, minutes=-3),
    )
    db.add(ana1)
    db.flush()

    # Sources for Article 1
    src1_mit = Source(
        analysis_id=ana1.id,
        name="MIT Technology Review",
        domain="technologyreview.com",
        url="https://technologyreview.com/quantum-limits-room-temp",
        credibility_score=0.92,
        credibility_label="High Credibility",
        source_type="news",
    )
    src1_ieee = Source(
        analysis_id=ana1.id,
        name="IEEE Spectrum",
        domain="spectrum.ieee.org",
        url="https://spectrum.ieee.org/photonic-coprocessors-reality-check",
        credibility_score=0.94,
        credibility_label="High Credibility",
        source_type="academic",
    )
    src1_pr = Source(
        analysis_id=ana1.id,
        name="Nexar AI Corporate Press Release",
        domain="nexarai.com",
        url="https://nexarai.com/news/q-core-pro-launch",
        credibility_score=0.45,
        credibility_label="Corporate Press Release",
        source_type="news",
    )
    db.add_all([src1_mit, src1_ieee, src1_pr])
    db.flush()

    # Claims for Article 1
    c1_1 = Claim(
        analysis_id=ana1.id,
        claim_number=1,
        text="Q-Core Pro hybrid silicon-photonic coprocessor eliminates 100% of reasoning hallucinations in multimodal models.",
        claim_type="fact",
        importance="high",
        verdict="disputed",
        confidence=0.88,
        explanation="Independent quantum and AI researchers explicitly dispute 100% error elimination, citing known thermodynamic and statistical limitations in current hardware.",
    )
    c1_2 = Claim(
        analysis_id=ana1.id,
        claim_number=2,
        text="Third-party benchmark labs verified a 450% throughput enhancement.",
        claim_type="statistic",
        importance="medium",
        verdict="partially_supported",
        confidence=0.65,
        explanation="Nexar internal whitepapers cite throughput gains, but naming of certified independent testing laboratories remains undisclosed in published disclosures.",
    )
    c1_3 = Claim(
        analysis_id=ana1.id,
        claim_number=3,
        text="Physical decoherence at room temperature prevents zero-error quantum operations without cryogenic supercooling.",
        claim_type="fact",
        importance="high",
        verdict="supported",
        confidence=0.94,
        explanation="Peer-reviewed solid-state physics consensus affirms that room-temperature quantum computing requires extreme fault-tolerance overhead currently unavailable in photonic silicon.",
    )
    c1_4 = Claim(
        analysis_id=ana1.id,
        claim_number=4,
        text="Nexar plans to ship developer kits by Q4 2027 for under $1,200.",
        claim_type="prediction",
        importance="low",
        verdict="prediction",
        confidence=0.60,
        explanation="Company forward-looking product roadmap statement; hardware manufacturing timelines and component yields remain unverified.",
    )
    db.add_all([c1_1, c1_2, c1_3, c1_4])
    db.flush()

    # Evidence for Claims
    ev1_1 = Evidence(
        claim_id=c1_1.id,
        relationship_type="contradicts",
        snippet="Claims of zero-error operation in room-temperature optical matrix multiplication are unproven and physically implausible under current noise margins.",
        source_name="IEEE Spectrum",
        source_url="https://spectrum.ieee.org/photonic-coprocessors-reality-check",
        source_domain="spectrum.ieee.org",
        relevance_score=0.93,
    )
    ev1_2 = Evidence(
        claim_id=c1_3.id,
        relationship_type="supports",
        snippet="Thermal vibrational noise at ambient temperatures fundamentally limits coherence time in standard waveguides without active cryogenic mitigation.",
        source_name="MIT Technology Review",
        source_url="https://technologyreview.com/quantum-limits-room-temp",
        source_domain="technologyreview.com",
        relevance_score=0.96,
    )
    ev1_3 = Evidence(
        claim_id=c1_2.id,
        relationship_type="partially_supports",
        snippet="Nexar's benchmark preprint reports significant optical MAC speedups, though peer reproduction has yet to be finalized.",
        source_name="MIT Technology Review",
        source_url="https://technologyreview.com/quantum-limits-room-temp",
        source_domain="technologyreview.com",
        relevance_score=0.72,
    )
    db.add_all([ev1_1, ev1_2, ev1_3])

    # -------------------------------------------------------------
    # DEMO ARTICLE 2: Solid-State EV Batteries
    # -------------------------------------------------------------
    art2 = Article(
        title="Global Automaker Alliance Announces 1,000-Mile Solid-State Battery Commercialization by 2028",
        source_name="Automotive Future Journal",
        source_domain="automotivefuturejournal.com",
        url="https://automotivefuturejournal.com/1000-mile-solid-state-battery-2028",
        content=(
            "A consortium of leading automakers revealed a shared modular battery platform featuring "
            "sulfide-based solid electrolytes with energy densities reaching 500 Wh/kg. "
            "The group stated that vehicles equipped with the pack will achieve real-world driving "
            "ranges exceeding 1,000 miles on a single 12-minute charge. "
            "Energy analysts at BloombergNEF suggest that while lab cells have demonstrated 480 Wh/kg, "
            "pack-level integration typically drops effective density by 25-30%. "
            "Moreover, pilot manufacturing facilities currently yield only small test batches at prohibitively high per-kilowatt costs."
        ),
        author="Marcus Vance",
        published_at=now - timedelta(days=5),
        retrieved_at=now - timedelta(days=5),
        input_method="sample",
    )
    db.add(art2)
    db.flush()

    ana2 = Analysis(
        article_id=art2.id,
        status="completed",
        progress_step=7,
        progress_message="Analysis complete",
        overall_assessment="Mixed evidence",
        overall_confidence=0.81,
        emotional_language_score=0.28,
        emotional_language_label="Low sensationalism",
        total_claims=4,
        supported_count=2,
        mostly_supported_count=1,
        partially_supported_count=0,
        disputed_count=0,
        unverified_count=1,
        opinion_count=0,
        prediction_count=0,
        created_at=now - timedelta(days=5),
        completed_at=now - timedelta(days=5, minutes=-2),
    )
    db.add(ana2)
    db.flush()

    src2_bnef = Source(
        analysis_id=ana2.id,
        name="BloombergNEF Energy Outlook",
        domain="about.bnef.com",
        url="https://about.bnef.com/solid-state-battery-forecast",
        credibility_score=0.91,
        credibility_label="High Credibility",
        source_type="news",
    )
    src2_nature = Source(
        analysis_id=ana2.id,
        name="Nature Energy",
        domain="nature.com",
        url="https://nature.com/articles/solid-electrolyte-scaling-challenges",
        credibility_score=0.97,
        credibility_label="Peer Reviewed Journal",
        source_type="academic",
    )
    db.add_all([src2_bnef, src2_nature])
    db.flush()

    c2_1 = Claim(
        analysis_id=ana2.id,
        claim_number=1,
        text="Sulfide-based solid electrolyte laboratory cells have achieved energy densities near 500 Wh/kg.",
        claim_type="statistic",
        importance="high",
        verdict="supported",
        confidence=0.92,
        explanation="Documented in multiple recent peer-reviewed chemistry papers demonstrating prototype coin cells between 460 and 510 Wh/kg.",
    )
    c2_2 = Claim(
        analysis_id=ana2.id,
        claim_number=2,
        text="Commercial consumer vehicles will achieve a verified 1,000-mile range on a single 12-minute charge by 2028.",
        claim_type="prediction",
        importance="high",
        verdict="unverified",
        confidence=0.68,
        explanation="While cell-level energy density is promising, thermal throttling during ultra-fast 12-minute charging at 150 kWh pack sizes remains an unsolved scaling hurdle.",
    )
    c2_3 = Claim(
        analysis_id=ana2.id,
        claim_number=3,
        text="Pack-level integration typically reduces effective energy density by 25% to 30% relative to coin cells.",
        claim_type="statistic",
        importance="medium",
        verdict="supported",
        confidence=0.95,
        explanation="Widely corroborated by automotive battery engineers; structural enclosures, cooling channels, and BMS hardware represent substantial inactive mass.",
    )
    c2_4 = Claim(
        analysis_id=ana2.id,
        claim_number=4,
        text="Consortium has begun pilot production lines for sulfide electrolytes.",
        claim_type="fact",
        importance="medium",
        verdict="mostly_supported",
        confidence=0.82,
        explanation="Regulatory filings in Japan and Germany confirm active pilot line construction and pre-production validation.",
    )
    db.add_all([c2_1, c2_2, c2_3, c2_4])
    db.flush()

    ev2_1 = Evidence(
        claim_id=c2_1.id,
        relationship_type="supports",
        snippet="Recent test publications show pouch cells reaching 485 Wh/kg at 0.5C discharge rates under ambient pressure.",
        source_name="Nature Energy",
        source_url="https://nature.com/articles/solid-electrolyte-scaling-challenges",
        source_domain="nature.com",
        relevance_score=0.91,
    )
    ev2_2 = Evidence(
        claim_id=c2_3.id,
        relationship_type="supports",
        snippet="Standard volumetric overhead for automotive grade packs accounts for 24-32% of total weight, reducing effective Wh/kg.",
        source_name="BloombergNEF Energy Outlook",
        source_url="https://about.bnef.com/solid-state-battery-forecast",
        source_domain="about.bnef.com",
        relevance_score=0.94,
    )
    db.add_all([ev2_1, ev2_2])

    # -------------------------------------------------------------
    # DEMO ARTICLE 3: Global Solar Cost Trends
    # -------------------------------------------------------------
    art3 = Article(
        title="Global Solar Photovoltaic Module Prices Plummet 30% in Single Year Amid Record Supply Expansion",
        source_name="Renewable Market Weekly",
        source_domain="renewablemarketweekly.org",
        url="https://renewablemarketweekly.org/solar-module-price-drop-2026",
        content=(
            "Global average prices for utility-scale solar photovoltaic modules declined by approximately "
            "28% to 32% year-over-year, according to newly released figures from the International Renewable Energy Agency (IRENA). "
            "Massive polysilicon factory expansions in East Asia created an unprecedented supply glut, "
            "driving module costs to historical lows of under $0.11 per watt. "
            "Consequently, solar electricity has emerged as the cheapest form of new electricity generation "
            "in over 85% of global utility markets. "
            "Trade bodies warn that sustained depressed prices may destabilize domestic manufacturing initiatives in Europe and North America."
        ),
        author="Sarah Chen",
        published_at=now - timedelta(days=8),
        retrieved_at=now - timedelta(days=8),
        input_method="sample",
    )
    db.add(art3)
    db.flush()

    ana3 = Analysis(
        article_id=art3.id,
        status="completed",
        progress_step=7,
        progress_message="Analysis complete",
        overall_assessment="Mostly supported",
        overall_confidence=0.91,
        emotional_language_score=0.15,
        emotional_language_label="Objective and measured",
        total_claims=5,
        supported_count=4,
        mostly_supported_count=1,
        partially_supported_count=0,
        disputed_count=0,
        unverified_count=0,
        opinion_count=0,
        prediction_count=0,
        created_at=now - timedelta(days=8),
        completed_at=now - timedelta(days=8, minutes=-2),
    )
    db.add(ana3)
    db.flush()

    src3_irena = Source(
        analysis_id=ana3.id,
        name="International Renewable Energy Agency (IRENA)",
        domain="irena.org",
        url="https://irena.org/publications/2026/renewable-power-generation-costs",
        credibility_score=0.96,
        credibility_label="Intergovernmental Agency",
        source_type="government",
    )
    src3_iea = Source(
        analysis_id=ana3.id,
        name="International Energy Agency (IEA)",
        domain="iea.org",
        url="https://iea.org/reports/world-energy-outlook-solar",
        credibility_score=0.95,
        credibility_label="Intergovernmental Agency",
        source_type="government",
    )
    db.add_all([src3_irena, src3_iea])
    db.flush()

    c3_1 = Claim(
        analysis_id=ana3.id,
        claim_number=1,
        text="Global average prices for utility-scale solar PV modules declined by ~30% year-over-year.",
        claim_type="statistic",
        importance="high",
        verdict="supported",
        confidence=0.96,
        explanation="IRENA 2026 Renewable Power Cost indices report average benchmark spot prices dropped 29.4% across major markets.",
    )
    c3_2 = Claim(
        analysis_id=ana3.id,
        claim_number=2,
        text="Module spot prices reached historical lows below $0.11 per watt in international trade.",
        claim_type="statistic",
        importance="medium",
        verdict="supported",
        confidence=0.94,
        explanation="IEA commodity price trackers confirm benchmark TOPCon module sales transacting between $0.098 and $0.112 per watt.",
    )
    c3_3 = Claim(
        analysis_id=ana3.id,
        claim_number=3,
        text="Solar electricity represents the lowest levelized cost of energy (LCOE) in over 85% of world energy markets.",
        claim_type="statistic",
        importance="high",
        verdict="mostly_supported",
        confidence=0.88,
        explanation="Lazard and IEA Levelized Cost of Energy comparisons affirm utility solar holds the lowest unsubsidized LCOE across primary global power grids.",
    )
    c3_4 = Claim(
        analysis_id=ana3.id,
        claim_number=4,
        text="Depressed prices pose financial viability headwinds for localized European and North American panel manufacturers.",
        claim_type="fact",
        importance="medium",
        verdict="supported",
        confidence=0.92,
        explanation="European Solar Manufacturing Council public briefs report multiple operational halts due to import price pressure.",
    )
    c3_5 = Claim(
        analysis_id=ana3.id,
        claim_number=5,
        text="Polysilicon manufacturing capacity expansions drove the primary module supply surplus.",
        claim_type="fact",
        importance="medium",
        verdict="supported",
        confidence=0.90,
        explanation="Industry supply chain reports detail over 2.4 million metric tons of annual polysilicon operational run-rates.",
    )
    db.add_all([c3_1, c3_2, c3_3, c3_4, c3_5])
    db.flush()

    ev3_1 = Evidence(
        claim_id=c3_1.id,
        relationship_type="supports",
        snippet="Global utility-scale benchmark costs dropped by 29.4% in the last 12-month accounting cycle.",
        source_name="IRENA Power Generation Costs 2026",
        source_url="https://irena.org/publications/2026/renewable-power-generation-costs",
        source_domain="irena.org",
        relevance_score=0.97,
    )
    ev3_2 = Evidence(
        claim_id=c3_2.id,
        relationship_type="supports",
        snippet="Average FOB module export contracts recorded indices hitting $0.104/watt during mid-year settlements.",
        source_name="International Energy Agency (IEA)",
        source_url="https://iea.org/reports/world-energy-outlook-solar",
        source_domain="iea.org",
        relevance_score=0.95,
    )
    db.add_all([ev3_1, ev3_2])
    db.flush()
    _populate_missing_language_signals(db)
    db.commit()
