from __future__ import annotations

from backend.app.schemas import PresetScenario

PRESET_SCENARIOS: list[PresetScenario] = [
    PresetScenario(
        id="sd_pricing_legacy",
        title="SD Pricing & Order Status Report (ECC to S/4HANA)",
        badge="Clean Core Level D · SD",
        artifact_type="abap_sql",
        summary="Legacy ECC Order-to-Cash report reading obsolete VBUK/KONV tables with SELECT *, nested SELECT-in-LOOP, system fields, and unreleased BAPI calls.",
        abap_code="""REPORT zsd_pricing_audit.

DATA: lt_orders TYPE TABLE OF vbak,
      lt_cond   TYPE TABLE OF konv,
      ls_stat   TYPE vbuk.

SELECT * FROM vbak INTO TABLE lt_orders
  WHERE erdat >= sy-datum.

LOOP AT lt_orders INTO DATA(ls_ord).
  SELECT SINGLE * FROM vbuk INTO ls_stat
    WHERE vbeln = ls_ord-vbeln.

  SELECT * FROM konv APPENDING TABLE lt_cond
    WHERE knumv = ls_ord-knumv.

  IF ls_stat-gbstk = 'A'.
    CALL FUNCTION 'BAPI_SALESORDER_CHANGE'
      EXPORTING
        salesdocument = ls_ord-vbeln.
  ENDIF.
ENDLOOP.

WRITE: / 'Audit run by:', sy-uname, sy-datum.""",
        basis_logs="",
    ),
    PresetScenario(
        id="fi_journal_mutation",
        title="FI Universal Journal Direct Write & Dynamic SQL",
        badge="Direct Write · FI / ACDOCA",
        artifact_type="abap_sql",
        summary="High-risk custom FI program performing direct UPDATE on BSEG, reading GLT0/BKPF, using a dynamic SQL WHERE clause, and calling legacy BDC transactions.",
        abap_code="""REPORT zfi_posting_sync.

PARAMETERS: p_where TYPE string.
DATA: lt_bkpf TYPE TABLE OF bkpf,
      ls_bseg TYPE bseg.

SELECT * FROM bkpf INTO TABLE lt_bkpf
  WHERE (p_where).

LOOP AT lt_bkpf INTO DATA(ls_hdr).
  SELECT SINGLE * FROM bseg INTO ls_bseg
    WHERE bukrs = ls_hdr-bukrs
      AND belnr = ls_hdr-belnr.

  ls_bseg-sgtxt = 'RECONCILED'.
  UPDATE bseg FROM ls_bseg.

  SELECT * FROM glt0 INTO TABLE @DATA(lt_tot)
    WHERE rbukrs = @ls_hdr-bukrs.

  CALL FUNCTION 'BAPI_ACC_DOCUMENT_POST'.
  CALL TRANSACTION 'FB02' USING lt_bdc.
ENDLOOP.""",
        basis_logs="",
    ),
    PresetScenario(
        id="basis_crash_cascade",
        title="Basis P1 Incident Cascade (ST22, SM21, dev_w0)",
        badge="Basis P1 Incident · Hybrid",
        artifact_type="hybrid",
        summary="Production outage cascade: unbounded ZMM_STOCK_SYNC loop on MKPF/MSEG exhausts EM/Heap (TSV_TNEW_PAGE_ALLOC_FAILED), overflows SM12/ENQHISOVR locks, and causes RFC timeouts.",
        abap_code="""REPORT zmm_stock_sync.

SELECT * FROM mkpf INTO TABLE @DATA(lt_hdr).

LOOP AT lt_hdr INTO DATA(ls_hdr).
  SELECT * FROM mseg APPENDING TABLE @DATA(lt_item)
    WHERE mblnr = @ls_hdr-mblnr
      AND mjahr = @ls_hdr-mjahr.
  UPDATE mard SET labst = 0 WHERE matnr = 'FG-1000'.
  COMMIT WORK.
ENDLOOP.""",
        basis_logs="""[ST22 Short Dump]
Runtime Errors: TSV_TNEW_PAGE_ALLOC_FAILED
ABAP Program: ZMM_STOCK_SYNC
User: RFC_BATCH_MM
Extended Memory used: 3990 MB | EM limit (ztta/roll_extension): 4096 MB
Heap Memory used (abap/heap_area_dia): 2048 MB

[SM21 System Log]
16:42:11 DIA 004 BY4 Database error accessing table MSEG
16:42:12 DIA 004 EA1 Enqueue lock table overflow detected (SM12)
16:42:13 DIA 004 R68 Perform rollback executed on LUW
16:42:14 DIA 004 AB0 Runtime error TSV_TNEW_PAGE_ALLOC_FAILED created
16:42:18 RFC 012 F3T RFC_COMMUNICATION_FAILURE gw/conn_timeout exceeded

[dev_w0 Trace / ENQHISOVR]
*** ERROR => DpWpDynLock: ENQHISOVR lock table overflow by program ZMM_STOCK_SYNC user RFC_BATCH_MM
*** ERROR => CPOOL DB lock wait > 45000 ms on MSEG/MARD; work process TIME_OUT""",
    ),
    PresetScenario(
        id="cloud_ready_baseline",
        title="ABAP Cloud Compliant Baseline (Level A)",
        badge="Level A Compliant · Reference",
        artifact_type="abap_sql",
        summary="Upgrade-safe ABAP Cloud class using C1-released CDS views I_Product and I_SalesDocument, CL_ABAP_CONTEXT_INFO, explicit fields, and DCL access control.",
        abap_code="""CLASS zcl_product_readiness DEFINITION
  PUBLIC FINAL CREATE PUBLIC.
  PUBLIC SECTION.
    INTERFACES if_oo_adt_classrun.
ENDCLASS.

CLASS zcl_product_readiness IMPLEMENTATION.
  METHOD if_oo_adt_classrun~main.
    DATA(lv_today) = cl_abap_context_info=>get_system_date( ).

    SELECT prod~Product,
           prod~ProductType,
           sd~SalesDocument,
           sd~OverallSDProcessStatus
      FROM I_Product AS prod
      INNER JOIN I_SalesDocument AS sd
        ON sd~CreationDate = @lv_today
      INTO TABLE @DATA(lt_ready)
      UP TO 100 ROWS.

    AUTHORITY-CHECK OBJECT 'S_TABU_NAM'
      ID 'ACTVT' FIELD '03'.

    out->write( lt_ready ).
  ENDMETHOD.
ENDCLASS.""",
        basis_logs="",
    ),
]


def get_preset_by_id(preset_id: str) -> PresetScenario | None:
    for item in PRESET_SCENARIOS:
        if item.id == preset_id:
            return item
    return None
