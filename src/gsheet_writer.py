from __future__ import annotations
from typing import List, Dict

RAW_INVOICES_HEADERS = [
    "source_email_id","source_thread_id","codigoGeneracion","numeroControl","tipoDte","fecEmi",
    "horEmi","tipoMoneda","emisor_nit","emisor_nombre","emisor_nombreComercial","emisor_nrc",
    "receptor_nit","receptor_nombre","condicionOperacion","totalGravada","totalExenta","totalNoSujeta",
    "descuentos","iva_13","otros_impuestos","montoTotalOperacion","totalPagar","medioPago","doc_referencia",
    "hash_key","processed_at"
]
RAW_LINES_HEADERS = [
    "codigoGeneracion","numItem","descripcion","cantidad","precioUnitario","ventaGravada","ventaExenta",
    "ventaNoSujeta","descuentoLinea","codTributo","montoTributo","cuenta_sugerida"
]
JOURNAL_HEADERS = [
    "entry_id","entry_date","codigoGeneracion","doc_no","vendor_name","memo","account","account_code",
    "debit","credit","tax_code","payment_account","created_from"
]
MAPPINGS_HEADERS = [
    "emisor_nit","emisor_nombre","contains_nombreComercial","expense_account","account_code","tax_code_default","payment_hint"
]
PROCESSED_HEADERS = [
    "codigoGeneracion","source_email_id","numeroControl","fecEmi","hash_key","status","notes","processed_at"
]
RUNLOG_HEADERS = [
    "run_id","run_started_at","query_after","query_before","emails_scanned","json_found","invoices_parsed",
    "journal_lines_written","errors_count","error_samples"
]

def ensure_spreadsheet(sheets, drive, spreadsheet_id: str|None, spreadsheet_name: str|None) -> str:
    if spreadsheet_id:
        return spreadsheet_id
    if spreadsheet_name:
        resp = drive.files().list(
            q=f"name='{spreadsheet_name}' and mimeType='application/vnd.google-apps.spreadsheet' and trashed=false",
            spaces='drive', fields='files(id,name)', pageSize=1
        ).execute()
        files = resp.get('files', [])
        if files:
            return files[0]['id']
        body = {"properties": {"title": spreadsheet_name}}
        ss = sheets.spreadsheets().create(body=body).execute()
        return ss['spreadsheetId']
    raise ValueError("Provide either spreadsheet_id or spreadsheet_name.")

def ensure_tab_with_headers(sheets, spreadsheet_id: str, title: str, headers: List[str]):
    ss = sheets.spreadsheets().get(spreadsheetId=spreadsheet_id).execute()
    sheet_map = { s['properties']['title']: s for s in ss['sheets'] }
    if title not in sheet_map:
        sheets.spreadsheets().batchUpdate(spreadsheetId=spreadsheet_id, body={"requests":[{"addSheet":{"properties":{"title":title}}}]}).execute()
    range_name = f"{title}!1:1"
    resp = sheets.spreadsheets().values().get(spreadsheetId=spreadsheet_id, range=range_name).execute()
    current = resp.get('values', [])
    if not current or current[0] != headers:
        sheets.spreadsheets().values().update(
            spreadsheetId=spreadsheet_id, range=range_name, valueInputOption="RAW", body={"values":[headers]}
        ).execute()

def ensure_all_tabs(sheets, spreadsheet_id: str):
    ensure_tab_with_headers(sheets, spreadsheet_id, "Raw_Invoices", RAW_INVOICES_HEADERS)
    ensure_tab_with_headers(sheets, spreadsheet_id, "Raw_Lines", RAW_LINES_HEADERS)
    ensure_tab_with_headers(sheets, spreadsheet_id, "Journal_Entries", JOURNAL_HEADERS)
    ensure_tab_with_headers(sheets, spreadsheet_id, "Mappings", MAPPINGS_HEADERS)
    ensure_tab_with_headers(sheets, spreadsheet_id, "Processed_Invoices", PROCESSED_HEADERS)
    ensure_tab_with_headers(sheets, spreadsheet_id, "Run_Log", RUNLOG_HEADERS)

def append_rows(sheets, spreadsheet_id: str, tab: str, rows: List[List]):
    if not rows:
        return
    range_name = f"{tab}!A:A"
    sheets.spreadsheets().values().append(
        spreadsheetId=spreadsheet_id, range=range_name, valueInputOption="RAW",
        insertDataOption="INSERT_ROWS", body={"values": rows}
    ).execute()

def read_mappings(sheets, spreadsheet_id: str) -> list[dict]:
    resp = sheets.spreadsheets().values().get(spreadsheetId=spreadsheet_id, range="Mappings!A2:G10000").execute()
    rows = resp.get('values', []) or []
    out = []
    for r in rows:
        r = r + [""]*(7-len(r))
        out.append({
            "emisor_nit": r[0],
            "emisor_nombre": r[1],
            "contains_nombreComercial": r[2],
            "expense_account": r[3],
            "account_code": r[4],
            "tax_code_default": r[5],
            "payment_hint": r[6],
        })
    return out
