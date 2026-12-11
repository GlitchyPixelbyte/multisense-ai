"""Deterministic generator for the five original MultiSense AI academic test inputs."""

from __future__ import annotations

import io
import json
import random
from pathlib import Path
from typing import Dict, List

import pymupdf
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

BASE_SAMPLE_DIR = Path(__file__).resolve().parent


def _load_font(size: int, bold: bool = False) -> ImageFont.ImageFont:
    candidates = (
        [
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
        if bold
        else [
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
    )
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def generate_test1_clear_notice_photo() -> Path:
    """Create Test 1: Clear high-resolution printed notice board photograph."""
    out_dir = BASE_SAMPLE_DIR / "images"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "test1_clear_notice_photo.png"

    img = Image.new("RGB", (1280, 920), color=(224, 215, 200))
    draw = ImageDraw.Draw(img)

    # Corkboard / wall frame
    draw.rectangle([40, 40, 1240, 880], fill=(248, 250, 252), outline=(30, 58, 95), width=6)
    draw.rectangle([40, 40, 1240, 185], fill=(30, 58, 95))

    f_title = _load_font(42, bold=True)
    f_sub = _load_font(24, bold=False)
    f_h2 = _load_font(28, bold=True)
    f_body = _load_font(22, bold=False)
    f_small = _load_font(19, bold=False)

    draw.text((80, 72), "TECHNOVA 2026: MULTIMODAL AI SYMPOSIUM", fill=(255, 255, 255), font=f_title)
    draw.text((80, 128), "Department of Computer Science & Engineering | Horizon Institute of Technology", fill=(203, 213, 225), font=f_sub)

    # Event details box
    draw.rounded_rectangle([80, 220, 730, 610], radius=16, fill=(239, 246, 255), outline=(147, 197, 253), width=2)
    draw.text((105, 242), "EVENT LOGISTICS & REGISTRATION", fill=(30, 64, 175), font=f_h2)

    details = [
        "Event Date: 18 December 2026",
        "Timings: 10:00 AM - 04:30 PM IST",
        "Venue: Auditorium Block B, Main Campus",
        "Registration Deadline: 14 December 2026",
        "Student Registration Fee: INR 350",
        "Faculty Coordinator: Dr. Ananya Deshmukh",
        "Contact Email: symposium@horizon-tech.edu",
        "Maximum Seats: 240 Participants",
    ]
    y = 295
    for line in details:
        draw.text((105, y), line, fill=(15, 23, 42), font=f_body)
        y += 38

    # Keynote speakers box
    draw.rounded_rectangle([760, 220, 1200, 610], radius=16, fill=(240, 253, 244), outline=(134, 239, 172), width=2)
    draw.text((785, 242), "KEYNOTE SPEAKERS", fill=(21, 128, 61), font=f_h2)
    speakers = [
        "10:30 AM - Prof. Vikram Rao",
        "   Topic: Vision-Language Models",
        "01:30 PM - Ms. Meera Kulkarni",
        "   Topic: Prompt Engineering",
        "03:00 PM - Live Lab Evaluation",
        "   Case Study 9 Showcase",
    ]
    y = 295
    for line in speakers:
        draw.text((785, y), line, fill=(20, 83, 45), font=f_body)
        y += 45

    # Footer banner
    draw.rounded_rectangle([80, 645, 1200, 830], radius=14, fill=(255, 247, 237), outline=(253, 186, 116), width=2)
    draw.text((105, 670), "IMPORTANT INSTRUCTIONS FOR PARTICIPANTS", fill=(154, 52, 18), font=f_h2)
    draw.text((105, 718), "• Carry your valid B.Tech Student ID card for entry verification at Gate 2.", fill=(67, 20, 7), font=f_small)
    draw.text((105, 752), "• Certificates will be issued digitally within 5 working days after feedback submission.", fill=(67, 20, 7), font=f_small)
    draw.text((105, 786), "• Notice Reference ID: HIT-CSE-2026-119 | Approved on 04 December 2026", fill=(124, 45, 18), font=f_small)

    img.save(out_path, format="PNG")
    return out_path


def generate_test2_receipt_blurry() -> Path:
    """Create Test 2: Low-quality / slightly blurry cafe receipt photograph with an ink smudge."""
    out_dir = BASE_SAMPLE_DIR / "images"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "test2_receipt_blurry.jpg"

    base = Image.new("RGB", (860, 1140), color=(196, 188, 176))
    paper = Image.new("RGB", (680, 980), color=(244, 241, 232))
    draw = ImageDraw.Draw(paper)

    f_h1 = _load_font(30, bold=True)
    f_h2 = _load_font(22, bold=True)
    f_mono = _load_font(21, bold=False)

    draw.text((75, 45), "GREENLEAF CAMPUS CAFE & BOOKS", fill=(35, 35, 35), font=f_h1)
    draw.text((150, 88), "Shop 4, Student Activity Center", fill=(65, 65, 65), font=f_mono)
    draw.text((170, 118), "GSTIN: 27AABCG4821K1Z9", fill=(65, 65, 65), font=f_mono)
    draw.line([(40, 160), (640, 160)], fill=(90, 90, 90), width=2)

    draw.text((45, 180), "Receipt No: GL-2026-0842", fill=(40, 40, 40), font=f_mono)
    draw.text((45, 212), "Date: 09/12/2026   Time: 14:22", fill=(40, 40, 40), font=f_mono)
    draw.text((45, 244), "Cashier: Rohan S.", fill=(40, 40, 40), font=f_mono)
    draw.line([(40, 285), (640, 285)], fill=(90, 90, 90), width=2)

    draw.text((45, 302), "ITEM                    QTY    AMOUNT", fill=(30, 30, 30), font=f_h2)
    items = [
        ("Cold Brew Coffee         2     220.00", 348),
        ("Veg Paneer Sandwich      1     130.00", 386),
        ("Spiral Notebook A4       1      70.00", 424),
    ]
    for txt, y in items:
        draw.text((45, y), txt, fill=(45, 45, 45), font=f_mono)

    # Partially smudged thermal print on SKU code line
    draw.text((45, 466), "SKU-Ref: 8839-??-41 (ink smudged)", fill=(135, 132, 125), font=f_mono)
    draw.ellipse([185, 462, 265, 495], fill=(210, 206, 198))

    draw.line([(40, 520), (640, 520)], fill=(90, 90, 90), width=2)
    draw.text((45, 545), "Subtotal:                      420.00", fill=(40, 40, 40), font=f_mono)
    draw.text((45, 582), "GST (5%):                       21.00", fill=(40, 40, 40), font=f_mono)
    draw.line([(40, 625), (640, 625)], fill=(90, 90, 90), width=2)
    draw.text((45, 648), "GRAND TOTAL (INR):             441.00", fill=(15, 15, 15), font=f_h2)
    draw.line([(40, 695), (640, 695)], fill=(90, 90, 90), width=2)

    draw.text((45, 725), "Payment Mode: UPI (Ref: 6344901287)", fill=(40, 40, 40), font=f_mono)
    draw.text((45, 762), "Status: PAID", fill=(40, 40, 40), font=f_mono)
    draw.text((135, 845), "Thank you for visiting GreenLeaf!", fill=(70, 70, 70), font=f_mono)

    # Paste onto desk surface, rotate slightly, add thermal noise and mild camera blur
    base.paste(paper, (90, 80))
    rotated = base.rotate(1.6, resample=Image.Resampling.BICUBIC, fillcolor=(188, 180, 168))

    rng = random.Random(42)
    noise_px = rotated.load()
    w, h = rotated.size
    for _ in range(18000):
        x = rng.randint(0, w - 1)
        y = rng.randint(0, h - 1)
        r, g, b = noise_px[x, y]
        delta = rng.randint(-18, 18)
        noise_px[x, y] = (
            max(0, min(255, r + delta)),
            max(0, min(255, g + delta)),
            max(0, min(255, b + delta)),
        )

    blurred = rotated.filter(ImageFilter.GaussianBlur(radius=1.7))
    blurred.save(out_path, format="JPEG", quality=68)
    return out_path


def generate_test3_plain_text() -> Path:
    """Create Test 3: Plain text project memo with deliberate timeline contradiction & missing owner."""
    out_dir = BASE_SAMPLE_DIR / "text"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "test3_project_memo.txt"

    content = """Project Update Memo — MultiSense AI Campus Pilot
Date: 10 December 2026
Prepared by: Aarav Sharma (Lead Student Coordinator, B.Tech CSE)

The Department of Computer Science has approved a pilot deployment of the MultiSense AI document review assistant for the Winter 2026 lab evaluation cycle. A total cloud API budget of INR 12,000 has been sanctioned for Gemini API inference and evaluation testing across 150 sample student submissions.

According to the Academic Calendar Revision circulated on 05 December 2026, the final submission deadline for Case Study 9 is 22 December 2026 at 05:00 PM IST. Dr. Kavita Nair will oversee rubric validation for Batch A and Batch B.

Hardware inventory checks indicate that 18 lab workstations already have Python 3.11+ installed, while 6 systems still lack local Tesseract OCR binaries. No separate GPU allocation is required because multimodal inference runs via the hosted Google Gemini API.

Reminder to all teams: submit all Case Study 9 deliverables, including Excel exports and validation logs, before 19 December 2026. The faculty reviewer assigned to audit Batch C submissions has not yet been finalized (TBD), and the approved data retention policy addendum has not been attached to this memo.
"""
    out_path.write_text(content, encoding="utf-8")
    return out_path


def generate_test4_text_pdf() -> Path:
    """Create Test 4: Digitally generated 2-page structured PDF with headings & budget table."""
    out_dir = BASE_SAMPLE_DIR / "documents"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "test4_academic_schedule.pdf"

    doc = SimpleDocTemplate(
        str(out_path),
        pagesize=A4,
        leftMargin=20 * mm,
        rightMargin=20 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm,
        title="B.Tech CSE Case Study 9 Assessment & Resource Policy",
        author="Department of Computer Science, Horizon Institute of Technology",
    )
    styles = getSampleStyleSheet()
    h1 = ParagraphStyle("H1", parent=styles["Heading1"], fontSize=16, textColor=colors.HexColor("#102A43"))
    h2 = ParagraphStyle("H2", parent=styles["Heading2"], fontSize=12.5, textColor=colors.HexColor("#1E3A5F"))
    body = ParagraphStyle("Body", parent=styles["Normal"], fontSize=10.5, leading=15)

    story = [
        Paragraph("B.Tech CSE (2026–2030) — AI Tools & Prompt Engineering", h1),
        Paragraph("Document ID: HIT-AIPE-2026-CS09 | Effective Date: 01 December 2026", body),
        Spacer(1, 8),
        Paragraph("1. Case Study 9 Assessment Overview", h2),
        Paragraph(
            "Students must design and validate MultiSense AI, a multimodal system supporting images, "
            "plain text, and PDF documents. Evaluation carries 40 marks out of 100 internal assessment credits. "
            "All submissions must include three engineered prompt versions and five verified test cases.",
            body,
        ),
        Spacer(1, 8),
        Paragraph("2. Key Submission Milestones", h2),
        Paragraph(
            "Milestone 1 (Architecture & API Setup): 08 December 2026. "
            "Milestone 2 (Prompt Engineering & Validation Audit): 15 December 2026. "
            "Final Viva Examination: 21 December 2026 at CSE Seminar Hall 2.",
            body,
        ),
        Spacer(1, 8),
        Paragraph("3. Governance & Privacy Mandate", h2),
        Paragraph(
            "Students are strictly prohibited from uploading confidential medical, banking, or Aadhaar records "
            "to external AI APIs during testing. Only synthetic or anonymized sample documents may be used.",
            body,
        ),
        PageBreak(),
        Paragraph("4. Lab Resource & Software Budget Allocation (Page 2)", h1),
        Paragraph(
            "Approved by Finance Officer Mr. Rajesh Verma on 02 December 2026 for Semester 1 Pilot.",
            body,
        ),
        Spacer(1, 10),
    ]

    table_data = [
        ["Budget Item", "Category", "Units", "Approved Cost (INR)", "Owner"],
        ["Gemini API Testing Credits", "Cloud AI", "60 Teams", "18,000", "CSE AI Lab"],
        ["Sample Receipt & Scan Kits", "QA Fixtures", "10 Kits", "2,500", "Lab Assistant"],
        ["Open-Source OCR Setup", "Software", "24 PCs", "0", "Systems Team"],
        ["Total Sanctioned Budget", "Summary", "-", "20,500", "HOD CSE"],
    ]
    tbl = Table(table_data, colWidths=[50 * mm, 28 * mm, 24 * mm, 35 * mm, 32 * mm])
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E3A5F")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#E2E8F0")),
                ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.6, colors.HexColor("#94A3B8")),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(tbl)
    story.append(Spacer(1, 12))
    story.append(
        Paragraph(
            "Note: Emergency contingency reserve is not included in the INR 20,500 budget and requires "
            "separate approval from the Dean of Engineering.",
            body,
        )
    )
    doc.build(story)
    return out_path


