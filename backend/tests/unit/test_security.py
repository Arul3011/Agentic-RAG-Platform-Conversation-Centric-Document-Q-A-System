import pytest
from fastapi import HTTPException, Request

from app.agents.rag_agent import sanitize_decision
from app.core.config import Settings, settings
from app.core.security import RateLimiter, client_ip
from app.document_processing.extractors import pdf_extractor
from app.document_processing.file_validator import safe_display_name


def test_debug_is_off_by_default():
    assert Settings.model_fields["DEBUG"].default is False


def test_cors_origins_are_parsed():
    assert Settings(CORS_ORIGINS="https://a.example/, https://b.example").cors_origins == [
        "https://a.example", "https://b.example",
    ]


def test_malicious_agent_output_is_coerced():
    d = sanitize_decision(
        {
            "requires_retrieval": "yes",
            "strategy": "x" * 500,
            "search_query": ["not", "text"],
            "metadata_filters": {"document_type": "legal", "other": "x", "section": {"a": 1}},
            "top_k": 10**9,
        },
        "question",
    )
    assert d["requires_retrieval"] is True
    assert d["strategy"] == "hybrid"
    assert d["search_query"] == "question"
    assert d["metadata_filters"] == {"document_type": "legal"}
    assert d["top_k"] == 50


@pytest.mark.parametrize("top_k,expected", [(-5, 1), ("10; DROP", 10), (True, 10), (None, 10)])
def test_agent_top_k_is_bounded(top_k, expected):
    assert sanitize_decision({"top_k": top_k}, "q")["top_k"] == expected


@pytest.mark.parametrize("name,expected", [
    ("../../etc/passwd", "passwd"),
    ("C:\\docs\\a.pdf", "a.pdf"),
    ("a\r\nINFO fake.txt", "aINFO fake.txt"),
    ("", "unknown"),
])
def test_safe_display_name(name, expected):
    assert safe_display_name(name) == expected


def test_rate_limiter_counts_each_key_separately():
    limiter = RateLimiter()
    limiter.check("b", "one", 1, 60)
    limiter.check("b", "two", 1, 60)
    with pytest.raises(HTTPException) as e:
        limiter.check("b", "one", 1, 60)
    assert e.value.status_code == 429


@pytest.mark.parametrize("proxies,expected", [(0, "10.0.0.1"), (1, "2.2.2.2"), (3, "10.0.0.1")])
def test_forwarded_for_is_only_trusted_when_configured(monkeypatch, proxies, expected):
    monkeypatch.setattr(settings, "TRUSTED_PROXY_COUNT", proxies)
    request = Request({
        "type": "http",
        "client": ("10.0.0.1", 1),
        "headers": [(b"x-forwarded-for", b"6.6.6.6, 2.2.2.2")],
    })
    assert client_ip(request) == expected


def test_pdf_page_limit_stops_every_extractor(tmp_path, monkeypatch):
    from pypdf import PdfWriter

    writer = PdfWriter()
    for _ in range(3):
        writer.add_blank_page(72, 72)
    path = tmp_path / "a.pdf"
    writer.write(str(path))
    monkeypatch.setattr(settings, "MAX_PDF_PAGES", 2)
    with pytest.raises(pdf_extractor.PdfTooLargeError):
        pdf_extractor.extract_pdf(str(path))


def test_ocr_page_limit(tmp_path, monkeypatch):
    pdf2image = pytest.importorskip("pdf2image")
    monkeypatch.setattr(pdf2image, "pdfinfo_from_path", lambda *a, **k: {"Pages": 51})
    with pytest.raises(pdf_extractor.PdfTooLargeError):
        pdf_extractor._extract_with_ocr("unused.pdf")
