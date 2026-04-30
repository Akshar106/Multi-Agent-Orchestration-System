import time
import streamlit as st
from agent_registry_loader import load_agents
from router import AgentRouter
from orchestrator import IntentOrchestrator, sanitize_query, assess_query_quality, init_quality_gate
from logger import (
    generate_session_id,
    log_query,
    log_intent_feedback,
    log_session_feedback,
)

# -----------------------------
# PAGE CONFIG
# -----------------------------
st.set_page_config(
    page_title="IU Application Router",
    page_icon="🔁",
    layout="centered",
)

st.title("One IU Applications Router")
st.write("Ask a question and I'll route you to the correct IU application.")

with st.sidebar:
    if st.button("🔄 Restart System", help="Clears the cached router and reloads all agents"):
        st.cache_resource.clear()
        st.rerun()

# -----------------------------
# LOAD SYSTEM (Cached)
# -----------------------------
@st.cache_resource
def initialize_system():
    agents       = load_agents("agent_registry.json")
    router       = AgentRouter(agents)
    orchestrator = IntentOrchestrator(router)
    # Wire agent knowledge into the quality gate so the LLM and embedding
    # pre-filter both know what agents actually exist.
    init_quality_gate(agents)
    # Warm up: run a silent dummy query so the Tier 1 index and embedding
    # model are fully initialised before the first real user request.
    try:
        router.route("check my grades", user_role="student")
    except Exception:
        pass
    return orchestrator

orchestrator = initialize_system()

# -----------------------------
# SESSION STATE
# -----------------------------
if "session_id" not in st.session_state:
    st.session_state.session_id = generate_session_id()

if "history" not in st.session_state:
    st.session_state.history = []

if "current_query" not in st.session_state:
    st.session_state.current_query = None

if "current_results" not in st.session_state:
    st.session_state.current_results = None

if "current_intents" not in st.session_state:
    st.session_state.current_intents = []

if "intent_feedback_given" not in st.session_state:
    st.session_state.intent_feedback_given = {}

if "session_feedback_submitted" not in st.session_state:
    st.session_state.session_feedback_submitted = False

if "current_latency" not in st.session_state:
    st.session_state.current_latency = None

# -----------------------------
# USER ROLE
# -----------------------------
user_role = st.selectbox(
    "I am a...",
    options=["student", "faculty", "staff"],
    index=0,
)

# -----------------------------
# USER INPUT
# -----------------------------
query_input = st.text_input("What would you like to do?")

