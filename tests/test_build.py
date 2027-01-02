"""Building, validation and refusals."""

from __future__ import annotations

from typing import Any

import pytest
from mcp_einvoicing_core.exceptions import DocumentGenerationError, ValidationError
from pydantic import ValidationError as PydanticValidationError

from mcp_efactura_ro.constants import CIUS_RO_PROFILE
from mcp_efactura_ro.models.invoice import ROCreditNoteInput, ROInvoiceInput
from mcp_efactura_ro.tools.ro__build import BuiltInvoice, ro__build_credit_note, ro__build_invoice
from mcp_efactura_ro.tools.ro__parse import ro__parse_invoice
from mcp_efactura_ro.tools.ro__validate import ro__validate_invoice
from tests.conftest import ADDRESS, payload


def build(**changes: Any) -> BuiltInvoice:
    return ro__build_invoice(ROInvoiceInput.model_validate(payload(**changes)))


def credit_note(**changes: Any) -> BuiltInvoice:
    data = payload(preceding_invoice_reference="RO-2026-001", payment_terms="14 zile", **changes)
    data.pop("due_date")
    return ro__build_credit_note(ROCreditNoteInput.model_validate(data))


def errors(built: BuiltInvoice) -> set[str]:
    return {m.rule_id for c in built.validation.checks for m in c.errors}


def assert_passes(built: BuiltInvoice) -> None:
    assert built.ready_to_upload, built.validation.checks
    assert built.validation.status == "valid"
    assert [c.passed for c in built.validation.checks] == [True, True]
    assert CIUS_RO_PROFILE in built.xml


@pytest.mark.usefixtures("rules")
@pytest.mark.parametrize("code", ["380", "384", "389", "751"])
def test_invoice_types_pass_rules_and_schema(code: str) -> None:
    assert_passes(build(invoice_type_code=code))


@pytest.mark.usefixtures("rules")
def test_credit_note_passes_rules_and_schema() -> None:
    built = credit_note()
    assert_passes(built)
    assert "<CreditNote " in built.xml
    assert built.file_name == "381_RO-2026-001.xml"


@pytest.mark.usefixtures("rules")
def test_other_currency_with_vat_in_ron() -> None:
    assert_passes(
        build(
            currency_code="EUR",
            vat_accounting_currency_code="RON",
            tax_total_in_accounting_currency="134.00",
        )
    )


@pytest.mark.usefixtures("rules")
def test_extended_fields_pass_rules_and_round_trip() -> None:
    lines = payload()["line_items"]
    lines[0]["classifications"] = [{"code": "72000000-5", "list_id": "STI"}]
    lines[0]["seller_article_id"] = "S-1"
    lines[0]["buyer_article_id"] = "B-1"
    built = build(
        line_items=lines,
        note="Prima nota",
        additional_notes=["A doua nota"],
        tax_point_date_code="35",
        delivery_date="2026-03-04",
        seller_additional_legal_info="Capital social 200 RON",
        tax_representative={"name": "Reprezentant SRL", "address": ADDRESS, "vat_id": "RO99"},
        attachments=[
            {
                "id": "A1",
                "content_base64": "aGVsbG8=",
                "mime_code": "text/csv",
                "filename": "a.csv",
            }
        ],
    )
    assert_passes(built)
    parsed = ro__parse_invoice(built.xml).invoice
    again = ro__build_invoice(ROInvoiceInput.model_validate(parsed.model_dump()))
    assert again.xml == built.xml


@pytest.mark.usefixtures("rules")
def test_private_buyer_with_zero_cnp() -> None:
    buyer = {
        "name": "Persoana Fizica",
        "address": ADDRESS,
        "legal_registration_id": "0" * 13,
    }
    built = build(buyer=buyer)
    assert_passes(built)
    assert ro__parse_invoice(built.xml).invoice.buyer.legal_registration_id == "0" * 13


@pytest.mark.usefixtures("rules")
def test_seller_not_registered_for_vat_uses_category_o() -> None:
    seller = payload()["seller"] | {"vat_id": None, "tax_registration_id": "1234567"}
    buyer = payload()["buyer"] | {"vat_id": None, "legal_registration_id": "7654321"}
    lines = [line | {"tax_category": "O", "tax_rate": "0"} for line in payload()["line_items"]]
    built = build(
        seller=seller,
        buyer=buyer,
        line_items=lines,
        tax_lines=[
            {
                "category": "O",
                "rate": "0",
                "taxable_amount": "150",
                "tax_amount": "0",
                "exemption_reason": "Neplatitor de TVA",
            }
        ],
        tax_total="0.00",
        tax_inclusive_amount="150.00",
        amount_due="150.00",
    )
    assert_passes(built)
    parsed = ro__parse_invoice(built.xml).invoice
    assert parsed.seller.tax_registration_id == "1234567"
    assert parsed.buyer.legal_registration_id == "7654321"


@pytest.mark.usefixtures("rules")
@pytest.mark.parametrize(
    ("changes", "rule"),
    [
        ({"invoice_number": "ABC"}, "BR-RO-010"),
        (
            {"seller": payload()["seller"] | {"address": ADDRESS | {"city": "Bucuresti"}}},
            "BR-RO-100",
        ),
        ({"buyer": payload()["buyer"] | {"address": ADDRESS | {"region": "CJ"}}}, "BR-RO-111"),
        ({"buyer": payload()["buyer"] | {"vat_id": None}}, "BR-RO-120"),
        ({"note": "x" * 301}, "BR-RO-L302"),
        ({"tax_inclusive_amount": "999.00"}, "BR-CO-15"),
    ],
)
def test_broken_invoices_fail_with_the_rule(changes: dict[str, Any], rule: str) -> None:
    built = build(**changes)
    assert not built.ready_to_upload
    assert built.validation.valid is False
    assert rule in errors(built)


