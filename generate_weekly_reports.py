"""
Generate 13 weekly FYP progress-report PDFs (Standard format) for:
  AI Agent-Based Multi-Organization Complaint Management System
Students: Hassan Altaf (IAC-FA22-BCS-015) & Asim Iqbal (IAC-FA22-BCS-050)
Institute for Art and Culture - BS Computer Science (2022-2026)
Supervisor: Ms. Sobia Iqbal
"""
import os
from datetime import date, timedelta

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)

# ----------------------------------------------------------------------------- config
UNIVERSITY = "Institute for Art and Culture"
DEPARTMENT = "Department of Computer Science"
PROGRAM = "BS Computer Science (2022 - 2026)"
PROJECT = "AI Agent-Based Multi-Organization Complaint Management System"
SUPERVISOR = "Ms. Sobia Iqbal"
STUDENTS = [
    ("Hassan Altaf", "IAC-FA22-BCS-015"),
    ("Asim Iqbal", "IAC-FA22-BCS-050"),
]

NAVY = colors.HexColor("#0F172A")
BLUE = colors.HexColor("#2563EB")
SKY = colors.HexColor("#93C5FD")
LIGHT = colors.HexColor("#EFF4FF")
GREY = colors.HexColor("#475569")
LINE = colors.HexColor("#CBD5E1")

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Weekly-Reports")

# Week 1 starts on this date (09 Mar 2026, a Monday)
_start = date(2026, 3, 9)


def week_range(n: int) -> str:
    s = _start + timedelta(days=7 * (n - 1))
    e = s + timedelta(days=6)
    return f"{s.strftime('%d %b %Y')} - {e.strftime('%d %b %Y')}"


