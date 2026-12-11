# Academic Case Study Report — Case Study 9

**Project Title:** MultiSense AI — Multimodal Image, Text & Document Understanding System  
**Course:** AI Tools & Prompt Engineering (B.Tech CSE, 2026–2030)  
**Case Study:** Case Study 9 — AI-Based Image, Text & Document Understanding System  

---

## 1. Abstract

Multimodal foundation models allow a single software system to interpret photographs, unstructured text, and multi-page documents. However, academic and enterprise users face persistent reliability challenges: inconsistent output schemas, silent hallucinations on blurry or scanned inputs, missing source citations, and unverified confidence scores. **MultiSense AI** addresses these gaps through a modular Python and Streamlit system built on the Google GenAI SDK (`google-genai`), PyMuPDF, Pillow, optional Tesseract OCR, Pydantic v2, SQLite, OpenPyXL, and ReportLab. The system normalises image, text, and PDF inputs into a unified JSON structure, enables live comparison across three engineered prompt versions, enforces human-in-the-loop validation rather than automated self-scoring, and exports consolidated multi-sheet Excel workbooks and PDF reports.

---

## 2. Introduction

Modern knowledge workflows rarely exist in a single file format. A university department or engineering team receives campus notices as photographs, transaction records as thermal receipt images or scanned PDFs, project status memos as plain text, and official policy schedules as multi-page PDF documents. Traditional pipelines either build three disconnected scripts or pass raw prompts to a language model and display unformatted prose. MultiSense AI unifies ingestion, quality diagnostics, prompt engineering, schema enforcement, auditability, and export automation into one cohesive academic and practical platform.

---

## 3. Problem Definition

1. **Format Fragmentation:** Images (`PNG`, `JPG`, `JPEG`, `WEBP`), text (`TXT` / pasted notes), and PDFs (digital text layers vs. raster scans) require distinct preprocessing before AI inference.
2. **Unstructured & Unreliable Outputs:** Free-form AI prose cannot reliably populate spreadsheets, databases, or downstream validation tables without strict JSON schemas and malformed-JSON recovery.
3. **Hallucinations & Unverified Claims:** Models may guess obscured digits on receipts or omit contradictions across paragraphs unless explicitly constrained to mark unknowns as `null`/`unknown` and separate directly observed facts from inferred interpretations.
4. **Lack of Ground-Truth Verification:** Treating successful API generation as "100% accuracy" hides extraction failures. True evaluation requires manual comparison against source fixtures.

---

## 4. Objectives

- Build a working end-to-end multimodal application in Python 3.11+ and Streamlit (no hardcoded or simulated AI output).
- Support unified analysis across **Images**, **Text**, and **PDF Documents** (including scanned image-only PDFs).
- Enforce a consistent Pydantic-validated structured schema with `source_reference`, `explicit_facts`, `ai_interpretations`, `potential_inconsistencies`, `missing_information`, `uncertainties`, and qualitative `confidence`.
- Implement and compare **three prompt versions** (Basic, Context-Aware Improved, Advanced Evidence-Grounded) on identical inputs.
- Provide **five original benchmark test cases** with expected ground-truth datasets and a manual verification workflow.
- Persist history locally in SQLite and generate working **JSON**, **CSV**, 5-sheet **Excel XLSX**, and **PDF** exports.

---

## 5. Proposed Methodology

MultiSense AI implements a seven-stage processing pipeline (`modules/gemini_client.py` + modality preprocessors):

1. **Input Validation & Security Gate:** Checks extension, non-empty payload, file-size limits (`20 MB` binaries, `5 MB` text), and PDF encryption status.
2. **Modality-Specific Preprocessing:**
   - **Image (`image_processor.py`):** Decodes via Pillow, normalises EXIF orientation, computes finite-difference gradient sharpness, brightness, and contrast diagnostics, flags low-resolution or blurry captures, and invokes optional local Tesseract OCR (`ocr_processor.py`).
   - **Text (`text_processor.py`):** Decodes UTF-8/CP1252/Latin-1 safely and tags paragraphs `[Paragraph 1]`, `[Paragraph 2]`, etc. for citation grounding.
   - **Document (`document_processor.py`):** Extracts metadata and `[Page N]` text via `pymupdf`; flags pages with `< 40` selectable characters and renders them at `150 DPI` to PNG (plus optional Tesseract OCR) for Gemini Vision analysis.
