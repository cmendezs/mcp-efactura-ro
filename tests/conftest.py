"""Shared fixtures. All names and numbers are invented test data."""

from __future__ import annotations

import zipfile
from pathlib import Path
from typing import Any

import pytest
from mcp_einvoicing_core.rules_compiler import compile_schematron

ROOT = Path(__file__).resolve().parents[1]
UBL_DIR = ROOT / "specs" / "ubl-2.1"
RULES_ZIP = ROOT / "specs" / "rules" / "ro16931-ubl-1.0.9.zip"
SCH = "ro16931-ubl-1.0.9/EN16931-CIUS_RO-UBL-validation.sch"


@pytest.fixture(scope="session")
def rules_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Compile the ANAF rules once. specs/ is in the repository, not in the sdist."""
    if not RULES_ZIP.is_file():
        pytest.skip("specs/ is not available")
    source = tmp_path_factory.mktemp("sch")
    with zipfile.ZipFile(RULES_ZIP) as archive:
        archive.extractall(source)
    out = tmp_path_factory.mktemp("rules")
    compile_schematron(source / SCH, out, version="1.0.9")
    return out


@pytest.fixture(autouse=True)
def _environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """Start each test without rule folders, whatever the shell sets."""
    monkeypatch.delenv("RO_CIUS_RULES_DIR", raising=False)
    monkeypatch.delenv("UBL_21_XSD_DIR", raising=False)


@pytest.fixture
def rules(monkeypatch: pytest.MonkeyPatch, rules_dir: Path) -> None:
    monkeypatch.setenv("RO_CIUS_RULES_DIR", str(rules_dir))
    monkeypatch.setenv("UBL_21_XSD_DIR", str(UBL_DIR))


ADDRESS = {
    "line_one": "Str. Exemplu 1",
    "city": "SECTOR1",
    "postcode": "010101",
    "country_code": "RO",
    "region": "RO-B",
}


def payload(**changes: Any) -> dict[str, Any]:
    data: dict[str, Any] = {
        "invoice_number": "RO-2026-001",
        "invoice_date": "2026-03-05",
        "due_date": "2026-03-19",
        "seller": {
            "name": "Vanzator SRL",
            "address": ADDRESS,
            "vat_id": "RO1234567",
            "legal_registration_id": "J40/1/2020",
        },
        "buyer": {
            "name": "Cumparator SA",
            "address": ADDRESS | {"city": "Cluj-Napoca", "region": "RO-CJ"},
            "vat_id": "RO7654321",
        },
        "sum_of_line_net_amounts": "150.00",
        "tax_exclusive_amount": "150.00",
        "tax_total": "26.50",
        "tax_inclusive_amount": "176.50",
        "amount_due": "176.50",
        "tax_lines": [
            {"category": "S", "rate": "21", "taxable_amount": "100", "tax_amount": "21"},
            {"category": "S", "rate": "11", "taxable_amount": "50", "tax_amount": "5.50"},
        ],
        "payment_means": {"type_code": "30", "iban": "RO49AAAA1B31007593840000"},
        "line_items": [
            {
                "line_id": "1",
                "name": "Serviciu",
                "quantity": "2",
                "unit_code": "HUR",
                "unit_price": "50",
                "line_net_amount": "100",
                "tax_category": "S",
                "tax_rate": "21",
            },
            {
                "line_id": "2",
                "name": "Produs",
                "quantity": "1",
                "unit_code": "C62",
                "unit_price": "50",
                "line_net_amount": "50",
                "tax_category": "S",
                "tax_rate": "11",
            },
        ],
    }
    return data | changes
