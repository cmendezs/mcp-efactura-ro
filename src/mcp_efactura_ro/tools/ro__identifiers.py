"""Romanian identifiers and county codes."""

from __future__ import annotations

from mcp_einvoicing_core.models import TaxIdentifier
from pydantic import BaseModel

from mcp_efactura_ro.constants import BUCHAREST, BUCHAREST_SECTORS, COUNTY_CODES


class TaxIdCheck(BaseModel):
    """``format_ok`` says nothing about whether the number exists: no check digit is verified."""

    value: str
    kind: str
    format_ok: bool
    error: str | None = None
    checksum_verified: bool = False
    note: str = "Format only. Neither the check digit nor the register was checked."


class CountyCodes(BaseModel):
    codes: list[str]
    bucharest_code: str
    bucharest_sectors: list[str]
    note: str = (
        "ISO 3166-2:RO codes accepted by CIUS-RO, for address.region. For RO-B the city must be "
        "one of the sector codes."
    )


def ro__validate_tax_id(value: str) -> TaxIdCheck:
    """Check the format of a CUI / CIF (optional RO prefix, 1 to 10 digits) or a CNP (13 digits).

    Format only: no check digit and no register lookup.
    """
    cleaned = value.strip().upper()
    if len(cleaned) == 13 and cleaned.isascii() and cleaned.isdigit():
        return TaxIdCheck(value=cleaned, kind="CNP", format_ok=True)
    ok, error = TaxIdentifier.validate_ro_cui(cleaned)
    return TaxIdCheck(value=cleaned, kind="CUI", format_ok=ok, error=error or None)


def ro__list_county_codes() -> CountyCodes:
    """List the county codes and Bucharest sector codes that CIUS-RO accepts in addresses."""
    return CountyCodes(
        codes=list(COUNTY_CODES),
        bucharest_code=BUCHAREST,
        bucharest_sectors=list(BUCHAREST_SECTORS),
    )
