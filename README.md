# MultiSense AI — Multimodal Information Understanding System

**Academic Context:** B.Tech Computer Science & Engineering (2026–2030) | *AI Tools & Prompt Engineering* — Case Study 9

MultiSense AI is a modular, production-structured Python and Streamlit application that processes **images**, **plain text / `.txt` files**, and **PDF documents (both digital and scanned)** through a unified multimodal analysis pipeline powered by the official **Google GenAI Python SDK (`google-genai`)** and Gemini models.

---

## 1. Project Overview

Real-world workflows routinely mix unstructured text memos, photographs of notices or receipts, digitally authored PDFs, and flatbed-scanned invoices. MultiSense AI standardises ingestion across all three modalities into a single Pydantic-validated JSON schema, supports three engineered prompt versions for side-by-side experimentation, stores local analysis records in SQLite, provides a human-in-the-loop validation workbench, and exports real findings to JSON, CSV, multi-sheet Excel (`.xlsx`), and PDF reports.

---

## 2. Problem Statement

Conventional single-modality scripts fail when users need consistent structured outputs from heterogeneous sources:
- Plain text lacks automatic schema enforcement or citation provenance.
- Photographs and thermal receipts suffer from blur, tilt, low resolution, and OCR noise.
- Scanned PDFs contain zero selectable text, causing standard PDF parsers to return empty output.
- Raw LLM outputs often mix observed facts with inferred assumptions, fail silently on malformed JSON, or present qualitative confidence as calibrated probability.

---

## 3. Objectives

1. Accept **Images** (`PNG`, `JPG`, `JPEG`, `WEBP`), **Text** (manual entry & `.TXT`), and **Documents** (`PDF`, digital and scanned) in one clean Streamlit interface.
2. Process every modality through a unified reusable backend pipeline returning a consistent **Pydantic-validated structured output**.
3. Engineer and compare **three progressive prompt versions** (Basic, Context-Aware Improved, Advanced Evidence-Grounded) across modalities.
4. Provide **human-in-the-loop validation** across five original Case Study 9 test cases without auto-marking unverified AI output as accurate.
5. Maintain local **SQLite** analysis history and generate real **JSON**, **CSV**, 5-sheet **Excel XLSX**, and **PDF** exports.
6. Communicate privacy, API key security, OCR limits, and multimodal AI limitations transparently.

---

## 4. Technology Stack

| Layer | Technology | Role |
|---|---|---|
| Language | Python 3.11+ | Core runtime |
| Frontend UI | Streamlit (`>=1.40`) | Responsive Dark/Light SaaS dashboard |
| AI Inference | Google GenAI SDK (`google-genai >= 3.0`) | Structured multimodal Gemini requests |
| PDF Engine | PyMuPDF (`pymupdf >= 2.0`) | Page metadata, text extraction, scanned-page rasterization |
| Image Processing | Pillow (`pillow >= 10.0, < 13.0`) + NumPy | Validation, EXIF orientation, sharpness/exposure diagnostics |
| OCR Fallback | `pytesseract` (+ optional Tesseract binary) | Optional local OCR hint; automatic Gemini Vision fallback if absent |
| Schema & Validation | Pydantic v2 (`>= 2.10`) | Strict JSON schema definition & recovery validation |
| Data & Exports | Pandas, OpenPyXL, ReportLab | CSV, 5-sheet styled XLSX, and formatted PDF reports |
| Persistence | SQLite (`sqlite3`) | Local history, manual validations, prompt comparisons |
| Configuration | `python-dotenv` | `.env` API key & model management |
| Testing | `pytest` + `streamlit.testing.v1.AppTest` | Automated processor, export, validation, and UI verification |

---

## 5. System Architecture

