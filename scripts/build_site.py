#!/usr/bin/env python3
"""
Static Site Generator for DOT Consortium Directory.
Reads verified JSON datasets from data/ and writes zero-dependency static HTML,
sitemap.xml, and robots.txt into docs/.
"""

import html
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DOCS_DIR = ROOT / "docs"


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def fmt_int(n: int) -> str:
    return f"{int(n):,}"


def fmt_money(val: float | int | None) -> str:
    if val is None:
        return "Not published"
    if val == 0:
        return "$0 (Included)"
    if float(val).is_integer():
        return "$" + f"{int(val)}"
    return "$" + f"{val:,.2f}"


def esc(text: Any) -> str:
    return html.escape(str(text), quote=True)


def get_outbound_url(slug: str, affiliates: dict) -> str:
    entry = affiliates.get("links", {}).get(slug, {})
    return entry.get("tracking_url") or entry.get("official_url") or "#"


def est_year1_owner_op(p: dict) -> float | None:
    """Estimated 1-driver Year 1 cost assuming 1 pre-employment drug test + 1 random drug test."""
    if p.get("category") != "consortium" or p.get("annual_base_fee") is None:
        return None
    base = float(p["annual_base_fee"])
    extra_driver_file = 18.0 if p["slug"] == "labworks-usa" else 0.0
    pre = float(p["pre_employment_drug_test_fee"] or 0)
    rand = float(p["random_drug_test_fee"] or 0)
    return base + extra_driver_file + pre + rand


def render_layout(
    *,
    title: str,
    description: str,
    body_html: str,
    site_config: dict,
    prefix: str = "",
    canonical_path: str = "",
    json_ld: str = "",
    include_app_js: bool = False,
) -> str:
    base_url = site_config["base_url"].rstrip("/")
    canonical_url = f"{base_url}/{canonical_path.lstrip('/')}" if canonical_path else f"{base_url}/"
    site_name = site_config["site_name"]
    last_verified = site_config["last_verified"]

    json_ld_block = f'<script type="application/ld+json">\n{json_ld}\n</script>' if json_ld else ""
    js_block = f'<script src="{prefix}assets/app.js" defer></script>' if include_app_js else ""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(description)}">
  <link rel="canonical" href="{esc(canonical_url)}">
  <link rel="stylesheet" href="{prefix}assets/style.css">
  {json_ld_block}
</head>
<body>
  <div class="disclosure-bar">
    <div class="container">
      <strong>Disclosure:</strong> This directory is free for owner-operators and small fleets. Some outbound provider links are affiliate or referral links that may earn us a commission at no extra cost to you. <a href="{prefix}affiliate-disclosure.html">Read our full FTC disclosure</a>.
    </div>
  </div>
  <header class="site-header">
    <div class="container header-inner">
      <a class="brand" href="{prefix}index.html">
        <span>{esc(site_name)}</span>
        <span class="brand-badge">49 CFR 382</span>
      </a>
      <nav class="nav-links" aria-label="Primary navigation">
        <a href="{prefix}index.html#directory">Compare C/TPAs</a>
        <a href="{prefix}index.html#calculator">Cost Calculator</a>
        <a href="{prefix}new-authority-checklist.html">New Authority Checklist</a>
        <a href="{prefix}consortium-pricing-explained.html">Pricing Explained</a>
        <a href="{prefix}index.html#states">By State</a>
        <a href="{prefix}about.html">Methodology</a>
      </nav>
    </div>
  </header>
  {body_html}
  <footer class="site-footer">
    <div class="container">
      <div class="footer-grid">
        <div>
          <strong style="color:#fff;">{esc(site_name)}</strong>
          <p>Independent pricing directory for FMCSA DOT drug &amp; alcohol testing consortiums (C/TPAs) and new-authority compliance partners. Prices verified from public provider pages on {esc(last_verified)}.</p>
        </div>
        <div>
          <strong style="color:#fff;">Compliance Guides</strong>
          <p><a href="{prefix}new-authority-checklist.html">New MC/DOT Authority Checklist</a><br>
          <a href="{prefix}consortium-pricing-explained.html">Consortium Pricing &amp; Hidden Fees</a><br>
          <a href="{prefix}about.html">About &amp; Data Methodology</a><br>
          <a href="{prefix}affiliate-disclosure.html">FTC Affiliate Disclosure</a></p>
        </div>
        <div>
          <strong style="color:#fff;">Official FMCSA Resources</strong>
          <p><a href="{esc(site_config['official_references']['fmcsa_overview'])}" target="_blank" rel="noopener noreferrer">FMCSA Drug &amp; Alcohol Overview</a><br>
          <a href="{esc(site_config['official_references']['fmcsa_clearinghouse'])}" target="_blank" rel="noopener noreferrer">FMCSA Clearinghouse Portal</a><br>
          <a href="{esc(site_config['official_references']['fmcsa_census_dataset'])}" target="_blank" rel="noopener noreferrer">FMCSA Motor Carrier Census Data</a></p>
        </div>
      </div>
      <div class="footer-bottom">
        Informational resource only — not legal advice and not affiliated with FMCSA, USDOT, or UCR. Always confirm current pricing and federal requirements directly with your provider and <a href="https://www.fmcsa.dot.gov/" target="_blank" rel="noopener noreferrer">fmcsa.dot.gov</a>.
      </div>
    </div>
  </footer>
  {js_block}
