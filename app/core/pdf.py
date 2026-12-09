"""Downloadable marksheet PDF (core fonts only, so ASCII text)."""
import os
from datetime import datetime

from fpdf import FPDF


def marksheet(r, exam):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_auto_page_break(True, margin=15)

    uni = os.getenv("UNIVERSITY_NAME", "Northbridge University").encode("latin-1", "replace").decode("latin-1")
    pdf.set_fill_color(11, 37, 82)
    pdf.rect(0, 0, 210, 32, "F")
    pdf.set_fill_color(242, 179, 61)
    pdf.rect(0, 32, 210, 1.6, "F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Times", "B", 20)
    pdf.set_xy(10, 7)
    pdf.cell(0, 9, uni.upper())
    pdf.set_text_color(245, 210, 122)
    pdf.set_font("Helvetica", "B", 10)
    pdf.set_xy(10, 17)
    pdf.cell(0, 6, "Statement of Marks (Provisional)")
    pdf.set_text_color(220, 228, 240)
    pdf.set_font("Helvetica", "", 9)
    pdf.set_xy(10, 23)
    pdf.cell(0, 6, exam)

    pdf.set_text_color(15, 23, 42)
    pdf.set_xy(10, 40)
    pdf.set_font("Helvetica", "", 11)
    info = [("Name", r["name"]), ("Roll No.", r["roll_no"]), ("Registration No.", r["reg_no"]),
            ("Programme", r["program"] or "-"), ("Semester", r["semester"] or "-")]
    for label, value in info:
        pdf.set_font("Helvetica", "B", 11)
        pdf.cell(45, 7, label)
        pdf.set_font("Helvetica", "", 11)
        pdf.cell(0, 7, str(value), new_x="LMARGIN", new_y="NEXT")

    pdf.ln(4)
    widths = [28, 82, 20, 20, 20, 20]
    headers = ["Code", "Subject", "Credits", "Marks", "Grade", "GP"]
    pdf.set_fill_color(11, 37, 82)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 10)
    for w, h in zip(widths, headers):
        pdf.cell(w, 8, h, border=1, fill=True, align="C")
    pdf.ln()
    pdf.set_text_color(15, 23, 42)
    pdf.set_font("Helvetica", "", 10)
    for s in r["subjects"]:
        row = [s["code"], s["name"][:42], s["credits"], s["marks"], s["grade"], s["gp"]]
        for i, (w, v) in enumerate(zip(widths, row)):
            pdf.cell(w, 8, str(v), border=1, align="L" if i == 1 else "C")
        pdf.ln()

    pdf.ln(5)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(60, 8, f"SGPA: {r['sgpa']:.2f}")
    pdf.cell(70, 8, f"Total: {r['total_marks']} / {r['max_marks']}")
    pdf.cell(0, 8, "Result: " + ("PASS" if r["passed"] else "FAIL (backlog)"),
             new_x="LMARGIN", new_y="NEXT")

    pdf.ln(10)
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(100, 116, 139)
    pdf.multi_cell(0, 5, "This is a computer-generated provisional statement of marks issued by the Controller of Examinations. "
                         f"Generated {datetime.now():%d %b %Y, %I:%M %p}.")
    return bytes(pdf.output())