```text
ai pdf text and image summariser/
├── app.py                        # Multi-page Streamlit application
├── requirements.txt              # Compatible Python dependencies
├── pytest.ini                    # Pytest path configuration
├── .env.example                  # Non-secret environment template
├── .gitignore                    # Excludes .env, SQLite DBs, and generated exports
├── .streamlit/config.toml        # Streamlit defaults
├── config/
│   ├── __init__.py
│   └── settings.py               # Dotenv loader, model options, key masking & error redaction
├── prompts/
│   ├── __init__.py
│   ├── image_prompts.py          # V1 Basic, V2 Improved, V3 Advanced image prompts
│   ├── text_prompts.py           # V1 Basic, V2 Improved, V3 Advanced text prompts
│   └── document_prompts.py       # V1 Basic, V2 Improved, V3 Advanced PDF prompts
├── modules/
│   ├── __init__.py
│   ├── schemas.py                # Pydantic common structured schema & validation models
│   ├── ocr_processor.py          # Safe optional Tesseract OCR detector & runner
│   ├── image_processor.py        # Pillow validation + sharpness/brightness/contrast checks
│   ├── text_processor.py         # Encoding detection + [Paragraph N] tagging
│   ├── document_processor.py     # PyMuPDF text/metadata + scanned page PNG rendering
│   ├── prompt_manager.py         # Safe prompt assembly & theoretical comparison matrix
│   ├── output_validator.py       # Markdown/comma JSON recovery + manual scoring rules
│   ├── gemini_client.py          # google-genai client, retries, timeouts, error classification
│   ├── history_manager.py        # SQLite CRUD, real dashboard stats, cleanup
│   ├── export_manager.py         # JSON, CSV, 5-sheet XLSX, and ReportLab PDF generators
│   └── validation.py             # Case Study 9 benchmark test runner & summary table
├── database/
│   ├── __init__.py
│   └── database.py               # SQLite schema & parameterized connection manager
├── utils/
│   ├── __init__.py
│   ├── ui_theme.py               # Unified Dark/Light color tokens, styled tables & transitions
│   ├── landing_view.py           # Full-viewport cinematic landing page, 3D glass panels & showcase
│   ├── dashboard_view.py         # Workspace telemetry & interactive capability carousel
│   ├── prompt_lab_view.py        # Interactive Prompt Engineering Lab (Manual, Quick 28, Diff, Run)
│   └── results_view.py           # Reusable Results Dashboard component
├── assets/                       # Original architectural hero & modality showcase images
├── modules/
│   ├── ...
│   ├── prompt_optimizer.py       # Gemini-powered prompt audit, 9/28 suggestions, merge & comparison
├── sample_inputs/
│   ├── generate_samples.py       # Deterministic test fixture generator
│   ├── images/                   # test1_clear_notice_photo.png, test2_receipt_blurry.jpg
│   ├── text/                     # test3_project_memo.txt
│   ├── documents/                # test4_academic_schedule.pdf, test5_scanned_invoice.pdf
│   └── expected/                 # Ground-truth JSON expectations for all 5 tests
├── tests/                        # Automated pytest suite
├── exports/                      # Optional saved export artifacts
└── reports/
    └── CASE_STUDY_9_REPORT.md    # Academic Case Study 9 submission report
```

---

## 6. Workflow

1. **Upload / Input:** User provides an image, text/TXT, or PDF via the Streamlit interface.
2. **Pre-Validation & Diagnostics:**
   - Images: file size/format check, Pillow decode, blur/brightness/contrast metrics, optional Tesseract OCR.
   - Text: encoding fallback (`utf-8`, `cp1252`, `latin-1`), paragraph segmentation (`[Paragraph N]`).
   - PDFs: PyMuPDF encryption check, page-by-page `[Page N]` extraction, scanned-page detection (`< 40` chars with raster/empty page), PNG rendering (`150 DPI`) + optional Tesseract OCR.
3. **Prompt Selection:** Prompt Manager builds `v1_basic`, `v2_improved`, or `v3_advanced` including diagnostics and optional user instructions.
4. **Gemini Inference:** `gemini_client.py` calls the configured model (`GEMINI_MODEL`, default `gemini-3.8-flash`) with `response_mime_type="application/json"` and `response_schema=GeminiAnalysisPayload`, retrying transient `429`/`503` failures and sanitizing any errors.
5. **JSON Recovery & Schema Validation:** `output_validator.py` strips markdown fences/trailing commas if needed, validates against Pydantic, and guarantees `verification_status="unverified"` on fresh AI outputs.
6. **Persistence & Display:** `HistoryManager` saves the `AnalysisResult` to SQLite (`database/multisense.db`) without storing uploaded binary files permanently, and displays organized cards + raw JSON download.
7. **Human Validation & Export:** Reviewers audit extracted items in **Validation & Testing** and export verified outputs via **Export Center**.

---

## 7. Prompt Engineering Approach

Every prompt incorporates six structural sections: **Role & Context**, **Task Definition**, **Extraction Requirements**, **Constraints**, **Uncertainty Handling**, and **Output Format**.

