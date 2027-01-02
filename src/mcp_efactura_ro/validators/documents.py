"""Validation of a CIUS-RO invoice."""

from __future__ import annotations

from lxml import etree
from mcp_einvoicing_core.rules_loader import RuleSetRun, run_rule_set
from pydantic import BaseModel

from mcp_efactura_ro.constants import (
    CIUS_RO_PROFILE,
    RULES_DIR_ENV,
    RULES_VERSION,
    UBL_DIR_ENV,
)
from mcp_efactura_ro.standards.ubl import ROUBLParser
from mcp_efactura_ro.validators import rules
from mcp_efactura_ro.validators.advice import Advice, run_advice
from mcp_efactura_ro.validators.xml_input import read_invoice_root, sha256


class InvoiceValidation(BaseModel):
    """``valid`` is true only when the CIUS-RO rules and the UBL 2.1 schema both ran and passed."""

    valid: bool | None
    status: str
    checks: list[RuleSetRun]
    advice: list[Advice]
    advice_note: str = "Advice only, never part of 'valid'."
    xml_sha256: str
    warning: str | None = None


def validate_invoice(data: bytes) -> InvoiceValidation:
    root = read_invoice_root(data)
    is_credit_note = etree.QName(root).localname == "CreditNote"
    cius = run_rule_set("cius-ro", rules.load_cius_ro, data)
    ubl = run_rule_set("ubl-2.1-xsd", lambda: rules.load_ubl(is_credit_note), data)

    checks = [cius, ubl]
    if any(c.passed is False for c in checks):
        valid: bool | None = False
    elif cius.passed is None or ubl.passed is None:
        valid = None
    else:
        valid = True

    warnings = []
    if cius.engine != "run":
        warnings.append(
            f"The CIUS-RO rules did not run: set {RULES_DIR_ENV} to a folder of compiled rules."
        )
    elif cius.version != RULES_VERSION:
        warnings.append(f"Rules {cius.version} ran; this package was tested with {RULES_VERSION}.")

    if ubl.passed is None:
        warnings.append(
            f"The UBL 2.1 schema check did not run: set {UBL_DIR_ENV} to a folder holding the "
            "OASIS UBL 2.1 schemas (common/ and maindoc/)."
        )

    advice: list[Advice] = []
    try:
        advice = run_advice(ROUBLParser().parse(data))
    except (ValueError, ArithmeticError):
        warnings.append("No advice: the invoice could not be read into the invoice model.")
    profile = root.findtext(
        "{urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2}CustomizationID"
    )
    if (profile or "").strip() != CIUS_RO_PROFILE:
        warnings.append(f"CustomizationID is not {CIUS_RO_PROFILE}.")

    return InvoiceValidation(
        valid=valid,
        status={True: "valid", False: "invalid", None: "unavailable"}[valid],
        checks=checks,
        advice=advice,
        xml_sha256=sha256(data),
        warning=" ".join(warnings) or None,
    )
