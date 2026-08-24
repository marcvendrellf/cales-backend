"""One-off script: pre-generate executive PDFs for the demo report fixtures.

Reads each fixture in `app/data/demo_reports/{material}.json`, adapts the
website report payload to the AnalyzeResponse schema the PDF renderer expects,
and writes `app/data/demo_reports/pdf/{request_id}.pdf`.

Usage (from backend/):
    .venv/bin/python scripts/generate_demo_pdfs.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

DEMO_DIR = Path(__file__).resolve().parents[1] / "app" / "data" / "demo_reports"
PDF_DIR = DEMO_DIR / "pdf"

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.reports import render_executive_pdf  # noqa: E402
from app.schemas.analyze_response import AnalyzeResponse, AuditTrail, DataQuality  # noqa: E402


def fixture_to_analyze_response(payload: dict) -> AnalyzeResponse:
    report = payload["report_json"]
    evidence = report.get("evidence", [])
    forecast = report["forecast"]

    # WebsiteReportResponse price paths omit fields the AnalyzeResponse schema
    # requires; fill them from the top-level forecast corridor.
    direction_map = {
        "base_case": "neutral" if forecast["direction"] == "flat" else (
            "upward_price_pressure" if forecast["direction"] == "upward" else "downward_price_pressure"
        ),
        "worst_case": "upward_price_pressure",
        "relief_case": "downward_price_pressure",
    }
    price_paths = [
        {
            **path,
            "direction": direction_map[path["id"]],
            "range_low_pct": forecast["range_low_pct"],
            "range_high_pct": forecast["range_high_pct"],
        }
        for path in report["price_paths"]
    ]

    return AnalyzeResponse(
        schema_version=report.get("schema_version", "1.0"),
        analysis_type=report.get("analysis_type", "base_case"),
        material=report["material"],
        generated_at=report["generated_at"],
        horizon_days=report["horizon_days"],
        horizon_label=report["horizon_label"],
        recommendation=report["recommendation"],
        market_context={**report["market_context"], "context_used": {}},
        forecast=report["forecast"],
        reasoning_chain=[],
        drivers=report["drivers"],
        price_paths=price_paths,
        evidence=report["evidence"],
        what_would_change_the_recommendation=[],
        what_to_monitor=report["what_to_monitor"],
        affected_places=report.get("affected_places", []),
        limitations=["Pre-generated demo report; deterministic fixture data."],
        audit_trail=AuditTrail(
            tools_called=[],
            data_quality=DataQuality(
                price_data_available=report["market_context"].get("spot_price") is not None,
                warehouse_data_available=report["market_context"].get("warehouse_fill_pct") is not None,
                external_news_available=len(evidence) > 0,
                source_urls_available=any(e.get("url") for e in evidence),
            ),
        ),
    )


def main() -> None:
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    for path in sorted(DEMO_DIR.glob("*.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        request_id = payload["request_id"]
        resp = fixture_to_analyze_response(payload)
        pdf_bytes = render_executive_pdf(resp)
        out = PDF_DIR / f"{request_id}.pdf"
        out.write_bytes(pdf_bytes)
        payload["executive_pdf"]["size_bytes"] = len(pdf_bytes)
        path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        print(f"{path.stem}: wrote {out.name} ({len(pdf_bytes)} bytes)")


if __name__ == "__main__":
    main()
