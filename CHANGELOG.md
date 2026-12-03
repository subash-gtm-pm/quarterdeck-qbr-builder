# Changelog

## 1.0.0 — 2026-12-02

- Synthetic Bramble book with six accounts across expanding, steady, and at-risk health.
- Deterministic ROI engine: adoption, seat utilization, team breadth, hours saved, value, ROI multiple, payback, quarter-over-quarter deltas, and peer percentiles.
- Template narrative with a number-grounding guard, plus optional OpenAI, Anthropic, and Ollama polish that falls back when it adds a number.
- Branded 9-slide PowerPoint and self-contained HTML deck. Themes `bramble` and `slate`, with a per-account accent.
- Mock Google Slides payload on every generate. Live create-presentation call when a bearer token is set.
- CLI `make demo`, FastAPI `POST /v1/qbr/generate`, and a Streamlit CSM portal.
- Pytest, ruff, GitHub Actions, Dockerfile, and docker-compose.
