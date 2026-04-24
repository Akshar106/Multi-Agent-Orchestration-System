"""
One IU — Monitoring Dashboard
==============================
Streamlit page automatically discovered because it lives in pages/.
Run the main app with:  streamlit run app.py
Then navigate to "Dashboard" in the sidebar.
"""

import sys
import os

# Make sure imports from the parent directory work
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from collections import Counter, defaultdict
from datetime import datetime

import streamlit as st
from logger import load_query_logs, load_feedback_logs

st.set_page_config(
    page_title="One IU — Monitoring Dashboard",
    page_icon="📊",
    layout="wide",
)

st.title("📊 One IU Router — Monitoring Dashboard")
st.caption("Real-time view of routing performance, user feedback, and quality issues.")

# ================================================================
# LOAD DATA
# ================================================================
query_logs    = load_query_logs()
feedback_logs = load_feedback_logs()

intent_fb  = [r for r in feedback_logs if r["feedback_type"] == "intent"]
session_fb = [r for r in feedback_logs if r["feedback_type"] == "session"]

if not query_logs:
    st.info("No query logs yet. Start routing queries from the main app.")
    st.stop()

# ================================================================
# FLATTEN: one row per intent across all queries
# ================================================================
all_intents = []
for entry in query_logs:
    for intent in entry.get("intents", []):
        all_intents.append({
            "session_id":          entry["session_id"],
            "timestamp":           entry["timestamp"],
            "date":                entry["timestamp"][:10],
            "query":               entry["query"],
            "user_role":           entry["user_role"],
            "latency_ms":          float(entry.get("latency_ms", 0.0)),
            "intent":              intent["intent"],
            "agent_id":            intent["routed_agent_id"],
            "agent_name":          intent["routed_agent_name"],
            "routed_by":           intent["routed_by"],
            "confidence":          float(intent["confidence"]),
            "margin":              float(intent["margin"]),
            "needs_clarification": intent["needs_clarification"],
        })

# ================================================================
# COMPUTE FEEDBACK MAPS
# ================================================================
session_had_wrong = defaultdict(bool)
for row in intent_fb:
    if row["was_correct"] == "0":
        session_had_wrong[row["session_id"]] = True

session_rating_map = {}
for row in session_fb:
    try:
        session_rating_map[row["session_id"]] = int(row["rating"])
    except (ValueError, KeyError):
        pass

# ================================================================
# SECTION 1 — OVERVIEW METRICS
# ================================================================
st.subheader("Overview")

total_queries  = len(query_logs)
total_intents  = len(all_intents)
avg_confidence = round(sum(i["confidence"] for i in all_intents) / total_intents, 3) if all_intents else 0
ratings        = [v for v in session_rating_map.values()]
avg_rating     = round(sum(ratings) / len(ratings), 2) if ratings else None
flagged_wrong  = sum(1 for r in intent_fb if r["was_correct"] == "0")
rejected_count = sum(1 for i in all_intents if i["routed_by"] in ("rejected", "llm_abstained"))

# Latency percentiles (p50 / p95) across all queries that have latency_ms > 0
latencies = sorted(
    e.get("latency_ms", 0.0) for e in query_logs if e.get("latency_ms", 0.0) > 0
)
p50 = latencies[int(len(latencies) * 0.50)] if latencies else 0.0
p95 = latencies[int(len(latencies) * 0.95)] if latencies else 0.0

col1, col2, col3, col4, col5, col6, col7 = st.columns(7)
col1.metric("Total Queries",     total_queries)
col2.metric("Total Intents",     total_intents)
col3.metric("Avg Confidence",    f"{avg_confidence:.3f}")
col4.metric("Avg Rating",        f"{avg_rating} ⭐" if avg_rating else "No ratings yet")
col5.metric("Wrong App Reports", flagged_wrong)
col6.metric("Rejected (OOS)",    rejected_count)
col7.metric("Latency p50/p95",   f"{p50:.0f} / {p95:.0f} ms" if latencies else "—")

st.divider()

# ================================================================
# SECTION 2 — CHARTS
# ================================================================
left, right = st.columns(2)

# ── Most Routed Agents ─────────────────────────────────────────
with left:
    st.subheader("Most Routed Agents")
    agent_counts = Counter(
        i["agent_name"] for i in all_intents if i["agent_name"]
    )
    top_agents = dict(sorted(agent_counts.items(), key=lambda x: x[1], reverse=True)[:15])
    if top_agents:
        st.bar_chart(top_agents)
    else:
        st.info("No data yet.")

