"""Render images/system_architecture.png for the capstone article."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "images" / "system_architecture.png"
OUT.parent.mkdir(exist_ok=True)

INK, MUTED, ACCENT, GOLD, RED = "#1d2530", "#4a5866", "#2f6f8f", "#8a6d3b", "#b0424c"
GREEN = "#2f6f4f"

TITLE_GAP, RULE_GAP, LINE_STEP, BOTTOM_PAD = 0.34, 0.60, 0.33, 0.30


def box_height(n_lines: int, title_lines: int = 1) -> float:
    """Height that actually fits the content — the cause of every overflow so far."""
    head = TITLE_GAP + (title_lines - 1) * 0.30 + (RULE_GAP - TITLE_GAP if n_lines else 0)
    return head + (0.30 if n_lines else 0.10) + max(n_lines - 1, 0) * LINE_STEP + BOTTOM_PAD


fig, ax = plt.subplots(figsize=(15.5, 10.6))
ax.set_xlim(0, 15.5); ax.set_ylim(0, 10.6); ax.axis("off")


def box(x, y, w, title, lines=(), face="white", edge=INK, lw=1.3, tsize=10.2, lsize=8.3, h=None):
    title_lines = title.count("\n") + 1
    h = h or box_height(len(lines), title_lines)
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.1,rounding_size=0.16",
                                facecolor=face, edgecolor=edge, linewidth=lw))
    ax.text(x + w / 2, y + h - TITLE_GAP - (title_lines - 1) * 0.15, title, ha="center",
            va="center", fontsize=tsize, fontweight="bold", color=INK, linespacing=1.35)
    if lines:
        rule_y = y + h - RULE_GAP - (title_lines - 1) * 0.30
        ax.plot([x + 0.22, x + w - 0.22], [rule_y] * 2, color=MUTED, linewidth=0.8)
        for i, line in enumerate(lines):
            ax.text(x + w / 2, rule_y - 0.30 - i * LINE_STEP, line, ha="center", va="center",
                    fontsize=lsize, color=MUTED)
    return h


def arrow(x1, y1, x2, y2, color=ACCENT, ls="-", lw=1.5):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", linestyle=ls,
                                 mutation_scale=14, linewidth=lw, color=color))


# ---------------- indexing lane ----------------
ax.add_patch(FancyBboxPatch((0.3, 8.15), 14.9, 1.95,
                            boxstyle="round,pad=0.08,rounding_size=0.2",
                            facecolor="#f6f1e7", edgecolor="#d8c9a8", linewidth=1))
ax.text(0.62, 9.93, "INDEXING  ·  offline, re-run whenever a policy document changes",
        fontsize=9, fontweight="bold", color=GOLD)
IY = 8.25
box(0.75, IY, 2.9, "9 policy documents", ["fictional agency corpus", "4,283 words"])
box(4.0, IY, 2.6, "Section split", ["73 sections"])
box(6.95, IY, 3.0, "Chunk 120w / 30 overlap", ["74 chunks + metadata"])
box(10.3, IY, 4.5, "Local embeddings → FAISS", ["nomic-embed-text-v1.5, 768-dim",
                                                "IndexFlatIP (cosine)"])
for x1, x2 in ((3.65, 4.0), (6.6, 6.95), (9.95, 10.3)):
    arrow(x1, IY + 0.75, x2, IY + 0.75, color=GOLD)

# ---------------- query lane ----------------
ax.add_patch(FancyBboxPatch((0.3, 4.05), 14.9, 3.75,
                            boxstyle="round,pad=0.08,rounding_size=0.2",
                            facecolor="#e8f1f5", edgecolor="#c3dae4", linewidth=1))
ax.text(0.62, 7.55, "QUERY TIME  ·  everything local — no client text leaves the machine",
        fontsize=9, fontweight="bold", color=ACCENT)
QY = 5.35
box(0.75, QY, 2.5, "PM question", ['"Is this request in scope?"', "24 test cases"])
box(3.6, QY, 2.9, "Adaptive retrieval", ["k = 3 by default", "k = 5 for multi-part"])
box(6.85, QY, 3.1, "Cited prompt (v2)", ["evidence direction first, then verdict",
                                         "5-value verdict vocabulary"])
box(10.3, QY, 2.3, "Local SLM", ["ministral-3-3b", "LM Studio :1234"])
box(12.95, QY - 0.20, 1.85, "Scope\nReview Card", ["8 fields, [n] citations",
                                                   "1 verdict per part"],
    edge=ACCENT, lw=1.8, tsize=9.6, lsize=7.9)
QMID = QY + 0.75
for x1, x2 in ((3.25, 3.6), (6.5, 6.85), (9.95, 10.3), (12.6, 12.95)):
    arrow(x1, QMID, x2, QMID)
arrow(12.3, IY, 5.05, QY + 1.55, color=GOLD, ls="--", lw=1.3)
ax.text(9.0, 7.95, "index loaded at query time", fontsize=8, color=GOLD, style="italic",
        ha="center")

box(0.75, 4.30, 8.0, "Consistency check  ·  flags a card claiming coverage while quoting an exclusion",
    face="white", edge=RED, tsize=9.2, h=0.62)
arrow(4.75, 4.92, 4.75, QY, color=RED)
box(9.1, 4.30, 5.7, "Human PM reviews every card before any client reply",
    face="white", edge=GREEN, tsize=9.2, h=0.62)
arrow(13.85, QY - 0.20, 13.85, 4.92, color=GREEN)

# ---------------- evaluation lane ----------------
ax.add_patch(FancyBboxPatch((0.3, 0.35), 14.9, 3.35,
                            boxstyle="round,pad=0.08,rounding_size=0.2",
                            facecolor="#f7f7f9", edgecolor=MUTED, linewidth=1))
ax.text(0.62, 3.50, "EVALUATION  ·  24 cases × 3 conditions, plus a top-k ablation",
        fontsize=9, fontweight="bold", color=INK)
EY = 1.45
box(0.75, EY, 4.3, "Deterministic metrics", ["retrieval hit · citation validity",
                                             "citation coverage · verdict vs key",
                                             "contradictions · format · latency"], edge=GREEN)
box(5.4, EY, 3.6, "LLM judge", ["gemma-4-12b, temperature 0",
                                "groundedness + completeness",
                                "different family, 4× size"], edge=GOLD)
box(9.35, EY, 2.6, "Human review", ["spot-check queue", "flagged cases"], edge=ACCENT)
box(12.3, EY, 2.5, "Comparison", ["baseline vs M7 vs M8", "improvement table"], edge=INK)
EMID = EY + 0.75
for x1, x2 in ((5.05, 5.4), (9.0, 9.35), (11.95, 12.3)):
    arrow(x1, EMID, x2, EMID, color=MUTED)

box(0.75, 0.55, 14.05,
    "CONDITIONS   baseline: no retrieval  ·  Module 7: k=3, v1 prompt  ·  Module 8: adaptive k, v2 prompt",
    face="white", edge=INK, tsize=9.2, h=0.62)
arrow(7.75, 4.05, 7.75, 3.70, color=MUTED, ls="--")

ax.set_title("System architecture — local SLM + RAG scope review assistant",
             fontsize=13, fontweight="bold", color=INK, pad=14)
plt.savefig(OUT, dpi=170, bbox_inches="tight", facecolor="white")
print("saved", OUT)