if st.button("Route Query") and query_input:

    # ── 1. Sanitize at the UI boundary ────────────────────────────────────
    try:
        query = sanitize_query(query_input)
    except ValueError as e:
        st.error(f"Input error: {e}")
        st.stop()

    if not query:
        st.warning("Please enter a valid query.")
        st.stop()

    # ── 2. Quality gate — catch garbage before touching the router ─────────
    _t_quality_start = time.perf_counter()
    quality = assess_query_quality(query)
    _t_quality_ms = round((time.perf_counter() - _t_quality_start) * 1000, 1)

    if quality["quality"] == "gibberish":
        st.error(
            f"**Unreadable input** — {quality['message']}  \n"
            "Examples of valid queries:  \n"
            "- *'I want to submit my assignment'*  \n"
            "- *'How do I pay my tuition bill?'*"
        )
        st.stop()

    if quality["quality"] == "oos":
        st.error(
            f"**Out of scope** — {quality['message']}  \n"
            "One.IU only handles Indiana University services. "
            "For general help, contact the [UITS Support Center](https://uits.iu.edu/get-help/index.html)."
        )
        st.stop()

    if quality["quality"] == "no_app":
        msg = quality.get("message") or "This is an IU-related request but there is no digital application for it."
        st.warning(
            f"**No digital app available** — {msg}  \n\n"
            "For this type of request, please contact the relevant IU office directly or reach out to the "
            "[UITS Support Center](https://uits.iu.edu/get-help/index.html) who can point you to the right place."
        )
        st.stop()

    if quality["quality"] == "vague":
        clarifying = quality.get("clarifying_question")
        if clarifying:
            st.warning(f"**Query needs more detail**  \n\n💬 {clarifying}")
        else:
            st.warning(
                f"**Vague query** — {quality['message']}  \n\n"
                "**Not sure where to start?** Here are common tasks:  \n"
                "- Register for classes → *Student Center*  \n"
                "- Pay tuition → *Bursar Bill*  \n"
                "- Submit homework → *Canvas*  \n"
                "- Check email → *Exchange Online*  \n"
                "- Set up Duo / two-step login → *Duo Push*"
            )
        st.stop()

    # ── 3. Split Intents ───────────────────────────────────────────────────
    with st.spinner("Splitting intents..."):
        _t_split_start = time.perf_counter()
        intents = orchestrator.split_intents(query)
        _t_split_ms = round((time.perf_counter() - _t_split_start) * 1000, 1)

    # ── 4. Route Intents (with latency measurement) ────────────────────────
    with st.spinner("Routing intents..."):
        t0         = time.perf_counter()
        results    = orchestrator.route_intents(intents, user_role=user_role)
        latency_ms = round((time.perf_counter() - t0) * 1000, 1)

    _total_ms = round(_t_quality_ms + _t_split_ms + latency_ms, 1)

    # ── 5. Log to file ─────────────────────────────────────────────────────
    log_query(st.session_state.session_id, query, user_role, results,
              latency_ms=_total_ms, latency_breakdown={
                  "quality_gate_ms": _t_quality_ms,
                  "intent_split_ms": _t_split_ms,
                  "routing_ms":      latency_ms,
              })

    # ── 6. Persist in session state so UI survives Streamlit reruns ────────
    st.session_state.current_query   = query
    st.session_state.current_intents = intents
    st.session_state.current_results = results
    st.session_state.current_latency = {
        "quality_gate_ms": _t_quality_ms,
        "intent_split_ms": _t_split_ms,
        "routing_ms":      latency_ms,
        "total_ms":        _total_ms,
    }
    st.session_state.intent_feedback_given      = {}
    st.session_state.session_feedback_submitted = False

    st.session_state.history.append({
        "query": query,
        "results": [
            {
                "intent":     r["intent"],
                "agent_name": r["agent"].name if r["agent"] else "—",
                "agent_id":   r["agent"].id   if r["agent"] else None,
                "confidence": r["confidence"],
                "routed_by":  r.get("routed_by", ""),
            }
            for r in results
        ],
    })

