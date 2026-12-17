"""Matplotlib chart builders for CPU Gantt charts and algorithm comparisons."""

from typing import Dict, List, Sequence

from matplotlib.figure import Figure
from matplotlib.patches import Patch

from scheduler import TimelineEntry

# Distinct, accessible color palette for processes.
PROCESS_COLORS = [
    "#2563eb",  # Blue
    "#16a34a",  # Green
    "#ea580c",  # Orange
    "#9333ea",  # Purple
    "#0891b2",  # Cyan
    "#dc2626",  # Red
    "#ca8a04",  # Amber
    "#db2777",  # Pink
    "#4f46e5",  # Indigo
    "#0d9488",  # Teal
]
IDLE_COLOR = "#d1d5db"


def _contrasting_text_color(hex_color: str) -> str:
    """Return '#111827' or '#ffffff' based on the background hex color luminance."""
    hex_clean = hex_color.lstrip("#")
    r = int(hex_clean[0:2], 16)
    g = int(hex_clean[2:4], 16)
    b = int(hex_clean[4:6], 16)
    luminance = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
    return "#111827" if luminance > 0.6 else "#ffffff"


def _build_color_map(timeline: Sequence[TimelineEntry]) -> Dict[str, str]:
    """Assign a consistent color to each unique process ID in the timeline."""
    color_map: Dict[str, str] = {}
    color_index = 0
    for label, _, _ in timeline:
        if label == "Idle":
            color_map["Idle"] = IDLE_COLOR
        elif label not in color_map:
            color_map[label] = PROCESS_COLORS[color_index % len(PROCESS_COLORS)]
            color_index += 1
    return color_map


def create_gantt_figure(
    timeline: Sequence[TimelineEntry],
    title: str = "CPU Scheduling Gantt Chart",
    figsize: tuple = (9.5, 2.7),
) -> Figure:
    """Build and return a Matplotlib Figure containing a colour-coded Gantt chart."""
    fig = Figure(figsize=figsize, dpi=100, facecolor="#ffffff")
    ax = fig.add_subplot(111)
    ax.set_facecolor("#f8fafc")

    if not timeline:
        ax.text(0.5, 0.5, "No schedule to display", ha="center", va="center")
        ax.axis("off")
        return fig

    color_map = _build_color_map(timeline)
    ticks = sorted({boundary for _, start, end in timeline for boundary in (start, end)})

    for label, start, end in timeline:
        duration = end - start
        color = color_map[label]
        hatch = "///" if label == "Idle" else None
        ax.barh(
            y=0,
            width=duration,
            left=start,
            height=0.55,
            color=color,
            edgecolor="#1f2937",
            linewidth=1.1,
            hatch=hatch,
        )
        text_color = _contrasting_text_color(color)
        ax.text(
            start + duration / 2.0,
            0,
            label,
            ha="center",
            va="center",
            color=text_color,
            fontsize=9,
            fontweight="bold",
        )

    ax.set_yticks([])
    ax.set_ylim(-0.6, 0.6)
    ax.set_xlim(ticks[0], ticks[-1])
    ax.set_xticks(ticks)
    ax.tick_params(axis="x", labelsize=8.5)
    ax.set_xlabel("Time (units)", fontsize=9.5, fontweight="bold")
    ax.set_title(title, fontsize=11, fontweight="bold", pad=10)
    ax.grid(axis="x", linestyle="--", alpha=0.45, color="#6b7280")
    ax.set_axisbelow(True)

    # Show a compact color legend when there are few enough labels to fit cleanly.
    legend_handles = [
        Patch(
            facecolor=color,
            edgecolor="#1f2937",
            hatch="///" if label == "Idle" else None,
            label=label,
        )
        for label, color in color_map.items()
    ]
    if legend_handles:
        ax.legend(
            handles=legend_handles,
            loc="upper right",
            ncol=min(len(legend_handles), 8),
            fontsize=8,
            framealpha=0.9,
        )

    fig.tight_layout()
    return fig


def create_comparison_figure(
    comparison_results: List[Dict[str, object]],
    best_algorithm: str,
    figsize: tuple = (9.5, 3.6),
) -> Figure:
    """Build a grouped bar chart comparing Avg WT and Avg TAT across algorithms."""
    fig = Figure(figsize=figsize, dpi=100, facecolor="#ffffff")
    ax = fig.add_subplot(111)
    ax.set_facecolor("#f8fafc")

    if not comparison_results:
        ax.text(0.5, 0.5, "No comparison data available", ha="center", va="center")
        ax.axis("off")
        return fig

    short_labels = [
        str(entry["algorithm"]).replace(" (Non-Preemptive)", "\n(Non-Preempt)")
        .replace(" (Preemptive)", "\n(Preemptive)")
        .replace(" / SJF", "")
        for entry in comparison_results
    ]
    avg_wts = [float(entry["metrics"]["avg_wt"]) for entry in comparison_results]  # type: ignore[index]
    avg_tats = [float(entry["metrics"]["avg_tat"]) for entry in comparison_results]  # type: ignore[index]

    positions = list(range(len(comparison_results)))
    bar_width = 0.36
    wt_positions = [p - bar_width / 2 for p in positions]
    tat_positions = [p + bar_width / 2 for p in positions]

    wt_bars = ax.bar(
        wt_positions,
        avg_wts,
        width=bar_width,
        label="Average Waiting Time",
        color="#2563eb",
        edgecolor="#1f2937",
    )
    tat_bars = ax.bar(
        tat_positions,
        avg_tats,
        width=bar_width,
        label="Average Turnaround Time",
        color="#16a34a",
        edgecolor="#1f2937",
    )

    for bar in list(wt_bars) + list(tat_bars):
        height = bar.get_height()
        ax.text(
            bar.get_x() + bar.get_width() / 2.0,
            height + 0.15,
            f"{height:.2f}",
            ha="center",
            va="bottom",
            fontsize=8,
        )

    max_val = max(avg_wts + avg_tats) if (avg_wts or avg_tats) else 1.0
    ax.set_ylim(0, max_val * 1.2 + 0.5)
    ax.set_xticks(positions)
    ax.set_xticklabels(short_labels, fontsize=8.5)
    ax.set_ylabel("Time (units)", fontsize=9.5, fontweight="bold")
    ax.set_title(
        f"Algorithm Comparison (Best: {best_algorithm})",
        fontsize=11,
        fontweight="bold",
        pad=10,
    )
    ax.grid(axis="y", linestyle="--", alpha=0.45, color="#6b7280")
    ax.set_axisbelow(True)
    ax.legend(fontsize=8.5, loc="upper right")

    fig.tight_layout()
    return fig
