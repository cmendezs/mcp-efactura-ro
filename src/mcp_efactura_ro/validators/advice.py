"""Advice on a few Romanian points. It never changes the verdict: the CIUS-RO rules decide.

The VAT rate advice follows Law 141/2025 (art. 291 of the Fiscal Code, in force from
2025-08-01) and its transitional provisions for dwellings. It cannot know the tax point of
advance payments or other regularisations, so it only warns.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from mcp_einvoicing_core.models import TaxIdentifier
from pydantic import BaseModel

from mcp_efactura_ro.models.invoice import ROInvoice

NEW_RATES_FROM = date(2025, 8, 1)
_OLD_RATES_FROM = date(2017, 1, 1)
_RATES_NEW = {Decimal("21"), Decimal("11")}
_RATES_OLD = {Decimal("19"), Decimal("9"), Decimal("5")}


class Advice(BaseModel):
    code: str
    message: str


def _rate_advice(invoice: ROInvoice) -> list[Advice]:
    # Credit notes and corrections carry the rate of the original supply.
    if invoice.seller.address.country_code != "RO" or invoice.preceding_invoice_reference:
        return []
    if invoice.invoice_type_code in ("381", "384"):
        return []
    when = invoice.delivery_date or invoice.invoice_date
    if when < _OLD_RATES_FROM:
        return []
    expected = _RATES_NEW if when >= NEW_RATES_FROM else _RATES_OLD
    rates = {line.rate for line in invoice.tax_lines if line.category == "S"}
    findings = []
    for rate in sorted(rates - expected):
        message = (
            f"VAT rate {rate}% is not one of {', '.join(f'{r}%' for r in sorted(expected))} "
            f"for a supply dated {when}. Check the tax point: an advance payment or a "
            "regularisation can carry an earlier rate."
        )
        if when >= NEW_RATES_FROM and rate == Decimal("9"):
            message += (
                " After 2025-08-01, 9% stayed only for the transitional dwelling cases of "
                "Law 141/2025 art. III, which end by 2026-08-01."
            )
        findings.append(Advice(code="RO-VAT-RATE", message=message))
    return findings


def _cui_advice(invoice: ROInvoice) -> list[Advice]:
    findings = []
    for role, party in (("seller", invoice.seller), ("buyer", invoice.buyer)):
        value = (party.vat_id or "").strip()
        if value.upper().startswith("RO"):
            ok, error = TaxIdentifier.validate_ro_cui(value)
            if not ok:
                findings.append(Advice(code="RO-CUI-FORMAT", message=f"{role}.vat_id: {error}"))
    return findings


def run_advice(invoice: ROInvoice) -> list[Advice]:
    return [*_rate_advice(invoice), *_cui_advice(invoice)]
