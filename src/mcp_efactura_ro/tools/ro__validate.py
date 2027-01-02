"""Local validation."""

from __future__ import annotations

from mcp_efactura_ro.validators import documents


def ro__validate_invoice(xml: str) -> documents.InvoiceValidation:
    """Validate a UBL Invoice or CreditNote against CIUS-RO, on this machine.

    Runs the ANAF CIUS-RO rules (which include the EN 16931 rules) from the folder named by
    RO_CIUS_RULES_DIR, and the UBL 2.1 schema from the folder named by UBL_21_XSD_DIR. A failed
    check gives "invalid". When nothing fails but one of the two did not run, status is
    "unavailable" and valid is never true. Nothing leaves the machine; use ro__validate_remote
    to ask ANAF's own validator.
    """
    return documents.validate_invoice(xml.encode("utf-8"))
