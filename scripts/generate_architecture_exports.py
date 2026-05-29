#!/usr/bin/env python3
"""
Generate architecture docs: MD (source), PDF, PPT, PNG diagrams.
Run from repo root: python scripts/generate_architecture_exports.py
"""
from __future__ import annotations

import shutil
import sys
import textwrap
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ARCH = REPO / "docs" / "architecture"
SRC_MD = ARCH / "EDGE_READER_FULLSTACK_INTEGRATION.md"
OUT = ARCH / "exports"


def _ensure_out() -> Path:
    OUT.mkdir(parents=True, exist_ok=True)
    return OUT


def export_copy_md() -> Path:
    dest = _ensure_out() / "EDGE_READER_FULLSTACK_INTEGRATION.md"
    shutil.copy2(SRC_MD, dest)
    return dest


def export_png_diagrams() -> list[Path]:
    try:
        import matplotlib.pyplot as plt
        from matplotlib.patches import FancyBboxPatch
    except ImportError:
        print("SKIP PNG: pip install matplotlib")
        return []

    out_paths: list[Path] = []
    diagrams = [
        (
            "01_local_runtime",
            [
                ("Browser UI\n:5173", 0.12, 0.55),
                ("webcam3d-backend\n:8010", 0.45, 0.55),
                ("MCP optional\n:8000", 0.78, 0.55),
                ("Local DB / files", 0.45, 0.2),
            ],
            [(0, 1), (0, 3), (1, 3)],
        ),
        (
            "02_full_integration",
            [
                ("React UI", 0.15, 0.75),
                ("D3/Three", 0.35, 0.75),
                (":8010 API", 0.55, 0.75),
                (":8000 MCP", 0.75, 0.75),
                ("DB", 0.45, 0.45),
                ("S3/MinIO", 0.65, 0.45),
                ("EKS/AWS", 0.55, 0.15),
            ],
            [(0, 2), (1, 2), (2, 4), (3, 4), (4, 6), (5, 6)],
        ),
        (
            "03_data_pipeline",
            [
                ("Raw\nappend-only", 0.1, 0.5),
                ("Features\nversioned", 0.32, 0.5),
                ("Metrics", 0.54, 0.5),
                ("Decisions", 0.76, 0.5),
                ("Dashboard", 0.88, 0.5),
            ],
            [(0, 1), (1, 2), (2, 3), (3, 4)],
        ),
        (
            "04_cicd_k8s",
            [
                ("Git", 0.1, 0.5),
                ("CI", 0.28, 0.5),
                ("Docker", 0.46, 0.5),
                ("Registry", 0.64, 0.5),
                ("EKS", 0.82, 0.5),
                ("Monitor", 0.82, 0.2),
            ],
            [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5)],
        ),
        (
            "05_viz_tools",
            [
                ("D3/Grafana\nreal-time", 0.2, 0.6),
                ("Power BI/Tableau\nreporting", 0.5, 0.6),
                ("Python/R\nresearch", 0.8, 0.6),
            ],
            [],
        ),
    ]

    for name, boxes, edges in diagrams:
        fig, ax = plt.subplots(figsize=(12, 6))
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.axis("off")
        ax.set_facecolor("#1b130c")
        fig.patch.set_facecolor("#1b130c")
        coords = []
        for label, x, y in boxes:
            box = FancyBboxPatch(
                (x - 0.08, y - 0.08),
                0.16,
                0.16,
                boxstyle="round,pad=0.02",
                linewidth=1.5,
                edgecolor="#f59e0b",
                facecolor="#3b2818",
            )
            ax.add_patch(box)
            ax.text(x, y, label, ha="center", va="center", fontsize=9, color="#fff7ed", wrap=True)
            coords.append((x, y))
        for i, j in edges:
            x1, y1 = coords[i]
            x2, y2 = coords[j]
            ax.annotate(
                "",
                xy=(x2 - 0.08 if x2 > x1 else x2 + 0.08, y2),
                xytext=(x1 + 0.08 if x2 > x1 else x1 - 0.08, y1),
                arrowprops=dict(arrowstyle="->", color="#fb923c", lw=1.5),
            )
        ax.set_title(name.replace("_", " ").title(), color="#fbbf24", fontsize=14, pad=12)
        p = _ensure_out() / f"{name}.png"
        fig.savefig(p, dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
        plt.close(fig)
        out_paths.append(p)
    return out_paths


def export_ppt() -> Path | None:
    try:
        from pptx import Presentation
        from pptx.util import Inches, Pt
    except ImportError:
        print("SKIP PPT: pip install python-pptx")
        return None

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    slides_data = [
        ("Edge Reader — Full-Stack Architecture", "Demo · DevOps · Data/ML\n" + datetime.now().strftime("%Y-%m-%d")),
        (
            "1) Local runtime (minimum)",
            "UI :5173 → webcam3d-backend :8010 (required)\n"
            "Optional: MCP :8000\n"
            "Fix: .\\scripts\\start_webcam3d_demo.ps1\n"
            "Code: frontend/webcam3d-dashboard, apps/webcam3d-backend",
        ),
        (
            "2) Full integration",
            "Client: React + D3/Three\n"
            "Edge: :8010 mesh API, :8000 unified + MCP, DB, object storage\n"
            "Cloud: ALB → EKS → RDS/S3/CloudWatch",
        ),
        (
            "3) Data pipeline",
            "Raw (append-only) → Features (versioned) → Metrics → Decisions → Dashboard",
        ),
        (
            "4) CI/CD + Kubernetes",
            "Git → CI → Docker → Registry → Helm → EKS → Monitoring/Alerts",
        ),
        (
            "5) Visualization roles",
            "Real-time: D3/Grafana | Reporting: Power BI/Tableau | Research: Python/R",
        ),
        (
            "Execution checklist",
            "1. start_webcam3d_demo.ps1\n2. Check :8010/api/health\n3. Open :5173\n4. Optional: start_unified_backend.py (:8000)",
        ),
    ]

    for title, body in slides_data:
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        tx = slide.shapes.add_textbox(Inches(0.5), Inches(0.4), Inches(12), Inches(1.2))
        tx.text_frame.text = title
        tx.text_frame.paragraphs[0].font.size = Pt(32)
        tx.text_frame.paragraphs[0].font.bold = True
        tb = slide.shapes.add_textbox(Inches(0.5), Inches(1.6), Inches(12), Inches(5))
        tb.text_frame.word_wrap = True
        tb.text_frame.text = body
        for p in tb.text_frame.paragraphs:
            p.font.size = Pt(18)

    for png in sorted(_ensure_out().glob("*.png")):
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        slide.shapes.add_picture(str(png), Inches(0.5), Inches(0.8), width=Inches(12))

    path = _ensure_out() / "EDGE_READER_FULLSTACK_INTEGRATION.pptx"
    prs.save(path)
    return path


def export_pdf() -> Path | None:
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import cm
        from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, PageBreak
    except ImportError:
        print("SKIP PDF: pip install reportlab")
        return None

    path = _ensure_out() / "EDGE_READER_FULLSTACK_INTEGRATION.pdf"
    doc = SimpleDocTemplate(str(path), pagesize=A4, rightMargin=2 * cm, leftMargin=2 * cm)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("Title", parent=styles["Heading1"], fontSize=18, spaceAfter=12)
    body_style = ParagraphStyle("Body", parent=styles["Normal"], fontSize=10, leading=14)

    story: list = []
    story.append(Paragraph("Edge Reader — Full-Stack Integration Architecture", title_style))
    story.append(Paragraph(f"Generated {datetime.now().isoformat(timespec='seconds')}", body_style))
    story.append(Spacer(1, 0.5 * cm))

    sections = [
        ("1) Local runtime", "UI :5173 proxies to webcam3d-backend :8010. MCP :8000 optional. Run start_webcam3d_demo.ps1."),
        ("2) Full integration", "React UI, D3/Three, dual backends, DB, object storage, AWS EKS/RDS/S3."),
        ("3) Data pipeline", "Raw append-only → Features → Metrics → Decisions → Dashboard."),
        ("4) CI/CD", "Ubuntu CI → Docker → ECR → Helm → EKS → Prometheus/Grafana."),
        ("5) Visualization", "D3/Grafana ops; Power BI/Tableau reporting; Python/R research."),
    ]
    for title, text in sections:
        story.append(Paragraph(title, styles["Heading2"]))
        story.append(Paragraph(textwrap.fill(text, 90), body_style))
        story.append(Spacer(1, 0.3 * cm))

    story.append(PageBreak())
    story.append(Paragraph("Diagrams", styles["Heading2"]))
    for png in sorted(_ensure_out().glob("*.png")):
        story.append(Paragraph(png.stem.replace("_", " "), styles["Heading3"]))
        im = Image(str(png), width=16 * cm, height=8 * cm)
        story.append(im)
        story.append(Spacer(1, 0.3 * cm))

    if SRC_MD.exists():
        story.append(PageBreak())
        story.append(Paragraph("Source markdown (excerpt)", styles["Heading2"]))
        excerpt = SRC_MD.read_text(encoding="utf-8")[:8000]
        for line in excerpt.splitlines():
            if line.strip():
                story.append(Paragraph(line.replace("<", "&lt;").replace(">", "&gt;")[:200], body_style))

    doc.build(story)
    return path


def export_drawio_note() -> None:
    drawio_guide = ARCH / "drawio" / "DRAWIO_PASTE_GUIDE.md"
    if drawio_guide.is_file():
        dest = _ensure_out() / "DRAWIO_PASTE_GUIDE.md"
        shutil.copy2(drawio_guide, dest)
        print(f"DRAWIO -> {dest}")
    else:
        print("SKIP DRAWIO: run python scripts/generate_drawio_diagrams.py first")


def export_detailed_images() -> None:
    """Rich PNG/JPEG with per-block descriptions (see generate_architecture_images.py)."""
    import subprocess
    script = REPO / "scripts" / "generate_architecture_images.py"
    if script.is_file():
        subprocess.run([sys.executable, str(script)], check=False, cwd=REPO)


def main() -> None:
    import sys

    if not SRC_MD.exists():
        raise SystemExit(f"Missing source: {SRC_MD}")
    _ensure_out()
    md = export_copy_md()
    export_detailed_images()
    pngs = export_png_diagrams()
    ppt = export_ppt()
    pdf = export_pdf()
    export_drawio_note()
    print(f"MD  -> {md}")
    for p in pngs:
        print(f"PNG -> {p}")
    if ppt:
        print(f"PPT -> {ppt}")
    if pdf:
        print(f"PDF -> {pdf}")
    print(f"\nAll exports in: {OUT}")


if __name__ == "__main__":
    main()
