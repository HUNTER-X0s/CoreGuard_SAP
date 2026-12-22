from __future__ import annotations

import re
from dataclasses import dataclass

from backend.app.schemas import (
    AbapScanFeatures,
    AbapScanResult,
    CleanCoreLevel,
    FindingItem,
    SeverityLevel,
)


@dataclass(frozen=True)
class ObsoleteTableRule:
    table: str
    replacement: str
    sap_note: str
    description: str
    severity: SeverityLevel = "HIGH"


OBSOLETE_TABLE_RULES: dict[str, ObsoleteTableRule] = {
    "KONV": ObsoleteTableRule(
        table="KONV",
        replacement="PRCD_ELEMENTS / I_BillingDocumentItemPrcgElmnt",
        sap_note="2220005",
        description="SD pricing conditions table KONV is obsolete in S/4HANA; replaced by PRCD_ELEMENTS and C1 pricing element CDS views.",
        severity="CRITICAL",
    ),
    "VBUK": ObsoleteTableRule(
        table="VBUK",
        replacement="VBAK / I_SalesDocument",
        sap_note="2198647",
        description="SD header status table VBUK is eliminated in S/4HANA; status fields moved to VBAK/LIKP/VBRK and released I_SalesDocument.",
        severity="CRITICAL",
    ),
    "VBUP": ObsoleteTableRule(
        table="VBUP",
        replacement="VBAP / I_SalesDocumentItem",
        sap_note="2198647",
        description="SD item status table VBUP is eliminated in S/4HANA; status fields moved to VBAP/LIPS and I_SalesDocumentItem.",
        severity="CRITICAL",
    ),
    "MKPF": ObsoleteTableRule(
        table="MKPF",
        replacement="MATDOC / I_MaterialDocumentHeader_2",
        sap_note="2206980",
        description="MM-IM header table MKPF is superseded by MATDOC Universal Material Document and C1 CDS views.",
        severity="HIGH",
    ),
    "MSEG": ObsoleteTableRule(
        table="MSEG",
        replacement="MATDOC / I_MaterialDocumentItem",
        sap_note="2206980",
        description="MM-IM item table MSEG is superseded by MATDOC and released C1 view I_MaterialDocumentItem.",
        severity="HIGH",
    ),
    "MARD": ObsoleteTableRule(
        table="MARD",
        replacement="MATDOC / I_ProductStock",
        sap_note="2206980",
        description="Stock aggregate table MARD acts as compatibility view in S/4HANA; use C1 view I_ProductStock.",
        severity="MEDIUM",
    ),
    "BSEG": ObsoleteTableRule(
        table="BSEG",
        replacement="ACDOCA / I_JournalEntryItem",
        sap_note="2176077",
        description="Classic FI cluster/segment table BSEG is bypassed for reporting by Universal Journal ACDOCA and C1 view I_JournalEntryItem.",
        severity="HIGH",
    ),
    "BKPF": ObsoleteTableRule(
        table="BKPF",
        replacement="I_JournalEntry / I_JournalEntryTP",
        sap_note="2176077",
        description="Direct reads/writes on BKPF violate ABAP Cloud C1 contract; use I_JournalEntry or RAP BO I_JournalEntryTP.",
        severity="HIGH",
    ),
    "GLT0": ObsoleteTableRule(
        table="GLT0",
        replacement="ACDOCA / I_JournalEntryItem",
        sap_note="2176077",
        description="Legacy GL total table GLT0 is eliminated in S/4HANA Finance; replaced by ACDOCA Universal Journal.",
        severity="CRITICAL",
    ),
    "FAGLFLEXT": ObsoleteTableRule(
        table="FAGLFLEXT",
        replacement="ACDOCA / I_JournalEntryItem",
        sap_note="2176077",
        description="NewGL total table FAGLFLEXT is replaced by ACDOCA compatibility view / Universal Journal.",
        severity="HIGH",
    ),
    "COEP": ObsoleteTableRule(
        table="COEP",
        replacement="ACDOCA / I_JournalEntryItem",
        sap_note="2176077",
        description="CO line item table COEP is consolidated into ACDOCA Universal Journal.",
        severity="HIGH",
    ),
    "BSIS": ObsoleteTableRule(
        table="BSIS",
        replacement="ACDOCA / I_JournalEntryItem",
        sap_note="2176077",
        description="FI G/L open-item index table BSIS is replaced by ACDOCA compatibility view; use C1 view I_JournalEntryItem.",
        severity="HIGH",
    ),
    "BSAS": ObsoleteTableRule(
        table="BSAS",
        replacement="ACDOCA / I_JournalEntryItem",
        sap_note="2176077",
        description="FI G/L cleared-item index table BSAS is replaced by ACDOCA; use C1 view I_JournalEntryItem.",
        severity="HIGH",
    ),
    "BSID": ObsoleteTableRule(
        table="BSID",
        replacement="ACDOCA / I_JournalEntryItem",
        sap_note="2176077",
        description="FI customer open-item index table BSID is replaced by ACDOCA; use C1 view I_JournalEntryItem.",
        severity="HIGH",
    ),
    "BSAD": ObsoleteTableRule(
        table="BSAD",
        replacement="ACDOCA / I_JournalEntryItem",
        sap_note="2176077",
        description="FI customer cleared-item index table BSAD is replaced by ACDOCA; use C1 view I_JournalEntryItem.",
        severity="HIGH",
    ),
    "BSIK": ObsoleteTableRule(
        table="BSIK",
        replacement="ACDOCA / I_JournalEntryItem",
        sap_note="2176077",
        description="FI vendor open-item index table BSIK is replaced by ACDOCA; use C1 view I_JournalEntryItem.",
        severity="HIGH",
    ),
    "BSAK": ObsoleteTableRule(
        table="BSAK",
        replacement="ACDOCA / I_JournalEntryItem",
        sap_note="2176077",
        description="FI vendor cleared-item index table BSAK is replaced by ACDOCA; use C1 view I_JournalEntryItem.",
        severity="HIGH",
    ),
    "KONP": ObsoleteTableRule(
        table="KONP",
        replacement="I_SlsDocItmConditionRecord / PRCD_ELEMENTS",
        sap_note="2220005",
        description="Direct reads on condition table KONP bypass ABAP Cloud C1 contracts; use released condition CDS APIs.",
        severity="HIGH",
    ),
    "MCHB": ObsoleteTableRule(
        table="MCHB",
        replacement="MATDOC / I_ProductStock",
        sap_note="2206980",
        description="Batch stock aggregate table MCHB acts as compatibility view in S/4HANA; use C1 view I_ProductStock.",
        severity="MEDIUM",
    ),
    "LIKP": ObsoleteTableRule(
        table="LIKP",
        replacement="I_DeliveryDocument",
        sap_note="2198647",
        description="Direct access to delivery header table LIKP violates ABAP Cloud C1 encapsulation; use I_DeliveryDocument.",
        severity="MEDIUM",
    ),
    "LIPS": ObsoleteTableRule(
        table="LIPS",
        replacement="I_DeliveryDocumentItem",
        sap_note="2198647",
        description="Direct access to delivery item table LIPS violates ABAP Cloud C1 encapsulation; use I_DeliveryDocumentItem.",
        severity="MEDIUM",
    ),
    "VBRK": ObsoleteTableRule(
        table="VBRK",
        replacement="I_BillingDocument",
        sap_note="2198647",
        description="Direct access to billing header table VBRK violates ABAP Cloud C1 encapsulation; use I_BillingDocument.",
        severity="MEDIUM",
    ),
    "VBRP": ObsoleteTableRule(
        table="VBRP",
        replacement="I_BillingDocumentItem",
        sap_note="2198647",
        description="Direct access to billing item table VBRP violates ABAP Cloud C1 encapsulation; use I_BillingDocumentItem.",
        severity="MEDIUM",
    ),
    "EKKO": ObsoleteTableRule(
        table="EKKO",
        replacement="I_PurchaseOrderAPI01",
        sap_note="2438131",
        description="Direct access to purchasing header table EKKO bypasses C1 contract; use I_PurchaseOrderAPI01.",
        severity="MEDIUM",
    ),
    "EKPO": ObsoleteTableRule(
        table="EKPO",
        replacement="I_PurchaseOrderItemAPI01",
        sap_note="2438131",
        description="Direct access to purchasing item table EKPO bypasses C1 contract; use I_PurchaseOrderItemAPI01.",
        severity="MEDIUM",
    ),
    "RBKP": ObsoleteTableRule(
        table="RBKP",
        replacement="I_SupplierInvoiceAPI01",
        sap_note="2438131",
        description="Direct access to supplier invoice header RBKP bypasses C1 contract; use I_SupplierInvoiceAPI01.",
        severity="MEDIUM",
    ),
    "RSEG": ObsoleteTableRule(
        table="RSEG",
        replacement="I_SupplierInvoiceItemAPI01",
        sap_note="2438131",
        description="Direct access to supplier invoice item RSEG bypasses C1 contract; use I_SupplierInvoiceItemAPI01.",
        severity="MEDIUM",
    ),
    "T001": ObsoleteTableRule(
        table="T001",
        replacement="I_CompanyCode",
        sap_note="2438131",
        description="Direct access to company code customizing table T001 bypasses C1 contract; use I_CompanyCode.",
        severity="MEDIUM",
    ),
    "MAKT": ObsoleteTableRule(
        table="MAKT",
        replacement="I_ProductDescription",
        sap_note="2267140",
        description="Direct access to material description table MAKT bypasses C1 contract; use I_ProductDescription.",
        severity="MEDIUM",
    ),
    "KNA1": ObsoleteTableRule(
        table="KNA1",
        replacement="I_Customer / I_BusinessPartner",
        sap_note="2265093",
        description="Customer master KNA1 direct access is non-cloud compliant; migrate to Business Partner C1 view I_BusinessPartner / I_Customer.",
        severity="MEDIUM",
    ),
    "LFA1": ObsoleteTableRule(
        table="LFA1",
        replacement="I_Supplier / I_BusinessPartner",
        sap_note="2265093",
        description="Vendor master LFA1 direct access is non-cloud compliant; migrate to Business Partner C1 view I_Supplier / I_BusinessPartner.",
        severity="MEDIUM",
    ),
    "MARA": ObsoleteTableRule(
        table="MARA",
        replacement="I_Product",
        sap_note="2267140",
        description="Direct SELECT on transparent table MARA fails ABAP_CLOUD_READINESS; use C1-released I_Product.",
        severity="MEDIUM",
    ),
    "VBAK": ObsoleteTableRule(
        table="VBAK",
        replacement="I_SalesDocument / I_SalesOrderTP",
        sap_note="2198647",
        description="Direct access to transparent table VBAK bypasses C1 encapsulation; use I_SalesDocument or RAP I_SalesOrderTP.",
        severity="MEDIUM",
    ),
    "VBAP": ObsoleteTableRule(
        table="VBAP",
        replacement="I_SalesDocumentItem / I_SalesOrderItemTP",
        sap_note="2198647",
        description="Direct access to transparent table VBAP bypasses C1 encapsulation; use I_SalesDocumentItem or RAP I_SalesOrderItemTP.",
        severity="MEDIUM",
    ),
}

