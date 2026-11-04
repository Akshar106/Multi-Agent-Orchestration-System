# One.IU App Finder

Users describe what they need in plain English; the router sends them to the right One.IU application.

## v2 router (`oneiu_router/`)

```
message ─► input checks ─► cache ─► hybrid retrieval (role-filtered) ─► fast path?
        ─► one LLM decision (JSON schema, candidates only) ─► guardrails ─► answer
```

- **Catalog as data** — one card per app in `catalog/apps/<id>.yaml`: what it handles, what it is
  *not* for (and which app to use instead), who may use it, IU shorthand, example phrasings.
  **Adding an app = adding a card.** The loader validates every card at startup.
- **Hybrid retrieval** — best-match embeddings + BM25 + alias matching, fused by rank; every clause of
  a multi-task message adds its own candidates. Apps a role may not use are never candidates.
- **One LLM call** (IU ReaLLM) splits the message into tasks and picks an app per task from the
  candidates, or decides it is vague / has no app / is off-topic. App ids are constrained by the
  JSON schema and checked again in code.
- **Reliability** — overall LLM deadline, retries, circuit breaker. If the LLM is unavailable the user
  gets the closest apps as suggestions, never a confident guess.

### Run

```bash
pip install -r requirements.txt
uvicorn oneiu_router.api:app --host 127.0.0.1 --port 8765          # API, docs at /docs
cd web && npm install && npm run dev                                 # web app on http://localhost:3001
```

LLM settings come from `.env` (`REALLM_URL`, `REALLM_API_KEY`, `REALLM_MODEL_NAME`); every other
setting is in `oneiu_router/config.py` and can be overridden with `ONEIU_*` environment variables.

### Deploy with Docker

```bash
docker compose up --build -d          # web app on http://<server>:3001 (WEB_PORT to change)
docker compose logs -f api            # router logs
```

- **Two images.** `Dockerfile` builds the router API: Python 3.10, CPU-only PyTorch, the embedding
  model and catalog embeddings baked in, so it never calls huggingface.co at runtime.
  `web/Dockerfile` builds the Next.js standalone server.
- **Only the web app is published;** the API is reachable only on the Compose network, through the
  web app's proxy.
- **Secrets stay out of images.** The ReaLLM settings are read from `.env` at runtime; the API's build
  context is an allowlist (`.dockerignore`), so `.env`, logs and virtualenvs are never copied in.
- **Hardened containers:** non-root users, read-only filesystems, all Linux capabilities dropped,
  health checks; the web app starts once the API reports ready.
- **Data:** requests and feedback live in SQLite on the `oneiu-data` volume.
- **Scaling:** one Uvicorn worker per API container, because the LLM concurrency cap
  (`ONEIU_LLM_MAX_PARALLEL`, default 4 = the ReaLLM key's limit) is per process. Running more than
  one API container needs Postgres for storage and a shared limiter (e.g. Redis) — not built yet.
- **Changes to the catalog** (`catalog/apps/*.yaml`) require rebuilding the API image.

### Monitoring

```bash
# set GRAFANA_ADMIN_PASSWORD in .env first
docker compose --profile monitoring up --build -d
# Grafana: http://127.0.0.1:3003 (dashboard "One.IU Router")   Prometheus: http://127.0.0.1:9090
```

- **Metrics:** the API serves Prometheus metrics at `/metrics`. The endpoint is internal only; the
  web proxy never forwards it.

  | Metric | What it tells you |
  |---|---|
  | `oneiu_route_requests_total{status, decided_by, role}` | what users got, and whether the LLM, fast path, cache, fallback or input checks decided it |
  | `oneiu_route_latency_seconds` | end-to-end routing time |
  | `oneiu_llm_calls_total{outcome}` | `ok`, `rate_limited`, `timeout`, `unreachable`, `busy`, `breaker_open`, `http_error`, … |
  | `oneiu_llm_latency_seconds`, `oneiu_llm_invalid_output_total` | LLM speed; answers that couldn't be used |
  | `oneiu_llm_breaker_open` | 1 while the circuit breaker is blocking LLM calls |
  | `oneiu_feedback_total{helpful}` | answers to "Was this the right app?" |
  | `oneiu_http_requests_total`, `oneiu_http_latency_seconds` | per route template and status code |

- **Dashboard:** Grafana loads `deploy/grafana/dashboards/oneiu-router.json` at startup. It shows
  status tiles (API, breaker, fallback share, p95 time, right-app rate) and trends.
- **Alerts** (`deploy/prometheus/alerts.yml`, checked by `promtool` in CI): API down, breaker open,
  LLM failures over 20%, fallback over 25%, p95 over 8 s, 5xx errors, wrong-app feedback over 30%.
  They appear in Prometheus and Grafana. To get emails or chat messages, add an Alertmanager with a
  receiver, or use Grafana alerting with a contact point.
- **Logs:** one JSON object per line (`docker compose logs api`): request id, role, status,
  `decided_by`, latency, timings, chosen apps. **Query text is never logged**; it lives only in
  the request store. Set `ONEIU_LOG_FORMAT=text` for plain lines locally.

## Web app (`web/`)

Next.js 16 (React 19, TypeScript, Tailwind CSS 4). The browser only talks to the web app; its
server-side proxy (`app/api/v1/[...path]/route.ts`) forwards `route`, `feedback` and `apps` to the
router API at `ONEIU_API_URL` (default `http://127.0.0.1:8765`). That keeps the API private and is
where IU SSO identity will be attached later.

- Ask in plain English, several tasks at once; pick a role (remembered on the device — queries are not)
- Per task: the app, why, an "Open" button, close alternatives, and "Was this the right app?" feedback
- Clarifying questions, closest-match suggestions when the LLM is busy, and clear no-app / off-topic answers
- Browse and filter every app by category
- Accessible (labelled controls, keyboard support, focus moves to the answer), mobile-first, dark mode

```bash
cd web
npm run dev        # development, http://localhost:3001
npm run build      # production build (also type-checks); output: standalone server
npm run typecheck
```

`app_v2.py` is the earlier Streamlit client for the same API, kept for quick internal testing.

### Test and evaluate

```bash
pytest tests                                   # unit tests, fake LLM, no network
python evals/dataset.py                        # validate the golden test set
python evals/run_eval.py --pipeline v2         # accuracy on 409 labelled queries
python evals/run_eval.py --compare A.json B.json
```

Run the eval before merging any change to cards, prompts, models or settings.

## v1 router

`app.py` (Streamlit) with `router.py` / `orchestrator.py` — the original three-tier router, kept for
comparison: `python evals/run_eval.py --pipeline current`.

<img width="1536" height="935" alt="image" src="https://github.com/user-attachments/assets/dee42b94-0f52-4260-94ea-f49964c0af74" />
