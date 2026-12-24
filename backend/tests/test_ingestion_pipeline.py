"""Tests for source ingestion, robots/CAPTCHA respect, extraction, dedup, and CLIs."""

import json
from pathlib import Path
from typing import Dict

import httpx

from app.ingestion.extractors import extract_json_dataset, extract_pdf
from app.ingestion.fetcher import SafeHttpFetcher
from app.ingestion.manifest import SourceManifest, SourceManifestEntry, is_url_allowlisted
from app.ingestion.pipeline import build_coverage_report, run_manifest_ingestion
from app.schemas.catalogue import LifecycleStatus


def _build_mock_transport(routes: Dict[str, httpx.Response]) -> httpx.MockTransport:
    def _handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if url in routes:
            return routes[url]
        return httpx.Response(status_code=404, text="Not Found")

    return httpx.MockTransport(_handler)


def test_allowlist_and_fetcher_respect_robots_captcha_and_errors() -> None:
    assert is_url_allowlisted("https://mahadbt.maharashtra.gov.in/SchemeData")
    assert not is_url_allowlisted("https://untrusted-site.example.com/scheme")
    assert not is_url_allowlisted("ftp://india.gov.in/file")

    routes = {
        "https://india.gov.in/robots.txt": httpx.Response(
            200,
            text="User-agent: *\nDisallow: /restricted\n",
            headers={"content-type": "text/plain"},
        ),
        "https://india.gov.in/restricted/scheme": httpx.Response(
            200,
            text="<html><h1>Secret</h1></html>",
            headers={"content-type": "text/html"},
        ),
        "https://pib.gov.in/robots.txt": httpx.Response(404),
        "https://pib.gov.in/captcha-page": httpx.Response(
            200,
            text="<html><body>Please verify you are human <div class='g-recaptcha'></div></body></html>",
            headers={"content-type": "text/html"},
        ),
        "https://pib.gov.in/down-page": httpx.Response(503, text="Service Unavailable"),
        "https://pib.gov.in/ok-scheme": httpx.Response(
            200,
            text="<html><head><title>PM Welfare</title></head><body><h1>PM Senior Pension</h1><p>Official senior citizen support overview.</p></body></html>",
            headers={"content-type": "text/html"},
        ),
    }

    fetcher = SafeHttpFetcher(transport=_build_mock_transport(routes))

    assert fetcher.fetch("https://evil.example.org/x", rate_limit_seconds=0).status == "blocked_allowlist"
    assert fetcher.fetch("https://india.gov.in/restricted/scheme", rate_limit_seconds=0).status == "blocked_robots"
    assert fetcher.fetch("https://pib.gov.in/captcha-page", rate_limit_seconds=0).status == "blocked_captcha"
    assert fetcher.fetch("https://pib.gov.in/down-page", rate_limit_seconds=0).status == "inaccessible"

    ok = fetcher.fetch("https://pib.gov.in/ok-scheme", rate_limit_seconds=0)
    assert ok.status == "fetched"
    assert len(ok.content_sha256) == 64
    assert ok.retrieved_at is not None