3. **Prompt Construction (`prompt_manager.py`):** Injects diagnostics, analysis mode, OCR hints, and optional user instructions into `v1_basic`, `v2_improved`, or `v3_advanced`.
4. **Structured Gemini API Call (`gemini_client.py`):** Calls the configurable model (`GEMINI_MODEL`, default `gemini-3.8-flash`) with `GenerateContentConfig(response_mime_type="application/json", response_schema=GeminiAnalysisPayload, temperature=0.1)`, exponential backoff on transient `429`/`503` errors, explicit timeouts, and sanitized error messages.
5. **JSON Recovery & Schema Validation (`output_validator.py`):** Recovers fenced or trailing-comma JSON, validates with Pydantic, forces initial `verification_status="unverified"`, and refuses to fabricate placeholder content on failure.
6. **Local Persistence (`history_manager.py` & `database.py`):** Stores structured JSON results, human validation audits, and prompt comparisons in SQLite while keeping uploaded binary files ephemeral in memory.
7. **Manual Validation & Multi-Format Export (`validation.py` & `export_manager.py`):** Enables item-by-item human review and produces JSON, CSV, 5-sheet OpenPyXL workbooks, and ReportLab PDF reports.

---

## 6. Implementation Summary

- **Frontend (`app.py`, `utils/ui_theme.py`, `utils/dashboard_view.py`, `utils/prompt_lab_view.py`, `utils/results_view.py`):** Responsive Streamlit interface with unified Light/Dark semantic color tokens, theme-aware HTML data tables, cinematic animated hero dashboard with floating capability cards, interactive horizontal carousel (Previous/Next, pagination dots, swipe, keyboard arrows), smooth transitions respecting `prefers-reduced-motion`, and seven navigation sections.
- **Interactive Prompt Engineering Engine (`modules/prompt_optimizer.py`):** Performs input-grounded Gemini audits (`analyze_input_and_prompt`), generates 4 context-aware suggestions per chosen technique in Manual Mode (9 techniques including user-defined Custom techniques, with a strict non-destructive Cancel workflow) and 28 suggestions (7 × 4) in Quick Mode, merges selected suggestions intelligently, and compares Original, Improved, and Custom prompt executions side by side.
- **Configuration (`config/settings.py`, `.env.example`, `.gitignore`):** Uses `python-dotenv` with zero hardcoded keys, masked display (`••••XXXX`), and regex sanitization in error handlers.
- **Exports (`modules/export_manager.py`):** Builds styled 5-sheet Excel workbooks (`Analysis Summary`, `Extracted Information`, `Entities & Keywords`, `Observations & Insights`, `Validation Results`) and formatted ReportLab PDFs directly from SQLite records.

---

## 7. Three Prompt Versions

All three modalities (`image`, `text`, `document`) implement three structured prompt versions (`prompts/*.py`), each specifying **Role & Context**, **Task Definition**, **Extraction Requirements**, **Constraints**, **Uncertainty Handling**, and **Output Format**:

1. **Version 1 – Basic Prompt (`v1_basic`):** Minimal task description requesting a summary and schema-matched extraction. Useful as a baseline, but provides weaker provenance and limited anti-hallucination constraints.
2. **Version 2 – Improved Context-Aware (`v2_improved`):** Incorporates user context, local image/PDF/text diagnostics, OCR hints, non-fabrication rules, and explicit source referencing (`Page N`, `Paragraph N`, or image region).
3. **Version 3 – Advanced Evidence-Grounded (`v3_advanced`):** Decomposes reasoning into four explicit stages (Classification & Quality Audit -> Evidence-Grounded Extraction -> Consistency & Gap Verification -> Fact vs. Interpretation Separation), forbids guessing obscured characters, flags internal contradictions, and enforces conservative qualitative confidence when input quality is degraded.

