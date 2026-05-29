#!/usr/bin/env python3
"""
Export architecture diagrams as PNG + JPEG with full labels:
what each block does, relations, start → end endpoints.

Run: python scripts/generate_architecture_images.py
"""
from __future__ import annotations

from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
OUT = REPO / "docs" / "architecture" / "exports"

# (title, subtitle, nodes, edges)
# node: (id, x, y, w, h, title, description)
# edge: (from_idx, to_idx, label)

DETAILED_DIAGRAMS = [
    (
        "01_local_runtime",
        "01 — Local runtime (minimum)",
        "Start: browser UI  →  End: persisted files/cache on edge",
        [
            (0, 0.08, 0.55, 0.14, 0.22, "Browser UI", ":5173 / :5175\nReact/Vite dashboard\nProxies /api → 8010"),
            (1, 0.38, 0.55, 0.14, 0.22, "webcam3d-backend", ":8010\nFace mesh, upload,\nreconstruct, MCP cmds"),
            (2, 0.68, 0.55, 0.14, 0.22, "MCP / Platform", ":8000 (optional)\nDevices, RAG,\nJSON-RPC tools"),
            (3, 0.38, 0.18, 0.14, 0.18, "Local storage", "SQLite/Postgres\nmesh & video files"),
        ],
        [(0, 1, "HTTP /api"), (0, 1, "WebSocket"), (0, 2, "optional"), (1, 3, "read/write")],
    ),
    (
        "02_full_integration",
        "02 — Full integration",
        "Start: operator UI  →  End: cloud observability & data lake",
        [
            (0, 0.12, 0.82, 0.11, 0.14, "React UI", "Dashboards,\nupload, 3D view"),
            (1, 0.28, 0.82, 0.11, 0.14, "D3 / Three.js", "Live charts &\nmesh preview"),
            (2, 0.48, 0.82, 0.11, 0.14, ":8010 API", "Webcam3D\nmesh pipeline"),
            (3, 0.68, 0.82, 0.11, 0.14, ":8000 API", "Unified +\nMCP bridge"),
            (4, 0.40, 0.52, 0.11, 0.14, "Database", "PostgreSQL /\nSQLite"),
            (5, 0.60, 0.52, 0.11, 0.14, "Object store", "MinIO / local\nPLY/OBJ/GLB"),
            (6, 0.40, 0.22, 0.11, 0.14, "ALB / Gateway", "Public ingress"),
            (7, 0.55, 0.22, 0.11, 0.14, "EKS", "K8s workloads"),
            (8, 0.70, 0.22, 0.11, 0.14, "RDS + S3", "DB + data lake"),
            (9, 0.85, 0.22, 0.10, 0.14, "CloudWatch", "Logs & metrics"),
        ],
        [
            (0, 2, ""), (1, 2, ""), (0, 3, "opt"), (2, 4, ""), (2, 5, ""),
            (3, 4, ""), (2, 6, "sync"), (6, 7, ""), (7, 8, ""), (7, 9, ""),
        ],
    ),
    (
        "03_data_pipeline",
        "03 — Data pipeline",
        "Start: raw capture  →  End: operator actions on dashboard",
        [
            (0, 0.08, 0.5, 0.12, 0.2, "Raw layer", "Video/frames\nappend-only\nnever mutate"),
            (1, 0.28, 0.5, 0.12, 0.2, "Features", "Versioned\nlandmarks,\nembeddings"),
            (2, 0.48, 0.5, 0.12, 0.2, "Metrics", "Aggregates,\nKPIs, stats"),
            (3, 0.68, 0.5, 0.12, 0.2, "Decisions", "Alerts, QC,\nrecommendations"),
            (4, 0.88, 0.5, 0.10, 0.2, "Dashboard", "UI + ops\nendpoints"),
        ],
        [(0, 1, "extract"), (1, 2, "derive"), (2, 3, "rules/ML"), (3, 4, "act")],
    ),
    (
        "04_cicd_k8s",
        "04 — CI/CD + Docker + Kubernetes",
        "Start: git push  →  End: on-call alerts",
        [
            (0, 0.06, 0.52, 0.11, 0.24, "GitHub / GitLab", "Source repo\nPush / PR triggers\nworkflow"),
            (1, 0.20, 0.52, 0.11, 0.24, "CI Pipeline", "Ubuntu runner\nlint · test ·\nsecurity scan"),
            (2, 0.34, 0.52, 0.11, 0.24, "Docker Build", "Build image\nTag version\nimmutable artifact"),
            (3, 0.48, 0.52, 0.11, 0.24, "Registry", "ECR / GHCR\nStore container\nimages"),
            (4, 0.62, 0.52, 0.11, 0.24, "CD Pipeline", "Helm / Kustomize\nDeploy manifests\nto cluster"),
            (5, 0.76, 0.52, 0.11, 0.24, "EKS / K8s", "Run API pods\nServices & ingress\nhealth probes"),
            (6, 0.90, 0.52, 0.10, 0.24, "Monitoring", "Prometheus\nGrafana\nCloudWatch"),
            (7, 0.90, 0.18, 0.10, 0.2, "Alerting", "Slack · Email\nPagerDuty\nSLO breaches"),
        ],
        [
            (0, 1, "trigger"),
            (1, 2, "artifact"),
            (2, 3, "push"),
            (3, 4, "promote"),
            (4, 5, "deploy"),
            (5, 6, "telemetry"),
            (6, 7, "notify"),
        ],
    ),
    (
        "05_viz_tools",
        "05 — Visualization & analytics",
        "Three parallel consumers of the same platform data",
        [
            (0, 0.18, 0.55, 0.14, 0.22, "D3 / Grafana", "Real-time ops\nCustom interaction\nLive API metrics"),
            (1, 0.50, 0.55, 0.14, 0.22, "Power BI / Tableau", "Executive KPI\nSelf-service BI\nCurated RDS/S3"),
            (2, 0.82, 0.55, 0.14, 0.22, "Python / R", "Experiments\nAnomaly detection\nModel validation"),
        ],
        [],
    ),
    (
        "06_multi_camera_stitch",
        "06 — Multi-camera → 3D",
        "Start: camera images  →  End: Blender GLB/OBJ export",
        [
            (0, 0.08, 0.5, 0.12, 0.22, "Camera images", "Real capture\nlamp01…lamp05\nmulti-view"),
            (1, 0.28, 0.5, 0.12, 0.22, "Config JSON", "homo_params\nstitch_params\ncalibrated"),
            (2, 0.48, 0.5, 0.12, 0.22, "2D stitch", "Panorama\nhomography chain\nno mock data"),
            (3, 0.68, 0.5, 0.12, 0.22, "Height mesh", "Open3D grid\nfrom panorama\nintensity"),
            (4, 0.88, 0.5, 0.10, 0.22, "Blender export", "GLB · OBJ · FBX\nrefine & deliver\nto 3D tools"),
        ],
        [(0, 1, "calibrate"), (1, 2, "warp"), (2, 3, "extrude"), (3, 4, "export")],
    ),
]