</body>
</html>
"""


def render_provider_table_rows(providers: list[dict], affiliates: dict, prefix: str = "", consortium_only: bool = False) -> str:
    rows = []
    for p in providers:
        if consortium_only and p["category"] != "consortium":
            continue
        out_url = get_outbound_url(p["slug"], affiliates)
        est_y1 = est_year1_owner_op(p)
        base_display = p.get("price_display") or (f"{fmt_money(p['annual_base_fee'])}/yr" if p.get("annual_base_fee") is not None else "Check site")
        if p.get("promo_first_year_fee"):
            base_display += '<br><span class="muted">$' + f"{p['promo_first_year_fee']} yr 1 w/ promo</span>"

        pre_str = fmt_money(p.get("pre_employment_drug_test_fee")) if p["category"] == "consortium" else "N/A"
        rand_str = fmt_money(p.get("random_drug_test_fee")) if p["category"] == "consortium" else "N/A"
        ch_badge = '<span class="badge badge-green">Included</span>' if p.get("clearinghouse_included") else '<span class="badge badge-gray">Separate / Add-on</span>'
        if p["category"] != "consortium":
            ch_badge = '<span class="badge badge-blue">Filing Partner</span>'

        est_str = ('<strong>$' + f"{est_y1:,.2f}</strong>").replace(".00", "") if est_y1 is not None else '<span class="muted">—</span>'
        data_base = p["annual_base_fee"] if p.get("annual_base_fee") is not None else 999999
        data_y1 = est_y1 if est_y1 is not None else 999999

        rows.append(f"""
        <tr data-category="{esc(p['category'])}" data-randoms="{'yes' if p.get('randoms_included') else 'no'}" data-clearinghouse="{'yes' if p.get('clearinghouse_included') else 'no'}" data-name="{esc(p['name'])}" data-base="{data_base}" data-year1="{data_y1}">
          <td>
            <a href="{prefix}providers/{esc(p['slug'])}.html" style="font-weight:700;font-size:1rem;">{esc(p['name'])}</a><br>
            <span class="badge {'badge-blue' if p['category'] == 'consortium' else 'badge-amber'}">{esc(p['pricing_model_label'])}</span>
          </td>
          <td><span class="price-main">{base_display}</span></td>
          <td>{pre_str}</td>
          <td>{rand_str}</td>
          <td>{ch_badge}</td>
          <td>{est_str}</td>
          <td>
            <a class="btn btn-sm" href="{esc(out_url)}" target="_blank" rel="noopener noreferrer sponsored">Visit Site</a>
            <div style="margin-top:0.35rem;"><a href="{prefix}providers/{esc(p['slug'])}.html" style="font-size:0.82rem;">Full profile →</a></div>
          </td>
        </tr>""")
    return "\n".join(rows)


def build_index(
    site_config: dict,
    fmcsa: dict,
    providers: list[dict],
    affiliates: dict,
    published_states: list[dict],
    published_guides: list[dict],
) -> str:
    totals = fmcsa["us_totals"]
    state_cards = []
    for s in published_states:
        state_cards.append(f"""
        <div class="card">
          <div style="display:flex;justify-content:space-between;align-items:center;">
            <a href="states/{esc(s['slug'])}.html" style="font-weight:700;font-size:1.05rem;">{esc(s['name'])} ({esc(s['code'])})</a>
            <span class="badge badge-blue">{fmt_int(s['active_carriers'])} active</span>
          </div>
          <p class="muted" style="margin:0.45rem 0 0;">
            {fmt_int(s['single_truck_carriers'])} single-truck ({s['single_truck_share_pct']}%) · {fmt_int(s['new_2026_carriers'])} new in 2026
          </p>
        </div>""")

    guide_cards = [
        """<div class="card">
          <a href="new-authority-checklist.html" style="font-weight:700;font-size:1.05rem;">New MC/DOT Authority Compliance Checklist</a>
          <p class="muted" style="margin:0.4rem 0 0;">Step-by-step order for USDOT/MC, BOC-3, UCR, FMCSA Clearinghouse, C/TPA designation, and pre-employment drug test.</p>
        </div>""",
        """<div class="card">
          <a href="consortium-pricing-explained.html" style="font-weight:700;font-size:1.05rem;">DOT Consortium Pricing &amp; Hidden Fees Explained</a>
          <p class="muted" style="margin:0.4rem 0 0;">How annual membership fees compare to per-test bills, policy charges, third-party collection fees, and fixed Dec 1 renewals.</p>
        </div>""",
    ]
    for g in published_guides:
        guide_cards.append(f"""
        <div class="card">
          <a href="guides/{esc(g['slug'])}.html" style="font-weight:700;font-size:1.05rem;">{esc(g['title'])}</a>
          <p class="muted" style="margin:0.4rem 0 0;">{esc(g['description'])}</p>
        </div>""")

    body = f"""
  <section class="hero">
    <div class="container">
      <h1>DOT Drug &amp; Alcohol Consortium Directory</h1>
      <p class="lead">Verified public pricing for FMCSA-compliant C/TPA consortiums and new-authority filing partners — built for solo owner-operators and small trucking fleets under 49 CFR Part 382 &amp; Part 40.</p>
      <div class="stat-grid">
        <div class="stat-card">
          <div class="stat-value">{fmt_int(totals['active_carriers'])}</div>
          <div class="stat-label">Active US FMCSA Carriers (Live Census)</div>
        </div>
        <div class="stat-card">
          <div class="stat-value">{fmt_int(totals['single_truck_carriers'])}</div>
          <div class="stat-label">Single-Truck Owner-Operators</div>
        </div>
        <div class="stat-card">
          <div class="stat-value">{fmt_int(totals['new_2026_carriers'])}</div>
          <div class="stat-label">New US Carriers Added in 2026</div>
        </div>
        <div class="stat-card">
          <div class="stat-value">{site_config['fmcsa_random_drug_rate_pct']}% / {site_config['fmcsa_random_alcohol_rate_pct']}%</div>
          <div class="stat-label">FMCSA Random Drug / Alcohol Rates</div>
        </div>
      </div>
    </div>
  </section>

  <main class="container">
    <section id="directory">
      <h2>Compare Verified DOT Consortiums &amp; Compliance Partners</h2>
      <p class="section-sub">Every price below was verified directly from each provider's live website on {esc(site_config['last_verified'])}. "Est. Year 1 (1 Driver)" assumes 1 pre-employment drug test + 1 random drug test.</p>

      <div class="filter-bar">
        <div class="filter-group">
          <label for="filter-category">Provider Type</label>
          <select id="filter-category">
            <option value="all">All Providers ({len(providers)})</option>
            <option value="consortium">DOT C/TPA Consortiums Only</option>
            <option value="authority_partner">Authority, BOC-3 &amp; UCR Partners</option>
          </select>
        </div>
        <div class="filter-group">
          <label for="filter-model">Testing Fee Structure</label>
          <select id="filter-model">
            <option value="all">Any Pricing Model</option>
            <option value="randoms_included">Random Tests Included ($0)</option>
            <option value="pay_per_test">Pay-Per-Test Consortium</option>
          </select>
        </div>
        <div class="filter-group">
          <label for="filter-clearinghouse">Clearinghouse C/TPA</label>
          <select id="filter-clearinghouse">
            <option value="all">Any</option>
            <option value="included">Included in Base Plan</option>
          </select>
        </div>
        <div class="filter-group">
          <label for="sort-providers">Sort By</label>
          <select id="sort-providers">
            <option value="default">Featured Order</option>
            <option value="base">Lowest Annual Base Fee</option>
            <option value="year1">Lowest Est. Year 1 (1 Driver)</option>
            <option value="name">Provider Name (A–Z)</option>
          </select>
        </div>
      </div>
      <p id="provider-count" class="muted" style="margin:0 0 0.75rem;"></p>

      <div class="table-wrap">
        <table id="provider-table">
          <thead>
            <tr>
              <th>Provider</th>
              <th>Published Base Fee</th>
              <th>Pre-Emp Drug Test</th>
              <th>Random Drug Test</th>
              <th>Clearinghouse</th>
              <th>Est. Year 1 (1 Driver)</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            {render_provider_table_rows(providers, affiliates, prefix="")}
          </tbody>
        </table>
      </div>
    </section>

    <section id="calculator">
      <h2>Owner-Operator &amp; Small Fleet Annual Cost Calculator</h2>
      <p class="section-sub">Compare real first-year or renewal costs across consortiums with published numeric pricing. At FMCSA's 50% drug random rate, a solo owner-operator averages 0.5 random drug tests per year (0 or 1+ pulls).</p>
      <div class="card" id="cost-calculator">
        <div class="calc-grid">
          <div class="filter-group">
            <label for="calc-drivers">CDL Drivers in Fleet</label>
            <input id="calc-drivers" type="number" min="1" max="25" value="1">
          </div>
          <div class="filter-group">
            <label for="calc-rand-drug">Expected Random Drug Tests / Yr</label>
            <input id="calc-rand-drug" type="number" min="0" max="25" value="1">
          </div>
          <div class="filter-group">
            <label for="calc-rand-alc">Expected Random Alcohol Tests / Yr</label>
            <input id="calc-rand-alc" type="number" min="0" max="25" value="0">
          </div>
          <div class="filter-group" style="justify-content:center;">
            <label for="calc-preemp" style="display:flex;align-items:center;gap:0.5rem;text-transform:none;font-size:0.9rem;color:var(--ink);cursor:pointer;">
              <input id="calc-preemp" type="checkbox" checked style="width:auto;">
              Include Pre-Employment Drug Test (New Authority)
            </label>
          </div>
        </div>
        <div id="calc-results" class="calc-results"></div>
        <p class="muted" style="margin:1rem 0 0;">Note: National Drug Screening displays package pricing at checkout and is omitted from numeric calculations. Optional add-ons (such as Labworks USA's $78 written policy or $21/driver Clearinghouse fee, or US Drug Test Centers' $279.90 Complete Compliance tier) are noted on each card.</p>
      </div>
    </section>

    <section id="states">
      <h2>DOT Consortium Directory by State</h2>
      <p class="section-sub">State carrier counts pulled directly from the FMCSA Motor Carrier Census File (queried {esc(fmcsa['queried_at'])}). Additional states are published nightly.</p>
      <div class="grid-3">
        {"".join(state_cards)}
      </div>
    </section>

    <section id="guides">
      <h2>Owner-Operator Compliance Guides</h2>
      <p class="section-sub">Plain-English guides grounded in 49 CFR Part 382, 49 CFR Part 40, and official FMCSA resources.</p>
      <div class="grid-2">
        {"".join(guide_cards)}
      </div>
    </section>
  </main>
