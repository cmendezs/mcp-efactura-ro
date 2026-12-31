"""The ANAF tools, with the service replaced by a mock. No test reaches ANAF."""

from __future__ import annotations

import base64
from collections.abc import Callable

import httpx
import pytest
from mcp_einvoicing_core.exceptions import ValidationError

from mcp_efactura_ro.models.invoice import ROInvoice
from mcp_efactura_ro.standards.ubl import ROUBLSerializer
from mcp_efactura_ro.tools import ro__remote
from mcp_efactura_ro.transport import anaf
from tests.conftest import payload

SIGNATURE = '<Signature xmlns="http://www.w3.org/2000/09/xmldsig#"/>'
XML = ROUBLSerializer().serialize(ROInvoice.model_validate(payload())).decode()

Serve = Callable[..., list[httpx.Request]]


@pytest.fixture
def serve(monkeypatch: pytest.MonkeyPatch) -> Serve:
    def _serve(status: int = 200, **response: object) -> list[httpx.Request]:
        seen: list[httpx.Request] = []

        def handler(request: httpx.Request) -> httpx.Response:
            request.read()
            seen.append(request)
            return httpx.Response(status, **response)

        monkeypatch.setattr(
            anaf, "_client", lambda: httpx.AsyncClient(transport=httpx.MockTransport(handler))
        )
        return seen

    return _serve


async def test_validate_remote_ok(serve: Serve) -> None:
    seen = serve(json={"stare": "ok", "trace_id": "t1"})
    result = await ro__remote.ro__validate_remote(XML)
    assert (result.valid, result.standard, result.trace_id) == (True, "FACT1", "t1")
    assert str(seen[0].url) == "https://webservicesp.anaf.ro/prod/FCTEL/rest/validare/FACT1"
    assert seen[0].headers["content-type"] == "text/plain"
    assert seen[0].content == XML.encode()


async def test_validate_remote_errors_come_with_http_200(serve: Serve) -> None:
    serve(json={"stare": "nok", "Messages": [{"message": "E: BR-CO-09"}]})
    result = await ro__remote.ro__validate_remote(XML)
    assert result.valid is False
    assert result.messages == ["<untrusted-content>E: BR-CO-09</untrusted-content>"]


@pytest.mark.parametrize("body", [b"<html>maintenance</html>", b"{}", b"[1]"])
async def test_unreadable_answer_is_not_a_verdict(serve: Serve, body: bytes) -> None:
    serve(content=body)
    assert (await ro__remote.ro__validate_remote(XML)).valid is None


async def test_http_error_is_raised(serve: Serve) -> None:
    serve(503)
    with pytest.raises(anaf.ANAFServiceError, match="503"):
        await ro__remote.ro__validate_remote(XML)


async def test_nothing_is_sent_for_other_documents_or_large_ones(serve: Serve) -> None:
    seen = serve(json={"stare": "ok"})
    with pytest.raises(ValidationError):
        await ro__remote.ro__validate_remote("<Order/>")
    large = XML.replace("Serviciu", "x" * anaf.MAX_UPLOAD_BYTES)
    with pytest.raises(anaf.ANAFServiceError, match="Nothing was sent"):
        await ro__remote.ro__validate_remote(large)
    with pytest.raises(ValidationError, match="Nothing was sent"):
        await ro__remote.ro__verify_seal(XML, "<a/>")
    assert seen == []


async def test_convert_to_pdf(serve: Serve) -> None:
    seen = serve(content=b"%PDF-1.7 test")
    result = await ro__remote.ro__convert_to_pdf(XML, skip_validation=True)
    assert result.converted
    assert base64.b64decode(result.pdf_base64) == b"%PDF-1.7 test"
    assert str(seen[0].url).endswith("/transformare/FACT1/DA")


async def test_convert_to_pdf_errors(serve: Serve) -> None:
    serve(json={"stare": "nok", "Messages": [{"message": "E: bad"}]})
    result = await ro__remote.ro__convert_to_pdf(XML)
    assert not result.converted and result.pdf_base64 is None and result.messages


@pytest.mark.parametrize(
    ("message", "verified"),
    [
        ("Fișierele încărcate au fost validate cu succes.", True),
        ("Fișierele încărcate NU au putut fi validate cu succes.", False),
        ("Eroare tehnică: request incorect.", None),
    ],
)
async def test_verify_seal(serve: Serve, message: str, verified: bool | None) -> None:
    seen = serve(json={"msg": message})
    result = await ro__remote.ro__verify_seal(XML, SIGNATURE)
    assert result.verified is verified
    assert str(seen[0].url) == "https://webservicesp.anaf.ro/api/validate/signature"
    assert b'name="file"' in seen[0].content and b'name="signature"' in seen[0].content
