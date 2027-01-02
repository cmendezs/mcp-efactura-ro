"""The rule sets this package runs.

ANAF's CIUS-RO rules may not all be redistributed, so the package ships none. The operator
compiles them into a folder named by ``RO_CIUS_RULES_DIR``. The UBL 2.1 schemas are read from
``UBL_21_XSD_DIR``. No document is reported valid unless both ran.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from mcp_einvoicing_core.rules_loader import load_rules, rules_file, rules_folder
from mcp_einvoicing_core.schematron import BaseStructuredValidator, XSDValidator

from mcp_efactura_ro.constants import RULES_DIR_ENV, RULES_STYLESHEET, UBL_DIR_ENV


@lru_cache(maxsize=2)
def _xsd(path: Path) -> BaseStructuredValidator:
    return XSDValidator(path)


def load_cius_ro() -> tuple[BaseStructuredValidator, str | None]:
    return load_rules(RULES_DIR_ENV, RULES_STYLESHEET)


def load_ubl(is_credit_note: bool) -> tuple[BaseStructuredValidator, str | None]:
    name = f"maindoc/UBL-{'CreditNote' if is_credit_note else 'Invoice'}-2.1.xsd"
    return _xsd(rules_file(rules_folder(UBL_DIR_ENV), name, UBL_DIR_ENV)), "2.1"
