# Resume Tailoring Engine Architecture
## AI-Powered Job Search Operating System

**Document Type:** Architecture Specification
**Version:** 1.0
**Status:** Draft
**Precedes:** Implementation of tailoring pipeline, analyzers, optimizers, validators, and generators

---

## Table of Contents

1. [System Overview](#section-1-system-overview)
2. [Project Structure](#section-2-project-structure)
3. [Tailoring Pipeline](#section-3-tailoring-pipeline)
4. [Job Description Analyzer](#section-4-job-description-analyzer)
5. [Resume Analyzer](#section-5-resume-analyzer)
6. [Gap Analysis Engine](#section-6-gap-analysis-engine)
7. [Tailoring Strategy Engine](#section-7-tailoring-strategy-engine)
8. [Safe Modification Rules](#section-8-safe-modification-rules)
9. [Prohibited Modification Rules](#section-9-prohibited-modification-rules)
10. [Resume Optimization Engine](#section-10-resume-optimization-engine)
11. [Keyword Optimization Engine](#section-11-keyword-optimization-engine)
12. [AI Assisted Tailoring](#section-12-ai-assisted-tailoring)
13. [Validation Engine](#section-13-validation-engine)
14. [Resume Versioning](#section-14-resume-versioning)
15. [LaTeX Generation Strategy](#section-15-latex-generation-strategy)
16. [Change Log System](#section-16-change-log-system)
17. [Quality Scoring](#section-17-quality-scoring)
18. [Testing Strategy](#section-18-testing-strategy)
19. [Scalability Review](#section-19-scalability-review)
20. [Final Recommendations](#section-20-final-recommendations)

---

## SECTION 1: SYSTEM OVERVIEW

### 1.1 Purpose

The Resume Tailoring Engine is the core intelligence layer that transforms a user's master resume into a job-specific optimized version. It analyzes both the resume and the target job description, identifies gaps and opportunities, and produces a tailored resume that maximizes ATS compatibility while preserving factual accuracy.

Unlike generic resume builders, this engine understands the semantic relationship between resume content and job requirements. It optimizes for both human reviewers (recruiters, hiring managers) and automated ATS systems. Every modification is tracked, validated, and reversible.

### 1.2 Responsibilities

- **Job Understanding:** Parse and analyze job descriptions to extract requirements, preferred qualifications, keywords, and role context
- **Resume Understanding:** Parse the master resume into a structured, sectioned representation with all factual assertions cataloged
- **Gap Analysis:** Compare resume content against job requirements to identify missing skills, keywords, and experience areas
- **Strategy Selection:** Determine the optimal tailoring approach based on gap severity, resume strength, and role requirements
- **Safe Modification:** Apply modifications only within defined safe boundaries (never invent facts, never change dates, never change company names)
- **Content Generation:** Rewrite bullets, reorder sections, emphasize relevant experience, integrate keywords
- **Validation:** Verify all modifications against prohibited rules to ensure factual integrity
- **Versioning:** Create a new, immutable resume version with complete change tracking
- **Quality Scoring:** Evaluate the tailored resume against the job description for keyword coverage, ATS compatibility, and readability

### 1.3 Inputs

| Input | Source | Format | Cardinality |
|---|---|---|---|
| Master Resume | MasterResume table | JSONB structured + Markdown | 1 per tailoring run |
| Resume Sections | ResumeSection table | Normalized rows | 4-8 per resume |
| Experience Entries | ResumeExperience table | Normalized rows | 2-10 per resume |
| Project Entries | ResumeProject table | Normalized rows | 1-5 per resume |
| Education Entries | ResumeEducation table | Normalized rows | 1-3 per resume |
| Skill Entries | ResumeSkill table | Normalized rows | 5-30 per resume |
| Job Description | Job.description_md | Markdown text | 1 per run |
| Job Requirements | Job.requirements | JSONB array | 3-20 per job |
| Job Tech Stack | Job.tech_stack | JSONB array | 3-15 per job |
| Match Analysis | JobMatch.match_reasons | JSONB | 1 per run |
| Gap Analysis | JobMatch.match_gaps | JSONB | 1 per run |
| Target ATS Score | UserPreferences.min_ats_score | Integer | 1 per user |

### 1.4 Outputs

| Output | Destination | Format | Purpose |
|---|---|---|---|
| Tailored Resume Content | ResumeVersion.content_json | JSONB | Structured, per-section tailored content |
| Tailored Resume Markdown | ResumeVersion.content_markdown | Text | Rendered markdown for display |
| Change Log | ResumeVersion.tailoring_notes | Text | AI explanation of what changed |
| Resume Score | ResumeVersion.ats_score | Numeric | Post-tailoring ATS evaluation score |
| PDF Artifact | ResumeVersion.s3_pdf_key | S3 key | Downloadable PDF |
| Markdown Artifact | ResumeVersion.s3_markdown_key | S3 key | Downloadable markdown |
| Version History | ResumeVersionHistory | Row | Immutable transition record |
| Tailoring Status | ResumeVersion.status | String | Lifecycle state |

### 1.5 Success Metrics

| Metric | Target | How |
|---|---|---|
| ATS Score Improvement | +15 points vs master resume | Pre/post ATS evaluation |
| Tailoring Speed | <30 seconds per resume | End-to-end pipeline latency |
| Fact Preservation Rate | 100% | All prohibited fields unchanged |
| Keyword Coverage | >80% of required keywords | Post-tailoring keyword analysis |
| User Approval Rate | >85% | Human approves tailored version |
| Generation Success Rate | >99% | Pipeline completes without error |
| AI Hallucination Rate | 0% | Zero invented facts per validation |
| Time to First Tailored Version | <2 seconds | Initial AI generation latency |

### 1.6 Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        RESUME TAILORING ENGINE                                │
│                                                                               │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐                   │
│  │  MASTER       │    │  JOB          │    │  MATCH        │                   │
│  │  RESUME       │───▶│  DESCRIPTION  │───▶│  ANALYSIS     │                   │
│  └──────┬───────┘    └──────┬───────┘    └──────┬───────┘                   │
│         │                   │                    │                            │
│         ▼                   ▼                    ▼                            │
│  ┌──────────────────────────────────────────────────────────┐               │
│  │               PARALLEL ANALYSIS LAYER                      │               │
│  │  ┌────────────────┐  ┌────────────────┐                   │               │
│  │  │  JD ANALYZER    │  │  RESUME ANALYZER│                   │               │
│  │  │  - Requirements  │  │  - Skills       │                   │               │
│  │  │  - Keywords      │  │  - Experience   │                   │               │
│  │  │  - Categories    │  │  - Structure    │                   │               │
│  │  └────────┬───────┘  └────────┬───────┘                   │               │
│  └───────────┼────────────────────┼──────────────────────────┘               │
│              │                    │                                            │
│              ▼                    ▼                                            │
│  ┌──────────────────────────────────────────────────────────┐               │
│  │                 GAP ANALYSIS ENGINE                        │               │
│  │  Skills Gap → Keyword Gap → Experience Gap → Domain Gap   │               │
│  └────────────────────────────┬─────────────────────────────┘               │
│                               │                                               │
│                               ▼                                               │
│  ┌──────────────────────────────────────────────────────────┐               │
│  │                 TAILORING STRATEGY ENGINE                   │               │
│  │  Strategy Selection → Rule Check → Permission Verdict     │               │
│  └────────────────────────────┬─────────────────────────────┘               │
│                               │                                               │
│                               ▼                                               │
│  ┌──────────────────────────────────────────────────────────┐               │
│  │                 RESUME GENERATION LAYER                    │               │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐    │               │
│  │  │  SKILL    │ │ PROJECT  │ │EXPERIENCE│ │ SUMMARY   │    │               │
│  │  │  SECTION  │ │ SECTION  │ │ SECTION  │ │ SECTION   │    │               │
│  │  └──────────┘ └──────────┘ └──────────┘ └──────────┘    │               │
│  └────────────────────────────┬─────────────────────────────┘               │
│                               │                                               │
│                               ▼                                               │
│  ┌──────────────────────────────────────────────────────────┐               │
│  │                 VALIDATION LAYER                           │               │
│  │  Fact Check → Rule Enforce → Consistency → Quality Score  │               │
│  └────────────────────────────┬─────────────────────────────┘               │
│                               │                                               │
│                               ▼                                               │
│  ┌──────────────────────────────────────────────────────────┐               │
│  │                 OUTPUT GENERATION                          │               │
│  │  JSON Content → Markdown → PDF → Version Record           │               │
│  └──────────────────────────────────────────────────────────┘               │
│                                                                               │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
              ┌─────────────────────────────────────────┐
              │               STORAGE                     │
              │  resume_versions | resume_version_history │
              │  s3_pdfs | s3_markdown                    │
              └─────────────────────────────────────────┘
```

---

## SECTION 2: PROJECT STRUCTURE

### 2.1 Directory Layout

```
backend/
└── app/
    └── domains/
        └── tailoring/                    # Resume Tailoring Bounded Context
            ├── __init__.py
            │
            ├── models.py                 # Tailoring-specific value objects
            ├── schemas.py                # Pydantic schemas for tailoring I/O
            ├── errors.py                 # Tailoring exception hierarchy
            │
            ├── analyzers/                # Analysis engines
            │   ├── __init__.py
            │   ├── base.py               # Abstract Analyzer interface
            │   ├── jd_analyzer.py        # Job description analysis
            │   ├── resume_analyzer.py    # Master resume analysis
            │   ├── keyword_analyzer.py   # Keyword extraction + classification
            │   ├── role_analyzer.py      # Role category + level detection
            │   ├── skill_analyzer.py     # Skill extraction + categorization
            │   └── section_analyzer.py   # Resume section structure analysis
            │
            ├── optimizers/               # Content optimization engines
            │   ├── __init__.py
            │   ├── base.py               # Abstract Optimizer interface
            │   ├── skill_optimizer.py    # Skill reordering + emphasis
            │   ├── project_optimizer.py  # Project reordering + highlighting
            │   ├── experience_optimizer.py  # Experience reordering + bullet tuning
            │   ├── summary_optimizer.py  # Professional summary rewriting
            │   ├── keyword_optimizer.py  # Keyword density optimization
            │   └── section_optimizer.py  # Section-level restructuring
            │
            ├── generators/               # Content generation engines
            │   ├── __init__.py
            │   ├── base.py               # Abstract Generator interface
            │   ├── bullet_generator.py   # Individual bullet point rewriting
            │   ├── summary_generator.py  # Professional summary generation
            │   ├── skills_generator.py   # Skills section generation
            │   ├── markdown_generator.py # Full resume markdown assembly
            │   └── latex_generator.py    # LaTeX/Overleaf output
            │
            ├── validators/               # Validation rules + enforcement
            │   ├── __init__.py
            │   ├── base.py               # Abstract Validator interface
            │   ├── fact_validator.py     # Fact preservation check
            │   ├── rule_validator.py     # Prohibited modification enforcement
            │   ├── date_validator.py     # Date consistency check
            │   ├── skill_validator.py    # Skill assertion check
            │   ├── consistency_validator.py  # Cross-section consistency
            │   └── quality_validator.py  # Readability + keyword coverage
            │
            ├── strategies/               # Tailoring strategy selection
            │   ├── __init__.py
            │   ├── base.py               # Abstract Strategy interface
            │   ├── selector.py           # Strategy selection logic
            │   ├── aggressive.py         # Heavy tailoring (large gap)
            │   ├── moderate.py           # Medium tailoring (moderate gap)
            │   └── conservative.py       # Light tailoring (small gap)
            │
            ├── pipeline/                 # Orchestration
            │   ├── __init__.py
            │   ├── tailoring_pipeline.py # Main tailoring orchestration
            │   ├── batch_tailor.py       # Batch tailoring for multiple jobs
            │   └── scheduler.py          # Trigger-based scheduling
            │
            └── templates/                # Static templates
                ├── __init__.py
                ├── latex/                # LaTeX resume templates
                └── markdown/             # Markdown resume templates
```

### 2.2 Responsibility Breakdown

| Module | Responsibility |
|---|---|
| `analyzers/` | Parse and extract structured features from job descriptions and master resumes |
| `optimizers/` | Apply rule-based transformations to resume sections (reorder, rewrite, emphasize) |
| `generators/` | Produce final tailored content in multiple formats (JSON, markdown, LaTeX, PDF) |
| `validators/` | Enforce safe modification rules and verify output integrity |
| `strategies/` | Select tailoring approach based on gap severity and role requirements |
| `pipeline/` | Orchestrate the end-to-end tailoring workflow |
| `templates/` | Store LaTeX and markdown templates for resume generation |

---

## SECTION 3: TAILORING PIPELINE

### 3.1 Pipeline Stages

```
┌──────────────────────────────────────────────────────────────────────────────────┐
│                          RESUME TAILORING PIPELINE                                  │
│                                                                                     │
│  ┌──────────┐   ┌──────────┐   ┌──────────┐   ┌──────────┐   ┌──────────┐        │
│  │ STAGE 1  │   │ STAGE 2  │   │ STAGE 3  │   │ STAGE 4  │   │ STAGE 5  │        │
│  │ JOB      │──▶│ RESUME   │──▶│ GAP      │──▶│ STRATEGY │──▶│ SKILL    │        │
│  │ ANALYSIS │   │ ANALYSIS │   │ ANALYSIS │   │ SELECT   │   │ OPTIMIZE │        │
│  └──────────┘   └──────────┘   └──────────┘   └──────────┘   └──────────┘        │
│                                                                   │                │
│                                                                   ▼                │
│  ┌──────────┐   ┌──────────┐   ┌──────────┐   ┌──────────┐   ┌──────────┐        │
│  │ STAGE 10 │   │ STAGE 9  │   │ STAGE 8  │   │ STAGE 7  │   │ STAGE 6  │        │
│  │ VERSION  │◀──│ VALIDATE │◀──│ GENERATE  │◀──│ REWRITE  │◀──│ PROJECT  │        │
│  │ CREATE   │   │ OUTPUT   │   │ FORMAT    │   │ SECTIONS │   │ OPTIMIZE │        │
│  └──────────┘   └──────────┘   └──────────┘   └──────────┘   └──────────┘        │
│                                                                                     │
└─────────────────────────────────────────────────────────────────────────────────────┘
```

### 3.2 Stage Details

**Stage 1: Job Analysis**

- Input: Job.description_md, Job.tech_stack, Job.requirements
- Action: Parse job description into structured requirements, extract keywords by priority (required/preferred/optional), classify role category and level, detect technologies and domains
- Output: `JDAnalysis` object with categorized requirements, keyword lists, role metadata
- Duration: <2 seconds (pure rules + regex)

**Stage 2: Resume Analysis**

- Input: MasterResume.content_json, ResumeSection rows, ResumeExperience rows, ResumeProject rows, ResumeSkill rows
- Action: Build a complete structured representation of the resume; catalog every factual assertion; categorize skills by family and proficiency; index all experience entries by role type and technology
- Output: `ResumeAnalysis` object with structured sections, skill inventory, experience index, fact catalog
- Duration: <1 second (in-memory aggregation)

**Stage 3: Gap Analysis**

- Input: JDAnalysis + ResumeAnalysis
- Action: Compare job requirements against resume content; identify missing skills (with tier: exact/related/family/transferable), missing keywords, experience gaps, domain gaps; classify each gap by severity
- Output: `GapAnalysis` with categorized, prioritized gaps
- Duration: <500ms

**Stage 4: Strategy Selection**

- Input: GapAnalysis + UserPreferences
- Action: Determine tailoring intensity (conservative/moderate/aggressive) based on gap severity, target ATS score, and role seniority; select which sections need modification
- Output: `TailoringStrategy` with section-level modification plan
- Duration: <100ms

**Stage 5: Skill Optimization**

- Input: Resume skills + job required skills + GapAnalysis
- Action: Reorder skills to prioritize job-relevant ones; emphasize matching skills (highlight, move to top); de-emphasize non-relevant skills (move down, but never remove)
- Output: Optimized skill ordering with emphasis flags
- Duration: <200ms (taxonomy-based reordering)

**Stage 6: Project Optimization**

- Input: ResumeProject rows + job requirements + GapAnalysis
- Action: Reorder projects to prioritize relevant ones; select which bullet points to retain, rewrite, or add (from fact catalog); emphasize technologies matching job requirements
- Output: Optimized project section with selected bullet points
- Duration: <500ms (rules) or <5s (AI-assisted for complex cases)

**Stage 7: Experience/Optimization (Section Rewrite)**

- Input: ResumeExperience rows + GapAnalysis
- Action: Reorder experience entries by relevance; rewrite selected bullet points to incorporate job keywords; emphasize achievements that match job requirements; preserve all dates, company names, and role titles
- Output: Optimized experience section with rewritten bullets
- Duration: <1s (rules) or <10s (AI-assisted)

**Stage 8: Format Generation**

- Input: All optimized sections + templates
- Action: Assemble full resume in JSONB content (structured) and markdown (human-readable); apply template formatting; add ATS-optimized section headers; produce LaTeX source (if needed)
- Output: ResumeVersion JSON + Markdown + LaTeX (optional)
- Duration: <1 second

**Stage 9: Validation**

- Input: Generated resume content + original master resume
- Action: Verify 100% fact preservation (dates, names, titles, education); check consistency across sections; enforce prohibited modification rules; compute quality scores
- Output: `ValidationReport` with pass/fail per rule, quality scores
- Duration: <500ms

**Stage 10: Version Creation**

- Input: Validated content + original version metadata
- Action: Create ResumeVersion record with version_number, status='ats_pending'; persist JSON and markdown content; store S3 artifacts; create ResumeVersionHistory entry
- Output: Persisted ResumeVersion row
- Duration: <200ms

### 3.3 Pipeline Modes

| Mode | Trigger | Scope | Latency | AI Used |
|---|---|---|---|---|
| **Sync Single** | User optimizes for one job | 1 resume × 1 job | <30s | Yes (generation) |
| **Sync Light** | Re-optimize existing version | 1 resume × 1 job | <3s | No (rules only) |
| **Async Batch** | ATS loop iteration | 1 resume × 1 job | <60s | Yes (full pipeline) |
| **Async Bulk** | New user profile | N resumes × M jobs | <10 min | Yes (with rate limit) |

### 3.4 Pipeline Idempotency

Every tailoring run with identical inputs must produce identical outputs when the AI layer is deterministic:
- Rule-based optimizations are 100% deterministic
- AI-assisted generation uses temperature=0 for reproducibility
- Version number is auto-incremented per (master_resume_id, job_id) pair
- Same inputs → same output → same version number → idempotent upsert

---

## SECTION 4: JOB DESCRIPTION ANALYZER

### 4.1 Purpose

Parse unstructured job descriptions into structured, categorized requirements that drive the entire tailoring pipeline. The quality of analysis directly determines tailoring quality.

### 4.2 Extraction Architecture

```
Raw Job Description (markdown)
        │
        ▼
┌──────────────────────────────────────────────────────────┐
│                 JD ANALYZER PIPELINE                       │
│                                                           │
│  1. TEXT NORMALIZATION                                     │
│     - Strip HTML artifacts                                 │
│     - Normalize whitespace                                 │
│     - Convert to plain text for analysis                   │
│                                                           │
│  2. SECTION DETECTION                                      │
│     - Identify: "Requirements", "Qualifications",          │
│       "Responsibilities", "About You", "Benefits"          │
│     - Map sections to standard categories                  │
│                                                           │
│  3. REQUIREMENT EXTRACTION                                 │
│     - Bullet point parsing                                 │
│     - Sentence-level requirement detection                 │
│     - Categorize: skill / experience / education / domain  │
│                                                           │
│  4. SKILL EXTRACTION                                       │
│     - Match against skill taxonomy (5000+ entries)         │
│     - Fuzzy match for unknown skills                       │
│     - Classify: required vs preferred vs optional          │
│                                                           │
│  5. TECHNOLOGY DETECTION                                   │
│     - Regex pattern matching (versions, frameworks)        │
│     - Context analysis (is it a requirement or mention?)   │
│                                                           │
│  6. EXPERIENCE CLASSIFICATION                              │
│     - "5+ years" → numeric                                 │
│     - "PhD preferred" → education requirement              │
│     - "Series A experience" → domain requirement           │
│                                                           │
│  7. ROLE CLASSIFICATION                                    │
│     - Title analysis → role category                      │
│     - Seniority keywords → level                           │
│     - Department/team → domain                             │
│                                                           │
└──────────────────────────┬───────────────────────────────┘
                          │
                          ▼
              ┌─────────────────────────┐
              │     JD ANALYSIS OUTPUT    │
              │  Structured requirements  │
              │  Categorized keywords     │
              │  Role metadata           │
              └─────────────────────────┘
```

### 4.3 Requirement Extraction Rules

```yaml
extraction_rules:
  skill_requirements:
    detection:
      - "must have {skill}"
      - "proficiency in {skill}"
      - "experience with {skill}"
      - "strong {skill} skills"
    categorization:
      required: "must|required|need|minimum|essential|mandatory"
      preferred: "preferred|nice.to.have|plus|bonus|desired"
      optional: "familiarity|exposure|knowledge.of|understanding"
  
  experience_requirements:
    year_patterns:
      - "{N}+ years of {area}"
      - "{N}-{M} years of {area}"
      - "{N}+ years experience in {area}"
    seniority_patterns:
      - "senior|staff|principal|lead" → senior+
      - "junior|associate|entry" → junior
      - "mid.level|mid" → mid
  
  education_requirements:
    degree_patterns:
      - "BS|BA|Bachelor's|Bachelors|BS/MS"
      - "MS|MA|Master's|Masters|MBA"
      - "PhD|Ph.D.|Doctorate|Doctoral"
    field_patterns:
      - "Computer Science|CS|Engineering|related field"
  
  domain_requirements:
    industry_patterns:
      - "fintech|finance|banking"
      - "healthcare|health|medical"
      - "ecommerce|retail"
      - "saas|enterprise|b2b"
```

### 4.4 Output Structure

```yaml
JDAnalysis:
  job_id: UUID
  title: str
  company: str
  
  requirements:
    required_skills:
      - name: str
        family: str
        source_sentence: str
    
    preferred_skills:
      - name: str
        family: str
    
    years_experience:
      minimum: int | null
      preferred: int | null
      area: str | null
    
    education:
      degree_required: str | null
      field_required: str | null
      degree_preferred: str | null
  
  keywords:
    all_keywords: [str]
      # Every significant term, with frequency
    key_phrases: [str]
      # Multi-word phrases unique to this JD
    technology_stack:
      languages: [str]
      frameworks: [str]
      tools: [str]
      platforms: [str]
      databases: [str]
  
  role:
    category: str
      # backend | frontend | fullstack | ml | devops | data | mobile
    level: str
      # junior | mid | senior | staff | principal | director
    department: str | null
  
  responsibilities:
    - summary: str
      technologies: [str]
      domain: str | null
  
  domain:
    industry: str | null
    compliance_needs: [str]
      # e.g., "SOC2", "HIPAA", "PCI-DSS"
  
  quality:
    completeness: float
      # 0.0-1.0 — how detailed is the JD
    salary_mentioned: bool
    has_required_skills: bool
```

### 4.5 Extraction Confidence

| Signal | Confidence | Action on Low Confidence |
|---|---|---|
| Direct bullet point | 0.95 | Trust as-is |
| Sentence-level regex | 0.80 | Flag for AI review |
| Paragraph inference | 0.60 | Require AI confirmation |
| Ambiguous mention | 0.40 | Treat as optional |

---

## SECTION 5: RESUME ANALYZER

### 5.1 Purpose

Build a complete, structured representation of the master resume that the tailoring engine can safely manipulate. Every factual assertion is cataloged and immutable.

### 5.2 Analysis Architecture

```
Master Resume (content_json + sections)
        │
        ▼
┌──────────────────────────────────────────────────────────┐
│                RESUME ANALYZER PIPELINE                    │
│                                                           │
│  1. SECTION IDENTIFICATION                                 │
│     - Parse section structure from JSON                   │
│     - Classify each section type                          │
│     - Identify section hierarchy                          │
│                                                           │
│  2. FACT CATALOGING                                       │
│     - Extract ALL factual assertions                     │
│     - Tag each fact as: PROTECTED | MODIFIABLE | REMOVABLE│
│     - Store source location for each fact                 │
│                                                           │
│  3. SKILL INVENTORY                                       │
│     - Collect all skills from skills section + experience │
│     - Map each to taxonomy family                         │
│     - Estimate proficiency from context                   │
│                                                           │
│  4. EXPERIENCE INDEX                                      │
│     - Index all experience entries                        │
│     - Categorize by role type                             │
│     - Extract technologies from each entry                │
│     - Identify key achievements                           │
│                                                           │
│  5. PROJECT CATALOG                                       │
│     - Index all project entries                           │
│     - Map technologies per project                        │
│     - Classify project type (OSS, work, personal)         │
│                                                           │
│  6. STRUCTURE MAP                                         │
│     - Record original section order                       │
│     - Note which sections exist                           │
│     - Identify missing standard sections                  │
│                                                           │
└──────────────────────────┬───────────────────────────────┘
                          │
                          ▼
              ┌─────────────────────────┐
              │  RESUME ANALYSIS OUTPUT  │
              │  Fact catalog            │
              │  Skill inventory         │
              │  Experience index        │
              └─────────────────────────┘
```

### 5.3 Fact Catalog Structure

Every fact in the resume gets a unique ID and classification:

```yaml
FactCatalog:
  entries:
    - id: "fact_exp_001"
      type: "employment"
      category: "protected"
      fields:
        company_name: "Acme Corp"
        role_title: "Senior Engineer"
        start_date: "2020-03"
        end_date: "2023-01"
      source: "experience[0]"
      original_text: "Senior Engineer at Acme Corp, Mar 2020 - Jan 2023"
    
    - id: "fact_exp_002"
      type: "achievement"
      category: "modifiable"
      fields:
        description: "Built microservices handling 10k RPM"
        technologies: ["Python", "FastAPI", "Kubernetes"]
      source: "experience[0].bullets[2]"
      original_text: "Built microservices architecture handling 10k requests per minute"
    
    - id: "fact_skill_001"
      type: "skill"
      category: "modifiable"
      fields:
        skill_name: "Python"
        proficiency: "advanced"
      source: "skills[0]"
    
    - id: "fact_edu_001"
      type: "education"
      category: "protected"
      fields:
        institution: "MIT"
        degree: "BS"
        field: "Computer Science"
        graduation: "2015-06"
      source: "education[0]"
```

### 5.4 Fact Classification

| Category | Rule | Examples | Allowed Action |
|---|---|---|---|
| **protected** | Never modify, never remove | Company names, dates, titles, degree names | Keep verbatim |
| **modifiable** | May rephrase, may reorder | Bullet descriptions, summary text | Rewrite, reorder |
| **emphasizable** | May highlight, may expand | Achievements, relevant skills | Boost, emphasize |
| **removable** | May omit (rare) | Irrelevant bullet points | Remove (with logging) |

### 5.5 Skill Inventory

```yaml
SkillInventory:
  by_category:
    programming_languages:
      - name: "Python"
        proficiency: "advanced"
        years_used: 6.0
        source: "skills_section"
        evidence: ["exp[0]", "exp[1]", "project[2]"]
        verified: true
      - name: "JavaScript"
        proficiency: "intermediate"
        years_used: 3.0
        source: "experience_inferred"
        evidence: ["exp[1]"]
        verified: true
    
    frameworks:
      - name: "FastAPI"
        proficiency: "advanced"
        source: "explicit"
        verified: true
  
  by_source:
    explicit: [skills listed in skills section]
    inferred: [skills extracted from experience descriptions]
    verified: [cross-referenced in multiple sections]
```

### 5.6 Experience Index

```yaml
ExperienceIndex:
  entries:
    - role_title: "Senior Backend Engineer"
      company: "Acme Corp"
      role_category: "backend"
      seniority: "senior"
      technologies: ["Python", "FastAPI", "PostgreSQL", "Kubernetes"]
      years: 3.0
      is_current: false
      achievements:
        - description: "Built microservices handling 10k RPM"
          impact: "high"
          technologies: ["Python", "FastAPI"]
        - description: "Reduced latency by 40%"
          impact: "high"
          technologies: ["PostgreSQL"]
```

---

## SECTION 6: GAP ANALYSIS ENGINE

### 6.1 Purpose

Identify every gap between the master resume and the job requirements, categorized by type and severity. The gap analysis drives the tailoring strategy and informs the user what work remains.

### 6.2 Gap Detection Architecture

```
JDAnalysis (requirements) + ResumeAnalysis (capabilities)
        │
        ▼
┌──────────────────────────────────────────────────────────────┐
│                   GAP DETECTION ENGINE                         │
│                                                               │
│  ┌──────────────────────────────────────┐                    │
│  │  SKILL GAP DETECTOR                   │                    │
│  │  For each required skill:             │                    │
│  │    - Exact match? → no gap            │                    │
│  │    - Related match? → partial gap     │                    │
│  │    - Family match? → weak gap         │                    │
│  │    - No match? → full gap             │                    │
│  └──────────────────────────────────────┘                    │
│                                                               │
│  ┌──────────────────────────────────────┐                    │
│  │  KEYWORD GAP DETECTOR                  │                    │
│  │  For each keyword in JD:              │                    │
│  │    - Present in resume? → coverage    │                    │
│  │    - Present but different form? → partial                ││
│  │    - Missing entirely → gap           │                    │
│  └──────────────────────────────────────┘                    │
│                                                               │
│  ┌──────────────────────────────────────┐                    │
│  │  EXPERIENCE GAP DETECTOR               │                    │
│  │  Years requirements vs actual         │                    │
│  │  Role category match                  │                    │
│  │  Domain/industry match                │                    │
│  └──────────────────────────────────────┘                    │
│                                                               │
│  ┌──────────────────────────────────────┐                    │
│  │  DOMAIN GAP DETECTOR                   │                    │
│  │  Industry keywords in JD vs resume    │                    │
│  │  Domain-specific terminology          │                    │
│  │  Compliance/regulation mentions       │                    │
│  └──────────────────────────────────────┘                    │
│                                                               │
└──────────────────────────────┬───────────────────────────────┘
                              │
                              ▼
              ┌───────────────────────────────────┐
              │  GAP CLASSIFIER                    │
              │  blocker | significant | minor     │
              │  closeable | requires_experience   │
              └───────────────────────────────────┘
                              │
                              ▼
              ┌───────────────────────────────────┐
              │  GAP ANALYSIS OUTPUT               │
              │  Prioritized gaps by severity      │
              │  Closure suggestions               │
              │  Tailoring relevance               │
              └───────────────────────────────────┘
```

### 6.3 Gap Classification

```yaml
gap_classification:
  severity:
    blocker:
      description: "Cannot tailor around this gap"
      example: "Job requires 5+ YOE, user has 0"
      tailoring_action: "Flag to user, do not apply"
    
    significant:
      description: "Major gap affecting match quality"
      example: "Missing required skill (Kubernetes)"
      tailoring_action: "Attempt keyword integration, flag gap"
    
    minor:
      description: "Small gap addressable via optimization"
      example: "Missing preferred skill (Docker)"
      tailoring_action: "Include related skill (containers) if available"
  
  closeability:
    immediate:
      description: "Can close via tailoring only"
      example: "Keyword not present but user has the skill"
      fix: "Add keyword to existing content"
    
    learnable:
      description: "User can learn quickly"
      example: "React (user knows Vue)"
      fix: "Tailoring can account for transferable skill"
    
    experiential:
      description: "Requires actual experience"
      example: "5+ years fintech experience"
      fix: "Cannot tailor — requires real experience"
```

### 6.4 Gap Analysis Output

```yaml
GapAnalysis:
  skill_gaps:
    - skill: "Kubernetes"
      severity: "significant"
      closeability: "learnable"
      related_skills: ["Docker", "ECS"]
      suggested_action: "Highlight Docker + container orchestration experience"
    
    - skill: "TypeScript"
      severity: "minor"
      closeability: "immediate"
      related_skills: ["JavaScript"]
      suggested_action: "Add TypeScript keyword alongside JavaScript"
  
  keyword_gaps:
    - keyword: "microservices"
      severity: "minor"
      coverage: "partial"   # User built microservices but keyword missing
      fix: "Add 'microservices' to existing description"
    
    - keyword: "distributed systems"
      severity: "significant"
      coverage: "none"
      fix: "Cannot add — user has no distributed systems experience"
  
  experience_gaps:
    years_of_experience:
      required: 5
      user_has: 6
      gap: 0
      severity: "none"
    
    role_category:
      required: "backend"
      user_has: "backend"
      match: "exact"
      severity: "none"
    
    domain:
      required: "fintech"
      user_has: "ecommerce"
      match: "adjacent"
      severity: "minor"
  
  summary_gaps:
    - "Professional summary does not mention fintech"
    - "Summary focuses on ecommerce — needs refocusing"
```

---

## SECTION 7: TAILORING STRATEGY ENGINE

### 7.1 Strategy Selection

The strategy engine selects the appropriate tailoring intensity based on gap analysis and user preferences.

```yaml
strategy_selection:
  inputs:
    gap_analysis: GapAnalysis
    user_preferences:
      min_ats_score: int
      tailoring_intensity: "conservative | moderate | aggressive"
    ai_available: bool
  
  selection_logic:
    conservative:
      when:
        - "gap_severity.max == 'minor'"
        - "user_preferences.tailoring_intensity == 'conservative'"
      actions:
        - "Reorder skills (non-destructive)"
        - "Reorder projects (within same section)"
        - "Update summary (keyword insertion only)"
      ai_used: false
    
    moderate:
      when:
        - "gap_severity.max == 'significant'"
        - "user_preferences.tailoring_intensity != 'conservative'"
      actions:
        - "Reorder skills with emphasis flags"
        - "Reorder projects by relevance"
        - "Rewrite summary with job focus"
        - "Rewrite 30% of bullets for keyword integration"
      ai_used: conditional
    
    aggressive:
      when:
        - "gap_severity.max == 'significant'"
        - "user_preferences.tailoring_intensity == 'aggressive'"
        - "gap_severity.blocker_count == 0"
      actions:
        - "Full skill reorder + emphasis + categorization"
        - "Project reorder + full bullet selection"
        - "Rewrite summary (AI-assisted)"
        - "Rewrite 60% of bullets for keyword optimization"
        - "Add skills section keywords (verified skills only)"
      ai_used: true
    
    skip:
      when:
        - "gap_severity.blocker_count > 0"
        - "user already has approved tailored version for this job"
      action: "Return existing version or error"
```

### 7.2 Section-Level Strategy

Each section receives an independent modification plan:

```yaml
section_strategies:
  skills:
    actions:
      - "Reorder to prioritize matching skills"
      - "Group by relevance to job"
      - "De-emphasize non-relevant skills (move down)"
    never:
      - "Do not add unverified skills"
      - "Do not remove skills"
  
  experience:
    actions:
      - "Reorder entries by relevance (not chronologically)"
      - "Rewrite bullets for keyword integration"
      - "Emphasize matching achievements"
    never:
      - "Do not change company names, dates, titles"
  
  projects:
    actions:
      - "Reorder by relevance"
      - "Select most relevant bullet points"
      - "Emphasize matching technologies"
    never:
      - "Do not invent project outcomes"
  
  summary:
    actions:
      - "Rewrite to emphasize job-relevant experience"
      - "Integrate key role keywords"
      - "Highlight matching seniority and domain"
    never:
      - "Do not add experience not in resume"
  
  education:
    actions:
      - "Reorder by relevance (if multiple)"
    never:
      - "Do not modify degree, institution, dates"
```

### 7.3 Strategy Conflict Resolution

When strategies conflict across sections, resolution follows priority:

```yaml
conflict_resolution:
  priority:
    1: "Fact preservation (protected fields)"
    2: "Safety rules (prohibited modifications)"
    3: "User preferences (intensity setting)"
    4: "Keyword coverage optimization"
    5: "Section ordering optimization"
    6: "Readability optimization"
  
  example:
    conflict: "Strategy wants to add 'fintech' keyword but user has no fintech experience"
    resolution: "Safety rule wins — do not add unverifiable domain expertise"
```

---

## SECTION 8: SAFE MODIFICATION RULES

### 8.1 What May Be Modified

```yaml
allowed_modifications:
  professional_summary:
    changes:
      - "Reorder sentences for relevance emphasis"
      - "Integrate job keywords where factual"
      - "Adjust tone to match role seniority"
    constraints:
      - "Total length must stay within ±20% of original"
      - "All assertions must trace to resume facts"
      - "Cannot claim experience not in resume"
  
  skill_order:
    changes:
      - "Reorder skills to prioritize job-relevant ones"
      - "Group by category (languages, frameworks, tools)"
      - "Move matching skills to top of each category"
      - "De-emphasize non-matching skills (move to bottom)"
    constraints:
      - "Cannot remove any skill"
      - "Cannot change proficiency levels"
      - "Cannot add skills not already in resume"
  
  project_order:
    changes:
      - "Reorder projects by relevance to the job"
      - "Select subset of bullet points for each project"
      - "Reorder bullet points within a project"
    constraints:
      - "Cannot change project name, description, dates"
      - "Cannot claim outcomes not in original"
      - "Cannot add technologies not used in project"
  
  experience_bullets:
    changes:
      - "Rephrase bullets to integrate job keywords"
      - "Reorder bullets to prioritize relevant achievements"
      - "Split or combine bullets for readability"
      - "Emphasize metrics and outcomes matching job requirements"
    constraints:
      - "Every rewritten bullet must preserve the original fact"
      - "Cannot change the achievement substance"
      - "Cannot change quantitative metrics"
  
  keyword_density:
    changes:
      - "Add relevant keywords from job description"
      - "Increase keyword frequency in summary and bullets"
      - "Ensure all matching skills appear in experience section"
    constraints:
      - "Keyword stuffing prohibited (>20% density in any section)"
      - "Keywords must be contextually relevant"
      - "Cannot add keywords contradicted by resume facts"
  
  achievement_highlighting:
    changes:
      - "Move relevant achievements to top of bullet list"
      - "Expand relevant achievements with more detail (from fact catalog)"
      - "Add metrics context when available in original"
    constraints:
      - "Cannot invent metrics"
      - "Cannot claim team achievements as individual"
      - "Cannot reorder if chronological order is important"
```

### 8.2 Modification Depth Control

```yaml
depth_controls:
  light:
    description: "Keyword insertion only, no structural changes"
    changes:
      skills: "Top-3 matching skills moved up"
      summary: "Keywords added to existing sentences"
      bullets: "Keywords inserted into existing bullets"
    ai_use: "none"
  
  medium:
    description: "Keyword integration + moderate restructuring"
    changes:
      skills: "Full reorder by relevance, grouped by category"
      summary: "Rewritten with job focus, keyword-rich"
      bullets: "30% rewritten for keyword integration"
      projects: "Reordered by relevance"
    ai_use: "bullet rewriting only"
  
  deep:
    description: "Full optimization across all sections"
    changes:
      skills: "Full reorder + category grouping + emphasis flags"
      summary: "AI-assisted rewrite targeting job requirements"
      bullets: "60% rewritten, keyword-integrated, achievement-focused"
      projects: "Full reorder + bullet selection by relevance"
      experience: "Reordered by relevance (not chronological)"
    ai_use: "summary + bullets (with validation)"
```

---

## SECTION 9: PROHIBITED MODIFICATION RULES

### 9.1 Immutable Fields

```yaml
prohibited_modifications:
  employment_dates:
    rule: "NEVER modify start_date, end_date, or is_current"
    enforcement: "Compare original vs tailored every date field"
    consequence: "BLOCK — version not created"
    rationale: "Date falsification is the #1 resume fraud red flag"
  
  company_names:
    rule: "NEVER change company_name or company_url"
    enforcement: "String equality check on all experience entries"
    consequence: "BLOCK — version not created"
    rationale: "Legal liability if company disputes employment"
  
  job_titles:
    rule: "NEVER modify role_title"
    enforcement: "String equality check on all experience entries"
    consequence: "BLOCK — version not created"
    rationale: "Title inflation is easily caught in background checks"
  
  education_history:
    rule: "NEVER modify institution_name, degree, field_of_study, gpa"
    enforcement: "String equality check on all education entries"
    consequence: "BLOCK — version not created"
    rationale: "Education falsification is grounds for termination"
  
  project_facts:
    rule: "NEVER modify project_name, project_url, or project outcomes"
    enforcement: "Fact catalog comparison"
    consequence: "BLOCK — version not created"
    rationale: "Project claims are verifyable by interviewers"
  
  years_of_experience:
    rule: "NEVER inflate total years of experience"
    enforcement: "Compute from dates, compare to original"
    consequence: "BLOCK — version not created"
    rationale: "Experience inflation is detectible"
  
  unverified_skills:
    rule: "NEVER add a skill not present in the original resume"
    enforcement: "Every skill in output must trace to a source fact"
    consequence: "BLOCK — version flagged for review"
    rationale: "Cannot claim skills user doesn't have"
```

### 9.2 Enforcement Architecture

```
Generated Resume Content
        │
        ▼
┌──────────────────────────────────────────────────────────┐
│              PROHIBITED MODIFICATION ENFORCER              │
│                                                           │
│  ┌────────────────────────────────────────────────────┐  │
│  │  RULE ENGINE                                         │  │
│  │  Load ALL prohibited rules                          │  │
│  │  For each rule:                                     │  │
│  │    - Extract relevant fields from original          │  │
│  │    - Compare to generated content                   │  │
│  │    - Record violation if different                  │  │
│  │    - Counter: allow whitespace/formatting only      │  │
│  └────────────────────────────────────────────────────┘  │
│                                                           │
│  ┌────────────────────────────────────────────────────┐  │
│  │  VIOLATION RESPONSE                                  │  │
│  │  severity: critical | error | warning               │  │
│  │  critical: 1+ violations → BLOCK entire version     │  │
│  │  error: 3+ warnings → FLAG for human review         │  │
│  │  warning: 1-2 minor issues → LOG + continue         │  │
│  └────────────────────────────────────────────────────┘  │
│                                                           │
│  ┌────────────────────────────────────────────────────┐  │
│  │  AUDIT LOG                                           │  │
│  │  Every check: passed/failed, fields compared,       │  │
│  │  original_value, generated_value, diff              │  │
│  └────────────────────────────────────────────────────┘  │
│                                                           │
└──────────────────────────┬───────────────────────────────┘
                          │
                          ▼
              ┌─────────────────────────┐
              │  VERDICT                 │
              │  PASS → version created  │
              │  FAIL → error report     │
              └─────────────────────────┘
```

### 9.3 Violation Severity Matrix

```yaml
violation_severity:
  critical:
    type: "protected field modified"
    examples:
      - "Company name changed"
      - "Dates shifted"
      - "Title changed"
      - "Degree changed"
    action: "Block version creation. Log for audit. Alert user."
  
  error:
    type: "unverified addition"
    examples:
      - "Skill added that doesn't exist in resume"
      - "Achievement level inflated"
      - "Metric value changed"
    action: "Block version creation. Log details."
  
  warning:
    type: "minor inconsistency"
    examples:
      - "Skill proficiency level mismatched"
      - "Technology listed but no experience entry uses it"
      - "Keyword used in wrong context"
    action: "Allow version creation. Flag for human review. Log."
```

---

## SECTION 10: RESUME OPTIMIZATION ENGINE

### 10.1 Skills Section Optimization

```yaml
skill_section_optimization:
  input: "ResumeSkill entries + job required/preferred skills"
  
  process:
    1. CLASSIFY:
       - matching: skill in both resume and job requirements
       - related: skill in same family as job requirement
       - neutral: skill in resume but not job-related
       - gap: skill required but not in resume (cannot add)
    
    2. ORDER:
       - matching skills first (within each category)
       - related skills second
       - neutral skills last
       - Group: languages, frameworks, tools, platforms
    
    3. EMPHASIZE:
       - No visual emphasis (ATS-invisible)
       - Structural emphasis: position in list signals priority
       - Related skill positioning: place next to matching skills
    
    4. OUTPUT:
       ordered_skills: [matching → related → neutral]
       by_category: {language: [...], framework: [...], tool: [...]}
       coverage: {matched: N, total_required: M, percentage: X%}
  
  example:
    resume_skills: ["Python", "JavaScript", "React", "Docker", "PostgreSQL", "MongoDB", "AWS"]
    job_requires: ["Python", "TypeScript", "React", "Kubernetes", "PostgreSQL"]
    
    result:
      languages: ["Python (matching)", "JavaScript → TypeScript (related)"]
      frameworks: ["React (matching)"]
      tools: ["PostgreSQL (matching)", "Docker → Kubernetes (related)"]
      platforms: ["AWS → GCP (related)"]
      neutral: ["MongoDB"]
```

### 10.2 Projects Section Optimization

```yaml
project_section_optimization:
  input: "ResumeProject entries + job requirements"
  
  process:
    1. SCORE:
       For each project, compute relevance_score(project, job):
         - technology_overlap: count of shared technologies
         - domain_overlap: industry/domain match
         - role_relevance: project role matches target role
         - recency: newer projects score higher
       score = weighted_average(technology, domain, role, recency)
    
    2. ORDER:
       - Projects sorted by relevance_score DESC
       - Keep original order for equal scores
    
    3. SELECT BULLETS:
       For each project:
         - Score each bullet by technology overlap
         - Keep bullets with technologies matching job requirements
         - Reorder bullets: matching first, then original order
         - Maximum: 4 bullets per project (ATS limit)
    
    4. OUTPUT:
       ordered_projects: [{project, bullets_selected, relevance_score}]
```

### 10.3 Experience Section Optimization

```yaml
experience_section_optimization:
  input: "ResumeExperience entries + job requirements"
  
  process:
    1. RELEVANCE SCORING:
       For each experience entry:
         - role_category_match: 1.0 if same, 0.5 if adjacent, 0.0 if different
         - technology_overlap: % of job technologies present
         - domain_match: same industry experience
         - seniority_alignment: similar seniority level
         - recency_weight: 1.0 for current, decaying by years
       relevance = weighted_average(role, tech, domain, seniority, recency)
    
    2. ORDERING DECISION:
       if relevance_range(entries) > 0.3:
         # Significant relevance difference — reorder
         order = relevance_score DESC
       else:
         # All similarly relevant — keep chronological
         order = end_date DESC
    
    3. BULLET OPTIMIZATION:
       For each experience entry:
         - Score bullets by technology + keyword match
         - Reorder: matching first, highest impact first
         - Maximum 6 bullets per role (ATS guideline)
         - Allow AI rewriting of bottom 50% bullets
         - Top 3 bullets must preserve original substance
    
    4. OUTPUT:
       ordered_experience: [{entry, ordered_bullets, rewrite_plan}]
```

### 10.4 Summary Section Optimization

```yaml
summary_optimization:
  input: "MasterResume.content_markdown (summary section) + job requirements"
  
  method:
    conservative:
      - "Integrate top-3 job keywords into existing sentences"
      - "Reorder: matching experience mentioned first"
      - "Length: same as original ±10%"
    
    moderate:
      - "Rewrite 50% of sentences for keyword density"
      - "Structure: role_title + years + key_skills + domain + achievement"
      - "Target: 3-4 sentences, 60-80 words"
    
    aggressive (AI-assisted):
      - "Full rewrite targeting job requirements"
      - "Structure: [Role] with [X] years of [domain] experience..."
      - "Must include: matching skills, domain, seniority, key metric"
      - "Post-rewrite validation: every claim traced to resume fact"
  
  template:
    conservative_output: "Senior backend engineer with 6 years of experience building scalable microservices..."
    moderate_output: "Senior backend engineer with 6 years of experience designing and building distributed systems..."
    aggressive_output: "Results-driven Senior Backend Engineer with 6 years of expertise in microservices architecture, distributed systems, and cloud-native development..."
```

---

## SECTION 11: KEYWORD OPTIMIZATION ENGINE

### 11.1 Keyword Detection

```yaml
keyword_detection:
  sources:
    job_description:
      extraction:
        - "Single terms: normalize, remove stopwords"
        - "Bigrams/trigrams: domain-specific phrases"
        - "Technology names: match against taxonomy"
      frequency_analysis:
        - "Count occurrences in JD"
        - "Normalize by section (required vs preferred vs responsibilities)"
      importance_scoring:
        - "required section mention: weight 3.0"
        - "preferred section mention: weight 2.0"
        - "mentioned in title: weight 2.0"
        - "mentioned multiple times: weight × log(count)"
        - "mentioned once in passing: weight 1.0"
    
    tech_stack:
      direct: "Job.tech_stack array"
      weight: "3.0 (explicitly listed tech)"
    
    requirements:
      structured: "Job.requirements array"
      weight: "2.5 (explicit requirement)"
```

### 11.2 Keyword Categorization

```yaml
keyword_categorization:
  categories:
    must_have:
      criteria: "importance > 2.0 AND category == 'required'"
      action: "Must appear in tailored resume (at least 2x)"
      target_sections: ["summary", "experience bullets", "skills"]
    
    should_have:
      criteria: "importance > 1.5 OR category == 'preferred'"
      action: "Should appear at least once"
      target_sections: ["skills", "experience bullets"]
    
    nice_to_have:
      criteria: "importance <= 1.5"
      action: "Include if space permits without keyword stuffing"
      target_sections: ["skills (last positions)"]
    
    avoid:
      criteria: "Negative indicators (e.g., 'not required')"
      action: "Do not include"
      target_sections: []
```

### 11.3 Keyword Coverage Analysis

```yaml
keyword_coverage:
  measurement:
    per_keyword:
      keyword: "Kubernetes"
      importance: 2.8
      category: "must_have"
      resume_occurrences: 0
      tailored_occurrences: 2
      target_min: 2
      covered: true
    
    per_section:
      section: "experience"
      keywords_found: 12
      keywords_target: 15
      coverage: 0.80
    
    overall:
      must_have_coverage: 0.90
      should_have_coverage: 0.75
      nice_to_have_coverage: 0.50
      weighted_coverage: 0.83
  
  thresholds:
    excellent: "> 0.85"
    good: "0.70 - 0.85"
    fair: "0.50 - 0.70"
    poor: "< 0.50"
  
  stuffing_detection:
    max_keyword_density: 0.20  # 20% of words in any section
    min_reading_level: 60       # Flesch Reading Ease minimum
    detection_method: "Sliding window over 50 words, density check"
    action_on_stuffing: "Remove lowest-importance keywords until density < threshold"
```

### 11.4 Keyword Integration Rules

```yaml
keyword_integration:
  rules:
    natural_insertion:
      method: "Add keyword to existing bullet that already covers the concept"
      example:
        original: "Built APIs for data processing pipeline"
        tailored: "Built scalable REST APIs for distributed data processing pipeline"
        added_keywords: ["scalable", "REST APIs", "distributed"]
    
    context_substitution:
      method: "Replace generic term with job-specific term"
      example:
        original: "Worked on backend services"
        tailored: "Built microservices architecture"
        note: "Only if user's work was actually microservices"
    
    skill_section_integration:
      method: "Ensure job keywords appear in skill section"
      action: "If skill exists, ensure it's in the skill list at correct position"
    
    evidence_mapping:
      method: "Every keyword must trace to resume evidence"
      enforcement: "Keyword → skill (in skills) OR keyword → experience (used it)"
      result: "Keywords without evidence are excluded"
```

---

## SECTION 12: AI ASSISTED TAILORING

### 12.1 AI Usage Philosophy

AI is used as a **content refiner**, never a fact creator. Every AI-generated output must be validated against the original resume facts.

```yaml
ai_principles:
  - "AI rewrites text, never creates facts"
  - "Every word in output must trace to a resume source"
  - "All dates, names, titles: AI reads only, never writes"
  - "AI may suggest, validator must approve"
  - "Temperature=0 for reproducibility"
  - "All AI output validated before version creation"
```

### 12.2 Authorized AI Tasks

```yaml
ai_tasks:
  summary_rewriting:
    model: "qwen2.5:7b (speed tier)"
    input: "User's current summary + job requirements + matching skills"
    output: "3-4 sentence professional summary"
    constraints:
      - "Must reference specific skills from user's resume"
      - "Must not claim experience user doesn't have"
      - "Must match job seniority level"
    prompt_template: |
      Rewrite the following professional summary to target the job below.
      
      CURRENT SUMMARY:
      {current_summary}
      
      RELEVANT SKILLS: {matching_skills}
      JOB TITLE: {job_title}
      COMPANY: {company_name}
      KEY REQUIREMENTS: {key_requirements}
      
      Rules:
      - Use only facts from the current summary
      - Reference specific technologies the user knows
      - Keep to 3-4 sentences
      - Do not add experience not in the original
      - Write in first person (implied)
    
    validation:
      - "Every claim in new summary exists in original resume"
      - "No new companies, roles, dates, or degrees"
      - "Keyword density < 20%"
  
  bullet_improvement:
    model: "qwen2.5:7b (speed tier)"
    input: "Original bullet + target keywords + job context"
    output: "Improved bullet point"
    constraints:
      - "Must preserve original achievement substance"
      - "Must preserve quantitative metrics exactly"
      - "Must integrate 1-2 target keywords naturally"
    prompt_template: |
      Improve this resume bullet point for the target job.
      
      ORIGINAL BULLET:
      {original_bullet}
      
      JOB CONTEXT:
      Title: {job_title}
      Company Industry: {industry}
      Target Keywords: {target_keywords}
      
      Rules:
      - Keep all numbers, percentages, and metrics EXACTLY as written
      - Integrate 1-2 of the target keywords naturally
      - Preserve the core achievement
      - Max 2 lines
      - Do not add achievements not in the original
    
    validation:
      - "All metrics preserved exactly"
      - "Core achievement substance unchanged"
      - "Keywords integrated naturally"
      - "No new claims introduced"
  
  achievement_highlighting:
    model: "qwen2.5:7b (speed tier)"
    input: "All bullets for one role + job requirements"
    output: "Ordered bullets with emphasis suggestions"
    constraints:
      - "Cannot change what achievements exist"
      - "Can suggest reordering only"
      - "Can suggest expansion using detail from original"
    prompt_template: |
      Analyze these bullet points and suggest which best match the job.
      
      JOB REQUIREMENTS: {requirements}
      CURRENT BULLETS: {bullets}
      
      Rank the bullets by relevance to the job requirements.
      Return the top bullets in order of relevance.
      Do not change any text. Only reorder.
  
  technology_emphasis:
    model: "qwen2.5:7b (speed tier)"
    input: "Experience entries + job technology stack"
    output: "Emphasis suggestions for technology mentions"
    constraints:
      - "Cannot claim technologies not in original"
      - "Can adjust prominence of technology mentions"
```

### 12.3 AI Safety Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    AI SAFETY LAYER                            │
│                                                              │
│  ┌─────────────────────────────────────────────────────┐   │
│  │  INPUT GUARD                                           │   │
│  │  - Remove all protected fields from AI context        │   │
│  │  - Provide only modifiable content to AI              │   │
│  │  - Strip dates, names, titles from AI prompts         │   │
│  │  - Result: AI literally cannot see protected data     │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                              │
│  ┌─────────────────────────────────────────────────────┐   │
│  │  OUTPUT GUARD                                          │   │
│  │  - After AI generation, reconstruct protected fields  │   │
│  │  - Validate every assertion against fact catalog      │   │
│  │  - Block output containing: new dates, names, titles  │   │
│  │  - Check: "Can every claim be traced to a fact?"      │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                              │
│  ┌─────────────────────────────────────────────────────┐   │
│  │  HALLUCINATION DETECTOR                                │   │
│  │  Regex pattern: dates, numbers, proper nouns          │   │
│  │  Cross-reference against fact catalog                 │   │
│  │  Flag any unmatched entity for human review           │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

### 12.4 AI Model Selection

```yaml
ai_model_selection:
  primary:
    model: "qwen2.5:7b"
    rationale: "Fast (15-30 tok/s on CPU), good instruction following, open source"
    tasks: ["summary_rewriting", "bullet_improvement", "achievement_highlighting"]
  
  fallback:
    model: "phi-4:14b"
    rationale: "Higher quality but slower, use when Qwen quality insufficient"
    tasks: ["summary_rewriting"]  # Only for quality-critical tasks
  
  never:
    model: "llama3.1:70b"
    rationale: "Too slow for real-time tailoring, overkill for bullet rewriting"
```

### 12.5 AI Call Batching

```yaml
ai_batching:
  strategy: "Parallel per-section"
  
  parallel_calls:
    skills: "0 AI calls (pure rules)"
    summary: "1 AI call"
    experience: "1 AI call per role (max 3 parallel)"
    projects: "1 AI call per project if rewritten (max 2 parallel)"
  
  max_concurrent: 4  # Ollama concurrent request limit
  timeout_per_call: "30s"
  retry_count: 2
  retry_delay: "1s"
```

---

## SECTION 13: VALIDATION ENGINE

### 13.1 Validation Architecture

```
Generated Resume Content
        │
        ▼
┌─────────────────────────────────────────────────────────────┐
│                    VALIDATION ENGINE                          │
│                                                              │
│  ┌──────────────────────────────────────────────────────┐   │
│  │  RUN ALL VALIDATORS IN PARALLEL                        │   │
│  │                                                         │   │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │   │
│  │  │ FACT CHECK    │  │ DATE CHECK   │  │ SKILL CHECK  │  │   │
│  │  └──────────────┘  └──────────────┘  └──────────────┘  │   │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │   │
│  │  │ CONSISTENCY  │  │ QUALITY      │  │ RULE ENFORCE │  │   │
│  │  └──────────────┘  └──────────────┘  └──────────────┘  │   │
│  └──────────────────────────────────────────────────────┘   │
│                              │                                │
│                              ▼                                │
│              ┌─────────────────────────────┐                  │
│              │  VERDICT AGGREGATOR          │                  │
│              │  All pass → APPROVE          │                  │
│              │  Any fail → REJECT + report  │                  │
│              └─────────────────────────────┘                  │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

### 13.2 Validator Specifications

```yaml
validators:
  fact_validator:
    checks:
      - "Every company name matches original"
      - "Every role title matches original"
      - "Every date range matches original"
      - "Every degree and institution matches original"
      - "No new companies, titles, dates introduced"
    method: "Structured field comparison"
    severity: "critical"
  
  date_validator:
    checks:
      - "Start dates unchanged"
      - "End dates unchanged"
      - "Is_current flag unchanged"
      - "Date ordering preserved (if chronological)"
      - "All dates present (none accidentally dropped)"
    method: "Field-by-field date comparison"
    severity: "critical"
  
  skill_validator:
    checks:
      - "No new skills introduced"
      - "Skill proficiency levels unchanged"
      - "All original skills still present"
      - "Skills not relocated to wrong category"
    method: "Set comparison + attribute comparison"
    severity: "error"
  
  consistency_validator:
    checks:
      - "Summary mentions only skills in skill section"
      - "Summary claims match experience entries"
      - "Technologies in bullets exist in skill inventory"
      - "No contradictions across sections"
    method: "Cross-reference check"
    severity: "warning"
  
  quality_validator:
    checks:
      - "Minimum keyword coverage (must_have: >0.8)"
      - "Maximum keyword density (<0.20)"
      - "Readability score (Flesch > 60)"
      - "Section length within limits"
      - "No orphaned keywords (keywords without evidence)"
      - "ATS compatibility (no tables, columns, graphics)"
    method: "Statistical analysis + regex"
    severity: "warning"
  
  rule_enforcer:
    checks:
      - "All prohibited modification rules pass"
      - "All section-level constraints satisfied"
      - "Strategy depth limits respected"
    method: "Rule engine evaluation"
    severity: "critical"
```

### 13.3 Validation Report

```yaml
ValidationReport:
  overall:
    passed: true / false
    score: 0.92               # Weighted average of all validator scores
    critical_blockers: 0
    errors: 0
    warnings: 2
  
  validators:
    - name: "fact_validator"
      passed: true
      score: 1.0
      details:
        companies_checked: 3
        titles_checked: 3
        dates_checked: 6
        violations: []
    
    - name: "skill_validator"
      passed: true
      score: 1.0
      details:
        original_skills: 12
        tailored_skills: 12
        new_skills: []
        removed_skills: []
    
    - name: "quality_validator"
      passed: true
      score: 0.85
      details:
        keyword_coverage: 0.88
        keyword_density: 0.12
        readability: 65
        warnings:
          - "Section 'experience.role[0]' has 7 bullets (max recommended: 6)"
          - "Keyword 'asynchronous' used in 2 sections but not in skills section"
```

---

## SECTION 14: RESUME VERSIONING

### 14.1 Version Hierarchy

```
MasterResume (source of truth — user authored)
    │
    ├── ResumeVersion v1 (generic — first upload)
    │       │
    │       ├── TailoredVersion v1 (job A, iteration 1)
    │       ├── TailoredVersion v2 (job A, iteration 2)
    │       │
    │       └── TailoredVersion v1 (job B, iteration 1)
    │
    └── ResumeVersion v2 (user edited)
            │
            ├── TailoredVersion v1 (job A, iteration 1)
            └── TailoredVersion v1 (job C, iteration 1)
```

### 14.2 Version Structure

```yaml
ResumeVersion:
  id: UUID
  master_resume_id: UUID
  job_id: UUID           # NULL for generic (un-tailored) versions
  
  # Identity
  version_number: int    # Per (master_resume, job_id) pair
  version_label: str     # "Tailored for Senior Backend Engineer at Acme Corp"
  
  # Lifecycle
  status: str
    # draft | tailoring | ats_pending | ats_evaluated | approved | superseded
    # | max_iterations | failed
  
  # Content (dual format)
  content_json: {
    summary: {text: str, keywords: [str]},
    skills: [{name: str, proficiency: str, category: str, is_emphasized: bool}],
    experience: [{company, title, dates, bullets: [{text, keywords}]}],
    projects: [{name, description, technologies, bullets}],
    education: [{institution, degree, field, dates}]
  }
  content_markdown: str
  
  # Tailoring metadata
  tailoring_notes: str   # AI summary of changes made
  tailoring_strategy: str  # conservative | moderate | aggressive
  tailoring_version: str   # Engine version that created this
  
  # Scoring
  ats_score: Decimal    # Denormalized from ATSEvaluation
  ats_evaluation_id: UUID
  
  # Approval
  is_approved: bool
  approved_by: UUID
  approved_at: datetime
  
  # Artifacts
  s3_pdf_key: str
  s3_markdown_key: str
```

### 14.3 Version History

```yaml
ResumeVersionHistory:
  id: UUID
  resume_version_id: UUID
  previous_status: str | null
  new_status: str
  change_reason: str     # "ATS evaluation completed", "Human approved", "Tailoring started"
  ats_score: Decimal     # Snapshot at transition
  metadata_json: {
    tailoring_duration_ms: 12345,
    keyword_coverage: 0.85,
    sections_modified: ["summary", "skills", "experience"],
    ai_calls_made: 3,
    validation_score: 0.95
  }
  created_by: str        # "system", "user", "agent"
  created_at: datetime
```

### 14.4 Version Comparison

```yaml
version_comparison:
  diff_types:
    section_added: "New section in tailored version"
    section_removed: "Section removed from tailored version"
    section_modified: "Section content changed"
    skill_reordered: "Skill position changed"
    bullet_rewritten: "Bullet point text changed"
    bullet_added: "New bullet point added"
    bullet_removed: "Bullet point removed"
    keyword_added: "New keyword detected"
  
  comparison_output:
    sections_changed: ["summary", "skills", "experience[0]"]
    skills_reordered: 4
    bullets_rewritten: 6
    keywords_added: 12
    keywords_removed: 0
    facts_preserved: true
```

---

## SECTION 15: LATEX GENERATION STRATEGY

### 15.1 Purpose

Support academic, research, and engineering roles that require LaTeX-formatted resumes. Also support Overleaf project export for collaborative editing.

### 15.2 LaTeX Pipeline

```
Tailored Resume Content (JSONB)
        │
        ▼
┌──────────────────────────────────────────────────────────┐
│                  LATEX GENERATION PIPELINE                  │
│                                                           │
│  1. TEMPLATE SELECTION                                     │
│     - Pick template based on role type                     │
│     - Options: engineering, research, academic, general    │
│     - Supports single-file and multi-file projects         │
│                                                           │
│  2. CONTENT MAPPING                                        │
│     - Map JSON sections to LaTeX commands                  │
│     - \section{Experience} → experience entries           │
│     - \subsection{Company Name} → role details             │
│     - \textbf{} for emphasis                               │
│     - \begin{itemize} for bullet points                   │
│                                                           │
│  3. MULTI-FILE ASSEMBLY (for complex projects)             │
│     - main.tex: document class, packages, includes        │
│     - education.tex: education section                    │
│     - experience.tex: experience section                   │
│     - skills.tex: skills section                          │
│     - projects.tex: projects section                      │
│                                                           │
│  4. OVERLEAF EXPORT (optional)                             │
│     - Create ZIP with all .tex files + assets             │
│     - Include .latexrc if needed                          │
│     - Compatible with Overleaf import                     │
│                                                           │
│  5. PDF GENERATION                                         │
│     - Compile with pdflatex or xelatex                    │
│     - Handle bibliography if needed                       │
│     - Error handling: retry with different engine         │
│                                                           │
│  6. ARTIFACT STORAGE                                       │
│     - Upload PDF to S3                                     │
│     - Upload ZIP to S3 (Overleaf projects)                │
│     - Store keys in ResumeVersion record                   │
│                                                           │
└──────────────────────────────────────────────────────────┘
```

### 15.3 Template Structure

```yaml
latex_templates:
  engineering:
    class: "article"
    packages:
      - "geometry (1 inch margins)"
      - "hyperref (clickable links)"
      - "fontawesome (icons)"
      - "enumitem (compact lists)"
      - "xcolor (subtle accents)"
    structure:
      - "Header: name, contact, links"
      - "Summary section"
      - "Skills section (multicolumn)"
      - "Experience section"
      - "Projects section"
      - "Education section"
  
  research:
    class: "article"
    packages:
      - "natbib (bibliography)"
      - "amsmath, amssymb"
      - "algorithm, algorithmic"
    structure:
      - "Header: name, affiliation, ORCID"
      - "Research interests"
      - "Publications (with bibtex)"
      - "Experience section"
      - "Education section"
      - "Awards and honors"
  
  multi_file:
    structure:
      - "main.tex: includes setup + all sections"
      - "sections/header.tex"
      - "sections/experience.tex"
      - "sections/education.tex"
      - "sections/publications.tex"
      - "sections/skills.tex"
```

### 15.4 LaTeX Generation Rules

```yaml
latex_rules:
  ats_compatibility:
    - "No custom fonts (use LaTeX default or standard)"
    - "No complex formatting (tables, columns, graphics)"
    - "Use \textbf{} sparingly (ATS reads it as emphasis)"
    - "Avoid \rule, \hfill, and decorative elements"
  
  file_limits:
    max_includes: 10       # Per project
    max_file_size: "1 MB"  # Per .tex file
    max_images: 0          # No images in ATS-compatible resumes
  
  compilation:
    passes: 2              # For cross-references
    engine: "pdflatex"     # Default (most compatible)
    fallback: "xelatex"    # For Unicode-heavy content
    timeout: "30s"         # Max compilation time
```

---

## SECTION 16: CHANGE LOG SYSTEM

### 16.1 Change Log Structure

Every tailoring operation produces a structured change log that is stored in `ResumeVersion.tailoring_notes` and `ResumeVersionHistory.metadata_json`.

```yaml
ChangeLog:
  version: "1.0"
  tailored_at: datetime
  tailoring_strategy: "moderate"
  tailoring_duration_ms: 12345
  
  sections_modified:
    - section: "summary"
      action: "rewritten"
      keywords_added: ["distributed systems", "microservices", "scalable"]
      original_word_count: 45
      new_word_count: 52
    
    - section: "skills"
      action: "reordered"
      skills_promoted: ["Python", "FastAPI", "Kubernetes"]
      skills_demoted: ["React", "MongoDB"]
    
    - section: "experience[0]"
      role: "Senior Backend Engineer at Acme Corp"
      action: "bullets_rewritten"
      bullets_total: 5
      bullets_rewritten: 3
      bullets_kept: 2
      keywords_integrated: ["microservices", "distributed", "event-driven"]
  
  ai_used: true
  ai_calls: 2
  ai_models: ["qwen2.5:7b"]
  
  validation:
    passed: true
    score: 0.95
    warnings: 1
    blockers: 0
  
  changes_by_type:
    reordered_skills: 4
    rewritten_bullets: 3
    reordered_projects: 1
    reordered_experience: 0
    summary_rewritten: true
    keywords_added: 14
    keywords_removed: 0
    facts_modified: 0
```

### 16.2 Change Diff Format

```yaml
change_diff:
  skill_reordering:
    - skill: "Python"
      from_position: 3
      to_position: 1
      reason: "Job requires Python as primary language"
    
    - skill: "React"
      from_position: 1
      to_position: 8
      reason: "Job does not require frontend skills"
  
  bullet_rewrite:
    - experience_index: 0
      bullet_index: 2
      original: "Built backend services for the platform"
      tailored: "Designed and built scalable microservices for the distributed platform"
      changes:
        - type: "keyword_addition"
          keyword: "scalable"
        - type: "keyword_addition"
          keyword: "microservices"
        - type: "keyword_addition"
          keyword: "distributed"
        - type: "rephrase"
          description: "More active language, better formatted"
      fact_preserved: true
```

### 16.3 Change Log Storage

```yaml
storage:
  location: "ResumeVersion.tailoring_notes (JSONB text)"
  also: "ResumeVersionHistory.metadata_json"
  retention: "Permanent — change logs are immutable"
  size: "~2 KB per tailoring run"
  searchable: false (metadata only)
```

---

## SECTION 17: QUALITY SCORING

### 17.1 Score Dimensions

```yaml
quality_scores:
  keyword_coverage:
    weight: 0.35
    description: "How well job keywords are represented in tailored resume"
    components:
      must_have: 0.50     # % of required keywords present
      should_have: 0.30   # % of preferred keywords present
      nice_to_have: 0.20  # % of optional keywords present
    formula: "must_have × 0.5 + should_have × 0.3 + nice_to_have × 0.2"
    target: "> 0.80"
  
  tailoring_quality:
    weight: 0.25
    description: "How appropriately the resume was tailored"
    components:
      strategy_alignment: 0.30   # Did we follow the selected strategy?
      section_balance: 0.20      # Are all sections optimized appropriately?
      relevance_improvement: 0.30  # Did relevance scores improve?
      over_tailoring_penalty: 0.20  # Penalty for excessive changes
    over_tailoring_signals:
      - "> 80% of bullets rewritten"
      - "Every paragraph starts with same keyword"
      - "Summary exceeds 100 words"
    target: "> 0.75"
  
  consistency:
    weight: 0.20
    description: "Internal consistency across all sections"
    components:
      fact_preservation: 0.40    # 100% → 1.0, any failure → 0
      cross_reference: 0.30      # Skills in bullet match skill section
      contradiction_free: 0.30   # No statements contradict each other
    target: "> 0.90"
  
  readability:
    weight: 0.20
    description: "Human readability and ATS compatibility"
    components:
      flesch_reading_ease: 0.30     # Target: 60-70
      avg_sentence_length: 0.20     # Target: 15-20 words
      keyword_density: 0.30         # Target: 0.05-0.15 (5-15%)
      ats_format_score: 0.20        # No tables, columns, graphics
    target: "> 0.70"
```

### 17.2 Score Aggregation

```
quality_score = (
    keyword_coverage × 0.35 +
    tailoring_quality × 0.25 +
    consistency × 0.20 +
    readability × 0.20
)

where each component is normalized to 0.0-1.0

Interpretation:
  excellent:   > 0.85 → "Ready for submission"
  good:        0.70-0.85 → "Minor improvements recommended"
  fair:        0.50-0.70 → "Significant improvements needed"
  poor:        < 0.50 → "Regenerate"
```

### 17.3 Section-Level Quality

Each section independently scored:

```yaml
section_quality:
  summary:
    score: 0.82
    keyword_usage: "Good — 3 of 4 must_have keywords integrated"
    readability: 68 (Flesch)
    length: "52 words (target: 40-60)"
    issues: []
  
  skills:
    score: 0.90
    coverage: "12 of 12 job-relevant skills present"
    ordering: "Matching skills in top positions"
    issues: []
  
  experience[0]:
    score: 0.75
    bullet_quality: "3 of 5 bullets rewritten effectively"
    keyword_integration: "2 of 3 must_have keywords present"
    issues:
      - "Bullet 4 lacks keyword integration"
      - "Bullet 5 is too long (3 lines)"
```

---

## SECTION 18: TESTING STRATEGY

### 18.1 Test Categories

```yaml
test_categories:
  unit_tests:
    scope: "Individual analyzers, optimizers, validators"
    count_target: "200+"
    
    jd_analyzer:
      - "Extracts required skills correctly"
      - "Correctly categorizes required vs preferred"
      - "Handles malformed/missing descriptions"
      - "Detects years of experience from various formats"
    
    resume_analyzer:
      - "Builds correct fact catalog"
      - "Classifies facts correctly (protected/modifiable)"
      - "Handles empty sections gracefully"
      - "Correctly infers technologies from bullets"
    
    skill_optimizer:
      - "Reorders skills correctly by relevance"
      - "Never removes skills"
      - "Handles empty skill lists"
      - "Preserves original order for equal relevance"
    
    validators:
      - "Catches date modification"
      - "Catches company name modification"
      - "Catches skill invention"
      - "Passes valid tailored content"
  
  integration_tests:
    scope: "Full pipelines, analyzer → optimizer → validator"
    count_target: "50+"
    
    full_tailoring:
      - "End-to-end tailoring produces valid output"
      - "All prohibited rules pass"
      - "ATS score improves vs master resume"
      - "Keyword coverage meets threshold"
    
    multiple_jobs:
      - "Tailor same resume for 3 different jobs"
      - "Each version is correctly scoped to its job"
      - "No cross-version contamination"
    
    error_handling:
      - "Pipeline fails gracefully on malformed input"
      - "Pipeline recovers from AI timeout"
      - "Pipeline handles empty job description"
  
  fact_preservation_tests:
    scope: "Validate 100% fact preservation"
    count_target: "100+"
    
    test_inputs:
      - "Resume with 5+ experience entries"
      - "Resume with complex date ranges"
      - "Resume with multiple education entries"
      - "Resume with 30+ skills"
      - "Resume with long-form publications"
    
    assertions:
      - "All company names unchanged"
      - "All dates unchanged"
      - "All titles unchanged"
      - "All education records unchanged"
      - "No skills added that weren't in original"
  
  keyword_coverage_tests:
    scope: "Measure keyword integration quality"
    count_target: "50+"
    
    metrics:
      - "Must-have keyword coverage > 0.85"
      - "Should-have keyword coverage > 0.70"
      - "Keyword density < 0.20"
      - "No keyword stuffing detected"
  
  regression_tests:
    scope: "Prevent quality degradation over time"
    count_target: "100+ (growing)"
    
    approach:
      - "Store test cases with expected outputs"
      - "Run on every significant change"
      - "Compare: keyword_coverage, fact_preservation, quality_score"
      - "Alert on any metric regression > 5%"
    
    test_bank:
      - "100 real job descriptions (varied roles)"
      - "50 real resumes (varied profiles)"
      - "Edge cases: very short JDs, very long resumes"
```

### 18.2 Test Data

```yaml
test_data:
  synthetic:
    generator: "Factory-based resume builder"
    coverage:
      - "All role categories (backend, frontend, ml, etc.)"
      - "All seniority levels (junior → director)"
      - "All industries (fintech, healthcare, saas, etc.)"
      - "Varied experience (0-20 years)"
      - "Varied education (no degree → PhD)"
    
    purpose: "Unit and integration tests"
  
  real:
    source: "Anonymized user data (with consent)"
    coverage: "100 anonymized resume + JD pairs"
    labeling: "Human-verified optimal tailoring"
    purpose: "Regression and quality benchmarks"
```

### 18.3 Test Automation

```yaml
test_automation:
  ci_pipeline:
    - "Unit tests on every PR"
    - "Integration tests on PR to main"
    - "Full regression suite nightly"
    - "Benchmark comparison weekly"
  
  quality_gates:
    - "Unit tests: 100% pass"
    - "Fact preservation: 100% (zero tolerance)"
    - "Keyword coverage: > 80% must-have"
    - "No regression in quality score"
    - "Tailoring pipeline completes for all test cases"
  
  benchmarking:
    frequency: "Weekly"
    metrics:
      - "Average tailoring duration"
      - "AI call success rate"
      - "Validation pass rate"
      - "Keyword coverage distribution"
    alerting:
      - "P95 duration > 45s"
      - "AI success rate < 95%"
      - "Validation pass rate < 99%"
```

---

## SECTION 19: SCALABILITY REVIEW

### 19.1 Scale Assumptions

```yaml
scale_targets:
  users: 100,000
  master_resumes: 150,000       # 1.5 per user avg
  tailored_versions: 5,000,000  # 50 per user avg (3 iterations × 15 jobs)
  
  daily_tailoring:
    peak: 10,000                # ATS optimization runs per hour
    average: 50,000             # Per day
    concurrent: 200             # Max parallel tailoring requests
  
  storage:
    content_json: "~5 KB per version"
    content_markdown: "~3 KB per version"
    s3_pdf: "~100 KB per version"
    s3_markdown_file: "~3 KB per version"
    
    total_database: "5M × 8 KB = 40 GB (content only)"
    total_s3: "5M × 103 KB = 515 GB"
```

### 19.2 Storage Strategy

```yaml
storage_strategy:
  postgresql:
    resume_versions:
      rows: "5,000,000"
      strategy: "Partition by created_at (monthly)"
      row_size: "~2 KB (excluding JSONB content)"
      JSONB_content: "Separate table or columnar compression"
      index_strategy:
        - "user_id + job_id (lookup)"
        - "master_resume_id + version_number (unique)"
        - "created_at (time-based queries)"
        - "status (filter by lifecycle)"
    
    resume_version_history:
      rows: "20,000,000"  # ~4 history entries per version
      strategy: "Partition by created_at (monthly)"
      retention: "Permanent"
  
  s3_minio:
    resume_pdfs:
      count: "5,000,000"
      size: "500 GB"
      strategy: "Version prefix: resumes/{user_id}/{version_id}.pdf"
      lifecycle: "Retain for 2 years, then archive to cold storage"
    
    resume_markdown:
      count: "5,000,000"
      size: "15 GB"
      strategy: "Same path structure as PDF"
```

### 19.3 Generation Performance

```yaml
performance:
  rules_only (conservative):
    p50: "<1 second"
    p95: "<3 seconds"
    p99: "<5 seconds"
    bottleneck: "Skill taxonomy lookup"
    optimization: "In-memory taxonomy (50 MB loaded at startup)"
  
  ai_assisted (moderate/aggressive):
    p50: "<15 seconds"
    p95: "<30 seconds"
    p99: "<45 seconds"
    bottleneck: "Ollama inference (2-5 seconds per call)"
    optimization: "Parallel AI calls across sections (3 concurrent)"
  
  batch_tailoring:
    throughput: "20 resumes/minute (AI-assisted)"
    throughput: "100 resumes/minute (rules-only)"
    bottleneck: "Ollama GPU contention"
    optimization: "Dedicated GPU for tailoring inference"
  
  ai_gpu_requirements:
    single_user: "1× GPU (RTX 3060 12GB or better)"
    peak_200_concurrent: "4× GPU (RTX 4090 24GB each)"
    embedding_model: "BGE-M3 (4GB VRAM)"
    generation_model: "Qwen 2.5 7B (8GB VRAM)"
```

### 19.4 Caching Strategy

```yaml
caching:
  in_memory:
    skill_taxonomy:
      size: "50 MB"
      refresh: "On deploy"
    templates:
      size: "1 MB"
      refresh: "On deploy"
    strategy_config:
      size: "100 KB"
      refresh: "On deploy"
  
  redis:
    jd_analysis_cache:
      key: "tailoring:jd:analysis:{job_id}"
      ttl: "24 hours"
      invalidate: "On job update"
      size: "~3 KB per job"
    
    resume_analysis_cache:
      key: "tailoring:resume:analysis:{resume_id}"
      ttl: "1 hour"
      invalidate: "On resume update"
      size: "~5 KB per resume"
    
    tailoring_result_cache:
      key: "tailoring:result:{resume_id}:{job_id}:{strategy}"
      ttl: "15 minutes"
      size: "~8 KB per result"
```

### 19.5 Bottleneck Analysis

```yaml
bottlenecks:
  ai_inference:
    risk: "Ollama latency for 200 concurrent requests"
    mitigation: "Request queue with priority; fallback to rules-only"
    capacity: "1 GPU handles ~10 concurrent AI calls"
    
  storage_write:
    risk: "5M versions, 20M history records"
    mitigation: "Partitioning, batch inserts for history"
  
  taxonomy_lookup:
    risk: "5000+ skill taxonomy lookups per tailoring"
    mitigation: "In-memory trie structure, O(1) lookups"
  
  pdf_generation:
    risk: "LaTeX compilation is CPU-intensive"
    mitigation: "Async generation, result caching, wkhtmltopdf as fallback"
```

---

## SECTION 20: FINAL RECOMMENDATIONS

### 20.1 Architecture Decisions

```yaml
architectural_decisions:
  decision_1_fact_catalog:
    choice: "Pre-compute fact catalog before any modification"
    rationale: "Enables 100% fact preservation verification; single source of truth"
    tradeoff: "Initial analysis pass adds ~500ms to pipeline"
  
  decision_2_three_tier_strategy:
    choice: "Conservative / Moderate / Aggressive strategies"
    rationale: "Matches tailoring intensity to gap severity; prevents over-tailoring"
    tradeoff: "More complex than single strategy, but safer"
  
  decision_3_ai_for_rewriting_only:
    choice: "AI rewrites text only where facts exist; never invents"
    rationale: "Zero hallucination tolerance for resume content"
    tradeoff: "AI cannot fill genuine experience gaps"
  
  decision_4_input_guard_pattern:
    choice: "Strip protected fields from AI context"
    rationale: "AI cannot modify what it cannot see — defense in depth"
    tradeoff: "AI has less context, may produce less coherent output"
  
  decision_5_dual_format_storage:
    choice: "JSONB structured + Markdown rendered for every version"
    rationale: "JSON for machine editing, Markdown for human review"
    tradeoff: "2× storage per version (~8 KB total)"
  
  decision_6_rules_over_ai_for_scoring:
    choice: "Quality scoring is entirely rule-based"
    rationale: "Deterministic, auditable, explainable quality metrics"
    tradeoff: "Cannot capture 'vibe' quality that humans perceive"
  
  decision_7_parallel_ai_calls:
    choice: "Parallel AI calls per section (max 4 concurrent)"
    rationale: "Reduces latency from 30s to 15s for AI-assisted tailoring"
    tradeoff: "Requires Ollama to handle concurrent requests"
```

### 20.2 Risk Assessment

```yaml
risks:
  risk_1_ai_hallucination:
    likelihood: "Medium"
    impact: "Critical"
    mitigation: "Input guard + output guard + fact catalog validation"
    description: "AI adds skills, experience, or metrics not in original resume"
    detection: "Every AI output compared against fact catalog"
    recovery: "Block version creation, retry with stricter constraints"
  
  risk_2_keyword_stuffing:
    likelihood: "Medium"
    impact: "High"
    mitigation: "Density checks, readability minimum, natural language validator"
    description: "Over-optimization makes resume unreadable to humans"
  
  risk_3_taxonomy_staleness:
    likelihood: "High"
    impact: "Medium"
    mitigation: "Quarterly taxonomy updates; automated new-skill detection"
    description: "New technologies not recognized -> not optimized for"
  
  risk_4_over_tailoring:
    likelihood: "Medium"
    impact: "Medium"
    mitigation: "Strategy depth limits; user-configurable intensity"
    description: "Resume tailored so aggressively it no longer represents the user"
  
  risk_5_version_explosion:
    likelihood: "High"
    impact: "Low"
    mitigation: "Version auto-increment, archival of unused versions"
    description: "ATS optimization loop creates 3 versions per job × many jobs"
  
  risk_6_latex_compilation_failure:
    likelihood: "Low"
    impact: "Medium"
    mitigation: "Fallback to Markdown → PDF; pre-compilation validation"
    description: "Complex LaTeX template fails to compile"
```

### 20.3 Production Checklist

```yaml
pre_launch:
  critical:
    - "Fact catalog verified against 50 real resumes"
    - "All prohibited modification rules pass 100% of test cases"
    - "AI hallucination rate: 0% across 100 test tailoring runs"
    - "Keyword coverage > 80% for must-have keywords"
    - "Validation engine passes all test cases"
    - "Version creation + history recording functional"
    - "S3 artifact storage configured (PDF + markdown)"
    - "Ollama deployed with Qwen 2.5 7B model"
  
  important:
    - "Template library populated (min 3 templates)"
    - "Skill taxonomy loaded with 5000+ entries"
    - "LaTeX generation tested with all templates"
    - "Change log system verified for completeness"
    - "Quality scoring calibrated against human judgment"
    - "Error handling tested: AI timeout, invalid input, empty JD"
  
  nice_to_have:
    - "Overleaf ZIP export tested"
    - "Batch tailoring pipeline operational"
    - "Feedback loop: user approval improves future tailoring"
    - "A/B test framework: conservative vs aggressive strategies"

post_launch_week_1:
  - "Monitor: tailoring success rate (>99%)"
  - "Monitor: AI hallucination rate (must be 0)"
  - "Monitor: average tailoring duration (<30s)"
  - "Survey 20 users on tailored resume quality"
  - "Check version creation volume vs expectations"

post_launch_month_1:
  - "Compute user approval rate (>85%)"
  - "Analyze which sections benefit most from tailoring"
  - "Collect mis-tailoring examples for improvement"
  - "Review and expand skill taxonomy for gaps"
  - "A/B test: rules-only vs AI-assisted quality comparison"
```

### 20.4 Future Improvements

```yaml
phase_2:
  multi_model_ai:
    description: "Use different models for different sections"
    details:
      summary: "Qwen 2.5 32B (quality tier)"
      bullets: "Qwen 2.5 7B (speed tier)"
      keyword_optimization: "Phi-4 14B (balanced)"
  
  personalization:
    description: "Learn user's tailoring preferences"
    details:
      - "Track which versions user approves"
      - "Learn preferred writing style (formal vs conversational)"
      - "Adjust strategy intensity based on past approvals"
  
  domain_specific_templates:
    description: "Templates optimized for specific industries"
    details:
      - "Engineering: technical skills first, metrics-heavy"
      - "Design: portfolio links, visual hierarchy"
      - "Management: team size, budget, strategic impact"
      - "Academic: publications, research, teaching"

phase_3:
  real_time_collaboration:
    description: "User edits tailored version in real-time"
    approach: "WebSocket-based collaborative editing"
    integration: "Overleaf-like editor embedded in dashboard"
  
  self_improving_engine:
    description: "Engine improves based on ATS score outcomes"
    approach: "Correlate tailoring changes with ATS score changes"
    learning: "Which modifications consistently improve scores"
  
  multilingual_tailoring:
    description: "Tailor resumes in multiple languages"
    approach: "BGE-M3 multilingual embeddings; per-language templates"
    languages: ["English", "Spanish", "French", "German", "Japanese"]

phase_4:
  agentic_tailoring:
    description: "AI agent autonomously iterates on resume"
    approach: "AgentRun with multiple AI calls, self-validation, score-driven iteration"
    integration: "Links to ATS evaluator for closed-loop improvement"
    
  competitive_analysis:
    description: "Analyze how resume compares to similar candidates"
    approach: "Anonymized aggregation of resumes for same role category"
    output: "Skill percentile rankings, experience benchmarks"
```

---

## APPENDIX A: TAILORING RULES SUMMARY

```yaml
# Quick reference: what can and cannot be modified

summary_section:
  can: "Rewrite content, reorder sentences, integrate keywords"
  cannot: "Add experience not in resume, change tone contradicting role"

skills_section:
  can: "Reorder, group by category, emphasize matching skills"
  cannot: "Add new skills, remove skills, change proficiency"

experience_bullets:
  can: "Rewrite text, reorder, integrate keywords, emphasize metrics"
  cannot: "Change company, title, dates; invent achievements; change metrics"

projects_section:
  can: "Reorder, select bullets, emphasize matching tech"
  cannot: "Change project name, description, dates; invent outcomes"

education_section:
  can: "Reorder (if multiple entries)"
  cannot: "Change institution, degree, field, GPA, dates"

ALL SECTIONS:
  never:
    - "Invent experience"
    - "Inflate dates or metrics"
    - "Add skills not verified"
    - "Change company names, job titles"
    - "Modify degree names or institutions"
    - "Claim team achievements as individual"
```

---

## APPENDIX B: QUALITY SCORE WEIGHTS CONFIGURATION

```yaml
# config/tailoring_weights.yaml

quality_scoring:
  keyword_coverage: 0.35
    must_have_weight: 0.50
    should_have_weight: 0.30
    nice_to_have_weight: 0.20
  
  tailoring_quality: 0.25
    strategy_alignment: 0.30
    section_balance: 0.20
    relevance_improvement: 0.30
    over_tailoring_penalty: 0.20
  
  consistency: 0.20
    fact_preservation: 0.40
    cross_reference: 0.30
    contradiction_free: 0.30
  
  readability: 0.20
    flesch_ease: 0.30
    sentence_length: 0.20
    keyword_density: 0.30
    ats_format: 0.20

strategy_depths:
  conservative:
    max_bullets_rewritten: 0.20  # 20% of total bullets
    max_summary_rewrite: "keyword_insertion"
    ai_use: false
  
  moderate:
    max_bullets_rewritten: 0.40
    max_summary_rewrite: "partial_rewrite"
    ai_use: true
  
  aggressive:
    max_bullets_rewritten: 0.70
    max_summary_rewrite: "full_rewrite"
    ai_use: true

thresholds:
  min_keyword_coverage: 0.70
  max_keyword_density: 0.20
  min_readability: 50
  max_bullets_per_role: 6
  max_bullets_per_project: 4
  max_summary_words: 100
```

---

*End of Resume Tailoring Engine Architecture Document v1.0*
