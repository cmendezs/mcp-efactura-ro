"""Build a CIUS-RO invoice or credit note."""

from __future__ import annotations

import re
from collections.abc import Iterator
from decimal import Decimal

from mcp_einvoicing_core.exceptions import DocumentGenerationError, ValidationError
from pydantic import BaseModel

from mcp_efactura_ro.constants import (
    CIUS_RO_PROFILE,
    CREDIT_NOTE_TYPE_CODE,
    INVOICE_TYPE_CODES,
)
from mcp_efactura_ro.models.invoice import ROCreditNoteInput, ROInvoice, ROInvoiceInput
from mcp_efactura_ro.standards.ubl import ROUBLSerializer
from mcp_efactura_ro.validators.documents import InvoiceValidation, validate_invoice

# Written in full by the serializer. Every other number is an amount, written with two decimals.
_UNROUNDED = {
    "quantity",
    "unit_price",
    "unit_price_base_quantity",
    "rate",
    "tax_rate",
    "percentage",
    "exchange_rate",
}


class BuiltInvoice(BaseModel):
    """Finished XML. ``ready_to_upload`` is true only when the rules and the UBL schema passed."""

    xml: str
    file_name: str
    xml_sha256: str
    ready_to_upload: bool
    validation: InvoiceValidation
    next_step: str = "Nothing was sent. Upload this exact XML to RO e-Factura yourself and keep it."


def _too_precise(value: object, path: str = "") -> Iterator[str]:
    if isinstance(value, dict):
        for key, item in value.items():
            if key not in _UNROUNDED:
                yield from _too_precise(item, f"{path}.{key}" if path else key)
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from _too_precise(item, f"{path}[{index}]")
    elif isinstance(value, Decimal) and value != round(value, 2):
        yield path


def _refusals(invoice: ROInvoice) -> list[str]:
    """Reasons why the XML would be written wrongly."""
    reasons = []
    if invoice.profile != CIUS_RO_PROFILE:
        reasons.append(f"profile must be {CIUS_RO_PROFILE}.")
    if fields := list(_too_precise(invoice.model_dump())):
        reasons.append(f"More than two decimals in {', '.join(fields)}: they would be rounded.")
    if invoice.currency_code != "RON" and (
        invoice.vat_accounting_currency_code != "RON"
        or invoice.tax_total_in_accounting_currency is None
    ):
        reasons.append(
            "A currency other than RON needs vat_accounting_currency_code RON and "
            "tax_total_in_accounting_currency (BR-RO-030)."
        )
    return reasons


def _build(invoice: ROInvoice, type_codes: tuple[str, ...]) -> BuiltInvoice:
    if invoice.invoice_type_code not in type_codes:
        raise ValidationError(f"Not built. invoice_type_code must be one of {type_codes}.")
    if reasons := _refusals(invoice):
        raise DocumentGenerationError("Not built. " + " ".join(reasons))
    xml = ROUBLSerializer().serialize(invoice)
    validation = validate_invoice(xml)
    number = re.sub(r"[^A-Za-z0-9-]+", "_", invoice.invoice_number).strip("_") or "invoice"
    return BuiltInvoice(
        xml=xml.decode("utf-8"),
        file_name=f"{invoice.invoice_type_code}_{number}.xml",
        xml_sha256=validation.xml_sha256,
        ready_to_upload=validation.valid is True,
        validation=validation,
    )


def ro__build_invoice(invoice: ROInvoiceInput) -> BuiltInvoice:
    """Build a CIUS-RO UBL Invoice (type 380, 384, 389 or 751) and validate it.

    Fields follow EN 16931. For a Romanian address region is the county (RO-AB to RO-VS, see
    ro__list_county_codes); in Bucharest (RO-B) the city is SECTOR1 to SECTOR6. A buyer needs
    a vat_id or a legal_registration_id. All totals are inputs and are checked by the rules,
    not calculated. Amounts have at most two decimals. Unknown field names are refused.
    An intra-community supply (tax category K) needs delivery_date and delivery.address with the
    country_code (BR-IC-11, BR-IC-12); CIUS-RO also asks there for the street, city and county
    or region. ready_to_upload needs RO_CIUS_RULES_DIR and UBL_21_XSD_DIR. This tool sends
    nothing.
    """
    return _build(invoice, INVOICE_TYPE_CODES)


def ro__build_credit_note(credit_note: ROCreditNoteInput) -> BuiltInvoice:
    """Build a CIUS-RO UBL CreditNote (type 381) and validate it.

    Same fields as ro__build_invoice. Amounts are positive. Name the invoice being credited in
    preceding_invoice_reference (and preceding_invoice_date). This tool sends nothing.
    """
    return _build(credit_note, (CREDIT_NOTE_TYPE_CODE,))
