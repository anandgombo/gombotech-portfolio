"""Build the baseline resume PDF from verified portfolio facts only."""

from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    HRFlowable,
    KeepTogether,
    ListFlowable,
    ListItem,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

INK = colors.HexColor("#101513")
MUTED = colors.HexColor("#58635B")
ACCENT = colors.HexColor("#B7E33F")
PAPER = colors.HexColor("#F5F6F0")
LINE = colors.HexColor("#D9DED5")


def build_resume_pdf() -> bytes:
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=16 * mm,
        leftMargin=16 * mm,
        topMargin=14 * mm,
        bottomMargin=16 * mm,
        title="Anand Jaiswal - Resume",
        author="Anand Jaiswal",
        subject="Python Django Developer | Microsoft Dynamics 365 F&O | ERP Developer",
    )
    styles = getSampleStyleSheet()
    body = ParagraphStyle(
        "Body", parent=styles["BodyText"], fontName="Helvetica", fontSize=9.2,
        leading=13.2, textColor=INK, spaceAfter=3,
    )
    small = ParagraphStyle("Small", parent=body, fontSize=8.2, leading=11, textColor=MUTED)
    section = ParagraphStyle(
        "Section", parent=body, fontName="Helvetica-Bold", fontSize=10.2,
        leading=13, textColor=INK, spaceBefore=9, spaceAfter=4,
    )
    role = ParagraphStyle("Role", parent=body, fontName="Helvetica-Bold", fontSize=8.5, leading=11)
    story = []

    header_left = [
        Paragraph(
            '<font color="#F5F6F0" size="23"><b>ANAND JAISWAL</b></font>',
            ParagraphStyle("Name", parent=body, leading=27),
        ),
        Spacer(1, 2),
        Paragraph(
            '<font color="#D7FF5F" size="9.5"><b>GomboTech  /  Python Django Developer  /  '
            'Microsoft Dynamics 365 F&amp;O  /  ERP Developer</b></font>',
            ParagraphStyle("TopRole", parent=body, leading=13),
        ),
    ]
    contact = (
        "anandjais7530@gmail.com  |  github.com/anandgombo  |  linkedin.com/in/anand-jaiswal-a79aa6338  |  "
        "learn.microsoft.com/en-us/users/anandjaiswal-7283"
    )
    header = Table(
        [[header_left], [Paragraph(f'<font color="#C8D0C8" size="7.8">{escape(contact)}</font>', small)]],
        colWidths=[doc.width],
    )
    header.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), INK),
                ("LEFTPADDING", (0, 0), (-1, -1), 11 * mm),
                ("RIGHTPADDING", (0, 0), (-1, -1), 9 * mm),
                ("TOPPADDING", (0, 0), (-1, 0), 9 * mm),
                ("BOTTOMPADDING", (0, -1), (-1, -1), 8 * mm),
                ("TOPPADDING", (0, 1), (-1, 1), 3),
            ]
        )
    )
    story.extend([header, Spacer(1, 6 * mm)])

    def heading(text):
        story.append(Paragraph(escape(text).upper(), section))
        story.append(HRFlowable(width="100%", thickness=0.6, color=LINE, spaceAfter=5))

    def bullets(items):
        return ListFlowable(
            [ListItem(Paragraph(item, body), leftIndent=9, value="circle") for item in items],
            bulletType="bullet", start="circle", leftIndent=10, bulletFontSize=5,
            bulletColor=ACCENT, spaceBefore=1,
        )

    heading("Professional summary")
    story.append(
        Paragraph(
            "BCA graduate and MCA student (2025-2027) focused on Python development, enterprise "
            "resource planning and Microsoft Dynamics 365 Finance &amp; Operations. Building practical "
            "software projects and studying ERP business processes across Finance, Supply Chain "
            "Management, Procurement, Inventory and Manufacturing.",
            body,
        )
    )

    heading("Education")
    education_rows = [
        [
            Paragraph("<b>Master of Computer Applications (MCA)</b><br/>SAGE University / Sanjeev Agarwal Global Educational University", body),
            Paragraph("<b>2025 - 2027</b><br/>In progress", small),
        ],
        [
            Paragraph("<b>Bachelor of Computer Applications (BCA)</b>", body),
            Paragraph("<b>Completed</b>", small),
        ],
    ]
    edu = Table(education_rows, colWidths=[doc.width - 39 * mm, 39 * mm])
    edu.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
        ("LINEBELOW", (0, 0), (-1, 0), 0.4, LINE),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
    ]))
    story.append(edu)

    heading("Technical skills")
    skills = [
        ("Programming", "Python, SQL, JavaScript"),
        ("Backend", "Django, Django REST Framework"),
        ("Frontend", "HTML5, CSS3, Bootstrap 5"),
        ("Databases", "PostgreSQL, MySQL, SQL Server"),
        ("Microsoft ERP", "Dynamics 365 Finance &amp; Operations, Finance fundamentals, Supply Chain Management, Procurement, Inventory Management, Lifecycle Services, X++ fundamentals"),
        ("Tools", "Git, GitHub, Visual Studio, Postman, VS Code"),
    ]
    skill_rows = [
        [Paragraph(f"<b>{label}</b>", small), Paragraph(value, body)] for label, value in skills
    ]
    skill_table = Table(skill_rows, colWidths=[33 * mm, doc.width - 33 * mm])
    skill_table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BACKGROUND", (0, 0), (0, -1), PAPER),
        ("LINEBELOW", (0, 0), (-1, -2), 0.4, LINE),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(skill_table)

    heading("Selected projects")
    projects = [
        (
            "LEMON ERP - ERP system inspired by Microsoft Dynamics 365 F&amp;O",
            "Python, Django, PostgreSQL, Django REST Framework, Bootstrap. Modules: Finance, Procurement, "
            "Inventory, Sales, Warehouse and Manufacturing. Status: Live demo on Render.",
        ),
        (
            "LEMON CODE - Developer collaboration and project management platform",
            "Python, Django, Django REST Framework, PostgreSQL, JavaScript. Features: project management, "
            "tasks, team collaboration, code snippets and GitHub integration. Status: Live demo on Render.",
        ),
        (
            "E-Commerce Platform - Full-stack e-commerce web application",
            "Python, Django, PostgreSQL, JavaScript. Focus: product catalogue, cart and order workflows. Status: Live demo on Render.",
        ),
        (
            "Bank Management System - Python/Django banking application",
            "Python, Django, PostgreSQL. Focus: customer, account and transaction workflows. Status: Live demo on Render.",
        ),
        (
            "Hotel Management System - Reservation and hotel operations system",
            "Python, Django, PostgreSQL. Focus: room inventory, reservations and guest records. Status: Live demo on Render.",
        ),
        (
            "College Management System - Student and academic management platform",
            "Python, Django, PostgreSQL. Focus: student records, academic management and administration. Status: Live demo on Render.",
        ),
    ]
    for title, detail in projects:
        story.append(KeepTogether([
            Paragraph(f"<b>{title}</b>", role),
            Paragraph(detail, body),
            Spacer(1, 2),
        ]))

    heading("Microsoft Learn and continuous learning")
    story.append(Paragraph(
        "Dynamics 365 Finance &amp; Operations  /  Supply Chain Management  /  Microsoft Power Platform  /  Azure and AI",
        role,
    ))
    story.append(Paragraph(
        "Building practical ERP process knowledge and cloud fundamentals through Microsoft Learn. "
        "Profile: learn.microsoft.com/en-us/users/anandjaiswal-7283",
        body,
    ))

    def footer(canvas, document):
        canvas.saveState()
        canvas.setStrokeColor(LINE)
        canvas.line(16 * mm, 11 * mm, A4[0] - 16 * mm, 11 * mm)
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(MUTED)
        canvas.drawString(16 * mm, 7 * mm, "Anand Jaiswal  |  GomboTech  |  Resume")
        canvas.drawRightString(A4[0] - 16 * mm, 7 * mm, f"Page {document.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return buffer.getvalue()


if __name__ == "__main__":
    from pathlib import Path

    output = Path(__file__).resolve().parent / "documents" / "Anand_Jaiswal_Resume.pdf"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(build_resume_pdf())
    print(f"Wrote {output} ({output.stat().st_size:,} bytes)")