def render_diagram(
    name: str,
    title: str,
    subtitle: str,
    nodes: list,
    edges: list,
    out_dir: Path,
) -> tuple[Path, Path]:
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

    n = len(nodes)
    fig_w = max(14, n * 1.8)
    fig, ax = plt.subplots(figsize=(fig_w, 7))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    bg = "#1b130c"
    ax.set_facecolor(bg)
    fig.patch.set_facecolor(bg)

    ax.text(0.5, 0.96, title, ha="center", va="top", fontsize=16, fontweight="bold", color="#fbbf24")
    ax.text(0.5, 0.91, subtitle, ha="center", va="top", fontsize=10, color="#fcd34d", style="italic")

    coords: list[tuple[float, float]] = []
    for _id, x, y, w, h, ntitle, desc in nodes:
        box = FancyBboxPatch(
            (x - w / 2, y - h / 2),
            w,
            h,
            boxstyle="round,pad=0.012,rounding_size=0.02",
            linewidth=1.8,
            edgecolor="#f59e0b",
            facecolor="#3b2818",
        )
        ax.add_patch(box)
        label = f"{ntitle}\n{desc}"
        ax.text(x, y, label, ha="center", va="center", fontsize=8, color="#fff7ed", linespacing=1.25)
        coords.append((x, y))

    for i, j, elabel in edges:
        x1, y1 = coords[i]
        x2, y2 = coords[j]
        dx = x2 - x1
        shrink = 0.06
        start = (x1 + shrink * dx, y1 + shrink * (y2 - y1) * 0.3)
        end = (x2 - shrink * dx, y2 - shrink * (y2 - y1) * 0.3)
        arrow = FancyArrowPatch(
            start,
            end,
            arrowstyle="-|>",
            mutation_scale=14,
            linewidth=1.6,
            color="#fb923c",
        )
        ax.add_patch(arrow)
        if elabel:
            mx, my = (start[0] + end[0]) / 2, (start[1] + end[1]) / 2 + 0.04
            ax.text(mx, my, elabel, ha="center", fontsize=7, color="#fdba74")

    png = out_dir / f"{name}.png"
    jpg = out_dir / f"{name}.jpg"
    fig.savefig(png, dpi=200, bbox_inches="tight", facecolor=bg)
    fig.savefig(jpg, dpi=200, bbox_inches="tight", facecolor=bg, format="jpg")
    plt.close(fig)
    return png, jpg


def export_index_html(paths: list[tuple[str, Path, Path]]) -> Path:
    lines = [
        "<!DOCTYPE html><html><head><meta charset='utf-8'>",
        "<title>Edge Reader Architecture Diagrams</title>",
        "<style>body{font-family:sans-serif;background:#1b130c;color:#fff7ed;padding:24px}",
        "img{max-width:100%;border:1px solid #92400e;border-radius:8px;margin:12px 0}",
        "h2{color:#fbbf24}</style></head><body>",
        "<h1>Architecture diagrams (start → end)</h1>",
    ]
    for name, png, jpg in paths:
        lines.append(f"<h2>{name}</h2>")
        lines.append(f'<p><a href="{png.name}">PNG</a> · <a href="{jpg.name}">JPEG</a></p>')
        lines.append(f'<img src="{png.name}" alt="{name}"/>')
    lines.append("</body></html>")
    idx = OUT / "index.html"
    idx.write_text("\n".join(lines), encoding="utf-8")
    return idx


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    results: list[tuple[str, Path, Path]] = []
    for item in DETAILED_DIAGRAMS:
        name, title, subtitle, nodes, edges = item
        png, jpg = render_diagram(name, title, subtitle, nodes, edges, OUT)
        results.append((title, png, jpg))
        print(f"PNG  -> {png}")
        print(f"JPEG -> {jpg}")

    idx = export_index_html(results)
    print(f"HTML -> {idx}")
    print(f"\nAll images in: {OUT}")


if __name__ == "__main__":
    main()
