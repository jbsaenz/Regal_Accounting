from __future__ import annotations
import os, json
from datetime import datetime
from config import parse_args, load_env
from gmail_fetch import get_credentials, build_gmail, build_sheets, build_drive, gmail_search_json_msgs, fetch_json_attachments, get_thread_id
from gsheet_writer import ensure_spreadsheet, ensure_all_tabs, append_rows, read_mappings
from dte_parser import parse_dte_json
from journal import build_journal

def run():
    args = parse_args()
    env = load_env()
    spreadsheet_id = args.spreadsheet_id or env["SPREADSHEET_ID"]
    spreadsheet_name = args.spreadsheet_name or env["SPREADSHEET_NAME"]
    default_payment_account = args.default_payment_account or env["DEFAULT_PAYMENT_ACCOUNT"]

    creds = get_credentials()
    gmail = build_gmail(creds)
    sheets = build_sheets(creds)
    drive = build_drive(creds)

    ssid = ensure_spreadsheet(sheets, drive, spreadsheet_id, spreadsheet_name)
    ensure_all_tabs(sheets, ssid)
    mappings = read_mappings(sheets, ssid)

    invoices_rows, lines_rows, journal_rows, processed_rows = [], [], [], []
    emails_scanned = 0; json_found = 0; invoices_parsed = 0; journal_written = 0; errors = []

    now = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    json_sources = []

    if args.dry_run_dir:
        for fname in os.listdir(args.dry_run_dir):
            if fname.lower().endswith(".json"):
                path = os.path.join(args.dry_run_dir, fname)
                try:
                    with open(path, "r", encoding="utf-8") as f:
                        d = json.load(f)
                        json_sources.append(("local:"+fname, "local-thread", fname, d))
                except Exception as e:
                    errors.append(f"E08 {fname}: {e}")
        emails_scanned = len(json_sources); json_found = len(json_sources)
    else:
        msgs = gmail_search_json_msgs(gmail, args.after, args.before)
        emails_scanned = len(msgs)
        for m in msgs:
            msg_id = m["id"]
            thread_id = get_thread_id(gmail, msg_id)
            atts = fetch_json_attachments(gmail, msg_id)
            for (fname, d) in atts:
                json_sources.append((msg_id, thread_id, fname, d))
        json_found = len(json_sources)

    for (msg_id, thread_id, fname, d) in json_sources:
        try:
            invoice, lines = parse_dte_json(d)
            invoice["source_email_id"] = msg_id
            invoice["source_thread_id"] = thread_id
            invoice["processed_at"] = now

            invoices_rows.append([
                invoice.get("source_email_id",""), invoice.get("source_thread_id",""), invoice.get("codigoGeneracion",""),
                invoice.get("numeroControl",""), invoice.get("tipoDte",""), invoice.get("fecEmi",""), invoice.get("horEmi",""),
                invoice.get("tipoMoneda",""), invoice.get("emisor_nit",""), invoice.get("emisor_nombre",""),
                invoice.get("emisor_nombreComercial",""), invoice.get("emisor_nrc",""), invoice.get("receptor_nit",""),
                invoice.get("receptor_nombre",""), invoice.get("condicionOperacion",""), invoice.get("totalGravada",0),
                invoice.get("totalExenta",0), invoice.get("totalNoSujeta",0), invoice.get("descuentos",0), invoice.get("iva_13",0),
                invoice.get("otros_impuestos",0), invoice.get("montoTotalOperacion",0), invoice.get("totalPagar",0),
                invoice.get("medioPago",""), invoice.get("doc_referencia",""), invoice.get("hash_key",""), invoice.get("processed_at","")
            ])

            for li in lines:
                lines_rows.append([
                    li.get("codigoGeneracion",""), li.get("numItem",""), li.get("descripcion",""), li.get("cantidad",0.0),
                    li.get("precioUnitario",0.0), li.get("ventaGravada",0.0), li.get("ventaExenta",0.0), li.get("ventaNoSujeta",0.0),
                    li.get("descuentoLinea",0.0), li.get("codTributo",""), li.get("montoTributo",0.0), li.get("cuenta_sugerida","")
                ])

            jr = build_journal(invoice, lines, mappings, default_payment_account)
            journal_rows.extend(jr)

            processed_rows.append([
                invoice.get("codigoGeneracion",""), invoice.get("source_email_id",""), invoice.get("numeroControl",""),
                invoice.get("fecEmi",""), invoice.get("hash_key",""), "processed", "", now
            ])

            invoices_parsed += 1
            journal_written += len(jr)
        except Exception as e:
            errors.append(f"E08 {fname}: {e}")

    append_rows(sheets, ssid, "Raw_Invoices", invoices_rows)
    append_rows(sheets, ssid, "Raw_Lines", lines_rows)
    append_rows(sheets, ssid, "Journal_Entries", journal_rows)
    append_rows(sheets, ssid, "Processed_Invoices", processed_rows)

    runlog_row = [[
        datetime.utcnow().strftime("%Y-%m-%dT%H%MZ"), now, args.after, args.before,
        emails_scanned, json_found, invoices_parsed, journal_written, len(errors), "; ".join(errors)[:500]
    ]]
    append_rows(sheets, ssid, "Run_Log", runlog_row)

    print(f"Done. Emails scanned={emails_scanned}, JSON found={json_found}, invoices={invoices_parsed}, journal lines={journal_written}, errors={len(errors)}")

if __name__ == "__main__":
    run()
