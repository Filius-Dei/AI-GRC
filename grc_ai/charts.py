"""Static charts (PNG) for the report and README.

Palette: the first three categorical slots of a colorblind validated palette
(blue, orange, aqua) identify the three frameworks; status colors are reserved for
compliance state and risk rating and are always paired with a text label.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

TEXT, TEXT2, GRID, SURFACE = "#191919", "#666666", "#e6e6e6", "#ffffff"
FRAMEWORK_COLORS = {"iso27001_2022": "#257de0", "nist_csf_2_0": "#f47230", "soc2_tsc_2017": "#00b894"}
STATUS_COLORS = {"compliant": "#0aac23", "partial": "#fbb315", "non_compliant": "#dc3c3d", "not_assessed": "#c9c9c9"}
STATUS_LABELS = {"compliant": "Compliant", "partial": "Partial", "non_compliant": "Non compliant",
                 "not_assessed": "Not assessed (no automated evidence)"}
RATING_COLORS = {"Critical": "#dc3c3d", "High": "#f18a59", "Medium": "#fbb315", "Low": "#84b9f3"}
STATUS_ORDER = ["compliant", "partial", "non_compliant", "not_assessed"]

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": TEXT2,
    "xtick.color": TEXT2, "ytick.color": TEXT2, "text.color": TEXT, "axes.titleweight": "bold",
    "axes.titlesize": 12, "axes.titlelocation": "left", "figure.facecolor": SURFACE, "axes.facecolor": SURFACE,
    "axes.spines.top": False, "axes.spines.right": False, "savefig.dpi": 160, "savefig.bbox": "tight",
})


def _legend_below(fig, ax, ncol: int, inches: float = 0.75, **kw) -> None:
    """Place the legend a fixed distance under the plot regardless of figure height."""
    handles, labels = ax.get_legend_handles_labels()
    fig.tight_layout(rect=(0, inches / fig.get_figheight(), 1, 1))
    fig.legend(handles, labels, loc="lower center", ncol=ncol, frameon=False, fontsize=9,
               bbox_to_anchor=(0.5, 0.0), **kw)


def _short(text: str, limit: int = 60) -> str:
    if len(text) <= limit:
        return text
    cut = text[:limit].rsplit(" ", 1)[0]
    return cut + "..."


def _save(fig, out: Path, name: str) -> str:
    out.mkdir(parents=True, exist_ok=True)
    fig.savefig(out / name)
    plt.close(fig)
    return name


def framework_scores(summary: dict[str, Any], out: Path) -> str:
    labels = [v["label"] for v in summary.values()]
    scores = [v["score"] * 100 for v in summary.values()]
    coverage = [v["coverage"] * 100 for v in summary.values()]
    colors = [FRAMEWORK_COLORS[k] for k in summary]
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.4))
    for ax, vals, title in ((axes[0], scores, "Compliance score (assessed controls)"),
                            (axes[1], coverage, "Automated evidence coverage")):
        bars = ax.barh(labels, vals, color=colors, height=0.55, edgecolor=SURFACE, linewidth=2)
        ax.set_xlim(0, 100)
        ax.invert_yaxis()
        ax.set_title(title)
        ax.xaxis.grid(True, color=GRID)
        ax.set_axisbelow(True)
        ax.set_xlabel("%")
        for b, v in zip(bars, vals):
            ax.text(min(v + 2, 92), b.get_y() + b.get_height() / 2, f"{v:.0f}%", va="center", color=TEXT, fontsize=9)
    axes[1].set_yticklabels([])
    fig.suptitle("Framework posture", x=0.01, ha="left", fontsize=14, fontweight="bold")
    fig.tight_layout()
    return _save(fig, out, "framework_scores.png")


def status_breakdown(summary: dict[str, Any], out: Path) -> str:
    fig, ax = plt.subplots(figsize=(10, 3.2))
    labels = [v["label"] for v in summary.values()]
    left = np.zeros(len(labels))
    for s in STATUS_ORDER:
        vals = np.array([v[s] for v in summary.values()], dtype=float)
        ax.barh(labels, vals, left=left, color=STATUS_COLORS[s], label=STATUS_LABELS[s],
                height=0.55, edgecolor=SURFACE, linewidth=2)
        for i, (lft, v) in enumerate(zip(left, vals)):
            if v >= 4:
                ax.text(lft + v / 2, i, f"{int(v)}", ha="center", va="center", fontsize=9, color=TEXT)
        left += vals
    ax.invert_yaxis()
    ax.set_xlabel("Number of controls / criteria")
    ax.set_title("Control status by framework")
    _legend_below(fig, ax, 4)
    return _save(fig, out, "control_status.png")


def group_scores(groups: dict[str, dict], title: str, order: list[str], color: str, out: Path, name: str,
                 labels: dict[str, str] | None = None) -> str:
    keys = [g for g in order if g in groups]
    fig, ax = plt.subplots(figsize=(10, 0.45 * len(keys) + 2.0))
    left = np.zeros(len(keys))
    names = [(labels or {}).get(k, k) for k in keys]
    for s in STATUS_ORDER:
        vals = np.array([groups[k][s] for k in keys], dtype=float)
        ax.barh(names, vals, left=left, color=STATUS_COLORS[s], label=STATUS_LABELS[s],
                height=0.6, edgecolor=SURFACE, linewidth=2)
        left += vals
    for i, k in enumerate(keys):
        g = groups[k]
        txt = f"{g['score'] * 100:.0f}% of {g['assessed']} assessed" if g["assessed"] else "not assessed"
        ax.text(left[i] + 0.4, i, txt, va="center", fontsize=8.5, color=TEXT2)
    ax.set_xlim(0, max(left) * 1.35 + 1)
    ax.invert_yaxis()
    ax.set_title(title, color=TEXT)
    ax.spines["left"].set_color(color)
    ax.spines["left"].set_linewidth(3)
    ax.set_xlabel("Number of controls")
    _legend_below(fig, ax, 4)
    return _save(fig, out, name)


def csf_functions(groups: dict[str, dict], out: Path) -> str:
    names = {"GV": "GV Govern", "ID": "ID Identify", "PR": "PR Protect", "DE": "DE Detect",
             "RS": "RS Respond", "RC": "RC Recover"}
    return group_scores(groups, "NIST CSF 2.0 by Function", list(names), FRAMEWORK_COLORS["nist_csf_2_0"],
                        out, "csf_functions.png", names)


def risk_heatmap(register: list[dict], out: Path) -> str:
    grid = [[[] for _ in range(5)] for _ in range(5)]
    for r in register:
        grid[r["likelihood"] - 1][r["impact"] - 1].append(r["risk_id"])
    fig, ax = plt.subplots(figsize=(7.2, 5.6))
    for li in range(5):
        for im in range(5):
            score = (li + 1) * (im + 1)
            band = "Critical" if score >= 20 else "High" if score >= 10 else "Medium" if score >= 5 else "Low"
            ax.add_patch(plt.Rectangle((im, li), 1, 1, facecolor=RATING_COLORS[band], alpha=0.30,
                                       edgecolor=SURFACE, linewidth=2))
            ids = grid[li][im]
            ax.text(im + 0.06, li + 0.88, str(score), fontsize=7.5, color=TEXT2, va="top")
            if ids:
                shown = ids[:3] + ([f"+{len(ids) - 3} more"] if len(ids) > 3 else [])
                ax.text(im + 0.5, li + 0.45, "\n".join(shown), ha="center", va="center", fontsize=8,
                        color=TEXT, fontweight="bold")
    ax.set_xlim(0, 5)
    ax.set_ylim(0, 5)
    ax.set_xticks(np.arange(5) + 0.5)
    ax.set_xticklabels(["1\nNegligible", "2\nMinor", "3\nModerate", "4\nMajor", "5\nSevere"])
    ax.set_yticks(np.arange(5) + 0.5)
    ax.set_yticklabels(["1 Rare", "2 Unlikely", "3 Possible", "4 Likely", "5 Almost certain"])
    ax.set_xlabel("Impact")
    ax.set_ylabel("Likelihood")
    ax.set_title("Risk heat map (open risks, likelihood x impact)")
    ax.legend(handles=[Patch(facecolor=c, alpha=0.5, label=k) for k, c in RATING_COLORS.items()],
              ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.17), frameon=False, title="Rating band")
    return _save(fig, out, "risk_heatmap.png")


def risk_ranking(register: list[dict], out: Path, top: int = 15) -> str:
    rows = register[:top]
    if not rows:
        fig, ax = plt.subplots(figsize=(8, 1.5))
        ax.axis("off")
        ax.text(0.5, 0.5, "No open risks", ha="center", va="center")
        return _save(fig, out, "risk_ranking.png")
    fig, ax = plt.subplots(figsize=(10, 0.42 * len(rows) + 1.3))
    names = [f"#{r['rank']}  {r['risk_id']}  {_short(r['title'])}" for r in rows]
    bars = ax.barh(names, [r["score"] for r in rows], color=[RATING_COLORS[r["rating"]] for r in rows],
                   height=0.62, edgecolor=SURFACE, linewidth=2)
    for b, r in zip(bars, rows):
        ax.text(b.get_width() + 0.3, b.get_y() + b.get_height() / 2,
                f"{r['score']}  {r['rating']}  | {r['breadth']} controls | effort {r['effort'].lower()}",
                va="center", fontsize=8.5, color=TEXT2)
    ax.set_xlim(0, 38)
    ax.invert_yaxis()
    ax.set_xlabel("Inherent risk score (likelihood x impact, max 25)")
    ax.set_title("Risk register: control gaps (requirement not met), ranked by priority")
    ax.xaxis.grid(True, color=GRID)
    ax.set_axisbelow(True)
    return _save(fig, out, "risk_ranking.png")


def trend(timelines: dict[str, list[dict]], labels: dict[str, str], out: Path) -> str:
    import matplotlib.dates as mdates  # noqa: PLC0415
    from datetime import date, timedelta  # noqa: PLC0415

    fig, ax = plt.subplots(figsize=(10, 3.8))
    ends = []
    for fid, tl in timelines.items():
        xs = [date.fromisoformat(t["date"]) for t in tl]
        ys = [t["score"] * 100 for t in tl]
        ax.plot(xs, ys, color=FRAMEWORK_COLORS[fid], linewidth=2, marker="o", markersize=5, label=labels[fid])
        ends.append([ys[-1], ys[-1], xs[-1]])
    # nudge end labels apart so they never overlap (minimum 4.5 points apart)
    ends.sort(key=lambda e: e[0])
    for i in range(1, len(ends)):
        ends[i][1] = max(ends[i][1], ends[i - 1][1] + 4.5)
    for actual, shown, x in ends:
        ax.text(x + timedelta(days=6), shown, f"{actual:.0f}%", va="center", fontsize=9, color=TEXT)
    first = next(iter(timelines.values()))
    ticks = [date.fromisoformat(t["date"]) for t in first]
    ax.set_xticks(ticks)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b\n%Y"))
    ax.set_ylim(0, 100)
    ax.set_ylabel("Score of assessed controls (%)")
    ax.yaxis.grid(True, color=GRID)
    ax.set_axisbelow(True)
    ax.set_title("Posture over the observation period (one point per evidence snapshot)")
    plt.setp(ax.get_xticklabels(), fontsize=8, rotation=0)
    _legend_below(fig, ax, 3, inches=0.55)
    return _save(fig, out, "posture_trend.png")


def soc2_type2(type2: dict[str, Any], categories: list[tuple[str, str]], out: Path) -> str:
    """Per Trust Services Criteria series: criteria effective for the whole period vs with exceptions."""
    keys, eff, exc = [], [], []
    for cid, cname in categories:
        rows = [c for c in type2["controls"].values() if c["category"] == cid and c["assessed_periods"]]
        if not rows:
            continue
        keys.append(f"{cid} {cname}")
        eff.append(sum(c["effective"] for c in rows))
        exc.append(sum(not c["effective"] for c in rows))
    fig, ax = plt.subplots(figsize=(10, 0.42 * max(len(keys), 1) + 2.0))
    ax.barh(keys, eff, color=STATUS_COLORS["compliant"], label="Operated without exceptions",
            height=0.6, edgecolor=SURFACE, linewidth=2)
    ax.barh(keys, exc, left=eff, color=STATUS_COLORS["non_compliant"], label="One or more exceptions",
            height=0.6, edgecolor=SURFACE, linewidth=2)
    for i, (e, x) in enumerate(zip(eff, exc)):
        ax.text(e + x + 0.1, i, f"{e} / {e + x}", va="center", fontsize=8.5, color=TEXT2)
    ax.invert_yaxis()
    ax.set_xlabel("Assessed criteria")
    ax.set_title(f"SOC 2 Type II view: operating effectiveness {type2['period_start']} to {type2['period_end']}")
    _legend_below(fig, ax, 2)
    return _save(fig, out, "soc2_type2.png")


def check_results(results: list[dict], out: Path) -> str:
    sources = ["github", "aws", "attestation"]
    names = {"github": "GitHub", "aws": "AWS", "attestation": "Attestations"}
    fig, ax = plt.subplots(figsize=(7, 3.0))
    left = np.zeros(len(sources))
    for status, color, label in (("pass", STATUS_COLORS["compliant"], "Pass"),
                                 ("fail", STATUS_COLORS["non_compliant"], "Fail"),
                                 ("not_collected", STATUS_COLORS["not_assessed"], "Not collected")):
        vals = np.array([sum(1 for r in results if r["source"] == s and r["status"] == status) for s in sources], float)
        ax.barh([names[s] for s in sources], vals, left=left, color=color, label=label,
                height=0.55, edgecolor=SURFACE, linewidth=2)
        for i, (lft, v) in enumerate(zip(left, vals)):
            if v:
                ax.text(lft + v / 2, i, f"{int(v)}", ha="center", va="center", fontsize=9, color=TEXT)
        left += vals
    ax.invert_yaxis()
    ax.set_xlabel("Evidence checks")
    ax.set_title("Evidence check results by source")
    _legend_below(fig, ax, 3)
    return _save(fig, out, "check_results.png")
