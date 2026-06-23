# Resume Import & Normalization Engine

**Version:** 1.0  
**Date:** 2026-06-09  
**System:** AI-Powered Job Search Operating System  
**Classification:** Architecture — Pre-Implementation  
**Domain:** Resume Domain (Inbound Pipeline)

---

## Table of Contents

1. [System Overview](#section-1-system-overview)
2. [High Level Architecture](#section-2-high-level-architecture)
3. [Supported Input Formats](#section-3-supported-input-formats)
4. [Upload Pipeline](#section-4-upload-pipeline)
5. [PDF Extraction Pipeline](#section-5-pdf-extraction-pipeline)
6. [DOCX Extraction Pipeline](#section-6-docx-extraction-pipeline)
7. [LaTeX Pipeline](#section-7-latex-pipeline)
8. [Normalized Resume Model](#section-8-normalized-resume-model)
9. [Section Detection Strategy](#section-9-section-detection-strategy)
10. [Normalization Strategy](#section-10-normalization-strategy)
11. [Profile Extraction Engine](#section-11-profile-extraction-engine)
12. [Validation Engine](#section-12-validation-engine)
13. [AI Assisted Extraction](#section-13-ai-assisted-extraction)
14. [Resume Versioning](#section-14-resume-versioning)
15. [Storage Architecture](#section-15-storage-architecture)
16. [Error Recovery](#section-16-error-recovery)
17. [Open Source Tooling](#section-17-open-source-tooling)
18. [Testing Strategy](#section-18-testing-strategy)
19. [Scalability Review](#section-19-scalability-review)
20. [Final Recommendations](#section-20-final-recommendations)

---

## Section 1: System Overview

### Purpose

The Resume Import & Normalization Engine converts unstructured resume files (PDF, DOCX, LaTeX) into a standardized, structured, and queryable internal Resume Profile. It is the inbound gateway for all resume content entering the system. Every downstream capability — job matching, ATS evaluation, resume tailoring, analytics — depends on the quality of the output this engine produces.

### Responsibilities

| Responsibility | Description |
|----------------|-------------|
| Format ingestion | Accept PDF, DOCX, Overleaf ZIP, and multi-file LaTeX projects |
| File validation | Verify integrity, detect malware, confirm supported format |
| Text extraction | Extract raw text and layout from all formats |
| Section detection | Identify logical sections (summary, experience, education, skills, projects) |
| Entity extraction | Identify skills, companies, roles, dates, technologies, degrees |
| Normalization | Standardize extracted entities into canonical forms |
| Validation | Detect errors, inconsistencies, and low-confidence extractions |
| AI augmentation | Use LLMs for high-quality extraction where rules are insufficient |
| Versioning | Preserve every stage: original → raw text → parsed → normalized |
| Storage | Store original files in MinIO, structured data in PostgreSQL |

### Boundaries

| Inside Scope | Outside Scope |
|-------------|---------------|
| File upload and validation | Resume tailoring/generation |
| Text extraction from PDF/DOCX/LaTeX | ATS evaluation |
| Section detection and classification | Job matching |
| Entity extraction and normalization | Job description parsing |
| AI-assisted extraction with Ollama | Application submission |
| Confidence scoring and error flagging | Interview preparation |
| Resume version history tracking | Company research |
| Storage in MinIO + PostgreSQL | Metrics aggregation |

### Inputs

| Input | Format | Source |
|-------|--------|--------|
| PDF resume | application/pdf | User upload, email, browser |
| DOCX resume | application/vnd.openxmlformats-officedocument.wordprocessingml.document | User upload |
| Overleaf ZIP | application/zip | Overleaf export |
| Multi-file LaTeX | .tex + .cls + .sty + images | User upload (multiple files) |
| Image-based resume | image/png, image/jpeg (future) | User upload |

### Outputs

| Output | Description | Consumer |
|--------|-------------|----------|
| Normalized Resume Profile | Structured JSON with all resume content | Resume Domain (PostgreSQL) |
| Raw extracted text | Plain text from original file | AI Domain (LLM context) |
| Section map | Ordered list of detected sections with start/end positions | Validation Engine |
| Entity index | All extracted entities with confidence scores | Analytics Domain |
| Parsing report | Status, confidence, detected issues, warnings | User notification |
| Original file reference | S3 pointer to unmodified original | Storage Layer |

### Success Criteria

| Criterion | Target | Measurement |
|-----------|--------|-------------|
| Extraction accuracy | >95% text fidelity for PDF/DOCX | Compare extracted text to ground truth |
| Section detection recall | >90% of human-identified sections detected | Manual audit of 1000 resumes |
| Section detection precision | >85% of detected sections are correct | Manual audit |
| Skill extraction recall | >85% of skills correctly identified | Comparison with self-reported skills |
| Date normalization accuracy | >98% of dates correctly parsed | Unit tests with date variants |
| Normalization runtime | <30s for PDF, <15s for DOCX, <60s for LaTeX | Timing instrumentation |
| AI-assisted extraction fallback rate | <20% of resumes require LLM for section detection | Pipeline metrics |
| Error rate | <5% parsing failures (hard errors) | Pipeline success rate |
| Storage overhead | <10MB per resume (all versions) | File size tracking |

---

## Section 2: High Level Architecture

### Layer Architecture

```
Upload Layer
┌──────────────────────────────────────────────────────────────┐
│  File Receiver → Validation → Virus Scan → Type Detection    │
│  → Metadata Capture → MinIO Upload                          │
└──────────────────────────┬───────────────────────────────────┘
                           │ original file bytes
                           ▼
Extraction Layer
┌──────────────────────────────────────────────────────────────┐
│  Format Router:                                              │
│    PDF  → PyMuPDF + pdfplumber + Tesseract (OCR fallback)    │
│    DOCX → python-docx + lxml                                 │
│    LaTeX → TexSoup + Pandoc + File Graph Resolver            │
│  → Raw extracted text + layout metadata                      │
└──────────────────────────┬───────────────────────────────────┘
                           │ raw text + layout
                           ▼
Parsing Layer
┌──────────────────────────────────────────────────────────────┐
│  Section Detector (rule-based + AI)                          │
│  → Section list with type + content + confidence             │
│                                                              │
│  Entity Extractor (rule-based + AI)                          │
│  → Skills, companies, roles, dates, degrees, technologies    │
│                                                              │
│  Profile Extractor                                          │
│  → YOE, primary/secondary skills, target roles, industry     │
└──────────────────────────┬───────────────────────────────────┘
                           │ parsed entities
                           ▼
Normalization Layer
┌──────────────────────────────────────────────────────────────┐
│  Skill Normalizer → canonical skill names                    │
│  Date Normalizer → ISO 8601                                  │
│  Company Normalizer → canonical company names + IDs          │
│  Technology Normalizer → canonical tech names                │
│  Degree Normalizer → canonical degree names                  │
└──────────────────────────┬───────────────────────────────────┘
                           │ normalized entities
                           ▼
Validation Layer
┌──────────────────────────────────────────────────────────────┐
│  Required Sections Check                                     │
│  Date Consistency Check                                      │
│  Duplicate Skill Detection                                   │
│  Confidence Threshold Check                                  │
│  → Validation Report + Pass/Fail                             │
└──────────────────────────┬───────────────────────────────────┘
                           │ validated profile
                           ▼
Storage Layer
┌──────────────────────────────────────────────────────────────┐
│  MinIO: original files, extracted text, raw JSON             │
│  PostgreSQL: normalized sections, entities, metadata         │
│  Version History: every stage preserved                      │
└──────────────────────────────────────────────────────────────┘
```

### Processing Flow (Detailed)

```
User Upload ──→ ┌─────────────────────────────────────────────┐
                │  1. Upload Controller                       │
                │     - Validate file size (< 20MB)           │
                │     - Validate MIME type                    │
                │     - Run ClamAV virus scan                 │
                │     - Detect actual format (magic bytes)    │
                │     - Capture metadata (filename, size,     │
                │       hash, upload timestamp)               │
                │     - Store original in MinIO               │
                │     - Create MasterResume record (status:    │
                │       pending)                              │
                └──────────────┬──────────────────────────────┘
                               │
                               ▼
                ┌─────────────────────────────────────────────┐
                │  2. Format Router                           │
                │     - PDF  → PDF Pipeline                   │
                │     - DOCX → DOCX Pipeline                  │
                │     - ZIP  → LaTeX Detector → LaTeX Pipe    │
                │             └→ Overleaf Pipeline            │
                │     - Unknown → attempt general extraction  │
                └──────────────┬──────────────────────────────┘
                               │
                               ▼
                ┌─────────────────────────────────────────────┐
                │  3. Text Extraction                         │
                │     - Format-specific extraction             │
                │     - Layout analysis (fonts, columns)      │
                │     - Image-based PDF → OCR (Tesseract)     │
                │     - Store raw text + layout metadata      │
                │     - Update status: extracting             │
                └──────────────┬──────────────────────────────┘
                               │
                               ▼
                ┌─────────────────────────────────────────────┐
                │  4. Section Detection                       │
                │     - Run rule-based detector first          │
                │     - Rules: headers, font changes, spacing  │
                │     - If confidence < 0.7 → AI fallback     │
                │     - Classify each section by type         │
                │     - Map section types to canonical list    │
                └──────────────┬──────────────────────────────┘
                               │
                               ▼
                ┌─────────────────────────────────────────────┐
                │  5. Entity Extraction                       │
                │     - Extract per-section entities          │
                │     - Experience: company, role, dates,     │
                │       achievements, technologies            │
                │     - Education: institution, degree,       │
                │       field, dates, GPA                     │
                │     - Skills: skill names, proficiency      │
                │     - Projects: name, description, techs,   │
                │       URLs                                  │
                │     - Extract links (GitHub, LinkedIn,      │
                │       portfolio, website)                   │
                └──────────────┬──────────────────────────────┘
                               │
                               ▼
                ┌─────────────────────────────────────────────┐
                │  6. Normalization                           │
                │     - Normalize skill names to canonical     │
                │       forms (Python → Python, JS →          │
                │       JavaScript)                            │
                │     - Normalize date formats to ISO 8601    │
                │     - Normalize company names (match to     │
                │       companies table)                      │
                │     - Normalize degree names (B.S. →        │
                │       Bachelor of Science)                  │
                │     - Deduplicate skills and technologies   │
                └──────────────┬──────────────────────────────┘
                               │
                               ▼
                ┌─────────────────────────────────────────────┐
                │  7. Profile Extraction                      │
                │     - Calculate years of experience         │
                │     - Identify primary skills (most used,   │
                │       most recent)                          │
                │     - Identify secondary skills             │
                │     - Infer target roles from experience    │
                │     - Infer industry focus                  │
                │     - Identify technical domains            │
                └──────────────┬──────────────────────────────┘
                               │
                               ▼
                ┌─────────────────────────────────────────────┐
                │  8. Validation                              │
                │     - Check required sections present       │
                │     - Validate date consistency             │
                │     - Check for duplicate skills            │
                │     - Flag incomplete entries               │
                │     - Generate confidence scores            │
                │     - Produce validation report             │
                └──────────────┬──────────────────────────────┘
                               │
                               ▼
                ┌─────────────────────────────────────────────┐
                │  9. Persistence                             │
                │     - Store original file in MinIO          │
                │     - Store raw text in MinIO               │
                │     - Store parsed JSON in MinIO            │
                │     - Insert normalized sections into       │
                │       PostgreSQL                            │
                │     - Insert entities into domain tables    │
                │     - Update MasterResume status:           │
                │       completed / failed                   │
                │     - Publish ResumeParsed event             │
                └─────────────────────────────────────────────┘
```

### Processing Pipeline Modes

| Mode | Trigger | Description |
|------|---------|-------------|
| Synchronous fast | User uploads single resume | Runs extraction only (no AI fallback). Returns within 10s. If confidence < threshold, queues for AI augmentation. |
| Asynchronous full | Background processing | Full pipeline with AI fallback. Runs in background task. Returns via webhook or poll. |
| Batch import | Bulk upload via ZIP or API | Processes N resumes in parallel with worker pool. Each resume runs independently. |

### Quality Escalation Path

```
Rule-based extraction (fast, 70% of resumes)
  │
  ├── Confidence ≥ 0.85 → Accept, store, publish event
  │
  └── Confidence < 0.85 ──→ AI-assisted extraction (slow, 30% of resumes)
                               │
                               ├── Confidence ≥ 0.90 → Accept
                               │
                               └── Confidence < 0.90 ──→ Flag for human review
                                                            │
                                                            └── Manual correction in UI
```

---

## Section 3: Supported Input Formats

### PDF

**Processing strategy:**

| Step | Tool | Approach |
|------|------|----------|
| Text extraction | PyMuPDF (fitz) | Direct text extraction with layout preservation |
| Layout analysis | PyMuPDF | Font detection, column detection, heading identification |
| Table detection | pdfplumber | Table extraction for structured data |
| OCR fallback | Tesseract via pytesseract | For image-based/scanned PDFs |
| Image extraction | PyMuPDF | Extract embedded images for analysis |

**Advantages:**
- Universal format, most common resume format
- PyMuPDF provides excellent text + layout extraction
- Layout information enables accurate section detection
- OCR fallback handles scanned documents

**Challenges:**
- Text may not be in reading order (multi-column layouts)
- Font information can be unreliable
- Embedded images may contain text not captured by text extraction
- Some PDFs use non-standard encodings
- Variable font embedding → inconsistent heading detection

**Special handling:**
- Multi-column detection: analyze text block positions to detect column layout, reorder to reading order (left-to-right, top-to-bottom within each column)
- Font analysis: cluster text by font name, size, weight to identify headings vs body
- Link extraction: detect hyperlinks (rare in PDFs but possible)
- Vector graphics: ignore decorative elements, extract text from form fields

### DOCX

**Processing strategy:**

| Step | Tool | Approach |
|------|------|----------|
| Text extraction | python-docx | Direct paragraph and run extraction |
| Formatting detection | python-docx | Font name, size, bold, italic, color from runs |
| Structure analysis | python-docx | Heading styles, numbering, lists, tables |
| Image extraction | python-docx + lxml | Extract embedded images from the docx ZIP |
| Table detection | python-docx | Extract table rows, columns, merged cells |

**Advantages:**
- Rich formatting information (heading styles, font properties)
- Structured document model (paragraphs, runs, tables, lists)
- Native support through python-docx
- No OCR needed — text is always extractable
- Heading styles map directly to section boundaries

**Challenges:**
- Custom styles are common (not just "Heading 1", "Heading 2")
- Nested formatting within a single paragraph
- Text boxes and floating objects complicate reading order
- Track changes and comments can interfere with extraction
- Tables used for layout (not data) must be distinguished

**Special handling:**
- Style normalization: map any bold+large+centered text to heading regardless of style name
- Table classification: distinguish data tables (education, skills) from layout tables
- Header/footer detection: parse headers and footers from the XML directly
- List extraction: handle numbered and bulleted lists with correct indentation levels

### LaTeX

**Processing strategy:**

| Step | Tool | Approach |
|------|------|----------|
| Full compilation | pdflatex/xelatex in Docker | Compile .tex to PDF, then use PDF pipeline |
| Partial parsing | TexSoup | Parse LaTeX AST for section structure |
| Template detection | Custom rules | Identify document class, packages, custom commands |
| Pure extraction | Pandoc | Convert .tex to markdown (lossy but fast) |
| Input resolution | Custom resolver | Resolve \input, \include, \subfile commands |

**Advantages:**
- LaTeX is inherently structured (\\section, \\subsection, itemize)
- Can compile to PDF for a consistent extraction path
- TexSoup provides parse-tree access for precise extraction
- Pandoc provides reliable LaTeX → plain text conversion
- Academic/technical resumes often use LaTeX templates

**Challenges:**
- LaTeX projects vary wildly in structure and packages
- Compilation requires a full TeX distribution (Docker image ~2GB)
- Custom commands and macros must be resolved
- \\input and \\include chains must be followed
- Template files (.cls, .sty) affect rendering but are not resume content
- Bibliography files (.bib) may contain publications
- Image files (.eps, .pdf, .png) embedded via \\includegraphics
- Multi-file projects require graph resolution

**Special handling:**
- Macro expansion: expand commonly-used custom commands (e.g., \\skill{Python}) before parsing
- Comment stripping: remove LaTeX comments before processing
- Math mode: skip or render inline math ($...$) as text
- Bibliographies: extract publications from embedded \\bibitem or .bib files

### Overleaf ZIP

**Processing strategy:**

| Step | Tool | Approach |
|------|------|----------|
| ZIP extraction | zipfile module | Extract to temp directory preserving directory structure |
| Project detection | Custom rules | Identify main project file (main.tex, resume.tex, cv.tex) |
| Dependency graph | Custom resolver | Build file dependency graph from \\input, \\include, \\subfile |
| Compilation | pdflatex in Docker | Compile the main.tex with all dependencies |
| Fallback 1 | Pandoc direct | Convert the assembled .tex to markdown (skip compilation) |
| Fallback 2 | Partial extraction | Extract text from individual .tex files without resolution |

**Advantages:**
- Single file to upload
- Standard ZIP format
- Preserves all project files and directory structure

**Challenges:**
- Must identify the correct main file (heuristic: file containing \\begin{document})
- Some Overleaf ZIPs are exported with .git directories (ignore them)
- Overleaf can export with compilation artifacts (.aux, .log, .out)
- User may export project that depends on Overleaf-only packages
- File encoding can vary (UTF-8, Latin-1)
- Nested ZIPs (unlikely but possible)

### Multi-file LaTeX Projects

**Processing strategy:**

| Step | Tool | Approach |
|------|------|----------|
| Directory scan | os.walk | Scan uploaded directory for .tex, .cls, .sty, .bib files |
| Main file detection | Heuristics | File containing \\begin{document}, or named main.tex/resume.tex/cv.tex |
| Graph building | Custom resolver | Build directed graph of \\input, \\include, \\subfile dependencies |
| Resolution order | Topological sort | Determine file processing order |
| Assembly | Custom combiner | Combine all .tex files into a single document with resolved paths |
| Processing | LaTeX pipeline | Feed assembled document through standard LaTeX pipeline |

**Advantages:**
- No ZIP extraction step
- Direct access to all files
- Clear directory structure visible to user

**Challenges:**
- Files may reference each other with relative paths
- User may forget to include all required files
- Images and resources may be missing
- Symbolic links (unlikely but possible)
- Hidden files and build artifacts may be included

---

## Section 4: Upload Pipeline

### Workflow

```
User HTTP Upload
       │
       ▼
┌──────────────────┐     ┌──────────────────┐
│ 1. File Receiver  │────>│ 2. Size Check    │
│    Accept upload  │     │    Max: 20MB     │
└──────────────────┘     └────────┬─────────┘
                                  │ Pass
                                  ▼
                    ┌──────────────────────────┐
                    │ 3. Virus Scan             │
                    │    ClamAV or ClamD        │
                    │    Stream to temp file    │
                    └────────┬─────────────────┘
                             │ Clean
                             ▼
                    ┌──────────────────────────┐
                    │ 4. Type Detection         │
                    │    Magic bytes analysis   │
                    │    MIME type verification │
                    │    Extension cross-check  │
                    └────────┬─────────────────┘
                             │ Known format
                             ▼
                    ┌──────────────────────────┐
                    │ 5. Metadata Capture       │
                    │    filename, size, hash   │
                    │    (SHA-256), MIME type,  │
                    │    detected format,       │
                    │    upload timestamp       │
                    └────────┬─────────────────┘
                             │
                             ▼
                    ┌──────────────────────────┐
                    │ 6. MinIO Upload           │
                    │    Key: {user_id}/        │
                    │    originals/{file_id}.   │
                    │    {ext}                 │
                    └────────┬─────────────────┘
                             │
                             ▼
                    ┌──────────────────────────┐
                    │ 7. MasterResume Create   │
                    │    status: pending       │
                    │    parsing_status:       │
                    │    pending               │
                    └────────┬─────────────────┘
                             │
                             ▼
                    ┌──────────────────────────┐
                    │ 8. Queue for Extraction  │
                    │    Fast path (sync) or   │
                    │    background task       │
                    └──────────────────────────┘
```

### Component Details

**File Receiver:**
- Accept multipart file upload
- Stream to temp file (avoid full buffer in memory for large files)
- Generate UUID for the upload session
- Return upload receipt (upload_id, status URL)

**Validation Rules:**

| Rule | Type | Action on Failure |
|------|------|-------------------|
| File size < 20MB | Hard | Reject with error message |
| MIME type is supported | Hard | Reject with format hint |
| Magic bytes match MIME type | Hard | Reject with mismatch error |
| File extension is present | Soft | Attempt detection from content |
| File is not encrypted/password-protected | Hard | Reject with password instruction |
| File is not empty (> 100 bytes) | Hard | Reject with empty file error |
| Filename is sanitized | Hard | Sanitize or reject |
| User has not exceeded daily upload limit | Soft | Warn and allow override |

**Virus Scanning:**
- Use ClamAV (clamd client) for on-access scanning
- Scan the full file content (stream-based, no temp file needed)
- Quarantine infected files to separate MinIO bucket for analysis
- Record scan result in upload metadata (clean / infected / skipped)

**Type Detection Strategy:**

| Priority | Method | What It Detects |
|----------|--------|-----------------|
| 1 | Magic bytes (file header) | PDF (%PDF), DOCX (PK\x03\x04), ZIP (PK\x03\x04) |
| 2 | Extension | .pdf, .docx, .zip, .tex, .cls |
| 3 | Content analysis | LaTeX content (contains \documentclass, \begin) |

**Metadata Captured:**

| Field | Source | Example |
|-------|--------|---------|
| upload_id | Generated | uuid4 |
| user_id | Auth context | uuid4 |
| original_filename | Upload header | resume_2026.pdf |
| file_size | File system | 1,234,567 |
| mime_type | Detection | application/pdf |
| detected_format | Pipeline | pdf |
| sha256_hash | Computation | abc123... |
| virus_scan_status | ClamAV | clean |
| upload_timestamp | Server clock | 2026-06-09T12:00:00Z |
| upload_ip | Request | 192.168.1.1 |
| user_agent | Request | Mozilla/5.0... |

**Upload Limits:**

| Limit | Value | Rationale |
|-------|-------|-----------|
| Single file size | 20MB | Resume files are typically < 5MB |
| Daily uploads per user | 50 | Prevents abuse |
| Concurrent uploads per user | 5 | Resource management |
| Total storage per user | 1GB | 100 resumes × ~10MB each |

**File Organization in MinIO:**

```
uploads/{user_id}/
  originals/{file_id}.pdf
  originals/{file_id}.docx
  extracted/{file_id}_raw.txt
  extracted/{file_id}_layout.json
  parsed/{file_id}_sections.json
  parsed/{file_id}_entities.json
  normalized/{file_id}_profile.json
  artifacts/{file_id}_compiled.pdf    (LaTeX only)
```

---

## Section 5: PDF Extraction Pipeline

### Architecture

```
Raw PDF bytes
       │
       ▼
┌──────────────────────────────┐
│ 1. PDF Classification         │
│    Digital PDF (text layer)   │
│    Scanned PDF (no text)      │
│    Mixed PDF (text + images)  │
└──────────┬───────────────────┘
           │
     ┌─────┴─────┐
     │           │
     ▼           ▼
Digital      Scanned/Mixed
     │           │
     ▼           ▼
┌──────────┐  ┌──────────────────┐
│2. PyMuPDF│  │2. OCR Pipeline   │
│  Extract │  │  Tesseract via    │
│  text    │  │  pytesseract      │
│  layout  │  │  Page-by-page     │
│  fonts   │  │  Language detect  │
└────┬─────┘  └───────┬──────────┘
     │                │
     └────────┬───────┘
              │
              ▼
┌──────────────────────────────┐
│ 3. Reading Order Resolution  │
│    Multi-column detection    │
│    Reorder blocks            │
│    Wrap content              │
└──────────┬───────────────────┘
           │
           ▼
┌──────────────────────────────┐
│ 4. Layout Analysis           │
│    Heading detection (font)  │
│    Section boundary detection│
│    List identification       │
│    Table detection           │
└──────────┬───────────────────┘
           │
           ▼
┌──────────────────────────────┐
│ 5. Link Extraction           │
│    URLs from text blocks     │
│    Email addresses           │
│    Phone numbers             │
└──────────┬───────────────────┘
           │
           ▼
┌──────────────────────────────┐
│ 6. Output                    │
│    Raw text (plain)          │
│    Layout blocks (JSON)      │
│    Font map (JSON)           │
│    Link list (JSON)          │
└──────────────────────────────┘
```

### Detailed Design

**Step 1: PDF Classification**

The pipeline must classify the PDF to choose the optimal extraction path:

```python
# Classification rules
if page_has_text(pdf) and text_coverage > 0.9:
    pdf_type = "digital"
elif page_has_text(pdf) and text_coverage > 0.3:
    pdf_type = "mixed"   # text layer exists but images dominate
else:
    pdf_type = "scanned"  # no text layer → OCR required
```

| Type | Path | Expected Proportion |
|------|------|---------------------|
| Digital | Direct text extraction | ~60% of resumes |
| Mixed | Text extraction + OCR for image regions | ~25% |
| Scanned | Full OCR pipeline | ~15% |

**Step 2: Text Extraction**

PyMuPDF (fitz) approach:

- Open PDF with `fitz.open()`
- Iterate pages
- Extract text blocks with position (bbox), font, size
- Extract images (for OCR pipeline)
- Extract links and annotations

Key parameters:
- `textpage = page.get_text("dict")` → structured blocks, lines, spans
- Each span has: text, font_name, font_size, bbox, color, flags (bold, italic)
- `page.get_text("text")` → simple plain text fallback

For OCR pipeline:
- Extract page images via `page.get_pixmap(dpi=300)`
- Feed to Tesseract via pytesseract
- Tesseract returns text with bounding boxes
- Merge OCR text with any existing text layer

**Step 3: Reading Order Resolution**

Multi-column detection algorithm:

```
1. Collect all text blocks with their bounding boxes
2. Analyze horizontal distribution of block x-coordinates
3. If blocks cluster into distinct vertical strips → columns detected
4. Sort blocks by: column (left-to-right), then within column (top-to-bottom)
5. Return reordered text
```

Edge cases:
- Single column → standard top-to-bottom
- Two columns → left column first, then right column
- Three+ columns → rare in resumes, same approach
- Mixed (full-width heading + two-column body) → heading spans both columns, keep at position

**Step 4: Layout Analysis**

Font-based heading detection:

```
For each text block:
  - If font_size >= mean_font_size * 1.5 → candidate heading
  - If font is bold and size >= mean_font_size * 1.2 → candidate heading
  - If block is centered and short text (< 80 chars) → candidate heading
  - If block contains known section keywords → confirmed heading
```

Section boundary detection:
- A new heading after content → section boundary
- Significant whitespace gap between blocks → potential boundary
- Font/style change → potential boundary

**Step 5: Link Extraction**

Patterns to detect:
- URLs: `https?://[^\s]+`
- Emails: `[\w.+-]+@[\w-]+\.[\w.]+`
- Phone: international, national, with or without separators
- LinkedIn URLs: `linkedin.com/in/`
- GitHub URLs: `github.com/`

Links are extracted from text blocks, not from PDF link annotations (which are rare in resumes).

### Error Recovery Strategy for PDF

| Error | Detection | Recovery |
|-------|-----------|----------|
| Text layer too sparse | Coverage check | Switch to OCR pipeline |
| OCR fails | Tesseract error | Return partial text, flag for review |
| Garbled text | Character whitelist check | Try pdfplumber as alternative extractor |
| Password protected | Access error | Reject with clear message |
| Corrupt file header | fitz open error | Try pdfplumber as fallback |
| Embedded font issues | Font name empty | Use position-based section detection |
| Empty PDF | Zero pages | Reject file |

### Recommended Open Source Tools

| Tool | Role | License | Strengths |
|------|------|---------|-----------|
| PyMuPDF (fitz) | Primary PDF extraction | AGPL / Commercial | Fast, layout-aware, font detection, links, images |
| pdfplumber | Secondary/table extraction | MIT | Better table extraction, character-level access |
| Tesseract | OCR engine | Apache 2.0 | Mature, accurate, 100+ languages |
| pytesseract | Python Tesseract wrapper | Apache 2.0 | Easy integration |
| OCRmyPDF | OCR pre-processing | GPL v3 | Adds text layer to scanned PDFs |
| pdfminer.six | Fallback extractor | MIT | Handles corrupted PDFs well |
| Unstructured | Unified extraction | Apache 2.0 | Multi-format, good PDF section detection |

---

## Section 6: DOCX Extraction Pipeline

### Architecture

```
DOCX file (ZIP archive)
       │
       ▼
┌──────────────────────────────┐
│ 1. ZIP Extraction            │
│    Extract document.xml      │
│    Extract relationships     │
│    Extract media files       │
│    Extract styles            │
└──────────┬───────────────────┘
           │
           ▼
┌──────────────────────────────┐
│ 2. XML Parsing (python-docx)│
│    Paragraphs                │
│    Runs (font, size, style) │
│    Tables                    │
│    Images                    │
│    Headers/Footers           │
└──────────┬───────────────────┘
           │
           ▼
┌──────────────────────────────┐
│ 3. Structure Analysis        │
│    Heading style detection   │
│    Font-based heading detect │
│    List extraction           │
│    Bullet point grouping     │
│    Table detection           │
└──────────┬───────────────────┘
           │
           ▼
┌──────────────────────────────┐
│ 4. Content Extraction        │
│    Text with formatting      │
│    Tables (data)             │
│    Lists (bullets/numbers)   │
│    Images                    │
│    Hyperlinks                │
└──────────┬───────────────────┘
           │
           ▼
┌──────────────────────────────┐
│ 5. Output                    │
│    Structured text           │
│    Layout marks (heading,    │
│    bullet, table, etc.)      │
│    Link map                  │
└──────────────────────────────┘
```

### Detailed Design

**Step 1: DOCX Structure**

A DOCX file is a ZIP archive containing:
- `word/document.xml` — main document content
- `word/header*.xml` — headers
- `word/footer*.xml` — footers
- `word/styles.xml` — style definitions
- `word/_rels/document.xml.rels` — relationships (hyperlinks, images)
- `word/media/` — embedded images
- `[Content_Types].xml` — content type declarations

**Step 2: XML Parsing with python-docx**

python-docx provides access to:

| Element | python-docx API | Properties |
|---------|----------------|------------|
| Paragraphs | `document.paragraphs` | style, alignment, text |
| Runs | `paragraph.runs` | font.name, font.size, bold, italic, text |
| Tables | `document.tables` | rows, cells, merged cells |
| Headers | `document.sections[0].header` | paragraphs, tables |
| Footers | `document.sections[0].footer` | paragraphs, tables |
| Images | Through relationships | filename, dimensions, blob |
| Hyperlinks | Through relationships | target URL, display text |
| Styles | `document.styles` | name, type, paragraph_format, font |

**Step 3: Heading Detection**

Three-tier approach:

```
Tier 1: Native heading styles
  - style.name in ["Heading 1", "Heading 2", "Heading 3", "Title", "Subtitle"]
  - style.builtin == True and style.type == STYLE_PARAGRAPH
  → High confidence heading

Tier 2: Custom styles with heading semantics
  - style.name in ["Section", "SectionTitle", "ResumeSection", ...]
  - style.paragraph_format.outline_level is set
  → Medium confidence heading

Tier 3: Font-based heuristic
  - font.size >= 14pt and font.bold == True
  - font.size >= 12pt and font.bold == True and paragraph.runs[0].font.small_caps
  - font.color.rgb != body_text_color
  → Low confidence heading
```

**Step 4: Bullet Point Grouping**

Bullet points in resumes typically represent achievements within a role. Grouping logic:

```
1. Detect bullet character in paragraph text (•, -, *, →, ▪)
2. Group consecutive bullet paragraphs into a list
3. Check indentation for nested bullets
4. Associate bullet list with preceding heading/role
```

Many DOCX resumes use bullet characters but not Word's native list formatting. The pipeline must detect both:
- Native lists (Word's numbered/bulleted list styles)
- Manual bullets (•, -, *, → characters at line start)

**Step 5: Table Handling**

Tables in resumes serve two purposes:
1. **Data tables** — education entries, skill lists, language proficiencies
2. **Layout tables** — for visual arrangement (two-column layout, sidebar)

Detection approach:
```
Layout table heuristic:
  - Contains merged cells → likely layout
  - Cells contain headings + body content → likely layout
  - Table spans full page width → likely layout
  - Cells have no borders → likely layout

Data table heuristic:
  - Row count > column count → likely data
  - Cells contain similar data types → likely data
  - First row has distinct formatting → header row = data
  - Column headers match known patterns (School, Degree, Year) → confirmed data
```

**Step 6: Hyperlink Detection**

Word documents store hyperlinks in the document's relationships XML. python-docx doesn't directly expose hyperlinks, so the pipeline must:

1. Parse `word/document.xml` with lxml to find `w:hyperlink` elements
2. Resolve the relationship ID to the actual URL from `word/_rels/document.xml.rels`
3. Extract the display text from the child runs
4. Map hyperlinks to their position in the document

### Recommended Open Source Libraries

| Library | Role | License | Strengths |
|---------|------|---------|-----------|
| python-docx | Primary DOCX library | MIT | Mature, full read/write, style access |
| lxml | XML parsing for hyperlinks | BSD | Fast, full XPath support |
| Unstructured | Fallback DOCX parser | Apache 2.0 | Good section detection, multi-format |
| pandoc | Format conversion | GPL v2 | DOCX → markdown (lossy but reliable) |
| Apache Tika | Fallback extractor | Apache 2.0 | Language detection, metadata extraction |

---

## Section 7: LaTeX Pipeline

### Architecture

```
ZIP file / Multi-file upload
       │
       ▼
┌──────────────────────────────────┐
│ 1. Directory Structure Analysis  │
│    List all files                 │
│    Identify .tex, .cls, .sty,    │
│    .bib, image files             │
│    Ignore artifacts (.aux, .log, │
│    .out, .pdf, .synctex.gz)     │
└──────────┬───────────────────────┘
           │
           ▼
┌──────────────────────────────────┐
│ 2. Main File Detection           │
│    Heuristic priority:           │
│    1. Contains \begin{document}  │
│    2. Named main.tex             │
│    3. Named resume.tex           │
│    4. Named cv.tex               │
│    5. Largest .tex file          │
│    6. File with most includes    │
└──────────┬───────────────────────┘
           │
           ▼
┌──────────────────────────────────┐
│ 3. Dependency Graph Building     │
│    Parse main.tex for:           │
│    - \input{file}               │
│    - \include{file}             │
│    - \subfile{file}             │
│    - \usepackage{package}       │
│    - \bibliography{file}        │
│    - \includegraphics{file}     │
│    Build directed graph          │
│    Detect cycles                 │
│    Topological sort              │
└──────────┬───────────────────────┘
           │
           ▼
┌──────────────────────────────────┐
│ 4. File Assembly                 │
│    Inline all \input, \include,  │
│    \subfile content              │
│    Resolve relative paths        │
│    Handle conditional includes   │
│    (\if...\fi)                  │
│    Produce single .tex file      │
└──────────┬───────────────────────┘
           │
           ▼
┌──────────────────────────────────┐
│ 5. Template Analysis             │
│    Detect document class:        │
│    - article, report, book       │
│    - moderncv, awesome-cv,       │
│      res.cls, twentysecondcv     │
│    Detect custom commands         │
│    Detect sectioning commands     │
│    (\section, \subsection,       │
│     \cvsection, \cventry)       │
└──────────┬───────────────────────┘
           │
     ┌─────┴─────┐
     │           │
     ▼           ▼
Compilable    Not compilable
     │           │
     ▼           ▼
┌──────────┐  ┌──────────────────┐
│6a. Compile│  │6b. Direct Parse │
│  via      │  │  TexSoup AST    │
│  latexmk  │  │  Extract text   │
│  → PDF    │  │  from document  │
│  → PDF    │  │  environment    │
│  pipeline │  │  Skip macros    │
└────┬─────┘  └───────┬──────────┘
     │                │
     ▼                ▼
┌──────────────────────────────────┐
│ 7. Content Extraction            │
│    From compiled PDF:            │
│    - Use PDF pipeline (same as   │
│      Section 5)                  │
│    From TexSoup/Pandoc:          │
│    - Section structure           │
│    - Text content                │
│    - Lists, tables               │
│    - Bibliography                │
└──────────┬───────────────────────┘
           │
           ▼
┌──────────────────────────────────┐
│ 8. Output                        │
│    Raw text                      │
│    Section structure             │
│    Bibliography entries          │
│    Compilation artifact (PDF)    │
└──────────────────────────────────┘
```

### Main File Detection Heuristics

| Priority | Rule | Rationale |
|----------|------|-----------|
| 1 | File containing `\begin{document}` | Definitive sign of main file |
| 2 | File named `main.tex` | Common convention |
| 3 | File named `resume.tex` | Resume convention |
| 4 | File named `cv.tex` | CV convention |
| 5 | File named `cv.tex` or `coverletter.tex` | Letter convention |
| 6 | Largest .tex file | Main file is usually the largest |
| 7 | File with most `\input`/`\include` | Main file orchestrates others |

### Dependency Graph Resolution

The graph must handle:

- **Direct includes:** `\input{sections/experience.tex}` → resolve relative to main file's directory
- **Nested includes:** `\input{chapters/chapter1.tex}` which itself has `\input{sections/intro.tex}`
- **Conditional includes:** `\ifdraft{\input{draft-content}}{\input{final-content}}`
- **Package-provided content:** `\usepackage{moderncv}` → not resolved inline, template rules apply
- **Bibliography:** `\bibliography{refs}` → parse .bib file separately
- **Included graphics:** `\includegraphics[width=\textwidth]{images/headshot.png}` → skip or extract

Graph algorithm:

```
1. Parse main.tex for all dependency directives
2. For each dependency, check if file exists relative to main.tex path
3. If found, parse that file recursively for its own dependencies
4. Build directed graph: main.tex → included file → sub-included file
5. Detect cycles: if a file includes itself (directly or transitively), break cycle at first repeat
6. Topological sort: leaf files first, main file last
7. Resolve all paths to absolute within the temp directory
8. Assemble by replacing \input{...}, \include{...} with the resolved content
```

### Template Detection

Template detection is critical because LaTeX resume templates define custom sectioning commands:

| Template | Document Class | Custom Commands | Section Mapping |
|----------|---------------|-----------------|-----------------|
| moderncv | moderncv | `\cvsection`, `\cventry`, `\cvitem` | cvsection → section, cventry → experience entry |
| awesome-cv | awesome-cv | `\section`, `\subsection`, `\experience` | Custom mapping |
| twentysecondcv | twentysecondcv | `\section`, `\entry` | Custom mapping |
| AltaCV | altacv | `\cvsection`, `\cvskill`, `\cvevent` | cvsection → section, cvskill → skills |
| Deedy Resume | article | `\section`, `\subsection`, `\descript` | Standard + descript → role title |
| Default LaTeX | article/report | `\section`, `\subsection`, `\textbf` | Standard LaTeX |

When a known template is detected:
1. Apply template-specific section detection rules
2. Map template commands to canonical sections
3. Extract content according to template structure

When no template is detected (custom LaTeX):
1. Fall back to standard `\section`, `\subsection`, `\paragraph`
2. Extract all text after `\begin{document}` and before `\end{document}`
3. Treat as plain text with section markers

### LaTeX Content Extraction Pathways

| Method | When | Quality | Speed | Dependencies |
|--------|------|---------|-------|-------------|
| Compile → PDF → extract | Full TeX dist available | Best | Slowest | TeX Live Docker |
| Pandoc → markdown | Quick extraction | Good | Fast | Pandoc |
| TexSoup AST → plain text | No compilation possible | Medium | Fast | TexSoup |
| Regex-based extraction | Minimal dependencies | Poor | Fastest | None |

### Docker Compilation Environment

For LaTeX compilation, a dedicated Docker container:

```
FROM texlive/texlive:latest  # or texlive/texlive-small
# Includes: pdflatex, xelatex, latexmk, all standard packages
# Size: ~2GB full, ~500MB small

Compilation flow:
  1. Copy assembled project to /workspace/
  2. Run: latexmk -pdf -interaction=nonstopmode main.tex
  3. Capture output PDF from /workspace/main.pdf
  4. Stream compile log for error analysis
  5. Timeout: 120 seconds max compilation time
  6. On failure: return compile log for diagnostics
```

### Error Handling for LaTeX

| Error | Detection | Recovery |
|-------|-----------|----------|
| Missing main file | No file with `\begin{document}` | Search all .tex files, pick most likely |
| Missing includes | File not found for `\input` | Skip include, continue with warning |
| Compilation error | latexmk exits non-zero | Fall back to Pandoc/TexSoup |
| Package not found | Compile log shows "! LaTeX Error: File `*.sty' not found." | Install missing package or skip |
| Cyclic dependency | Graph has cycle | Break cycle at discovered repetition |
| Timeout | Compilation > 120s | Kill process, fall back to Pandoc |
| Corrupt ZIP | zipfile.BadZipFile | Reject file |
| No .tex files in ZIP | No .tex extension | Reject or try Pandoc on any text files |

---

## Section 8: Normalized Resume Model

### Logical Model

The Normalized Resume Profile is the canonical output of the import pipeline. It is the structured representation used by all downstream consumers (matching, tailoring, ATS, analytics).

```yaml
ResumeProfile:
  metadata:
    profile_id: UUID
    master_resume_id: UUID
    user_id: UUID
    original_filename: "resume_2026.pdf"
    source_format: pdf                  # pdf | docx | latex | overleaf
    parsing_status: completed           # pending | extracting | parsing | normalizing | completed | failed
    parsing_timestamp: "2026-06-09T12:00:00Z"
    extraction_engine_version: "1.0.0"
    profile_version: 1

    # Confidence scores
    overall_confidence: 0.92            # 0.0 - 1.0
    section_confidence: 0.95           # section detection quality
    entity_confidence: 0.90            # entity extraction quality
    normalization_confidence: 0.88     # entity normalization quality

    # Original file references
    original_s3_key: "users/{user_id}/originals/{file_id}.pdf"
    extracted_text_s3_key: "users/{user_id}/extracted/{file_id}_raw.txt"
    parsed_json_s3_key: "users/{user_id}/parsed/{file_id}_profile.json"

    # Validation results
    warnings: []
    errors: []

  contact:
    full_name: "Jane Doe"
    email: "jane.doe@email.com"
    phone: "+1-555-123-4567"
    location:
      city: "San Francisco"
      state: "CA"
      country: "USA"
      raw: "San Francisco, CA"

  links:
    linkedin: "https://linkedin.com/in/janedoe"
    github: "https://github.com/janedoe"
    portfolio: "https://janedoe.dev"
    website: "https://janedoe.com"
    other:
      - url: "https://medium.com/@janedoe"
        label: "Blog"

  summary:
    text: "Senior software engineer with 8+ years of experience..."
    is_ai_generated: false             # true if AI-generated from content
    confidence: 0.95

  skills:
    primary:
      - name: "Python"
        proficiency: expert            # beginner | intermediate | advanced | expert
        years_used: 8
        is_highlighted: true
        confidence: 0.98
      - name: "TypeScript"
        proficiency: advanced
        years_used: 5
        is_highlighted: true
        confidence: 0.95
      - name: "PostgreSQL"
        proficiency: advanced
        years_used: 6
        confidence: 0.92
    secondary:
      - name: "Docker"
        proficiency: intermediate
        years_used: 3
        confidence: 0.85
      - name: "Kubernetes"
        proficiency: intermediate
        years_used: 2
        confidence: 0.80
    all:
      - name: "Python"                # canonical form
        original_text: "Python"        # as written in resume (may be "python", "Python 3")
        category: language             # language | framework | tool | database | cloud | platform
        sources: ["experience", "skills_section"]

  experience:
    - company:
        name: "Acme Corp"             # canonical name
        original_text: "Acme Corporation"
        normalized: true
        company_id: UUID | null        # matched company record ID
        website: "https://acme.com"
        location:
          city: "San Francisco"
          state: "CA"
          country: "USA"
      role_title: "Senior Software Engineer"
      start_date: "2020-03-01"         # ISO 8601
      end_date: null                   # null = present
      is_current: true
      duration_months: 75
      description: "Led the development of..."
      achievements:
        - text: "Designed and implemented a microservices architecture"
          is_highlighted: true
          technologies: ["Python", "FastAPI", "PostgreSQL"]
        - text: "Reduced API latency by 40%"
          technologies: ["Redis", "GraphQL"]
        - text: "Mentored 4 junior engineers"
      technologies: ["Python", "FastAPI", "PostgreSQL", "Redis", "Docker", "AWS"]
      section_type: experience
      sort_order: 0
      confidence: 0.95

    - company:
        name: "TechStart Inc"
        original_text: "TechStart Inc."
        normalized: true
        company_id: UUID | null
      role_title: "Software Engineer"
      start_date: "2017-06-01"
      end_date: "2020-02-28"
      is_current: false
      duration_months: 32
      description: "Full-stack development..."
      achievements:
        - text: "Built customer-facing web application"
          technologies: ["React", "Node.js", "MongoDB"]
        - text: "Implemented CI/CD pipeline"
          technologies: ["Jenkins", "Docker"]
      technologies: ["React", "Node.js", "MongoDB", "Jenkins", "Docker"]
      section_type: experience
      sort_order: 1
      confidence: 0.92

  projects:
    - name: "Open Source Dashboard"
      url: "https://github.com/janedoe/dashboard"
      description: "An open-source analytics dashboard..."
      technologies: ["React", "D3.js", "Python", "FastAPI"]
      start_date: "2022-01-01"
      end_date: "2023-06-01"
      is_current: false
      highlights:
        - "500+ GitHub stars"
        - "Used by 3 companies in production"
      role: "Creator and maintainer"
      section_type: projects
      sort_order: 0
      confidence: 0.90

  education:
    - institution:
        name: "University of California, Berkeley"
        original_text: "UC Berkeley"
        normalized: true
      degree: "Bachelor of Science"
      degree_original: "B.S."
      field: "Computer Science"
      field_original: "Computer Science"
      start_date: "2013-09-01"
      end_date: "2017-05-31"
      gpa: 3.8
      gpa_max: 4.0
      achievements:
        - "Dean's List"
        - "Teaching Assistant for Data Structures"
      section_type: education
      sort_order: 0
      confidence: 0.98

    - institution:
        name: "Stanford University"
        original_text: "Stanford"
        normalized: true
      degree: "Master of Science"
      degree_original: "M.S."
      field: "Artificial Intelligence"
      field_original: "AI"
      start_date: "2017-09-01"
      end_date: "2019-06-15"
      gpa: null
      achievements: []
      section_type: education
      sort_order: 1
      confidence: 0.95

  certifications:
    - name: "AWS Solutions Architect – Professional"
      issuer: "Amazon Web Services"
      issue_date: "2023-03-15"
      expiration_date: "2026-03-15"
      url: "https://aws.amazon.com/certification/"
      credential_id: "AWS-12345"
      confidence: 0.90

  achievements:
    - text: "Published 3 research papers in peer-reviewed conferences"
      category: publication          # publication | award | patent | language | volunteering
      source_section: experience    # where this was found
    - text: "Awarded 'Engineer of the Year' 2023"
      category: award
      source_section: experience

  languages:
    - language: "English"
      proficiency: native            # native | fluent | advanced | intermediate | basic
    - language: "Spanish"
      proficiency: advanced

  metrics:
    years_of_experience: 9
    total_roles: 2
    total_companies: 2
    total_projects: 1
    total_publications: 3
    total_certifications: 1
    average_tenure_months: 53.5
    has_gaps: false
    most_recent_role: "Senior Software Engineer"
    most_recent_company: "Acme Corp"
    education_level: "Masters"
    top_industries: ["Technology", "Software"]
    target_roles: ["Senior Software Engineer", "Staff Engineer", "Tech Lead"]
    technical_domains: ["Backend Development", "Distributed Systems", "Cloud Infrastructure"]

  extracted_traits:
    primary_skills: ["Python", "TypeScript", "PostgreSQL", "FastAPI", "AWS"]
    secondary_skills: ["Docker", "Kubernetes", "React", "Redis", "GraphQL"]
    inferred_target_roles:
      - "Senior Software Engineer"
      - "Staff Software Engineer"
      - "Tech Lead / Engineering Manager"
    inferred_industries:
      - "Technology"
      - "SaaS"
      - "Cloud Infrastructure"
    inferred_domains:
      - "Backend Engineering"
      - "Distributed Systems"
      - "Cloud Architecture"
```

### Key Design Decisions

| Decision | Rationale |
|----------|-----------|
| Confidence per entity | Enables downstream consumers to weight or ignore low-confidence extractions |
| Original text preserved alongside normalized text | Enables audit trail and AI context with original phrasing |
| Canonical names resolved at normalization time | Avoids downstream systems needing their own normalization |
| Source tracking per skill | Knows whether a skill came from a dedicated skills section vs. extracted from experience |
| Duration computed from dates | Enables analytics (average tenure, gaps) without raw date processing |
| Profile version tracking | Supports re-parsing with improved engine and comparing versions |
| Metadata separated from content | Enables fast metadata queries without loading full profile |
| Flat skill list + primary/secondary categorization | Supports different use cases (matching needs all skills, display needs primary) |

---

## Section 9: Section Detection Strategy

### Two-Pass Architecture

```
Raw text + Layout Marks
       │
       ▼
┌──────────────────────────────────────────────┐
│ Pass 1: Rule-Based Detection (fast)          │
│                                              │
│ Methods:                                     │
│   1. Heading keyword matching                │
│   2. Font/size/style pattern matching        │
│   3. Position/layout analysis                │
│   4. Regular expression section markers      │
│   5. Known section order heuristics          │
│                                              │
│ Output: Section list with confidence scores  │
└──────────────┬───────────────────────────────┘
               │
               ▼
    ┌──────────────────────┐
    │ Confidence ≥ 0.8?    │
    ├──────┬───────────────┘
    │ Yes  │ No
    ▼      ▼
Accept  ┌──────────────────────────────────────┐
        │ Pass 2: AI-Assisted Detection (slow) │
        │                                      │
        │ Methods:                             │
        │   1. LLM-based section classification│
        │   2. Few-shot prompting              │
        │   3. Contextual section boundaries   │
        │                                      │
        │ Output: Section list with AI scores  │
        └──────────────┬───────────────────────┘
                       │
                       ▼
            ┌──────────────────────────┐
            │ Merge & Deduplicate      │
            │ Take highest confidence  │
            │ for each section         │
            └──────────────────────────┘
```

### Rule-Based Section Detection

**Keyword-Based Heading Matching:**

Each section type has a set of known headings across common variants:

```
Summary:
  exact: ["Summary", "Professional Summary", "Profile", "About Me",
          "Professional Profile", "Career Summary", "Qualifications"]
  contains: ["summary", "profile", "about"]
  regex: ^(Professional\s+)?(Summary|Profile|Overview)$

Experience:
  exact: ["Experience", "Work Experience", "Professional Experience",
          "Employment", "Work History", "Career History", "Professional Background"]
  contains: ["experience", "employment", "work history"]
  regex: ^(Work|Professional|Relevant)?\s*(Experience|History|Background)$

Education:
  exact: ["Education", "Academic Background", "Education & Credentials",
          "Educational Qualifications", "Academic Qualifications"]
  contains: ["education", "academic"]
  regex: ^(Education|Academic)\s*(Background|Qualifications|Credentials)?$

Skills:
  exact: ["Skills", "Technical Skills", "Core Competencies", "Technical Expertise",
          "Key Skills", "Areas of Expertise", "Skills & Expertise",
          "Technical Proficiencies", "Languages & Technologies"]
  contains: ["skills", "competencies", "expertise", "proficiencies"]
  regex: ^(Technical|Core|Key|Professional)?\s*(Skills|Competencies|Expertise)$

Projects:
  exact: ["Projects", "Project Experience", "Technical Projects",
          "Open Source", "Open Source Contributions", "Side Projects",
          "Personal Projects"]
  contains: ["project", "open source"]
  regex: ^(Technical|Open.?Source|Personal)?\s*(Projects|Contributions)$

Certifications:
  exact: ["Certifications", "Certificates", "Professional Certifications",
          "Licenses & Certifications", "Credentials"]
  contains: ["certification", "certificate", "credential"]
  regex: ^(Professional\s+)?(Certifications|Certificates|Licenses|Credentials)$

Awards:
  exact: ["Awards", "Honors", "Awards & Honors", "Honors & Awards",
          "Achievements", "Professional Achievements"]
  contains: ["award", "honor", "achievement"]

Publications:
  exact: ["Publications", "Research", "Research Publications",
          "Papers", "Published Works", "Selected Publications"]
  contains: ["publication", "research", "papers"]

Languages:
  exact: ["Languages", "Language Proficiency", "Spoken Languages"]
  contains: ["language"]

Interests:
  exact: ["Interests", "Hobbies", "Activities", "Hobbies & Interests",
          "Volunteering", "Volunteer Experience"]
  contains: ["interest", "hobby", "volunteer"]
```

**Font/Style-Based Detection (PDF):**

```
Algorithm:
  1. Analyze all text blocks for font properties
  2. Cluster font sizes: identify body_font_size and heading_font_sizes
  3. For each text block:
     a. If font_size > body_font_size * 1.3 AND (font is bold OR unique font) → heading candidate
     b. If block is centered AND shorter than 80 chars → heading candidate
     c. If block has different font family from body → heading candidate
  4. For each heading candidate:
     a. Check if text matches known section keywords (keyword matching)
     b. If yes → confirmed section heading with type
     c. If no → mark as "Unknown Section" heading
  5. Section boundary = heading position to next heading position
```

**Style-Based Detection (DOCX):**

```
Algorithm:
  1. Inspect all paragraph styles
  2. Any paragraph with Heading 1/2/3 or custom section style → section heading
  3. If no heading styles used, fall back to font-based detection (same as PDF)
  4. If a paragraph has outline_level set → section heading
```

**Section Order Heuristics:**

When headings are ambiguous, the system uses expected section order:

```
Common resume order:
  1. Contact Info (always first)
  2. Summary / Profile (usually first section)
  3. Skills / Technical Skills
  4. Experience / Work Experience
  5. Projects
  6. Education (can be before experience for recent grads)
  7. Certifications
  8. Publications
  9. Languages
  10. Interests / Volunteering (always last)

The system weights sections by expected position:
  - A heading at position 1 that could be "Summary" or "Experience"
    → Summary (because Summary appears earlier in most resumes)
  - If "Education" appears before "Experience", treat as early-education layout
```

**Custom Section Handling:**

Any heading that does not match a known section type is classified as "Custom" and marked for AI inspection. Common custom sections:

- "Technical Highlights", "Key Achievements" → merge into Summary or Experience
- "Professional Development", "Courses" → merge into Education or Certifications
- "Community Involvement", "Volunteer Work" → separate Volunteering section
- "Conference Talks", "Speaking Engagements" → merge into Publications or Awards

### AI-Assisted Section Detection

When rule-based confidence is below 0.8, the system invokes the LLM for section classification.

**Prompt Design:**

The LLM receives:
1. The raw extracted text (or the ambiguous sections)
2. Known section boundaries from the rule-based pass (even if uncertain)
3. Instructions to classify each block into a canonical section type

```
Prompt template:
  You are a resume section classifier. Given the following text blocks
  from a resume, classify each block into one of these section types:
  
  - summary
  - experience
  - education
  - skills
  - projects
  - certifications
  - publications
  - awards
  - languages
  - volunteering
  - custom (describe what it contains)
  
  Text blocks:
  
  [BLOCK 1]
  ---
  Content: {text}
  Rule-based classification: {type} (confidence: {score})
  Position in document: {ordinal}
  
  [BLOCK 2]
  ...
  
  Respond with JSON:
  {
    "blocks": [
      {
        "block_id": 1,
        "section_type": "experience",
        "confidence": 0.95,
        "reasoning": "Contains job titles, company names, and dates"
      },
      ...
    ]
  }
```

**Confidence Scoring for AI Detection:**

The LLM provides a confidence score per section. The system uses this alongside the rule-based score:

```
final_confidence = max(rule_confidence, ai_confidence * 0.9)
```

Rationale: AI is good at ambiguous cases, but can hallucinate. Weight AI slightly below rule-based for the same numeric score.

### Section Content Attribution

Once sections are identified, content must be attributed:

```
1. Each section heading defines the start of a section
2. The next section heading (or document end) defines the end
3. All text between start and end belongs to that section
4. Multi-paragraph sections are grouped as one section entity
5. Empty sections (heading with no content) are flagged as warnings
```

---

## Section 10: Normalization Strategy

### Skill Normalization

**Problem:** The same skill can appear in dozens of surface forms:
- "Python", "python", "Python 3", "Python3", "py"
- "JavaScript", "Javascript", "JS", "ECMAScript"
- "React", "ReactJS", "React.js", "React JS"
- "Machine Learning", "ML", "machine-learning"
- "PostgreSQL", "Postgres", "psql", "Postgresql"

**Approach: Multi-layer normalization with canonical skill database:**

```
Raw skill text
       │
       ▼
Layer 1: Normalization Pipeline
       │
       ├── 1a. Case normalization: lowercase
       │     "Python" → "python"
       │
       ├── 1b. Whitespace normalization: strip, collapse spaces
       │     "  React   JS  " → "react js"
       │
       ├── 1c. Version stripping: remove trailing version numbers
       │     "Python 3" → "python" (exceptions: "c++", "c#", "react 18")
       │
       ├── 1d. Punctuation stripping: remove common separators
       │     "React.js" → "reactjs" (but keep dots for F#)
       │
       ├── 1e. Alias resolution: lookup table
       │     "js" → "javascript"
       │     "ts" → "typescript"
       │     "reactjs" → "react"
       │     "py" → "python"
       │     "psql" → "postgresql"
       │
       ├── 1f. Fuzzy matching: Levenshtein distance against canonical list
       │     "Javascript" → "JavaScript" (distance 1)
       │     "Typescript" → "TypeScript" (distance 1)
       │     Threshold: distance <= 2 for strings > 5 chars
       │
       ├── 1g. Context-based disambiguation:
       │     "JS" in "JS framework" → "JavaScript"
       │     "JS" in "JSX" → skip (not a skill)
       │
       ▼
Layer 2: Canonical Skill Database
       │
       ├── Pre-built mapping of 5000+ skills
       ├── Stored as reference table (skill_catalog)
       ├── Columns: canonical_name, category, aliases[], parent_skill
       ├── Examples:
       │     canonical_name   category        aliases
       │     ──────────────────────────────────────────
       │     Python           language        ["python", "python 3", "python3", "py"]
       │     JavaScript       language        ["javascript", "js", "ecmascript", "es6"]
       │     TypeScript       language        ["typescript", "ts"]
       │     React            frontend_framework ["react", "reactjs", "react.js"]
       │     PostgreSQL       database        ["postgresql", "postgres", "psql"]
       │     AWS              cloud           ["aws", "amazon web services", "amazon"]
       │
       └── Matching:
             - Exact match first (fastest)
             - Alias match second
             - Fuzzy match third
             - If unmatched after all layers → insert as new skill candidate
               (flagged for human review, added to catalog if verified)

       ▼
Layer 3: Category Classification
       │
       ├── language (Python, JavaScript, Go, Rust)
       ├── frontend_framework (React, Angular, Vue, Svelte)
       ├── backend_framework (Django, FastAPI, Spring, Rails)
       ├── database (PostgreSQL, MongoDB, Redis, Elasticsearch)
       ├── cloud (AWS, GCP, Azure, DigitalOcean)
       ├── devops (Docker, Kubernetes, Terraform, Jenkins)
       ├── tool (Git, Jira, VS Code, Figma)
       ├── methodology (Agile, Scrum, TDD, CI/CD)
       └── domain (Machine Learning, Data Engineering, Security)
```

**Skill Extraction from Experience Sections:**

Skills are not just extracted from the skills section. They are also mined from:

- Experience descriptions: "Built Python microservices with FastAPI"
- Technologies listed per role
- Project descriptions: "Used React and Node.js to build..."
- Tool mentions: "Proficient with Git, Docker, and AWS"

**Extraction patterns:**

```
Pattern 1: Explicit mention
  "Proficient in Python, JavaScript, and TypeScript"
  → Extract: Python, JavaScript, TypeScript

Pattern 2: Role + technology
  "Senior Python Engineer"
  → Extract: Python

Pattern 3: Technology in context
  "Built REST APIs using FastAPI and PostgreSQL"
  → Extract: FastAPI, PostgreSQL

Pattern 4: Tool lists
  "Technologies: Python, Docker, AWS, Terraform"
  → Extract: Python, Docker, AWS, Terraform
```

### Date Normalization

**Problem:** Dates appear in dozens of formats:
- "Mar 2020" → "2020-03-01"
- "March 2020" → "2020-03-01"
- "03/2020" → "2020-03-01"
- "2020-03" → "2020-03-01"
- "Mar 2020 - Present" → start: 2020-03-01, end: null
- "2017-2020" → start: 2017-01-01, end: 2020-12-31
- "Spring 2020" → "2020-04-01" (approximate)
- "Q1 2020" → "2020-01-01" (approximate)
- "May 2020 - Aug 2022" → start: 2020-05-01, end: 2022-08-31

**Approach:**

```
1. Attempt parsing with Python's dateparser library (handles 200+ formats)
2. If dateparser fails, try regex patterns for common resume formats:
   - "MMM YYYY" → first day of month
   - "MM/YYYY" → first day of month
   - "YYYY-MM" → first day of month
   - "YYYY" → January 1 of year
3. If only year is available, default to Jan 1 (start) or Dec 31 (end)
4. If only month/year, default to 1st of month (start) or last day of month (end)
5. "Present", "Current", "Now", "Ongoing" → null end_date, is_current = true
6. For "Season YYYY" (Spring, Summer, Fall, Winter):
   - Spring → April 1
   - Summer → July 1
   - Fall → October 1
   - Winter → January 1
7. Track normalization confidence:
   - Full ISO date → 1.0
   - Month/year → 0.95
   - Year only → 0.85
   - Seasonal → 0.70
   - Ambiguous (e.g., "03/04/2020" could be Mar 4 or Apr 3) → 0.60
8. Validate normalized dates: end >= start, not in future (unless Present)
```

### Company Normalization

**Approach:**

```
1. Extract company name from experience entry
2. Normalize: lowercase, strip punctuation, strip legal suffixes:
   "Acme Corporation, Inc." → "acme corporation"
   "Google LLC" → "google"
3. Fuzzy match against companies table (existing company records)
   - If match found → link to company_id
   - If no match → create new company record with normalized name
4. Track:
   - original_text: "Acme Corporation Inc."
   - normalized_name: "Acme Corp"
   - company_id: UUID of matched/saved record
   - confidence: 0.95 for exact match, 0.85 for fuzzy match
5. Known mappings:
   "Google", "Google Inc", "Google LLC", "Alphabet" → Google
   "Amazon", "Amazon.com", "AWS" → separate companies
   "Microsoft", "Microsoft Corporation" → Microsoft
```

### Education/Degree Normalization

**Common degree name variants:**

| Original | Canonical |
|----------|-----------|
| B.S., BS, BSc, Bachelor of Science, Bachelors | Bachelor of Science |
| B.A., BA, Bachelor of Arts | Bachelor of Arts |
| M.S., MS, MSc, Master of Science, Masters | Master of Science |
| M.B.A., MBA | Master of Business Administration |
| Ph.D., PhD, Doctor of Philosophy | Doctor of Philosophy |
| B.Tech, BTech | Bachelor of Technology |
| M.Tech, MTech | Master of Technology |
| Associate's, A.A., AA | Associate of Arts |
| High School, Diploma | High School Diploma |

**Institution matching:**

```
1. Normalize institution name (lowercase, strip punctuation)
2. Match against known institution database (can be seeded from external source)
3. If no match, flag as "unverified institution"
4. Track: original_text, normalized_name, institution_id (if matched)
```

### Technology Normalization

Follows the same pattern as skills but focused on technologies embedded in experience/project descriptions:

```
1. Extract technology mentions from text using regex + keyword matching
2. Normalize to canonical forms (same as skills)
3. Deduplicate per experience entry
4. Associate technologies with the role where they were used
5. Example:
   "Built APIs with FastAPI and deployed on AWS ECS"
   → technologies: ["FastAPI", "AWS ECS"]
```

---

## Section 11: Profile Extraction Engine

### Purpose

The Profile Extraction Engine sits above section detection and entity extraction. It synthesizes high-level attributes from the extracted entities — attributes that are not directly stated but can be inferred.

### Years of Experience Calculation

```
Algorithm:
  1. Collect all experience entries with valid dates
  2. For each entry, calculate duration:
     - If start and end dates: end_date - start_date
     - If is_current: today - start_date
  3. Remove overlapping periods (if concurrent roles):
     - Keep the longer period, discard the shorter during overlap
  4. Sum all non-overlapping durations
  5. Round to nearest whole year (≥ 6 months rounds up)
  6. Double-check against explicit statement (if resume says "8+ years", use that)
  7. Confidence scoring:
     - All dates fully specified → 0.95
     - Some dates approximate → 0.80
     - No dates at all → cannot compute (null)
```

### Primary Skills Identification

```
Algorithm:
  1. Collect all skills from all sources (skills section + experience + projects)
  2. For each skill, compute a weighted score:
     weight = 0.0
     
     // Source weight
     if skill in skills_section:
         weight += 3.0
     if skill is_highlighted:
         weight += 2.0
     if skill in experience:
         weight += 1.5
     if skill in project:
         weight += 1.0
     
     // Recency weight
     if skill used in most recent role:
         weight *= 1.5
     
     // Frequency weight
     weight *= min(frequency, 5)  // cap at 5 mentions
     
     // Proficiency weight
     if proficiency == "expert": weight *= 2.0
     if proficiency == "advanced": weight *= 1.5
     if proficiency == "intermediate": weight *= 1.0
     if proficiency == "beginner": weight *= 0.5
   
  3. Sort skills by weight descending
  4. Top 3-5 → Primary Skills
  5. Next 5-10 → Secondary Skills
  6. All others → Skills (included but not highlighted)
```

### Target Role Inference

```
Algorithm:
  1. Extract the most recent role title
  2. Extract all previous role titles
  3. Analyze role progression:
     - "Junior Engineer" → "Engineer" → "Senior Engineer"
     - Suggests next role: "Staff Engineer" or "Lead Engineer"
  4. Match role titles to known role taxonomy
  5. Generate ranked list of inferred target roles:
     - Current/Most recent role title → same title (e.g., "Senior Software Engineer")
     - Next seniority level → "Staff Software Engineer"
     - Related roles → "Tech Lead", "Engineering Manager"
  6. For each inferred role, assign confidence:
     - Exact match to recent role → 0.90
     - Next level up → 0.70
     - Related role → 0.50
```

### Industry Focus Inference

```
Algorithm:
  1. Collect all company names from experience
  2. Look up each company's industry (from companies table)
  3. Aggregate industries by frequency
  4. Top industries → inferred industry focus
  5. Also analyze role titles and descriptions for industry keywords:
     - "fintech", "banking", "financial" → Financial Services
     - "healthcare", "health", "medical" → Healthcare
     - "e-commerce", "retail" → E-commerce
  6. Confidence based on:
     - Company industry data availability
     - Number of companies in same industry
     - Keyword signal strength
```

### Technical Domain Identification

```
Algorithm:
  1. Analyze skill categories and technologies used
  2. Map to technical domains:
     - Backend: Python, Java, Go, Node.js, FastAPI, Django
     - Frontend: React, Angular, Vue, TypeScript, CSS
     - Full Stack: Backend + Frontend prominent
     - Data Engineering: Spark, Airflow, ETL, Data Warehousing
     - DevOps/Cloud: Docker, K8s, AWS, Terraform, CI/CD
     - Mobile: iOS, Android, React Native, Flutter
     - Data Science: ML, TensorFlow, PyTorch, NLP, Computer Vision
     - Security: Penetration Testing, SOC, SIEM
  3. Select the top 1-3 domains with most matching skills
  4. Confidence based on matching skill count vs. total skill count
```

### Profile Completeness Score

The engine computes a completeness score (0-100) based on:

| Component | Weight | Maximum Points |
|-----------|--------|----------------|
| Contact info present | 5 | 5 |
| Summary present | 10 | 10 |
| Skills section present | 10 | 10 |
| Experience present with ≥1 entry | 20 | 20 |
| Each experience entry has dates | 5 | 10 (max 2 entries) |
| Each experience entry has achievements | 5 | 10 (max 2 entries) |
| Education present | 10 | 10 |
| Projects present | 10 | 10 |
| Certifications present | 5 | 5 |
| Links present | 5 | 5 |
| Total | 85 | 100 (with 15 bonus) |

Bonus points: LinkedIn link (+5), GitHub link (+5), portfolio link (+5)

---

## Section 12: Validation Engine

### Validation Rules

**Rule 1: Required Sections**

| Section | Severity | Action on Missing |
|---------|----------|-------------------|
| Contact info (name) | error | Cannot process further |
| Experience | error | Resume has no work history |
| Skills | warning | Can extract from experience but suboptimal |
| Education | info | Legitimate for experienced professionals without degrees |
| Summary | info | Optional but advised |

**Rule 2: Date Consistency**

| Check | Rule | Action |
|-------|------|--------|
| Chronological order | Each experience start_date should be before the next role's start_date | Warning |
| End after start | end_date >= start_date for every entry | Error |
| No future dates | end_date <= today (unless Present) | Error |
| No overlap (optional) | Two roles should not overlap unless specified as concurrent | Info |
| Reasonable duration | Duration < 1 month for a role that is not marked as current | Warning |
| Graduation age | Age at graduation >= 15 | Warning (likely data error) |

**Rule 3: Duplicate Skills**

| Detection | Action |
|-----------|--------|
| Same skill appears identically in skills section | Deduplicate (remove duplicate, keep highest proficiency) |
| Skill appears in skills section AND extracted from experience | Keep once, mark as "from both" |
| Conflicting proficiency (expert in skills section, beginner in experience) | Take the higher proficiency, flag as warning |

**Rule 4: Incomplete Entries**

| Entry Type | Required Fields | Action on Missing |
|-----------|----------------|-------------------|
| Experience | company OR role_title | Error — cannot use entry |
| Experience | description or at least 1 achievement | Warning — entry has no detail |
| Education | institution_name | Error — cannot use entry |
| Education | degree | Warning — implied but uncertain |
| Project | name | Error — cannot use entry |
| Skill | name | Error — cannot use entry |

**Rule 5: Malformed Projects**

| Issue | Detection | Action |
|-------|-----------|--------|
| URL is invalid | URL pattern check | Warning, skip URL |
| Description is one line | Length check | Warning, may be incomplete |
| No technologies listed | Count check | Info, may omit tech stack |
| No highlights | Count check | Info, project may be minor |

### Validation Report

```yaml
validation_report:
  overall_status: passed_with_warnings    # passed | passed_with_warnings | failed
  confidence: 0.92

  checks:
    required_sections:
      status: passed
      missing: []
      present: ["contact", "summary", "experience", "education", "skills", "projects"]

    date_consistency:
      status: passed_with_warnings
      issues:
        - severity: warning
          field: "experience[1].start_date"
          message: "Role started 2 months after previous role ended (possible gap)"
          value: {"gap_months": 2}
      errors: []

    duplicate_skills:
      status: passed
      duplicates_removed: 2
      conflicting_proficiency: []

    completeness:
      status: passed
      incomplete_entries: []
      warnings:
        - entry: "experience[0]"
          field: "achievements"
          message: "Only 1 achievement listed for a 3-year role"

    entity_validation:
      status: passed
      invalid_entities: []
      low_confidence:
        - entity: "skill"
          value: "Qatalyst"
          confidence: 0.45
          message: "Unrecognized skill, may be a misspelling or company name"

  summary:
    errors: 0
    warnings: 3
    info: 5
    passed_checks: 5
    failed_checks: 0
```

### Error Handling During Validation

| Error Type | Response |
|-----------|----------|
| Missing name (contact) | Pipeline stops, mark as failed, notify user |
| No experience section | Pipeline completes with warning, profile usable for limited matching |
| All dates invalid | Pipeline completes with low confidence, flag for human review |
| More than 50% low-confidence entities | Flag for AI re-processing or human review |
| Corrupt data (null where required) | Skip entry, continue processing remaining entries |

### Confidence Thresholds

| Level | Score | Meaning |
|-------|-------|---------|
| High | ≥ 0.85 | No AI augmentation needed. Auto-accept. |
| Medium | 0.70 - 0.84 | AI augmentation recommended. Accept with review flag. |
| Low | 0.50 - 0.69 | AI augmentation required. Flag for human review. |
| Critical | < 0.50 | Pipeline failed. User notified to re-upload or correct. |

---

## Section 13: AI Assisted Extraction

### Architecture

```
Low-confidence sections/entities
       │
       ▼
┌──────────────────────────────────────────────┐
│ 1. Trigger Decision                           │
│    - Rule-based confidence < 0.8             │
│    - Rule-based could not classify section   │
│    - Entity extraction produced low scores    │
│    - User requested AI re-processing         │
└──────────────┬───────────────────────────────┘
               │
               ▼
┌──────────────────────────────────────────────┐
│ 2. Context Assembly                           │
│    Assemble prompt with:                     │
│    - Raw text (or section text)              │
│    - Extraction context (format, structure)  │
│    - Previous extraction results             │
│    - Specific extraction instructions        │
└──────────────┬───────────────────────────────┘
               │
               ▼
┌──────────────────────────────────────────────┐
│ 3. Provider Selection                         │
│    Task: section_detection                    │
│    ├─ quality:   GPT-4 / Claude-3.5          │
│    ├─ balanced:  GPT-4o-mini / DeepSeek      │
│    └─ cost:      Ollama (llama3.1:70b)       │
│                                               │
│    Task: entity_extraction                    │
│    ├─ quality:   GPT-4 / Claude-3.5          │
│    ├─ balanced:  GPT-4o-mini / DeepSeek      │
│    └─ cost:      Ollama (mistral:7b)          │
│                                               │
│    Task: normalization                        │
│    ├─ quality:   GPT-4o-mini / DeepSeek      │
│    ├─ balanced:  GPT-4o-mini                 │
│    └─ cost:      Ollama (llama3.1:8b)        │
└──────────────┬───────────────────────────────┘
               │
               ▼
┌──────────────────────────────────────────────┐
│ 4. LLM Call                                   │
│    - Structured output requested (JSON mode)  │
│    - Retry on failure (max 3)                │
│    - Timeout: 30s per call                   │
│    - Streaming to reduce latency             │
└──────────────┬───────────────────────────────┘
               │
               ▼
┌──────────────────────────────────────────────┐
│ 5. Response Parsing                           │
│    - Parse JSON from LLM response            │
│    - Validate JSON schema                   │
│    - Extract confidence scores               │
│    - Map to internal model                   │
└──────────────┬───────────────────────────────┘
               │
               ▼
┌──────────────────────────────────────────────┐
│ 6. Integration                                │
│    - Merge AI results with rule-based results │
│    - For each entity: use higher confidence   │
│    - Flag entities where AI disagrees with    │
│      rules for human review                  │
└──────────────┬───────────────────────────────┘
               │
               ▼
┌──────────────────────────────────────────────┐
│ 7. Agent Run Recording                        │
│    - Record AgentRun (status: completed)      │
│    - Record LLMResponse (prompt, response,    │
│      tokens, cost, latency)                  │
│    - Link to MasterResume for audit           │
└──────────────────────────────────────────────┘
```

### Ollama Integration

**Architecture:**

```
Resume Import Engine
       │
       ├── Rule-based pipeline (fast, no AI)
       │
       └── AI pipeline (slow, Ollama)
              │
              ▼
       Internal Agent API
              │
              ▼
       AgentService → LLMService
              │              │
              │              ▼
              │       LLM Provider Router
              │              │
              │         ┌────┴────┐
              │         │         │
              │         ▼         ▼
              │    Ollama API  OpenAI API
              │    (localhost)  (external)
              │
              ▼
       AgentRun + LLMResponse recorded
```

**Ollama Specifics:**

| Concern | Design |
|---------|--------|
| Connection | `http://localhost:11434/api/generate` or `http://ollama:11434` (Docker) |
| Models | llama3.1:70b (quality), mistral:7b (balanced), nomic-embed-text (embeddings) |
| Timeout | 120s for large documents, 30s for section classification |
| Structured output | Request JSON mode via `"format": "json"` parameter |
| Concurrency | Queue-based: max 2 concurrent Ollama requests per instance |
| Error handling | Timeout → retry with smaller model; Connection refused → fall back to rule-based |
| Health check | `/api/tags` endpoint; if Ollama down, skip AI augmentation |

**Prompt Design for Resume Extraction:**

Each AI task has a dedicated prompt template:

| Task | Template Name | Model | Max Tokens |
|------|--------------|-------|------------|
| Section classification | resume_section_classify | llama3.1:70b | 512 |
| Entity extraction | resume_entity_extract | llama3.1:70b | 2048 |
| Skill normalization | resume_skill_normalize | mistral:7b | 1024 |
| Profile summary generation | resume_summary_generate | llama3.1:70b | 1024 |
| Overall confidence scoring | resume_confidence_score | mistral:7b | 256 |

### Structured Extraction via JSON

The LLM is instructed to return structured JSON matching a defined schema:

```yaml
Extraction response schema:
  {
    "sections": [
      {
        "section_type": "experience",
        "confidence": 0.95,
        "entries": [
          {
            "company": "Acme Corp",
            "role_title": "Senior Engineer",
            "start_date": "2020-03",
            "end_date": null,
            "is_current": true,
            "achievements": [
              "Built distributed system",
              "Led team of 4"
            ],
            "technologies": ["Python", "FastAPI"],
            "confidence": 0.92
          }
        ]
      }
    ],
    "profile": {
      "years_of_experience": 8,
      "primary_skills": ["Python", "TypeScript"],
      "target_roles": ["Senior Software Engineer"],
      "confidence": 0.88
    },
    "metadata": {
      "total_tokens": 1542,
      "model": "llama3.1:70b",
      "extraction_time_ms": 12300
    }
  }
```

**JSON Schema Validation:**

After the LLM response is received, it is validated against a JSON schema:

```
1. Required fields present?
2. Types correct?
3. Confidence scores in range [0, 1]?
4. Dates parseable?
5. No unexpected null fields?
6. If validation fails → retry with more explicit constraints
7. If validation fails 3 times → fall back to rule-only extraction
```

### Confidence Scoring

The system computes an overall confidence score from multiple signals:

```
confidence_factors:
  rule_based_confidence: 0.85     # from rule-based pipeline
  ai_confidence: 0.92              # LLM self-reported confidence
  consistency_score: 0.88          # do results agree across methods?
  validation_score: 0.95           # validation engine result
  
  overall_confidence = weighted_average([
    (rule_based_confidence, 0.3),    # 30% weight
    (ai_confidence, 0.3),            # 30% weight
    (consistency_score, 0.2),        # 20% weight
    (validation_score, 0.2),         # 20% weight
  ])
```

### Fallback Strategies

| Primary | Fallback 1 | Fallback 2 | Fallback 3 |
|---------|-----------|-----------|-----------|
| Ollama Llama 70B | Ollama Mistral 7B | DeepSeek API | Rule-based only |
| OpenRouter (GPT-4o) | Claude 3.5 Sonnet | GPT-4o-mini | DeepSeek |
| Any LLM fails → skip AI augmentation → accept rule-based results | | | |

The system never blocks on AI. If all AI providers are unavailable, the pipeline completes with rule-based results and a degraded confidence score.

---

## Section 14: Resume Versioning

### Version Stages

Each uploaded resume progresses through four version stages:

```
Stage 1: Original File (immutable)
  └─ The exact bytes received from the user
  └─ Stored in MinIO: {user_id}/originals/{file_id}.{ext}
  └─ Never modified

Stage 2: Raw Extracted Text (immutable)
  └─ The raw text extracted from the file (before any AI processing)
  └─ Stored in MinIO: {user_id}/extracted/{file_id}_raw.txt
  └─ Layout metadata stored separately: {user_id}/extracted/{file_id}_layout.json
  └─ Preserves original character encoding and whitespace

Stage 3: Parsed Profile (append-only)
  └─ The structured output of parsing + entity extraction
  └─ Stored in MinIO: {user_id}/parsed/{file_id}_parsed.json
  └─ Contains raw entities BEFORE normalization
  └─ Multiple versions if re-parsed with different engine versions

Stage 4: Normalized Profile (updatable)
  └─ The canonical, normalized resume profile
  └─ Stored in PostgreSQL (domain tables) + MinIO (JSON snapshot)
  └─ Updated when normalization rules change
  └─ Has version_number (increments on re-normalization)
```

### Version History Tracking

```yaml
version_history:
  - version: 1
    date: "2026-06-09T12:00:00Z"
    engine_version: "1.0.0"
    type: initial_import
    source_format: pdf
    changes: null
    status: completed
    confidence: 0.92

  - version: 2
    date: "2026-06-15T08:30:00Z"
    engine_version: "1.1.0"
    type: re_normalize
    source_format: null
    changes: ["improved skill normalization (5 skills updated)",
              "added company matching for 3 companies"]
    status: completed
    confidence: 0.94

  - version: 3
    date: "2026-07-01T14:00:00Z"
    engine_version: "1.2.0"
    type: re_parse
    source_format: pdf
    changes: ["re-parsed with improved section detector",
              "detected 2 new projects missed in v1"]
    status: completed
    confidence: 0.96
```

### Re-processing Triggers

| Trigger | Action | Effect |
|---------|--------|--------|
| Engine version upgrade | Re-normalize all existing profiles | Updates Stage 4, increments version_number |
| User edits profile in UI | Create new normalized version | Stage 4 updated, previous version preserved |
| User uploads new file | Create new MasterResume | New 4-stage pipeline, independent from previous |
| User requests re-parse | Re-run parsing pipeline | Stages 2-4 regenerated, version_number++ |
| Normalization rules updated | Re-normalize (no re-parse) | Stage 4 updated from Stage 3, version_number++ |

### Storage Strategy

| Stage | Storage | Backup | Recovery |
|-------|---------|--------|----------|
| Original file | MinIO | S3 replication | Re-download from S3 |
| Raw text | MinIO + cache in PostgreSQL (TEXT col) | S3 replication | Re-extract from original |
| Parsed JSON | MinIO + cache in PostgreSQL (JSONB col) | S3 replication | Re-parse from raw text |
| Normalized profile | PostgreSQL (domain tables) | DB backup | DB restore + re-normalize from parsed |

---

## Section 15: Storage Architecture

### MinIO (S3-Compatible Object Store)

**Bucket Structure:**

```
resumes/
  {user_id}/
    originals/
      {file_id}.pdf
      {file_id}.docx
    extracted/
      {file_id}_raw.txt
      {file_id}_layout.json
    parsed/
      {file_id}_parsed.json
    normalized/
      {file_id}_normalized.json
    artifacts/
      {file_id}_compiled.pdf         (LaTeX compilation output)
      {file_id}_tesseract_output.txt (OCR output if used)
```

**File Retention:**

| File Type | Retention | Cleanup |
|-----------|-----------|---------|
| Original | Forever | Never (unless user deletes account) |
| Raw extracted text | Forever | Never |
| Parsed JSON | Forever | Never (append-only versions) |
| Normalized JSON | Forever | Preserve previous versions |
| LaTeX compilation artifacts | 30 days | Automated cleanup cron |
| OCR temporary files | 7 days | Automated cleanup cron |

**Lifecycle Policies:**

MinIO bucket lifecycle rules:
- `resumes/` bucket: no expiration (permanent)
- `temp/` bucket: 7-day expiration
- Versioning: enabled for `originals/` prefix

### PostgreSQL Storage (Domain Tables)

The normalized profile maps to existing domain tables in the schema:

| Normalized Profile Field | Schema Table | Notes |
|------------------------|-------------|-------|
| contact.name | users.full_name | If user doesn't already have a name |
| contact.email | users.email | Auth email, not resume email |
| contact.phone | user_profiles | Stored as-is |
| contact.location | user_profiles | city, state, country columns |
| links | user_profiles | linkedin_url, github_url, portfolio_url, website_url |
| summary.text | master_resumes.summary | Stored on the master resume record |
| skills | resume_skills | One row per skill, linked to resume_version |
| experience | resume_experience | One row per experience entry |
| projects | resume_projects | One row per project |
| education | resume_education | One row per education entry |
| certifications | resume_skills | Stored as skills with certification metadata |
| publications | resume_sections | Stored in a publications section |
| languages | resume_skills | Stored as skills with language category |
| metrics | user_profiles | years_of_experience, target_role, etc. |

### Metadata Storage

Metadata about the import process is stored alongside the MasterResume record:

| MasterResume Field | Purpose |
|-------------------|---------|
| parsing_status | Current state in the pipeline |
| parsed_at | Timestamp of last successful parse |
| parsing_error | Error message if pipeline failed |
| name | User-provided name for this resume |
| title | Inferred target role |
| summary | Professional summary |
| is_default | Whether this is the default resume |

### Version History Storage

The `resume_version_history` table tracks all changes to a resume:

| Column | Value |
|--------|-------|
| resume_version_id | FK to resume_versions.id |
| previous_status | "normalized" |
| new_status | "re_normalized" |
| change_reason | "engine_upgrade_v1.1.0" |
| confidence | 0.94 |
| metadata_json | {"engine_version": "1.1.0", "changes": [...]} |
| created_by | "system" |

### Data Flow Summary

```
User upload → MinIO (originals)
                   │
                   ▼
            Extraction Pipeline
                   │
                   ├→ MinIO (extracted/raw text)
                   ├→ MinIO (extracted/layout)
                   │
                   ▼
            Parsing Pipeline
                   │
                   ├→ MinIO (parsed/JSON)
                   │
                   ▼
            Normalization Pipeline
                   │
                   ├→ MinIO (normalized/JSON)
                   │
                   ▼
            PostgreSQL Domain Tables
                   │
                   ├→ master_resumes (summary, metadata)
                   ├→ resume_sections (section content)
                   ├→ resume_experience (experience entries)
                   ├→ resume_projects (project entries)
                   ├→ resume_education (education entries)
                   ├→ resume_skills (skills and certifications)
                   └→ resume_version_history (version audit trail)
```

---

## Section 16: Error Recovery

### Error Classification

| Severity | Description | User Impact |
|----------|-------------|-------------|
| Critical | Pipeline cannot proceed | Resume not imported. User must re-upload. |
| Error | Significant data loss but partial success | Resume imported with gaps. User must correct. |
| Warning | Minor data quality issue | Resume imported. Non-blocking notification. |
| Info | Informational only | No action needed. |

### Error Handling by Scenario

**Corrupt PDF:**

```
Detection:
  - PyMuPDF raises an exception on open
  - Page count = 0
  - Text extraction returns < 50 characters

Recovery:
  1. Try pdfplumber as fallback (handles some corrupted PDFs)
  2. Try pdfminer.six as second fallback
  3. If all fail:
     - Severity: Critical
     - Message: "The PDF file appears to be corrupt or damaged.
       Please re-upload or try a different file format."
     - Store original in quarantine bucket for analysis
     - Set MasterResume.status = "failed"
     - Notify user
```

**Broken DOCX:**

```
Detection:
  - python-docx raises an exception on open
  - ZIP extraction fails
  - XML parsing fails

Recovery:
  1. Try to repair via lxml (recover broken XML)
  2. Try Apache Tika as fallback (handles many broken formats)
  3. Try Pandoc conversion to plain text
  4. If all fail:
     - Severity: Critical
     - Message: "The DOCX file could not be parsed. It may be
       corrupted or created with incompatible software."
     - Store original in quarantine bucket
     - Set MasterResume.status = "failed"
     - Notify user
```

**Incomplete LaTeX Project:**

```
Detection:
  - Main file found but referenced .tex file(s) missing
  - Image files missing
  - .cls or .sty file missing

Recovery:
  1. Log all missing files
  2. Attempt compilation without missing files (nonstopmode)
  3. If compilation fails:
     - Skip missing includes, continue with what's available
     - Severity: Warning
     - Message: "Your LaTeX project references files that were not
       included: [list]. These sections may be missing from your resume."
  4. If no main file found:
     - Severity: Error
     - Message: "Could not identify the main .tex file in your project."
     - Suggest uploading a single .tex file or a complete ZIP
```

**Missing Files in Multi-file Upload:**

```
Detection:
  - User uploaded multiple files but required dependencies missing
  - Graph resolution finds unresolved nodes

Recovery:
  1. Present user with list of missing files
  2. Provide option to upload missing files
  3. If user continues without missing files:
     - Extract what's available from partial content
     - Severity: Warning
     - Message: "Missing files: [list]. Resume may be incomplete."
```

**Malformed Data (within extracted content):**

```
Detection:
  - Date parsing fails for all dates
  - Experience entries have no company or role title
  - Skills section is empty
  - All entities have low confidence

Recovery:
  1. For date failures: flag dates as "unparsed", use null
  2. For incomplete entries: include entry with null fields
  3. For empty sections: mark section as "detected but empty"
  4. For low confidence:
     - Severity depends on extent
     - If > 50% of entities are low confidence → trigger AI re-extraction
     - If AI also fails → flag for human review
     - Message: "Some information could not be extracted with high
       confidence. You may want to review and correct the parsed resume."
```

**Low Confidence Extraction (System-wide):**

```
Detection:
  - Overall profile confidence < 0.7

Recovery:
  1. Immediately queue for AI-assisted re-extraction
  2. If AI raises confidence to ≥ 0.85 → accept
  3. If AI raises confidence to ≥ 0.70 → accept with flag
  4. If AI cannot improve → flag for human review
  5. Human reviewer sees side-by-side comparison (original → parsed)
  6. Reviewer can correct individual fields or reject the entire parse

  Severity: Warning
  Message: "The system was unable to parse this resume with high
  confidence. A human review has been requested."
```

**Virus Detection:**

```
Detection:
  - ClamAV returns "infected" or "suspicious"

Recovery:
  1. Immediately reject the upload
  2. Do not store the original file in primary storage
  3. Store file in quarantine bucket for security team analysis
  4. Severity: Critical
  5. Message: "The uploaded file was flagged by our security scanner.
     Please upload a clean file."
  6. Log: security incident log with user_id, filename, timestamp
```

**Unexpected Format:**

```
Detection:
  - File is PDF but magic bytes indicate ZIP (mismatch)
  - File extension is .pdf but content is actually HTML
  - File is not a supported format

Recovery:
  1. If magic bytes and extension mismatch:
     - Trust magic bytes over extension
     - Severity: Warning
     - Message: "The file extension does not match the actual file format.
       Processed as {detected_format}."
  2. If not a supported format:
     - Severity: Error
     - Message: "Unsupported file format. Supported formats:
       PDF, DOCX, ZIP (Overleaf), and LaTeX (.tex)."
     - Provide conversion suggestions
```

### Error Logging and Monitoring

```
All errors (regardless of severity) are logged to:

  1. Application log (structured JSON):
     {
       "event": "resume_import_error",
       "user_id": "...",
       "file_id": "...",
       "error_type": "corrupt_pdf",
       "severity": "critical",
       "message": "...",
       "stack_trace": "...",
       "timestamp": "...",
       "elapsed_ms": 1234
     }

  2. MasterResume record:
     - parsing_status = "failed"
     - parsing_error = error message (user-facing)

  3. Metrics counter (for dashboard):
     - resume_import_errors_total{type="corrupt_pdf"} += 1

  4. If error is critical → alert on-call engineer via
     configured notification channel
```

### Retry Strategy

| Scenario | Max Retries | Cooldown | Backoff |
|----------|-------------|----------|---------|
| LLM call timeout | 3 | 2s | Exponential |
| LLM call rate limited | 3 | 30s | Fixed |
| Ollama unavailable | 2 | 10s | Exponential |
| PDF extraction failure | 2 | 1s | None (different tool) |
| Network error (MinIO) | 3 | 2s | Exponential |
| General transient error | 2 | 5s | Exponential |

---

## Section 17: Open Source Tooling

### Tool Comparison

**PDF Extraction:**

| Tool | Text Quality | Layout | Tables | Speed | OCR | License | Recommendation |
|------|-------------|--------|--------|-------|-----|---------|---------------|
| PyMuPDF (fitz) | Excellent | Excellent | Good | Fastest | No | AGPL/Commercial | **Primary** |
| pdfplumber | Good | Good | Best | Moderate | No | MIT | Table extraction fallback |
| pdfminer.six | Good | Good | Poor | Slow | No | MIT | Corrupted PDF fallback |
| Apache Tika | Moderate | Poor | Good | Slow | Limited | Apache 2.0 | General fallback |
| Unstructured | Good | Good | Good | Slow | Yes | Apache 2.0 | Multi-format pipeline |
| OCRmyPDF | N/A | N/A | N/A | Slow | Yes | GPL v3 | OCR pre-processing |
| Tesseract | Good (OCR) | Good | N/A | Slow | Yes | Apache 2.0 | OCR engine |

**Recommendation:** PyMuPDF as primary, pdfplumber for table-heavy docs, Tesseract for scanned PDFs.

**DOCX Extraction:**

| Tool | Text | Formatting | Tables | Headers | License | Recommendation |
|------|------|-----------|--------|---------|---------|---------------|
| python-docx | Excellent | Excellent | Good | Limited | MIT | **Primary** |
| lxml | Excellent (raw XML) | Full access | Full access | Full access | BSD | Hyperlink/header extraction |
| Unstructured | Excellent | Good | Good | Good | Apache 2.0 | Alternative pipeline |
| Apache Tika | Good | Poor | Good | Limited | Apache 2.0 | Fallback |
| Pandoc | Good (→ md) | Lossy | Good | Lost | GPL v2 | Quick markdown conversion |

**Recommendation:** python-docx as primary, lxml for advanced XML-level extraction.

**LaTeX Processing:**

| Tool | Parsing | Compilation | Section Detection | License | Recommendation |
|------|---------|-------------|-------------------|---------|---------------|
| TexSoup | Excellent | No | Good | BSD | **LaTeX AST parsing** |
| Pandoc | Good | No | Good | GPL v2 | LaTeX → markdown conversion |
| latexmk (TeX Live) | N/A | Excellent | N/A | GPL v2 | **Compilation** |
| Detex | Good | No | Poor | MIT | Plain text extraction |
| Plastex | Good | Partial | Moderate | GPL v2 | Alternative to full compilation |

**Recommendation:** TexSoup for AST parsing, Pandoc for fast extraction, TeX Live Docker for compilation.

**AI/LLM Tools:**

| Tool | Hosting | Models | JSON Mode | Speed | License | Recommendation |
|------|---------|--------|-----------|-------|---------|---------------|
| Ollama | Self-hosted | Any local | Yes | Moderate | MIT | **Primary AI provider** |
| vLLM | Self-hosted | Any | Yes | Fast | Apache 2.0 | High-throughput alternative |
| LocalAI | Self-hosted | Any | Yes | Moderate | MIT | OpenAI API compatible |
| llama.cpp | Self-hosted | Any GGUF | Limited | Fast | MIT | Lightweight inference |

**Recommendation:** Ollama as primary self-hosted LLM provider.

**Other Tools:**

| Tool | Purpose | License | Recommendation |
|------|---------|---------|---------------|
| ClamAV | Virus scanning | GPL v2 | **Required** for production |
| Tesseract | OCR | Apache 2.0 | **Required** for scanned PDFs |
| dateparser | Flexible date parsing | BSD | **Date normalization** |
| pandoc | Universal document converter | GPL v2 | **LaTeX/markdown bridge** |
| wkhtmltopdf | HTML→PDF conversion | LGPL v3 | Future: HTML resume support |
| Unstructured | Unified document parsing | Apache 2.0 | **Multi-format pipeline fallback** |
| beautifulsoup4 | HTML parsing | MIT | Future: HTML resume support |
| more_itertools | Batch/chunk utilities | MIT | Bulk processing |
| pydantic | Data validation | MIT | **Schema validation** for normalized model |

### Recommended Stack

| Layer | Primary Tool | Secondary Tool | Fallback |
|-------|-------------|---------------|----------|
| PDF extraction | PyMuPDF | pdfplumber | pdfminer.six |
| DOCX extraction | python-docx | lxml | Apache Tika |
| LaTeX parsing | TexSoup | Pandoc | Detex |
| LaTeX compilation | latexmk (TeX Live) | — | Skip compilation → TexSoup |
| OCR | Tesseract | OCRmyPDF | — |
| AI extraction | Ollama | — | Rule-based only |
| Virus scanning | ClamAV | — | — |
| Date parsing | dateparser | Custom regex | — |
| Object storage | MinIO | — | — |
| Schema validation | Pydantic | — | — |

---

## Section 18: Testing Strategy

### Test Categories

| Category | Focus | Count (Target) | Runtime |
|----------|-------|---------------|---------|
| Unit tests | Individual extraction functions | 200+ | < 1ms each |
| Format tests | PDF, DOCX, LaTeX per format | 50+ per format | < 5s each |
| Section detection | Known section patterns | 100+ | < 1s each |
| Normalization | Skill, date, company normalization | 150+ | < 100ms each |
| Integration | Full pipeline on sample resumes | 50+ | < 30s each |
| AI-assisted | LLM extraction quality | 20+ | < 60s each |
| Edge cases | Corrupt files, weird formats | 50+ | < 5s each |
| Load tests | Batch processing throughput | 5+ | < 5min each |

### Unit Tests

```yaml
test_groups:
  text_extraction:
    - test_pymupdf_extracts_text_from_pdf
    - test_pdfplumber_extracts_tables
    - test_python_docx_extracts_paragraphs
    - test_docx_hyperlinks_are_extracted
    - test_texsoup_parses_latex_structure
    - test_ocr_fallback_on_scanned_pdf

  section_detection:
    - test_known_section_heading_is_detected
    - test_font_based_heading_detection
    - test_unknown_heading_is_custom_section
    - test_empty_section_is_flagged
    - test_section_boundary_is_correct
    - test_section_order_is_detected

  entity_extraction:
    - test_skill_from_text
    - test_date_formats
    - test_company_name_extraction
    - test_role_title_extraction
    - test_link_extraction
    - test_email_extraction

  normalization:
    - test_skill_normalization_exact
    - test_skill_normalization_alias
    - test_skill_normalization_fuzzy
    - test_date_normalization_iso
    - test_date_normalization_relative
    - test_company_normalization
    - test_degree_normalization
    
  validation:
    - test_required_sections_check
    - test_date_consistency_check
    - test_duplicate_skill_detection
    - test_incomplete_entry_detection
    - test_confidence_scoring
```

### Resume Sample Repository

A curated set of test resumes covering:

```
samples/
  pdf/
    simple_one_column.pdf       # Basic chronological resume
    multi_column.pdf            # Two-column layout
    modern_design.pdf           # Graphic design resume (tricky)
    scanned.pdf                 # Scanned document (image-based)
    ats_optimized.pdf           # ATS-friendly simple format
    academic_cv.pdf             # Multi-page academic CV
    no_sections.pdf             # Plain text, no clear headings
    encrypted.pdf               # Password-protected (should fail)
    corrupt.pdf                 # Deliberately corrupt (should fail gracefully)
    tables.pdf                  # Heavy table usage for layout

  docx/
    simple.docx                 # Basic resume with heading styles
    custom_styles.docx          # Custom style names, no heading styles
    table_layout.docx           # Table-based layout
    inline_headings.docx        # Section headings in body style, bolded
    with_track_changes.docx     # Document with track changes
    hyperlinks.docx             # Resume with many hyperlinks/URLs

  latex/
    moderncv/                   # ModernCV template project
    awesome_cv/                 # Awesome-CV template
    simple_article/             # Simple LaTeX with article class
    custom_template/            # Custom document class
    overleaf_export.zip         # Full Overleaf export
    multi_file_project/         # Multiple .tex files with includes

  edge_cases/
    empty.pdf                   # Zero-page PDF
    blank.docx                  # Empty DOCX
    invalid_zip.zip             # Corrupted ZIP file
    wrong_extension.pdf         # Actually a PNG renamed to .pdf
    huge_file.pdf               # 50MB PDF (should be rejected)
    no_tex_files.zip            # ZIP without any .tex files
    only_images.pdf             # Image-only PDF (scanned book)
    single_char.pdf             # PDF with one character
```

### Extraction Accuracy Tests

```yaml
test_accuracy:
  method:
    - For each test resume, create a "ground truth" JSON manually
    - Run extraction pipeline
    - Compare extracted output to ground truth
    - Metrics:
      - Text accuracy: % of characters correctly extracted
      - Section accuracy: % of sections correctly identified and bounded
      - Entity accuracy: % of entities correctly extracted
      - Normalization accuracy: % of entities correctly normalized

  thresholds:
    - PDF text accuracy: ≥ 95%
    - DOCX text accuracy: ≥ 98%
    - LaTeX text accuracy: ≥ 95%
    - Section detection recall: ≥ 90%
    - Section detection precision: ≥ 85%
    - Skill extraction recall: ≥ 85%
    - Date parsing accuracy: ≥ 98%
```

### Edge Case Tests

```
Corrupt file handling:
  ✓ Empty file → graceful rejection
  ✓ Partially downloaded file → detection and rejection
  ✓ Wrong file type → format detection and correction or rejection
  ✓ Encrypted file → password protection detection and rejection

Encoding issues:
  ✓ UTF-8 BOM
  ✓ Latin-1 encoded text
  ✓ Mixed encodings within file (rare but possible)
  ✓ Emojis and special characters

Unusual content:
  ✓ Single-page vs. multi-page resumes
  ✓ No phone number
  ✓ No email address
  ✓ Non-standard section names
  ✓ Multiple sections of the same type (e.g., two "Experience" sections)
  ✓ Resume entirely in a table
  ✓ Resume with only bullet points (no paragraph text)
  ✓ Resume with graphics/icons

Timing/Performance:
  ✓ 1 concurrent upload
  ✓ 10 concurrent uploads
  ✓ 50 concurrent uploads
  ✓ File processing within timeout limits
  ✓ Memory usage under 500MB per file
```

### Test Automation

```
Framework: pytest + pytest-asyncio

CI Pipeline (GitHub Actions):
  1. Unit tests (all formats) — 2 min
  2. Format extraction tests — 5 min
  3. Section detection tests — 2 min
  4. Normalization tests — 1 min
  5. Integration tests (sample set) — 10 min
  6. Edge case tests — 3 min
  7. Accuracy regression check — 5 min
     - Fails if any accuracy metric drops below threshold
```

---

## Section 19: Scalability Review

### Assumptions

| Parameter | Value | Basis |
|-----------|-------|-------|
| Total users | 100,000 | SaaS V1 target |
| Resumes per user | 3 (active) + 10 (historical) | Typical job search period |
| Total resume versions | 1,300,000 | ~13 per user × versions |
| Monthly active uploads | 50,000 | 50% of users upload per month |
| Peak uploads per hour | 500 | ~2× average hourly rate |
| Average file size | 2MB (PDF), 1MB (DOCX), 5MB (LaTeX ZIP) | Empirical estimate |
| Text extraction speed | 200ms (PDF), 100ms (DOCX), 2s (LaTeX compile) | Per file |
| AI extraction speed | 10-30s (if AI needed) | On ~30% of files |
| Storage per resume (all versions) | ~10MB | Original + extracted + parsed + normalized |

### Performance Analysis

**Upload Pipeline:**

| Component | Latency | Throughput | Bottleneck |
|-----------|---------|------------|------------|
| File validation | < 50ms | 10,000/min | Disk I/O |
| Virus scan | < 2s | 500/min | CPU (ClamAV) |
| Type detection | < 10ms | 50,000/min | None |
| Metadata capture | < 5ms | 100,000/min | None |
| MinIO upload | < 1s (2MB) | 500/min | Network I/O |

**Extraction Pipeline:**

| Format | Average Time | P99 Time | Notes |
|--------|-------------|----------|-------|
| PDF (digital) | 200ms | 1s | PyMuPDF is fast |
| PDF (scanned) | 5s | 15s | OCR is slow |
| DOCX | 100ms | 500ms | python-docx is fast |
| LaTeX (compile) | 5s | 30s | TeX Live startup dominates |
| LaTeX (no compile) | 500ms | 2s | TexSoup only |

**AI Pipeline:**

| Task | Average Time | P99 Time | Notes |
|------|-------------|----------|-------|
| Section classification (Ollama 70B) | 5s | 15s | ~500 tokens |
| Entity extraction (Ollama 70B) | 15s | 30s | ~2000 tokens |
| Full AI extraction | 25s | 60s | Multiple calls |

### Scaling Strategy

**Vertical Scaling (Initial):**

| Resource | Single Node Requirement | Notes |
|----------|------------------------|-------|
| CPU | 8 cores | Extraction is CPU-bound (OCR, PyMuPDF) |
| RAM | 32GB | 16GB reserved for Ollama, 16GB for extraction |
| Disk | 500GB SSD | 100TB object storage (MinIO) on separate volume |
| GPU | Optional (8GB VRAM) | Speeds up Ollama inference 3-5× |
| Network | 1Gbps | Upload bandwidth |

**Horizontal Scaling (Future):**

```
            ┌──────────────┐
            │   Load Balancer  │
            └────────┬───────┘
                     │
    ┌────────────────┼────────────────┐
    │                │                │
    ▼                ▼                ▼
┌──────────┐  ┌──────────┐  ┌──────────┐
│ Upload   │  │ Upload   │  │ Upload   │
│ Worker 1 │  │ Worker 2 │  │ Worker N │
└────┬─────┘  └────┬─────┘  └────┬─────┘
     │              │              │
     └──────────────┼──────────────┘
                    │
                    ▼
            ┌──────────────┐
            │  Task Queue   │
            │  (Redis/RabbitMQ) │
            └──────────────┘
                    │
    ┌───────────────┼───────────────┐
    │               │               │
    ▼               ▼               ▼
┌──────────┐  ┌──────────┐  ┌──────────┐
│Extract   │  │Extract   │  │Extract   │
│Worker 1  │  │Worker 2  │  │Worker N  │
│(PDF/DOCX)│  │(PDF/DOCX)│  │(PDF/DOCX)│
└────┬─────┘  └────┬─────┘  └────┬─────┘
     │              │              │
     └──────────────┼──────────────┘
                    │
                    ▼
            ┌──────────────┐
            │ Normalizer    │
            │ (Single,      │
            │  stateful)    │
            └──────┬───────┘
                   │
                   ▼
            ┌──────────────┐
            │ AI Workers    │
            │ (Ollama pool) │
            │ 2-4 instances │
            └──────┬───────┘
                   │
                   ▼
            ┌──────────────┐
            │  PostgreSQL   │
            │  + MinIO      │
            └──────────────┘
```

**Caching Strategy:**

| Cache | What | TTL | Size (est.) | Benefit |
|-------|------|-----|-------------|---------|
| Skill catalog | Canonical skill names | 1 hour | 5MB (5000 skills) | Avoids DB lookup per skill |
| Company index | Company name → ID | 1 hour | 50MB (1M companies) | Fast company matching |
| Section keywords | Known section headings | Forever (static) | 10KB | Head-start for regex |
| LLM response cache | Full AI extraction results | 7 days | Variable | Re-parsing same file is free |
| Compiled LaTeX | Compiled PDF per .tex | 30 days | Variable | Avoids re-compilation |

**Estimated Throughput with Scaling:**

| Setup | Uploads/Hour | Extraction/Hour | AI/Hour | Daily Capacity |
|-------|-------------|----------------|---------|---------------|
| Single node, no GPU | 500 | 3,000 (PDF) | 120 (AI 70B) | 2,000 files |
| Single node + GPU | 500 | 3,000 (PDF) | 600 (AI 70B) | 5,000 files |
| 3 extract + 2 AI workers | 1,500 | 9,000 | 1,200 | 20,000 files |
| 10 extract + 5 AI workers | 5,000 | 30,000 | 3,000 | 60,000 files |

For 50,000 monthly uploads with single node + GPU:
- Daily uploads: ~1,667 (assuming 30 day month)
- Hourly peak: ~200 (assuming uneven distribution)
- Single node + GPU can handle ~2,000 files/day → comfortable headroom

### Storage Estimates

| Data Type | Per Resume | 1.3M Resumes | 3 Years |
|-----------|-----------|-------------|---------|
| Original file (MinIO) | 2.5 MB avg | 3.25 TB | 9.75 TB |
| Extracted text (MinIO) | 0.1 MB | 130 GB | 390 GB |
| Parsed JSON (MinIO) | 0.5 MB | 650 GB | 1.95 TB |
| Normalized JSON (MinIO) | 0.3 MB | 390 GB | 1.17 TB |
| Database (PostgreSQL) | 0.5 MB | 650 GB | 1.95 TB |
| **Total** | **3.9 MB** | **~5 TB** | **~15 TB** |

**Storage Recommendations:**

| Component | Initial | 1 Year | 3 Year | Strategy |
|-----------|---------|--------|--------|----------|
| MinIO (object) | 5 TB | 15 TB | 20 TB | S3 lifecycle → Glacier after 1 year |
| PostgreSQL | 500 GB | 1 TB | 2 TB | Partition resume_version_history by month |
| Temp/artifacts | 100 GB | 200 GB | 200 GB | 30-day TTL cleanup cron |

### Parallel Processing

| Scenario | Strategy | Chunk Size | Max Concurrency |
|----------|----------|------------|-----------------|
| User batch upload | Process each file independently | 1 file | 5 per user |
| System re-parse | Queue all files, N workers pick up | 1 file | Num workers |
| AI extraction | Queue low-confidence files, AI workers consume | 1 file | 2 (Ollama) or num GPUs |
| LaTeX compilation | Compile one project per worker | 1 project | 3 (limited by Docker image size) |

---

## Section 20: Final Recommendations

### Architecture Decisions

| Decision | Choice | Rationale | Risk | Mitigation |
|----------|--------|-----------|------|------------|
| Primary PDF tool | PyMuPDF | Best text+layout quality, fastest speed | AGPL license for commercial use | Use with AGPL compliance or buy commercial license |
| Primary DOCX tool | python-docx | Native Python, full document access | Limited hyperlink support | Supplement with lxml for XML-level access |
| LaTeX compilation | TeX Live in Docker | Best fidelity, handles all templates | 2GB Docker image | Cache image, only load when needed |
| AI provider | Ollama | Self-hosted, no vendor lock-in, privacy | Lower quality than GPT-4 | Offer optional API-based fallback (OpenAI, Anthropic) |
| Section detection | Two-pass (rule + AI) | Speed for simple cases, accuracy for complex | More code to maintain | Clear interface between passes |
| Normalization | Multi-layer pipeline | Captures all variants, graceful fallback | Complex to maintain | Unit tests for all normalization layers |
| Storage | MinIO + PostgreSQL | No vendor lock-in, S3 compatible | Operational overhead | Managed MinIO (or use S3 directly if allowed) |
| Validation | After extraction | Catches errors before persistence | User sees errors after wait | Shorter timeout for validation-only path |
| Error recovery | Graceful degradation | Partial results better than nothing | Incomplete data in system | Confidence score as user-facing quality signal |

### Risk Assessment

| Risk | Probability | Impact | Mitigation |
|------|------------|--------|------------|
| OCR misreads scanned PDF | Medium | Medium | Confidence scoring + AI validation |
| LLM hallucinates entities | Low | High | Strict JSON schema validation + confidence thresholds |
| LaTeX compilation fails | High | Medium | Multiple fallback paths (Pandoc, TexSoup, regex) |
| Unsupported PDF encoding | Medium | Low | Multiple extraction tools, catch and retry |
| Skill normalization misses new tech | Medium | Low | Auto-detect and catalog, flag for human review |
| Section detection fails for unusual layout | Medium | Medium | AI fallback covers rule-based misses |
| Upload abuse (large files, DDoS) | Low | High | Rate limiting, file size limits, concurrent upload caps |
| MinIO outage | Low | High | Retry queue, graceful degradation (queue and retry) |

### Production Checklist

- [ ] ClamAV installed and configured for on-access scanning
- [ ] MinIO deployed with versioning enabled and lifecycle policies
- [ ] TeX Live Docker image built and cached
- [ ] Ollama deployed with required models (llama3.1:70b, mistral:7b)
- [ ] Rate limiting configured for upload endpoint
- [ ] File size and format validation in place
- [ ] Virus scanning enabled and logging to security log
- [ ] Extraction workers configured with appropriate concurrency limits
- [ ] AI extraction workers configured with Ollama connection pool
- [ ] All temporary file cleanup crons configured
- [ ] Monitoring dashboards created (upload rate, success rate, error rate, latency)
- [ ] Alert on: critical error rate > 5%, any virus detection, any P99 extraction > 60s
- [ ] Confidence thresholds configured per deployment environment
- [ ] Fallback AI providers configured (even if just rule-based)
- [ ] Test suite passing on CI with accuracy thresholds
- [ ] All error messages localized (if applicable)

### Future Improvements

| Feature | Priority | Description | Timeline |
|---------|----------|-------------|----------|
| HTML resume support | Medium | Parse HTML/CSS resumes, extract from rendered DOM | V1.2 |
| Image-only resume (JPEG, PNG) | Medium | OCR-only pipeline for image format uploads | V1.2 |
| Multi-language resume detection | Medium | Auto-detect and route to language-specific normalization | V1.3 |
| Incremental parsing | Low | Parse individual sections (not full re-parse) on user edit | V1.3 |
| Resume quality score | Medium | Beyond confidence: how complete/well-structured is the resume? | V2.0 |
| PDF/A compliance check | Low | Verify long-term archival format for government/enterprise users | V2.0 |
| Batch import with mapping | Medium | Import CSV with resume-to-job mapping for bulk applications | V2.0 |
| Self-learning normalization | Low | Learn new skill aliases from user corrections over time | V2.1 |
| AI model fine-tuning | Low | Fine-tune small models on resume extraction for speed + accuracy | V3.0 |
| Real-time collaboration parsing | Low | Parse as user types in the web-based resume editor | V3.0 |

---

*End of Resume Import & Normalization Engine Architecture (v1.0)*