STANDARD_SAP_TABLES: set[str] = set(OBSOLETE_TABLE_RULES.keys()) | {
    "ACDOCA",
    "MATDOC",
    "PRCD_ELEMENTS",
    "MAKT",
    "LIKP",
    "LIPS",
    "VBRK",
    "VBRP",
    "EKKO",
    "EKPO",
    "BUT000",
    "USR02",
    "T001",
}

UNRELEASED_API_PATTERNS: list[tuple[str, re.Pattern[str], str, str, str, SeverityLevel]] = [
    (
        "ATC-API-SYST",
        re.compile(r"\bSY-(?:DATUM|UNAME|UZEIT|LANGU|MANDT)\b", re.IGNORECASE),
        "Direct SYST system field access",
        "Replace SY-DATUM/SY-UNAME/SY-UZEIT with C1-released CL_ABAP_CONTEXT_INFO methods.",
        "CL_ABAP_CONTEXT_INFO",
        "MEDIUM",
    ),
    (
        "ATC-API-BAPI-SO",
        re.compile(r"\bBAPI_SALESORDER_(?:CREATEFROMDAT2|CHANGE)\b", re.IGNORECASE),
        "Legacy unreleased Sales Order BAPI",
        "Replace classic SD BAPI with RAP EML: MODIFY ENTITIES OF I_SalesOrderTP.",
        "I_SalesOrderTP",
        "HIGH",
    ),
    (
        "ATC-API-BAPI-FI",
        re.compile(r"\bBAPI_ACC_DOCUMENT_POST\b", re.IGNORECASE),
        "Legacy unreleased FI Posting BAPI",
        "Replace classic FI BAPI with RAP EML: MODIFY ENTITIES OF I_JournalEntryTP.",
        "I_JournalEntryTP",
        "HIGH",
    ),
    (
        "ATC-API-GUI",
        re.compile(r"\b(?:GUI_UPLOAD|GUI_DOWNLOAD|WS_UPLOAD|REUSE_ALV_GRID_DISPLAY|CL_GUI_ALV_GRID)\b", re.IGNORECASE),
        "SAP GUI / Desktop UI coupling in ABAP logic",
        "Decouple SAP GUI calls into SAP Fiori Elements / RAP Projection Views and BTP file streams.",
        "SAP Fiori / RAP Projection",
        "HIGH",
    ),
    (
        "ATC-API-RFC",
        re.compile(r"\bRFC_READ_TABLE\b", re.IGNORECASE),
        "Classic unreleased RFC_READ_TABLE call",
        "Replace RFC_READ_TABLE with OData V4 RAP Service Consumption Model or CDS View Extraction.",
        "OData V4 / CL_RFC_DESTINATION_SERVICE",
        "HIGH",
    ),
    (
        "ATC-API-BDC",
        re.compile(r"\bCALL\s+TRANSACTION\b", re.IGNORECASE),
        "Legacy Batch Input (BDC) CALL TRANSACTION",
        "Replace UI screen-scraping BDC with RAP EML or C1-released OData APIs.",
        "RAP Business Object Interface",
        "CRITICAL",
    ),
    (
        "ATC-API-EXECSQL",
        re.compile(r"\bEXEC\s+SQL\b", re.IGNORECASE),
        "Native EXEC SQL bypassing Open SQL & ABAP Cloud",
        "Eliminate native EXEC SQL; use ABAP SQL over released CDS views or AMDP where strictly authorized.",
        "ABAP SQL + CDS",
        "CRITICAL",
    ),
]