# ----------------------------------------------------------------------------- content
WEEKS = [
    {
        "title": "Project Selection & Requirement Gathering",
        "tasks": [
            "Finalized the Final Year Project topic and discussed its scope with the supervisor.",
            "Studied existing public-utility complaint systems and identified their limitations "
            "(manual handling, no real-time tracking, and language barriers).",
            "Identified the target organizations: LESCO, WASA, SNGPL, and LWMC.",
            "Documented the problem statement, motivation, and core objectives.",
        ],
        "progress": [
            "FYP topic formally approved by the supervisor.",
            "Problem statement, objectives, and project scope documented.",
        ],
        "tools": "MS Word, draw.io, Google Scholar, web research.",
        "problems": [
            "Narrowing the scope across multiple organizations.",
            "Deciding the appropriate AI/agent-based approach for the system.",
        ],
        "next": "Perform detailed requirement analysis and prepare the Software Requirements "
                "Specification (SRS).",
    },
    {
        "title": "Requirement Analysis & SRS Preparation",
        "tasks": [
            "Gathered functional requirements: multi-organization complaints, conversational "
            "chatbot, voice input, location capture, PDF generation, tracking, and notifications.",
            "Defined non-functional requirements: security, scalability, and bilingual "
            "(English / Roman Urdu) support.",
            "Identified system actors: Citizen, Authority/Officer, Field Team, and Admin.",
            "Prepared use cases and use-case diagrams for the major workflows.",
        ],
        "progress": [
            "Complete SRS document prepared.",
            "Use-case diagrams and actor responsibilities finalized.",
        ],
        "tools": "MS Word, draw.io / Lucidchart.",
        "problems": [
            "Capturing the organization-specific complaint fields for each utility.",
        ],
        "next": "Design the overall system architecture and database schema.",
    },
    {
        "title": "System Design & Architecture",
        "tasks": [
            "Designed a microservices architecture: an API gateway with six backend services.",
            "Designed the database schema and Entity-Relationship Diagram (ERD).",
            "Finalized the technology stack: Python/FastAPI, PostgreSQL, React/Vite/TypeScript, "
            "FAISS, and JWT.",
            "Defined API contracts and gateway routing for inter-service communication.",
        ],
        "progress": [
            "Architecture diagram, ERD, and API design completed and approved.",
            "Service boundaries and responsibilities clearly defined.",
        ],
        "tools": "draw.io, dbdiagram.io, FastAPI documentation.",
        "problems": [
            "Deciding service boundaries and choosing between REST and WebSocket "
            "for inter-service communication.",
        ],
        "next": "Set up the development environment and build the backend project skeleton.",
    },
    {
        "title": "Environment Setup & Backend Foundation (Phase 0)",
        "tasks": [
            "Initialized the Git repository and the overall project folder structure.",
            "Built a shared library (configuration, logging, error handling, health checks, "
            "and a FastAPI app factory).",
            "Scaffolded seven FastAPI microservices, each running on its own port via Uvicorn.",
            "Implemented the API gateway (reverse-proxy and readiness aggregation) and set up "
            "the PostgreSQL database with per-service schemas.",
        ],
        "progress": [
            "All services boot successfully and the gateway aggregates their health.",
            "Database initialized with roles and schemas; cross-platform dev tooling ready.",
        ],
        "tools": "Python 3.11, FastAPI, Uvicorn, PostgreSQL 17, Git, VS Code.",
        "problems": [
            "Configuring a no-Docker, multi-service local setup on Windows.",
            "PostgreSQL client tools not available on the system PATH.",
        ],
        "next": "Implement the authentication and role-based access control service.",
    },
    {
        "title": "Authentication & Role-Based Access Control (Auth Service)",
        "tasks": [
            "Implemented JWT-based authentication and secure login endpoints.",
            "Implemented Role-Based Access Control (Admin, Officer, and Field Team roles).",
            "Added user account management with hashed passwords and database seeding.",
            "Integrated authentication middleware at the API gateway.",
        ],
        "progress": [
            "Secure login working with role enforcement across the system.",
            "JWT tokens validated and authorization context propagated to services.",
        ],
        "tools": "FastAPI, PyJWT, passlib / bcrypt, SQLAlchemy, Alembic.",
        "problems": [
            "Propagating the authenticated user context to microservices via the gateway.",
        ],
        "next": "Build the knowledge base and RAG-based retrieval service.",
    },
    {
        "title": "Knowledge Base & RAG Retrieval Service",
        "tasks": [
            "Built a per-organization knowledge base of complaint types and required fields.",
            "Generated text embeddings and implemented FAISS vector retrieval.",
            "Implemented structured matching of a citizen's free-text complaint to the correct "
            "complaint type.",
            "Created tooling to seed and update the knowledge base.",
        ],
        "progress": [
            "RAG service accurately matches complaints to the correct organization-specific "
            "type and required fields.",
        ],
        "tools": "FAISS, sentence embeddings, FastAPI, NumPy.",
        "problems": [
            "Improving matching accuracy for mixed Roman Urdu and English text.",
            "Designing a reliable structured knowledge base.",
        ],
        "next": "Develop the guided conversational chatbot flow.",
    },
    {
        "title": "Conversational Chatbot Flow (Conversation Service)",
        "tasks": [
            "Built a guided, slot-filling chatbot engine for complaint registration.",
            "Added English and Roman Urdu support with per-field validation.",
            "Implemented voice input (speech-to-text) and conversation progress tracking.",
            "Implemented session and state management for each conversation.",
        ],
        "progress": [
            "End-to-end guided complaint conversation working with field validation.",
            "Citizens can describe complaints by text or voice in two languages.",
        ],
        "tools": "FastAPI, WebSocket, speech-to-text, finite state machine.",
        "problems": [
            "Handling free-text answers, validation loops, and bilingual parsing.",
        ],
        "next": "Implement the complaint lifecycle and official PDF generation.",
    },
    {
        "title": "Complaint Lifecycle & PDF Generation (Complaint Service)",
        "tasks": [
            "Implemented complaint registration with unique IDs (e.g. LESCO-2026-00001).",
            "Built the status lifecycle: Submitted -> Assigned -> In Progress -> Resolved.",
            "Implemented official complaint PDF generation.",
            "Added secure, tokenized PDF download links.",
        ],
        "progress": [
            "Complaints are persisted with full status history.",
            "An official, downloadable PDF is generated for every complaint.",
        ],
        "tools": "FastAPI, SQLAlchemy, ReportLab (PDF), PostgreSQL.",
        "problems": [
            "Designing the status state machine and a clean official PDF layout.",
        ],
        "next": "Implement location capture, priority scoring, and duplicate detection.",
    },
    {
        "title": "Geo, Priority & Duplicate Detection (Geo-Priority Service)",
        "tasks": [
            "Integrated interactive map location capture and reverse geocoding.",
            "Implemented automatic priority scoring (severity, area impact, and critical "
            "keywords such as gas leaks).",
            "Implemented duplicate and cluster detection based on geographic proximity.",
        ],
        "progress": [
            "Exact location pinning, automatic priority assignment, and duplicate alerts "
            "are working.",
        ],
        "tools": "Leaflet, OpenStreetMap / Nominatim, geopy, FastAPI.",
        "problems": [
            "Tuning priority weights and the duplicate-distance threshold.",
        ],
        "next": "Implement notifications and SLA-based auto-escalation.",
    },
    {
        "title": "Notifications & SLA Escalation (Notification Service)",
        "tasks": [
            "Implemented SMS and email notifications for registration and status updates.",
            "Implemented Service Level Agreement (SLA) timers for each complaint.",
            "Implemented automatic escalation events when an SLA is breached.",
            "Integrated Redis publish/subscribe for asynchronous event handling.",
        ],
        "progress": [
            "Citizens are notified via SMS and email; overdue complaints escalate "
            "automatically.",
        ],
        "tools": "SMTP / email, SMS gateway, Redis pub/sub, FastAPI.",
        "problems": [
            "Configuring asynchronous event handling and SLA timing logic.",
        ],
        "next": "Build the frontend Citizen Portal and Authority dashboard.",
    },
    {
        "title": "Frontend - Citizen Portal & Authority Dashboard",
        "tasks": [
            "Built the React frontend with a reusable design system and theming.",
            "Developed the Citizen Portal: landing page, chatbot complaint filing, complaint "
            "tracking, and resolution feedback.",
            "Developed the Authority map-dashboard: complaints on a map, filters, detail "
            "drawer, and assignment to field teams.",
            "Integrated the frontend with all backend microservices.",
        ],
        "progress": [
            "Full user interface integrated with the backend.",
            "Citizens can file and track complaints; authorities can manage them.",
        ],
        "tools": "React 18, Vite, TypeScript, Tailwind CSS, React Query, Framer Motion, Leaflet.",
        "problems": [
            "Achieving a professional, government-grade and fully responsive UI.",
        ],
        "next": "Perform integration testing and fix identified bugs.",
    },
    {
        "title": "Integration, Testing & Bug Fixing",
        "tasks": [
            "Performed end-to-end integration of all microservices and the frontend.",
            "Wrote and executed unit and integration tests.",
            "Fixed bugs, including a location-confirmation UI issue and validation edge cases.",
            "Carried out accessibility (a11y) improvements and UI polishing.",
        ],
        "progress": [
            "The complete complaint flow verified end-to-end.",
            "Major bugs resolved and the interface refined.",
        ],
        "tools": "Pytest, ESLint (jsx-a11y), React Testing, browser developer tools.",
        "problems": [
            "Resolving cross-service integration edge cases and UI layout issues.",
        ],
        "next": "Conduct final testing, prepare documentation, and ready the demo.",
    },
    {
        "title": "Final Testing, Documentation & Project Report",
        "tasks": [
            "Performed final system testing and verification of all modules.",
            "Wrote the final project report, technical documentation, and user manual.",
            "Reviewed the complete system against the initial objectives and requirements.",
            "Prepared the project demonstration and compiled the final deliverables.",
        ],
        "progress": [
            "System complete, fully tested, and well documented.",
            "Project ready for final demonstration and viva.",
        ],
        "tools": "MS Word, Pytest, Git.",
        "problems": [
            "Ensuring documentation completeness and handling final edge-case fixes.",
        ],
        "next": "Final presentation and project viva.",
    },
]