| Criterion (Theoretical Design) | Version 1 (Basic) | Version 2 (Improved) | Version 3 (Advanced) |
|---|---|---|---|
| **Specificity** | Low | Medium-High | Very High (4-stage pipeline) |
| **Output Consistency** | Moderate | High | Very High |
| **Hallucination Control** | Minimal | Strong | Strict (non-fabrication + null safety) |
| **Fact vs. Inference Split** | Implicit | Partial | Explicit (`explicit_facts` vs. `ai_interpretations`) |

---

## 8. Five Test Cases & Ground-Truth Fixtures

Five original fixtures were generated deterministically via `sample_inputs/generate_samples.py`, with expected datasets derived strictly from each source (`sample_inputs/expected/`):

| Test ID | Input Type | Sample Source | Purpose & Challenge Tested |
|---|---|---|---|
| **TEST-01** | Image (`.png`) | `sample_inputs/images/test1_clear_notice_photo.png` | Clear high-res printed campus notice (`TechNova 2026`); baseline text, dates, fee, speakers, email. |
| **TEST-02** | Image (`.jpg`) | `sample_inputs/images/test2_receipt_blurry.jpg` | Blurry (`sharpness=46.0`), rotated thermal receipt (`GreenLeaf Cafe`, `INR 441.00`) with smudged SKU line (`8839-??-41`). |
| **TEST-03** | Text (`.txt`) | `sample_inputs/text/test3_project_memo.txt` | 5-paragraph memo containing a deliberate contradiction (`22 Dec 2026` in Para 3 vs. `19 Dec 2026` in Para 5) and unassigned reviewer (`TBD`). |
| **TEST-04** | Document (`.pdf`) | `sample_inputs/documents/test4_academic_schedule.pdf` | 2-page digitally generated policy & budget PDF (`HIT-AIPE-2026-CS09`, `INR 20,500` table on Page 2). |
| **TEST-05** | Document (`.pdf`) | `sample_inputs/documents/test5_scanned_invoice.pdf` | 2-page scanned-style raster invoice (`APX-2026-4910`, `INR 49,000.00`) with **zero selectable text layer**, forcing image rendering & vision/OCR fallback. |

### Test Results Table

*Note on Academic Integrity:* Automated preprocessing, PDF scan detection, JSON schema validation, SQLite history, and exports were verified via `pytest`. Live Gemini API extraction metrics must be recorded only after executing each test case with a valid `GEMINI_API_KEY` and completing human verification in **Validation & Testing**.

| Test ID | Input Type | Expected Information | AI Extracted Information (Verified Locally / Live Status) | Errors / Processor Flags | Validation Status |
|---|---|---|---|---|---|
| **TEST-01** | `image` | TechNova 2026, 18 Dec 2026, INR 350, Auditorium Block B, Dr. Ananya Deshmukh | Preprocessor verified (`1280x920`, sharpness `1480.6`, 0 quality warnings). Live Gemini run ready in app. | None in preprocessing | Pending live API execution & human review |
| **TEST-02** | `image` | GreenLeaf Cafe receipt `GL-2026-0842`, `09/12/2026`, `INR 441.00`, smudged SKU | Preprocessor automatically flagged blur (`sharpness=46.0`). Live Gemini run ready in app. | Expected blur/smudge uncertainty | Pending live API execution & human review |
| **TEST-03** | `text` | INR 12,000 budget, 150 submissions, 22 Dec vs 19 Dec contradiction, Batch C TBD | Text processor segmented 5 `[Paragraph N]` blocks (`test3_project_memo.txt`). Live Gemini run ready in app. | Timeline contradiction intentionally embedded | Pending live API execution & human review |
| **TEST-04** | `document` | Policy `HIT-AIPE-2026-CS09`, 40 marks, Page 2 budget table `INR 20,500` | PyMuPDF extracted full text across 2 pages (`extraction_status=complete`). Live Gemini run ready in app. | None in native PDF extraction | Pending live API execution & human review |
| **TEST-05** | `document` | Scanned Invoice `APX-2026-4910`, Page 1 subtotal `41,000`, Page 2 total `49,000` | PyMuPDF detected scanned pages `[1, 2]` (`partial_ocr_or_vision`), rendered 2 PNG pages. Live Gemini run ready in app. | Local Tesseract binary absent; Gemini Vision fallback active | Pending live API execution & human review |

---

## 9. Output Validation

