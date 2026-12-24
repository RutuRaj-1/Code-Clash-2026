"""Structured document extractors (HTML, PDF, JSON dataset) with field-level evidence."""

import io
import json
import re
from typing import Any, Dict, List, Optional

from bs4 import BeautifulSoup
from pydantic import BaseModel, Field
from pypdf import PdfReader


class FieldEvidence(BaseModel):
    """Provenance record tying an extracted field back to a verified source snapshot."""

    field_name: str
    extracted_value: str
    source_url: str
    source_version_id: str
    content_sha256: str
    snippet: str = Field(..., max_length=500)


class ExtractedDocument(BaseModel):
    """Normalized intermediate output from HTML, PDF, or JSON source extraction."""

    title: str
    summary: str
    raw_text_preview: str
    metadata: Dict[str, Any] = Field(default_factory=dict)
    evidences: List[FieldEvidence] = Field(default_factory=list)


def _clean_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def extract_html(
    raw_bytes: bytes,
    *,
    source_url: str,
    source_version_id: str,
    content_sha256: str,
) -> ExtractedDocument:
    """Extract title, summary, and field-level evidence from official HTML."""
    soup = BeautifulSoup(raw_bytes, "html.parser")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()

    title_tag = soup.find("h1") or soup.find("title")
    title = _clean_whitespace(title_tag.get_text(" ")) if title_tag else "Untitled Official Page"

    paragraphs = [
        _clean_whitespace(p.get_text(" "))
        for p in soup.find_all(["p", "li"])
        if _clean_whitespace(p.get_text(" "))
    ]
    summary = paragraphs[0][:400] if paragraphs else title
    preview = " ".join(paragraphs)[:1200]

    evidences = [
        FieldEvidence(
            field_name="title",
            extracted_value=title,
            source_url=source_url,
            source_version_id=source_version_id,
            content_sha256=content_sha256,
            snippet=title[:500],
        ),
        FieldEvidence(
            field_name="summary",
            extracted_value=summary,
            source_url=source_url,
            source_version_id=source_version_id,
            content_sha256=content_sha256,
            snippet=summary[:500],
        ),
    ]
    return ExtractedDocument(
        title=title,
        summary=summary,
        raw_text_preview=preview,
        evidences=evidences,
    )


def extract_pdf(
    raw_bytes: bytes,
    *,
    source_url: str,
    source_version_id: str,
    content_sha256: str,
) -> ExtractedDocument:
    """Extract text and field-level evidence from an official PDF."""
    reader = PdfReader(io.BytesIO(raw_bytes))
    pages_text: List[str] = []
    for page in reader.pages[:10]:
        text = _clean_whitespace(page.extract_text() or "")
        if text:
            pages_text.append(text)

    combined = " ".join(pages_text)
    first_line = combined[:140] if combined else "Untitled Official PDF"
    summary = combined[:400] if combined else first_line

    evidences = [
        FieldEvidence(
            field_name="title",
            extracted_value=first_line,
            source_url=source_url,
            source_version_id=source_version_id,
            content_sha256=content_sha256,
            snippet=first_line[:500],
        ),
        FieldEvidence(
            field_name="summary",
            extracted_value=summary,
            source_url=source_url,
            source_version_id=source_version_id,
            content_sha256=content_sha256,
            snippet=summary[:500],
        ),
    ]
    return ExtractedDocument(
        title=first_line,
        summary=summary,
        raw_text_preview=combined[:1200],
        metadata={"page_count": len(reader.pages)},
        evidences=evidences,
    )


def extract_json_dataset(
    raw_bytes: bytes,
    *,
    source_url: str,
    source_version_id: str,
    content_sha256: str,
) -> ExtractedDocument:
    """Extract structured fields from a public government JSON dataset."""
    payload = json.loads(raw_bytes.decode("utf-8"))
    record = payload[0] if isinstance(payload, list) and payload else payload
    if not isinstance(record, dict):
        record = {"value": str(record)}

    title = _clean_whitespace(str(record.get("title") or record.get("name") or "Official Dataset Record"))
    summary = _clean_whitespace(str(record.get("summary") or record.get("description") or title))[:400]

    evidences = [
        FieldEvidence(
            field_name="title",
            extracted_value=title,
            source_url=source_url,
            source_version_id=source_version_id,
            content_sha256=content_sha256,
            snippet=title[:500],
        ),
        FieldEvidence(
            field_name="summary",
            extracted_value=summary,
            source_url=source_url,
            source_version_id=source_version_id,
            content_sha256=content_sha256,
            snippet=summary[:500],
        ),
    ]
    return ExtractedDocument(
        title=title,
        summary=summary,
        raw_text_preview=json.dumps(record, ensure_ascii=False)[:1200],
        metadata=record,
        evidences=evidences,
    )


def extract_by_content_type(
    raw_bytes: bytes,
    *,
    content_type: str,
    source_url: str,
    source_version_id: str,
    content_sha256: str,
    source_type: Optional[str] = None,
) -> ExtractedDocument:
    """Dispatch extraction based on content-type or manifest source_type."""
    ct = content_type.lower()
    if "application/pdf" in ct or source_url.lower().endswith(".pdf"):
        return extract_pdf(
            raw_bytes,
            source_url=source_url,
            source_version_id=source_version_id,
            content_sha256=content_sha256,
        )
    if "application/json" in ct or source_type == "dataset" or source_url.lower().endswith(".json"):
        return extract_json_dataset(
            raw_bytes,
            source_url=source_url,
            source_version_id=source_version_id,
            content_sha256=content_sha256,
        )
    return extract_html(
        raw_bytes,
        source_url=source_url,
        source_version_id=source_version_id,
        content_sha256=content_sha256,
    )
