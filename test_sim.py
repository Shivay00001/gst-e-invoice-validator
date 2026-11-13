#!/usr/bin/env python3
"""Sim tests for gst-e-invoice-validator (no server, no LLM).

Run: python3 test_sim.py
"""
import sys

import gst_e_invoice_validator as E

PASSED = 0
FAILED = []


def check(name, cond, extra=""):
    global PASSED
    if cond:
        PASSED += 1
    else:
        FAILED.append("%s %s" % (name, extra))


def good(**kw):
    d = {"irn": "a" * 64, "supplier_gstin": "27ABCDE1234F1Z5",
         "buyer_gstin": "29ABCDE1234F1Z5", "invoice_no": "INV-1",
         "invoice_date": "2026-11-05", "supply_type": "intra",
         "items": [{"hsn": "9983", "taxable": 100000}],
         "taxable_value": 100000, "cgst": 9000, "sgst": 9000,
         "igst": 0, "total_value": 118000}
    d.update(kw)
    return d


def main():
    # (a) valid intra-state invoice passes all 8 checks
    r = E.build(E.parse_inputs({"invoice_json": good()}))
    check("a: valid", r["valid"] is True, str(r["checks"]))
    check("a: 9/9", (r["passed"], r["total_checks"]) == (9, 9),
          "%d/%d" % (r["passed"], r["total_checks"]))
    # (b) valid inter-state invoice (IGST only)
    r = E.build(E.parse_inputs({"invoice_json": good(
        supply_type="inter", cgst=0, sgst=0, igst=18000)}))
    check("b: inter valid", r["valid"] is True, str(r["checks"]))
    # (c) bad IRN (not 64 hex) fails
    r = E.build(E.parse_inputs({"invoice_json": good(irn="xyz")}))
    check("c: bad IRN invalid", r["valid"] is False)
    check("c: IRN check fails", any(c["check"].startswith("IRN") and not c["pass"]
                                     for c in r["checks"]))
    # (d) IRN with 64 chars but non-hex fails
    r = E.build(E.parse_inputs({"invoice_json": good(irn="z" * 64)}))
    check("d: non-hex IRN fails", r["valid"] is False)
    # (e) bad supplier GSTIN fails
    r = E.build(E.parse_inputs({"invoice_json": good(supplier_gstin="BAD")}))
    check("e: bad supplier GSTIN fails", r["valid"] is False)
    # (f) buyer URP accepted
    r = E.build(E.parse_inputs({"invoice_json": good(buyer_gstin="URP")}))
    check("f: URP buyer valid", r["valid"] is True, str(r["checks"]))
    # (g) intra with IGST charged fails tax-split check
    r = E.build(E.parse_inputs({"invoice_json": good(igst=5000)}))
    check("g: intra+IGST fails", r["valid"] is False)
    check("g: split check fails", any("Tax split" in c["check"] and not c["pass"]
                                       for c in r["checks"]))
    # (h) CGST != SGST fails
    r = E.build(E.parse_inputs({"invoice_json": good(cgst=9000, sgst=8000,
        total_value=117000)}))
    check("h: CGST!=SGST fails", r["valid"] is False)
    # (i) total mismatch fails (total 118000 vs 118001 is within 0.50?
    # no: 1.00 > 0.50, fails)
    r = E.build(E.parse_inputs({"invoice_json": good(total_value=118001)}))
    check("i: total mismatch fails", r["valid"] is False)
    # (j) rounding tolerance: total off by 0.40 passes totals check
    r = E.build(E.parse_inputs({"invoice_json": good(total_value=118000.4)}))
    check("j: 0.40 rounding tolerated", r["valid"] is True, str(r["checks"]))
    # (k) bad HSN (2 digits) fails
    r = E.build(E.parse_inputs({"invoice_json": good(
        items=[{"hsn": "99", "taxable": 100000}])}))
    check("k: 2-digit HSN fails", r["valid"] is False)
    # (l) 6- and 8-digit HSN pass
    for hsn in ("998311", "99831111"):
        r = E.build(E.parse_inputs({"invoice_json": good(
            items=[{"hsn": hsn, "taxable": 100000}])}))
        check("l: HSN %s passes" % hsn, r["valid"] is True, str(r["checks"]))
    # (m) missing invoice number fails
    r = E.build(E.parse_inputs({"invoice_json": good(invoice_no="")}))
    check("m: missing invoice no fails", r["valid"] is False)
    # (n) bad date fails
    r = E.build(E.parse_inputs({"invoice_json": good(invoice_date="05-11-2026")}))
    check("n: bad date fails", r["valid"] is False)
    # (o) empty items fails
    r = E.build(E.parse_inputs({"invoice_json": good(items=[])}))
    check("o: empty items fails", r["valid"] is False)
    # (p) threshold note states Rs 5 crore rule
    r = E.build(E.parse_inputs({"invoice_json": good()}))
    check("p: threshold note Rs 5 crore", "Rs 5 crore" in r["threshold_note"])
    check("p: offline note present", "Offline validation only" in r["offline_note"])
    # (q) validation: bad JSON string, non-dict, missing field
    for bad, why in [
            ({"invoice_json": "{not json"}, "malformed JSON"),
            ({"invoice_json": [1, 2]}, "non-object JSON"),
            ({}, "missing invoice_json"),
            ("not a dict", "non-dict payload"),
    ]:
        try:
            E.parse_inputs(bad)
            check("reject: " + why, False, "no ValueError")
        except ValueError:
            check("reject: " + why, True)
    md = E.export_text(r, "md")
    check("export md has VALID", "VALID" in md)

    print("%d passed, %d failed" % (PASSED, len(FAILED)))
    for f in FAILED:
        print("FAIL:", f)
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