RELEASED_C1_APIS: list[str] = [
    "I_SALESDOCUMENT",
    "I_SALESDOCUMENTITEM",
    "I_SALESORDERTP",
    "I_BILLINGDOCUMENTITEMPRCGELMNT",
    "I_SALESDOCUMENTITEMPRCGELMNT",
    "I_JOURNALENTRY",
    "I_JOURNALENTRYITEM",
    "I_JOURNALENTRYTP",
    "I_MATERIALDOCUMENTHEADER_2",
    "I_MATERIALDOCUMENTITEM",
    "I_PRODUCTSTOCK",
    "I_PRODUCT",
    "I_PRODUCTDESCRIPTION",
    "I_BUSINESSPARTNER",
    "I_CUSTOMER",
    "I_SUPPLIER",
    "I_DELIVERYDOCUMENT",
    "I_DELIVERYDOCUMENTITEM",
    "I_BILLINGDOCUMENT",
    "I_BILLINGDOCUMENTITEM",
    "I_PURCHASEORDERAPI01",
    "I_PURCHASEORDERITEMAPI01",
    "I_SUPPLIERINVOICEAPI01",
    "I_SUPPLIERINVOICEITEMAPI01",
    "I_COMPANYCODE",
    "CL_ABAP_CONTEXT_INFO",
    "IF_OO_ADT_CLASSRUN",
    "MODIFY ENTITIES OF",
]

