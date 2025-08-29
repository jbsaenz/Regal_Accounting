from __future__ import annotations
from typing import Tuple, Dict, List
from utils import stable_hash, coalesce

def parse_dte_json(d: dict) -> Tuple[dict, List[dict]]:
    ident = d.get("identificacion", {}) or {}
    emisor = d.get("emisor", {}) or {}
    receptor = d.get("receptor", {}) or {}
    resumen = d.get("resumen", {}) or {}
    tributos = resumen.get("tributos", []) or []

    iva_13 = 0.0
    for t in tributos:
        if str(t.get("codigo")) == "20":
            iva_13 = float(t.get("valor", 0))

    total_gravada = float(resumen.get("totalGravada", 0) or 0)
    total_exenta = float(resumen.get("totalExenta", 0) or 0)
    total_nosuj = float(resumen.get("totalNoSuj", 0) or 0)
    descuentos = float(resumen.get("totalDescu", 0) or 0)
    otros_imp = float(resumen.get("otrosImpuestos", 0) or 0)
    monto_total_oper = float(resumen.get("montoTotalOperacion", 0) or 0)
    total_pagar = float(resumen.get("totalPagar", 0) or 0)
    condicion = coalesce(resumen.get("condicionOperacion"), ident.get("condicionOperacion"), 1)
    tipo_moneda = coalesce(ident.get("tipoMoneda"), "USD")

    invoice_row = {
        "source_email_id": "",
        "source_thread_id": "",
        "codigoGeneracion": ident.get("codigoGeneracion", ""),
        "numeroControl": ident.get("numeroControl", ""),
        "tipoDte": ident.get("tipoDte", ""),
        "fecEmi": ident.get("fecEmi", ""),
        "horEmi": ident.get("horEmi", ""),
        "tipoMoneda": tipo_moneda,
        "emisor_nit": emisor.get("nit", ""),
        "emisor_nombre": emisor.get("nombre", ""),
        "emisor_nombreComercial": emisor.get("nombreComercial", ""),
        "emisor_nrc": emisor.get("nrc", ""),
        "receptor_nit": receptor.get("nit", ""),
        "receptor_nombre": receptor.get("nombre", ""),
        "condicionOperacion": int(condicion),
        "totalGravada": total_gravada,
        "totalExenta": total_exenta,
        "totalNoSujeta": total_nosuj,
        "descuentos": descuentos,
        "iva_13": iva_13,
        "otros_impuestos": otros_imp,
        "montoTotalOperacion": monto_total_oper,
        "totalPagar": total_pagar,
        "medioPago": resumen.get("medioPago", ""),
        "doc_referencia": coalesce(ident.get("numeroDocumento"), ""),
        "hash_key": stable_hash(d),
        "processed_at": ""
    }

    lines = []
    cuerpo = d.get("cuerpoDocumento", []) or []
    for item in cuerpo:
        codTributo, montoTributo = "", 0.0
        tribs = item.get("tributos", []) or []
        for t in tribs:
            if str(t.get("codigo")) == "20":
                codTributo, montoTributo = "20", float(t.get("valor", 0))

        lines.append({
            "codigoGeneracion": invoice_row["codigoGeneracion"],
            "numItem": item.get("numItem", ""),
            "descripcion": item.get("descripcion", ""),
            "cantidad": float(item.get("cantidad", 0) or 0),
            "precioUnitario": float(item.get("precioUni", 0) or 0),
            "ventaGravada": float(item.get("ventaGravada", 0) or 0),
            "ventaExenta": float(item.get("ventaExenta", 0) or 0),
            "ventaNoSujeta": float(item.get("ventaNoSuj", 0) or 0),
            "descuentoLinea": float(item.get("montoDescu", 0) or 0),
            "codTributo": codTributo,
            "montoTributo": montoTributo,
            "cuenta_sugerida": ""
        })
    return (invoice_row, lines)