"""

    json_ld = json.dumps({
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": site_config["site_name"],
        "url": site_config["base_url"],
        "description": site_config["tagline"],
    }, indent=2)

    return render_layout(
        title=f"{site_config['site_name']} — Compare Verified DOT C/TPA Pricing (2026)",
        description=site_config["tagline"],
        body_html=body,
        site_config=site_config,
        prefix="",
        canonical_path="index.html",
        json_ld=json_ld,
        include_app_js=True,
    )


def build_new_authority_checklist(site_config: dict, providers: list[dict], affiliates: dict) -> str:
    ap_url = get_outbound_url("annual-permit", affiliates)
    ftc_url = get_outbound_url("fast-trucking-compliance", affiliates)
    ev_url = get_outbound_url("evergreen-comply", affiliates)
    vi_url = get_outbound_url("vertical-identity", affiliates)
    tc_url = get_outbound_url("trucking-comply", affiliates)
    refs = site_config["official_references"]

    body = f"""
  <main class="container">
    <div class="breadcrumb"><a href="index.html">Home</a> / New Authority Checklist</div>
    <h1>New MC/DOT Authority Drug &amp; Alcohol Compliance Checklist</h1>
    <p class="section-sub">Federal compliance steps required before a new CDL owner-operator or interstate motor carrier hauls its first load, with official FMCSA links and verified partner options.</p>

    <div class="callout">
      <strong>Federal Rule (49 CFR 382.103 &amp; 382.305):</strong> An owner-operator who employs only themselves and operates a CDL-requiring Commercial Motor Vehicle (26,001+ lbs GVWR/GCWR, 16+ passengers, or placarded hazmat) cannot run a solo random testing pool. You must join a DOT-compliant Consortium/Third-Party Administrator (C/TPA) and designate that C/TPA in the FMCSA Clearinghouse.
    </div>

    <div class="card" style="margin-bottom:1.25rem;">
      <h2>Step 1: USDOT Number, MC Operating Authority, BOC-3 &amp; UCR</h2>
      <ul class="check-list">
        <li><strong>USDOT &amp; MC Authority:</strong> Register directly with FMCSA via the Unified Registration System at <a href="https://www.fmcsa.dot.gov/registration" target="_blank" rel="noopener noreferrer">fmcsa.dot.gov/registration</a>, or use a flat-fee filing service such as <a href="{esc(ap_url)}" target="_blank" rel="noopener noreferrer sponsored">Annual Permit</a> ($299 USDOT / $450 MC incl. FMCSA fee) or <a href="{esc(ftc_url)}" target="_blank" rel="noopener noreferrer sponsored">Fast Trucking Compliance</a> ($499 USDOT + MC incl. FMCSA fee).</li>
        <li><strong>BOC-3 Process Agent Filing:</strong> Required across all 50 states and D.C. before interstate MC authority goes active. Verified flat-fee options: <a href="providers/annual-permit.html">Annual Permit</a> ($60), <a href="providers/trucking-comply.html">Trucking Comply</a> ($57), or <a href="providers/fast-trucking-compliance.html">Fast Trucking Compliance</a> ($75).</li>
        <li><strong>UCR (Unified Carrier Registration):</strong> Annual interstate registration based on fleet bracket. File directly at <a href="https://www.ucr.gov/" target="_blank" rel="noopener noreferrer">ucr.gov</a> or through a filing partner like <a href="{esc(ap_url)}" target="_blank" rel="noopener noreferrer sponsored">Annual Permit</a> ($97 for 0–2 trucks, government fee included).</li>
      </ul>
    </div>

    <div class="card" style="margin-bottom:1.25rem;">
      <h2>Step 2: Enroll in a DOT Drug &amp; Alcohol Consortium (C/TPA)</h2>
      <ul class="check-list">
        <li>Compare total Year 1 cost (base fee + pre-employment test + random tests + Clearinghouse) rather than just the headline annual fee.</li>
        <li><strong>Randoms Included:</strong> <a href="{esc(ev_url)}" target="_blank" rel="noopener noreferrer sponsored">Evergreen Comply</a> ($99/driver/yr; random drug &amp; alcohol tests + yearly Clearinghouse query included; $65 pre-employment test).</li>
        <li><strong>Consortium + DQF Files:</strong> <a href="{esc(vi_url)}" target="_blank" rel="noopener noreferrer sponsored">Vertical Identity</a> ($85/yr first driver + $25/additional driver; DQF Pro &amp; Clearinghouse C/TPA included; $69 drug test / $59 alcohol test).</li>
        <li><strong>Flat Unlimited Drivers:</strong> <a href="{esc(tc_url)}" target="_blank" rel="noopener noreferrer sponsored">Trucking Comply</a> ($100/yr regular or $80 yr 1 with code CONSORTIUM20 for unlimited drivers; $57 drug test).</li>
      </ul>
    </div>

    <div class="card" style="margin-bottom:1.25rem;">
      <h2>Step 3: Register in the FMCSA Clearinghouse &amp; Designate Your C/TPA</h2>
      <ul class="check-list">
        <li>Create your employer and driver account at the official <a href="{esc(refs['fmcsa_clearinghouse'])}" target="_blank" rel="noopener noreferrer">FMCSA Drug &amp; Alcohol Clearinghouse</a>.</li>
        <li>Under <strong>49 CFR 382.705(b)(6)</strong>, owner-operators must designate a C/TPA in the Clearinghouse to report violations and return-to-duty information on their behalf.</li>
        <li>Run a <strong>full pre-employment Clearinghouse query</strong> before operating a CMV, and run at least one <strong>annual limited query</strong> every 12 months thereafter.</li>
      </ul>
    </div>

    <div class="card" style="margin-bottom:1.25rem;">
      <h2>Step 4: Complete Your Pre-Employment DOT Drug Test &amp; Keep Audit Records</h2>
      <ul class="check-list">
        <li><strong>Verified Negative Result First (49 CFR 382.301):</strong> You must receive a verified negative DOT urine drug test result from a Medical Review Officer (MRO) before performing safety-sensitive CDL duties under your new USDOT number.</li>
        <li><strong>Audit Packet for Your New Entrant Safety Audit:</strong> Keep your current Certificate of Enrollment, signed written DOT drug &amp; alcohol policy (49 CFR 382.601), verified negative pre-employment result, and Clearinghouse query receipts ready for FMCSA's mandatory New Entrant Safety Audit within your first 18 months.</li>
      </ul>
    </div>

    <p><a class="btn" href="index.html#calculator">Estimate Your First-Year Consortium Cost →</a></p>
  </main>
