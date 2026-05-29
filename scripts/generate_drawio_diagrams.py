#!/usr/bin/env python3
"""
Generate diagrams.net (draw.io) import files from architecture Mermaid.

Outputs:
  docs/architecture/drawio/*.drawio     — open in https://app.diagrams.net/
  docs/architecture/drawio/*_mxgraph.xml — paste via Extras → Edit Diagram
  docs/architecture/drawio/*.mmd        — Arrange → Insert → Advanced → Mermaid
  docs/architecture/drawio/DRAWIO_PASTE_GUIDE.md — copy-paste URLs & instructions

Run: python scripts/generate_drawio_diagrams.py
"""
from __future__ import annotations

import html
import urllib.parse
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
OUT = REPO / "docs" / "architecture" / "drawio"

# Mermaid tuned for diagrams.net (LR/TB, \\n in node labels)
DIAGRAMS: dict[str, tuple[str, str, int, int]] = {
    "01_local_runtime": (
        "01 — Local runtime (minimum)",
        """flowchart LR
    UI["Browser UI\\n:5173 / :5175"] -->|"HTTP /api/*"| BE["webcam3d-backend\\n:8010"]
    UI -->|"WebSocket"| BE
    UI -. "optional" .-> MCP["MCP / Platform API\\n:8000"]
    BE --> DB[("Local DB / files / cache")]""",
        520,
        200,
    ),
    "02_full_integration": (
        "02 — Full integration (Frontend + Backend + MCP + DB + AWS)",
        """flowchart TB
    subgraph Client["Client"]
      UI["React/Vite\\nwebcam3d-dashboard"]
      D3["D3.js / Three.js"]
    end
    subgraph Edge["Edge (local)"]
      BE["webcam3d-backend\\n:8010"]
      MCP["Unified API + MCP\\n:8000"]
      DB[("PostgreSQL / SQLite")]
      OBJ[("MinIO / local files")]
    end
    subgraph AWS["Cloud AWS"]
      ALB["ALB / API Gateway"]
      EKS["EKS Kubernetes"]
      RDS[("RDS")]
      S3[("S3 Data Lake")]
      CW["CloudWatch / Grafana"]
    end
    UI --> BE
    UI --> D3
    UI -.-> MCP
    BE --> DB
    BE --> OBJ
    MCP --> DB
    BE <--> ALB
    ALB --> EKS
    EKS --> RDS
    EKS --> S3
    EKS --> CW""",
        620,
        480,
    ),
    "03_data_pipeline": (
        "03 — Data pipeline (Raw ≠ Features ≠ Metrics ≠ Decisions)",
        """flowchart LR
    RAW["Raw video/frames\\nappend-only"] --> FEAT["Feature store\\nversioned"]
    FEAT --> MET["Metrics layer\\naggregations"]
    MET --> DEC["Decisions\\nalerts / actions"]
    DEC --> DASH["Dashboard + ops"]""",
        640,
        160,
    ),
    "04_cicd_k8s": (
        "04 — CI/CD + Docker + Kubernetes",
        """flowchart LR
    GIT["GitHub / GitLab"] --> CI["CI Pipeline\\nlint / test / security"]
    CI --> IMG["Docker Build & Tag"]
    IMG --> REG["Container Registry\\nECR / GHCR"]
    REG --> CD["CD Pipeline\\nHelm / Kustomize"]
    CD --> K8S["EKS / Kubernetes"]
    K8S --> MON["Monitoring\\nPrometheus / Grafana / CloudWatch"]
    MON --> ALERT["Alerting\\nSlack / Email / PagerDuty"]""",
        720,
        180,
    ),
    "05_viz_tools": (
        "05 — Visualization & analytics roles",
        """flowchart LR
    D3["D3.js / Grafana\\nreal-time ops"] --> OPS["Operations dashboard"]
    PBI["Power BI / Tableau\\nexecutive KPI"] --> MGT["Management reporting"]
    PY["Python / R notebooks\\nexperiments & ML"] --> RND["Research / modeling"]""",
        680,
        160,
    ),
    "06_multi_camera_stitch": (
        "06 — Multi-camera stitch → 3D (real config)",
        """flowchart LR
    CAM["Camera images\\nreal capture"] --> CFG["config/\\nhomo + stitch JSON"]
    CFG --> ST["2D panorama stitch"]
    ST --> MESH["Height mesh\\nOpen3D"]
    MESH --> BL["Blender export\\nGLB / OBJ / FBX"]""",
        600,
        160,
    ),
}