# ── Tier Breakdown ─────────────────────────────────────────────
with right:
    st.subheader("Routing Tier Breakdown")
    tier_counts = Counter(i["routed_by"] for i in all_intents)
    tier_labels = {
        "semantic_router":    "Tier 1 — Semantic",
        "embedding":          "Tier 2 — Embedding",
        "llm":                "Tier 3 — LLM",
        "embedding_fallback": "Fallback",
        "rejected":           "Rejected (OOS)",
        "llm_abstained":      "LLM Abstained",
        "unknown":            "Unknown",
    }
    tier_display = {tier_labels.get(k, k): v for k, v in tier_counts.items()}
    if tier_display:
        st.bar_chart(tier_display)
    else:
        st.info("No data yet.")

left2, right2 = st.columns(2)

# ── Queries Per Day ────────────────────────────────────────────
with left2:
    st.subheader("Queries Per Day")
    date_counts = Counter(entry["timestamp"][:10] for entry in query_logs)
    date_sorted = dict(sorted(date_counts.items()))
    if date_sorted:
        st.line_chart(date_sorted)
    else:
        st.info("No data yet.")

# ── Rating Distribution ────────────────────────────────────────
with right2:
    st.subheader("Rating Distribution")
    if ratings:
        rating_counts  = Counter(ratings)
        rating_display = {f"{'⭐' * k}": rating_counts.get(k, 0) for k in range(1, 6)}
        st.bar_chart(rating_display)
    else:
        st.info("No ratings submitted yet.")

st.divider()

left3, right3 = st.columns(2)

# ── Role Distribution ──────────────────────────────────────────
with left3:
    st.subheader("Queries by Role")
    role_counts = Counter(entry["user_role"] for entry in query_logs)
    if role_counts:
        st.bar_chart(dict(role_counts))
    else:
        st.info("No data yet.")

# ── Avg Confidence by Tier ─────────────────────────────────────
with right3:
    st.subheader("Avg Confidence by Tier")
    tier_conf = defaultdict(list)
    for i in all_intents:
        tier_conf[tier_labels.get(i["routed_by"], i["routed_by"])].append(i["confidence"])
    avg_conf_by_tier = {k: round(sum(v) / len(v), 3) for k, v in tier_conf.items()}
    if avg_conf_by_tier:
        st.bar_chart(avg_conf_by_tier)
    else:
        st.info("No data yet.")

st.divider()

# ================================================================
# SECTION 3 — LATENCY ANALYSIS
# ================================================================
st.subheader("⏱️ Routing Latency")
st.caption(
    "End-to-end time for route_intents() across all queries. "
    "High p95 values suggest Tier 3 LLM calls are frequent — "
    "consider adding more Tier 1 utterances for common queries."
)

if latencies:
    lat_col1, lat_col2, lat_col3, lat_col4 = st.columns(4)
    lat_col1.metric("p50 (median)",  f"{p50:.0f} ms")
    lat_col2.metric("p95",           f"{p95:.0f} ms")
    lat_col3.metric("Min",           f"{latencies[0]:.0f} ms")
    lat_col4.metric("Max",           f"{latencies[-1]:.0f} ms")

    # Latency over time (per query, capped at 100 most recent)
    lat_over_time = {
        entry["timestamp"][:19].replace("T", " "): entry.get("latency_ms", 0.0)
        for entry in query_logs[-100:]
        if entry.get("latency_ms", 0.0) > 0
    }
    if lat_over_time:
        st.line_chart(lat_over_time)
else:
    st.info(
        "No latency data yet. Latency is captured from the next query onward "
        "(older log entries logged before this feature was added won't have it)."
    )

st.divider()

# ================================================================
# SECTION 4 — REJECTED / OUT-OF-SCOPE QUERIES
# ================================================================
st.subheader("🚫 Rejected Queries (Out-of-Scope)")
st.caption(
    "Queries where the router returned needs_clarification=True via 'rejected' or "
    "'llm_abstained'. Review these to decide if new agents or utterances are needed."
)

rejected = [
    i for i in all_intents
    if i["routed_by"] in ("rejected", "llm_abstained")
]

if rejected:
    rejected_sorted = sorted(rejected, key=lambda x: x["timestamp"], reverse=True)[:30]
    display_rej = [
        {
            "Timestamp":  i["timestamp"][:19].replace("T", " "),
            "Role":       i["user_role"],
            "Intent":     i["intent"][:80],
            "Via":        i["routed_by"],
            "Confidence": round(i["confidence"], 3),
        }
        for i in rejected_sorted
    ]
    st.dataframe(display_rej, use_container_width=True,
                 column_order=["Timestamp", "Role", "Intent", "Via", "Confidence"])
else:
    st.success("No rejected queries yet — all queries matched an agent. 🎉")

st.divider()

# ================================================================
# SECTION 5 — CORRECTLY ROUTED BUT UNSATISFIED  ⚠️
# ================================================================
st.subheader("⚠️ Correctly Routed but Low Satisfaction (Rating ≤ 2⭐)")
st.caption(
    "Sessions with NO wrong-app reports but a rating of 1 or 2 stars. "
    "This may indicate the app exists but doesn't solve the user's actual need, "
    "the routing description is misleading, or the app UX is poor."
)