"""
    return render_layout(
        title=f"New MC/DOT Authority Compliance Checklist | {site_config['site_name']}",
        description="Step-by-step new trucking authority checklist covering USDOT/MC, BOC-3, UCR, FMCSA Clearinghouse C/TPA designation, and pre-employment DOT drug testing.",
        body_html=body,
        site_config=site_config,
        prefix="",
        canonical_path="new-authority-checklist.html",
    )


def build_pricing_explained(site_config: dict) -> str:
    refs = site_config["official_references"]
    body = f"""
  <main class="container">
    <div class="breadcrumb"><a href="index.html">Home</a> / Consortium Pricing Explained</div>
    <h1>DOT Consortium Pricing &amp; Hidden Fees Explained</h1>
    <p class="section-sub">Why a "$49.95/year" consortium can end up costing more than a "$99/year" or "$199.95/year" plan once tests, policies, and Clearinghouse fees are added.</p>

    <div class="grid-2" style="margin-bottom:1.5rem;">
      <div class="card">
        <h3>Model 1: Pay-Per-Test Consortiums</h3>
        <p>You pay a lower annual membership fee to sit in the random testing pool (for example, $49.95–$100/year), and pay separately each time a pre-employment, random, or post-accident test is ordered ($57–$85 per test).</p>
        <p class="muted"><strong>Best when:</strong> You have multiple drivers on a flat unlimited plan (like Trucking Comply at $100/yr) or want bundled Driver Qualification Files (like Vertical Identity at $85/yr).</p>
      </div>
      <div class="card">
        <h3>Model 2: Random-Tests-Included / All-Inclusive</h3>
        <p>You pay one higher flat annual fee per driver (such as Evergreen Comply at $99/driver/yr for randoms, or US Drug Test Centers at $199.95/yr including pre-employment, random, and post-accident tests) with $0 bill when selected.</p>
        <p class="muted"><strong>Best when:</strong> You are a solo owner-operator who wants predictable budgeting with zero surprise clinic bills if selected once or twice in a year.</p>
      </div>
    </div>

    <div class="card" style="margin-bottom:1.5rem;">
      <h2>5 Real Fees Owner-Operators Overlook When Comparing C/TPAs</h2>
      <ul class="check-list">
        <li><strong>Per-Driver Annual File Fees:</strong> Some low base-fee plans charge an annual company fee plus a per-driver file fee (for example, Labworks USA lists $49.95/year base + $18.00/driver annual file).</li>
        <li><strong>Written DOT Company Policy Fees:</strong> FMCSA (49 CFR 382.601) requires a written drug &amp; alcohol policy. Providers like Vertical Identity and Evergreen Comply include a standard policy; others bill it separately (e.g., $78 at Labworks USA).</li>
        <li><strong>FMCSA Clearinghouse Query &amp; C/TPA Fees:</strong> Designating a C/TPA and running annual queries is mandatory. Some providers include C/TPA designation or annual queries in the base fee, while others charge $21–$150/year extra.</li>
        <li><strong>Third-Party Collection Site &amp; Alternate Selection Fees:</strong> Check the provider's published rate sheet. For instance, Labworks USA publishes a $40 fee for choosing a third-party collection site and a $35 fee if an inactive driver is left on your roster and selected for a random test.</li>
        <li><strong>Calendar-Year vs. 365-Day Renewals:</strong> Some consortiums run a full 365 days from enrollment, while others (such as US Drug Test Centers) renew on a fixed calendar date (December 1st) regardless of when you joined.</li>
      </ul>
    </div>

    <div class="card" style="margin-bottom:1.5rem;">
      <h2>How FMCSA Random Testing Rates Affect Your Annual Cost</h2>
      <p>Under <strong>49 CFR 382.305</strong>, FMCSA mandates minimum annual random testing rates of <strong>{site_config['fmcsa_random_drug_rate_pct']}% for controlled substances (drugs)</strong> and <strong>{site_config['fmcsa_random_alcohol_rate_pct']}% for alcohol</strong> across the consortium's entire driver pool. Because draws are scientifically random and conducted at least quarterly, a solo owner-operator may be selected zero times, once, or even twice in a single calendar year. See FMCSA's official <a href="{esc(refs['fmcsa_overview'])}" target="_blank" rel="noopener noreferrer">Drug &amp; Alcohol Rules Overview</a> and <a href="{esc(refs['fmcsa_best_practices_pdf'])}" target="_blank" rel="noopener noreferrer">Random Testing Best Practices (PDF)</a>.</p>
    </div>

    <p><a class="btn" href="index.html#calculator">Run Your Numbers in the Cost Calculator →</a></p>
  </main>