# ----------------------------------------------------------------------------- styles
styles = getSampleStyleSheet()
H_UNI = ParagraphStyle("uni", parent=styles["Title"], fontName="Helvetica-Bold",
                       fontSize=17, textColor=NAVY, alignment=TA_CENTER, spaceAfter=2, leading=20)
H_SUB = ParagraphStyle("sub", parent=styles["Normal"], fontSize=10.5, textColor=GREY,
                       alignment=TA_CENTER, spaceAfter=1)
H_BANNER = ParagraphStyle("banner", parent=styles["Normal"], fontName="Helvetica-Bold",
                          fontSize=13, textColor=colors.white, alignment=TA_CENTER, leading=16)
H_SEC = ParagraphStyle("sec", parent=styles["Normal"], fontName="Helvetica-Bold",
                       fontSize=11.5, textColor=BLUE, spaceBefore=10, spaceAfter=4)
BODY = ParagraphStyle("body", parent=styles["Normal"], fontSize=10.3, textColor=colors.HexColor("#1E293B"),
                      leading=15, alignment=TA_JUSTIFY)
DOT = ParagraphStyle("dot", parent=styles["Normal"], fontSize=11, leading=14, textColor=BLUE)
LABEL = ParagraphStyle("label", parent=styles["Normal"], fontName="Helvetica-Bold",
                       fontSize=9.8, textColor=NAVY)
VALUE = ParagraphStyle("value", parent=styles["Normal"], fontSize=9.8, textColor=colors.HexColor("#1E293B"))


def bullets(items):
    """Clean, perfectly-aligned bullet list rendered as a two-column table."""
    rows = [[Paragraph("•", DOT), Paragraph(t, BODY)] for t in items]
    t = Table(rows, colWidths=[5 * mm, 165 * mm])
    t.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ("LEFTPADDING", (0, 0), (0, -1), 4),
        ("RIGHTPADDING", (0, 0), (0, -1), 0),
        ("LEFTPADDING", (1, 0), (1, -1), 0),
    ]))
    return t


