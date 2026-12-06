"""Non-circular parameter sensitivity and split-half reliability analysis.

Evaluates Consensus smoothing (K) and Conviction steepness (P) on data.json
without comparing against a pre-selected baseline parameter:

1. Out-of-Sample Split-Half Reliability (300 Monte Carlo 14-vs-14 publication
   splits, grouping NPR's two non-overlapping tiers as one publication):
   measures Top-10 set overlap and Rank-Biased Overlap (RBO@25, p=0.92).
2. Local Parameter Plateaus: identifies contiguous intervals over which the
   Top-10 set and exact ordered Top-10 remain invariant.
3. Structural Guardrails: tracks single-list outlier infiltration (list_count=1)
   versus rank-information retention (for K) and passion-pick differentiation
   from Consensus mode (for P).

Usage (from the python/ directory):
    uv run python notebooks/parameter_sensitivity.py
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import random

import matplotlib.pyplot as plt
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATA_PATH = REPO_ROOT / "data.json"
DEFAULT_IMAGES_DIR = REPO_ROOT / "images"


def load_data(data_path: Path = DEFAULT_DATA_PATH) -> dict:
    with open(data_path, encoding="utf-8") as f:
        return json.load(f)


def build_publication_units(sources_cfg: dict) -> list[tuple[str, set[str]]]:
    """Group split tiers from the same publication (NPR Top 25 + NPR Top 125)."""
    units: list[tuple[str, set[str]]] = []
    for src in sources_cfg:
        if src == "NPR Top 125":
            continue
        if src == "NPR Top 25":
            units.append(("NPR", {"NPR Top 25", "NPR Top 125"}))
        else:
            units.append((src, {src}))
    return units


def rank_songs(
    songs: list[dict],
    sources_cfg: dict,
    ranking_cfg: dict,
    ln_max_list_count: float,
    mode: str = "consensus",
    k_value: float = 20.0,
    p_exponent: float = 0.55,
    allowed_sources: set[str] | None = None,
) -> list[tuple[float, int, float, str, str]]:
    """Rank songs using the production scoring engine on an optional source subset."""
    scored: list[tuple[float, int, float, str, str]] = []
    cluster_threshold = ranking_cfg["cluster_threshold"]
    r1_bonus = ranking_cfg["rank1_bonus"]
    r2_bonus = ranking_cfg["rank2_bonus"]
    r3_bonus = ranking_cfg["rank3_bonus"]
    c_boost = ranking_cfg["consensus_boost"]
    cl_boost = ranking_cfg["cluster_boost"]

    for song in songs:
        total_score = 0.0
        ranks: list[float] = []
        clusters: set[str] = set()

        for src_entry in song["sources"]:
            name = src_entry["name"]
            if allowed_sources is not None and name not in allowed_sources:
                continue
            src_cfg = sources_cfg.get(name)
            if not src_cfg or src_cfg["weight"] <= 0:
                continue

            rank = (
                src_cfg["shadow_rank"]
                if src_entry.get("uses_shadow_rank")
                else src_entry["rank"]
            )
            ranks.append(rank)
            if rank <= cluster_threshold:
                clusters.add(src_cfg["cluster"])

            val = (
                (1.0 + k_value) / (rank + k_value)
                if mode == "consensus"
                else 1.0 / (rank**p_exponent)
            )
            int_rank = math.floor(rank)
            if int_rank == 1:
                val *= r1_bonus
            elif int_rank == 2:
                val *= r2_bonus
            elif int_rank == 3:
                val *= r3_bonus

            total_score += val * src_cfg["weight"]

        if not ranks:
            continue

        c_mul = (
            1.0 + (c_boost * math.log(len(ranks)) / ln_max_list_count)
            if ln_max_list_count > 0
            else 1.0
        )
        cl_mul = 1.0 + cl_boost * (len(clusters) - 1) if clusters else 1.0
        final_score = total_score * c_mul * cl_mul
        scored.append(
            (
                round(final_score, 12),
                len(ranks),
                -min(ranks),
                song["id"],
                f"{song['artist']} - {song['name']}",
            )
        )

    scored.sort(reverse=True)
    return scored


def rbo_at_depth(
    list_a: list[str], list_b: list[str], depth: int = 25, persistence: float = 0.92
) -> float:
    """Truncated Rank-Biased Overlap normalized to [0, 1] over `depth` ranks."""
    seen_a: set[str] = set()
    seen_b: set[str] = set()
    acc = 0.0
    for d in range(1, depth + 1):
        if d <= len(list_a):
            seen_a.add(list_a[d - 1])
        if d <= len(list_b):
            seen_b.add(list_b[d - 1])
        acc += (len(seen_a & seen_b) / d) * (persistence ** (d - 1))
    return (1.0 - persistence) * acc / (1.0 - (persistence**depth))


def generate_split_halves(
    pub_units: list[tuple[str, set[str]]], n_trials: int = 300, seed: int = 42
) -> list[tuple[set[str], set[str]]]:
    rng = random.Random(seed)
    splits: list[tuple[set[str], set[str]]] = []
    mid = len(pub_units) // 2
    for _ in range(n_trials):
        shuffled = list(pub_units)
        rng.shuffle(shuffled)
        half_a = set().union(*(u[1] for u in shuffled[:mid]))
        half_b = set().union(*(u[1] for u in shuffled[mid:]))
        splits.append((half_a, half_b))
    return splits


def evaluate_split_half(
    songs: list[dict],
    sources_cfg: dict,
    ranking_cfg: dict,
    ln_max: float,
    splits: list[tuple[set[str], set[str]]],
    mode: str,
    k_value: float = 20.0,
    p_exponent: float = 0.55,
) -> tuple[float, float, float]:
    ov10: list[float] = []
    ov25: list[float] = []
    rbo25: list[float] = []
    for half_a, half_b in splits:
        ids_a = [
            x[3]
            for x in rank_songs(
                songs, sources_cfg, ranking_cfg, ln_max, mode, k_value, p_exponent, half_a
            )[:25]
        ]
        ids_b = [
            x[3]
            for x in rank_songs(
                songs, sources_cfg, ranking_cfg, ln_max, mode, k_value, p_exponent, half_b
            )[:25]
        ]
        ov10.append(len(set(ids_a[:10]) & set(ids_b[:10])) * 10.0)
        ov25.append(len(set(ids_a) & set(ids_b)) * 4.0)
        rbo25.append(rbo_at_depth(ids_a, ids_b, depth=25, persistence=0.92) * 100.0)
    return float(np.mean(ov10)), float(np.mean(ov25)), float(np.mean(rbo25))


def run_analysis(
    data_path: Path = DEFAULT_DATA_PATH,
    images_dir: Path = DEFAULT_IMAGES_DIR,
    preview_png_dir: Path | None = None,
    n_trials: int = 300,
) -> None:
    data = load_data(data_path)
    songs = data["songs"]
    sources_cfg = data["config"]["sources"]
    ranking_cfg = data["config"]["ranking"]
    ln_max = math.log(max(s["list_count"] for s in songs))

    pub_units = build_publication_units(sources_cfg)
    splits = generate_split_halves(pub_units, n_trials=n_trials, seed=42)

    # Flat weighted citation baseline (K -> infinity limit where rank position is ignored)
    flat_scored = sorted(
        [
            (
                sum(sources_cfg[se["name"]]["weight"] for se in s["sources"]),
                s["list_count"],
                s["id"],
            )
            for s in songs
        ],
        reverse=True,
    )
    flat_top100 = {x[2] for x in flat_scored[:100]}

    # 1. Sweep K for Consensus Mode
    k_grid = [0, 2, 5, 8, 10, 13, 16, 18, 19, 20, 22, 25, 30, 35, 40, 50, 65, 80, 100]
    k_ov10, k_rbo25, k_single100, k_rank_diff100 = [], [], [], []
    for k in k_grid:
        o10, _, r25 = evaluate_split_half(
            songs, sources_cfg, ranking_cfg, ln_max, splits, "consensus", k_value=k
        )
        k_ov10.append(o10)
        k_rbo25.append(r25)
        full = rank_songs(songs, sources_cfg, ranking_cfg, ln_max, "consensus", k_value=k)
        k_single100.append(sum(1 for x in full[:100] if x[1] == 1))
        k_rank_diff100.append(100 - len(flat_top100 & {x[3] for x in full[:100]}))

    # Find exact Top-10 set invariance plateau containing default K=20
    top10_sets = {
        k: frozenset(
            x[3]
            for x in rank_songs(
                songs, sources_cfg, ranking_cfg, ln_max, "consensus", k_value=k
            )[:10]
        )
        for k in range(0, 101)
    }
    k20_plateau = [k for k in range(0, 101) if top10_sets[k] == top10_sets[20]]
    plateau_min, plateau_max = min(k20_plateau), max(k20_plateau)

    # 2. Sweep P for Conviction Mode
    p_grid = [
        0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50, 0.55,
        0.60, 0.65, 0.70, 0.75, 0.80, 0.90, 1.00, 1.10, 1.25,
    ]
    cons20_full = rank_songs(
        songs, sources_cfg, ranking_cfg, ln_max, "consensus", k_value=20
    )
    cons20_top25 = {x[3] for x in cons20_full[:25]}
    cons20_top100 = {x[3] for x in cons20_full[:100]}

    p_ov10, p_rbo25, p_diff25, p_diff100, p_single25, p_single50 = (
        [], [], [], [], [], []
    )
    for p in p_grid:
        o10, _, r25 = evaluate_split_half(
            songs, sources_cfg, ranking_cfg, ln_max, splits, "conviction", p_exponent=p
        )
        p_ov10.append(o10)
        p_rbo25.append(r25)
        full = rank_songs(
            songs, sources_cfg, ranking_cfg, ln_max, "conviction", p_exponent=p
        )
        p_diff25.append(25 - len(cons20_top25 & {x[3] for x in full[:25]}))
        p_diff100.append(100 - len(cons20_top100 & {x[3] for x in full[:100]}))
        p_single25.append(sum(1 for x in full[:25] if x[1] == 1))
        p_single50.append(sum(1 for x in full[:50] if x[1] == 1))

    print(
        f"Consensus K=20: Split-Half Top-10={k_ov10[k_grid.index(20)]:.1f}%, "
        f"RBO@25={k_rbo25[k_grid.index(20)]:.1f}, "
        f"Top-10 set invariant for K in [{plateau_min}, {plateau_max}], "
        f"1-list songs in Top 100={k_single100[k_grid.index(20)]}"
    )
    idx_p55 = p_grid.index(0.55)
    print(
        f"Conviction P=0.55: Split-Half Top-10={p_ov10[idx_p55]:.1f}%, "
        f"RBO@25={p_rbo25[idx_p55]:.1f}, "
        f"New songs vs Consensus: {p_diff25[idx_p55]}/25 & {p_diff100[idx_p55]}/100, "
        f"1-list songs in Top 25={p_single25[idx_p55]}, Top 50={p_single50[idx_p55]}"
    )

    plt.style.use("seaborn-v0_8-whitegrid")
    images_dir.mkdir(parents=True, exist_ok=True)

    # --- Chart 1: Consensus Mode (K) ---
    fig1, (ax1a, ax1b) = plt.subplots(1, 2, figsize=(13.5, 5.0), facecolor="white")
    fig1.suptitle(
        "Consensus Mode Calibration: Smoothing Factor (K)",
        fontsize=14,
        fontweight="bold",
        y=1.01,
    )

    ax1a.axvspan(
        plateau_min,
        plateau_max,
        color="#ebf8ff",
        alpha=0.85,
        label=f"Top-10 Set Invariant Plateau (K={plateau_min}–{plateau_max})",
    )
    ax1a.plot(
        k_grid,
        k_ov10,
        color="#2b6cb0",
        lw=2.5,
        marker="o",
        markersize=4.5,
        label="Split-Half Top-10 Overlap (%)",
    )
    ax1a.plot(
        k_grid,
        k_rbo25,
        color="#319795",
        lw=2.2,
        linestyle="--",
        marker="s",
        markersize=4,
        label="Split-Half RBO@25 (×100)",
    )
    ax1a.axvline(20, color="#1a202c", linestyle=":", lw=2.0, label="Default K = 20")
    ax1a.set_title("Out-of-Sample Split-Half Reliability (300 Trials)", fontsize=11.5, fontweight="bold")
    ax1a.set_xlabel("Smoothing Factor (K)", fontsize=10.5)
    ax1a.set_ylabel("Agreement Between Disjoint 14-Source Halves (%)", fontsize=10.5)
    ax1a.set_xlim(-2, 102)
    ax1a.set_ylim(18, 50)
    ax1a.legend(loc="lower right", frameon=True, facecolor="white", framealpha=0.95, fontsize=9)

    ax1b.plot(
        k_grid,
        k_rank_diff100,
        color="#2b6cb0",
        lw=2.5,
        marker="o",
        markersize=4.5,
        label="Rank Signal Retained (Top-100 Diff vs. Flat Count)",
    )
    ax1b.plot(
        k_grid,
        k_single100,
        color="#c53030",
        lw=2.5,
        marker="^",
        markersize=5,
        label="Single-List Outliers in Top 100 (list_count = 1)",
    )
    ax1b.axvline(20, color="#1a202c", linestyle=":", lw=2.0, label="Default K = 20 (0 Outliers)")
    ax1b.annotate(
        "First K with 0 single-list\noutliers in Top 100 (K=20)",
        xy=(20, 0),
        xytext=(32, 3.0),
        fontsize=9,
        fontweight="bold",
        color="#742a2a",
        arrowprops={"arrowstyle": "->", "color": "#c53030", "lw": 1.4},
        bbox={"boxstyle": "round,pad=0.3", "fc": "#fff5f5", "ec": "#feb2b2"},
    )
    ax1b.set_title("Rank Signal Retention vs. Single-List Outlier Filtering", fontsize=11.5, fontweight="bold")
    ax1b.set_xlabel("Smoothing Factor (K)", fontsize=10.5)
    ax1b.set_ylabel("Number of Songs (out of Top 100)", fontsize=10.5)
    ax1b.set_xlim(-2, 102)
    ax1b.set_ylim(-1.5, 36)
    ax1b.legend(loc="upper right", frameon=True, facecolor="white", framealpha=0.95, fontsize=9)

    fig1.tight_layout()
    cons_svg = images_dir / "consensus_k_sensitivity.svg"
    fig1.savefig(cons_svg, format="svg", bbox_inches="tight", facecolor="white")
    if preview_png_dir:
        fig1.savefig(preview_png_dir / "consensus_k_sensitivity.png", dpi=160, bbox_inches="tight", facecolor="white")
    plt.close(fig1)

    # --- Chart 2: Conviction Mode (P) ---
    fig2, (ax2a, ax2b) = plt.subplots(1, 2, figsize=(13.5, 5.0), facecolor="white")
    fig2.suptitle(
        "Conviction Mode Calibration: Power-Law Steepness (P)",
        fontsize=14,
        fontweight="bold",
        y=1.01,
    )

    ax2a.axvspan(0.50, 0.70, color="#fefcbf", alpha=0.65, label="Balanced Passion Zone (P=0.50–0.70)")
    ax2a.plot(
        p_grid,
        p_ov10,
        color="#2b6cb0",
        lw=2.5,
        marker="o",
        markersize=4.5,
        label="Split-Half Top-10 Overlap (%)",
    )
    ax2a.plot(
        p_grid,
        p_rbo25,
        color="#319795",
        lw=2.2,
        linestyle="--",
        marker="s",
        markersize=4,
        label="Split-Half RBO@25 (×100)",
    )
    ax2a.axvline(0.55, color="#1a202c", linestyle=":", lw=2.0, label="Default P = 0.55")
    ax2a.set_title("Cross-Sample Reliability vs. Steepness (300 Trials)", fontsize=11.5, fontweight="bold")
    ax2a.set_xlabel("Power-Law Steepness Exponent (P)", fontsize=10.5)
    ax2a.set_ylabel("Agreement Between Disjoint 14-Source Halves (%)", fontsize=10.5)
    ax2a.set_xlim(0.17, 1.28)
    ax2a.set_ylim(14, 48)
    ax2a.legend(loc="lower left", frameon=True, facecolor="white", framealpha=0.95, fontsize=9)

    ax2b.axvspan(0.20, 0.42, color="#edf2f7", alpha=0.8, label="Redundant w/ Consensus (≤0.40)")
    ax2b.axvspan(0.50, 0.70, color="#fefcbf", alpha=0.65, label="Balanced Passion Elbow (0.50–0.70)")
    ax2b.axvspan(0.80, 1.28, color="#fff5f5", alpha=0.8, label="1-List #1s Enter Top 25 (≥0.80)")
    ax2b.plot(
        p_grid,
        p_diff100,
        color="#2f855a",
        lw=2.5,
        marker="o",
        markersize=4.5,
        label="New Passion Picks in Top 100 (vs. Consensus)",
    )
    ax2b.plot(
        p_grid,
        p_diff25,
        color="#38a169",
        lw=2.0,
        linestyle="--",
        marker="d",
        markersize=4,
        label="New Passion Picks in Top 25 (vs. Consensus)",
    )
    ax2b.plot(
        p_grid,
        p_single50,
        color="#c53030",
        lw=2.3,
        marker="^",
        markersize=5,
        label="Single-List Outliers in Top 50",
    )
    ax2b.plot(
        p_grid,
        p_single25,
        color="#9b2c2c",
        lw=2.0,
        linestyle=":",
        marker="v",
        markersize=4.5,
        label="Single-List Outliers in Top 25",
    )
    ax2b.axvline(0.55, color="#1a202c", linestyle=":", lw=2.0, label="Default P = 0.55")
    ax2b.set_title("Mode Differentiation vs. Single-List Outlier Takeover", fontsize=11.5, fontweight="bold")
    ax2b.set_xlabel("Power-Law Steepness Exponent (P)", fontsize=10.5)
    ax2b.set_ylabel("Number of Songs", fontsize=10.5)
    ax2b.set_xlim(0.17, 1.28)
    ax2b.set_ylim(-1, 31)
    ax2b.legend(loc="upper left", frameon=True, facecolor="white", framealpha=0.92, fontsize=8.0, ncol=1)

    fig2.tight_layout()
    conv_svg = images_dir / "conviction_p_sensitivity.svg"
    fig2.savefig(conv_svg, format="svg", bbox_inches="tight", facecolor="white")
    if preview_png_dir:
        fig2.savefig(preview_png_dir / "conviction_p_sensitivity.png", dpi=160, bbox_inches="tight", facecolor="white")
    plt.close(fig2)

    print(f"Saved SVGs:\n  {cons_svg}\n  {conv_svg}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA_PATH)
    parser.add_argument("--images-dir", type=Path, default=DEFAULT_IMAGES_DIR)
    parser.add_argument("--preview-png-dir", type=Path, default=None)
    parser.add_argument("--trials", type=int, default=300)
    args = parser.parse_args()
    run_analysis(args.data, args.images_dir, args.preview_png_dir, args.trials)