"""
    return render_layout(
        title=f"DOT Consortium Pricing & Hidden Fees Explained | {site_config['site_name']}",
        description="Breakdown of DOT drug & alcohol consortium annual fees, per-test charges, Clearinghouse fees, hidden rate-sheet charges, and FMCSA 50%/10% random testing rates.",
        body_html=body,
        site_config=site_config,
        prefix="",
        canonical_path="consortium-pricing-explained.html",
    )


def build_affiliate_disclosure(site_config: dict) -> str:
    body = f"""
  <main class="container">
    <div class="breadcrumb"><a href="index.html">Home</a> / Affiliate Disclosure</div>
    <h1>FTC Affiliate &amp; Referral Disclosure</h1>
    <div class="card">
      <p>In accordance with the Federal Trade Commission (FTC) guidelines concerning the use of endorsements and testimonials in advertising (16 CFR Part 255), {esc(site_config['site_name'])} discloses that certain outbound links on this website are affiliate or referral links.</p>
      <p>If you click a provider link on this site and enroll in a DOT drug &amp; alcohol testing consortium or purchase a compliance filing (such as a BOC-3 or UCR registration), we may receive a referral commission from that provider at <strong>no additional cost to you</strong>.</p>
      <h3>Editorial Independence &amp; Pricing Accuracy</h3>
      <ul class="check-list">
        <li>We list both providers that offer referral programs and major providers that do not (such as US Drug Test Centers and National Drug Screening) so owner-operators can see the real market.</li>
        <li>Our interactive cost calculator sorts strictly by calculated dollar cost using each provider's published rates — never by commission size.</li>
        <li>We disclose watch-out fees, renewal dates, and direct government self-filing alternatives (such as filing USDOT/MC at <a href="https://www.fmcsa.dot.gov/" target="_blank" rel="noopener noreferrer">fmcsa.dot.gov</a> and UCR at <a href="https://www.ucr.gov/" target="_blank" rel="noopener noreferrer">ucr.gov</a>).</li>
      </ul>
      <p class="muted">Last updated: {esc(site_config['last_verified'])}.</p>
    </div>
  </main>
"""
    return render_layout(
        title=f"FTC Affiliate Disclosure | {site_config['site_name']}",
        description="FTC affiliate disclosure and editorial pricing policy for DOT Consortium Directory.",
        body_html=body,
        site_config=site_config,
        prefix="",
        canonical_path="affiliate-disclosure.html",
    )


def build_about(site_config: dict, fmcsa: dict) -> str:
    body = f"""
  <main class="container">
    <div class="breadcrumb"><a href="index.html">Home</a> / About &amp; Methodology</div>
    <h1>About &amp; Data Methodology</h1>
    <div class="card" style="margin-bottom:1.25rem;">
      <h2>Why We Built {esc(site_config['site_name'])}</h2>
      <p>New owner-operators and small trucking fleets routinely face confusing "from $49" ads, undisclosed per-test charges, and aggressive third-party compliance callers the week their USDOT number goes live. This directory puts published C/TPA consortium pricing, test fees, and FMCSA requirements side by side in plain English.</p>
    </div>
    <div class="card" style="margin-bottom:1.25rem;">
      <h2>1. Live FMCSA Carrier Census Data</h2>
      <p>All US and state carrier counts on this site are queried directly from the U.S. Department of Transportation's public <a href="{esc(fmcsa['dataset_portal_url'])}" target="_blank" rel="noopener noreferrer">FMCSA Company Census File (Dataset ID: {esc(fmcsa['dataset_id'])})</a> via Socrata Open Data API.</p>
      <ul class="check-list">
        <li><strong>Query Date:</strong> {esc(fmcsa['queried_at'])}</li>
        <li><strong>Endpoint:</strong> <code>{esc(fmcsa['source_url'])}</code></li>
        <li><strong>Scope:</strong> Active US-domiciled motor carriers (<code>status_code='A' AND phy_country='US'</code>) across 50 US states and D.C. ({fmt_int(fmcsa['us_totals']['active_carriers'])} active carriers total; {fmt_int(fmcsa['us_totals']['single_truck_carriers'])} single-truck carriers; {fmt_int(fmcsa['us_totals']['new_2026_carriers'])} added in 2026).</li>
      </ul>
    </div>
    <div class="card">
      <h2>2. Provider Pricing Verification Policy</h2>
      <p>Every provider price, feature, and watch-out note is verified directly from that provider's live public webpage on <strong>{esc(site_config['last_verified'])}</strong>. We do not estimate unstated fees or fabricate reviews. If a provider does not publish a fixed dollar price publicly, we state that clearly and link to their official page.</p>
    </div>
  </main>
