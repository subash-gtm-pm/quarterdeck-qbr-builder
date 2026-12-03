# Runbook

Quarterdeck is stateless. A bad deck is fixed by generating again. There is no migration and no queue.

## Generate the book

```bash
make demo
```

Expect six directories under `out/demo/`, a `summary.json`, and `Layout issues: 0`. If the layout audit prints a shape name, the coordinates in `pptx_renderer.py` drifted. Do not ship that deck.

## Generate one account after an assumption change

```bash
python3 -m quarterdeck generate \
  --account cinder-retail \
  --quarter 2026Q3 \
  --hourly-rate 75 \
  --minutes-workflow 12 \
  --out out/cinder-75
```

Hours will fall because the minutes changed. ARR will not. Open `deck.html` and confirm the assumptions line matches the flags.

## API

```bash
make api
curl -s http://127.0.0.1:8841/health
```

`POST /v1/qbr/generate` returns a job id and download paths. Files live in `out/jobs/<id>/`. Delete the directory to drop the job. The in-memory map is lost on process restart; the files remain and the download route still finds them.

A 404 means the account or job does not exist. A 422 means the body failed validation (hourly rate outside 0 to 1000, unknown theme) or the quarter is not in the calendar.

## Portal

```bash
make portal
```

Open `http://127.0.0.1:8842`. The banner says the book is synthetic. Move the hourly-rate slider and confirm ROI changes before you click Build. The download buttons appear after the build. The preview is the HTML deck.

## Slide PNGs

If `soffice` and `pdftoppm` are installed, `make demo` writes `out/demo/<account>/png/slide-1.png` through `slide-9.png`. Conversion is much slower than the deck itself. A missing binary skips PNG export and still runs the geometry audit.

Headless LibreOffice:

```bash
sudo apt-get install -y libreoffice-impress poppler-utils
```

## Turn on a live connector

1. Put a base URL and token in `.env`. Leave the others blank to keep those sources on fixtures.
2. Confirm the JSON matches the native models, or set `CRM_PROVIDER=salesforce` or `hubspot`.
3. Generate one account that exists in that system.
4. Read `ledger.json` and check `source` on the raw records. It stays `usage_api`, `crm`, or `support_api`.

If the URL is set and the service is down, generation raises an HTTP error. Unset the URL to return to fixtures.

## Narrative polish

```bash
QUARTERDECK_NARRATIVE_POLISH=openai OPENAI_API_KEY=... \
  python3 -m quarterdeck generate --account vesper-freight --polish openai --out out/polished
```

Read the command output's narrative mode if you surface it from the API. `polished` means the guard accepted the rewrite. `rejected_ungrounded` means the template was kept. `template_no_credentials` means the key was empty.

## Google Slides

Every generate writes `slides.json`. To also create a presentation:

```bash
export GOOGLE_SLIDES_ACCESS_TOKEN=...   # presentations scope
python3 -m quarterdeck generate --account vesper-freight --out out/slides-live
```

The live call POSTs `https://slides.googleapis.com/v1/presentations` with the deck title. It returns a presentation id. Filling the title and body placeholders requires the object ids from that response, then a `batchUpdate` using the `requests` array in `slides.json`. The mock file is what you review before that second call. A failure of the live call does not delete the PPTX.

## Rollback

Remove `out/`. Nothing else changed. The fixtures are the source of truth for the demo.

## Health of the process

`GET /health` returns `status: ok` and `synthetic_fixtures: true`. It does not ping live connectors. Check those with a single generate.
