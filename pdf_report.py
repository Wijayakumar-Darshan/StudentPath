"""
pdf_report.py
Generates downloadable PDF reports:
  - Individual student performance report (per term marks + AI plan + chart)
  - End-of-year overall summary report (average across 3 terms per subject)

Uses fpdf2 (pure python, no system dependency) + matplotlib for charts.
"""

import io
import tempfile
import os
from fpdf import FPDF
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def _bar_chart_image(labels, current_vals, cutoff_vals, title):
    fig, ax = plt.subplots(figsize=(6, 3.2))
    x = range(len(labels))
    width = 0.35
    ax.bar([i - width / 2 for i in x], current_vals, width, label="Student Marks", color="#4C72B0")
    ax.bar([i + width / 2 for i in x], cutoff_vals, width, label="Minimum Cutoff", color="#DD8452")
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels, rotation=30, ha="right", fontsize=7)
    ax.set_ylim(0, 100)
    ax.set_ylabel("Marks")
    ax.set_title(title, fontsize=10)
    ax.legend(fontsize=7)
    fig.tight_layout()

    tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
    fig.savefig(tmp.name, dpi=150)
    plt.close(fig)
    return tmp.name


class ReportPDF(FPDF):
    def header(self):
        self.set_font("Helvetica", "B", 14)
        self.cell(0, 10, "Student Performance Report", ln=True, align="C")
        self.set_font("Helvetica", "", 10)
        self.ln(2)

    def footer(self):
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.cell(0, 10, f"Page {self.page_no()}", align="C")


def generate_term_report(student, term, year, marks_rows, ai_plan=None, ai_summary=None):
    """
    student: dict (reg_no, name, stream_name, career_name)
    marks_rows: list of dicts (subject_name, marks)
    ai_plan: list from ai_advisor.build_improvement_plan (optional)
    """
    pdf = ReportPDF()
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, f"Term {term} Report - Year {year}", ln=True)
    pdf.set_font("Helvetica", "", 11)
    pdf.cell(0, 7, f"Registration No: {student['reg_no']}", ln=True)
    pdf.cell(0, 7, f"Name: {student['name']}", ln=True)
    pdf.cell(0, 7, f"Stream: {student.get('stream_name', '-')}", ln=True)
    pdf.cell(0, 7, f"Career Dream: {student.get('career_name', '-')}", ln=True)
    pdf.ln(4)

    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(90, 8, "Subject", border=1)
    pdf.cell(40, 8, "Marks", border=1, align="C", ln=True)
    pdf.set_font("Helvetica", "", 11)
    total = 0
    for r in marks_rows:
        pdf.cell(90, 8, r["subject_name"], border=1)
        pdf.cell(40, 8, str(r["marks"]), border=1, align="C", ln=True)
        total += r["marks"]
    if marks_rows:
        avg = round(total / len(marks_rows), 2)
        pdf.set_font("Helvetica", "B", 11)
        pdf.cell(90, 8, "Average", border=1)
        pdf.cell(40, 8, str(avg), border=1, align="C", ln=True)

    if ai_plan:
        pdf.ln(6)
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(0, 8, "AI Career-Readiness Insight", ln=True)
        pdf.set_font("Helvetica", "", 10)
        if ai_summary:
            pdf.multi_cell(0, 6, ai_summary)
        pdf.ln(2)

        labels = [p["subject"] for p in ai_plan]
        cur = [p["current"] for p in ai_plan]
        cutoffs = [p["cutoff"] for p in ai_plan]
        img_path = _bar_chart_image(labels, cur, cutoffs, "Marks vs Career Minimum Cutoff")
        pdf.image(img_path, x=15, w=180)
        os.unlink(img_path)

        pdf.ln(4)
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(70, 7, "Subject", border=1)
        pdf.cell(30, 7, "Current", border=1, align="C")
        pdf.cell(30, 7, "Target", border=1, align="C")
        pdf.cell(30, 7, "Status", border=1, align="C", ln=True)
        pdf.set_font("Helvetica", "", 9)
        for p in ai_plan:
            pdf.cell(70, 7, p["subject"], border=1)
            pdf.cell(30, 7, str(p["current"]), border=1, align="C")
            pdf.cell(30, 7, str(p["cutoff"]), border=1, align="C")
            pdf.cell(30, 7, p["status"], border=1, align="C", ln=True)

    return bytes(pdf.output(dest="S"))


def generate_year_summary_report(student, year, subject_term_avgs, overall_avg, ai_plan=None, ai_summary=None):
    """
    subject_term_avgs: list of dicts {subject_name, term1, term2, term3, average}
    """
    pdf = ReportPDF()
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, f"End-of-Year Summary Report - {year}", ln=True)
    pdf.set_font("Helvetica", "", 11)
    pdf.cell(0, 7, f"Registration No: {student['reg_no']}", ln=True)
    pdf.cell(0, 7, f"Name: {student['name']}", ln=True)
    pdf.cell(0, 7, f"Stream: {student.get('stream_name', '-')}", ln=True)
    pdf.cell(0, 7, f"Career Dream: {student.get('career_name', '-')}", ln=True)
    pdf.ln(4)

    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(60, 8, "Subject", border=1)
    pdf.cell(30, 8, "Term 1", border=1, align="C")
    pdf.cell(30, 8, "Term 2", border=1, align="C")
    pdf.cell(30, 8, "Term 3", border=1, align="C")
    pdf.cell(30, 8, "Average", border=1, align="C", ln=True)
    pdf.set_font("Helvetica", "", 10)
    for row in subject_term_avgs:
        pdf.cell(60, 8, row["subject_name"], border=1)
        pdf.cell(30, 8, str(row.get("term1", "-")), border=1, align="C")
        pdf.cell(30, 8, str(row.get("term2", "-")), border=1, align="C")
        pdf.cell(30, 8, str(row.get("term3", "-")), border=1, align="C")
        pdf.cell(30, 8, str(row["average"]), border=1, align="C", ln=True)

    pdf.ln(4)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 8, f"Overall Yearly Average: {overall_avg}", ln=True)

    if ai_plan:
        pdf.ln(6)
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(0, 8, "AI Career-Readiness Insight (Yearly)", ln=True)
        pdf.set_font("Helvetica", "", 10)
        if ai_summary:
            pdf.multi_cell(0, 6, ai_summary)
        pdf.ln(2)

        labels = [p["subject"] for p in ai_plan]
        cur = [p["current"] for p in ai_plan]
        cutoffs = [p["cutoff"] for p in ai_plan]
        img_path = _bar_chart_image(labels, cur, cutoffs, "Yearly Average vs Career Minimum Cutoff")
        pdf.image(img_path, x=15, w=180)
        os.unlink(img_path)

    return bytes(pdf.output(dest="S"))
