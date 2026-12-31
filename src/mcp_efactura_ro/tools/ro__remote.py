"""Tools that send a document to ANAF."""

from __future__ import annotations

import base64
import json
from typing import Any

from lxml import etree
from mcp_einvoicing_core.exceptions import ValidationError
from mcp_einvoicing_core.xml_utils import mark_untrusted, safe_fromstring
from pydantic import BaseModel

from mcp_efactura_ro.transport import anaf
from mcp_efactura_ro.validators.xml_input import read_invoice_root, sha256

_SIGNATURE_ROOT = "{http://www.w3.org/2000/09/xmldsig#}Signature"
_MESSAGES_NOTE = "Messages are ANAF's text, wrapped as untrusted content."


class RemoteValidation(BaseModel):
    """ANAF's verdict. ``valid`` is null when the answer was not understood."""

    valid: bool | None
    standard: str
    messages: list[str]
    trace_id: str | None = None
    xml_sha256: str
    sent_to: str = "ANAF (webservicesp.anaf.ro, production)"
    note: str = _MESSAGES_NOTE


class PdfResult(BaseModel):
    converted: bool
    pdf_base64: str | None = None
    messages: list[str]
    validation_skipped: bool
    xml_sha256: str
    sent_to: str = "ANAF (webservicesp.anaf.ro, production)"
    note: str = _MESSAGES_NOTE


class SealCheck(BaseModel):
    """``verified`` is null when ANAF's answer was not understood."""

    verified: bool | None
    message: str
    xml_sha256: str
    sent_to: str = "ANAF (webservicesp.anaf.ro, production)"
    note: str = _MESSAGES_NOTE


def _standard(data: bytes) -> str:
    root = read_invoice_root(data)
    return "FCN" if etree.QName(root).localname == "CreditNote" else "FACT1"


def _json(body: bytes) -> dict[str, Any]:
    try:
        parsed = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        return {}
    return parsed if isinstance(parsed, dict) else {}


def _messages(answer: dict[str, Any]) -> list[str]:
    items = answer.get("Messages")
    if not isinstance(items, list):
        return []
    return [
        mark_untrusted(str(item["message"]))
        for item in items
        if isinstance(item, dict) and item.get("message")
    ]


async def ro__validate_remote(xml: str) -> RemoteValidation:
    """Ask ANAF's validator about a UBL Invoice or CreditNote.

    THE INVOICE IS SENT TO ANAF (the Romanian tax authority), to its anonymous production
    validation service. Use it only when the user agrees that this document may leave the
    machine. It does not register or submit the invoice in RO e-Factura. Limit 5 MB.
    Use ro__validate_invoice to check locally.
    """
    data = xml.encode("utf-8")
    standard = _standard(data)
    answer = _json(await anaf.validate(data, standard))
    state = str(answer.get("stare", "")).strip().lower()
    messages = _messages(answer)
    if not answer:
        messages = [mark_untrusted("ANAF's answer was not JSON.")]
    trace = answer.get("trace_id")
    return RemoteValidation(
        valid={"ok": True, "nok": False}.get(state),
        standard=standard,
        messages=messages,
        trace_id=str(trace)[:100] if trace else None,
        xml_sha256=sha256(data),
    )


async def ro__convert_to_pdf(xml: str, skip_validation: bool = False) -> PdfResult:
    """Turn a UBL Invoice or CreditNote into ANAF's PDF rendering.

    THE INVOICE IS SENT TO ANAF (the Romanian tax authority), to its anonymous production
    conversion service. Use it only when the user agrees that this document may leave the
    machine. With skip_validation the PDF of an invalid XML may be wrong: ANAF does not
    guarantee its content. The PDF is a rendering; the XML stays the record. Limit 5 MB.
    """
    data = xml.encode("utf-8")
    standard = _standard(data)
    body = await anaf.transform(data, standard, skip_validation=skip_validation)
    is_pdf = body.startswith(b"%PDF")
    messages = [] if is_pdf else _messages(_json(body))
    if not is_pdf and not messages:
        messages = [mark_untrusted("ANAF returned neither a PDF nor readable errors.")]
    return PdfResult(
        converted=is_pdf,
        pdf_base64=base64.b64encode(body).decode("ascii") if is_pdf else None,
        messages=messages,
        validation_skipped=skip_validation,
        xml_sha256=sha256(data),
    )


async def ro__verify_seal(xml: str, signature_xml: str) -> SealCheck:
    """Check the Ministry of Finance signature of a downloaded invoice.

    THE INVOICE AND ITS SIGNATURE ARE SENT TO ANAF (the Romanian tax authority), to its
    anonymous production signature service. Use it only when the user agrees that they may
    leave the machine. Pass both files exactly as they came in the download ZIP: a changed
    byte breaks the signature. Limit 5 MB.
    """
    data = xml.encode("utf-8")
    signature = signature_xml.encode("utf-8")
    read_invoice_root(data)
    try:
        signature_root = safe_fromstring(signature)
    except (etree.XMLSyntaxError, ValueError) as exc:
        raise ValidationError(f"signature_xml is not readable XML: {exc}") from exc
    if signature_root.tag != _SIGNATURE_ROOT:
        raise ValidationError("signature_xml is not an XML signature. Nothing was sent.")
    body = await anaf.check_signature(data, signature)
    message = str(_json(body).get("msg", "")).strip()
    verified: bool | None = None
    if "NU au putut fi validate" in message:
        verified = False
    elif "au fost validate cu succes" in message:
        verified = True
    return SealCheck(
        verified=verified,
        message=mark_untrusted(message or "ANAF's answer was not understood."),
        xml_sha256=sha256(data),
    )
