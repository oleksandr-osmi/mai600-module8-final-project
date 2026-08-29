"""Render images/pipeline_diagram.png in the Module 7 required framing.

Input -> Processing -> Model / Retrieval -> Output -> Evaluation
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUT = PROJECT_ROOT / "images" / "pipeline_diagram.png"
OUT.parent.mkdir(exist_ok=True)

INK = "#1d2530"
MUTED = "#4a5866"
ACCENT = "#2f6f8f"
GOLD = "#8a6d3b"
RED = "#b0424c"

STAGES = [
    ("INPUT", "#e8f1f5", [
        "Project manager question",
        '"Is this request in scope?"',
        "17 evaluation test cases",
        "3 added for Module 7",
    ]),
    ("PROCESSING", "#f6f1e7", [
        "9 fictional policy docs",
        "split on ## headings",
        "73 sections -> 74 chunks",
        "120 words / 30 overlap",
        "local embeddings, L2-norm",
    ]),
    ("RETRIEVAL + MODEL", "#e8f1f5", [
        "FAISS IndexFlatIP",
        "cosine, top-k = 3",
        "cited prompt assembly",
        "local SLM ministral-3-3b",
        "LM Studio :1234",
    ]),
    ("OUTPUT", "#f6f1e7", [
        "Scope Review Card",
        "Verdict / Evidence /",
        "Handling Path / Missing /",
        "Source Citation [n]",
        "-> human PM approves",
    ]),
    ("EVALUATION", "#e8f1f5", [
        "retrieval hit rate @3 / @5",
        "citation accuracy 1-5",
        "groundedness 1-5",
        "completeness 1-5",
        "verdict vs answer key",
        "latency + tokens/sec",
    ]),
]

fig, ax = plt.subplots(figsize=(15.5, 8.6))
ax.set_xlim(0, 15.5)
ax.set_ylim(0, 8.6)
ax.axis("off")

box_w, gap = 2.55, 0.38
x0, y0, box_h = 0.35, 3.05, 2.95

for i, (title, face, lines) in enumerate(STAGES):
    x = x0 + i * (box_w + gap)
    ax.add_patch(FancyBboxPatch((x, y0), box_w, box_h,
                                boxstyle="round,pad=0.1,rounding_size=0.18",
                                facecolor=face, edgecolor=INK, linewidth=1.4))
    ax.text(x + box_w / 2, y0 + box_h - 0.34, title, ha="center", va="center",
            fontsize=10.5, fontweight="bold", color=INK)
    ax.plot([x + 0.25, x + box_w - 0.25], [y0 + box_h - 0.62] * 2,
            color=MUTED, linewidth=0.8)
    for j, line in enumerate(lines):
        ax.text(x + box_w / 2, y0 + box_h - 0.95 - j * 0.36, line,
                ha="center", va="center", fontsize=8.3, color=MUTED)
    if i < len(STAGES) - 1:
        ax.add_patch(FancyArrowPatch(
            (x + box_w + 0.04, y0 + box_h / 2), (x + box_w + gap - 0.04, y0 + box_h / 2),
            arrowstyle="-|>", mutation_scale=15, linewidth=1.6, color=ACCENT))

# baseline comparison lane
ax.add_patch(FancyBboxPatch((0.35, 1.62), 12.45, 0.98,
                            boxstyle="round,pad=0.1,rounding_size=0.18",
                            facecolor="white", edgecolor=RED, linewidth=1.4))
ax.text(6.55, 2.30, "BASELINE CONDITION  ·  identical model, identical card prompt, retrieval step removed",
        ha="center", va="center", fontsize=9.6, fontweight="bold", color=RED)
ax.text(6.55, 1.94, "isolates one variable, so any measured difference is attributable to retrieval and not to the model or the prompt",
        ha="center", va="center", fontsize=8.3, color=MUTED)
ax.add_patch(FancyArrowPatch((12.85, 2.11), (13.35, 3.03),
                             arrowstyle="-|>", mutation_scale=15, linewidth=1.5, color=RED))

# portability lane
ax.add_patch(FancyBboxPatch((0.35, 0.35), 14.27, 0.95,
                            boxstyle="round,pad=0.1,rounding_size=0.18",
                            facecolor="#f7f7f9", edgecolor=MUTED, linewidth=1.1))
ax.text(0.75, 1.02, "PORTABLE BACKENDS  ·  resolved once at run time so the notebook runs anywhere",
        fontsize=9, fontweight="bold", color=INK)
ax.text(0.75, 0.63,
        "embeddings:  LM Studio  ->  sentence-transformers  ->  TF-IDF          "
        "generation:  LM Studio  ->  Ollama  ->  extractive template (labelled, not a language model)",
        fontsize=8.4, color=MUTED)

# judge callout
ax.add_patch(FancyBboxPatch((10.20, 6.60), 4.40, 1.60,
                            boxstyle="round,pad=0.1,rounding_size=0.18",
                            facecolor="white", edgecolor=GOLD, linewidth=1.4))
ax.text(12.40, 7.94, "AUTOMATED JUDGE", ha="center", fontsize=9.4,
        fontweight="bold", color=GOLD)
for j, line in enumerate([
    "gemma-4-12b, temperature 0",
    "different family + 4x size",
    "scores against answer key",
    "human spot-check on flags",
]):
    ax.text(12.40, 7.60 - j * 0.30, line, ha="center", fontsize=8.2, color=MUTED)
ax.add_patch(FancyArrowPatch((12.90, 6.60), (13.35, 6.02),
                             arrowstyle="-|>", mutation_scale=14, linewidth=1.4,
                             color=GOLD, linestyle="--"))

ax.set_title("Module 7 prototype pipeline — Northline Web Studio scope review assistant",
             fontsize=13, fontweight="bold", color=INK, pad=16)

plt.savefig(OUT, dpi=170, bbox_inches="tight", facecolor="white")
print("saved", OUT)