# ================================================================
# RESULTS  (persists across reruns via session_state)
# ================================================================
if st.session_state.current_results:
    results   = st.session_state.current_results
    sid       = st.session_state.session_id
    cur_query = st.session_state.current_query

    # ── Detected Intents ──────────────────────────────────────────────
    st.divider()
    st.subheader("Detected Intents")
    for i, intent in enumerate(st.session_state.current_intents, 1):
        st.write(f"{i}. {intent}")

    # ── Routing Results ───────────────────────────────────────────────
    st.divider()
    st.subheader("Routing Results")

    for i, item in enumerate(results):
        agent               = item["agent"]
        confidence          = item["confidence"]
        needs_clarification = item["needs_clarification"]
        routed_by           = item.get("routed_by", "")
        candidates          = item.get("candidates", [])

        st.write(f"**Intent {i+1}:** {item['intent']}")

        # ── Case A: Hard out-of-scope rejection ───────────────────────
        if routed_by == "rejected":
            st.error(
                "**Out of context** — this query doesn't relate to any One.IU service.  \n"
                "Please rephrase your question around a specific IU task, or contact the "
                "[UITS Support Center](https://uits.iu.edu/get-help/index.html) for general help."
            )

        # ── Case B: LLM abstained — ambiguous with suggestions ────────
        elif routed_by == "llm_abstained" and candidates:
            st.warning(
                "**Ambiguous query** — we found possible matches but aren't confident. "
                "Did you mean one of these?"
            )
            for c in candidates:
                st.link_button(f"→ {c['name']}", c["url"])

        # ── Case C: LLM abstained — no useful candidates ──────────────
        elif routed_by == "llm_abstained":
            st.warning(
                "**Unclear request** — we couldn't identify a matching One.IU application.  \n"
                "Please rephrase with more specific details about what you need to do."
            )

        # ── Case D: Needs clarification — show candidate options ──────
        elif needs_clarification and candidates:
            st.warning(
                f"**Low confidence** ({confidence:.2f}) — the query matches multiple applications. "
                "Did you mean one of these?"
            )
            for c in candidates:
                st.link_button(f"→ {c['name']}", c["url"])

        # ── Case E: Needs clarification — no candidates ───────────────
        elif needs_clarification:
            st.warning(
                f"**Could not find a strong match** (confidence: {confidence:.2f}).  \n"
                "Please try rephrasing your query with more detail, or contact the "
                "[UITS Support Center](https://uits.iu.edu/get-help/index.html)."
            )

        # ── Case F: Confident routing ─────────────────────────────────
        else:
            st.write(f"Routed To: **{agent.name}**")
            st.caption(f"Confidence: {confidence:.2f} | Matched by: {routed_by}")
            st.link_button(f"Open {agent.name}", agent.url)

            # Per-intent feedback
            fb_state = st.session_state.intent_feedback_given.get(i)

            if fb_state is None:
                col1, col2 = st.columns([1, 1])
                with col1:
                    if st.button("✅ Correct", key=f"correct_{sid}_{i}"):
                        log_intent_feedback(
                            session_id      = sid,
                            query           = cur_query,
                            intent          = item["intent"],
                            routed_agent_id = agent.id,
                            was_correct     = 1,
                        )
                        st.session_state.intent_feedback_given[i] = "correct"
                        st.rerun()
                with col2:
                    if st.button("❌ Wrong App", key=f"wrong_{sid}_{i}"):
                        log_intent_feedback(
                            session_id      = sid,
                            query           = cur_query,
                            intent          = item["intent"],
                            routed_agent_id = agent.id,
                            was_correct     = 0,
                        )
                        st.session_state.intent_feedback_given[i] = "wrong"
                        st.rerun()
            elif fb_state == "correct":
                st.success("Thanks! Marked as correct ✅")
            elif fb_state == "wrong":
                st.error("Thanks! Logged for review ❌")

        st.write("---")


    # ── Latency Breakdown ─────────────────────────────────────────────
    st.divider()
    if st.session_state.current_latency:
        lat = st.session_state.current_latency
        st.subheader("Pipeline Latency")
        col_q, col_s, col_r, col_t = st.columns(4)
        col_q.metric("Quality Gate",   f"{lat['quality_gate_ms']} ms")
        col_s.metric("Intent Splitting", f"{lat['intent_split_ms']} ms")
        col_r.metric("Routing",        f"{lat['routing_ms']} ms")
        col_t.metric("Total",          f"{lat['total_ms']} ms")

    # ================================================================
    # OVERALL SESSION FEEDBACK
    # ================================================================
    st.divider()
    st.subheader("Overall Satisfaction")

    if st.session_state.session_feedback_submitted:
        st.success("Thank you for your feedback! ⭐")
    else:
        with st.form(key=f"session_feedback_{sid}_{cur_query[:20]}"):
            st.write("How satisfied are you with these routing results?")

            rating = st.radio(
                "Your rating:",
                options=[1, 2, 3, 4, 5],
                format_func=lambda x: "⭐" * x,
                horizontal=True,
                index=4,
            )

            comment = st.text_input(
                "Any comments? (optional)",
                placeholder="e.g. The app was correct but it didn't solve my issue",
            )

            submitted = st.form_submit_button("Submit Feedback")

            if submitted:
                log_session_feedback(
                    session_id = sid,
                    query      = cur_query,
                    rating     = rating,
                    comment    = comment,
                )
                st.session_state.session_feedback_submitted = True
                st.rerun()

# ================================================================
# SIDEBAR HISTORY
# ================================================================
if st.session_state.history:
    with st.sidebar:
        st.caption(f"Session ID: `{st.session_state.session_id}`")
        st.subheader("Recent Queries")
        for entry in reversed(st.session_state.history[-10:]):
            q     = entry["query"]
            label = q[:50] + "..." if len(q) > 50 else q
            with st.expander(label, expanded=False):
                for r in entry["results"]:
                    tier_label  = r.get("routed_by", "")
                    agent_label = r["agent_name"] if r["agent_name"] else "No match"
                    st.write(
                        f"- {r['intent']} → **{agent_label}** "
                        f"({r['confidence']:.2f}, {tier_label})"
                    )
