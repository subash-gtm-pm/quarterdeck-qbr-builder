"""CSM portal. Pick a synthetic account, set the value drivers, download the deck."""

from __future__ import annotations

import streamlit as st
import streamlit.components.v1 as components

from quarterdeck.config import Settings
from quarterdeck.connectors.bundle import load_bundle
from quarterdeck.deck.charts import build_charts
from quarterdeck.deck.html_renderer import render_html
from quarterdeck.deck.pptx_renderer import render_pptx
from quarterdeck.deck.theme import resolve_theme
from quarterdeck.formatting import format_metric
from quarterdeck.models import ValueAssumptions
from quarterdeck.roi.engine import build_qbr

st.set_page_config(page_title="Quarterdeck", page_icon="▣", layout="wide")

st.markdown(
    """
    <style>
    .stApp { background: #F3EEE4; }
    h1 { font-family: Georgia, Palatino, serif; font-weight: 600; letter-spacing: -0.03em; }
    .banner {
      background: #1C2430; color: #F3EEE4; padding: 8px 14px; border-radius: 8px;
      font-size: 14px; margin-bottom: 12px;
    }
    .health { display: inline-block; padding: 2px 10px; border-radius: 999px; font-weight: 700; }
    .expanding { background: #E5F2EA; color: #1F6A45; }
    .steady { background: #F6E7D8; color: #8A4B12; }
    .at_risk { background: #F8E4E1; color: #8E2F2F; }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource
def context():
    settings = Settings()
    return settings, load_bundle(settings)


settings, bundle = context()
accounts = bundle.crm.list_accounts()

st.markdown(
    "<div class='banner'>Synthetic fixture · fictional Bramble book · not a customer record</div>",
    unsafe_allow_html=True,
)
st.title("Quarterdeck")
st.write(
    "Build the quarterly review from the book. The value-driver rates are assumptions, "
    "and every other figure is a fixture or a formula."
)

left, right = st.columns([1, 2], gap="large")
with left:
    labels = {f"{account.name}  ·  {account.segment.replace('_', ' ')}": account for account in accounts}
    choice = st.radio("Account", list(labels), index=0)
    account = labels[choice]
    quarter = st.selectbox("Quarter", list(bundle.book.quarters), index=2)
    theme_id = st.selectbox("Theme", ["bramble", "slate"])
    st.caption(f"CSM {account.csm_name}  ·  renewal {account.renewal_date.isoformat()}")

with right:
    st.subheader("Value-driver assumptions")
    st.caption("These three inputs are stamped on the deck. They are not measurements.")
    rate = st.slider("Fully loaded hourly rate (USD)", min_value=40, max_value=250, value=92, step=1)
    minutes_workflow = st.slider("Minutes saved per completed workflow", 0, 60, 18)
    minutes_ticket = st.slider("Minutes saved per deflected ticket", 0, 90, 22)

assumptions = ValueAssumptions(
    hourly_rate_usd=float(rate),
    minutes_saved_per_workflow=float(minutes_workflow),
    minutes_saved_per_deflected_ticket=float(minutes_ticket),
)
package = build_qbr(account.account_id, quarter, assumptions, bundle)
health = package.health
st.markdown(
    f"### {account.name}  <span class='health {health}'>{health.replace('_', ' ')}</span>",
    unsafe_allow_html=True,
)
metrics = st.columns(4)
cards = [
    ("ROI", "roi_multiple"),
    ("Value delivered", "value_delivered_usd"),
    ("Adoption", "adoption_rate"),
    ("SLA", "sla_attainment"),
]
for column, (label, name) in zip(metrics, cards, strict=True):
    column.metric(label, format_metric(package.ledger.get(name, quarter)))

st.write(package.narrative.executive_bullets[0])

trace_rows = []
for name in (
    "adoption_rate",
    "seat_utilization",
    "team_breadth",
    "hours_saved",
    "value_delivered_usd",
    "quarterly_cost_usd",
    "roi_multiple",
    "payback_months",
    "sla_attainment",
    "days_to_renewal",
):
    record = package.ledger.get(name, quarter)
    trace_rows.append(
        {
            "Metric": record.name,
            "Value": format_metric(record),
            "Source": record.source,
            "Formula": record.formula or "source field",
        }
    )
with st.expander("Metric trace", expanded=False):
    st.dataframe(trace_rows, hide_index=True, use_container_width=True)

wins, risks, opportunities = st.columns(3)
wins.write("**Wins**")
wins.write("\n\n".join(package.narrative.wins) or "No win rule fired this quarter.")
risks.write("**Risks**")
risks.write("\n\n".join(package.narrative.risks) or "No risk rule fired this quarter.")
opportunities.write("**Opportunities**")
opportunities.write("\n\n".join(package.narrative.opportunities) or "No expansion rule fired this quarter.")
st.write("**Next**")
for line in package.narrative.recommendations:
    st.write(line)

if st.button("Build QBR deck", type="primary"):
    theme = resolve_theme(theme_id, account.accent)
    charts = build_charts(package, theme)
    pptx_bytes = render_pptx(package, theme, charts)
    html = render_html(package, theme, charts)
    st.session_state["pptx"] = pptx_bytes
    st.session_state["html"] = html
    st.session_state["stem"] = f"qbr-{account.account_id}-{quarter}"

if "pptx" in st.session_state:
    file_left, file_right = st.columns(2)
    file_left.download_button(
        "Download PowerPoint",
        data=st.session_state["pptx"],
        file_name=st.session_state["stem"] + ".pptx",
        mime="application/vnd.openxmlformats-officedocument.presentationml.presentation",
    )
    file_right.download_button(
        "Download HTML deck",
        data=st.session_state["html"],
        file_name=st.session_state["stem"] + ".html",
        mime="text/html",
    )
    st.subheader("Deck preview")
    components.html(st.session_state["html"], height=860, scrolling=True)