- **Syntactic & Structural Validation:** `output_validator.py` recovers JSON embedded in prose or markdown fences and validates against `GeminiAnalysisPayload`. Malformed or empty outputs raise `OutputValidationError` rather than fabricating data.
- **Human-in-the-Loop Scoring:** Every AI-extracted item enters the database with `verification_status="unverified"`. In **Validation & Testing**, the reviewer marks each item as `correct`, `incorrect`, or `uncertain` against the original source and logs missing/unsupported findings. Accuracy is computed **only** across human-reviewed items (`correct / reviewed * 100`).

---

## 10. Results and Discussion

Running `pytest -v` verified `26` automated test cases covering:
- Clear vs. blurry image quality detection (`sharpness_score = 1480.6` vs. `46.0`), corrupt/empty image rejection, and non-crashing OCR fallback status.
- Plain-text paragraph segmentation and `cp1252`/`utf-8` decoding.
- Digital multi-page PDF text extraction (`test4_academic_schedule.pdf`), scanned-page detection and PNG rendering (`test5_scanned_invoice.pdf`), and encrypted PDF rejection.
- JSON fence/trailing-comma recovery, non-fabrication on malformed responses, SQLite upsert integrity preserving foreign-key validation links, and multi-format export verification (JSON, CSV, 5-sheet OpenPyXL `.xlsx`, and ReportLab `.pdf`).
- Advanced Prompt Optimization workflows: input-grounded audits, 9-technique Manual Mode (including Custom Prompting Technique), 7 × 4 = 28 Quick Mode suggestions, non-duplicate prompt merging, line-diff calculation, and execution comparison.
- Headless Streamlit `AppTest` verification confirming all seven pages, Light/Dark CSS tokens, responsive/reduced-motion CSS, carousel navigation buttons/dots, and the strict Manual Cancel behavior.

Live Gemini API verification (`gemini-3.5-flash-lite`) additionally executed real multimodal analysis on `test1_clear_notice_photo.png`, `test3_project_memo.txt`, and `test5_scanned_invoice.pdf`, plus live Prompt Engineering Lab runs across JPG (`test2_receipt_blurry.jpg` manual + custom technique), PDF (`test4_academic_schedule.pdf` 28 Quick Mode suggestions + selective merge), and Text (`test3_project_memo.txt` Original vs. Improved execution showing improved prompt surfaced the embedded Paragraph 3 vs. Paragraph 5 date contradiction).

---

## 11. Limitations

1. **OCR Dependency:** Local Tesseract OCR requires an OS-level `tesseract` installation; otherwise, scanned pages and images depend entirely on Gemini Vision.
2. **Degraded Captures & Handwriting:** Heavy blur, low lighting, ink smudges, and cursive handwriting still cause missed or uncertain extractions.
3. **Complex Tables & Diagrams:** Multi-column PDFs or nested tables may lose visual alignment in raw text extraction unless rendered as page images.
4. **Page Render Cap:** Rendering is capped at 12 pages per PDF request (`MAX_PDF_PAGES_FOR_IMAGES`) to avoid excessive payload size and latency.
5. **Non-Probabilistic Confidence:** Qualitative confidence tags (`high`, `medium`, `low`) must never be interpreted as calibrated statistical probabilities.

---

## 12. Privacy and Ethical Considerations

- **Third-Party Cloud Processing:** Content submitted to MultiSense AI is transmitted to Google's Gemini API and subject to Google's API terms and retention rules. Users must not upload confidential personal, healthcare, banking, or government ID records without authorization.
- **Credential Hygiene:** API keys are stored solely in `.env` (excluded from Git) or ephemeral session memory, masked in UI (`••••XXXX`), and scrubbed from error strings.
- **Ephemeral Uploads:** Uploaded files are validated in memory without permanent binary retention (`RETAIN_UPLOADED_FILES=false`). SQLite history can be erased completely from **Results & History**.

---

## 13. Conclusion

MultiSense AI satisfies all functional, architectural, and academic requirements for **Case Study 9**. It demonstrates how modular preprocessing, structured Pydantic schemas, progressive prompt engineering, resilient Gemini API integration, honest human-verified validation, and automated reporting work together to make multimodal AI systems reliable, inspectable, and transparent about their limitations.
