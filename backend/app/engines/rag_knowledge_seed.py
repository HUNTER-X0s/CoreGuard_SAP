from __future__ import annotations

SAP_KNOWLEDGE_DOCS: list[dict[str, str]] = [
    {
        "id": "SIM-SD-KONV-2220005",
        "title": "Pricing Conditions KONV Replaced by PRCD_ELEMENTS & C1 Pricing Views",
        "category": "S/4HANA Simplification Item",
        "sap_note": "2220005",
        "clean_core_level": "Level A",
        "target_api": "I_BillingDocumentItemPrcgElmnt / I_SalesDocumentItemPrcgElmnt / PRCD_ELEMENTS",
        "content": (
            "SAP Note 2220005: In SAP S/4HANA, SD pricing condition table KONV is obsolete and replaced by "
            "PRCD_ELEMENTS as the physical pricing repository across Sales and Procurement. Direct INSERT, UPDATE, "
            "MODIFY, or DELETE statements on KONV fail Clean Core Level A checks. Refactor ABAP queries to use "
            "C1-released CDS views I_SalesDocumentItemPrcgElmnt or I_BillingDocumentItemPrcgElmnt with explicit field lists."
        ),
    },
    {
        "id": "SIM-SD-VBUK-2198647",
        "title": "Sales Document Status Tables VBUK & VBUP Eliminated in S/4HANA",
        "category": "S/4HANA Simplification Item",
        "sap_note": "2198647",
        "clean_core_level": "Level A",
        "target_api": "I_SalesDocument / I_SalesDocumentItem / I_SalesOrderTP",
        "content": (
            "SAP Note 2198647: Header status table VBUK and item status table VBUP are completely eliminated in "
            "SAP S/4HANA. Status attributes (delivery status, billing status, overall processing status) moved directly "
            "into VBAK, VBAP, LIKP, LIPS, and VBRK. In ABAP Cloud, replace direct VBUK/VBUP/VBAK joins with "
            "C1-released I_SalesDocument and I_SalesDocumentItem CDS views, and use RAP EML MODIFY ENTITIES OF I_SalesOrderTP for writes."
        ),
    },
    {
        "id": "SIM-FI-ACDOCA-2176077",
        "title": "Universal Journal ACDOCA Replaces BSEG Reporting & Aggregate Tables",
        "category": "S/4HANA Finance Simplification",
        "sap_note": "2176077",
        "clean_core_level": "Level A",
        "target_api": "I_JournalEntryItem / I_JournalEntryTP (RAP EML)",
        "content": (
            "SAP Note 2176077: SAP S/4HANA Universal Journal ACDOCA unifies FI-GL, FI-AA, CO, and ML line items, "
            "eliminating GLT0, FAGLFLEXT, and COEP and replacing index tables BSIS, BSAS, BSID, BSAD, BSIK, and BSAK. "
            "Direct UPDATE/MODIFY on BSEG or BKPF is a Clean Core Level D violation "
            "that breaks entry-view/G-L reconciliation. Replace BSEG/BKPF/index SELECTs with C1-released I_JournalEntryItem and "
            "replace direct BSEG writes or BAPI_ACC_DOCUMENT_POST with RAP EML MODIFY ENTITIES OF I_JournalEntryTP."
        ),
    },
    {
        "id": "SIM-MM-MATDOC-2206980",
        "title": "Inventory Management MATDOC Supersedes MKPF, MSEG, and MARD",
        "category": "S/4HANA Inventory Simplification",
        "sap_note": "2206980",
        "clean_core_level": "Level A",
        "target_api": "I_MaterialDocumentItem / I_ProductStock",
        "content": (
            "SAP Note 2206980: Classic MM-IM tables MKPF (header), MSEG (line item), and aggregate stock tables (MARD, MCHB) "
            "are superseded by the de-normalized MATDOC table. Legacy loops reading MSEG without PACKAGE SIZE cause massive "
            "database locks and TSV_TNEW_PAGE_ALLOC_FAILED dumps. Replace MKPF/MSEG selects with C1-released CDS view "
            "I_MaterialDocumentItem and query stock quantities via I_ProductStock using set-based packaging."
        ),
    },
    {
        "id": "SIM-BP-KNA1-2265093",
        "title": "Business Partner Harmonization Replaces Direct KNA1 & LFA1 Access",
        "category": "S/4HANA Master Data",
        "sap_note": "2265093",
        "clean_core_level": "Level A",
        "target_api": "I_BusinessPartner / I_Customer / I_Supplier",
        "content": (
            "SAP Note 2265093: Customer (KNA1) and Vendor (LFA1) master data are harmonized under SAP Business Partner (CVI). "
            "ABAP Cloud code must avoid direct transparent table queries against KNA1, LFA1, or MARA (Note 2267140) and instead "
            "consume C1-released CDS entities I_BusinessPartner, I_Customer, I_Supplier, and I_Product."
        ),
    },
    {
        "id": "ABAP-CLOUD-ATC-2438131",
        "title": "ABAP Cloud Readiness & Clean Core Level A-D ATC Rules",
        "category": "ABAP Cloud Pattern",
        "sap_note": "2438131",
        "clean_core_level": "Level A",
        "target_api": "CL_ABAP_CONTEXT_INFO / RAP EML / Set-based ABAP SQL",
        "content": (
            "SAP Notes 2270335 & 2438131: ABAP_CLOUD_READINESS and Clean Core KPIs forbid SELECT *, nested SELECT inside LOOP AT, "
            "direct SYST fields (SY-DATUM, SY-UNAME), SAP GUI coupling (GUI_UPLOAD, REUSE_ALV_GRID_DISPLAY), CALL TRANSACTION BDC, "
            "and dynamic WHERE clauses without allowlist checks. Use CL_ABAP_CONTEXT_INFO=>get_system_date(), explicit CDS projections, "
            "JOIN/FOR ALL ENTRIES, CDS DCL access control, and RAP EML."
        ),
    },
    {
        "id": "BASIS-ST22-MEM-2085980",
        "title": "Basis Runbook: TSV_TNEW_PAGE_ALLOC_FAILED & SYSTEM_NO_ROLL Memory Exhaustion",
        "category": "SAP Basis Incident Runbook",
        "sap_note": "2085980",
        "clean_core_level": "Basis Operational Control",
        "target_api": "RZ10 ztta/roll_extension + ABAP PACKAGE SIZE",
        "content": (
            "SAP Note 2085980: TSV_TNEW_PAGE_ALLOC_FAILED and SYSTEM_NO_ROLL occur when a dialog or background work process "
            "exhausts Extended Memory (ztta/roll_extension) and Heap Memory (abap/heap_area_dia / abap/heap_area_nondia / "
            "abap/heap_area_total) attempting to load millions of rows into an internal table. Basis mitigation: validate RZ10 "
            "memory parameters against physical RAM. Permanent ABAP fix: enforce SELECT ... PACKAGE SIZE and CDS pushdown."
        ),
    },
    {
        "id": "BASIS-ENQ-ENSA2-2917868",
        "title": "Basis Runbook: SM12 / ENQHISOVR Lock Table Overflow & SM21 R68 Rollbacks",
        "category": "SAP Basis Incident Runbook",
        "sap_note": "2917868",
        "clean_core_level": "Basis Operational Control",
        "target_api": "ENSA2 max_locks / ENQHISOVR / SM12 Statistics",
        "content": (
            "SAP Note 2917868: When unchunked batch programs or loops issue excessive enqueue requests, ENQHISOVR in "
            "/usr/sap/<SID>/work records the culprit program and user while SM21 emits R68 (Perform rollback), BY4, and AB0. "
            "Check SM12 Extras -> Statistics, scale ENSA2 max_locks / enq/table_size, clean orphaned locks, and refactor ABAP "
            "LUWs to commit in bounded batches without disrupting cursor state."
        ),
    },
    {
        "id": "BASIS-RFC-TIMEOUT-1551754",
        "title": "Basis Runbook: RFC_COMMUNICATION_FAILURE, TIME_OUT & dev_w* Lock Waits",
        "category": "SAP Basis Incident Runbook",
        "sap_note": "1551754",
        "clean_core_level": "Basis Operational Control",
        "target_api": "SM50 / ST04 / rdisp/max_wprun_time / gw/conn_timeout",
        "content": (
            "SAP Note 1551754: Long-running DB cursors and enqueue waits saturate work processes visible in SM50 and dev_w0 "
            "(DpWpDynLock / CPOOL), exceeding rdisp/max_wprun_time (TIME_OUT) and causing gateway RFC_COMMUNICATION_FAILURE "
            "(SM21 F3T/Q02). Inspect ST04 SQL cache, add secondary DB indexes or HANA CDS pushdown, isolate heavy RFC workloads to "
            "dedicated batch server groups, and review gw/conn_timeout."
        ),
    },
]