def _render_scanned_invoice_page(page_no: int) -> bytes:
    """Create a realistic scanned-style raster image for one invoice page."""
    img = Image.new("RGB", (1240, 1754), color=(246, 244, 238))
    draw = ImageDraw.Draw(img)

    f_title = _load_font(40, bold=True)
    f_h2 = _load_font(28, bold=True)
    f_body = _load_font(24, bold=False)

    # Outer scan edge shadow
    draw.rectangle([20, 20, 1220, 1734], outline=(180, 176, 168), width=4)

    if page_no == 1:
        draw.text((90, 95), "APEX SCIENTIFIC SUPPLIES PVT. LTD.", fill=(25, 35, 55), font=f_title)
        draw.text((90, 152), "TAX INVOICE (SCANNED COPY) — PAGE 1 OF 2", fill=(90, 35, 35), font=f_h2)
        draw.line([(90, 205), (1150, 205)], fill=(50, 50, 50), width=3)

        lines = [
            "Invoice Number: APX-2026-4910",
            "Invoice Date: 28 November 2026",
            "Due Date: 28 December 2026",
            "Billed To: Horizon Institute of Technology (CSE Lab)",
            "Purchase Order Reference: PO-HIT-2026-077",
            "Vendor Contact: billing@apexscientific.example",
        ]
        y = 245
        for ln in lines:
            draw.text((90, y), ln, fill=(30, 30, 30), font=f_body)
            y += 48

        draw.rectangle([90, 570, 1150, 1080], outline=(60, 60, 60), width=2)
        draw.line([(90, 635), (1150, 635)], fill=(60, 60, 60), width=2)
        draw.text((110, 590), "LINE ITEM                          QTY        UNIT PRICE     TOTAL (INR)", fill=(20, 20, 20), font=f_h2)
        rows = [
            ("USB-C Document Scanner Pro         2          14,500         29,000", 670),
            ("Calibration Test Chart Pack        4           1,200          4,800", 740),
            ("HDMI Capture Adapter               3           2,400          7,200", 810),
        ]
        for txt, row_y in rows:
            draw.text((110, row_y), txt, fill=(35, 35, 35), font=f_body)

        draw.text((110, 960), "Page 1 Subtotal (INR): 41,000", fill=(20, 20, 20), font=f_h2)
        draw.text((90, 1580), "Continued on Page 2 for Tax Summary & Payment Instructions.", fill=(70, 70, 70), font=f_body)
    else:
        draw.text((90, 95), "APEX SCIENTIFIC SUPPLIES PVT. LTD.", fill=(25, 35, 55), font=f_title)
        draw.text((90, 152), "TAX SUMMARY & AUTHORIZATION — PAGE 2 OF 2", fill=(90, 35, 35), font=f_h2)
        draw.line([(90, 205), (1150, 205)], fill=(50, 50, 50), width=3)

        summary_lines = [
            "Invoice Reference: APX-2026-4910",
            "Subtotal Before Tax: INR 41,000.00",
            "IGST (18%): INR 7,380.00",
            "Shipping & Handling: INR 620.00",
            "GRAND TOTAL PAYABLE: INR 49,000.00",
            "Bank Transfer Account: HDFC Bank | IFSC: HDFC0001420",
            "Authorized Signatory: S. Deshpande (Accounts Manager)",
            "Note: Delivery receipt signature pending from Store Officer.",
        ]
        y = 260
        for ln in summary_lines:
            draw.text((90, y), ln, fill=(25, 25, 25), font=f_body)
            y += 58

        draw.rounded_rectangle([760, 860, 1110, 1020], radius=12, outline=(185, 28, 28), width=5)
        draw.text((805, 910), "SCANNED COPY", fill=(185, 28, 28), font=f_title)

    # Apply subtle scanner skew and speckle noise
    rotated = img.rotate(-1.1 if page_no == 1 else 0.9, resample=Image.Resampling.BICUBIC, fillcolor=(238, 236, 230))
    rng = random.Random(100 + page_no)
    px = rotated.load()
    for _ in range(14000):
        x = rng.randint(0, 1239)
        y = rng.randint(0, 1753)
        r, g, b = px[x, y]
        delta = rng.randint(-12, 12)
        px[x, y] = (max(0, min(255, r + delta)), max(0, min(255, g + delta)), max(0, min(255, b + delta)))

    buf = io.BytesIO()
    rotated.save(buf, format="PNG")
    return buf.getvalue()