def banner(week_no):
    """Full-width navy banner with the title and week number centered together."""
    text = ('WEEKLY PROGRESS REPORT'
            '&nbsp;&nbsp;&nbsp;&nbsp;<font color="#93C5FD">|</font>&nbsp;&nbsp;&nbsp;&nbsp;'
            f'<font color="#93C5FD">WEEK {week_no:02d}</font>')
    t = Table([[Paragraph(text, H_BANNER)]], colWidths=[170 * mm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), NAVY),
        ("TOPPADDING", (0, 0), (-1, -1), 9),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    return t


def info_table(week_no):
    students_str = "<br/>".join(f"{n} &nbsp;({r})" for n, r in STUDENTS)
    rows = [
        [Paragraph("Project Title", LABEL), Paragraph(PROJECT, VALUE)],
        [Paragraph("Week No.", LABEL), Paragraph(f"Week {week_no:02d}", VALUE)],
        [Paragraph("Duration", LABEL), Paragraph(week_range(week_no), VALUE)],
        [Paragraph("Submitted By", LABEL), Paragraph(students_str, VALUE)],
        [Paragraph("Supervisor", LABEL), Paragraph(SUPERVISOR, VALUE)],
    ]
    t = Table(rows, colWidths=[35 * mm, 135 * mm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), LIGHT),
        ("BOX", (0, 0), (-1, -1), 0.7, LINE),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, LINE),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
    ]))
    return t


def signature_block():
    cell = ParagraphStyle("sig", parent=styles["Normal"], fontSize=9.5, textColor=GREY, alignment=TA_CENTER)
    rows = [[
        Paragraph("<br/><br/>______________________<br/>Student Signature", cell),
        Paragraph("<br/><br/>______________________<br/>Supervisor Signature", cell),
    ]]
    t = Table(rows, colWidths=[85 * mm, 85 * mm])
    t.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 14),
    ]))
    return t


def footer(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(LINE)
    canvas.line(20 * mm, 14 * mm, 190 * mm, 14 * mm)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(GREY)
    canvas.drawString(20 * mm, 9 * mm, f"{UNIVERSITY}  |  {PROGRAM}")
    canvas.drawRightString(190 * mm, 9 * mm, "Weekly Progress Report")
    canvas.restoreState()


def build_week(week_no, data):
    path = os.path.join(OUT_DIR, f"Week-{week_no:02d}.pdf")
    doc = SimpleDocTemplate(
        path, pagesize=A4,
        leftMargin=20 * mm, rightMargin=20 * mm, topMargin=18 * mm, bottomMargin=20 * mm,
        title=f"Weekly Report - Week {week_no:02d}",
        author=", ".join(n for n, _ in STUDENTS),
    )
    el = []
    el.append(Paragraph(UNIVERSITY, H_UNI))
    el.append(Paragraph(DEPARTMENT, H_SUB))
    el.append(Paragraph(PROGRAM, H_SUB))
    el.append(Spacer(1, 5))
    el.append(HRFlowable(width="100%", thickness=1.4, color=BLUE))
    el.append(Spacer(1, 8))
    el.append(banner(week_no))
    el.append(Spacer(1, 6))
    el.append(Paragraph(f"<b>{data['title']}</b>",
                        ParagraphStyle("wt", parent=styles["Normal"], fontSize=11.5,
                                       textColor=NAVY, alignment=TA_CENTER, spaceAfter=8)))
    el.append(info_table(week_no))
    el.append(Spacer(1, 4))

    el.append(Paragraph("1.&nbsp; Tasks Performed", H_SEC))
    el.append(bullets(data["tasks"]))
    el.append(Paragraph("2.&nbsp; Progress / Achievements", H_SEC))
    el.append(bullets(data["progress"]))
    el.append(Paragraph("3.&nbsp; Tools &amp; Technologies", H_SEC))
    el.append(Paragraph(data["tools"], BODY))
    el.append(Paragraph("4.&nbsp; Problems Faced", H_SEC))
    el.append(bullets(data["problems"]))
    el.append(Paragraph("5.&nbsp; Plan for Next Week", H_SEC))
    el.append(Paragraph(data["next"], BODY))

    el.append(Spacer(1, 6))
    el.append(HRFlowable(width="100%", thickness=0.6, color=LINE))
    el.append(signature_block())

    doc.build(el, onFirstPage=footer, onLaterPages=footer)
    return path


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    made = []
    for i, data in enumerate(WEEKS, start=1):
        made.append(build_week(i, data))
    print(f"Generated {len(made)} PDFs in: {OUT_DIR}")
    for p in made:
        print("  -", os.path.basename(p))


if __name__ == "__main__":
    main()