"""
    return render_layout(
        title=f"About & Data Methodology | {site_config['site_name']}",
        description="How DOT Consortium Directory verifies live C/TPA pricing and queries the official FMCSA Motor Carrier Census dataset.",
        body_html=body,
        site_config=site_config,
        prefix="",
        canonical_path="about.html",
    )


def build_provider_page(p: dict, site_config: dict, affiliates: dict) -> str:
    out_url = get_outbound_url(p["slug"], affiliates)
    est_y1 = est_year1_owner_op(p)
    base_display = p.get("price_display") or (f"{fmt_money(p['annual_base_fee'])}/year" if p.get("annual_base_fee") is not None else "See provider checkout")
    features_li = "".join(f"<li>{esc(item)}</li>" for item in p.get("included_features", []))
    watch_li = "".join(f"<li>{esc(item)}</li>" for item in p.get("watch_outs", []))
    est_row = (
        ('<tr><td><strong>Est. 1-Driver Year 1 Total</strong></td><td><strong>$' + f"{est_y1:,.2f}</strong> (1 pre-emp + 1 random drug test)</td></tr>").replace(".00", "")
        if est_y1 is not None else ""
    )
    phone_row = f'<tr><td><strong>Published Phone</strong></td><td>{esc(p["phone"])}</td></tr>' if p.get("phone") else ""

    body = f"""
  <main class="container">
    <div class="breadcrumb"><a href="../index.html">Home</a> / <a href="../index.html#directory">Providers</a> / {esc(p['name'])}</div>
    <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:flex-start;gap:1rem;margin-bottom:1.25rem;">
      <div>
        <span class="badge {'badge-blue' if p['category'] == 'consortium' else 'badge-amber'}">{esc(p['category_label'])}</span>
        <h1 style="margin:0.4rem 0 0.35rem;">{esc(p['name'])} — Verified Pricing &amp; Review</h1>
        <p class="muted" style="margin:0;">Prices verified {esc(p['verified_at'])} from <a href="{esc(p['verified_source_url'])}" target="_blank" rel="noopener noreferrer">{esc(p['verified_source_url'])}</a></p>
      </div>
      <div>
        <a class="btn" href="{esc(out_url)}" target="_blank" rel="noopener noreferrer sponsored">Visit {esc(p['name'])} →</a>
      </div>
    </div>

    <div class="card" style="margin-bottom:1.5rem;">
      <p style="margin-top:0;font-size:1.03rem;">{esc(p['summary'])}</p>
      <p class="muted" style="margin-bottom:0;"><strong>Best for:</strong> {esc(p['best_for'])}</p>
    </div>

    <div class="table-wrap" style="margin-bottom:1.5rem;">
      <table>
        <thead>
          <tr><th colspan="2">Verified Pricing &amp; Program Details</th></tr>
        </thead>
        <tbody>
          <tr><td><strong>Published Base Fee</strong></td><td><span class="price-main">{esc(base_display)}</span>{f" ({esc(p['promo_note'])})" if p.get('promo_note') else ""}</td></tr>
          <tr><td><strong>Additional Driver Fee</strong></td><td>{fmt_money(p.get('additional_driver_fee')) if p.get('additional_driver_fee') is not None else "See plan details"}</td></tr>
          <tr><td><strong>Unlimited Fleet Tier</strong></td><td>{f"{fmt_money(p['unlimited_fleet_fee'])}/year" if p.get('unlimited_fleet_fee') is not None else "Not published / per-driver"}</td></tr>
          <tr><td><strong>Pre-Employment Drug Test</strong></td><td>{fmt_money(p.get('pre_employment_drug_test_fee')) if p['category'] == 'consortium' else "N/A"}</td></tr>
          <tr><td><strong>Random Drug Test</strong></td><td>{fmt_money(p.get('random_drug_test_fee')) if p['category'] == 'consortium' else "N/A"}</td></tr>
          <tr><td><strong>Random Breath Alcohol Test</strong></td><td>{fmt_money(p.get('random_alcohol_test_fee')) if p['category'] == 'consortium' else "N/A"}</td></tr>
          <tr><td><strong>FMCSA Clearinghouse</strong></td><td>{esc(p.get('clearinghouse_note', 'See provider'))}</td></tr>
          <tr><td><strong>Collection Network</strong></td><td>{esc(p.get('collection_sites', 'Nationwide'))}</td></tr>
          {est_row}
          {phone_row}
        </tbody>
      </table>
    </div>

    <div class="grid-2" style="margin-bottom:1.5rem;">
      <div class="card">
        <h2 style="margin-top:0;">What's Included</h2>
        <ul class="check-list">{features_li}</ul>
      </div>
      <div class="card">
        <h2 style="margin-top:0;">Watch-Outs &amp; Fine Print</h2>
        <ul class="check-list">{watch_li}</ul>
      </div>
    </div>

    <p><a class="btn btn-outline" href="../index.html#directory">← Back to Full Directory</a> <a class="btn" href="../index.html#calculator" style="margin-left:0.5rem;">Compare in Cost Calculator</a></p>
  </main>
"""
    return render_layout(
        title=f"{p['name']} Pricing & DOT Consortium Details (2026) | {site_config['site_name']}",
        description=f"Verified {p['name']} pricing, test fees, Clearinghouse inclusions, and watch-outs for owner-operators and small fleets.",
        body_html=body,
        site_config=site_config,
        prefix="../",
        canonical_path=f"providers/{p['slug']}.html",
    )


def build_state_page(s: dict, site_config: dict, fmcsa: dict, providers: list[dict], affiliates: dict) -> str:
    refs = site_config["official_references"]
    base_url = site_config["base_url"].rstrip("/")
    page_url = f"{base_url}/states/{s['slug']}.html"

    faqs = [
        {
            "q": f"Do {s['name']} owner-operators have to join a DOT drug & alcohol consortium?",
            "a": f"Yes. Under federal regulation 49 CFR Part 382, any {s['name']}-based owner-operator operating a CDL-requiring Commercial Motor Vehicle (26,001+ lbs GVWR/GCWR, 16+ passengers, or placarded hazmat) cannot manage their own random testing pool and must enroll in a DOT-compliant C/TPA consortium."
        },
        {
            "q": f"How many active FMCSA motor carriers are registered in {s['name']}?",
            "a": f"According to the FMCSA Motor Carrier Census File queried on {fmcsa['queried_at']}, {s['name']} has {fmt_int(s['active_carriers'])} active US-domiciled motor carriers, including {fmt_int(s['single_truck_carriers'])} single-truck owner-operators ({s['single_truck_share_pct']}% of active carriers) and {fmt_int(s['new_2026_carriers'])} newly added carriers in 2026."
        },
        {
            "q": f"What are the FMCSA random testing rates for {s['name']} CDL drivers?",
            "a": f"FMCSA random testing rates are federal and apply uniformly across {s['name']} and all US states: {site_config['fmcsa_random_drug_rate_pct']}% annual minimum for controlled substances (drugs) and {site_config['fmcsa_random_alcohol_rate_pct']}% annual minimum for alcohol."
        },
        {
            "q": f"Can I use a nationwide DOT consortium if my truck is registered in {s['name']}?",
            "a": f"Yes. DOT C/TPA consortiums are federally regulated by FMCSA rather than state-licensed. Nationwide providers such as Vertical Identity, Evergreen Comply, Trucking Comply, and US Drug Test Centers use 20,000+ nationwide collection sites covering {s['name']} and every interstate corridor."
        }
    ]

    faq_html = "".join(
        f'<div class="card" style="margin-bottom:0.85rem;"><h3 style="margin-top:0;">{esc(f["q"])}</h3><p style="margin-bottom:0;">{esc(f["a"])}</p></div>'
        for f in faqs
    )

    json_ld = json.dumps({
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebPage",
                "name": f"{s['name']} DOT Drug & Alcohol Consortium Directory ({s['code']})",
                "url": page_url,
                "description": f"Compare verified DOT drug & alcohol consortiums for {s['name']} owner-operators and small fleets, backed by live FMCSA census data ({fmt_int(s['active_carriers'])} active carriers).",
                "dateModified": fmcsa["queried_at"]
            },
            {
                "@type": "FAQPage",
                "mainEntity": [
                    {
                        "@type": "Question",
                        "name": f["q"],
                        "acceptedAnswer": {"@type": "Answer", "text": f["a"]}
                    }
                    for f in faqs
                ]
            }
        ]
    }, indent=2)

    body = f"""
  <section class="hero">
    <div class="container">
      <div class="breadcrumb" style="color:#cbd5e1;"><a href="../index.html" style="color:#fff;">Home</a> / <a href="../index.html#states" style="color:#fff;">States</a> / {esc(s['name'])}</div>
      <h1>{esc(s['name'])} DOT Drug &amp; Alcohol Consortium Directory ({esc(s['code'])})</h1>
      <p class="lead">Verified C/TPA consortium pricing and FMCSA compliance rules for {esc(s['name'])} owner-operators, new authorities, and small fleets.</p>
      <div class="stat-grid">
        <div class="stat-card">
          <div class="stat-value">{fmt_int(s['active_carriers'])}</div>
          <div class="stat-label">Active FMCSA Carriers in {esc(s['code'])}</div>
        </div>
        <div class="stat-card">
          <div class="stat-value">{fmt_int(s['single_truck_carriers'])}</div>
          <div class="stat-label">Single-Truck Operators ({s['single_truck_share_pct']}%)</div>
        </div>
        <div class="stat-card">
          <div class="stat-value">{fmt_int(s['small_fleet_carriers_1_to_5'])}</div>
          <div class="stat-label">Small Fleets (1–5 Trucks, {s['small_fleet_share_pct']}%)</div>
        </div>
        <div class="stat-card">
          <div class="stat-value">{fmt_int(s['new_2026_carriers'])}</div>
          <div class="stat-label">New {esc(s['code'])} Carriers Added in 2026</div>
        </div>
      </div>
    </div>
  </section>

  <main class="container">
    <section>
      <h2>Verified DOT Consortiums Serving {esc(s['name'])} ({esc(s['code'])})</h2>
      <p class="section-sub">All consortiums below operate nationwide DOT collection networks covering {esc(s['name'])} and interstate corridors. Prices verified {esc(site_config['last_verified'])}.</p>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Provider</th>
              <th>Published Base Fee</th>
              <th>Pre-Emp Drug Test</th>
              <th>Random Drug Test</th>
              <th>Clearinghouse</th>
              <th>Est. Year 1 (1 Driver)</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            {render_provider_table_rows(providers, affiliates, prefix="../", consortium_only=True)}
          </tbody>
        </table>
      </div>
    </section>

    <section>
      <h2>{esc(s['name'])} Owner-Operator Compliance Snapshot</h2>
      <div class="card">
        <p style="margin-top:0;">According to the <a href="{esc(fmcsa['dataset_portal_url'])}" target="_blank" rel="noopener noreferrer">FMCSA Motor Carrier Census File</a> (queried {esc(fmcsa['queried_at'])}), <strong>{s['single_truck_share_pct']}%</strong> of all active motor carriers domiciled in {esc(s['name'])} operate a single power unit ({fmt_int(s['single_truck_carriers'])} carriers), and <strong>{s['small_fleet_share_pct']}%</strong> operate 1–5 trucks.</p>
        <p>Every {esc(s['name'])} carrier operating CDL-requiring vehicles must comply with <strong>49 CFR Part 382</strong> and <strong>49 CFR Part 40</strong>: enroll in a DOT random testing consortium, designate that C/TPA in the <a href="{esc(refs['fmcsa_clearinghouse'])}" target="_blank" rel="noopener noreferrer">FMCSA Clearinghouse</a>, pass a verified negative pre-employment drug test before hauling the first load, and maintain an active Certificate of Enrollment and written drug &amp; alcohol policy for New Entrant Safety Audits.</p>
        <p style="margin-bottom:0;"><a href="../new-authority-checklist.html">Read the New Authority Compliance Checklist →</a> · <a href="../index.html#calculator">Estimate Your {esc(s['code'])} Annual Cost →</a></p>
      </div>
    </section>

    <section>
      <h2>Frequently Asked Questions — {esc(s['name'])} DOT Consortiums</h2>
      {faq_html}
    </section>
  </main>
