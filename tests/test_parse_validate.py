"""Reading documents and the advice that never changes the verdict."""

from __future__ import annotations

import base64
import io
import zipfile
from typing import Any

import pytest
from mcp_einvoicing_core.exceptions import ValidationError
from mcp_einvoicing_core.safe_zip import UnsafeArchiveError

from mcp_efactura_ro.models.invoice import ROInvoice
from mcp_efactura_ro.standards.ubl import ROUBLSerializer
from mcp_efactura_ro.tools.ro__download import ro__read_download_package
from mcp_efactura_ro.tools.ro__identifiers import ro__list_county_codes, ro__validate_tax_id
from mcp_efactura_ro.tools.ro__parse import ro__parse_invoice
from mcp_efactura_ro.tools.ro__validate import ro__validate_invoice
from mcp_efactura_ro.validators.advice import run_advice
from tests.conftest import ROOT, payload

SIGNATURE = '<Signature xmlns="http://www.w3.org/2000/09/xmldsig#"/>'


def make(**changes: Any) -> ROInvoice:
    return ROInvoice.model_validate(payload(**changes))


def xml(**changes: Any) -> str:
    return ROUBLSerializer().serialize(make(**changes)).decode()


def zipped(files: dict[str, str]) -> str:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, content in files.items():
            archive.writestr(name, content)
    return base64.b64encode(buffer.getvalue()).decode()


@pytest.mark.parametrize(
    ("changes", "codes"),
    [
        ({}, []),
        ({"invoice_date": "2025-07-01"}, ["RO-VAT-RATE", "RO-VAT-RATE"]),
        ({"delivery_date": "2025-07-31"}, ["RO-VAT-RATE", "RO-VAT-RATE"]),
        ({"invoice_date": "2025-07-01", "preceding_invoice_reference": "1"}, []),
        ({"invoice_date": "2016-07-01"}, []),
    ],
)
def test_vat_rate_advice(changes: dict[str, Any], codes: list[str]) -> None:
    assert [a.code for a in run_advice(make(**changes))] == codes


def test_nine_per_cent_mentions_the_transitional_cases() -> None:
    advice = run_advice(
        make(tax_lines=[{"category": "S", "rate": "9", "taxable_amount": 1, "tax_amount": 0}])
    )
    assert "2026-08-01" in advice[0].message


def test_advice_does_not_change_the_verdict(rules: None) -> None:
    result = ro__validate_invoice(xml(invoice_date="2025-07-01", due_date="2025-07-15"))
    assert result.advice
    assert result.valid is True


@pytest.mark.parametrize(
    "document",
    [
        "not xml",
        "<Order/>",
        '<!DOCTYPE Invoice><Invoice xmlns="urn:oasis:names:specification:ubl:schema:xsd:'
        'Invoice-2"/>',
    ],
)
def test_other_documents_are_refused(document: str) -> None:
    with pytest.raises(ValidationError):
        ro__validate_invoice(document)
    with pytest.raises(ValidationError):
        ro__parse_invoice(document)


def test_parse_needs_the_core_elements() -> None:
    document = xml().replace("cbc:IssueDate", "cbc:Note")
    with pytest.raises(ValidationError, match="cbc:IssueDate"):
        ro__parse_invoice(document)


def test_supplied_anaf_sample_carries_the_rejected_identifier(rules: None) -> None:
    archive = ROOT / "specs" / "samples" / "exemple_Invoice_CreditNote.zip"
    with zipfile.ZipFile(archive) as samples:
        name = next(n for n in samples.namelist() if n.endswith("creditNote_ex.xml"))
        result = ro__validate_invoice(samples.read(name).decode())
    assert result.valid is False
    assert "BR-RO-001" in {m.rule_id for c in result.checks for m in c.errors}


def test_download_package() -> None:
    package = ro__read_download_package(
        zipped({"123.xml": xml(), "semnatura_123.xml": SIGNATURE, "readme.txt": "text"})
    )
    by_name = {e.name: e for e in package.entries}
    assert by_name["123.xml"].kind == "invoice"
    assert by_name["123.xml"].parsed.invoice.invoice_number == "RO-2026-001"
    assert by_name["semnatura_123.xml"].kind == "signature"
    assert by_name["semnatura_123.xml"].content.startswith("<untrusted-content>")
    assert by_name["readme.txt"].kind == "not-xml"


def test_download_package_refuses_unsafe_names() -> None:
    with pytest.raises(UnsafeArchiveError):
        ro__read_download_package(zipped({"../x.xml": "<a/>"}))
    with pytest.raises(ValidationError):
        ro__read_download_package("not base64!")


@pytest.mark.parametrize(
    ("value", "kind", "ok"),
    [
        ("RO1234567", "CUI", True),
        ("1234567", "CUI", True),
        ("0000000000000", "CNP", True),
        ("RO123456789012", "CUI", False),
        ("abc", "CUI", False),
    ],
)
def test_tax_id_format(value: str, kind: str, ok: bool) -> None:
    result = ro__validate_tax_id(value)
    assert (result.kind, result.format_ok, result.checksum_verified) == (kind, ok, False)


def test_county_codes() -> None:
    codes = ro__list_county_codes()
    assert len(codes.codes) == 42
    assert len(codes.bucharest_sectors) == 6
