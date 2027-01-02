"""Romanian invoice model on the EN 16931 tree, with the CIUS-RO specification identifier."""

from __future__ import annotations

from typing import Any

from mcp_einvoicing_core.en16931 import EN16931ExtendedParty, EN16931PintInvoice
from mcp_einvoicing_core.input_check import find_unknown_fields
from pydantic import Field, model_validator

from mcp_efactura_ro.constants import CIUS_RO_PROFILE


class ROParty(EN16931ExtendedParty):
    """Trading party. The county goes in ``address.region`` as an ISO 3166-2:RO code."""

    vat_id: str | None = Field(
        None, description="VAT number with country prefix, e.g. RO1234567 (BT-31 / BT-48)"
    )
    legal_registration_id: str | None = Field(
        None,
        min_length=1,
        description=(
            "Legal registration (BT-30 / BT-47), e.g. the CUI, or for a private buyer the CNP "
            "(13 digits, thirteen zeros when unknown)"
        ),
    )
    tax_registration_id: str | None = Field(
        None,
        min_length=1,
        description="Tax registration that is not a VAT number (BT-32), for the seller only",
    )


class ROInvoice(EN16931PintInvoice):
    """CIUS-RO invoice (380, 384, 389, 751) or credit note (381)."""

    profile: str = Field(CIUS_RO_PROFILE, description="BT-24, fixed to CIUS-RO 1.0.1")
    currency_code: str = Field(
        "RON",
        min_length=3,
        max_length=3,
        description=(
            "ISO 4217 invoice currency (BT-5). When it is not RON, set "
            "vat_accounting_currency_code to RON and tax_total_in_accounting_currency"
        ),
    )
    seller: ROParty = Field(..., description="Seller (BG-4)")
    buyer: ROParty = Field(..., description="Buyer (BG-7)")


class ROInvoiceInput(ROInvoice):
    """Input of the build tool: an unknown field name is refused instead of being dropped."""

    @model_validator(mode="before")
    @classmethod
    def _no_unknown_fields(cls, data: Any) -> Any:
        if unknown := find_unknown_fields(ROInvoice, data):
            names = ", ".join(
                f"{f.path} (did you mean {f.suggestion}?)" if f.suggestion else f.path
                for f in unknown
            )
            raise ValueError(f"Unknown fields: {names}.")
        return data


class ROCreditNoteInput(ROInvoiceInput):
    """Input of the credit note tool: the type code is 381."""

    invoice_type_code: str = Field("381", description="BT-3, 381 for a credit note")