def test_without_rules_the_result_is_unavailable() -> None:
    built = build()
    assert built.validation.valid is None
    assert built.validation.status == "unavailable"
    assert not built.ready_to_upload
    assert "RO_CIUS_RULES_DIR" in (built.validation.warning or "")


@pytest.mark.usefixtures("rules")
@pytest.mark.parametrize("folder", [None, "/nonexistent-folder", ""])
def test_without_the_schema_nothing_is_reported_valid(
    monkeypatch: pytest.MonkeyPatch, folder: str | None
) -> None:
    good = build().xml
    bad = good.replace("<cbc:IssueDate>", "<cbc:Bogus>x</cbc:Bogus><cbc:IssueDate>")
    if folder is None:
        monkeypatch.delenv("UBL_21_XSD_DIR")
    else:
        monkeypatch.setenv("UBL_21_XSD_DIR", folder)
    for xml in (good, bad):
        result = ro__validate_invoice(xml)
        assert (result.valid, result.status) == (None, "unavailable")
        assert "UBL_21_XSD_DIR" in (result.warning or "")
    assert not build().ready_to_upload


@pytest.mark.usefixtures("rules")
def test_rule_failure_wins_over_missing_schema(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("UBL_21_XSD_DIR")
    assert build(invoice_number="ABC").validation.status == "invalid"


GERMAN_ADDRESS = ADDRESS | {"city": "Berlin", "region": "DE-BE", "country_code": "DE"}
DELIVERY = {"address": GERMAN_ADDRESS}


def intra_community() -> dict[str, Any]:
    lines = [line | {"tax_category": "K", "tax_rate": "0"} for line in payload()["line_items"]]
    return {
        "buyer": {"name": "Kunde GmbH", "address": GERMAN_ADDRESS, "vat_id": "DE123456789"},
        "delivery_date": "2026-03-04",
        "line_items": lines,
        "tax_lines": [
            {
                "category": "K",
                "rate": "0",
                "taxable_amount": "150",
                "tax_amount": "0",
                "exemption_reason_code": "VATEX-EU-IC",
            }
        ],
        "tax_total": "0.00",
        "tax_inclusive_amount": "150.00",
        "amount_due": "150.00",
    }


@pytest.mark.usefixtures("rules")
def test_intra_community_invoice() -> None:
    built = build(**intra_community(), delivery=DELIVERY)
    assert_passes(built)
    parsed = ro__parse_invoice(built.xml).invoice
    assert parsed.delivery is not None and parsed.delivery.address is not None
    assert parsed.delivery.address.country_code == "DE"
    assert ro__build_invoice(ROInvoiceInput.model_validate(parsed.model_dump())).xml == built.xml


@pytest.mark.usefixtures("rules")
def test_intra_community_credit_note() -> None:
    built = credit_note(**intra_community(), delivery=DELIVERY)
    assert_passes(built)
    parsed = ro__parse_invoice(built.xml).invoice
    again = ro__build_credit_note(ROCreditNoteInput.model_validate(parsed.model_dump()))
    assert again.xml == built.xml


@pytest.mark.usefixtures("rules")
def test_intra_community_supply_needs_the_delivery_country() -> None:
    assert "BR-IC-12" in errors(build(**intra_community()))


def test_unknown_delivery_field_is_refused() -> None:
    with pytest.raises(PydanticValidationError, match="delivery"):
        build(delivery={"adress": GERMAN_ADDRESS})


@pytest.mark.parametrize("folder", ["/nonexistent-folder", ""])
def test_missing_rules_folder_is_never_a_pass(monkeypatch: pytest.MonkeyPatch, folder: str) -> None:
    monkeypatch.setenv("RO_CIUS_RULES_DIR", folder)
    assert build().validation.status == "unavailable"


@pytest.mark.usefixtures("rules")
def test_schema_failure_wins_over_missing_rules(monkeypatch: pytest.MonkeyPatch) -> None:
    xml = build().xml.replace("<cbc:IssueDate>", "<cbc:Bogus>x</cbc:Bogus><cbc:IssueDate>")
    monkeypatch.delenv("RO_CIUS_RULES_DIR")
    assert ro__validate_invoice(xml).status == "invalid"


@pytest.mark.parametrize(
    ("changes", "fragment"),
    [
        ({"tax_total": "26.501"}, "tax_total"),
        ({"currency_code": "EUR"}, "BR-RO-030"),
        ({"profile": "urn:cen.eu:en16931:2017"}, "profile must be"),
    ],
)
def test_refusals(changes: dict[str, Any], fragment: str) -> None:
    with pytest.raises(DocumentGenerationError, match=fragment):
        build(**changes)


def test_wrong_type_code_is_refused() -> None:
    with pytest.raises(ValidationError, match="invoice_type_code"):
        build(invoice_type_code="381")


def test_unknown_field_is_refused() -> None:
    lines = payload()["line_items"]
    lines[0]["line_charges"] = []
    with pytest.raises(PydanticValidationError, match="line_charges"):
        build(line_items=lines)
