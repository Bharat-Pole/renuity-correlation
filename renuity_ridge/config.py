"""
config.py
=========
Single source of truth for:
  - Target KPIs and their formulas
  - Feature sets per target
  - Columns that need log/log1p transform
  - Business interpretation templates

Update this file when:
  - Adding/removing a target
  - Changing feature set for a target
  - Refining a business interpretation
"""

# ── ID columns (kept untransformed) ───────────────────────────────────
ID_COLS = ["Week_YearWeek", "Week_Start_Date", "Week_End_Date"]

# ── Ridge CV settings ─────────────────────────────────────────────────
RIDGE_ALPHAS = [0.01, 0.1, 1, 10, 100, 1000]
RIDGE_CV_FOLDS = 5

# ── Target formulas and transforms ────────────────────────────────────
TARGET_CONFIG = {
    "cost_per_lead": {
        "formula": "Marketing Cost / Raw Lead Count",
        "target_transform": "log",
        "unit": "$",
        "description": "Cost efficiency of lead acquisition — top of funnel",
    },
    "set_rate": {
        "formula": "Set Count / Raw Lead Count",
        "target_transform": "log",
        "unit": "%",
        "description": "Call centre efficiency at converting leads into appointments",
    },
    "issue_rate": {
        "formula": "Net Issue Count / Set Count",
        "target_transform": "log",
        "unit": "%",
        "description": "Confirmation effectiveness — appointments that issue",
    },
    "demo_rate": {
        "formula": "Demo Count / Net Issue Count",
        "target_transform": "log",
        "unit": "%",
        "description": "Rep show-up rate — confirmed appointments that demo",
    },
    "cost_per_demo": {
        "formula": "Marketing Cost / Demo Count",
        "target_transform": "log",
        "unit": "$",
        "description": "Cost efficiency through to demo stage",
    },
    "gross_close_rate": {
        "formula": "Sold Count / Demo Count",
        "target_transform": "log",
        "unit": "%",
        "description": "Rep closing effectiveness on completed demos",
    },
    "net_close_rate": {
        "formula": "(Sold - Cancel - BTD) / Net Issue",
        "target_transform": "log",
        "unit": "%",
        "description": "Net retained conversion — GCR adjusted for fallout",
    },
    "avg_ticket_size": {
        "formula": "Net Sales $ / Net Sales Count",
        "target_transform": "log",
        "unit": "$",
        "description": "Average revenue per sold job",
    },
}

# ── Feature sets per target ───────────────────────────────────────────
FEATURE_SETS = {
    "cost_per_lead": [
        "mrkt_cost_affiliate",
        "mrkt_cost_digital_ads",
        "mrkt_cost_revshare",
        "mrkt_cost_agency_fee",
        "raw_lead_count_mrk",
    ],
    "set_rate": [
        "raw_lead_count_mrk",
        "sales_rep_count",
        "leads_per_rep",
        "cost_per_lead",
        "mrkt_cost_affiliate",
        "mrkt_cost_digital_ads",
        "mrkt_cost_revshare",
    ],
    "issue_rate": [
        "set_rate",
        "raw_lead_count_mrk",
        "sales_rep_count",
        "leads_per_rep",
        "cost_per_lead",
        "mrkt_cost_affiliate",
        "mrkt_cost_digital_ads",
        "mrkt_cost_revshare",
    ],
    "demo_rate": [
        "set_rate",
        "issue_rate",
        "raw_lead_count_mrk",
        "sales_rep_count",
        "leads_per_rep",
        "cost_per_lead",
        "mrkt_cost_affiliate",
        "mrkt_cost_digital_ads",
        "mrkt_cost_revshare",
    ],
    "cost_per_demo": [
        "set_rate",
        "issue_rate",
        "demo_rate",
        "sales_rep_count",
        "leads_per_rep",
        "cost_per_lead",
        "mrkt_cost_affiliate",
        "mrkt_cost_digital_ads",
        "mrkt_cost_revshare",
    ],
    "gross_close_rate": [
        "sales_rep_count",
        "demos_per_rep",
        "avg_ticket_size",
        "cost_per_demo",
        "leads_per_rep",
        "cost_per_lead",
        "set_rate",
        "issue_rate",
        "demo_rate",
        "mrkt_cost_affiliate",
        "mrkt_cost_digital_ads",
        "mrkt_cost_revshare",
    ],
    "net_close_rate": [
        "mrkt_cost_affiliate",
        "mrkt_cost_digital_ads",
        "mrkt_cost_revshare",
        "cost_per_lead",
        "cancel_count_mrk",
        "btd_count_mrk",
        "cancel_amount_mrk",
        "btd_amount_mrk",
        "demo_rate",
        "issue_rate",
        "set_rate",
        "sales_rep_count",
        "sold_count_mrk",
        "gross_close_rate",
    ],
    "avg_ticket_size": [
        "mrkt_cost_affiliate",
        "mrkt_cost_digital_ads",
        "mrkt_cost_revshare",
        "cost_per_lead",
        "cancel_count_mrk",
        "btd_count_mrk",
        "cancel_amount_mrk",
        "btd_amount_mrk",
        "set_rate",
        "demo_rate",
        "issue_rate",
        "sales_rep_count",
        "sold_count_mrk",
        "gross_close_rate_logit",
    ],
}