def _escape_mx_value(mermaid: str) -> str:
    return (
        mermaid.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("\n", "&#10;")
    )


def mxgraph_model(mermaid: str, width: int, height: int) -> str:
    """Single-cell Mermaid diagram (same pattern as diagrams.net paste)."""
    value = _escape_mx_value(mermaid)
    return f"""<mxGraphModel dx="1200" dy="800" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="850" pageHeight="1100" math="0" shadow="0">
  <root>
    <mxCell id="0"/>
    <mxCell id="1" parent="0"/>
    <mxCell id="2" value="{value}" style="text;whiteSpace=wrap;html=1;align=left;verticalAlign=top;spacingLeft=8;spacingTop=8;fontFamily=Helvetica;fontSize=12;" vertex="1" parent="1">
      <mxGeometry x="40" y="40" width="{width}" height="{height}" as="geometry"/>
    </mxCell>
  </root>
</mxGraphModel>"""


def drawio_file(name: str, title: str, mermaid: str, width: int, height: int) -> str:
    model = mxgraph_model(mermaid, width, height)
    return f"""<mxfile host="app.diagrams.net" modified="1" agent="edge-reader" version="22.1.0" type="device">
  <diagram id="{name}" name="{html.escape(title)}">
    {model}
  </diagram>
</mxfile>
"""


def diagrams_net_url(mx_model: str) -> str:
    encoded = urllib.parse.quote(mx_model, safe="")
    return f"https://app.diagrams.net/#create?type=embed&mxGraphModel={encoded}"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    guide_lines = [
        "# diagrams.net import guide",
        "",
        "Open [diagrams.net](https://app.diagrams.net/) and use any method below.",
        "",
        "## Method A — Open `.drawio` file (recommended)",
        "",
        "1. **File → Open from → Device**",
        "2. Pick a file from `docs/architecture/drawio/`",
        "",
        "## Method B — Insert Mermaid",
        "",
        "1. **Arrange → Insert → Advanced → Mermaid**",
        "2. Paste contents of the matching `.mmd` file",
        "3. Click **Insert**",
        "",
        "## Method C — Paste XML (Extras → Edit Diagram)",
        "",
        "1. **Extras → Edit Diagram**",
        "2. Replace all text with the contents of `*_mxgraph.xml`",
        "3. **Save**",
        "",
        "Same format as copying encoded `mxGraphModel` into the editor.",
        "",
        "## Method D — One-click create URL",
        "",
        "Click a link below (opens diagrams.net with the diagram loaded):",
        "",
    ]

    for key, (title, mermaid, w, h) in DIAGRAMS.items():
        model = mxgraph_model(mermaid, w, h)
        (OUT / f"{key}.drawio").write_text(drawio_file(key, title, mermaid, w, h), encoding="utf-8")
        (OUT / f"{key}_mxgraph.xml").write_text(model, encoding="utf-8")
        (OUT / f"{key}.mmd").write_text(mermaid.strip() + "\n", encoding="utf-8")
        url = diagrams_net_url(model)
        guide_lines.append(f"### {title}")
        guide_lines.append(f"- File: `{key}.drawio` | Mermaid: `{key}.mmd` | XML: `{key}_mxgraph.xml`")
        guide_lines.append(f"- [Open in diagrams.net]({url})")
        guide_lines.append("")

    guide_lines.extend(
        [
            "## Encoded mxGraphModel (CI/CD example — copy fragment)",
            "",
            "Paste this after `https://app.diagrams.net/#create?type=embed&mxGraphModel=`",
            "or use **Extras → Edit Diagram** with decoded XML from `04_cicd_k8s_mxgraph.xml`.",
            "",
            "```",
            urllib.parse.quote(mxgraph_model(DIAGRAMS["04_cicd_k8s"][1], DIAGRAMS["04_cicd_k8s"][2], DIAGRAMS["04_cicd_k8s"][3]), safe="")[:200] + "...",
            "```",
            "",
            "## Regenerate",
            "",
            "```powershell",
            "python scripts/generate_drawio_diagrams.py",
            "```",
            "",
        ]
    )

    (OUT / "DRAWIO_PASTE_GUIDE.md").write_text("\n".join(guide_lines), encoding="utf-8")
    print(f"Wrote {len(DIAGRAMS)} diagrams to {OUT}")
    print(f"Guide: {OUT / 'DRAWIO_PASTE_GUIDE.md'}")


if __name__ == "__main__":
    main()
