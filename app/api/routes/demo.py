"""Read-only demo endpoints serving pre-generated reports.

The public demo must work without LLM API keys, so it serves deterministic
report fixtures instead of calling the live agent pipeline (`POST /agent/analyze`).
Fixture JSON files live in `app/data/demo_reports/`; pre-generated executive
PDFs live in `app/data/demo_reports/pdf/{request_id}.pdf`.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from fastapi import APIRouter, HTTPException, Response
from fastapi.responses import FileResponse

from app.schemas.common import MaterialKey
from app.schemas.website_report import WebsiteReportResponse

router = APIRouter(prefix="/demo", tags=["demo"])

_DEMO_DIR = Path(__file__).resolve().parents[2] / "data" / "demo_reports"
_PDF_DIR = _DEMO_DIR / "pdf"


@lru_cache(maxsize=None)
def _load_fixture(material: MaterialKey) -> WebsiteReportResponse:
    path = _DEMO_DIR / f"{material.value}.json"
    if not path.exists():
        raise HTTPException(status_code=404, detail="demo report not found")
    return WebsiteReportResponse.model_validate_json(path.read_text(encoding="utf-8"))


@router.get("/reports/{material}", response_model=WebsiteReportResponse)
def get_demo_report(material: MaterialKey) -> WebsiteReportResponse:
    """Return the pre-generated demo report for one material."""
    return _load_fixture(material)


@router.get("/reports/{material}/executive.pdf")
def get_demo_executive_pdf(material: MaterialKey, inline: bool = True) -> Response:
    """Return the pre-generated executive PDF for one material's demo report."""
    report = _load_fixture(material)
    pdf_path = _PDF_DIR / f"{report.request_id}.pdf"
    if not pdf_path.exists():
        raise HTTPException(status_code=404, detail="demo pdf not found")
    if inline:
        return FileResponse(
            pdf_path,
            media_type="application/pdf",
            headers={"Content-Disposition": f'inline; filename="{report.executive_pdf.file_name}"'},
        )
    return FileResponse(
        pdf_path,
        media_type="application/pdf",
        filename=report.executive_pdf.file_name,
        content_disposition_type="attachment",
    )


def demo_fixture_ids() -> dict[str, str]:
    """Mapping of material slug -> demo request_id (used by scripts/tests)."""
    ids: dict[str, str] = {}
    for path in sorted(_DEMO_DIR.glob("*.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        ids[path.stem] = payload["request_id"]
    return ids
