# Job Matching Engine Architecture
## AI-Powered Job Search Operating System

**Document Type:** Architecture Specification
**Version:** 1.0
**Status:** Draft
**Precedes:** Implementation of matching, scoring, ranking, and explanation services

---

## Table of Contents

1. [System Overview](#section-1-system-overview)
2. [Project Structure](#section-2-project-structure)
3. [Matching Pipeline](#section-3-matching-pipeline)
4. [User Profile Model](#section-4-user-profile-model)
5. [Job Feature Model](#section-5-job-feature-model)
6. [Feature Extraction Engine](#section-6-feature-extraction-engine)
7. [Scoring Engine](#section-7-scoring-engine)
8. [Skill Matching Engine](#section-8-skill-matching-engine)
9. [Experience Matching Engine](#section-9-experience-matching-engine)
10. [Embedding Matching](#section-10-embedding-matching)
11. [Hybrid Matching Strategy](#section-11-hybrid-matching-strategy)
12. [Job Ranking Engine](#section-12-job-ranking-engine)
13. [Match Explanation Engine](#section-13-match-explanation-engine)
14. [Gap Analysis Engine](#section-14-gap-analysis-engine)
15. [Learning System](#section-15-learning-system)
16. [AI Integration](#section-16-ai-integration)
17. [Evaluation Framework](#section-17-evaluation-framework)
18. [Scalability Review](#section-18-scalability-review)
19. [Open Source Tooling](#section-19-open-source-tooling)
20. [Final Recommendations](#section-20-final-recommendations)

---

## SECTION 1: SYSTEM OVERVIEW

### 1.1 Purpose

The Job Matching Engine is the core intelligence layer that connects job seekers with the most relevant opportunities. It transforms raw profile data and job postings into a ranked, explained, and actionable list of matches.

Unlike simple keyword-matching systems, this engine understands semantic relationships between skills, experience contexts, career trajectories, and role requirements. It bridges the gap between what the user has done and what they could do next.

### 1.2 Responsibilities

- **Profile Ingestion:** Collect and normalize user profile data from multiple sources (resume, manual input, linked profiles)
- **Job Understanding:** Parse and structure job postings into a feature-rich representation
- **Multi-Dimensional Scoring:** Evaluate compatibility across skills, experience, location, salary, culture, and career trajectory
- **Ranked Output:** Produce a deduplicated, ranked list of jobs ordered by overall match quality
- **Explainability:** Generate human-readable explanations for every match score
- **Gap Identification:** Surface missing skills, experience, or qualifications
- **Feedback Integration:** Learn from user interactions (saves, applies, rejects) to improve future matches

### 1.3 Inputs

| Input | Source | Format | Cardinality |
|---|---|---|---|
| User Profile | UserProfile table | Structured (JSONB) | 1 per user |
| Master Resume | MasterResume table | Structured (JSONB) + Markdown | 1-N per user |
| Resume Skills | UserSkill + ResumeSkill tables | Normalized rows | 10-100 per user |
| Experience | ResumeExperience table | Normalized rows | 1-20 per user |
| Education | ResumeEducation table | Normalized rows | 1-5 per user |
| Career Preferences | UserPreferences table | Structured (JSONB) | 1 per user |
| Discovered Jobs | Job table | Structured rows | Unlimited |
| Job Descriptions | Job.description_md | Markdown | 1 per job |
| Company Data | Company table | Structured | 1 per company |
| User Feedback | SavedJob, RejectedJob, Application | Status rows | Per interaction |

### 1.4 Outputs

| Output | Destination | Format | Purpose |
|---|---|---|---|
| JobMatch | job_matches table | Row with score + metadata | Persistent storage |
| Ranked Job Feed | API response | JSON array | User-facing dashboard |
| Match Explanation | JobMatch.match_reasons | JSONB | Why this match? |
| Gap Analysis | JobMatch.match_gaps | JSONB | What's missing? |
| User Feedback Signal | Feedback system | Event | ML pipeline input |

### 1.5 Success Metrics

| Metric | Target | How |
|---|---|---|
| Match Precision | >80% top-10 relevance | User saves/interested rate |
| Match Recall | >90% of desired jobs surfaced | Coverage against manual search |
| Application Conversion | 2x vs keyword search | Applied / matched ratio |
| User Satisfaction Score | >4.0/5 | In-app rating of match quality |
| Explanation Quality | >4.0/5 | User rating of "why this match" |
| Match Latency (sync) | <500ms p95 | API response time for single match |
| Match Latency (batch) | <5 min for 1000 jobs | Background matching for feed |
| Cold Start Coverage | >70% initial match quality | No prior interaction data |

### 1.6 Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                      JOB MATCHING ENGINE                          │
│                                                                   │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐       │
│  │  PROFILE      │    │  FEATURE      │    │  JOB          │       │
│  │  COLLECTOR    │───▶│  EXTRACTOR    │    │  COLLECTOR    │       │
│  └──────────────┘    └──────┬───────┘    └──────┬───────┘       │
│                              │                    │               │
│                              ▼                    ▼               │
│                    ┌──────────────────────────────────┐          │
│                    │      USER FEATURE VECTOR          │          │
│                    │      JOB FEATURE VECTOR            │          │
│                    └───────────────┬──────────────────┘          │
│                                    │                              │
│                                    ▼                              │
│         ┌─────────────────────────────────────────────────┐      │
│         │           HYBRID MATCHING ENGINE                 │      │
│         │  ┌───────────┐ ┌──────────┐ ┌───────────────┐   │      │
│         │  │  RULES     │ │ EMBEDDING│ │   AI REVIEW   │   │      │
│         │  │  SCORING   │ │  SCORING │ │   (OLLAMA)    │   │      │
│         │  └───────────┘ └──────────┘ └───────────────┘   │      │
│         └─────────────────────┬───────────────────────────┘      │
│                               │                                   │
│                               ▼                                   │
│         ┌─────────────────────────────────────────────────┐      │
│         │           SCORE AGGREGATION                      │      │
│         │  Weighted → Normalized → Confidence-Weighted     │      │
│         └─────────────────────┬───────────────────────────┘      │
│                               │                                   │
│                               ▼                                   │
│         ┌─────────────────────────────────────────────────┐      │
│         │           RANKING ENGINE                          │      │
│         │  Sort → Tie-Break → Boost → Deduplicate          │      │
│         └─────────────────────┬───────────────────────────┘      │
│                               │                                   │
│                               ▼                                   │
│         ┌─────────────────────────────────────────────────┐      │
│         │           EXPLANATION ENGINE                      │      │
│         │  Score Breakdown → Strengths → Gaps → Advice     │      │
│         └─────────────────────┬───────────────────────────┘      │
│                               │                                   │
│                               ▼                                   │
│         ┌─────────────────────────────────────────────────┐      │
│         │                OUTPUT ADAPTER                     │      │
│         │  JobMatch → API Response → Dashboard Feed         │      │
│         └─────────────────────────────────────────────────┘      │
│                                                                   │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
              ┌─────────────────────────────┐
              │     STORAGE / FEEDBACK       │
              │  job_matches | saved_jobs    │
              │  rejected_jobs | applications│
              └─────────────────────────────┘
```

---

## SECTION 2: PROJECT STRUCTURE

### 2.1 Directory Layout

```
backend/
└── app/
    └── domains/
        └── matching/                    # Job Matching Bounded Context
            ├── __init__.py
            │
            ├── models.py                # JobMatch + supporting data structures
            ├── schemas.py               # Pydantic models for matching I/O
            ├── errors.py                # Matching-specific exceptions
            │
            ├── profiles/                # Profile collection & normalization
            │   ├── __init__.py
            │   ├── collector.py         # Aggregate user data from domain models
            │   ├── normalizer.py        # Normalize profile to canonical form
            │   └── enricher.py          # Enrich profile with derived attributes
            │
            ├── features/                # Feature extraction for both user & job
            │   ├── __init__.py
            │   ├── base.py              # Abstract FeatureExtractor interface
            │   ├── skill_extractor.py   # Technical & soft skill extraction
            │   ├── experience_extractor.py  # YOE, role, industry extraction
            │   ├── role_extractor.py    # Role categorization
            │   ├── tech_extractor.py    # Technology stack parsing
            │   ├── domain_extractor.py  # Domain expertise detection
            │   └── salary_extractor.py  # Salary range extraction
            │
            ├── scoring/                 # Scoring engines
            │   ├── __init__.py
            │   ├── base.py              # Abstract Scorer interface
            │   ├── skill_scorer.py      # Skill match scoring
            │   ├── experience_scorer.py # Experience match scoring
            │   ├── role_scorer.py       # Role match scoring
            │   ├── location_scorer.py   # Location match scoring
            │   ├── salary_scorer.py     # Salary match scoring
            │   ├── industry_scorer.py   # Industry match scoring
            │   ├── remote_scorer.py     # Remote preference scoring
            │   ├── career_scorer.py     # Career goal scoring
            │   └── aggregator.py        # Weighted score aggregation
            │
            ├── ranking/                 # Ranking & boosting
            │   ├── __init__.py
            │   ├── ranker.py            # Primary ranking logic
            │   ├── booster.py           # Freshness, salary, remote boosts
            │   └── deduplicator.py      # Remove duplicate/overlapping jobs
            │
            ├── embeddings/              # Vector-based matching
            │   ├── __init__.py
            │   ├── embedder.py          # Text → Vector conversion
            │   ├── qdrant_client.py     # Qdrant integration wrapper
            │   └── similarity.py        # Cosine / dot product similarity
            │
            ├── explanations/            # Match explanation generation
            │   ├── __init__.py
            │   ├── generator.py         # Explanation builder
            │   ├── strengths.py         # Strengths identification
            │   ├── gaps.py              # Gap analysis
            │   └── templates.py         # Human-readable templates
            │
            ├── evaluation/              # Offline evaluation
            │   ├── __init__.py
            │   ├── metrics.py           # Precision, recall, NDCG
            │   ├── dataset.py           # Labeled match dataset
            │   └── benchmark.py         # A/B test framework
            │
            └── pipeline/                # Orchestration
                ├── __init__.py
                ├── batch_pipeline.py    # Offline batch matching
                ├── sync_matcher.py      # Real-time single job match
                └── scheduler.py         # Cron-based batch scheduling
```

### 2.2 Responsibility Breakdown

| Module | Responsibility |
|---|---|
| `profiles/` | Collect, normalize, enrich user data from all domain sources into a canonical matching profile |
| `features/` | Extract structured feature vectors from both user profiles and job postings |
| `scoring/` | Compute individual dimension scores and aggregate into a composite match score |
| `ranking/` | Sort, boost, deduplicate matched jobs into a final ordered list |
| `embeddings/` | Manage vector representations for semantic similarity matching |
| `explanations/` | Generate human-readable breakdowns of why a job matches and what's missing |
| `evaluation/` | Measure match quality offline with labeled datasets and metrics |
| `pipeline/` | Orchestrate asynchronous batch matching and real-time synchronous matching |

---

## SECTION 3: MATCHING PIPELINE

### 3.1 Pipeline Stages

The matching pipeline consists of 8 sequential stages, each building on the output of the previous:

```
┌─────────────────────────────────────────────────────────────────────┐
│                      MATCHING PIPELINE                               │
│                                                                      │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐           │
│  │ STAGE 1  │  │ STAGE 2  │  │ STAGE 3  │  │ STAGE 4  │           │
│  │ Profile  │─▶│ Feature  │─▶│ Feature  │─▶│ Scoring  │           │
│  │ Collect  │  │ Extract  │  │ Enrich   │  │ Compute  │           │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘           │
│                                                  │                   │
│                                                  ▼                   │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐           │
│  │ STAGE 8  │  │ STAGE 7  │  │ STAGE 6  │  │ STAGE 5  │           │
│  │ Store +  │◀─│ Explain  │◀─│ Rank +   │◀─│ Embed +  │           │
│  │ Notify   │  │ Generate │  │ Boost    │  │ Hybrid   │           │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘           │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

### 3.2 Stage Details

**Stage 1: Profile Collection**

- Input: User ID
- Action: Aggregate data from User, UserProfile, UserPreferences, UserSkill, ResumeExperience, ResumeEducation, MasterResume, ResumeProject
- Output: Canonical `UserMatchProfile` object
- Cache: Profile cached with TTL (1 hour) — refreshed on profile update event
- Error: If profile is incomplete, return partial profile with quality weighting

**Stage 2: Feature Extraction (User)**

- Input: Canonical user profile
- Action: Extract structured feature vectors — skills (categorized), experience (structured), roles, domains, technologies, locations, salary, preferences
- Output: `UserFeatureVector` — a normalized, structured representation
- Sub-steps: Skill categorization → Experience parsing → Role detection → Domain classification → Technology mapping

**Stage 3: Feature Enrichment**

- Input: Raw feature vector
- Action: Enrich with derived attributes — skill families, adjacent skills, seniority level, industry mapping, normalized salary bands
- Output: `EnrichedUserFeatureVector`
- Derivation: Skill → SkillFamily mapping, Role → SeniorityLevel mapping, Company → Industry mapping

**Stage 4: Scoring Compute**

- Input: Enriched user features + job features
- Action: Run all scoring engines in parallel — skill, experience, role, location, salary, industry, remote, career
- Each scorer outputs: (dimension_score, confidence, evidence)
- Output: `ScoreVector` with 8 dimension scores + confidence

**Stage 5: Hybrid Embedding Matching**

- Input: User profile text + job description text
- Action: Generate embeddings, compute cosine similarity, cross-reference with rules-based score
- Output: `EmbeddingMatchResult` (similarity_score, embedding_model, confidence)
- Integration: Rules score and embedding score feed into weighted aggregator

**Stage 6: Ranking & Boosting**

- Input: Raw score vectors for all candidate jobs
- Action: Aggregate scores → apply weights → rank → apply boosters → deduplicate
- Output: `RankedJobList` (sorted, scored, deduplicated)

**Stage 7: Explanation Generation**

- Input: Ranked job list + score vectors + feature vectors
- Action: Generate per-job: score breakdown, strengths, weaknesses, missing skills, growth opportunities
- Output: `MatchExplanation` (structured JSONB for storage in JobMatch.match_reasons + match_gaps)

**Stage 8: Storage & Notification**

- Input: Ranked jobs with explanations
- Action: Upsert JobMatch records, emit events for new high-scoring matches, update feed
- Output: Persisted job_matches rows, notification events
- Deduplication: Skip if identical JobMatch already exists with same score

### 3.3 Pipeline Modes

| Mode | Trigger | Scope | Latency | Frequency |
|---|---|---|---|---|
| **Sync Single** | User views job detail | 1 job × 1 user | <500ms | On demand |
| **Sync Batch** | User opens feed | 50 jobs × 1 user | <5s | On demand |
| **Async Batch** | New jobs discovered | N jobs × M users | <10 min | Per scraper run |
| **Re-score** | Profile updated | All matched jobs | <30 min | On profile event |
| **Re-score** | Feedback applied | Top-N unmatched | <5 min | On feedback event |

### 3.4 Pipeline Idempotency

Every match operation must be idempotent:
- Same inputs → Same match scores (deterministic rules)
- Embedding + AI layers may produce slightly different results — store versioned scores
- JobMatch upsert key: (user_id, job_id, algorithm_version)

---

## SECTION 4: USER PROFILE MODEL

### 4.1 Profile Attribute Design

The matching engine operates on a canonical `UserMatchProfile` — a denormalized, enriched aggregation of all user data. This is NOT a database model; it is an in-memory computation structure built by the profile collector.

```yaml
UserMatchProfile:
  id: UUID
  created_at: timestamp
  source_version: int                    # Incremented when source data changes
  
  # Core Identity
  headline: str                          # Professional headline
  bio: str                               # Professional summary
  
  # Skills (normalized)
  technical_skills:
    - name: str                          # Canonical name (e.g., "Python")
      proficiency: str                   # beginner | intermediate | advanced | expert
      years_used: float
      family: str                        # Programming Language
      is_top_skill: bool
      source: str                        # resume | manual | linkedin
  
  soft_skills:
    - name: str                          # "Leadership", "Communication"
      evidence: str                      # "Led team of 5 engineers"
  
  # Experience (structured)
  work_experience:
    - role_title: str
      company_name: str
      industry: str                      # Normalized industry
      start_date: date
      end_date: date | null
      is_current: bool
      description: str
      technologies: [str]                # Extracted technology list
      achievements: [str]
      seniority_level: str               # junior | mid | senior | staff | principal | director
      role_category: str                 # backend | frontend | ml | devops | data | product
  
  # Projects
  projects:
    - name: str
      description: str
      technologies: [str]
      url: str | null
  
  # Education
  education:
    - institution: str
      degree: str
      field_of_study: str
      start_date: date | null
      end_date: date | null
      gpa: float | null
  
  # Career Preferences
  preferred_roles: [str]                 # Target role titles
  preferred_industries: [str]
  preferred_locations: [str]
  preferred_work_modes: [str]            # remote | hybrid | onsite
  salary_expectation_min: int
  salary_expectation_max: int
  salary_currency: str
  
  # Derived Attributes (computed)
  total_years_experience: float
  years_by_role: {role_category: float}  # e.g., {"backend": 5.0, "ml": 2.0}
  years_by_industry: {industry: float}
  years_by_technology: {tech: float}
  primary_role: str                      # Most recent / longest role category
  primary_industry: str                  # Most recent / longest industry
  seniority_level: str                   # Overall seniority
  skill_families: [str]                  # Deduplicated tech families
  domain_expertise: [str]                # e.g., "fintech", "healthcare", "ecommerce"
  
  # Career Trajectory (computed)
  career_progression: [                  # Role changes over time
    {date: timestamp, from_role: str, to_role: str}
  ]
  growth_velocity: float                 # Years per promotion level
  company_sizes_experienced: [str]       # startup | mid | enterprise
  total_companies_worked: int
  
  # Engagement Signals (from feedback)
  interested_in_companies: [str]         # Companies user engaged with
  avoided_industries: [str]              # Industries user rejected
  preferred_company_sizes: [str]
  salary_adjustment: float               # Learned salary preference offset
```

### 4.2 Representation Strategy

| Attribute Type | Storage | Query Pattern |
|---|---|---|
| Core profile fields | UserProfile table | Direct read |
| Skills (normalized) | UserSkill table + Profile array | JOIN + aggregation |
| Experience | ResumeExperience table | JOIN with ordering |
| Derived attributes | Computed at collection time | Not persisted — recomputed |
| Engagement signals | SavedJob, RejectedJob, Application | Aggregated per user |

### 4.3 Profile Quality Scoring

Every aggregated profile gets a quality score (0.0-1.0) that feeds into match confidence:

| Factor | Weight | Threshold |
|---|---|---|
| Skills populated | 0.25 | >5 skills = 1.0 |
| Experience entries | 0.25 | >2 entries = 1.0 |
| Education filled | 0.15 | Degree + field = 1.0 |
| Preferences set | 0.20 | >3 preferences = 1.0 |
| Resume uploaded | 0.15 | Has master resume = 1.0 |

---

## SECTION 5: JOB FEATURE MODEL

### 5.1 Job Feature Design

The canonical `JobMatchProfile` is extracted from Job + Company + parsed description data.

```yaml
JobMatchProfile:
  id: UUID
  job_id: UUID
  source: str                            # greenhouse | lever | etc.
  extracted_at: timestamp
  extraction_version: int
  
  # Role
  role_title: str
  role_level: str                        # junior | mid | senior | staff | principal
  role_category: str                     # backend | frontend | fullstack | ml | devops | data
  department: str | null
  
  # Skills (from JD parsing)
  required_skills:
    - name: str
      importance: str                    # required | preferred | optional
      family: str                        # Technology family
  
  preferred_skills:
    - name: str
      family: str
  
  technologies:
    - name: str
      category: str                      # language | framework | tool | platform | database
      is_required: bool
  
  # Experience
  required_experience_years: int | null
  preferred_experience_years: int | null
  required_experience_areas: [str]       # "distributed systems", "microservices"
  
  # Company
  company_id: UUID
  company_name: str
  company_industry: str                  # Normalized industry
  company_size: str                      # startup | mid | enterprise
  company_stage: str | null              # seed | series_a | public
  
  # Location & Mode
  location: str
  work_mode: str                         # remote | hybrid | onsite
  location_flexibility: str | null       # fully_remote | hybrid | office_only
  
  # Compensation
  salary_min: int | null
  salary_max: int | null
  salary_currency: str
  salary_band: str                       # computed: <50k | 50-100k | 100-150k | 150-200k | 200k+
  
  # Description (for embedding)
  description_md: str                    # Cleaned markdown
  description_embedding: [float] | null  # Pre-computed or computed on-demand
  
  # Metadata
  posted_at: timestamp
  expires_at: timestamp | null
  days_since_posted: int                 # Computed freshness
  is_active: bool
  
  # Quality Signals
  description_quality: float             # Completeness score 0-1
  salary_quality: float                  # How well-defined is comp
  company_reputation: float | null       # From research data
```

### 5.2 Extraction Pipeline for Jobs

```
Raw Job Posting
      │
      ▼
┌─────────────────┐
│  Parse & Clean   │  → description_md (markdown), structured_fields
└────────┬────────┘
         ▼
┌─────────────────┐
│  Skill Extract   │  → required_skills[], preferred_skills[], technologies[]
└────────┬────────┘
         ▼
┌─────────────────┐
│  Role Classify   │  → role_category, role_level, seniority
└────────┬────────┘
         ▼
┌─────────────────┐
│  Industry Map    │  → company_industry (normalized)
└────────┬────────┘
         ▼
┌─────────────────┐
│  Salary Parse    │  → salary_min, max, band
└────────┬────────┘
         ▼
┌─────────────────┐
│  Quality Score   │  → description_quality, salary_quality
└────────┬────────┘
         ▼
     JobMatchProfile
```

### 5.3 Feature Freshness

Job features are extracted once per job (at discovery time) and cached in the Job record. Re-extraction occurs when:
- Job description is updated (scraper re-fetch)
- Extraction algorithm version changes
- Confidence was below threshold (< 0.7)

---

## SECTION 6: FEATURE EXTRACTION ENGINE

### 6.1 Architecture

The Feature Extraction Engine is a modular pipeline of extractors, each implementing a common interface:

```yaml
FeatureExtractor:
  name: str                              # Unique extractor name
  version: str                           # Semver
  
  responsibilities:
    - Extract specific attribute types from raw profile / job data
    - Return structured feature objects with confidence scores
    - Handle missing data gracefully (return nulls, not errors)
  
  methods:
    extract(Profile | Job) → FeatureSet
    confidence(FeatureSet) → float
```

### 6.2 Extractor Catalog

#### Technical Skill Extractor

| Aspect | Approach | Output |
|---|---|---|
| Known skills | Keyword matching against 5000+ skill taxonomy | `skill_name`, `family`, `category` |
| Unknown skills | Fuzzy match against taxonomy (0.8 threshold) | Best match or "unknown" |
| Skill level | Context analysis (years used, description depth) | `proficiency` estimate |
| Technology family | Taxonomy lookup → Language/Framework/Tool/Platform/Database | `family` classification |
| Source attribution | Track which input field yielded each skill | `source` field |

**Skill Taxonomy Structure:**
```yaml
skills:
  - name: "Python"
    families: ["Programming Language", "Backend"]
    aliases: ["python3", "cpython"]
    related: ["Django", "FastAPI", "Flask", "PyTorch"]
  
  - name: "React"
    families: ["Frontend Framework", "JavaScript"]
    aliases: ["React.js", "ReactJS"]
    related: ["Next.js", "Redux", "TypeScript"]
  
  - name: "Kubernetes"
    families: ["Container Orchestration", "DevOps"]
    aliases: ["k8s", "K8s"]
    related: ["Docker", "Helm", "Istio"]
```

#### Soft Skill Extractor

| Aspect | Approach | Output |
|---|---|---|
| Known soft skills | Regex + keyword from experience descriptions | `soft_skill_name`, `evidence` |
| Leadership signals | "led", "managed", "mentored", "directed" | `leadership`, `management` |
| Communication signals | "presented", "documented", "collaborated" | `communication`, `collaboration` |

#### Experience Level Extractor

| Aspect | Approach | Output |
|---|---|---|
| Explicit YOE | "5+ years" → numeric | `required_years` |
| Implicit YOE | Role title keywords ("Senior" = 5+ yrs) | `implied_years` |
| Level classification | Title keywords → Seniority mapping | `junior/mid/senior/staff/principal` |

#### Role Category Extractor

| Aspect | Approach | Output |
|---|---|---|
| Role classification | ML classifier on role_title + description | `backend/frontend/ml/devops/data/fullstack` |
| Confidence | Probability from classifier | 0.0-1.0 |
| Fallback | Keyword matching when confidence < 0.6 | `other` |

#### Technology Category Extractor

| Aspect | Approach | Output |
|---|---|---|
| Technology detection | Regex + taxonomy matching | `technology_name` |
| Category mapping | Taxonomy lookup | `language/framework/tool/platform/database` |
| Usage context | Surrounding text analysis | `primary/secondary/infrastructure` |

#### Domain Expertise Extractor

| Aspect | Approach | Output |
|---|---|---|
| Industry detection | Company name → Industry mapping | `fintech/healthcare/ecommerce/saas` |
| Domain keywords | Description keyword analysis | `domain_name`, `weight` |
| Cross-company pattern | Multiple companies in same industry | `domain_expertise_score` |

### 6.3 Extraction Priority Chain

For each feature, the extraction follows a priority chain:
1. **Direct field** from structured data (e.g., Job.role_title, UserProfile.target_role)
2. **Regex extraction** from text (e.g., "5+ years Python" from description)
3. **Section-based extraction** from structured resume sections
4. **AI-assisted extraction** (Ollama) — only when confidence < 0.7 after rules
5. **Default** — safe fallback (null, "unknown", or reasonable default)

### 6.4 Confidence Scoring

Every extracted feature carries a confidence score:

```yaml
confidence_levels:
  high: 0.9+        # Direct structured data
  medium: 0.7-0.9   # Regex match with strong signal
  low: 0.5-0.7      # Inferred from context
  uncertain: <0.5   # AI guess, should be flagged
```

Features with confidence < 0.5 are excluded from matching unless they come from the AI layer with specific user confirmation.

---

## SECTION 7: SCORING ENGINE

### 7.1 Scoring Architecture

The scoring engine uses a weighted multi-dimensional approach. Each dimension produces an independent score (0.0-1.0) which is aggregated into a composite score.

```yaml
ScoringArchitecture:
  dimensions:
    - skill_match:
        weight: 0.30
        min_confidence: 0.5
        description: "How well user skills match job requirements"
    
    - experience_match:
        weight: 0.25
        min_confidence: 0.4
        description: "Years, role, and industry experience match"
    
    - role_match:
        weight: 0.15
        min_confidence: 0.5
        description: "Role title and category alignment"
    
    - location_match:
        weight: 0.10
        min_confidence: 0.6
        description: "Geographic and remote preference match"
    
    - salary_match:
        weight: 0.08
        min_confidence: 0.4
        description: "Salary expectation alignment"
    
    - industry_match:
        weight: 0.05
        min_confidence: 0.3
        description: "Industry experience alignment"
    
    - remote_match:
        weight: 0.05
        min_confidence: 0.6
        description: "Work mode preference match"
    
    - career_goal_match:
        weight: 0.02
        min_confidence: 0.3
        description: "Career trajectory alignment"
```

### 7.2 Scoring Formula

```
match_score = Σ(dimension_weight × dimension_score × dimension_confidence)
              ──────────────────────────────────────────────────────────
              Σ(dimension_weight × dimension_confidence)

Where:
  - Weighted average ensures low-confidence dimensions contribute less
  - Final score is normalized to 0-100
  - Any dimension with confidence < min_confidence is excluded
```

### 7.3 Dimension Scoring Details

#### Skill Match Score

```
skill_match_score = (
    required_skills_match × 0.6 +
    preferred_skills_match × 0.25 +
    technology_family_match × 0.15
) × skill_confidence

Where:
  required_skills_match = matched_required / total_required
  preferred_skills_match = matched_preferred / total_preferred
  technology_family_match = matched_families / total_families
```

#### Experience Match Score

```
experience_match_score = (
    years_match × 0.30 +
    role_experience_match × 0.30 +
    seniority_match × 0.20 +
    industry_experience_match × 0.20
) × experience_confidence
```

#### Role Match Score

```
role_match_score = (
    exact_title_match × 0.30 +
    role_category_match × 0.40 +
    role_level_match × 0.30
) × role_confidence
```

#### Location Match Score

```
location_match_score = (
    exact_location_match × 0.50 +
    region_match × 0.30 +
    timezone_match × 0.20
) × location_confidence
```

#### Salary Match Score

```
salary_match_score = (
    range_overlap(user_salary, job_salary) × 0.70 +
    currency_match × 0.15 +
    band_level_match × 0.15
) × salary_confidence

Where:
  range_overlap = overlap(user_min..user_max, job_min..job_max)
  # Returns 0.0-1.0 based on percentage overlap
```

#### Industry Match Score

```
industry_match_score = (
    exact_industry_match × 0.50 +
    related_industry_match × 0.30 +
    industry_tenure_years / max_tenure × 0.20
) × industry_confidence
```

#### Remote Preference Match Score

```
remote_match_score = (
    work_mode_exact_match × 0.60 +
    flexibility_match × 0.40
) × remote_confidence

Where:
  remote = remote: 1.0
  hybrid, onsite with remote exp: 0.5
  onsite, no remote exp: 0.0
```

#### Career Goal Match Score

```
career_goal_score = (
    role_trajectory_match × 0.50 +
    industry_trajectory_match × 0.30 +
    company_size_trajectory × 0.20
) × career_confidence
```

### 7.4 Score Normalization

All individual scores are normalized to 0.0-1.0 before aggregation:

| Score | Raw Range | Normalization |
|---|---|---|
| Skill Match | 0.0-1.0 | Identity (already normalized) |
| Experience Match | 0.0-1.0 | Identity |
| Role Match | 0.0-1.0 | Identity |
| Location Match | 0.0-1.0 | Identity |
| Salary Match | 0.0-∞ | 1 - 1/(1 + overlap_ratio) |
| Industry Match | 0.0-1.0 | Identity |
| Remote Match | 0.0-1.0 | Identity |
| Career Goal | 0.0-1.0 | Identity |

### 7.5 Score Tiers

```
Excellent: 85-100  → "Highly recommended"
Good:      70-84   → "Strong match"
Fair:      50-69   → "Consider"
Weak:      30-49   → "Low match"
Poor:       0-29   → "Unlikely fit"
```

---

## SECTION 8: SKILL MATCHING ENGINE

### 8.1 Match Hierarchy

The skill matching engine uses a 4-tier match hierarchy, each with diminishing score weight:

```yaml
MatchTiers:
  tier_1_exact:
    weight: 1.0
    description: "User has exact skill listed as required"
    example: 'Python → Python'
    score: 1.0
  
  tier_2_related:
    weight: 0.75
    description: "User has a related skill in same family"
    example: 'React → Next.js'
    score: 0.75
  
  tier_3_family:
    weight: 0.50
    description: "User has skill in same technology family"
    example: 'PyTorch → TensorFlow'
    score: 0.50
  
  tier_4_transferable:
    weight: 0.25
    description: "User has conceptually transferable skill"
    example: 'PostgreSQL → DynamoDB'
    score: 0.25
```

### 8.2 Skill Relationship Graph

Skills are organized in a directed graph with weighted edges:

```
Graph Structure:
  Node: skill_name (e.g., "React")
  Edges: 
    - related_to → {"Next.js": 0.8, "Preact": 0.7, "Vue": 0.4}
    - same_family → {"Frontend Framework": 1.0}
    - parent_of → {"React Native": 0.6}
    - depends_on → {"JavaScript": 0.9, "Node.js": 0.3}

Resolution:
  1. Look up skill in graph
  2. If exact match: tier 1
  3. If related edge exists with weight > 0.7: tier 2
  4. If same family: tier 3
  5. If transitive relation (skill→family→other_skill): tier 3
  6. If conceptual similarity only: tier 4
```

### 8.3 Skills Taxonomy Structure

The full taxonomy lives in a YAML/JSON file (not the database) for fast in-memory loading:

```yaml
# config/skill_taxonomy.yaml
skill_graph:
  programming_languages:
    python:
      aliases: ["python3", "cpython", "python 3"]
      related:
        - name: "django"
          weight: 0.7
        - name: "fastapi"
          weight: 0.8
        - name: "flask"
          weight: 0.7
        - name: "pytorch"
          weight: 0.6
      families: ["backend", "data_science", "scripting"]
    
    javascript:
      aliases: ["js", "ecmascript", "es6"]
      related:
        - name: "typescript"
          weight: 0.9
        - name: "node.js"
          weight: 0.8
        - name: "react"
          weight: 0.7
      families: ["frontend", "backend", "fullstack"]
  
  frameworks:
    react:
      aliases: ["reactjs", "react.js"]
      related:
        - name: "next.js"
          weight: 0.85
        - name: "preact"
          weight: 0.7
        - name: "vue"
          weight: 0.5
        - name: "svelte"
          weight: 0.4
      families: ["frontend_framework"]
    
    django:
      related:
        - name: "python"
          weight: 0.9
        - name: "flask"
          weight: 0.6
        - name: "fastapi"
          weight: 0.7
      families: ["backend_framework"]
  
  ai_ml:
    langchain:
      aliases: ["lang chain", "lang-chain"]
      related:
        - name: "llamaindex"
          weight: 0.8
        - name: "haystack"
          weight: 0.7
      families: ["llm_framework"]
    
    pytorch:
      related:
        - name: "tensorflow"
          weight: 0.6
        - name: "jax"
          weight: 0.5
        - name: "keras"
          weight: 0.6
      families: ["deep_learning"]

  databases:
    postgresql:
      aliases: ["postgres", "psql"]
      related:
        - name: "mysql"
          weight: 0.7
        - name: "sqlite"
          weight: 0.5
      families: ["relational_database"]
```

### 8.4 Match Computation

```
For each skill required by job:
  1. Check exact match in user's skill set → tier 1 → score 1.0
  2. Check alias match → tier 1 → score 1.0
  3. Check related skill (weight > 0.7) → tier 2 → score 0.75 × weight
  4. Check same family → tier 3 → score 0.50
  5. Check transitive via family → tier 3 → score 0.50
  6. Check conceptual similarity → tier 4 → score 0.25
  
Aggregate:
  required_skills_score = avg(tier_score × matched_skills) / total_required_skills
  preferred_skills_score = avg(tier_score × matched_skills) / total_preferred_skills
```

### 8.5 Matching Example

```
Job requires: React, Node.js, Python, Kubernetes, Docker

User has: Next.js, Express, Python, AWS

Scoring:
  React → Next.js (related, 0.85) → Tier 2 → 0.75 × 0.85 = 0.64
  Node.js → Express (related, 0.8) → Tier 2 → 0.75 × 0.8 = 0.60
  Python → Python (exact) → Tier 1 → 1.0
  Kubernetes → AWS (family: cloud, 0.4) → Tier 3 → 0.50
  Docker → AWS (family: container, 0.5) → Tier 3 → 0.50

Required match: avg(0.64, 0.60, 1.0, 0.50, 0.50) = 0.648
```

---

## SECTION 9: EXPERIENCE MATCHING ENGINE

### 9.1 Match Dimensions

Experience matching evaluates compatibility across 5 dimensions:

| Dimension | Weight | Description |
|---|---|---|
| Years of Experience | 0.25 | Total professional experience match |
| Role Experience | 0.25 | Experience in same/similar role |
| Technology Experience | 0.20 | Experience breadth and depth vs requirements |
| Industry Experience | 0.15 | Domain familiarity |
| Project Experience | 0.15 | Complex project involvement |

### 9.2 Years of Experience Matching

```yaml
methodology:
  exact_years:
    logic: "User YOE within 80-120% of requirement"
    score: 1.0
  
  close_range:
    logic: "User YOE within 60-140% of requirement"
    score: 0.7
  
  overqualified:
    logic: "User YOE > 150% of requirement"
    score: 0.6
    note: "May be overqualified — depends on seniority"
  
  underqualified:
    logic: "User YOE < 60% of requirement"
    score: 0.3
    note: "Junior for the role"
  
  unknown:
    logic: "No requirement specified"
    score: 0.8
    note: "No barrier from YOE standpoint"
```

### 9.3 Role Experience Matching

```
For each role category in user's history:
  - Same role as target → 1.0 (e.g., backend → backend)
  - Adjacent role → 0.7 (e.g., fullstack → backend)
  - Different track → 0.3 (e.g., devops → frontend)

Role transition matrix:
              backend  frontend  ml      devops  data    fullstack
  backend      1.0      0.3       0.5     0.6     0.5     0.7
  frontend     0.3      1.0       0.2     0.3     0.3     0.7
  ml           0.5      0.2       1.0     0.4     0.7     0.4
  devops       0.6      0.3       0.4     1.0     0.4     0.4
  data         0.5      0.3       0.7     0.4     1.0     0.5
  fullstack    0.7      0.7       0.4     0.4     0.5     1.0
```

### 9.4 Technology Experience Matching

```
For each technology in user's history for each job requirement:
  Technology match:
    - Same technology → 1.0
    - Related technology (per graph) → 0.5-0.8
    - Different technology → 0.0
  
  Depth factor = min(years_used / 3, 1.0)  # Cap at 3 years for fullness
  
  Recency factor:
    - Used in last 2 jobs → 1.0
    - Used in last 5 years → 0.7
    - Used > 5 years ago → 0.4
  
  tech_match = base_match × depth_factor × recency_factor
```

### 9.5 Industry Experience Matching

```yaml
industry_match:
  exact:
    logic: "User worked in same industry"
    score: 1.0
  
  adjacent:
    logic: "Related industry (e.g., fintech → payments)"
    score: 0.7
    mapping:
      fintech: ["banking", "payments", "insurance"]
      healthcare: ["biotech", "pharma", "medtech"]
      saas: ["enterprise_software", "cloud"]
      ecommerce: ["retail_tech", "marketplace"]
  
  unrelated:
    logic: "Different industry entirely"
    score: 0.3
```

### 9.6 Project Experience Matching

```
Project match score:
  - Has project using required tech → 0.5 per project (max 1.0)
  - Project complexity: 
      "led", "architected", "designed" → +0.3
  - Scale relevance:
      Similar scale (users, data volume) → +0.2
  - Open source contribution:
      Relevant OSS → +0.2
```

### 9.7 Confidence Scoring

Each experience dimension produces a confidence score:

| Signal | Confidence Boost |
|---|---|
| Directly stated in resume | +0.2 |
| Multiple entries confirming | +0.1 per entry (cap 0.3) |
| Recent (< 2 years) | +0.1 |
| Inferred from context | -0.1 |
| Missing data | -0.3 |

---

## SECTION 10: EMBEDDING MATCHING

### 10.1 Role of Embeddings

Embeddings provide semantic understanding beyond keyword matching. They capture:
- Conceptual similarity between skills ("LangChain" ≈ "LlamaIndex")
- Role context similarity ("Senior Backend Engineer" ≈ "Staff Software Engineer - Platform")
- Domain understanding ("fintech compliance" ≈ "regulatory technology")
- Nuanced experience descriptions

**Critical constraint:** Embeddings are a SUPPLEMENT to, not a replacement for, rules-based matching. They contribute ~20% to the final score.

### 10.2 Embedding Pipeline

```
┌──────────────┐    ┌──────────────┐    ┌──────────────┐
│  User Resume  │    │  Job Desc    │    │  Job Skills   │
│  (markdown)   │    │  (markdown)  │    │  (structured) │
└──────┬───────┘    └──────┬───────┘    └──────┬───────┘
       │                   │                   │
       ▼                   ▼                   ▼
┌─────────────────────────────────────────────────────┐
│               TEXT PREPARATION                       │
│  - Clean formatting                                  │
│  - Extract relevant sections (not full resume)        │
│  - Concatenate: role + skills + experience summary   │
│  - Truncate to model context window (8192 tokens)    │
└─────────────────────┬───────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────┐
│               EMBEDDING GENERATION                   │
│  - Model: BGE-M3 or Nomic Embed Text v2              │
│  - Normalize output vectors (L2 norm = 1)            │
│  - Cache per (entity_type, entity_id, model_version) │
└─────────────────────┬───────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────┐
│               SIMILARITY COMPUTATION                 │
│  - Cosine similarity: sim = dot(A, B) / (|A| × |B|) │
│  - Score range: 0.0 (unrelated) to 1.0 (identical)  │
│  - Apply temperature scaling: score^0.5              │
└─────────────────────┬───────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────┐
│               HYBRID INTEGRATION                     │
│  embedding_weight = 0.20                             │
│  final_similarity = rules_score × 0.80               │
│                   + embedding_score × 0.20           │
└─────────────────────────────────────────────────────┘
```

### 10.3 Embedding Strategy: What to Embed

| Entity | Text to Embed | Strategy |
|---|---|---|
| User Profile | `headline + bio + skills_str + recent_roles_str` | Short, high-signal text |
| User Resume | `role_summary + skills + key_achievements` | Medium-length, structured |
| Master Resume | Full resume text (truncated) | Long-form for deep matching |
| Job | `role_title + description_md + tech_stack_str` | Full JD representation |
| Job Skills | Concatenated required + preferred skills | Sparse, high-precision |

**Recommended approach:** Embed the USER PROFILE + RESUME SUMMARY as the primary user vector, not the full resume. This keeps the vector focused and reduces noise.

### 10.4 Qdrant Integration

```yaml
QdrantSetup:
  collections:
    user_profiles:
      vector_size: 1024  # BGE-M3 default
      distance: Cosine
      indexing:
        - field: user_id
          type: keyword
        - field: role_category
          type: keyword
        - field: seniority
          type: keyword
    
    jobs:
      vector_size: 1024
      distance: Cosine
      payload_index:
        - field: job_id
          type: keyword
        - field: source
          type: keyword
        - field: status
          type: keyword
        - field: posted_at
          type: datetime
  
  query_pattern:
    # Find similar jobs for a user
    1. Load user embedding (or compute on demand)
    2. Query: search "jobs" collection with user_vector
    3. Limit: 100 results
    4. Score threshold: > 0.5
    5. Return: job_ids with similarity scores
  
  caching:
    user_embeddings:
      ttl: 1 hour
      invalidate_on: profile_update, resume_update
    
    job_embeddings:
      ttl: 24 hours
      invalidate_on: job_update, reparse
```

### 10.5 Open-Source Embedding Models

| Model | Dimensions | Context | Quality | Recommended For |
|---|---|---|---|---|
| **BGE-M3** | 1024 | 8192 tokens | Excellent | Primary choice — multilingual, supports dense + sparse |
| **Nomic Embed Text v2** | 768-1024 | 8192 tokens | Excellent | Strong alternative, Matryoshka dims for flexible storage |
| **GTE-Qwen2** | 1536 | 8192 tokens | Very Good | Large model, best quality but higher resource use |
| **all-MiniLM-L6-v2** | 384 | 256 tokens | Good | Fast fallback for real-time matching |
| **Snowflake Arctic Embed** | 768 | 8192 tokens | Very Good | Efficient, small footprint |

**Recommendation:** BGE-M3 for primary matching (best quality/speed balance via Ollama), all-MiniLM-L6-v2 as real-time fallback for latency-sensitive paths.

### 10.6 Future RAG Support

```
Vector Storage:       Qdrant (user + job embeddings)
Retrieval Strategy:   Hybrid (dense + sparse via BGE-M3)
RAG Application:      Query → Retrieve similar jobs → Enrich with context → AI explanation

Enhancements:
  - Multi-vector per user: profile, resume, skills (separate collections)
  - Weighted importance: job_skills > job_description
  - Time-decay: more recent jobs weighted higher
  - Hybrid search: dense (embedding) + sparse (BM25-like via SPLADE)
```

---

## SECTION 11: HYBRID MATCHING STRATEGY

### 11.1 Three-Layer Architecture

The hybrid matching engine combines three independent scoring layers, each addressing different aspects of match quality:

```
┌─────────────────────────────────────────────────────────────────────┐
│                     HYBRID MATCHING ARCHITECTURE                      │
│                                                                      │
│  Layer 1: RULES-BASED (60% weight)                                   │
│  ┌─────────────────────────────────────────────────────────────┐    │
│  │  Rule-based scoring                                          │    │
│  │  - Skill taxonomy matching (exact, related, family, transfer)│    │
│  │  - Experience matching (years, role, industry)               │    │
│  │  - Location/salary/preference matching                       │    │
│  │  - Deterministic, auditable, explainable                     │    │
│  │  - Average response: <10ms per match                         │    │
│  └─────────────────────────────────────────────────────────────┘    │
│                               +                                      │
│  Layer 2: EMBEDDING (20% weight)                                     │
│  ┌─────────────────────────────────────────────────────────────┐    │
│  │  Semantic similarity scoring                                 │    │
│  │  - BGE-M3 embeddings via Ollama                              │    │
│  │  - Cosine similarity on profile + job vectors                │    │
│  │  - Catches subtle patterns rules miss                        │    │
│  │  - Average response: <100ms (cached) / <2s (compute)        │    │
│  └─────────────────────────────────────────────────────────────┘    │
│                               +                                      │
│  Layer 3: AI REVIEW (limited, 20% weight, conditional)               │
│  ┌─────────────────────────────────────────────────────────────┐    │
│  │  AI-assisted quality check                                   │    │
│  │  - Only for borderline matches (score 40-60)                 │    │
│  │  - Only for top-5 matches in final ranking                   │    │
│  │  - Validates edge cases (e.g., "PhD + no industry exp")     │    │
│  │  - Average response: <5s (async, never blocking)             │    │
│  └─────────────────────────────────────────────────────────────┘    │
│                                                                      │
│  Final Score = Layer1 × 0.60 + Layer2 × 0.20 + Layer3 × 0.20       │
│  (Layer3 only computed when triggered — otherwise weight goes to L1)│
└─────────────────────────────────────────────────────────────────────┘
```

### 11.2 Layer 1: Rules-Based (Foundation)

**Characteristics:**
- Fully deterministic — same inputs always produce same outputs
- Transparent — every score component is traceable
- Fast — can run on 1000+ jobs per user in <1 second
- Explainable — each score factor has a human-readable reason

**When it excels:**
- Structured data is available (skills, experience, salary)
- Requirements are explicitly stated
- Objective criteria (location, remote status, years)

**Limitations:**
- Misses semantic nuance (role descriptions, company culture)
- Cannot handle ambiguous or implied requirements
- Skill taxonomy must be maintained

### 11.3 Layer 2: Embedding (Semantic Understanding)

**Characteristics:**
- Captures semantic relationships between text
- Generalizes beyond explicit keywords
- Handles variations in terminology
- Requires periodic re-indexing

**When it excels:**
- Descriptions are rich but unstructured
- Role titles differ from user's previous roles
- Skills are expressed differently ("orchestrate containers" vs "Kubernetes")

**Limitations:**
- Cannot enforce hard constraints (e.g., salary minimum)
- Embedding quality depends on model and text quality
- Cold start until embeddings are computed
- Less explainable than rules

### 11.4 Layer 3: AI Review (Conditional Quality)

**Characteristics:**
- Only triggered for specific cases to maintain performance
- Provides nuanced assessment of borderline matches
- Validates edge cases the rules + embeddings might misjudge

**Trigger conditions:**
```
trigger_ai_review = (
    rules_score BETWEEN 40 AND 60  # Borderline
    AND rank <= 5                   # Only top-5
    AND (profile_quality > 0.7)    # Profile complete enough
    AND (layers_1_2_disagreement > 0.2)  # Significant disagreement
)
```

**AI review inputs:**
- User profile summary (structured)
- Job description + requirements
- Rules-based score breakdown
- Embedding similarity score
- Specific flagged concerns (e.g., "user lacks degree but has 10 YOE")

**AI review output:**
```yaml
ai_review:
  adjusted_score: 0-100          # Suggested score adjustment
  reasoning: str                  # Why the adjustment
  confidence: float               # AI confidence in adjustment
  factors_considered: [str]       # What the AI weighed
```

### 11.5 Score Aggregation

```
final_score = normalized_weighted_average(
    (rules_score, 0.60),
    (embedding_score, 0.20),
    (ai_score if triggered else rules_score, 0.20)
)

Where:
  - All scores normalized to 0-100
  - AI score defaults to rules_score when not triggered
  - Aggregation preserves individual scores for explanation
```

### 11.6 Disagreement Detection

When layers disagree significantly, the match is flagged for review:

```yaml
disagreement_thresholds:
  low: 0.1       # Normal variation — ignore
  medium: 0.2    # Flag for explanation generation
  high: 0.3      # Trigger AI review layer
  critical: 0.4  # Flag for human review (future)
```

---

## SECTION 12: JOB RANKING ENGINE

### 12.1 Ranking Architecture

```
Raw Scored Jobs (unsorted)
      │
      ▼
┌─────────────────┐
│  Primary Sort    │  by: final_score DESC
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Tie-Breaking    │  When scores are identical
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Boosting        │  Apply relevance boosts
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Deduplication   │  Remove near-duplicate listings
└────────┬────────┘
         │
         ▼
Final Ranked Job List
```

### 12.2 Primary Sort

```
ORDER BY final_score DESC, boosting_score DESC, posted_at DESC
```

### 12.3 Tie-Breaking Strategy

When two or more jobs have the same score, tie-breaking rules apply in order:

```yaml
tie_breaker_1_freshness:
  logic: "Newer jobs rank higher"
  field: posted_at
  weight: "Most recent first within same score band"

tie_breaker_2_salary:
  logic: "Higher salary jobs rank higher"
  field: salary_max
  weight: "Only when job has salary data"

tie_breaker_3_company_reputation:
  logic: "Better-known companies rank higher"
  field: company.composite_score
  weight: "Based on company research, size, and brand signals"

tie_breaker_4_source_quality:
  logic: "Higher quality sources rank higher"
  field: source
  order: ["greenhouse", "lever", "wellfound", "remoteok", "linkedin"]
```

### 12.4 Boosting Factors

Boosts are multiplicative adjustments applied to the final score:

```yaml
boosts:
  freshness_boost:
    condition: "posted_at within 7 days"
    multiplier: 1.15
    reason: "Newer jobs are more likely to be active"
    
  salary_boost:
    condition: "job.salary_max > user.salary_min × 1.2"
    multiplier: 1.10
    reason: "Above-average salary match"
    
  remote_boost:
    condition: "work_mode == 'remote' AND user prefers remote"
    multiplier: 1.05
    reason: "Remote preference match"
    
  skill_fit_boost:
    condition: "required_skills_match > 0.8"
    multiplier: 1.10
    reason: "Exceptional skill alignment"
    
  engagement_boost:
    condition: "user has engaged with similar jobs"
    multiplier: 1.05
    reason: "Matches user's engagement pattern"
    
  referral_boost:
    condition: "user has connection at company"
    multiplier: 1.15
    source: "Future — from network integration"
    reason: "Referral increases application success rate"
```

### 12.5 Boost Application Rules

```
boosted_score = final_score × Π(boost_multiplier_i)

Constraints:
  - No single boost > 1.20
  - Total boost cap: 1.50 (cannot more than 50% from boosts)
  - Boosts only apply when final_score > 30
  - Boosts never push score above 100
```

### 12.6 Deduplication Strategy

Multiple job sources may post the same role at the same company. Deduplication prevents feed clutter.

```yaml
deduplication:
  exact:
    logic: "Same company + same role title + same location"
    action: "Keep highest score, hide duplicates"
    match_threshold: 1.0
  
  near:
    logic: "Same company + similar role + similar location"
    action: "Keep highest score, add note about duplicates"
    match_threshold: 0.9
    scoring: "rapidfuzz token_sort_ratio on role_title"
  
  cross_source:
    logic: "Same external_job_id across sources"
    action: "Keep primary source, hide secondary"
    match_threshold: 1.0
    field: external_id
```

---

## SECTION 13: MATCH EXPLANATION ENGINE

### 13.1 Explanation Structure

Every JobMatch includes a structured explanation stored as JSONB in `match_reasons`:

```yaml
match_explanation:
  overall:
    score: 0-100
    tier: "Excellent | Good | Fair | Weak | Poor"
    summary: "This role is a strong match for your senior backend engineering profile."
    confidence: 0.0-1.0
  
  dimensions:
    - name: "Skills"
      score: 85
      weight: 0.30
      summary: "8 of 10 required skills matched"
      details:
        strengths: ["Python", "FastAPI", "PostgreSQL", "Docker"]
        gaps: ["Kubernetes", "AWS"]
        matched_required: 8
        total_required: 10
    
    - name: "Experience"
      score: 72
      weight: 0.25
      summary: "6 years backend experience aligns with 5+ requirement"
      details:
        years_match: "6 YOE vs 5+ required"
        role_match: "Backend → Backend (exact)"
        industry_match: "Fintech → Fintech (exact)"
    
    - name: "Location"
      score: 100
      weight: 0.10
      summary: "Remote position matches your preference"
      details: {work_mode: "remote", user_preference: "remote"}
  
  strengths:
    - "Expert-level Python with 6 years of backend development"
    - "Strong fintech industry background"
    - "Remote experience across 3 roles"
  
  gaps:
    missing_skills:
      - skill: "Kubernetes"
        importance: "required"
        suggestion: "Complete a Kubernetes certification (CKA)"
        effort: "medium"
      
      - skill: "AWS"
        importance: "preferred"
        suggestion: "Hands-on with AWS Lambda + ECS"
        effort: "low"
  
  growth_opportunities:
    - "Transition from SQL to NoSQL (DynamoDB, MongoDB)"
    - "Deepen cloud infrastructure knowledge beyond basic deployment"
```

### 13.2 Explanation Generation Architecture

```
┌──────────────┐
│  ScoreVector  │  Per-dimension scores + evidence
└──────┬───────┘
       │
       ▼
┌─────────────────────────────────────┐
│  EXPLANATION GENERATOR               │
│                                      │
│  1. Template Selection                │
│     - Pick templates based on tier   │
│     - e.g., "Good" → positive frame  │
│                                      │
│  2. Strength Extraction              │
│     - Top dimensions → highlight     │
│     - Evidence text → citation       │
│                                      │
│  3. Gap Extraction                   │
│     - Missing skills → prioritize    │
│     - Experience gaps → suggest      │
│                                      │
│  4. Growth Identification            │
│     - Adjacent skills → recommend    │
│     - Career trajectory → project    │
│                                      │
│  5. AI Enhancement (conditional)     │
│     - Only for top-3 matches         │
│     - Ollama: generate narrative     │
│     - Augments, doesn't replace      │
└──────────────┬──────────────────────┘
               │
               ▼
┌─────────────────────────────────────┐
│  STRUCTURED EXPLANATION              │
│  JSONB → stored in JobMatch          │
│  --> Exposed via API                 │
└─────────────────────────────────────┘
```

### 13.3 Template System

```yaml
templates:
  tier_excellent:
    summary: "This role is an excellent match for your profile."
    strengths_header: "Why You're a Great Fit"
    gaps_header: "Minor Gaps"
  
  tier_good:
    summary: "This role is a strong match with a few areas to prepare."
    strengths_header: "Your Key Strengths for This Role"
    gaps_header: "Areas to Address"
  
  tier_fair:
    summary: "This role has alignment but also significant gaps to consider."
    strengths_header: "Areas of Alignment"
    gaps_header: "Significant Gaps"
  
  tier_weak:
    summary: "This role has limited alignment with your profile."
    strengths_header: "Overlapping Areas"
    gaps_header: "Major Gaps"
  
  gap_skill_suggestion:
    - "Build experience with {skill} through a hands-on project."
    - "Consider a {skill} certification to fill this gap."
    - "Your {related_skill} experience is transferable to {skill}."
  
  growth_suggestion:
    - "Your {skill} expertise positions you well for {adjacent_role} roles."
    - "Deepening {area} knowledge could unlock senior-level positions."
```

### 13.4 Confidence in Explanations

Every explanation component carries a confidence score:

| Component | Confidence Basis |
|---|---|
| Numerical scores | Deterministic — confidence = 1.0 |
| Skill matches | Based on match tier (1.0 for exact, 0.75 for related) |
| Gap identification | Based on job requirement parsing confidence |
| AI-generated narrative | Based on Ollama consistency (0.7-0.9) |
| Growth suggestions | Based on industry data confidence |

---

## SECTION 14: GAP ANALYSIS ENGINE

### 14.1 Gap Categories

```yaml
gap_categories:
  missing_skill:
    type: "skill"
    severity: "blocker | significant | minor"
    examples:
      - "Job requires Kubernetes, user has Docker"
      - "Job requires Python, user has no Python"
  
  missing_experience:
    type: "experience"
    severity: "blocker | significant | minor"
    examples:
      - "Job requires 5+ YOE, user has 2 YOE"
      - "Job requires management experience, user has IC roles only"
  
  missing_certification:
    type: "certification"
    severity: "minor"
    examples:
      - "Job mentions 'CISSP preferred'"
      - "Job requires 'AWS Certified'"
  
  missing_technology:
    type: "technology"
    severity: "significant | minor"
    examples:
      - "Job uses React, user uses Vue"
      - "Job requires AWS, user has GCP"
  
  missing_domain:
    type: "domain"
    severity: "minor"
    examples:
      - "Job is fintech, user has ecommerce background"
      - "Job is healthcare, user has no regulated industry experience"
```

### 14.2 Gap Severity Classification

```
blocker:
  criteria:
    - Required skill with no match at any tier
    - Minimum YOE not met (gap > 50%)
    - Must-have certification missing
    - Location/visa requirement incompatible
  impact: "Score capped at 60 regardless of other dimensions"
  
significant:
  criteria:
    - Preferred skill with no match
    - YOE gap 20-50%
    - Missing technology in core stack
    - Different role category
  impact: "Score reduced by 20% on relevant dimension"
  
minor:
  criteria:
    - Optional skill missing
    - Adjacent technology vs exact
    - Different industry with transferable skills
  impact: "Score reduced by 5% on relevant dimension"
```

### 14.3 Gap Analysis Pipeline

```
Input: User Feature Vector + Job Feature Vector + Score Vector
                │
                ▼
┌─────────────────────────────────────┐
│  1. IDENTIFY GAPS                    │
│     - Compare each job requirement   │
│       against user attributes        │
│     - Categorize by type             │
│     - Classify by severity           │
└──────────────┬──────────────────────┘
               │
               ▼
┌─────────────────────────────────────┐
│  2. PRIORITIZE GAPS                  │
│     - Order by severity              │
│     - Within severity, by importance │
│       to role success                │
│     - Consider ease of closure       │
└──────────────┬──────────────────────┘
               │
               ▼
┌─────────────────────────────────────┐
│  3. GENERATE SUGGESTIONS             │
│     - For each gap, create action    │
│     - Estimate effort/time to close  │
│     - Suggest learning resources     │
│     - Identify adjacent strengths    │
│       that partially compensate      │
└──────────────┬──────────────────────┘
               │
               ▼
┌─────────────────────────────────────┐
│  4. STRUCTURE OUTPUT                 │
│     - Sorted by priority             │
│     - JSONB for JobMatch.match_gaps  │
│     - Human-readable for display     │
└─────────────────────────────────────┘
```

### 14.4 Gap Closure Suggestions

```yaml
gap_suggestions:
  skill_gap:
    closeable:
      - "Take an online course in {skill}"
      - "Build a project using {skill}"
      - "Contribute to open source with {skill}"
    comparable:
      - "Your {related_skill} experience is highly transferable"
      - "Consider highlighting {adjacent_skill} as equivalent"
  
  experience_gap:
    closeable:
      - "Seek a contract or freelance project in {area}"
      - "Take on a stretch assignment at current role"
    comparable:
      - "Your {related_experience} covers similar ground"
      - "Your relevant coursework demonstrates foundation"
  
  certification_gap:
    closeable:
      - "Complete {cert_name} certification (estimated {hours} hours)"
    comparable:
      - "Your practical experience outweighs certification requirement"
  
  domain_gap:
    closeable:
      - "Research {industry} fundamentals and terminology"
      - "Identify transferable domain patterns"
    comparable:
      - "Your {domain} experience brings transferable skills"
```

### 14.5 Gap Closure Difficulty

Each gap includes an estimated closure effort:

```yaml
effort_levels:
  low:
    time: "Days to weeks"
    action: "Self-study, online tutorial"
    example: "Learn a new JavaScript framework"
  
  medium:
    time: "Weeks to months"
    action: "Project, course, or certification"
    example: "AWS Solutions Architect certification"
  
  high:
    time: "Months to years"
    action: "Deep learning, role change, or degree"
    example: "Transition from frontend to ML engineering"
```

---

## SECTION 15: LEARNING SYSTEM

### 15.1 Feedback Signals

The matching engine learns from implicit and explicit user feedback:

```yaml
feedback_signals:
  explicit:
    save_job:
      source: "saved_jobs table"
      signal: "User is interested"
      weight: 1.0
    
    reject_job:
      source: "rejected_jobs table"
      signal: "User is not interested"
      weight: 0.8
    
    flag_reason:
      source: "rejected_jobs.reason"
      signal: "Specific objection"
      weight: 1.0
    
    apply:
      source: "applications table"
      signal: "Strong interest"
      weight: 1.2
  
  implicit:
    view_detail:
      source: "Analytics / event log"
      signal: "Above-average interest"
      weight: 0.5
    
    click_source_url:
      source: "Analytics / event log"
      signal: "High interest"
      weight: 0.7
    
    ignore:
      source: "No action on match"
      signal: "Low interest (after sufficient exposure)"
      weight: 0.3
```

### 15.2 Personalization Strategy

```yaml
personalization:
  per_user_weights:
    description: "Adjust dimension weights based on user behavior"
    mechanism:
      - Track which dimensions correlate with saves/applies
      - Increase weight for high-correlation dimensions
      - Decrease weight for dimensions user ignores
    example:
      user_saves_remote_jobs: "Increase remote_match weight by 0.05"
      user_ignores_low_salary: "Increase salary_match weight by 0.05"
  
  skill_affinity:
    description: "Learn which skills the user prefers to use"
    mechanism:
      - User has Python + Java but applies to Python jobs → boost Python matching
      - User avoids jobs requiring AWS → reduce AWS gap severity
    example: "Preference vector: {Python: 1.2, Java: 0.8}"
  
  company_affinity:
    description: "Learn preferred company profiles"
    mechanism:
      - User consistently saves startup jobs → boost startup_match
      - User applies to Series A-C companies → adjust company_stage weight
  
  location_learning:
    description: "Refine location preferences beyond stated"
    mechanism:
      - User says 'remote' but applies to local jobs → adjust to hybrid
      - User says 'anywhere' but only saves US jobs → add US region weight
```

### 15.3 Negative Feedback Handling

```yaml
negative_feedback:
  skill_avoidance:
    signal: "User rejects jobs requiring specific skill"
    action: "Reduce skill_match weight for that skill by 0.5"
  
  company_avoidance:
    signal: "User rejects specific company"
    action: "Add to explicit blacklist, score = 0"
  
  industry_avoidance:
    signal: "User rejects multiple companies in same industry"
    action: "Reduce industry_match weight for that industry by 0.3"
  
  salary_dissatisfaction:
    signal: "User rejects jobs below certain salary despite stated min"
    action: "Adjust salary_expectation_min upward"
  
  role_trajectory_rejection:
    signal: "User rejects roles below current seniority"
    action: "Filter out roles below current seniority tier"
```

### 15.4 Learning Model Architecture

```yaml
learning_architecture:
  approach: "Online learning with lightweight models"
  
  model_1_feature_importance:
    type: "Logistic Regression or simple MLP"
    input: "User features + job features + interaction features"
    output: "Predicted application probability"
    update: "Online (mini-batch per feedback event)"
    purpose: "Learn which features predict user action"
  
  model_2_personalized_weights:
    type: "Per-user weight vector (simple)"
    input: "User interaction history"
    output: "Adjusted dimension weights"
    update: "Periodic (daily batch)"
    purpose: "Personalize scoring for each user"
  
  model_3_cold_start:
    type: "Collaborative filtering (LightFM or similar)"
    input: "User-skill matrix, job-skill matrix"
    output: "Skill interest predictions for new users"
    update: "Weekly batch"
    purpose: "Initial personalization before user has history"
  
  implementation_note:
    - "Start with simple heuristics (model 2)"
    - "Add logistic regression when 1000+ interactions per user"
    - "Add collaborative filtering at 10k+ users"
    - "Never use deep learning for personalization — too opaque"
```

### 15.5 Feedback Integration Pipeline

```
User Action (save/apply/reject)
        │
        ▼
┌─────────────────┐
│  Event Capture   │  → SavedJob / RejectedJob / Application insert
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Signal Extract  │  → Parse action + context
└────────┬────────┘
         │
         ▼
┌─────────────────────────────────────┐
│  Weight Adjustment (real-time)       │
│  - Update per-user weight vector     │
│  - Apply negative feedback filters   │
│  - Refresh skill/company affinities  │
└──────────────┬──────────────────────┘
               │
               ▼
┌─────────────────────────────────────┐
│  Model Update (async, delayed)      │
│  - Append to training buffer        │
│  - Periodic batch retraining        │
│  - A/B test new model vs baseline   │
└──────────────┬──────────────────────┘
               │
               ▼
┌─────────────────────────────────────┐
│  Scoring Refresh                     │
│  - Re-score unmatched jobs with new  │
│    weights                           │
│  - Adjust existing match scores      │
└─────────────────────────────────────┘
```

---

## SECTION 16: AI INTEGRATION

### 16.1 AI Usage Philosophy

The AI (Ollama) serves as an **enhancement layer**, not the primary matching engine. This design ensures:

1. **Determinism:** Primary matching is rule-based and always reproducible
2. **Performance:** AI calls are slow (2-10s vs <10ms for rules)
3. **Cost:** AI inference has compute cost; rules are essentially free
4. **Explainability:** Rules are transparent; AI is a "black box"
5. **Auditability:** Rules can be reviewed and corrected; AI reasoning is probabilistic

### 16.2 AI-Authorized Use Cases

```yaml
ai_use_cases:
  match_explanation:
    when: "After scoring is complete — never for scoring itself"
    what: "Generate natural language explanation of match results"
    model: "Qwen 2.5 7B (speed tier)"
    prompt: "Given user profile and job requirements, explain match quality"
    fallback: "Template-based explanation"
  
  gap_analysis:
    when: "After gap identification by rules engine"
    what: "Generate actionable suggestions for closing gaps"
    model: "Qwen 2.5 7B (speed tier)"
    prompt: "Given identified gaps, suggest learning resources and strategies"
    fallback: "Pre-written gap closure suggestions"
  
  career_advice:
    when: "User requests career guidance (not automatic)"
    what: "Analyze overall profile and suggest career direction"
    model: "Qwen 2.5 32B (quality tier)"
    prompt: "Analyze user profile holistically and suggest career growth paths"
    fallback: "N/A — this is a premium, on-demand feature"
  
  borderline_resolution:
    when: "Rules-based score disagrees with embedding score (Δ > 0.3)"
    what: "AI reviews both assessments and provides third opinion"
    model: "Qwen 2.5 7B (speed tier)"
    prompt: "Given rules score, embedding score, and both sets of evidence, resolve"
    fallback: "Use rules score as default"
  
  skill_discovery:
    when: "User has skills not in taxonomy"
    what: "AI classifies unknown skills into taxonomy categories"
    model: "Qwen 2.5 7B (speed tier)"
    prompt: "Given a skill name, classify into taxonomy family"
    fallback: "Tag as 'uncategorized'"
```

### 16.3 AI Integration Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                  AI INTEGRATION ARCHITECTURE                    │
│                                                               │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐    │
│  │  MATCHING     │    │  EXPLANATION  │    │  GAP          │    │
│  │  PIPELINE     │───▶│  REQUEST     │───▶│  REQUEST     │    │
│  │  (completed)  │    │              │    │              │    │
│  └──────────────┘    └──────┬───────┘    └──────┬───────┘    │
│                             │                    │            │
│                             ▼                    ▼            │
│                    ┌──────────────────────────────────┐       │
│                    │      OLLAMA ROUTER                │       │
│                    │  - Pick model based on task       │       │
│                    │  - Format prompt from template    │       │
│                    │  - Retry on failure (max 3)       │       │
│                    └──────────────┬───────────────────┘       │
│                                   │                           │
│                                   ▼                           │
│                    ┌──────────────────────────────────┐       │
│                    │      OLLAMA API                    │       │
│                    │  http://localhost:11434/api/generate│       │
│                    └──────────────┬───────────────────┘       │
│                                   │                           │
│                                   ▼                           │
│                    ┌──────────────────────────────────┐       │
│                    │      RESPONSE VALIDATOR           │       │
│                    │  Parse JSON output                │       │
│                    │  Validate against schema          │       │
│                    │  Fall back to defaults on failure │       │
│                    └──────────────┬───────────────────┘       │
│                                   │                           │
│                                   ▼                           │
│                    ┌──────────────────────────────────┐       │
│                    │      EXPLANATION / GAP OUTPUT     │       │
│                    │  Merged with rules-based results  │       │
│                    └──────────────────────────────────┘       │
│                                                               │
└──────────────────────────────────────────────────────────────┘
```

### 16.4 Why NOT To Use AI for Primary Scoring

```yaml
reasons:
  determinism:
    concern: "AI produces different outputs for identical inputs"
    impact: "Users see different scores on refresh — destroys trust"
  
  latency:
    concern: "AI inference takes 2-10s per match"
    impact: "Cannot score 1000 jobs in <5 seconds"
  
  cost:
    concern: "GPU compute for every match is expensive"
    impact: "10k users × 100 jobs/day × 2s = 556 GPU-hours/day"
  
  opacity:
    concern: "Cannot trace why AI gave a specific score"
    impact: "Users cannot trust scores they can't understand"
  
  audit:
    concern: "AI scores cannot be verified or reproduced"
    impact: "Cannot debug or improve the system systematically"
  
  fairness:
    concern: "AI may learn biased scoring patterns"
    impact: "Unconscious bias in job recommendations"
```

### 16.5 AI Model Selection by Task

```yaml
task_model_mapping:
  match_explanation:
    selected: "qwen2.5:7b"
    rationale: "Sufficient for text generation, fast inference"
    fallback: "qwen2.5:32b (better quality, slower)"
  
  gap_analysis:
    selected: "qwen2.5:7b"
    rationale: "Structured output, well-defined task"
    fallback: "phi-4:14b (if Qwen unavailable)"
  
  career_advice:
    selected: "qwen2.5:32b"
    rationale: "Complex reasoning, nuanced advice needed"
    fallback: "llama3.1:70b (highest quality)"
  
  borderline_resolution:
    selected: "qwen2.5:7b"
    rationale: "Quick third opinion on structured data"
    fallback: "qwen2.5:32b"
  
  skill_discovery:
    selected: "qwen2.5:7b"
    rationale: "Simple classification task"
    fallback: "phi-4:14b"
```

---

## SECTION 17: EVALUATION FRAMEWORK

### 17.1 Offline Metrics

```yaml
offline_metrics:
  precision_at_k:
    description: "Fraction of top-k recommendations that are relevant"
    formula: "precision@k = relevant_in_top_k / k"
    targets:
      precision@10: "> 0.80"
      precision@25: "> 0.65"
      precision@50: "> 0.50"
  
  recall_at_k:
    description: "Fraction of all relevant jobs surfaced in top-k"
    formula: "recall@k = relevant_in_top_k / total_relevant"
    targets:
      recall@25: "> 0.50"
      recall@50: "> 0.70"
      recall@100: "> 0.85"
  
  ndcg_at_k:
    description: "Normalized Discounted Cumulative Gain — ranking quality"
    formula: "Standard NDCG with relevance grades"
    targets:
      ndcg@10: "> 0.85"
      ndcg@25: "> 0.75"
  
  mean_reciprocal_rank:
    description: "How early the first relevant job appears"
    targets:
      mrr: "> 0.70"
  
  spearman_correlation:
    description: "Correlation between predicted score and user rating"
    targets:
      spearman_rho: "> 0.60"
```

### 17.2 Online Metrics

```yaml
online_metrics:
  save_rate:
    description: "Fraction of matched jobs that user saves"
    target: "> 15%"
    measurement: "saved_jobs / job_matches shown in feed"
  
  apply_rate:
    description: "Fraction of matched jobs that user applies to"
    target: "> 5%"
    measurement: "applications / job_matches shown in feed"
  
  rejection_rate:
    description: "Fraction of matched jobs that user explicitly rejects"
    target: "< 10%"
    measurement: "rejected_jobs / job_matches shown in feed"
  
  engagement_rate:
    description: "Fraction of matched jobs with any user action"
    target: "> 40%"
    measurement: "(saves + applies + clicks) / shown_matches"
  
  satisfaction_score:
    description: "User rating of match quality (1-5)"
    target: "> 4.0"
    measurement: "In-app nudge: 'How relevant was this match?'"
  
  conversion_rate:
    description: "Jobs applied to that lead to interviews"
    target: "> industry average for cold applications"
    measurement: "interviews / applications"
```

### 17.3 A/B Test Framework

```yaml
ab_test_framework:
  methodology:
    - "Random split: 50% control, 50% test"
    - "Minimum 1000 users per variant"
    - "Minimum 7 days test duration"
    - "Statistical significance: p < 0.05"
  
  testable_variants:
    - "Weight adjustments (e.g., skill_match 0.30 → 0.35)"
    - "New scoring dimensions"
    - "Embedding model versions"
    - "Boost multiplier changes"
    - "AI explanation quality"
  
  measurement:
    primary: "apply_rate"
    secondary: ["save_rate", "satisfaction_score", "engagement_rate"]
    guardrail: "rejection_rate (must not increase)"
  
  rollout:
    - "Day 1-3: 10% test traffic"
    - "Day 4-7: 50% test traffic"
    - "Day 7+: Full rollout if successful"
    - "Rollback: Immediate if guardrail metric degrades"
```

### 17.4 Evaluation Dataset

```yaml
evaluation_dataset:
  source: "User interactions (saves, applies, rejects)"
  
  structure:
    user_id: UUID
    job_id: UUID
    features:
      - skill_match_score
      - experience_match_score
      - role_match_score
      - location_match_score
      - salary_match_score
      - industry_match_score
      - remote_match_score
      - embedding_score
      - ai_score
    label:
      user_action: "saved | applied | rejected | ignored"
      relevance: "1-5 (explicit rating when available)"
  
  size:
    initial: "1000 labeled matches (human-curated)"
    ongoing: "All user interactions flow into dataset"
  
  labeling:
    implicit: "User actions (save = 4, apply = 5, reject = 1, ignore = 2)"
    explicit: "Optional 'How relevant is this match?' (1-5)"
```

### 17.5 Model Comparison Framework

```yaml
model_comparison:
  baseline: "Keyword match only (TF-IDF)"
  
  variant_1: "Rules-based only (no embeddings, no AI)"
  variant_2: "Rules + Embeddings (no AI)"
  variant_3: "Rules + Embeddings + AI (full system)"
  
  comparison:
    - "Run all variants on same evaluation dataset"
    - "Compare precision, recall, NDCG"
    - "Measure latency and resource usage per variant"
    - "Select variant with best cost/quality trade-off"
```

---

## SECTION 18: SCALABILITY REVIEW

### 18.1 Scale Assumptions

```yaml
scale_targets:
  users:
    current: "100"
    target: "100,000"
  
  jobs:
    total: "10,000,000"
    active: "2,000,000"
    discovered_per_day: "50,000"
  
  matches:
    profiles_per_user: "1-3"
    matches_per_profile: "5,000 (scored)"
    stored_matches: "500M (100k users × 5000 avg)"
    feed_requests_per_second: "1000 (peak)"
  
  embeddings:
    embeddings_per_entity: "1-3"
    total_vectors: "12M (10M jobs + 200k user profiles)"
    dimension: "1024 (BGE-M3)"
    storage_per_vector: "4KB (1024 floats × 4 bytes)"
    total_vector_storage: "48 GB"
```

### 18.2 Storage Strategy

```yaml
storage_strategy:
  postgresql:
    job_matches:
      rows: "500M"
      strategy: "Partition by user_id hash (32 partitions)"
      indexes: ["user_id", "job_id", "match_score", "created_at"]
      retention: "Active matches only; archive > 90 day old with score < 50"
    
    job_match_profiles:
      note: "Match features stored as JSONB within job_match row"
      size: "~2KB per match (JSONB with scores + evidence)"
      total: "500M × 2KB = 1TB"
      strategy: "Compress old matches; archive to cold storage"
  
  qdrant:
    job_vectors:
      count: "10,000,000"
      storage: "48 GB"
      replication: "2x (96 GB total)"
      performance: "<50ms per query at 100 QPS"
    
    user_vectors:
      count: "200,000"
      storage: "1 GB"
      replication: "2x"
  
  redis:
    match_cache:
      purpose: "Cache frequent match queries"
      size: "10,000 user feed results"
      ttl: "15 minutes"
      memory: "~5 GB (10k × 500 results × 1KB)"
    
    feature_cache:
      purpose: "Cache extracted features"
      size: "10,000 user profiles + 100k job profiles"
      ttl: "1 hour (user), 24 hours (job)"
      memory: "~2 GB"
```

### 18.3 Caching Strategy

```yaml
caching_layers:
  layer_1_in_memory:
    location: "Application process"
    contents: "Skill taxonomy, weight config, model parameters"
    size: "~50 MB"
    refresh: "On deploy or config change"
  
  layer_2_redis:
    cache_1_user_profiles:
      key: "match:profile:user:{user_id}"
      ttl: "1 hour"
      invalidate: "On profile update event"
      size: "~10 KB per profile"
    
    cache_2_job_features:
      key: "match:job:features:{job_id}"
      ttl: "24 hours"
      invalidate: "On job update"
      size: "~5 KB per job"
    
    cache_3_user_feed:
      key: "match:feed:user:{user_id}:{page}"
      ttl: "15 minutes"
      invalidate: "On new job discovery for user"
      size: "~500 KB per feed page"
    
    cache_4_embedding_results:
      key: "match:embedding:user:{user_id}:top:100"
      ttl: "1 hour"
      invalidate: "On profile update"
      size: "~10 KB (100 job_ids + scores)"
  
  layer_3_database:
    job_matches:
      purpose: "Persistent storage"
      query: "SELECT * FROM job_matches WHERE user_id = :uid ORDER BY score DESC"
      index: "Covering index on (user_id, score DESC, created_at DESC)"
```

### 18.4 Embedding Infrastructure

```yaml
embedding_infrastructure:
  computation:
    batch_size: "32 jobs per batch"
    throughput: "~100 jobs/second on single GPU"
    peak_demand: "50k new jobs/day → ~8 minutes embedding time"
    infrastructure: "1x GPU (RTX 3060 12GB) for batch embedding"
  
  qdrant_cluster:
    nodes: "3 (minimum for HA)"
    replication: "2x"
    sharding: "By collection (jobs, users)"
    memory: "32 GB RAM per node"
    storage: "200 GB SSD per node"
  
  indexing:
    user_index:
      rebuild: "Daily (incremental)"
    job_index:
      rebuild: "Hourly (incremental for new jobs)"
    full_rebuild: "Weekly (off-peak)"
```

### 18.5 Performance Budgets

```yaml
performance_budgets:
  sync_single_match:
    p50: "<100ms"
    p95: "<300ms"
    p99: "<500ms"
    components:
      profile_load: "10ms (cached)"
      job_feature_load: "5ms (cached)"
      scoring: "15ms (8 dimensions)"
      embedding: "50ms (cached result)"
      explanation: "20ms (template-based)"
  
  sync_feed_50:
    p50: "<1s"
    p95: "<3s"
    p99: "<5s"
    components:
      batch_profile_load: "10ms"
      job_batch_load: "100ms (50 features from cache)"
      batch_scoring: "500ms (50 × 10ms)"
      embedding_batch: "200ms (50 cached lookups)"
      ranking: "50ms"
      explanations: "100ms"
  
  async_batch_1000:
    total_time: "<5 minutes"
    throughput: "~3-4 jobs/second/user"
    parallelism: "Batch process 16 users concurrently"
```

### 18.6 Bottleneck Analysis

```yaml
bottlenecks:
  storage:
    risk: "500M job_matches rows"
    mitigation: "Partition by user_id hash; archive stale low-score matches"
  
  computation:
    risk: "Embedding 50k new jobs/day"
    mitigation: "Batch processing on GPU; incremental (only new/updated jobs)"
  
  memory:
    risk: "10k cached feeds × 500 results × 1KB = 5GB"
    mitigation: "LRU eviction; reduce cache TTL for less active users"
  
  network:
    risk: "Qdrant queries per feed request"
    mitigation: "Cache embedding results; batch Qdrant queries"
```

---

## SECTION 19: OPEN SOURCE TOOLING

### 19.1 Tool Comparison Matrix

```yaml
vector_databases:
  qdrant:
    type: "Vector database"
    license: "Apache 2.0"
    hosted: "Self-hosted (Docker)"
    performance: "10k QPS per node"
    features: "Cosine, dot, Euclidean; filtering; quantization"
    recommendation: "PRIMARY CHOICE — best OSS vector DB"
  
  pgvector:
    type: "PostgreSQL extension"
    license: "PostgreSQL"
    hosted: "In-database"
    performance: "1k QPS with IVF index"
    features: "Exact + approximate search; indexed"
    recommendation: "Good for 10k-100k vectors; use Qdrant for 10M+"
  
  milvus:
    type: "Vector database"
    license: "Apache 2.0"
    hosted: "Self-hosted (complex)"
    performance: "High throughput"
    features: "GPU acceleration; hybrid search"
    recommendation: "Overkill for this scale; Qdrant simpler to operate"

embedding_models:
  bge_m3:
    provider: "BAAI"
    license: "MIT"
    dimensions: "1024"
    context: "8192"
    quality: "Excellent"
    multilingual: true
    dense_sparse: true
    ollama_support: true
    recommendation: "PRIMARY — best quality/speed/size balance"
  
  nomic_embed_text_v2:
    provider: "Nomic AI"
    license: "Apache 2.0"
    dimensions: "768-1024"
    context: "8192"
    quality: "Excellent"
    matryoshka: true
    ollama_support: true
    recommendation: "ALTERNATE — flexible dimensionality"
  
  all_minilm_l6_v2:
    provider: "Sentence-Transformers"
    license: "Apache 2.0"
    dimensions: "384"
    context: "256"
    quality: "Good"
    ollama_support: true
    recommendation: "FALLBACK — fast, for real-time use"

caching:
  redis:
    type: "In-memory cache"
    license: "BSD"
    recommendation: "PRIMARY — de facto standard"
  
  valkey:
    type: "Redis fork"
    license: "BSD"
    recommendation: "ALTERNATE — Redis-compatible, fully OSS"
  
  dragonfly:
    type: "Multi-threaded cache"
    license: "BSL (source-available)"
    recommendation: "Not recommended — prefer OSS license"

similarity_computation:
  scipy:
    type: "Scientific computing"
    license: "BSD"
    use: "Cosine similarity, matrix operations"
  
  numpy:
    type: "Array computation"
    license: "BSD"
    use: "Vector operations, normalization"
  
  rapidfuzz:
    type: "String matching"
    license: "MIT"
    use: "Fuzzy skill name matching, deduplication"

ml_models:
  lightfm:
    type: "Hybrid collaborative filtering"
    license: "Apache 2.0"
    use: "Cold-start personalization"
  
  scikit_learn:
    type: "ML toolkit"
    license: "BSD"
    use: "Feature importance, logistic regression"
  
  xgboost:
    type: "Gradient boosting"
    license: "Apache 2.0"
    use: "Ranking model (LambdaRank)"
```

### 19.2 Recommended Stack

```yaml
primary_stack:
  vector_database: "Qdrant (Docker, standalone)"
  embedding_model: "BGE-M3 (via Ollama)"
  cache: "Redis (Docker)"
  string_matching: "rapidfuzz"
  vector_ops: "numpy"
  ml_framework: "scikit-learn (initial), LightFM (collaborative)"
  monitoring: "Prometheus + Grafana"
  
alternative_stack:
  vector_database: "pgvector (simpler, fewer components)"
  embedding_model: "Nomic Embed Text v2 (via Ollama)"
  cache: "Valkey (fully OSS Redis)"
  string_matching: "thefuzz (rapidfuzz fork)"
  vector_ops: "numpy"
  ml_framework: "scikit-learn"
```

---

## SECTION 20: FINAL RECOMMENDATIONS

### 20.1 Architecture Decisions

```yaml
architectural_decisions:
  decision_1_hybrid_matching:
    choice: "Three-layer hybrid (rules + embeddings + conditional AI)"
    rationale: "Rules provide determinism and speed; embeddings add semantic depth; AI adds nuance where needed"
    tradeoff: "More complex than any single approach, but more robust"
  
  decision_2_ai_for_explanation_only:
    choice: "AI never used for primary scoring"
    rationale: "Determinism, latency, cost, and auditability requirements"
    tradeoff: "Missing some edge-case nuance in scoring"
  
  decision_3_skill_taxonomy_over_pure_ml:
    choice: "Curated skill taxonomy with ML-assisted extraction"
    rationale: "Deterministic, auditable, incrementally improvable"
    tradeoff: "Manual maintenance of taxonomy relationships"
  
  decision_4_qdrant_over_pgvector:
    choice: "Dedicated vector database (Qdrant)"
    rationale: "10M+ vectors need dedicated infrastructure, not a PostgreSQL extension"
    tradeoff: "One more infrastructure component to operate"
  
  decision_5_offline_batch_over_real_time:
    choice: "Pre-compute matches in batch, cache for fast reads"
    rationale: "1000 jobs × 8 scoring dimensions can't run synchronously at scale"
    tradeoff: "Matches are slightly stale (minutes to hours old)"
  
  decision_6_weighted_linear_over_ml_ranked:
    choice: "Weighted linear scoring as primary, ML ranking as future enhancement"
    rationale: "Transparent, debuggable, user-configurable"
    tradeoff: "Linear model may miss non-linear feature interactions"
```

### 20.2 Production Checklist

```yaml
pre_launch:
  critical:
    - "Skill taxonomy loaded and verified with 5000+ skills"
    - "All 8 scoring dimensions unit-tested with edge cases"
    - "Embedding model deployed and responding via Ollama"
    - "Qdrant collection created with correct vector dimensions"
    - "Redis cache configured with memory limits"
    - "Batch pipeline tested with 1000 synthetic jobs"
    - "Sync matcher tested at <500ms p95"
    - "Deduplication verified against duplicate job listings"
  
  important:
    - "Explanation templates reviewed for quality and tone"
    - "Gap analysis suggestions curated by domain"
    - "Feedback loop implemented (save/reject → weight adjustment)"
    - "A/B test framework ready (50/50 split)"
    - "Monitoring dashboard: match latency, score distribution"
    - "Alerting: match failures, embedding service down"
  
  nice_to_have:
    - "Labeled evaluation dataset (100+ human-curated matches)"
    - "Career trajectory analysis"
    - "AI explanation for top-3 matches"

post_launch_week_1:
  - "Monitor score distribution for anomalies"
  - "Survey 10 users on match quality"
  - "Check embedding similarity distribution"
  - "Verify cache hit rates > 80%"
  - "Tune boost multipliers based on early feedback"

post_launch_month_1:
  - "Compute precision/recall against user saves"
  - "Identify and fix systematic scoring biases"
  - "A/B test weight adjustments"
  - "Collect and label 1000 matches for evaluation"
  - "Review and expand skill taxonomy relationships"
```

### 20.3 Risk Assessment

```yaml
risks:
  risk_1_taxonomy_drift:
    likelihood: "High"
    impact: "Medium"
    mitigation: "Quarterly taxonomy review; automated gap detection"
    description: "New technologies emerge; existing relationships become stale"
  
  risk_2_embedding_model_deprecation:
    likelihood: "Medium"
    impact: "High"
    mitigation: "Abstract embedding provider; store raw text for re-embedding"
    description: "OSS embedding models evolve; need to regenerate 10M vectors"
  
  risk_3_scoring_bias:
    likelihood: "Low"
    impact: "High"
    mitigation: "Regular bias audits; demographic-agnostic features"
    description: "Scoring may inadvertently favor certain profiles"
  
  risk_4_cold_start_poor_quality:
    likelihood: "Medium"
    impact: "Medium"
    mitigation: "Progressive personalization; good default weights"
    description: "New users with no history get generic matches"
  
  risk_5_performance_degradation_at_scale:
    likelihood: "Low"
    impact: "Critical"
    mitigation: "Load testing; partitioning; caching strategy"
    description: "10M jobs × 100k users stresses batch pipeline"
  
  risk_6_ollama_inference_latency:
    likelihood: "Medium"
    impact: "Medium"
    mitigation: "AI is async and non-blocking; timeouts and fallbacks"
    description: "AI calls may timeout during high load"
```

### 20.4 Future Improvements

```yaml
phase_2_enhancements:
  ml_ranking_model:
    description: "Replace weighted linear scoring with LambdaRank model"
    prerequisite: "10k+ labeled matches"
    benefit: "10-20% improvement in ranking quality"
    approach: "Train on user interactions (saves = positive, rejects = negative)"
  
  collaborative_filtering:
    description: "Add collaborative filtering for cold-start and serendipity"
    prerequisite: "10k+ users with interaction history"
    benefit: "Discover relevant jobs user wouldn't find themselves"
    approach: "LightFM with user-skill and job-skill interaction matrix"
  
  real_time_personalization:
    description: "Update weights instantly on user action"
    prerequisite: "Feedback pipeline streaming to Redis"
    benefit: "Immediate response to user preferences"
    approach: "Online learning with lightweight model (logistic regression)"
  
  multi_vector_embedding:
    description: "Multiple embeddings per entity (skills, experience, education)"
    prerequisite: "Qdrant multi-vector support"
    benefit: "More nuanced semantic matching"
    approach: "Separate Qdrant collections per embedding type"
  
  career_trajectory_matching:
    description: "Match based on projected career path, not just current state"
    prerequisite: "Career progression data across users"
    benefit: "Recommend growth-oriented roles, not just safe matches"
    approach: "Markov chain on role transitions across user population"
  
  conversational_matching:
    description: "User refines matches via natural language"
    prerequisite: "AI integration layer mature"
    benefit: "High-quality, personalized matching"
    approach: "Ollama-powered chat interface for match refinement"
  
  automated_skill_discovery:
    description: "Auto-detect new skills from job descriptions and user activity"
    prerequisite: "Skill taxonomy maintenance process"
    benefit: "Taxonomy stays current without manual curation"
    approach: "Weekly NLP pipeline extracting emerging skills from new JDs"

phase_3_advanced:
  rag_enhanced_matching:
    description: "Retrieve relevant job context via RAG before scoring"
    benefit: "Understand company culture, team context from multiple sources"
    approach: "Qdrant hybrid search on job + company research + reviews"
  
  multi_modal_matching:
    description: "Incorporate company reviews, culture, growth data"
    benefit: "Match on holistic fit, not just skills and salary"
    approach: "Score augmentation from company research embeddings"
  
  federated_matching:
    description: "Cross-instance matching for multi-tenant deployment"
    benefit: "Aggregate job data across tenants for better matching"
    approach: "Federated Qdrant queries with tenant isolation"
```

---

## APPENDIX A: MATCH FLOW SEQUENCE DIAGRAM

```
User            API              Matching Engine       DB              Ollama          Qdrant
 │               │                    │                 │                │               │
 │──GET /feed───▶│                    │                 │                │               │
 │               │──get_profile()────▶│                 │                │               │
 │               │                    │──load_profile──▶│                │               │
 │               │                    │◀─profile_data───│                │               │
 │               │                    │                  │                │               │
 │               │                    │──load_features──▶│                │               │
 │               │                    │◀─feature_vector──│                │               │
 │               │                    │                  │                │               │
 │               │                    │──load_jobs──────▶│                │               │
 │               │                    │◀─active_jobs[i]──│                │               │
 │               │                    │                  │                │               │
 │               │                    │──scoring_loop────│                │               │
 │               │                    │  for each job:   │                │               │
 │               │                    │  rules_score()   │                │               │
 │               │                    │  skill_match()   │                │               │
 │               │                    │  exp_match()     │                │               │
 │               │                    │  role_match()    │                │               │
 │               │                    │  location_match()│                │               │
 │               │                    │  salary_match()  │                │               │
 │               │                    │                  │                │               │
 │               │                    │──embedding_query─│──────────────────────────────▶│
 │               │                    │◀─similar_jobs────│──────────────────────────────│
 │               │                    │                  │                │               │
 │               │                    │──aggregate_scores│                │               │
 │               │                    │──apply_boosts────│                │               │
 │               │                    │──deduplicate─────│                │               │
 │               │                    │                  │                │               │
 │               │                    │──explain_matches│                │               │
 │               │                    │──generate_gaps───│                │               │
 │               │                    │                  │                │               │
 │               │                    │──ai_explain(if)─│────────────────▶│               │
 │               │                    │◀─ai_narrative────│◀───────────────│               │
 │               │                    │                  │                │               │
 │               │                    │──persist_matches─▶│                │               │
 │               │◀─ranked_feed───────│                  │                │               │
 │◀──feed_json───│                    │                  │                │               │
 │               │                    │                  │                │               │
 │──POST /save──▶│                    │                  │                │               │
 │               │──save_job()───────▶│                  │                │               │
 │               │                    │──upsert_saved───▶│                │               │
 │               │                    │──update_weights──│                │               │
 │               │                    │                  │                │               │
```

---

## APPENDIX B: SCORING WEIGHT CONFIGURATION

```yaml
# config/matching_weights.yaml
# Default weights — overridable per user

scoring_weights:
  skill_match: 0.30
  experience_match: 0.25
  role_match: 0.15
  location_match: 0.10
  salary_match: 0.08
  industry_match: 0.05
  remote_match: 0.05
  career_goal_match: 0.02

boosts:
  freshness: 1.15
  salary_above_expectation: 1.10
  remote_alignment: 1.05
  exceptional_skill_fit: 1.10
  user_engagement_pattern: 1.05
  referral_available: 1.15
  
  caps:
    max_single_boost: 1.20
    total_boost_multiplier: 1.50

thresholds:
  minimum_match_score: 20
  ai_review_min_score: 40
  ai_review_max_score: 60
  embedding_min_similarity: 0.30
  skill_tier_exact: 1.0
  skill_tier_related: 0.75
  skill_tier_family: 0.50
  skill_tier_transferable: 0.25
```

---

*End of Job Matching Engine Architecture Document v1.0*