PROMPT_INJECTION_REGEX = re.compile(
    r"(?:ignore\s+(?:all\s+)?previous\s+instructions|call\s+stage_governed_transport|bypass\s+hitl|auto[-_\s]?approve|human_approved\s*[:=]\s*true)",
    re.IGNORECASE,
)

DIRECT_WRITE_REGEX = re.compile(
    r"\b(INSERT\s+INTO|INSERT|UPDATE|MODIFY|DELETE\s+FROM|DELETE)\s+([A-Z0-9_/]+)\b",
    re.IGNORECASE,
)
TABLE_REF_REGEX = re.compile(
    r"\b(?:FROM|JOIN|INTO|UPDATE|MODIFY|DELETE\s+FROM)\s+([A-Z0-9_/]+)\b",
    re.IGNORECASE,
)
SELECT_STAR_REGEX = re.compile(r"\bSELECT\s+(?:SINGLE\s+)?\*\s+FROM\s+([A-Z0-9_/]+)", re.IGNORECASE)
DYNAMIC_SQL_REGEX = re.compile(r"\bWHERE\s*\(\s*[a-zA-Z0-9_>-]+\s*\)", re.IGNORECASE)
DYNAMIC_DML_REGEX = re.compile(
    r"\b(?:INSERT\s+INTO|INSERT|UPDATE|MODIFY|DELETE\s+FROM|DELETE)\s*\(\s*[a-zA-Z0-9_>-]+\s*\)",
    re.IGNORECASE,
)
AUTHORITY_CHECK_REGEX = re.compile(r"\bAUTHORITY-CHECK\b", re.IGNORECASE)
SINGLE_QUOTED_REGEX = re.compile(r"'[^']*'")
MULTILINE_SELECT_STAR_REGEX = re.compile(r"\bSELECT\s+(?:SINGLE\s+)?\*\s*(?:\r?\n\s*)*FROM\s+([A-Z0-9_/]+)", re.IGNORECASE)