| Version | Specificity | Output Consistency | Hallucination Control | Source Grounding |
|---|---|---|---|---|
| **Version 1 – Basic** | Low — general description/extraction | Moderate — schema only | Minimal | Optional |
| **Version 2 – Improved** | Medium-High — mode, diagnostics & OCR hints | High — per-field guidelines | Strong — prohibits guessing illegible items | Required (`Page N` / `Paragraph N` / region) |
| **Version 3 – Advanced** | Very High — 4-stage decomposed audit | Very High — strict null-safety & fact/inference split | Strict — contradiction audit & conservative quality weighting | Strict provenance + explicit `explicit_facts` vs. `ai_interpretations` |

Users can inspect all templates and run the **same input** across all three versions live inside **Prompt Laboratory**.

### Interactive Prompt Engineering Optimisation Workflow
Inside **Prompt Laboratory**, MultiSense AI also implements an end-to-end AI-assisted optimisation loop:
1. **Upload Information & Inspect Prompt:** Upload or select an image, text/TXT, or PDF alongside an editable starter/custom prompt.
2. **Analyse Input & Suggest Improvements:** Gemini audits the *actual uploaded input* and current prompt, uncovering missing context, unclear instructions, extraction gaps, and formatting issues before unlocking optimisation modes.
3. **Manual Suggestion Mode (9 Techniques + Custom):** Choose from *Zero-Shot, Few-Shot, Contextual, Role-Based, Structured Output, Constraint-Based, Step-by-Step Task Decomposition, Evidence-Grounded*, or enter your own **Custom Prompting Technique**. Gemini generates 4 input-grounded suggestions per selected technique, with checkboxes, bulk selection, custom instructions, and a strict **Cancel** control that clears selections without deleting the input or original prompt.
4. **Quick Mode – AI Prompt Optimisation (28 Suggestions):** Automatically generates 4 input-grounded improvements across all 7 core prompting techniques (**28 total**) organised into tabs/expanders with selection counters and intelligent non-duplicate merging via **Apply Selected Improvements**.
5. **Version Comparison & Execution:** Inspect line-level diffs across **Original**, **Improved**, and **Custom** prompts, edit freely, run versions against the same input, and compare extracted summaries/fields side by side.

---

## 8. Installation Instructions (Windows & macOS)

### Prerequisites
- Python **3.11 or newer**
- (Optional) **Tesseract OCR** system binary for local OCR fallback:
  - **macOS (Homebrew):** `brew install tesseract`
  - **Windows:** Install from [UB-Mannheim Tesseract](https://github.com/UB-Mannheim/tesseract/wiki) and set `TESSERACT_CMD` in `.env` if not on `PATH`.
  - *Note:* If Tesseract is not installed, MultiSense AI detects its absence gracefully and uses Gemini's native multimodal vision OCR automatically.

### Setup Steps
```bash
# 1. Navigate to the project folder
cd "/Users/glitchypixelbyte/Desktop/ai pdf text and image summariser"

# 2. (Recommended) Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate        # macOS / Linux
# .venv\Scripts\activate         # Windows PowerShell / CMD

# 3. Install dependencies
pip install -r requirements.txt
```

---

## 9. API Configuration

1. Obtain a Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey).
2. Create `.env` from the template:
   ```bash
   cp .env.example .env
   ```
3. Edit `.env` and populate your key and preferred model:
   ```env
   GEMINI_API_KEY=your_actual_api_key_here
   GEMINI_MODEL=gemini-3.5-flash-lite
   ```
4. **Security Rules:**
   - `.env` is ignored by `.gitignore` and must never be committed.
   - Keys are never printed in UI logs or exception tracebacks (`sanitize_error_message()` redacts secrets).
   - For quick classroom demos, you may also paste a **Session API Key** in the Streamlit sidebar (held only in temporary browser session memory).

---

## 10. How to Run the Application

```bash
streamlit run app.py
```

Open the local URL shown in the terminal (typically `http://localhost:8501`).

---

## 11. Testing Procedure

### Automated Unit & UI Smoke Tests
Run the automated `pytest` suite (verifies image diagnostics, text segmentation, digital & scanned PDF extraction, encrypted PDF rejection, JSON recovery, SQLite persistence, manual validation rules, JSON/CSV/5-sheet XLSX/PDF exports, mocked Gemini error classification, and Streamlit page rendering):

```bash
pytest -v
```

### Live Benchmark Validation (Case Study 9)
With a valid `GEMINI_API_KEY` set in `.env` (or sidebar):
1. Open **Validation & Testing** in the Streamlit app.
2. Execute `TEST-01` through `TEST-05` (`sample_inputs/`).
3. Compare extracted values against the displayed original source and ground-truth expectations (`sample_inputs/expected/`).
4. Mark each extracted item (`correct`, `incorrect`, `uncertain`) and save the manual audit to compute human-verified item accuracy.

