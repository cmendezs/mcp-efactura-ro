# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [Unreleased]

## [0.1.1] - 2027-01-02

### Changed (breaking)

- A document is reported `valid` (and a built one `ready_to_upload`) only when both the CIUS-RO
  rules and the UBL 2.1 schema check ran and passed. Without `UBL_21_XSD_DIR` the status is now
  `unavailable`, where it was `valid` before, although a malformed document could pass. Set
  `UBL_21_XSD_DIR` to keep a `valid` result.
- `ROInvoice` and `ROParty` are now based on `EN16931PintInvoice` and `EN16931ExtendedParty`.
- Requires `mcp-einvoicing-core` 1.46.1 or later.

### Fixed

- Intra-community invoices and credit notes (tax category `K`) can be built: `delivery`, with
  the deliver-to address, is now written and read (`BR-IC-12`).

### Added

- Other delivery details, line period and country of origin, preceding invoice UUID and status,
  exchange rate, and further optional fields of the shared EN 16931 model are written and read.

## [0.1.0] - 2026-12-31

### Added

- `ro__build_invoice` and `ro__build_credit_note`: CIUS-RO 1.0.1 UBL for type codes 380, 381,
  384, 389 and 751.
- `ro__parse_invoice`, `ro__validate_invoice`, `ro__validate_tax_id`, `ro__list_county_codes`
  and `ro__read_download_package`.
- `ro__validate_remote`, `ro__convert_to_pdf` and `ro__verify_seal`, which send the document to
  ANAF.
- CIUS-RO rules from a local folder (`RO_CIUS_RULES_DIR`), UBL 2.1 schemas from
  `UBL_21_XSD_DIR`.

### Known limits

- No upload, status or download calls.
- The delivery address and item attributes are not mapped.
- CUI numbers are checked for format only.
- Not tested against ANAF's services.