"""
    return render_layout(
        title=f"{s['name']} DOT Drug & Alcohol Consortium Directory ({s['code']}) | {site_config['site_name']}",
        description=f"Compare verified DOT C/TPA consortium pricing for {s['name']} owner-operators ({fmt_int(s['active_carriers'])} active FMCSA carriers). Live census data and compliance FAQ.",
        body_html=body,
        site_config=site_config,
        prefix="../",
        canonical_path=f"states/{s['slug']}.html",
        json_ld=json_ld,
    )


def build_guide_page(guide_item: dict, site_config: dict, providers: list[dict], affiliates: dict) -> str:
    """Generates accurate, regulation-cited HTML for any queued guide topic."""
    slug = guide_item["slug"]
    title = guide_item["title"]
    desc = guide_item["description"]
    refs = site_config["official_references"]

    guide_sections: dict[str, str] = {
        "hotshot-trucking-consortium-requirements": """
          <div class="card" style="margin-bottom:1.25rem;">
            <h2>When Does a Hotshot Driver Need a DOT Consortium?</h2>
            <p>Under <strong>49 CFR 382.103</strong>, DOT drug and alcohol testing rules apply to every driver who operates a Commercial Motor Vehicle (CMV) requiring a Commercial Driver's License (CDL). For hotshot operators, the deciding factor is your <strong>Gross Combination Weight Rating (GCWR)</strong> — not your actual loaded scale weight.</p>
            <ul class="check-list">
              <li><strong>CDL Hotshot (GCWR 26,001+ lbs, e.g., 14,000 lb truck + 14,000 lb trailer = 28,000 lbs):</strong> Requires a Class A CDL, a DOT drug &amp; alcohol consortium (C/TPA), a verified negative pre-employment drug test, and FMCSA Clearinghouse C/TPA designation.</li>
              <li><strong>Non-CDL Hotshot (GCWR 26,000 lbs or under, no placarded hazmat):</strong> Requires a USDOT number (and MC authority for interstate for-hire freight) and DOT medical card, but is <em>exempt</em> from 49 CFR Part 382 DOT random drug testing and Clearinghouse queries.</li>
            </ul>
          </div>""",
        "fmcsa-clearinghouse-annual-query-guide": f"""
          <div class="card" style="margin-bottom:1.25rem;">
            <h2>Annual Clearinghouse Query Rules (49 CFR 382.701)</h2>
            <p>Every FMCSA-regulated employer — including solo owner-operators — must run at least one <strong>limited query</strong> in the <a href="{esc(refs['fmcsa_clearinghouse'])}" target="_blank" rel="noopener noreferrer">FMCSA Drug &amp; Alcohol Clearinghouse</a> for each CDL driver at least once every 12 months.</p>
            <ul class="check-list">
              <li><strong>Designate a C/TPA First:</strong> Owner-operators must designate a Consortium/Third-Party Administrator inside the Clearinghouse portal (49 CFR 382.705).</li>
              <li><strong>Included vs. Extra:</strong> Evergreen Comply ($99/yr) includes running each driver's annual Clearinghouse query; Vertical Identity ($85/yr) includes C/TPA designation at no charge; Labworks USA charges $21/driver for Clearinghouse management.</li>
            </ul>
          </div>""",
        "dot-random-testing-rates-explained": f"""
          <div class="card" style="margin-bottom:1.25rem;">
            <h2>How the 50% Drug / 10% Alcohol Federal Rates Work</h2>
            <p>Under <strong>49 CFR 382.305</strong>, FMCSA sets the minimum annual percentage rates for random testing at <strong>{site_config['fmcsa_random_drug_rate_pct']}% for controlled substances</strong> and <strong>{site_config['fmcsa_random_alcohol_rate_pct']}% for alcohol</strong>.</p>
            <ul class="check-list">
              <li>Selections are spread reasonably throughout the year (typically quarterly) using a scientifically valid random number generator.</li>
              <li>Because every driver has an equal chance of selection in each draw, a solo owner-operator can be selected 0, 1, or 2+ times in a year.</li>
              <li>If you want zero billing surprises when drawn, compare randoms-included plans like Evergreen Comply ($99/yr) or US Drug Test Centers ($199.95/yr) against pay-per-test plans.</li>
            </ul>
          </div>""",
    }

    default_section = f"""
      <div class="card" style="margin-bottom:1.25rem;">
        <h2>Key FMCSA Requirements &amp; Practical Takeaways</h2>
        <p>{esc(desc)}</p>
        <ul class="check-list">
          <li><strong>Federal Authority:</strong> DOT drug &amp; alcohol testing for CDL operators is governed by <strong>49 CFR Part 382</strong> (FMCSA rules) and <strong>49 CFR Part 40</strong> (collection, lab, and MRO procedures).</li>
          <li><strong>C/TPA Requirement:</strong> Solo owner-operators cannot administer their own random pool and must enroll with a C/TPA and designate that C/TPA in the <a href="{esc(refs['fmcsa_clearinghouse'])}" target="_blank" rel="noopener noreferrer">FMCSA Clearinghouse</a>.</li>
          <li><strong>Audit Readiness:</strong> Keep your Certificate of Enrollment, written DOT drug &amp; alcohol policy, verified negative pre-employment test result, and Clearinghouse query records accessible for your New Entrant Safety Audit.</li>
        </ul>
      </div>"""

    section_html = guide_sections.get(slug, default_section)

    body = f"""
  <main class="container">
    <div class="breadcrumb"><a href="../index.html">Home</a> / <a href="../index.html#guides">Guides</a> / {esc(title)}</div>
    <h1>{esc(title)}</h1>
    <p class="section-sub">{esc(desc)}</p>
    {section_html}
    <section>
      <h2>Compare Verified DOT Consortiums</h2>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Provider</th>
              <th>Published Base Fee</th>
              <th>Pre-Emp Drug Test</th>
              <th>Random Drug Test</th>
              <th>Clearinghouse</th>
              <th>Est. Year 1 (1 Driver)</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            {render_provider_table_rows(providers, affiliates, prefix="../", consortium_only=True)}
          </tbody>
        </table>
      </div>
    </section>
    <p><a class="btn" href="../index.html#calculator">Open the Annual Cost Calculator →</a></p>
  </main>
