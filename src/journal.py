from __future__ import annotations
from typing import List, Dict
from datetime import datetime
from utils import normalize_nit

def find_mapping(mappings: list[dict], emisor_nit: str, emisor_nombre: str, emisor_nombre_com: str) -> dict:
    inv_nit = normalize_nit(emisor_nit)
    name_lower = (emisor_nombre or "").lower().strip()
    com_lower = (emisor_nombre_com or "").lower().strip()

    # 1) NIT match
    for m in mappings:
        if normalize_nit(m.get("emisor_nit")) == inv_nit and inv_nit:
            return m
    # 2) Exact legal name
    for m in mappings:
        full = (m.get("emisor_nombre") or "").lower().strip()
        if full and full == name_lower:
            return m
    # 3) Substring token
    for m in mappings:
        token = (m.get("contains_nombreComercial") or "").lower().strip()
        if token and (token in name_lower or token in com_lower):
            return m
    return {}

def build_journal(invoice: dict, lines: list[dict], mappings: list[dict], default_payment_account: str) -> List[List]:
    entry_date = invoice.get("fecEmi", "")
    codigo = invoice.get("codigoGeneracion", "")
    doc_no = invoice.get("numeroControl", "")
    vendor = invoice.get("emisor_nombre", "") or invoice.get("emisor_nombreComercial", "")
    payment_hint = invoice.get("medioPago", "")
    condicion = int(invoice.get("condicionOperacion", 1))

    mapping = find_mapping(mappings, invoice.get("emisor_nit", ""), invoice.get("emisor_nombre", ""), invoice.get("emisor_nombreComercial", ""))
    expense_account = mapping.get("expense_account", "Gasto: No Clasificado")
    account_code = mapping.get("account_code", "")
    tax_code_default = mapping.get("tax_code_default", "")
    payment_account = mapping.get("payment_hint", "") or payment_hint or default_payment_account

    neto = float(invoice.get("totalGravada", 0) or 0) + float(invoice.get("totalExenta", 0) or 0) + float(invoice.get("totalNoSujeta", 0) or 0)
    iva = float(invoice.get("iva_13", 0) or 0)
    total = float(invoice.get("totalPagar", 0) or 0)

    memo = lines[0].get("descripcion", "") if lines else ""

    rows = []
    idx = 1

    rows.append([
        f"{codigo}-{idx}", entry_date, codigo, doc_no, vendor, memo,
        expense_account, account_code, neto, 0.0, "", "", "Raw_Lines"
    ]); idx += 1

    if iva > 0:
        rows.append([
            f"{codigo}-{idx}", entry_date, codigo, doc_no, vendor, "IVA crédito fiscal 13%",
            "IVA Crédito Fiscal", "1-210-13", iva, 0.0, "IVA13", "", "Raw_Invoices"
        ]); idx += 1

    if condicion == 1:
        rows.append([
            f"{codigo}-{idx}", entry_date, codigo, doc_no, vendor, "Pago",
            payment_account, "1-101-05" if "TC" in (payment_account or "").upper() else "", 0.0, total, "", payment_account, "Raw_Invoices"
        ]); idx += 1
    else:
        rows.append([
            f"{codigo}-{idx}", entry_date, codigo, doc_no, vendor, "Cuentas por Pagar",
            "Cuentas por Pagar Proveedores", "2-201-01", 0.0, total, "", "CxP", "Raw_Invoices"
        ]); idx += 1

    return rows
