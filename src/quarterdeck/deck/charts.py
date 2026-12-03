"""Matplotlib charts at a fixed size so the slide slot does not stretch them."""

from __future__ import annotations

from dataclasses import dataclass

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.axes import Axes  # noqa: E402

from quarterdeck.deck.content import history, percentile_items
from quarterdeck.deck.theme import Theme
from quarterdeck.models import QbrPackage

DPI = 200
ADOPTION_SIZE = (8.0, 4.2)
BENCHMARK_SIZE = (12.3, 4.8)


@dataclass(frozen=True)
class ChartImage:
    png: bytes
    annotations: tuple[str, ...]
    width_in: float
    height_in: float


@dataclass(frozen=True)
class ChartSet:
    adoption: ChartImage
    value: ChartImage
    support: ChartImage
    benchmark: ChartImage


def _hex(value: str) -> str:
    return value if value.startswith("#") else f"#{value}"


def _style(ax: Axes, theme: Theme) -> None:
    ink = _hex(theme.ink)
    paper = _hex(theme.paper)
    ax.set_facecolor(paper)
    ax.tick_params(colors=ink, labelsize=11, length=0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(_hex(theme.line))
    ax.spines["bottom"].set_color(_hex(theme.line))
    ax.yaxis.grid(True, color=_hex(theme.line), linewidth=0.8, zorder=0)
    ax.set_axisbelow(True)
    for label in ax.get_xticklabels() + ax.get_yticklabels():
        label.set_fontname("DejaVu Sans")
        label.set_color(ink)


def _save(fig: plt.Figure, width: float, height: float) -> bytes:
    from io import BytesIO

    buffer = BytesIO()
    fig.savefig(buffer, format="png", dpi=DPI)
    plt.close(fig)
    return buffer.getvalue()


def _figure(width: float, height: float, theme: Theme) -> plt.Figure:
    fig = plt.figure(figsize=(width, height), dpi=DPI, facecolor=_hex(theme.paper))
    return fig


def render_rate_bars(
    labels: list[str],
    series: list[tuple[str, list[float], str]],
    theme: Theme,
    size: tuple[float, float] = ADOPTION_SIZE,
) -> ChartImage:
    fig = _figure(*size, theme)
    ax = fig.add_subplot(111)
    count = len(labels)
    group = range(count)
    width = 0.24
    for index, (name, values, color) in enumerate(series):
        offset = (index - (len(series) - 1) / 2) * width
        positions = [item + offset for item in group]
        ax.bar(
            positions,
            [value * 100 for value in values],
            width=width,
            label=name,
            color=_hex(color),
            zorder=2,
        )
    ax.set_xticks(list(group), labels)
    ax.set_ylim(0, 112)
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.yaxis.set_major_formatter(lambda value, _pos: f"{int(value)}")
    _style(ax, theme)
    ax.legend(
        frameon=False,
        ncol=3,
        loc="lower center",
        bbox_to_anchor=(0.5, 1.02),
        fontsize=11,
        labelcolor=_hex(theme.ink),
    )
    fig.subplots_adjust(left=0.08, right=0.98, top=0.82, bottom=0.12)
    return ChartImage(_save(fig, *size), (), size[0], size[1])


def render_value_bars(
    labels: list[str],
    delivered: list[float],
    cost: list[float],
    theme: Theme,
    size: tuple[float, float] = ADOPTION_SIZE,
) -> ChartImage:
    fig = _figure(*size, theme)
    ax = fig.add_subplot(111)
    group = range(len(labels))
    width = 0.34
    ax.bar(
        [item - width / 2 for item in group],
        delivered,
        width=width,
        label="Value delivered",
        color=_hex(theme.green),
        zorder=2,
    )
    ax.bar(
        [item + width / 2 for item in group],
        cost,
        width=width,
        label="Quarterly cost",
        color=_hex(theme.copper),
        zorder=2,
    )
    ax.set_xticks(list(group), labels)
    peak = max([*delivered, *cost, 1])
    ax.set_ylim(0, peak * 1.18)
    ax.yaxis.set_major_formatter(lambda value, _pos: f"{value / 1000:.0f}k" if value else "0")
    _style(ax, theme)
    ax.legend(
        frameon=False,
        ncol=2,
        loc="lower center",
        bbox_to_anchor=(0.5, 1.02),
        fontsize=11,
        labelcolor=_hex(theme.ink),
    )
    fig.subplots_adjust(left=0.12, right=0.98, top=0.82, bottom=0.12)
    return ChartImage(_save(fig, *size), (), size[0], size[1])


def render_sla_line(
    labels: list[str],
    values: list[float],
    theme: Theme,
    size: tuple[float, float] = ADOPTION_SIZE,
) -> ChartImage:
    fig = _figure(*size, theme)
    ax = fig.add_subplot(111)
    ax.plot(
        labels,
        [value * 100 for value in values],
        color=_hex(theme.copper),
        marker="o",
        markersize=8,
        linewidth=2.4,
        zorder=2,
    )
    ax.set_ylim(68, 108)
    ax.set_yticks([70, 80, 90, 100])
    ax.yaxis.set_major_formatter(lambda value, _pos: f"{int(value)}")
    _style(ax, theme)
    fig.subplots_adjust(left=0.08, right=0.98, top=0.90, bottom=0.12)
    return ChartImage(_save(fig, *size), (), size[0], size[1])


def render_percentiles(
    items: list[tuple[str, float, str]],
    theme: Theme,
    size: tuple[float, float] = BENCHMARK_SIZE,
) -> ChartImage:
    fig = _figure(*size, theme)
    ax = fig.add_subplot(111)
    labels = [item[0] for item in items]
    values = [item[1] for item in items]
    displays = [item[2] for item in items]
    positions = list(range(len(items)))
    colors = [
        _hex(theme.brick) if value < 25 else _hex(theme.copper) if value < 75 else _hex(theme.green) for value in values
    ]
    ax.barh(positions, values, color=colors, height=0.55, zorder=2)
    ax.set_yticks(positions, labels)
    ax.set_xlim(0, 100)
    ax.axvline(50, color=_hex(theme.muted), linewidth=1.0, linestyle=(0, (2, 2)), zorder=1)
    ink = _hex(theme.ink)
    for index, (value, display) in enumerate(zip(values, displays, strict=True)):
        if value >= 88:
            ax.text(
                value - 2,
                index,
                display,
                ha="right",
                va="center",
                color="white",
                fontsize=12,
                fontname="DejaVu Sans",
            )
        else:
            ax.text(
                min(value + 1.8, 96),
                index,
                display,
                ha="left",
                va="center",
                color=ink,
                fontsize=12,
                fontname="DejaVu Sans",
            )
    ax.invert_yaxis()
    _style(ax, theme)
    ax.yaxis.grid(False)
    fig.subplots_adjust(left=0.16, right=0.97, top=0.94, bottom=0.10)
    return ChartImage(_save(fig, *size), tuple(displays), size[0], size[1])


def build_charts(package: QbrPackage, theme: Theme) -> ChartSet:
    adoption_labels, adoption = history(package, "adoption_rate")
    _, utilization = history(package, "seat_utilization")
    _, breadth = history(package, "team_breadth")
    _, delivered = history(package, "value_delivered_usd")
    _, cost = history(package, "quarterly_cost_usd")
    sla_labels, sla = history(package, "sla_attainment")
    return ChartSet(
        adoption=render_rate_bars(
            adoption_labels,
            [
                ("Adoption", adoption, theme.ink),
                ("Utilization", utilization, theme.copper),
                ("Breadth", breadth, theme.green),
            ],
            theme,
        ),
        value=render_value_bars(adoption_labels, delivered, cost, theme),
        support=render_sla_line(sla_labels, sla, theme),
        benchmark=render_percentiles(percentile_items(package), theme),
    )