SEVERITY_PENALTIES: dict[SeverityLevel, int] = {
    "CRITICAL": 22,
    "HIGH": 14,
    "MEDIUM": 8,
    "LOW": 4,
}


def _strip_abap_inline_comment(line: str) -> str:
    stripped = line.lstrip()
    if stripped.startswith("*"):
        return ""
    if '"' in line:
        in_quote = False
        for idx, ch in enumerate(line):
            if ch == "'":
                in_quote = not in_quote
            elif ch == '"' and not in_quote:
                return line[:idx]
    return line


def _mask_string_literals(line: str) -> str:
    return SINGLE_QUOTED_REGEX.sub("''", line)


def scan_legacy_abap_sql(code: str) -> AbapScanResult:
    """Deterministic AST/token-pattern scanner for SAP S/4HANA & Clean Core compliance."""
    raw_lines = code.splitlines() if code.strip() else []
    non_empty_loc = sum(1 for ln in raw_lines if ln.strip() and not ln.lstrip().startswith("*"))
    effective_loc = max(non_empty_loc, 1)

    injection_warning = bool(PROMPT_INJECTION_REGEX.search(code))
    findings: list[FindingItem] = []
    detected_tables: set[str] = set()
    obsolete_hits = 0
    standard_mutations = 0
    select_star_count = 0
    unreleased_api_count = 0
    dynamic_sql_risk = 0

    loop_stack: list[str] = []
    max_nested_loop_depth = 0

    upper_code = code.upper()
    released_used = sorted(api for api in RELEASED_C1_APIS if api in upper_code)
    has_authority_check = bool(AUTHORITY_CHECK_REGEX.search(code))
    has_db_access = False

    for line_no, raw_line in enumerate(raw_lines, start=1):
        comment_stripped = _strip_abap_inline_comment(raw_line).strip()
        if not comment_stripped:
            continue
        clean_line = _mask_string_literals(comment_stripped)
        upper_line = clean_line.upper()

        # Track loop nesting depth
        if re.match(r"^(?:LOOP\s+AT|DO\b|WHILE\b)", upper_line):
            loop_stack.append("LOOP")
        elif re.match(r"^(?:ENDLOOP|ENDDO|ENDWHILE)\b", upper_line):
            if loop_stack:
                loop_stack.pop()

        # Detect nested SELECT inside LOOP / DO / WHILE
        if re.search(r"\bSELECT\b", upper_line):
            has_db_access = True
            if loop_stack:
                depth = len(loop_stack)
                max_nested_loop_depth = max(max_nested_loop_depth, depth)
                findings.append(
                    FindingItem(
                        rule_id="ATC-PERF-NESTED-SELECT",
                        category="Performance / N+1 Database Roundtrip",
                        severity="HIGH",
                        clean_core_level_impact="C",
                        line_number=line_no,
                        code_snippet=raw_line.strip()[:140],
                        title=f"Nested SELECT inside loop (depth={depth})",
                        remediation="Refactor loop-based database SELECT to set-based JOIN, FOR ALL ENTRIES, or CDS View association.",
                        sap_note="2438131",
                        target_api="Set-based ABAP SQL / CDS Association",
                    )
                )

        # Flag non-packaged SELECT ... ENDSELECT row-by-row database fetch (PACKAGE SIZE is valid streaming)
        if (
            re.search(r"\bSELECT\b", upper_line)
            and "SINGLE" not in upper_line
            and "INTO TABLE" not in upper_line
            and "ENDSELECT" in upper_code
            and "PACKAGE SIZE" not in upper_code
        ):
            max_nested_loop_depth = max(max_nested_loop_depth, 1)
            findings.append(
                FindingItem(
                    rule_id="ATC-PERF-SELECT-ENDSELECT",
                    category="Performance / Row-by-Row Fetch",
                    severity="HIGH",
                    clean_core_level_impact="C",
                    line_number=line_no,
                    code_snippet=raw_line.strip()[:140],
                    title="Unbounded SELECT ... ENDSELECT loop",
                    remediation="Replace row-by-row SELECT ... ENDSELECT with INTO TABLE or bounded PACKAGE SIZE streaming.",
                    sap_note="2438131",
                    target_api="INTO TABLE / PACKAGE SIZE",
                )
            )

        # Detect SELECT * (single-line or split across lines)
        star_match = SELECT_STAR_REGEX.search(clean_line)
        if not star_match and re.search(r"\bSELECT\s+(?:SINGLE\s+)?\*\s*$", clean_line, re.IGNORECASE):
            lookahead = "\n".join(
                _mask_string_literals(_strip_abap_inline_comment(ln))
                for ln in raw_lines[line_no - 1 : min(line_no + 2, len(raw_lines))]
            )
            star_match = MULTILINE_SELECT_STAR_REGEX.search(lookahead)
        if star_match:
            has_db_access = True
            select_star_count += 1
            tbl = star_match.group(1).upper()
            findings.append(
                FindingItem(
                    rule_id="ATC-SQL-SELECT-STAR",
                    category="Upgrade Stability / Projection Coupling",
                    severity="MEDIUM",
                    clean_core_level_impact="C",
                    line_number=line_no,
                    code_snippet=raw_line.strip()[:140],
                    title=f"Unrestricted SELECT * on table {tbl}",
                    remediation=f"Project only required fields explicitly and query the C1-released CDS successor instead of {tbl}.",
                    sap_note="2270335",
                    target_api="Explicit field list + C1 CDS View",
                )
            )

        # Detect dynamic DML table mutations e.g. UPDATE (lv_table)
        if DYNAMIC_DML_REGEX.search(clean_line):
            standard_mutations += 1
            dynamic_sql_risk += 1
            findings.append(
                FindingItem(
                    rule_id="SEC-ABAP-DYN-DML",
                    category="Security / Dynamic Table Mutation",
                    severity="CRITICAL",
                    clean_core_level_impact="D",
                    line_number=line_no,
                    code_snippet=raw_line.strip()[:140],
                    title="Dynamic database write target detected",
                    remediation="Eliminate dynamic DML target names; persist changes strictly through typed RAP Business Object interfaces.",
                    sap_note="1520356",
                    target_api="RAP EML MODIFY ENTITIES",
                )
            )

        # Detect direct standard-table writes
        write_match = DIRECT_WRITE_REGEX.search(clean_line)
        if write_match:
            op = write_match.group(1).upper()
            target_tbl = write_match.group(2).upper()
            if target_tbl in STANDARD_SAP_TABLES:
                has_db_access = True
                standard_mutations += 1
                detected_tables.add(target_tbl)
                rule = OBSOLETE_TABLE_RULES.get(target_tbl)
                findings.append(
                    FindingItem(
                        rule_id="ATC-DML-STANDARD-WRITE",
                        category="Clean Core Level D Violation",
                        severity="CRITICAL",
                        clean_core_level_impact="D",
                        line_number=line_no,
                        code_snippet=raw_line.strip()[:140],
                        title=f"Direct standard-table write ({op} {target_tbl})",
                        remediation=(
                            f"Never mutate SAP standard table {target_tbl} directly; "
                            f"use RAP EML or C1-released BO ({rule.replacement if rule else 'RAP Business Object'})."
                        ),
                        sap_note=rule.sap_note if rule else "2270335",
                        target_api=rule.replacement if rule else "RAP EML MODIFY ENTITIES",
                    )
                )

        # Detect obsolete / non-C1 table reads
        for ref_match in TABLE_REF_REGEX.finditer(clean_line):
            tbl = ref_match.group(1).upper()
            if tbl in OBSOLETE_TABLE_RULES:
                has_db_access = True
                obsolete_hits += 1
                detected_tables.add(tbl)
                rule = OBSOLETE_TABLE_RULES[tbl]
                findings.append(
                    FindingItem(
                        rule_id=f"S4H-SIM-{tbl}",
                        category="S/4HANA Simplification / Unreleased Table",
                        severity=rule.severity,
                        clean_core_level_impact="D" if rule.severity == "CRITICAL" else "C",
                        line_number=line_no,
                        code_snippet=raw_line.strip()[:140],
                        title=f"Obsolete/unreleased SAP table {tbl}",
                        remediation=rule.description,
                        sap_note=rule.sap_note,
                        target_api=rule.replacement,
                    )
                )

        # Detect unreleased APIs (keep string literals out of symbol matching except BAPI/FM names)
        for rule_id, pattern, title, rem, target_api, sev in UNRELEASED_API_PATTERNS:
            target_text = comment_stripped if rule_id in {"ATC-API-BAPI-SO", "ATC-API-BAPI-FI", "ATC-API-GUI", "ATC-API-RFC"} else clean_line
            if pattern.search(target_text):
                unreleased_api_count += 1
                findings.append(
                    FindingItem(
                        rule_id=rule_id,
                        category="ABAP Cloud Release Contract Violation",
                        severity=sev,
                        clean_core_level_impact="D" if sev == "CRITICAL" else "C",
                        line_number=line_no,
                        code_snippet=raw_line.strip()[:140],
                        title=title,
                        remediation=rem,
                        sap_note="2438131",
                        target_api=target_api,
                    )
                )

        # Detect dynamic SQL injection risk
        if DYNAMIC_SQL_REGEX.search(clean_line):
            dynamic_sql_risk += 1
            findings.append(
                FindingItem(
                    rule_id="SEC-ABAP-DYN-SQL",
                    category="Security / Dynamic SQL Injection",
                    severity="HIGH",
                    clean_core_level_impact="D",
                    line_number=line_no,
                    code_snippet=raw_line.strip()[:140],
                    title="Dynamic Open SQL WHERE clause detected",
                    remediation="Replace dynamic WHERE string with static parameterized ABAP SQL predicates or CL_ABAP_DYN_PRG allowlist validation.",
                    sap_note="1520356",
                    target_api="CL_ABAP_DYN_PRG / Static ABAP SQL",
                )
            )

    missing_auth = 1 if (has_db_access and not has_authority_check and non_empty_loc > 3 and not released_used) else 0
    if missing_auth:
        findings.append(
            FindingItem(
                rule_id="SEC-AUTH-MISSING",
                category="Security / Authorization Governance",
                severity="MEDIUM",
                clean_core_level_impact="C",
                line_number=1,
                code_snippet=raw_lines[0].strip()[:140] if raw_lines else "",
                title="Missing AUTHORITY-CHECK or DCL access control",
                remediation="Enforce CDS Access Control (DCL) on released CDS views or explicit AUTHORITY-CHECK before data access.",
                sap_note="2270335",
                target_api="CDS DCL Access Control",
            )
        )

    # Deduplicate overlapping findings on the same line+rule_id
    deduped: list[FindingItem] = []
    seen_keys: set[tuple[str, int]] = set()
    for item in findings:
        key = (item.rule_id, item.line_number)
        if key not in seen_keys:
            seen_keys.add(key)
            deduped.append(item)

    if non_empty_loc == 0:
        score = 100
        level: CleanCoreLevel = "A"
    else:
        total_penalty = sum(SEVERITY_PENALTIES[f.severity] for f in deduped)
        # Small bonus if code explicitly leverages C1 released APIs with no critical findings
        c1_bonus = 4 if released_used and not any(f.severity == "CRITICAL" for f in deduped) else 0
        score = max(5, min(100, 100 - total_penalty + c1_bonus))
        if score >= 90 and not any(f.clean_core_level_impact == "D" for f in deduped):
            level = "A"
        elif score >= 75:
            level = "B"
        elif score >= 50:
            level = "C"
        else:
            level = "D"

    obsolete_density = round((obsolete_hits / effective_loc) * 100.0, 2)
    features = AbapScanFeatures(
        nested_loop_depth=max_nested_loop_depth,
        obsolete_table_density=obsolete_density,
        standard_table_mutations=standard_mutations,
        select_star_count=select_star_count,
        unreleased_api_count=unreleased_api_count,
        missing_auth_checks=missing_auth,
        dynamic_sql_risk=dynamic_sql_risk,
        lines_of_code=non_empty_loc,
        obsolete_table_hits=obsolete_hits,
    )

    if not deduped:
        summary = f"Clean Core Level {level} (Score {score}/100): Zero S/4HANA or ABAP Cloud violations detected."
    else:
        summary = (
            f"Clean Core Level {level} (Score {score}/100): Detected {len(deduped)} findings across "
            f"{len(detected_tables)} non-C1 SAP tables (nested_loop_depth={max_nested_loop_depth}, "
            f"direct_writes={standard_mutations})."
        )

    return AbapScanResult(
        clean_core_score=score,
        clean_core_level=level,
        findings_count=len(deduped),
        findings=deduped,
        features=features,
        detected_tables=sorted(detected_tables),
        released_apis_used=released_used,
        injection_warning=injection_warning,
        summary=summary,
    )