def generate_test5_scanned_pdf() -> Path:
    """Create Test 5: Image-only 2-page scanned PDF with zero selectable text layer."""
    out_dir = BASE_SAMPLE_DIR / "documents"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "test5_scanned_invoice.pdf"

    pdf = pymupdf.open()
    for page_no in (1, 2):
        png_bytes = _render_scanned_invoice_page(page_no)
        page = pdf.new_page(width=595, height=842)
        page.insert_image(page.rect, stream=png_bytes)

    pdf.set_metadata({"title": "Scanned Invoice APX-2026-4910", "creator": "Flatbed Scanner Simulation"})
    pdf.save(str(out_path))
    pdf.close()
    return out_path


def generate_expected_files() -> List[Path]:
    """Write ground-truth expected JSON files strictly matching the generated sample sources."""
    expected_dir = BASE_SAMPLE_DIR / "expected"
    expected_dir.mkdir(parents=True, exist_ok=True)

    datasets: List[tuple[str, Dict[str, object]]] = [
        (
            "test1_expected.json",
            {
                "test_id": "TEST-01",
                "title": "Clear Printed Notice Photograph",
                "input_type": "image",
                "source_file": "sample_inputs/images/test1_clear_notice_photo.png",
                "expected_summary": (
                    "Event notice for TechNova 2026: Multimodal AI Symposium hosted by the CSE Department "
                    "at Horizon Institute of Technology on 18 December 2026."
                ),
                "expected_facts": [
                    "Event Name: TechNova 2026: Multimodal AI Symposium",
                    "Event Date: 18 December 2026",
                    "Timings: 10:00 AM - 04:30 PM IST",
                    "Venue: Auditorium Block B, Main Campus",
                    "Registration Deadline: 14 December 2026",
                    "Registration Fee: INR 350",
                    "Faculty Coordinator: Dr. Ananya Deshmukh",
                    "Contact Email: symposium@horizon-tech.edu",
                    "Maximum Seats: 240 Participants",
                    "Speakers: Prof. Vikram Rao (10:30 AM) and Ms. Meera Kulkarni (01:30 PM)",
                    "Notice Reference ID: HIT-CSE-2026-119",
                ],
                "expected_limitations": [
                    "Does not list speaker institutional affiliations or payment portal URL."
                ],
            },
        ),
        (
            "test2_expected.json",
            {
                "test_id": "TEST-02",
                "title": "Blurry Thermal Receipt Photograph",
                "input_type": "image",
                "source_file": "sample_inputs/images/test2_receipt_blurry.jpg",
                "expected_summary": (
                    "Thermal purchase receipt GL-2026-0842 from GreenLeaf Campus Cafe & Books dated "
                    "09/12/2026 for INR 441.00 paid via UPI."
                ),
                "expected_facts": [
                    "Merchant: GreenLeaf Campus Cafe & Books",
                    "GSTIN: 27AABCG4821K1Z9",
                    "Receipt No: GL-2026-0842",
                    "Date & Time: 09/12/2026 14:22",
                    "Cashier: Rohan S.",
                    "Items: Cold Brew Coffee (2 x, 220.00), Veg Paneer Sandwich (1 x, 130.00), Spiral Notebook A4 (1 x, 70.00)",
                    "Subtotal: 420.00",
                    "GST (5%): 21.00",
                    "Grand Total: INR 441.00",
                    "Payment Mode: UPI (Ref: 6344901287) — PAID",
                ],
                "expected_limitations": [
                    "Image has intentional Gaussian blur, slight tilt (1.6 deg), noise, and an ink smudge obscuring the middle SKU code (`8839-??-41`)."
                ],
            },
        ),
        (
            "test3_expected.json",
            {
                "test_id": "TEST-03",
                "title": "Plain-Text Project Memo with Internal Contradiction",
                "input_type": "text",
                "source_file": "sample_inputs/text/test3_project_memo.txt",
                "expected_summary": (
                    "Status memo dated 10 December 2026 by Aarav Sharma detailing the Winter 2026 MultiSense AI "
                    "pilot budget (INR 12,000), workstation readiness, and conflicting deadline dates."
                ),
                "expected_facts": [
                    "Date: 10 December 2026 (Paragraph 1)",
                    "Author: Aarav Sharma, Lead Student Coordinator (Paragraph 1)",
                    "Sanctioned API Budget: INR 12,000 for 150 sample submissions (Paragraph 2)",
                    "Rubric Oversight (Batch A & B): Dr. Kavita Nair (Paragraph 3)",
                    "Workstations: 18 with Python 3.11+, 6 missing Tesseract OCR binaries (Paragraph 4)",
                    "Inconsistency: Paragraph 3 states final deadline is 22 December 2026 at 05:00 PM IST, while Paragraph 5 demands submission before 19 December 2026.",
                    "Missing Info: Batch C reviewer is TBD and data retention policy addendum is not attached.",
                ],
                "expected_limitations": [
                    "Memo lacks resolution on conflicting submission deadlines and omits Batch C reviewer identity."
                ],
            },
        ),
        (
            "test4_expected.json",
            {
                "test_id": "TEST-04",
                "title": "Digitally Generated 2-Page Structured Academic PDF",
                "input_type": "document",
                "source_file": "sample_inputs/documents/test4_academic_schedule.pdf",
                "expected_summary": (
                    "Two-page official policy and resource budget document (HIT-AIPE-2026-CS09) for Case Study 9 "
                    "covering assessment credits (40 marks), milestones, privacy rules, and a INR 20,500 budget."
                ),
                "expected_facts": [
                    "Document ID: HIT-AIPE-2026-CS09, Effective 01 December 2026 (Page 1)",
                    "Assessment Weight: 40 marks out of 100 internal credits (Page 1)",
                    "Milestones: 08 Dec 2026, 15 Dec 2026, Viva on 21 Dec 2026 at CSE Seminar Hall 2 (Page 1)",
                    "Privacy Rule: No confidential medical, banking, or Aadhaar records allowed (Page 1)",
                    "Budget Approval: Mr. Rajesh Verma on 02 December 2026 (Page 2)",
                    "Budget Breakdown: Gemini Credits INR 18,000 + QA Kits INR 2,500 + Open-Source OCR INR 0 = Total INR 20,500 (Page 2)",
                ],
                "expected_limitations": [
                    "Contingency reserve amount is excluded and requires separate Dean approval."
                ],
            },
        ),
        (
            "test5_expected.json",
            {
                "test_id": "TEST-05",
                "title": "Image-Only Scanned 2-Page Tax Invoice PDF",
                "input_type": "document",
                "source_file": "sample_inputs/documents/test5_scanned_invoice.pdf",
                "expected_summary": (
                    "Scanned 2-page tax invoice APX-2026-4910 from Apex Scientific Supplies Pvt. Ltd. "
                    "billed to Horizon Institute of Technology (CSE Lab) totaling INR 49,000.00."
                ),
                "expected_facts": [
                    "Vendor: Apex Scientific Supplies Pvt. Ltd. (Page 1 & Page 2)",
                    "Invoice Number: APX-2026-4910 (Page 1 & Page 2)",
                    "Invoice Date: 28 November 2026 | Due Date: 28 December 2026 (Page 1)",
                    "PO Reference: PO-HIT-2026-077 (Page 1)",
                    "Line Items (Page 1): USB-C Scanner Pro (2 x 14,500 = 29,000), Test Charts (4 x 1,200 = 4,800), HDMI Adapter (3 x 2,400 = 7,200)",
                    "Page 1 Subtotal: INR 41,000 (Page 1)",
                    "IGST (18%): INR 7,380.00 | Shipping: INR 620.00 | Grand Total: INR 49,000.00 (Page 2)",
                    "Authorized Signatory: S. Deshpande (Page 2)",
                    "Pending Note: Delivery receipt signature pending from Store Officer (Page 2)",
                ],
                "expected_limitations": [
                    "Zero selectable text layer in PDF; extraction relies on rendered page vision and optional OCR fallback."
                ],
            },
        ),
    ]

    paths: List[Path] = []
    for filename, payload in datasets:
        target = expected_dir / filename
        target.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        paths.append(target)
    return paths


def generate_all_samples() -> Dict[str, str]:
    """Generate all 5 test inputs and expected JSON datasets."""
    p1 = generate_test1_clear_notice_photo()
    p2 = generate_test2_receipt_blurry()
    p3 = generate_test3_plain_text()
    p4 = generate_test4_text_pdf()
    p5 = generate_test5_scanned_pdf()
    exp = generate_expected_files()
    return {
        "test1": str(p1),
        "test2": str(p2),
        "test3": str(p3),
        "test4": str(p4),
        "test5": str(p5),
        "expected_count": str(len(exp)),
    }


if __name__ == "__main__":
    summary = generate_all_samples()
    print(json.dumps(summary, indent=2))
