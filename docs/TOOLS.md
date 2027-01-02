# Tool reference — `mcp_efactura_ro`

This file is generated from the MCP server's tool registry by `scripts/gen_tool_reference.py`. Do not edit it by hand; run the script instead.

**Tools:** 10

## `ro__build_credit_note`

Build a CIUS-RO UBL CreditNote (type 381) and validate it.

Same fields as ro__build_invoice. Amounts are positive. Name the invoice being credited in
preceding_invoice_reference (and preceding_invoice_date). This tool sends nothing.

| Parameter | Type | Required | Default | Description |
|---|---|---|---|---|
| `credit_note` | object | yes |  | Input of the credit note tool: the type code is 381. |

## `ro__build_invoice`

Build a CIUS-RO UBL Invoice (type 380, 384, 389 or 751) and validate it.

Fields follow EN 16931. For a Romanian address region is the county (RO-AB to RO-VS, see
ro__list_county_codes); in Bucharest (RO-B) the city is SECTOR1 to SECTOR6. A buyer needs
a vat_id or a legal_registration_id. All totals are inputs and are checked by the rules,
not calculated. Amounts have at most two decimals. Unknown field names are refused.
An intra-community supply (tax category K) needs delivery_date and delivery.address with the
country_code (BR-IC-11, BR-IC-12); CIUS-RO also asks there for the street, city and county
or region. ready_to_upload needs RO_CIUS_RULES_DIR and UBL_21_XSD_DIR. This tool sends
nothing.

| Parameter | Type | Required | Default | Description |
|---|---|---|---|---|
| `invoice` | object | yes |  | Input of the build tool: an unknown field name is refused instead of being dropped. |

## `ro__convert_to_pdf`

Turn a UBL Invoice or CreditNote into ANAF's PDF rendering.

THE INVOICE IS SENT TO ANAF (the Romanian tax authority), to its anonymous production
conversion service. Use it only when the user agrees that this document may leave the
machine. With skip_validation the PDF of an invalid XML may be wrong: ANAF does not
guarantee its content. The PDF is a rendering; the XML stays the record. Limit 5 MB.

| Parameter | Type | Required | Default | Description |
|---|---|---|---|---|
| `xml` | string | yes |  |  |
| `skip_validation` | boolean | no | `False` |  |

## `ro__list_county_codes`

List the county codes and Bucharest sector codes that CIUS-RO accepts in addresses.

_No parameters._

## `ro__parse_invoice`

Read a UBL Invoice or CreditNote (CIUS-RO) into structured data, on this machine.

The result is derived data; the XML stays the record. Use ro__validate_invoice to check it.

| Parameter | Type | Required | Default | Description |
|---|---|---|---|---|
| `xml` | string | yes |  |  |

## `ro__read_download_package`

Open the ZIP returned by the RO e-Factura download service (descarcare), on this machine.

Pass the ZIP as base64. It holds the invoice XML, or the list of errors, and the detached
signature of the Ministry of Finance. Invoices are parsed. Nothing is written to disk or
sent, and the signature is not verified.

| Parameter | Type | Required | Default | Description |
|---|---|---|---|---|
| `zip_base64` | string | yes |  |  |

## `ro__validate_invoice`

Validate a UBL Invoice or CreditNote against CIUS-RO, on this machine.

Runs the ANAF CIUS-RO rules (which include the EN 16931 rules) from the folder named by
RO_CIUS_RULES_DIR, and the UBL 2.1 schema from the folder named by UBL_21_XSD_DIR. A failed
check gives "invalid". When nothing fails but one of the two did not run, status is
"unavailable" and valid is never true. Nothing leaves the machine; use ro__validate_remote
to ask ANAF's own validator.

| Parameter | Type | Required | Default | Description |
|---|---|---|---|---|
| `xml` | string | yes |  |  |

## `ro__validate_remote`

Ask ANAF's validator about a UBL Invoice or CreditNote.

THE INVOICE IS SENT TO ANAF (the Romanian tax authority), to its anonymous production
validation service. Use it only when the user agrees that this document may leave the
machine. It does not register or submit the invoice in RO e-Factura. Limit 5 MB.
Use ro__validate_invoice to check locally.

| Parameter | Type | Required | Default | Description |
|---|---|---|---|---|
| `xml` | string | yes |  |  |

## `ro__validate_tax_id`

Check the format of a CUI / CIF (optional RO prefix, 1 to 10 digits) or a CNP (13 digits).

Format only: no check digit and no register lookup.

| Parameter | Type | Required | Default | Description |
|---|---|---|---|---|
| `value` | string | yes |  |  |

## `ro__verify_seal`

Check the Ministry of Finance signature of a downloaded invoice.

THE INVOICE AND ITS SIGNATURE ARE SENT TO ANAF (the Romanian tax authority), to its
anonymous production signature service. Use it only when the user agrees that they may
leave the machine. Pass both files exactly as they came in the download ZIP: a changed
byte breaks the signature. Limit 5 MB.

| Parameter | Type | Required | Default | Description |
|---|---|---|---|---|
| `xml` | string | yes |  |  |
| `signature_xml` | string | yes |  |  |