---

## 12. Results and Validation

- **Automated Verification (`pytest -v`):** All `26` automated tests in `tests/` pass, covering file processors, scanned-PDF detection, blurry-image diagnostics, JSON recovery, SQLite CRUD, 5-sheet OpenPyXL/ReportLab exports, prompt optimization logic (audit, 9 manual techniques + custom technique, 28 Quick Mode suggestions, non-duplicate merge, execution comparison), Dark/Light token CSS, carousel navigation, Cancel state reset, and headless Streamlit `AppTest` across all 7 pages.
- **Live Gemini API Verification (`gemini-3.5-flash-lite`):** Executed live multimodal inference and Prompt Engineering Lab optimization across `test1_clear_notice_photo.png`, `test2_receipt_blurry.jpg` (JPG audit + Manual + Custom `Arithmetic Cross-Verification`), `test3_project_memo.txt` (Original vs. Improved execution comparison surfacing the Paragraph 3 vs. Paragraph 5 contradiction), `test4_academic_schedule.pdf` (PDF audit + Quick Mode 28 suggestions + selective merge), and `test5_scanned_invoice.pdf` (`partial_ocr_or_vision`). Formal human-verified accuracy percentages in **Validation & Testing** update only after manual reviewer grading.

---

## 13. Limitations

- **Qualitative Confidence:** Confidence levels (`high`, `medium`, `low`, `unknown`) are qualitative model self-assessments, not calibrated statistical probabilities.
- **OCR Availability & Degradation:** Local `pytesseract` requires the OS `tesseract` binary; without it, OCR falls back to Gemini Vision. Heavy motion blur, ink smudges, or cursive handwriting still reduce accuracy.
- **Complex Tables & Multi-Column Layouts:** Dense merged-cell tables or complex charts may produce misaligned associations and require human verification.
- **PDF Render Cap:** Very long scanned PDFs are capped at `MAX_PDF_PAGES_FOR_IMAGES` (default `12`) rendered page images per request to stay within payload limits; later pages rely on native PyMuPDF text.

---

## 14. Privacy Considerations

- Uploaded images, text, and extracted PDF text/page images are transmitted to Google's Gemini API over HTTPS and processed according to Google's API terms and data policies.
- MultiSense AI does **not** claim zero-retention or private local-only LLM inference.
- Uploaded files are processed in memory (`RETAIN_UPLOADED_FILES=false`) and not archived permanently on disk; only structured JSON results and human audits reside in local SQLite (`database/multisense.db`), which can be cleared anytime from **Results & History**.
- Never upload confidential personal, medical, financial, or proprietary records without authorization.

---

## 15. Future Improvements

- Chunked map-reduce pipeline for 50+ page PDFs exceeding single-prompt visual limits.
- Optional batch folder watcher CLI for automated bulk processing.
- Local open-weights vision-language model adapter (e.g., Ollama / vLLM) for fully offline sensitive-document processing.
- Token usage and cost estimator alongside latency metrics.

---

## 16. Cloud Deployment (GitHub + Vercel Container)

- **Secret Hygiene:** `.env` is intentionally listed in `.gitignore`, `.dockerignore`, and `.env.example` keeps `GEMINI_API_KEY=` blank so real credentials are never exposed in public GitHub commits or container layers.
- **Vercel Hosting:** Configured via [`vercel.json`](vercel.json) (`"framework": "container"`) and [`Dockerfile`](Dockerfile) (Python 3.12 + Tesseract OCR, listening on `${PORT:-80}`).
- **Environment Variables on Vercel:** Set `GEMINI_API_KEY` (Encrypted/Sensitive), `GEMINI_MODEL`, `DATABASE_PATH=/tmp/multisense.db`, and `EXPORTS_DIR=/tmp/multisense_exports` in Vercel Project Settings (plus optional session-only key override in the sidebar).
- **Stateless Multi-Instance Resilience:** File uploads, image previews, and file exports run via WebSocket-backed components (`utils/cloud_io.py`), inline base64 data URIs, and client-side Blob downloads so multi-instance container routing never hits `/_stcore/upload_file` 400 or `/media` 404 errors.
- **Cloud Storage Note:** In ephemeral container environments without an external database, SQLite under `/tmp/multisense.db` resets when containers recycle on cold starts; download JSON/CSV/XLSX/PDF exports to persist important results.
