# mcp-efactura-ro: specification assets

Normative source material for Romanian RO e-Factura. All files were supplied by the maintainer.
This folder is not part of the wheel or of the source distribution.

**Licences.** Seven files inside `rules/ro16931-ubl-1.0.9.zip` are under EUPL 1.2;
`cius-ro/RO16931-rules.sch` carries no licence statement. The other documents are public
authority publications whose reuse terms have not been verified. The UBL schemas are OASIS
files with their own copyright notice.

## Directory layout

- `rules/`: ANAF validation artefacts and their release note
- `api/`: ANAF web service descriptions, call limits, FAQ and OAuth registration guide
- `law/`: laws and VAT rate documents
- `samples/`: ANAF sample files
- `ubl-2.1/`: UBL 2.1 schemas, as distributed with ANAF's validator

## Sources and versions

The authority URL is the publisher's site. It was not fetched to build this table.

| Standard | Version | Authority URL | Retrieved |
|---|---|---|---|
| CIUS-RO validation artefacts (`rules/ro16931-ubl-1.0.9.zip`) | 1.0.9, 2024-06-05 | https://efactura.mfinante.ro | 2026-12-31 |
| RO e-Factura web services (`api/`) | n/a | https://efactura.mfinante.ro | 2026-12-31 |
| OAuth2 registration (`api/Oauth_procedura_inregistrare_aplicatii_portal_ANAF.pdf`) | n/a | https://anaf.ro | 2026-12-31 |
| Law 141/2025 VAT rates (`law/tva_2025.pdf`) | in force 2025-08-01 | https://www.anaf.ro | 2026-12-31 |
| OUG 120/2021 (`law/OUG_120_2021.pdf`) | original text, not consolidated | https://www.anaf.ro | 2026-12-31 |
| Law 296/2023, OUG 69 (`law/`) | n/a | https://www.anaf.ro | 2026-12-31 |
| OASIS UBL (`ubl-2.1/`) | 2.1 | http://docs.oasis-open.org/ubl/os-UBL-2.1/ | 2026-12-31 |

Left out: the ANAF validator, seal verifier and invoice generator programs (no licence for
redistribution), press releases, and SAF-T (D406) material, which is accounting reporting and
not invoicing.

## Observations on the supplied files

- The samples in `samples/` carry the identifier `CIUS-RO:1.0.0`, which rules 1.0.9 reject
  (`BR-RO-001`).
- The `preprocessed/` folder of the rules archive holds versions 1.0.5 and 1.0.8.

## Pending specs

| Document | Status | Notes |
|---|---|---|
| CIUS-RO 1.0.1 specification text | `[NEED:]` | the rules are the only local source |
| Confirmation that rules 1.0.9 are current | `[NEED:]` | |
| Official CUI check-digit algorithm | `[NEED:]` | format check only until then |
| Consolidated OUG 120/2021 | `[NEED:]` | needed before this package states any mandate rule |
| Signed ZIP from the test environment | `[NEED:]` | checks the reading of real download packages |
| Official list of county names | `[NEED:]` | only codes are listed |
