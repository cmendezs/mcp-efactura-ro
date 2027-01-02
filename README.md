# mcp-efactura-ro 🇷🇴

<!-- mcp-name: io.github.cmendezs/mcp-efactura-ro -->

[![PyPI version](https://img.shields.io/pypi/v/mcp-efactura-ro.svg)](https://pypi.org/project/mcp-efactura-ro/)
![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)

## Introduction

A Python MCP server for Romanian e-invoicing (**RO e-Factura**). It builds, parses and validates
**CIUS-RO 1.0.1** invoices and credit notes (EN 16931, UBL 2.1), opens downloaded packages, and
can ask ANAF's anonymous services to validate, render or check a document. It is built on
[**mcp-einvoicing-core**](https://github.com/cmendezs/mcp-einvoicing-core), the shared base
library for e-invoicing MCP servers.

**Status: first release.** It does not upload to RO e-Factura: you upload the XML yourself. It
has not been tested against ANAF's services.

## Installation

```bash
uvx mcp-efactura-ro
```

From a clone, for development:

```bash
git clone https://github.com/cmendezs/mcp-efactura-ro.git
cd mcp-efactura-ro
uv sync --all-extras
```

## Configuration

| Variable | Adds | Folder content |
|---|---|---|
| `RO_CIUS_RULES_DIR` | The ANAF CIUS-RO rules. Without them no invoice is ever reported valid | `EN16931-CIUS_RO-UBL-validation.xslt` and `release.json` |
| `UBL_21_XSD_DIR` | The UBL 2.1 schema check. Without it no invoice is ever reported valid | `common/` and `maindoc/` of the OASIS UBL 2.1 schemas |

This package does not ship the ANAF rules, because not all of their files carry a licence that
allows it. Download the validation artefacts (version 1.0.9) from ANAF, unzip them, and compile
the main Schematron file once (about one minute):

```bash
uvx --from "mcp-einvoicing-core[xslt2]" mcp-einvoicing-compile-rules ro16931-ubl-1.0.9/EN16931-CIUS_RO-UBL-validation.sch --out /path/to/ro-cius/1.0.9 --version 1.0.9
```

**Both variables are needed for a `valid` result.** The UBL 2.1 schemas are the `xsd/` folder of
the [OASIS UBL 2.1 distribution](http://docs.oasis-open.org/ubl/os-UBL-2.1/); this repository
also holds a copy in `specs/ubl-2.1/`. They are not part of the installed package.

Use the file at the top of the archive. The `preprocessed/` folder holds older versions.
Compiling runs the expressions in the source file, so compile only files you trust.

## Claude Desktop integration

Add to `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "efactura-ro": {
      "command": "uvx",
      "args": [
        "mcp-efactura-ro"
      ],
      "env": {
        "RO_CIUS_RULES_DIR": "/path/to/ro-cius/1.0.9",
        "UBL_21_XSD_DIR": "/path/to/ubl-2.1"
      }
    }
  }
}
```

## Cursor integration

Add the same block to either file, then reload Cursor:

- Global: `~/.cursor/mcp.json`
- Project: `.cursor/mcp.json`

```json
{
  "mcpServers": {
    "efactura-ro": {
      "command": "uvx",
      "args": [
        "mcp-efactura-ro"
      ],
      "env": {
        "RO_CIUS_RULES_DIR": "/path/to/ro-cius/1.0.9",
        "UBL_21_XSD_DIR": "/path/to/ubl-2.1"
      }
    }
  }
}
```

## Kiro integration

Add to either file. Kiro reloads MCP configuration on save.

- Global: `~/.kiro/settings/mcp.json`
- Workspace: `.kiro/settings/mcp.json`

```json
{
  "mcpServers": {
    "efactura-ro": {
      "command": "uvx",
      "args": [
        "mcp-efactura-ro"
      ],
      "env": {
        "RO_CIUS_RULES_DIR": "/path/to/ro-cius/1.0.9",
        "UBL_21_XSD_DIR": "/path/to/ubl-2.1"
      },
      "disabled": false,
      "autoApprove": []
    }
  }
}
```

Security tip: use `"VAR_NAME": "${VAR_NAME}"` interpolation for any value you do not want in
this file. This server needs no secrets. Keep the three ANAF tools out of `autoApprove`: they
send the document to ANAF.

## Available tools

### On your machine

- `ro__build_invoice`: builds an invoice (380, 384, 389 or 751) and validates it
- `ro__build_credit_note`: builds a credit note (381) and validates it
- `ro__parse_invoice`: reads a UBL invoice or credit note into structured data
- `ro__validate_invoice`: CIUS-RO rules and the UBL 2.1 schema
- `ro__validate_tax_id`: format of a CUI or CNP (no check digit)
- `ro__list_county_codes`: county codes and Bucharest sector codes
- `ro__read_download_package`: opens the ZIP of the RO e-Factura download service

### Sent to ANAF

**These three tools send the document to ANAF**, the Romanian tax authority, to its anonymous
production services. Use them only when the document may leave your machine. They do not
register or submit an invoice. Limit: 5 MB.

- `ro__validate_remote`: ANAF's validator
- `ro__convert_to_pdf`: ANAF's PDF rendering
- `ro__verify_seal`: checks the Ministry of Finance signature of a downloaded invoice

Parameters are listed in [`docs/TOOLS.md`](docs/TOOLS.md).

`ready_to_upload` is true only when the CIUS-RO rules and the UBL 2.1 schema check both ran and
passed. A failed check gives `invalid`. When nothing fails but one of the two did not run, the
status is `unavailable`, never a pass.

**Intra-community supplies (tax category `K`)** need `delivery_date` and `delivery.address` with
`country_code` (`BR-IC-11`, `BR-IC-12`). CIUS-RO also asks for the street, city and county or
region of that address, also outside Romania.

**Amounts have at most two decimals.** An amount with more is refused, because it would be
rounded. Unit prices, quantities and percentages are written in full.

**Other currencies need the VAT total in RON.** Set `vat_accounting_currency_code` to `RON` and
`tax_total_in_accounting_currency`. Nothing is converted for you.

**Advice never changes the verdict.** A VAT rate that does not fit the supply date (21% and 11%
from 2025-08-01) gives a warning only, because advance payments and transitional cases can carry
an earlier rate.

## Limits

- No upload, status or download calls; no OAuth2.
- UBL only, no CII.
- Item attributes and the payee are not mapped: they are neither written nor read.
- A line allowance or charge with a negative amount cannot be built or read, although the rules
  accept it.
- CUI numbers are checked for format only.

## Architecture

`ROInvoice` and `ROParty` subclass `EN16931PintInvoice` and `EN16931ExtendedParty` from
`mcp-einvoicing-core`, which also provides the UBL serializer and parser, the rules loader and
safe ZIP reading. This package adds the party identifiers, the CIUS-RO input checks and the ANAF
service calls.

## Vendor neutrality

Compliance logic is built and validated locally. No signing keys are involved, and none leave
your infrastructure. RO e-Factura is a government platform that you use directly: no
intermediary is involved.

## Supported standards

- CIUS-RO 1.0.1 (`urn:cen.eu:en16931:2017#compliant#urn:efactura.mfinante.ro:CIUS-RO:1.0.1`)
- ANAF validation artefacts 1.0.9, which include their own EN 16931 rules
- UBL 2.1

Sources and open points are listed in [`specs/README.md`](specs/README.md).

## Tests

```bash
uv run pytest
```

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

## Other e-invoicing MCP servers

| Country | Server |
|---------|--------|
| 🌍 Global | [mcp-einvoicing-core](https://github.com/cmendezs/mcp-einvoicing-core) |
| 🇧🇪 Belgium | [mcp-einvoicing-be](https://github.com/cmendezs/mcp-einvoicing-be) |
| 🇧🇷 Brazil | [mcp-nfe-br](https://github.com/cmendezs/mcp-nfe-br) |
| 🇭🇷 Croatia | [mcp-eracun-hr](https://github.com/cmendezs/mcp-eracun-hr) |
| 🇫🇷 France | [mcp-facture-electronique-fr](https://github.com/cmendezs/mcp-facture-electronique-fr) |
| 🇩🇪 Germany | [mcp-einvoicing-de](https://github.com/cmendezs/mcp-einvoicing-de) |
| 🇬🇷 Greece | [mcp-mydata-gr](https://github.com/cmendezs/mcp-mydata-gr) |
| 🇮🇳 India | [mcp-einvoicing-in](https://github.com/cmendezs/mcp-einvoicing-in) |
| 🇮🇹 Italy | [mcp-fattura-elettronica-it](https://github.com/cmendezs/mcp-fattura-elettronica-it) |
| 🇲🇽 Mexico | [mcp-cfdi-mx](https://github.com/cmendezs/mcp-cfdi-mx) |
| 🇴🇲 Oman | [mcp-fawtara-om](https://github.com/cmendezs/mcp-fawtara-om) |
| 🇵🇱 Poland | [mcp-ksef-pl](https://github.com/cmendezs/mcp-ksef-pl) |
| 🇷🇴 Romania | [mcp-efactura-ro](https://github.com/cmendezs/mcp-efactura-ro) |
| 🇸🇦 Saudi Arabia | [mcp-zatca-sa](https://github.com/cmendezs/mcp-zatca-sa) |
| 🇸🇬 Singapore | [mcp-invoicenow-sg](https://github.com/cmendezs/mcp-invoicenow-sg) |
| 🇸🇰 Slovakia | [mcp-elektronicka-faktura-sk](https://github.com/cmendezs/mcp-elektronicka-faktura-sk) |
| 🇪🇸 Spain | [mcp-facturacion-electronica-es](https://github.com/cmendezs/mcp-facturacion-electronica-es) |
| 🇦🇪 United Arab Emirates | [mcp-einvoicing-ae](https://github.com/cmendezs/mcp-einvoicing-ae) |

## License

This project is licensed under the **Apache 2.0** license: see [LICENSE](LICENSE) for details.
For the full version history, see [CHANGELOG.md](CHANGELOG.md).