# ── Columns that can legitimately be zero (use log1p instead of log) ──
# Treated as log1p where they appear as features.
LOG1P_COLUMNS = {
    "mrkt_cost_directmail",
    "cancel_count_mrk",
    "btd_count_mrk",
    "cancel_amount_mrk",
    "btd_amount_mrk",
}

# ── Columns to skip transform entirely (already ratios or logits) ─────
SKIP_TRANSFORM = {
    "digital_mix_ratio",
    "affiliate_mix_ratio",
    "fallout_rate",
    # Logit-transformed rates
    "set_rate_logit",
    "issue_rate_logit",
    "demo_rate_logit",
    "gross_close_rate_logit",
    "net_close_rate_logit",
    # Engineered ratios/spreads
    "funnel_conversion_logit",
    "gcr_ncr_logit_spread",
    "set_to_issue_logit_ratio",
    "issue_to_demo_logit_ratio",
    "demo_to_close_logit_ratio",
    "cpl_set_logit_interaction",
    "cpl_cpd_ratio",
    "ticket_fallout_spread",
}

# ── Business interpretation templates ─────────────────────────────────
# key = (target, feature), value = interpretation when coef is significant
# Use "{direction}" placeholder — replaced with + or − at runtime.
INTERPRETATIONS = {
    # ── cost_per_lead ──────────────────────────────────────────────
    ("cost_per_lead", "mrkt_cost_revshare"):
        "Rev share is an expensive channel. Scaling its spend lifts blended CPL.",
    ("cost_per_lead", "mrkt_cost_digital_ads"):
        "Digital ad spend lifts CPL through the numerator (mechanical effect).",
    ("cost_per_lead", "mrkt_cost_affiliate"):
        "Affiliate contracts are fixed — typically doesn't shift blended CPL.",
    ("cost_per_lead", "mrkt_cost_agency_fee"):
        "Agency fees are overhead amortised across leads.",
    ("cost_per_lead", "raw_lead_count_mrk"):
        "Raw leads are the denominator of CPL — more volume dilutes CPL mechanically.",

    # ── set_rate ──────────────────────────────────────────────────
    ("set_rate", "mrkt_cost_revshare"):
        "Rev share pre-qualified leads set at higher rates than blended average.",
    ("set_rate", "raw_lead_count_mrk"):
        "Volume dilution — high-lead weeks overwhelm call centre capacity, dropping per-lead conversion.",
    ("set_rate", "sales_rep_count"):
        "Rep count scaling can dilute set rate during hiring ramp — new reps convert less.",
    ("set_rate", "leads_per_rep"):
        "Capacity pressure — too many leads per rep hurts per-call conversion quality.",
    ("set_rate", "cost_per_lead"):
        "Higher CPL correlates with lead quality — premium leads set at higher rates.",
    ("set_rate", "mrkt_cost_affiliate"):
        "Affiliate spend alone doesn't drive set rate once channel mix is controlled.",
    ("set_rate", "mrkt_cost_digital_ads"):
        "Digital spend doesn't independently drive set rate — effect absorbed by rev share.",

    # ── issue_rate ────────────────────────────────────────────────
    ("issue_rate", "cost_per_lead"):
        "Premium leads confirm appointments more reliably — quality cascades through.",
    ("issue_rate", "set_rate"):
        "Upstream set rate quality cascades into issue rate.",
    ("issue_rate", "raw_lead_count_mrk"):
        "Volume pressure cascades through funnel — high lead weeks see lower issue rate.",
    ("issue_rate", "leads_per_rep"):
        "Capacity pressure hurts confirmation quality — overstretched reps miss follow-ups.",
    ("issue_rate", "sales_rep_count"):
        "Rep count doesn't independently drive issue rate.",
    ("issue_rate", "mrkt_cost_affiliate"):
        "Affiliate spend doesn't independently affect issue rate.",
    ("issue_rate", "mrkt_cost_digital_ads"):
        "Digital spend doesn't independently affect issue rate.",
    ("issue_rate", "mrkt_cost_revshare"):
        "Rev share channel effect mediated through upstream rates.",

    # ── demo_rate ─────────────────────────────────────────────────
    ("demo_rate", "sales_rep_count"):
        "Rep count scaling can reduce demo rate during hiring ramp — new reps complete fewer demos.",
    ("demo_rate", "cost_per_lead"):
        "Better leads (higher CPL) show up for demos more reliably.",
    ("demo_rate", "issue_rate"):
        "Upstream issue rate quality cascades — well-confirmed appointments demo more.",
    ("demo_rate", "set_rate"):
        "Upstream set rate quality cascades into demo completion.",
    ("demo_rate", "leads_per_rep"):
        "Capacity pressure signal at demo stage.",
    ("demo_rate", "raw_lead_count_mrk"):
        "Upstream volume pressure cascades into demo completion.",
    ("demo_rate", "mrkt_cost_digital_ads"):
        "Digital spend indirect effect on demo rate.",
    ("demo_rate", "mrkt_cost_affiliate"):
        "Affiliate spend indirect effect on demo rate.",
    ("demo_rate", "mrkt_cost_revshare"):
        "Rev share effect mediated through upstream rates at demo stage.",

    # ── cost_per_demo ─────────────────────────────────────────────
    ("cost_per_demo", "cost_per_lead"):
        "CPL is the mechanical precursor to CPD — CPD = CPL × (1/funnel_conversion).",
    ("cost_per_demo", "set_rate"):
        "Better set rate → more demos per lead dollar → lower CPD.",
    ("cost_per_demo", "issue_rate"):
        "Issue quality compounds into lower CPD — fewer dropouts pre-demo.",
    ("cost_per_demo", "demo_rate"):
        "Demo completion reduces CPD directly (denominator effect).",
    ("cost_per_demo", "sales_rep_count"):
        "Rep count effect on CPD is marginal — absorbed by funnel rates.",
    ("cost_per_demo", "leads_per_rep"):
        "Capacity utilisation affects CPD through demo throughput.",
    ("cost_per_demo", "mrkt_cost_digital_ads"):
        "Channel spend effect on CPD mostly absorbed by CPL.",
    ("cost_per_demo", "mrkt_cost_affiliate"):
        "Channel spend effect on CPD mostly absorbed by CPL.",
    ("cost_per_demo", "mrkt_cost_revshare"):
        "Rev share channel effect on CPD mostly absorbed by CPL.",

    # ── gross_close_rate ──────────────────────────────────────────
    ("gross_close_rate", "avg_ticket_size"):
        "PRICE RESISTANCE — bigger tickets are harder to close.",
    ("gross_close_rate", "mrkt_cost_revshare"):
        "Rev share brings high-intent leads that close at higher rates.",
    ("gross_close_rate", "cost_per_lead"):
        "Premium leads close better at the final stage.",
    ("gross_close_rate", "demos_per_rep"):
        "Rep engagement intensity correlates with close quality.",
    ("gross_close_rate", "set_rate"):
        "Upstream set rate quality cascades into close.",
    ("gross_close_rate", "issue_rate"):
        "Upstream issue rate quality cascades into close.",
    ("gross_close_rate", "demo_rate"):
        "Demo rate effect on GCR mostly absorbed by upstream rates.",
    ("gross_close_rate", "cost_per_demo"):
        "CPD effect absorbed by CPL and upstream rates.",
    ("gross_close_rate", "sales_rep_count"):
        "Rep headcount doesn't independently drive close rate.",
    ("gross_close_rate", "leads_per_rep"):
        "Leads per rep effect absorbed by demos_per_rep.",
    ("gross_close_rate", "mrkt_cost_affiliate"):
        "Affiliate spend doesn't independently drive GCR.",
    ("gross_close_rate", "mrkt_cost_digital_ads"):
        "Digital spend doesn't independently drive GCR.",

    # ── net_close_rate ────────────────────────────────────────────
    ("net_close_rate", "gross_close_rate"):
        "Primary driver — NCR = GCR adjusted for fallout.",
    ("net_close_rate", "sold_count_mrk"):
        "Direct numerator component of NCR.",
    ("net_close_rate", "cancel_count_mrk"):
        "Direct numerator deduction — cancels reduce NCR.",
    ("net_close_rate", "btd_count_mrk"):
        "Direct numerator deduction — BTDs reduce NCR.",
    ("net_close_rate", "demo_rate"):
        "Better demos → better closes → less fallout → higher NCR.",
    ("net_close_rate", "set_rate"):
        "Upstream quality cascade — marginal effect.",
    ("net_close_rate", "issue_rate"):
        "Upstream quality cascade — effect absorbed by GCR and demo_rate.",
    ("net_close_rate", "mrkt_cost_digital_ads"):
        "Marginal positive channel effect on retention.",
    ("net_close_rate", "cancel_amount_mrk"):
        "Cancel severity — magnitude effect usually dominated by count.",
    ("net_close_rate", "btd_amount_mrk"):
        "BTD severity — magnitude effect usually dominated by count.",
    ("net_close_rate", "sales_rep_count"):
        "Rep count effect at net close stage typically absorbed by upstream drivers.",
    ("net_close_rate", "cost_per_lead"):
        "Lead quality effect on retention mostly absorbed by upstream cascade.",
    ("net_close_rate", "mrkt_cost_affiliate"):
        "Channel spend absorbed by upstream rates.",
    ("net_close_rate", "mrkt_cost_revshare"):
        "Channel spend absorbed by upstream rates.",

    # ── avg_ticket_size ───────────────────────────────────────────
    ("avg_ticket_size", "gross_close_rate_logit"):
        "INVERSE QUALITY-PRICE TRADEOFF — easier closes sell smaller tickets.",
    ("avg_ticket_size", "gross_close_rate"):
        "Quality-price tradeoff — higher close rate weeks carry smaller tickets.",
    ("avg_ticket_size", "sales_rep_count"):
        "Scaled rep teams enable better upsell and bundling.",
    ("avg_ticket_size", "mrkt_cost_revshare"):
        "Rev share brings premium-ticket customers.",
    ("avg_ticket_size", "cancel_count_mrk"):
        "Larger tickets fall out as cancels, reducing net average.",
    ("avg_ticket_size", "demo_rate"):
        "Demo rate effect on ticket is indirect through customer mix.",
    ("avg_ticket_size", "sold_count_mrk"):
        "Volume effect on ticket absorbed by channel mix.",
    ("avg_ticket_size", "issue_rate"):
        "Indirect effect on ticket size at weekly grain.",
    ("avg_ticket_size", "set_rate"):
        "Indirect effect on ticket size at weekly grain.",
    ("avg_ticket_size", "btd_count_mrk"):
        "BTD effect on net ticket composition — usually marginal.",
    ("avg_ticket_size", "mrkt_cost_affiliate"):
        "Affiliate channel customer mix effect on ticket.",
    ("avg_ticket_size", "btd_amount_mrk"):
        "BTD magnitude effect on net ticket — usually dominated by count.",
    ("avg_ticket_size", "cost_per_lead"):
        "Lead quality proxy — expensive leads may buy larger tickets.",
    ("avg_ticket_size", "cancel_amount_mrk"):
        "Cancel magnitude effect on net ticket.",
    ("avg_ticket_size", "mrkt_cost_digital_ads"):
        "Digital spend effect on ticket size at weekly grain.",
}


def get_interpretation(target, feature, coef, p_value, threshold=0.10, standardized=True):
    """
    Return business interpretation text.

    Parameters
    ----------
    target, feature : str
    coef, p_value   : float
    threshold       : float
        p-value below which the coefficient is considered significant.
    standardized    : bool
        If True  — interpret as "1σ increase → coefσ change in log(target)".
        If False — interpret as log-log elasticity:
                   "1% increase → coef% change in target".
    """
    domain = INTERPRETATIONS.get((target, feature), "")
    direction = "increase" if coef > 0 else "decrease"

    if p_value is None or p_value > threshold:
        return f"Not significant. {domain}".strip()

    if standardized:
        base = (
            f"1σ increase in {feature} → {coef:+.4f}σ {direction} in log({target}). "
        )
    else:
        # True log-log elasticity: coef is % change in Y per 1% change in X
        pct = coef
        base = (
            f"1% increase in {feature} → {pct:+.4f}% {direction} in {target}. "
        )
    return base + domain