"""
    return render_layout(
        title=f"{title} | {site_config['site_name']}",
        description=desc,
        body_html=body,
        site_config=site_config,
        prefix="../",
        canonical_path=f"guides/{slug}.html",
    )


def build_sitemap_and_robots(site_config: dict, rel_paths: list[str]) -> tuple[str, str]:
    base_url = site_config["base_url"].rstrip("/")
    lastmod = site_config["last_verified"]
    urls = []
    for rp in sorted(set(rel_paths)):
        loc = f"{base_url}/{rp}" if rp != "index.html" else f"{base_url}/"
        priority = "1.0" if rp == "index.html" else ("0.8" if rp.startswith(("providers/", "states/")) else "0.7")
        urls.append(
            f"  <url>\n    <loc>{esc(loc)}</loc>\n    <lastmod>{lastmod}</lastmod>\n    <priority>{priority}</priority>\n  </url>"
        )
    sitemap = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(urls)
        + "\n</urlset>\n"
    )
    robots = f"User-agent: *\nAllow: /\n\nSitemap: {base_url}/sitemap.xml\n"
    return sitemap, robots


def build_site() -> dict:
    site_config = load_json(DATA_DIR / "site_config.json")
    fmcsa = load_json(DATA_DIR / "fmcsa_state_counts.json")
    providers = load_json(DATA_DIR / "providers.json")
    affiliates = load_json(DATA_DIR / "affiliates.json")
    publish_log = load_json(DATA_DIR / "publish_log.json")

    (DOCS_DIR / "providers").mkdir(parents=True, exist_ok=True)
    (DOCS_DIR / "states").mkdir(parents=True, exist_ok=True)
    (DOCS_DIR / "guides").mkdir(parents=True, exist_ok=True)

    state_by_slug = {s["slug"]: s for s in fmcsa["states"]}

    published_state_slugs = list(site_config["featured_states"])
    published_guides: list[dict] = []
    for entry in publish_log.get("entries", []):
        if entry.get("type") == "state" and entry.get("slug") not in published_state_slugs:
            published_state_slugs.append(entry["slug"])
        elif entry.get("type") == "guide":
            published_guides.append(entry)

    published_states = [state_by_slug[slug] for slug in published_state_slugs if slug in state_by_slug]

    written_rel_paths: list[str] = []

    def write_page(rel_path: str, content: str) -> None:
        out = DOCS_DIR / rel_path
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(content, encoding="utf-8")
        written_rel_paths.append(rel_path)

    write_page("index.html", build_index(site_config, fmcsa, providers, affiliates, published_states, published_guides))
    write_page("new-authority-checklist.html", build_new_authority_checklist(site_config, providers, affiliates))
    write_page("consortium-pricing-explained.html", build_pricing_explained(site_config))
    write_page("affiliate-disclosure.html", build_affiliate_disclosure(site_config))
    write_page("about.html", build_about(site_config, fmcsa))

    for p in providers:
        write_page(f"providers/{p['slug']}.html", build_provider_page(p, site_config, affiliates))

    for s in published_states:
        write_page(f"states/{s['slug']}.html", build_state_page(s, site_config, fmcsa, providers, affiliates))

    for g in published_guides:
        write_page(f"guides/{g['slug']}.html", build_guide_page(g, site_config, providers, affiliates))

    sitemap_xml, robots_txt = build_sitemap_and_robots(site_config, written_rel_paths)
    (DOCS_DIR / "sitemap.xml").write_text(sitemap_xml, encoding="utf-8")
    (DOCS_DIR / "robots.txt").write_text(robots_txt, encoding="utf-8")

    return {
        "total_html_pages": len(written_rel_paths),
        "core_pages": 5,
        "provider_pages": len(providers),
        "state_pages": len(published_states),
        "guide_pages": len(published_guides),
        "sitemap_urls": len(written_rel_paths),
    }


if __name__ == "__main__":
    summary = build_site()
    print(json.dumps(summary, indent=2))