correctly_routed_low_sat = []
for row in session_fb:
    sid       = row["session_id"]
    rating_val = row.get("rating", "")
    if not rating_val:
        continue
    try:
        rating_int = int(rating_val)
    except ValueError:
        continue
    if rating_int <= 2 and not session_had_wrong.get(sid, False):
        original = next((e for e in query_logs if e["session_id"] == sid), {})
        correctly_routed_low_sat.append({
            "Session ID":    sid,
            "Timestamp":     row["timestamp"][:19].replace("T", " "),
            "Query":         row["query"],
            "User Role":     original.get("user_role", "—"),
            "Rating":        "⭐" * rating_int,
            "Comment":       row.get("comment", "") or "—",
            "Routed Agents": ", ".join(
                i["routed_agent_name"]
                for i in original.get("intents", [])
                if i.get("routed_agent_name")
            ),
        })

if correctly_routed_low_sat:
    st.dataframe(
        correctly_routed_low_sat,
        use_container_width=True,
        column_order=["Timestamp", "Session ID", "User Role", "Rating",
                      "Routed Agents", "Query", "Comment"],
    )
else:
    st.success("No correctly-routed low-satisfaction sessions found. 🎉")

st.divider()

# ================================================================
# SECTION 6 — WRONG APP REPORTS
# ================================================================
st.subheader("❌ Wrong App Reports")
st.caption("Intents where the user clicked 'Wrong App'. These are your routing weak spots.")

wrong_reports = []
for row in intent_fb:
    if row["was_correct"] == "0":
        wrong_reports.append({
            "Session ID":  row["session_id"],
            "Timestamp":   row["timestamp"][:19].replace("T", " "),
            "Intent":      row["intent"],
            "Routed To":   row["routed_agent_id"],
            "Query":       row["query"],
        })

if wrong_reports:
    st.dataframe(wrong_reports, use_container_width=True,
                 column_order=["Timestamp", "Session ID", "Intent", "Routed To", "Query"])

    wrong_agent_counts = Counter(r["Routed To"] for r in wrong_reports)
    st.write("**Most Frequently Misrouted Agents:**")
    st.bar_chart(dict(wrong_agent_counts.most_common(10)))
else:
    st.success("No wrong-app reports yet. 🎉")

st.divider()

# ================================================================
# SECTION 7 — RECENT QUERIES TABLE
# ================================================================
st.subheader("Recent Queries (Last 20)")

recent = []
for entry in reversed(query_logs[-20:]):
    for intent in entry.get("intents", []):
        recent.append({
            "Session ID":  entry["session_id"][:8],
            "Timestamp":   entry["timestamp"][:19].replace("T", " "),
            "Role":        entry["user_role"],
            "Query":       entry["query"][:80] + ("..." if len(entry["query"]) > 80 else ""),
            "Intent":      intent["intent"][:60],
            "Routed To":   intent["routed_agent_name"] or "—",
            "Tier":        intent["routed_by"],
            "Confidence":  round(intent["confidence"], 3),
            "Latency ms":  entry.get("latency_ms", "—"),
        })

if recent:
    st.dataframe(
        recent,
        use_container_width=True,
        column_order=["Timestamp", "Session ID", "Role", "Query",
                      "Intent", "Routed To", "Tier", "Confidence", "Latency ms"],
    )

st.divider()

# ================================================================
# SECTION 8 — LOW CONFIDENCE INTENTS
# ================================================================
st.subheader("🔍 Low Confidence Intents (< 0.50)")
st.caption("Routed but with low confidence — candidates for more utterances or better keywords.")

low_conf = [
    i for i in all_intents
    if i["confidence"] < 0.50
    and not i["needs_clarification"]
    and i["routed_by"] not in ("rejected", "llm_abstained")
]
low_conf_sorted = sorted(low_conf, key=lambda x: x["confidence"])[:20]

if low_conf_sorted:
    display = [
        {
            "Timestamp":  i["timestamp"][:19].replace("T", " "),
            "Intent":     i["intent"][:60],
            "Routed To":  i["agent_name"],
            "Tier":       i["routed_by"],
            "Confidence": round(i["confidence"], 3),
            "Role":       i["user_role"],
        }
        for i in low_conf_sorted
    ]
    st.dataframe(display, use_container_width=True,
                 column_order=["Timestamp", "Intent", "Routed To", "Tier", "Confidence", "Role"])
else:
    st.success("All routed intents have confidence ≥ 0.50. 🎉")

# ================================================================
# REFRESH BUTTON
# ================================================================
st.divider()
if st.button("🔄 Refresh Dashboard"):
    st.rerun()

st.caption(
    f"Data sources: `query_logs.jsonl` ({len(query_logs)} queries) · "
    f"`feedback_log.csv` ({len(feedback_logs)} feedback entries) · "
    f"Last refreshed: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
)