def test_manifest_ingestion_draft_only_dedup_and_coverage() -> None:
    routes = {
        "https://pib.gov.in/robots.txt": httpx.Response(404),
        "https://pib.gov.in/scheme-a": httpx.Response(
            200,
            text="<html><h1>Senior Citizen Pension</h1><p>State pension overview.</p></body></html>",
            headers={"content-type": "text/html"},
        ),
        "https://pib.gov.in/scheme-a-dup": httpx.Response(
            200,
            text="<html><h1>Senior Citizen Pension</h1><p>Duplicate listing across sectors.</p></body></html>",
            headers={"content-type": "text/html"},
        ),
        "https://pib.gov.in/service-income": httpx.Response(
            200,
            json={"name": "Income Certificate Issuance", "description": "Revenue dept certificate"},
            headers={"content-type": "application/json"},
        ),
        "https://pib.gov.in/unavailable": httpx.Response(403, text="Forbidden"),
    }

    manifest = SourceManifest(
        entries=[
            SourceManifestEntry(
                source_id="src_sch_1",
                entity_type="scheme",
                sector="social_welfare",
                authority="Dept of Social Justice",
                official_url="https://pib.gov.in/scheme-a",
                source_type="pib",
                rate_limit_seconds=0,
                is_synthetic=True,
            ),
            SourceManifestEntry(
                source_id="src_sch_dup",
                entity_type="scheme",
                sector="women_empowerment",
                authority="Dept of WCD",
                official_url="https://pib.gov.in/scheme-a-dup",
                source_type="pib",
                rate_limit_seconds=0,
                is_synthetic=True,
            ),
            SourceManifestEntry(
                source_id="src_svc_1",
                entity_type="service",
                service_category="issuance",
                authority="Revenue Department",
                official_url="https://pib.gov.in/service-income",
                source_type="dataset",
                rate_limit_seconds=0,
                is_synthetic=True,
            ),
            SourceManifestEntry(
                source_id="src_err_1",
                entity_type="scheme",
                sector="education",
                authority="MoE",
                official_url="https://pib.gov.in/unavailable",
                source_type="portal",
                rate_limit_seconds=0,
                is_synthetic=True,
            ),
        ]
    )

    fetcher = SafeHttpFetcher(transport=_build_mock_transport(routes))
    report = run_manifest_ingestion(manifest, fetcher=fetcher)

    assert report.fetched_count == 3
    assert len(report.inaccessible_sources) == 1
    assert report.inaccessible_sources[0]["status"] == "inaccessible"
    assert len(report.schemes) == 1
    assert len(report.duplicate_scheme_ids) == 1
    assert len(report.services) == 1

    # DRAFT-only & unknown values preserved (never invented)
    scheme = report.schemes[0]
    assert scheme.lifecycle_status == LifecycleStatus.DRAFT
    assert scheme.benefits.amount_status == "unknown"
    assert scheme.benefits.amount_inr is None
    assert scheme.deadline_status == "unknown"

    service = report.services[0]
    assert service.lifecycle_status == LifecycleStatus.DRAFT
    assert service.fees.fee_status == "unknown"
    assert service.processing_time.timeline_status == "unknown"

    coverage = build_coverage_report(report.schemes, report.services)
    assert coverage["total_schemes"] == 1
    assert coverage["target_schemes"] == 350
    assert coverage["total_services"] == 1
    assert coverage["target_services"] == 100
    assert coverage["sectors"]["social_welfare"]["draft"] == 1


def test_json_and_pdf_extractors_capture_field_evidence() -> None:
    json_bytes = json.dumps(
        {"title": "PM Kisan Samman Nidhi", "summary": "Income support for farmers"}
    ).encode("utf-8")
    doc = extract_json_dataset(
        json_bytes,
        source_url="https://pib.gov.in/pmkisan.json",
        source_version_id="sv_1",
        content_sha256="b" * 64,
    )
    assert doc.title == "PM Kisan Samman Nidhi"
    assert len(doc.evidences) == 2
    assert doc.evidences[0].content_sha256 == "b" * 64

    # Minimal valid PDF bytes with empty page text
    minimal_pdf = (
        b"%PDF-1.4\n1 0 obj<<>>endobj\n2 0 obj<< /Type /Pages /Kids [3 0 R] /Count 1 >>endobj\n"
        b"3 0 obj<< /Type /Page /Parent 2 0 R /MediaBox [0 0 100 100] >>endobj\n"
        b"4 0 obj<< /Type /Catalog /Pages 2 0 R >>endobj\n"
        b"xref\n0 5\n0000000000 65535 f \n0000000009 00000 n \n0000000028 00000 n \n"
        b"0000000085 00000 n \n0000000155 00000 n \ntrailer<< /Size 5 /Root 4 0 R >>\nstartxref\n205\n%%EOF"
    )
    pdf_doc = extract_pdf(
        minimal_pdf,
        source_url="https://pib.gov.in/doc.pdf",
        source_version_id="sv_2",
        content_sha256="c" * 64,
    )
    assert pdf_doc.metadata["page_count"] == 1


def test_sample_official_source_fetch_honest_outcome() -> None:
    """Exercise SafeHttpFetcher on a single accessible official URL without bypassing."""
    fetcher = SafeHttpFetcher(timeout_seconds=8.0)
    result = fetcher.fetch("https://www.india.gov.in/", rate_limit_seconds=0)
    assert result.status in {
        "fetched",
        "blocked_robots",
        "blocked_captcha",
        "inaccessible",
    }
    if result.status == "fetched":
        assert len(result.content_sha256) == 64


def test_cli_validate_and_import_dry_run(tmp_path: Path) -> None:
    from app.ingestion.pipeline import load_and_validate_directory

    (tmp_path / "schemes").mkdir()
    result = load_and_validate_directory(tmp_path)
    assert result["counts"]["schemes"] == 0
    assert result["coverage"]["target_schemes"] == 350
    assert result["coverage"]["target_services"] == 100
