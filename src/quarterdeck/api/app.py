"""FastAPI surface. The demo book is synthetic even when this process is public."""

from __future__ import annotations

import inspect
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, Field

from quarterdeck import __version__
from quarterdeck.config import Settings
from quarterdeck.connectors.bundle import load_bundle
from quarterdeck.errors import DataQualityError, QuarterdeckError, UnknownAccountError, UnknownQuarterError
from quarterdeck.models import ValueAssumptions
from quarterdeck.roi.engine import build_qbr
from quarterdeck.service import DeckSummary, generate_deck, summarize

settings = Settings()
JOBS: dict[str, Path] = {}


class GenerateRequest(BaseModel):
    account_id: str
    quarter: str = "2026Q3"
    hourly_rate_usd: float = Field(default=92, gt=0, le=1000)
    minutes_saved_per_workflow: float = Field(default=18, ge=0, le=240)
    minutes_saved_per_deflected_ticket: float = Field(default=22, ge=0, le=240)
    theme_id: str = "bramble"
    polish: str = "off"


class GenerateResponse(BaseModel):
    job_id: str
    synthetic: bool = True
    generation_ms: float
    narrative_mode: str
    slides_mode: str
    layout_issues: list[str]
    slide_count: int
    summary: DeckSummary
    downloads: dict[str, str]


def _http_error(exc: QuarterdeckError) -> HTTPException:
    status = 404 if isinstance(exc, (UnknownAccountError, UnknownQuarterError)) else 422
    return HTTPException(status_code=status, detail=str(exc))


def _app_kwargs() -> dict:
    """Disable FastAPI's built-in OpenTelemetry when this release exposes it."""
    if "telemetry" not in inspect.signature(FastAPI).parameters:
        return {}
    return {
        "telemetry": {
            "tracing": False,
            "metrics": False,
            "logs": False,
            "operation_spans": False,
        }
    }


def create_app() -> FastAPI:
    app = FastAPI(
        title="Quarterdeck",
        version=__version__,
        description="Build a quarterly business review from a metric ledger. The bundled book is synthetic.",
        **_app_kwargs(),
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health")
    def health() -> dict:
        return {
            "status": "ok",
            "product": "quarterdeck",
            "version": __version__,
            "synthetic_fixtures": True,
        }

    @app.get("/v1/accounts")
    def accounts() -> dict:
        bundle = load_bundle(settings)
        return {
            "synthetic": True,
            "disclaimer": bundle.book.disclaimer,
            "accounts": [account.model_dump(mode="json") for account in bundle.crm.list_accounts()],
        }

    @app.get("/v1/accounts/{account_id}/preview")
    def preview(
        account_id: str,
        quarter: str = Query(default="2026Q3"),
        hourly_rate_usd: float = Query(default=92, gt=0, le=1000),
        minutes_saved_per_workflow: float = Query(default=18, ge=0, le=240),
        minutes_saved_per_deflected_ticket: float = Query(default=22, ge=0, le=240),
    ) -> dict:
        assumptions = ValueAssumptions(
            hourly_rate_usd=hourly_rate_usd,
            minutes_saved_per_workflow=minutes_saved_per_workflow,
            minutes_saved_per_deflected_ticket=minutes_saved_per_deflected_ticket,
        )
        try:
            package = build_qbr(account_id, quarter, assumptions, load_bundle(settings))
        except QuarterdeckError as exc:
            raise _http_error(exc) from exc
        summary = summarize(package)
        return {"synthetic": True, "summary": summary.model_dump()}

    @app.post("/v1/qbr/generate", response_model=GenerateResponse)
    def generate(body: GenerateRequest) -> GenerateResponse:
        assumptions = ValueAssumptions(
            hourly_rate_usd=body.hourly_rate_usd,
            minutes_saved_per_workflow=body.minutes_saved_per_workflow,
            minutes_saved_per_deflected_ticket=body.minutes_saved_per_deflected_ticket,
        )
        try:
            result = generate_deck(
                body.account_id,
                body.quarter,
                settings,
                assumptions,
                theme_id=body.theme_id,
                polish=body.polish,
            )
        except KeyError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except (QuarterdeckError, DataQualityError) as exc:
            raise _http_error(exc) from exc
        JOBS[result.job_id] = Path(result.output_dir)
        return GenerateResponse(
            job_id=result.job_id,
            generation_ms=result.generation_ms,
            narrative_mode=result.summary.narrative_mode,
            slides_mode=result.slides_mode,
            layout_issues=result.layout_issues,
            slide_count=result.slide_count,
            summary=result.summary,
            downloads={
                "pptx": f"/v1/qbr/{result.job_id}/download?format=pptx",
                "html": f"/v1/qbr/{result.job_id}/download?format=html",
                "ledger": f"/v1/qbr/{result.job_id}/download?format=ledger",
                "slides": f"/v1/qbr/{result.job_id}/download?format=slides",
            },
        )

    @app.get("/v1/qbr/{job_id}/download")
    def download(job_id: str, format: str = Query(default="pptx")) -> Response:
        folder = JOBS.get(job_id)
        if folder is None:
            candidate = settings.output_dir() / "jobs" / job_id
            if candidate.is_dir():
                folder = candidate
            else:
                raise HTTPException(status_code=404, detail="Unknown job.")
        files = {
            "pptx": (
                folder / "deck.pptx",
                "application/vnd.openxmlformats-officedocument.presentationml.presentation",
                f"qbr-{job_id}.pptx",
            ),
            "html": (folder / "deck.html", "text/html; charset=utf-8", f"qbr-{job_id}.html"),
            "ledger": (folder / "ledger.json", "application/json", f"qbr-{job_id}-ledger.json"),
            "slides": (folder / "slides.json", "application/json", f"qbr-{job_id}-slides.json"),
        }
        if format not in files:
            raise HTTPException(status_code=422, detail="format must be pptx, html, ledger, or slides.")
        path, media, filename = files[format]
        if not path.is_file():
            raise HTTPException(status_code=404, detail="File is missing.")
        return FileResponse(path, media_type=media, filename=filename)

    return app


app = create_app()
