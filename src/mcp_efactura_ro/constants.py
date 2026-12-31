"""Values taken from the CIUS-RO 1.0.9 validation rules and the ANAF web service description."""

CIUS_RO_PROFILE = "urn:cen.eu:en16931:2017#compliant#urn:efactura.mfinante.ro:CIUS-RO:1.0.1"
RULES_VERSION = "1.0.9"

# BR-RO-020: 381 is a UBL CreditNote, the other codes are a UBL Invoice.
INVOICE_TYPE_CODES = ("380", "384", "389", "751")
CREDIT_NOTE_TYPE_CODE = "381"

# BR-RO-110 / BR-RO-111: ISO 3166-2:RO.
COUNTY_CODES = (
    "RO-AB", "RO-AG", "RO-AR", "RO-B", "RO-BC", "RO-BH", "RO-BN", "RO-BR", "RO-BT", "RO-BV",
    "RO-BZ", "RO-CJ", "RO-CL", "RO-CS", "RO-CT", "RO-CV", "RO-DB", "RO-DJ", "RO-GJ", "RO-GL",
    "RO-GR", "RO-HD", "RO-HR", "RO-IF", "RO-IL", "RO-IS", "RO-MH", "RO-MM", "RO-MS", "RO-NT",
    "RO-OT", "RO-PH", "RO-SB", "RO-SJ", "RO-SM", "RO-SV", "RO-TL", "RO-TM", "RO-TR", "RO-VL",
    "RO-VN", "RO-VS",
)  # fmt: skip
BUCHAREST = "RO-B"
# BR-RO-100 / BR-RO-101: the city of a Bucharest address is one of these.
BUCHAREST_SECTORS = ("SECTOR1", "SECTOR2", "SECTOR3", "SECTOR4", "SECTOR5", "SECTOR6")

RULES_DIR_ENV = "RO_CIUS_RULES_DIR"
RULES_STYLESHEET = "EN16931-CIUS_RO-UBL-validation.xslt"
UBL_DIR_ENV = "UBL_21_XSD_DIR"
