"""ANAF's anonymous web services: validation, XML to PDF and signature check.

They exist in production only, need no authentication, and receive the document. ANAF reports
errors with HTTP 200, so every response body is inspected.
"""

from __future__ import annotations

import httpx
from mcp_einvoicing_core.exceptions import EInvoicingError
from mcp_einvoicing_core.http_client import build_default_ssl_context, build_hardened_async_client

HOST = "https://webservicesp.anaf.ro"
VALIDATE_URL = HOST + "/prod/FCTEL/rest/validare/{standard}"
TRANSFORM_URL = HOST + "/prod/FCTEL/rest/transformare/{standard}"
SIGNATURE_URL = HOST + "/api/validate/signature"
# The validation service refuses larger files.
MAX_UPLOAD_BYTES = 5 * 1024 * 1024
MAX_RESPONSE_BYTES = 20 * 1024 * 1024


class ANAFServiceError(EInvoicingError):
    """The ANAF service could not be reached or gave an answer that cannot be read."""


def _client() -> httpx.AsyncClient:
    return build_hardened_async_client(HOST, timeout=60.0, ssl_context=build_default_ssl_context())


def _check_size(*documents: bytes) -> None:
    if sum(len(d) for d in documents) > MAX_UPLOAD_BYTES:
        raise ANAFServiceError("The document is over ANAF's 5 MB limit. Nothing was sent.")


async def _post(
    url: str,
    *,
    content: bytes | None = None,
    headers: dict[str, str] | None = None,
    files: dict[str, tuple[str, bytes, str]] | None = None,
) -> bytes:
    try:
        async with (
            _client() as client,
            client.stream("POST", url, content=content, headers=headers, files=files) as response,
        ):
            if response.status_code != 200:
                raise ANAFServiceError(f"ANAF answered HTTP {response.status_code}.")
            body = bytearray()
            async for chunk in response.aiter_bytes():
                body += chunk
                if len(body) > MAX_RESPONSE_BYTES:
                    raise ANAFServiceError("ANAF's answer is over the size limit.")
    except httpx.HTTPError as exc:
        raise ANAFServiceError(f"ANAF could not be reached: {type(exc).__name__}.") from exc
    return bytes(body)


async def validate(document: bytes, standard: str) -> bytes:
    _check_size(document)
    return await _post(
        VALIDATE_URL.format(standard=standard),
        content=document,
        headers={"Content-Type": "text/plain"},
    )


async def transform(document: bytes, standard: str, *, skip_validation: bool) -> bytes:
    _check_size(document)
    url = TRANSFORM_URL.format(standard=standard)
    return await _post(
        url + "/DA" if skip_validation else url,
        content=document,
        headers={"Content-Type": "text/plain"},
    )


async def check_signature(document: bytes, signature: bytes) -> bytes:
    _check_size(document, signature)
    return await _post(
        SIGNATURE_URL,
        files={
            "file": ("invoice.xml", document, "text/xml"),
            "signature": ("signature.xml", signature, "text/xml"),
        },
    )
