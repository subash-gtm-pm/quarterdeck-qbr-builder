"""Command line for the synthetic book and one-account builds."""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from quarterdeck import __version__
from quarterdeck.config import Settings
from quarterdeck.connectors.bundle import load_bundle
from quarterdeck.models import ValueAssumptions
from quarterdeck.service import default_assumptions, generate_deck, write_demo_summary


def _settings() -> Settings:
    return Settings()


def _print_accounts(settings: Settings) -> int:
    bundle = load_bundle(settings)
    print("Synthetic Bramble book")
    print(bundle.book.disclaimer)
    for account in bundle.crm.list_accounts():
        print(f"{account.account_id:<24} {account.name:<26} {account.segment:<12} {account.csm_name}")
    return 0


def _assumptions(settings: Settings, args: argparse.Namespace) -> ValueAssumptions:
    base = default_assumptions(settings)
    return ValueAssumptions(
        hourly_rate_usd=args.hourly_rate if args.hourly_rate is not None else base.hourly_rate_usd,
        minutes_saved_per_workflow=(
            args.minutes_workflow if args.minutes_workflow is not None else base.minutes_saved_per_workflow
        ),
        minutes_saved_per_deflected_ticket=(
            args.minutes_ticket if args.minutes_ticket is not None else base.minutes_saved_per_deflected_ticket
        ),
    )


def _generate_one(settings: Settings, args: argparse.Namespace) -> int:
    assumptions = _assumptions(settings, args)
    result = generate_deck(
        args.account,
        args.quarter or settings.quarterdeck_default_quarter,
        settings,
        assumptions,
        theme_id=args.theme,
        polish=args.polish,
        out_dir=Path(args.out) if args.out else None,
        render_pngs=args.png,
    )
    summary = result.summary
    print(f"{summary.account_name}  {summary.health}  ROI {summary.roi_multiple:.2f}x")
    print(f"Deck: {result.pptx_path}")
    print(f"HTML: {result.html_path}")
    print(f"Ledger: {result.ledger_path}")
    print(f"Slides payload ({result.slides_mode}): {result.slides_path}")
    print(f"Generated in {result.generation_ms:.0f} ms")
    if result.layout_issues:
        print("Layout issues:")
        for issue in result.layout_issues:
            print(f"  {issue}")
        return 1
    return 0


def run_demo(settings: Settings, out_dir: Path, polish: str = "off") -> int:
    bundle = load_bundle(settings)
    assumptions = default_assumptions(settings)
    quarter = settings.quarterdeck_default_quarter
    info = bundle.quarter(quarter)
    print(f"Quarterdeck {__version__}")
    print("Synthetic Bramble book. Fictional accounts, not real customers.")
    print(f"Quarter {info.label}  ·  prepared {info.prepared_on.isoformat()}")
    print(
        "Assumptions: "
        f"{format_metric_hours(assumptions.hourly_rate_usd)} per hour, "
        f"{assumptions.minutes_saved_per_workflow:.0f} min per workflow, "
        f"{assumptions.minutes_saved_per_deflected_ticket:.0f} min per deflected ticket."
    )
    print(f"Connectors: usage={bundle.usage_mode}  crm={bundle.crm_mode}  support={bundle.support_mode}")
    print()
    header = (
        f"{'Account':<26} {'Health':<12} {'ARR':>12} {'Value':>12} "
        f"{'ROI':>8} {'Payback':>8} {'Adopt.':>8} {'SLA':>8} {'ms':>8}"
    )
    print(header)
    print("-" * len(header))
    results = []
    issues = 0
    started = time.perf_counter()
    for account in bundle.crm.list_accounts():
        result = generate_deck(
            account.account_id,
            quarter,
            settings,
            assumptions,
            out_dir=out_dir / account.account_id,
            polish=polish,
            render_pngs=True,
        )
        results.append(result)
        issues += len(result.layout_issues)
        summary = result.summary
        print(
            f"{summary.account_name:<26} {summary.health:<12} "
            f"{_usd(summary.arr_usd):>12} {_usd(summary.value_delivered_usd):>12} "
            f"{summary.roi_multiple:>7.2f}x {summary.payback_months:>6.1f} mo "
            f"{summary.adoption_rate * 100:>7.1f}% {summary.sla_attainment * 100:>7.1f}% "
            f"{result.generation_ms:>7.0f}"
        )
        for issue in result.layout_issues:
            print(f"  layout: {issue}")
    total_ms = (time.perf_counter() - started) * 1000
    write_demo_summary(results, out_dir / "summary.json", total_ms)
    print()
    print(f"Accounts: {len(results)}")
    print(f"Decks: {len(results)}")
    print(f"Layout issues: {issues}")
    print(f"Total: {total_ms / 1000:.2f}s")
    print(f"Mean per deck: {total_ms / len(results):.0f} ms")
    print(f"Output: {out_dir}")
    pngs = sum(len(item.png_paths) for item in results)
    if pngs:
        print(f"Slide PNGs: {pngs}")
    else:
        print("Slide PNGs: skipped (LibreOffice or pdftoppm is not installed). Layout audit still ran.")
    return 1 if issues else 0


def format_metric_hours(value: float) -> str:
    return f"${value:,.0f}"


def _usd(value: float) -> str:
    sign = "-" if value < 0 else ""
    return f"{sign}${abs(value):,.0f}"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="quarterdeck", description="Build a quarterly business review.")
    parser.add_argument("--version", action="version", version=f"quarterdeck {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    demo = sub.add_parser("demo", help="Build QBR decks for the synthetic book.")
    demo.add_argument("--out", default="out/demo")
    demo.add_argument("--polish", default="off")

    generate = sub.add_parser("generate", help="Build one account deck.")
    generate.add_argument("--account", required=True)
    generate.add_argument("--quarter", default=None)
    generate.add_argument("--theme", default="bramble")
    generate.add_argument("--polish", default="off")
    generate.add_argument("--out", default=None)
    generate.add_argument("--hourly-rate", type=float, default=None)
    generate.add_argument("--minutes-workflow", type=float, default=None)
    generate.add_argument("--minutes-ticket", type=float, default=None)
    generate.add_argument("--png", action="store_true")

    sub.add_parser("accounts", help="List the synthetic book.")

    serve = sub.add_parser("serve", help="Run the HTTP API.")
    serve.add_argument("--host", default=None)
    serve.add_argument("--port", type=int, default=None)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    settings = _settings()
    if args.command == "accounts":
        return _print_accounts(settings)
    if args.command == "demo":
        return run_demo(settings, Path(args.out), polish=args.polish)
    if args.command == "generate":
        return _generate_one(settings, args)
    if args.command == "serve":
        import uvicorn

        host = args.host or settings.quarterdeck_api_host
        port = args.port or settings.quarterdeck_api_port
        uvicorn.run("quarterdeck.api.app:app", host=host, port=port)
        return 0
    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
