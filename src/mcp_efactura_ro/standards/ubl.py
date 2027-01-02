"""UBL 2.1 serialiser and parser for CIUS-RO.

Adds the legal registration (BT-30 / BT-47) and the non-VAT tax registration (BT-32) of a party
to the shared EN 16931 UBL mapping.
"""

from __future__ import annotations

from mcp_einvoicing_core.en16931 import EN16931Party
from mcp_einvoicing_core.wire_formats import (
    EN16931ExtendedUBLParser,
    EN16931ExtendedUBLSerializer,
)
from mcp_einvoicing_core.xml_utils import safe_fromstring

from mcp_efactura_ro.models.invoice import ROInvoice

NS = {
    "cac": "urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2",
    "cbc": "urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2",
}
# BT-32 is any PartyTaxScheme whose scheme is not VAT. "FC" is the code of the CII binding.
_TAX_REGISTRATION_SCHEME = "FC"


class ROUBLSerializer(EN16931ExtendedUBLSerializer):
    """CIUS-RO UBL output."""

    def _get_party_legal_entity_company_id(
        self, party: EN16931Party
    ) -> tuple[str, str | None] | None:
        value = getattr(party, "legal_registration_id", None)
        return (value, None) if value else None

    def _get_party_tax_schemes(self, party: EN16931Party) -> list[tuple[str, str]]:
        schemes = super()._get_party_tax_schemes(party)
        if registration := getattr(party, "tax_registration_id", None):
            schemes.append((registration, _TAX_REGISTRATION_SCHEME))
        return schemes


class ROUBLParser(EN16931ExtendedUBLParser):
    """Reads a UBL Invoice or CreditNote, including the party identifiers above."""

    _invoice_model = ROInvoice
    _read_pint_details = True

    def parse(self, xml_bytes: bytes) -> ROInvoice:
        root = safe_fromstring(xml_bytes)
        parsed = self._extract(root).model_dump()
        for field, wrapper in (
            ("seller", "AccountingSupplierParty"),
            ("buyer", "AccountingCustomerParty"),
        ):
            party = root.find(f"cac:{wrapper}/cac:Party", NS)
            if party is None:
                continue
            legal = party.findtext("cac:PartyLegalEntity/cbc:CompanyID", namespaces=NS)
            parsed[field]["legal_registration_id"] = (legal or "").strip() or None
            for scheme in party.findall("cac:PartyTaxScheme", NS):
                code = (scheme.findtext("cac:TaxScheme/cbc:ID", namespaces=NS) or "").strip()
                number = (scheme.findtext("cbc:CompanyID", namespaces=NS) or "").strip()
                if code.upper() != "VAT" and number:
                    parsed[field]["tax_registration_id"] = number
        return ROInvoice.model_validate(parsed)
