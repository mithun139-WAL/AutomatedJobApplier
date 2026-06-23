# Job Discovery Engine Architecture

**Version:** 1.0  
**Date:** 2026-06-09  
**System:** AI-Powered Job Search Operating System  
**Classification:** Architecture — Pre-Implementation  
**Primary Stack:** Python 3.13+, FastAPI, PostgreSQL 16, Ollama  
**Phase 1 Sources:** Greenhouse, Lever, Wellfound, YC Jobs, RemoteOK, WeWorkRemotely  
**Future Sources:** LinkedIn, Indeed, Naukri, Monster

---

## Table of Contents

1. [System Overview](#section-1-system-overview)
2. [Project Structure](#section-2-project-structure)
3. [Job Source Architecture](#section-3-job-source-architecture)
4. [Collection Pipeline](#section-4-collection-pipeline)
5. [Greenhouse Integration](#section-5-greenhouse-integration)
6. [Lever Integration](#section-6-lever-integration)
7. [Remote Job Sources](#section-7-remote-job-sources)
8. [Normalized Job Model](#section-8-normalized-job-model)
9. [Job Parsing Engine](#section-9-job-parsing-engine)
10. [Job Normalization Engine](#section-10-job-normalization-engine)
11. [Deduplication Engine](#section-11-deduplication-engine)
12. [Job Quality Scoring](#section-12-job-quality-scoring)
13. [Job Enrichment Engine](#section-13-job-enrichment-engine)
14. [Search Architecture](#section-14-search-architecture)
15. [Scheduling Architecture](#section-15-scheduling-architecture)
16. [AI Assisted Extraction](#section-16-ai-assisted-extraction)
17. [Observability](#section-17-observability)
18. [Scalability Review](#section-18-scalability-review)
19. [Open Source Tooling](#section-19-open-source-tooling)
20. [Final Recommendations](#section-20-final-recommendations)

---

## Section 1: System Overview

### Purpose

The Job Discovery Engine continuously finds, collects, normalizes, and stores job postings from multiple external sources. It is the inbound gateway for all job data entering the system. Every downstream capability — job matching, resume tailoring, ATS evaluation, application tracking, analytics — depends on the breadth, quality, and freshness of the job inventory this engine produces.

### Responsibilities

| Responsibility | Description |
|----------------|-------------|
| Source management | Register, configure, and monitor job sources (API, RSS, HTML scrape) |
| Collection | Fetch job postings from external sources with rate limiting and retry |
| Parsing | Extract structured fields from source-specific formats |
| Normalization | Standardize companies, skills, locations, salaries, employment types |
| Deduplication | Detect and mark duplicates within and across sources |
| Quality scoring | Compute completeness, freshness, and confidence scores per job |
| Enrichment | Augment jobs with company metadata, tech stack classification |
| Storage | Persist normalized jobs in PostgreSQL with proper indexing |
| Scheduling | Periodic, incremental, and backfill collection strategies |
| AI augmentation | Use LLMs for extraction, categorization, and classification of unstructured data |
| Expiry management | Detect and mark expired or filled jobs |

### Boundaries

| Inside Scope | Outside Scope |
|-------------|---------------|
| Job posting collection from external APIs/scraping | Job application submission |
| Parsing and normalizing job data | Resume tailoring |
| Deduplication within and across sources | ATS evaluation |
| Company metadata enrichment | Application tracking |
| Job quality scoring | Interview scheduling |
| Technology extraction and classification | Company research generation |
| Full-text and skill-based search | User notification (service layer) |
| Expiry detection | Analytics aggregation |

### Inputs

| Input | Format | Source Type |
|-------|--------|-------------|
| Greenhouse API response | JSON (REST API) | API |
| Lever API response | JSON (REST API) | API |
| Wellfound HTML pages | HTML | Scrape |
| YC Jobs HTML pages | HTML | Scrape |
| RemoteOK API response | JSON (REST API) | API |
| WeWorkRemotely HTML pages | HTML | Scrape |
| LinkedIn API (future) | JSON (REST API) | API |
| Indeed RSS/API (future) | XML / JSON | RSS / API |
| Naukri (future) | HTML | Scrape |

### Outputs

| Output | Description | Consumer |
|--------|-------------|----------|
| Normalized Job record | Structured job with all parsed fields | PostgreSQL (jobs table) |
| Normalized Company record | Canonical company with metadata | PostgreSQL (companies table) |
| JobMatch candidate | Job ready for matching against user profiles | Job Matching Service |
| Search index | Full-text searchable job content | PostgreSQL FTS |
| Quality score | Computed quality metrics per job | Job Ranking, User surfacing |
| Collection metrics | Source health, throughput, error rates | Observability |

### Success Criteria

| Criterion | Target | Measurement |
|-----------|--------|-------------|
| Collection coverage | >95% of available postings from each source | Compare source count vs stored count |
| Collection freshness | <4 hours for API sources, <24 hours for scraped | Staleness tracking per source |
| Deduplication precision | >95% (few false positives) | Manual audit of flagged duplicates |
| Deduplication recall | >90% (few missed duplicates) | Manual audit of known duplicates |
| Parsing accuracy | >90% field extraction accuracy | Comparison with human-annotated samples |
| Normalization accuracy | >95% company name resolution | Match rate against company database |
| Pipeline uptime | >99.5% collection success rate | Successful runs / total runs |
| End-to-end latency | <5 min from posting to DB for API sources | Timestamp delta (posted → stored) |
| Error rate | <5% collection failures | Failed fetches / total fetches |

### Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────────────────┐
│                              Job Discovery Engine                                    │
│                                                                                     │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐               │
│  │ Schedule    │  │ Collector   │  │ Rate        │  │ Retry       │               │
│  │ Manager     │─>│ Pool        │─>│ Limiter     │─>│ Handler     │               │
│  │ (cron/delta)│  │ (N workers) │  │ (token bkt) │  │ (exp backoff)│               │
│  └─────────────┘  └──────┬──────┘  └─────────────┘  └─────────────┘               │
│                          │                                                         │
│                          ▼                                                         │
│  ┌──────────────────────────────────────────────────────────────────────────┐      │
│  │                         Source Adapters                                   │      │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐       │      │
│  │  │Greenhouse│ │  Lever   │ │Wellfound │ │ YC Jobs  │ │RemoteOK  │       │      │
│  │  │  API     │ │  API     │ │ Scrape   │ │ Scrape   │ │  API     │       │      │
│  │  └──────────┘ └──────────┘ └──────────┘ └──────────┘ └──────────┘       │      │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐                                │      │
│  │  │WWR       │ │ LinkedIn │ │ Indeed   │  (Future)                      │      │
│  │  │Scrape    │ │ (Future) │ │ (Future) │                                │      │
│  │  └──────────┘ └──────────┘ └──────────┘                                │      │
│  └──────────────────────────────────────────────────────────────────────────┘      │
│                          │                                                         │
│                          ▼                                                         │
│  ┌──────────────────────────────────────────────────────────────────────────┐      │
│  │                      Raw Collection Store (MinIO)                         │      │
│  │  Raw JSON/HTML/XML per source per run — immutable archive                │      │
│  └──────────────────────────────────────────────────────────────────────────┘      │
│                          │                                                         │
│                          ▼                                                         │
│  ┌──────────────────────────────────────────────────────────────────────────┐      │
│  │                         Parsing Pipeline                                  │      │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐       │      │
│  │  │ Field    │ │ Skill    │ │ Salary   │ │ Location │ │ Company  │       │      │
│  │  │Extractor │ │Extractor │ │Extractor │ │Extractor │ │Extractor │       │      │
│  │  └──────────┘ └──────────┘ └──────────┘ └──────────┘ └──────────┘       │      │
│  └──────────────────────────────────────────────────────────────────────────┘      │
│                          │                                                         │
│                          ▼                                                         │
│  ┌──────────────────────────────────────────────────────────────────────────┐      │
│  │                      Normalization Pipeline                               │      │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐       │      │
│  │  │Company   │ │ Location │ │  Skill   │ │  Salary  │ │  Emp.    │       │      │
│  │  │Normalizer│ │Normalizer│ │Normalizer│ │Normalizer│ │Type Norm │       │      │
│  │  └──────────┘ └──────────┘ └──────────┘ └──────────┘ └──────────┘       │      │
│  └──────────────────────────────────────────────────────────────────────────┘      │
│                          │                                                         │
│                          ▼                                                         │
│  ┌──────────────────────────────────────────────────────────────────────────┐      │
│  │                     Deduplication Engine                                  │      │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐                    │      │
│  │  │Exact ID  │ │  URL     │ │  Title + │ │  AI      │                    │      │
│  │  │ Dedup    │ │  Dedup   │ │ Company  │ │ Semantic │                    │      │
│  │  │          │ │          │ │  Dedup   │ │  Dedup   │                    │      │
│  │  └──────────┘ └──────────┘ └──────────┘ └──────────┘                    │      │
│  └──────────────────────────────────────────────────────────────────────────┘      │
│                          │                                                         │
│                          ▼                                                         │
│  ┌──────────────────────────────────────────────────────────────────────────┐      │
│  │                      Quality Scoring + Enrichment                        │      │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐                    │      │
│  │  │Quality   │ │Company   │ │ Tech     │ │ Skill    │                    │      │
│  │  │Scorer    │ │Enrichment│ │Classify  │ │Mapping   │                    │      │
│  │  └──────────┘ └──────────┘ └──────────┘ └──────────┘                    │      │
│  └──────────────────────────────────────────────────────────────────────────┘      │
│                          │                                                         │
│                          ▼                                                         │
│  ┌──────────────────────────────────────────────────────────────────────────┐      │
│  │                         Storage Layer                                    │      │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐                    │      │
│  │  │PostgreSQL│ │PostgreSQL│ │PostgreSQL│ │  MinIO   │                    │      │
│  │  │  jobs    │ │companies │ │job_source│ │  Raw     │                    │      │
│  │  │          │ │          │ │    s     │ │Responses │                    │      │
│  │  └──────────┘ └──────────┘ └──────────┘ └──────────┘                    │      │
│  └──────────────────────────────────────────────────────────────────────────┘      │
│                          │                                                         │
│                          ▼                                                         │
│  ┌──────────────────────────────────────────────────────────────────────────┐      │
│  │                        Events Published                                  │      │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐                    │      │
│  │  │Job       │ │Job       │ │ Job      │ │ Job      │                    │      │
│  │  │Discovered│ │Matched   │ │Expired   │ │Duplicate │                    │      │
│  │  └──────────┘ └──────────┘ └──────────┘ └──────────┘                    │      │
│  └──────────────────────────────────────────────────────────────────────────┘      │
└─────────────────────────────────────────────────────────────────────────────────────┘
```

---

## Section 2: Project Structure

### Directory Layout

```
backend/app/
├── job_discovery/
│   ├── __init__.py
│   │
│   ├── core/
│   │   ├── __init__.py
│   │   ├── base.py                # AbstractSource, CollectionResult, ParsedJob
│   │   ├── config.py              # Source configs, rate limits, schedules
│   │   ├── errors.py              # CollectionError, ParseError, DedupError
│   │   └── types.py               # SourceType, CollectionMode, JobStatus, JobQuality
│   │
│   ├── collectors/
│   │   ├── __init__.py
│   │   ├── base.py                # AbstractCollector (interface all sources implement)
│   │   ├── http_collector.py      # HTTP GET/POST collector (for REST APIs)
│   │   ├── html_collector.py      # HTML page collector (for scraped sources)
│   │   ├── rss_collector.py       # RSS feed collector (for XML feeds)
│   │   ├── factory.py             # CollectorFactory (creates collectors from config)
│   │   └── pool.py                # CollectorPool (manages concurrent collectors)
│   │
│   ├── sources/
│   │   ├── __init__.py
│   │   ├── base.py                # JobSourceAdapter (collect + parse + normalize)
│   │   ├── greenhouse.py           # GreenhouseSource
│   │   ├── lever.py               # LeverSource
│   │   ├── wellfound.py           # WellfoundSource
│   │   ├── yc_jobs.py             # YCJobsSource
│   │   ├── remoteok.py            # RemoteOKSource
│   │   ├── weworkremotely.py      # WeWorkRemotelySource
│   │   └── registry.py            # SourceRegistry (all registered sources)
│   │
│   ├── parsers/
│   │   ├── __init__.py
│   │   ├── base.py                # AbstractParser
│   │   ├── json_parser.py         # JSON response parser (for API sources)
│   │   ├── html_parser.py         # HTML parser (for scraped sources, uses BeautifulSoup)
│   │   ├── rss_parser.py          # RSS/XML parser
│   │   ├── field_extractor.py     # FieldExtractor (extracts specific fields)
│   │   ├── skill_extractor.py     # SkillExtractor (AI + rule-based)
│   │   ├── salary_extractor.py    # SalaryExtractor (regex + AI)
│   │   ├── location_extractor.py  # LocationExtractor (regex + geocoding)
│   │   └── description_cleaner.py # DescriptionCleaner (HTML→Markdown)
│   │
│   ├── normalizers/
│   │   ├── __init__.py
│   │   ├── base.py                # AbstractNormalizer
│   │   ├── company_normalizer.py  # CompanyNormalizer (dedup + canonicalize)
│   │   ├── location_normalizer.py # LocationNormalizer (city → state → country)
│   │   ├── skill_normalizer.py    # SkillNormalizer (canonical skill names)
│   │   ├── salary_normalizer.py   # SalaryNormalizer (standardize amounts + intervals)
│   │   ├── employment_normalizer.py # EmploymentTypeNormalizer
│   │   └── description_normalizer.py # DescriptionNormalizer (clean→md)
│   │
│   ├── deduplicators/
│   │   ├── __init__.py
│   │   ├── base.py                # AbstractDeduplicator
│   │   ├── exact_id.py            # ExactIdDeduplicator (source_id + external_id)
│   │   ├── url_dedup.py           # UrlDeduplicator (source_url)
│   │   ├── fuzzy_dedup.py         # FuzzyDeduplicator (title + company similarity)
│   │   ├── cross_source.py        # CrossSourceDeduplicator (across sources)
│   │   └── engine.py              # DeduplicationEngine (orchestrates all strategies)
│   │
│   ├── rankers/
│   │   ├── __init__.py
│   │   ├── quality_scorer.py      # JobQualityScorer (completeness, freshness, confidence)
│   │   ├── freshness_scorer.py    # FreshnessScorer (posted_at recency)
│   │   ├── relevance_scorer.py    # RelevanceScorer (future: compute initial relevance)
│   │   └── priority.py            # PriorityCalculator (combined score for sorting)
│   │
│   ├── enrichment/
│   │   ├── __init__.py
│   │   ├── base.py                # AbstractEnricher
│   │   ├── company_enricher.py    # CompanyEnricher (description, industry, size, founded)
│   │   ├── tech_classifier.py     # TechClassifier (categorize tech stack)
│   │   ├── role_classifier.py     # RoleClassifier (role level, department)
│   │   └── location_enricher.py   # LocationEnricher (coordinates, timezone, region)
│   │
│   ├── search/
│   │   ├── __init__.py
│   │   ├── fts_engine.py          # FTSEngine (PostgreSQL full-text search)
│   │   ├── skill_search.py        # SkillSearchEngine (tech_stack GIN index)
│   │   └── query_builder.py       # SearchQueryBuilder (build complex search queries)
│   │
│   ├── pipeline/
│   │   ├── __init__.py
│   │   ├── orchestrator.py        # JobDiscoveryOrchestrator (end-to-end pipeline)
│   │   ├── scheduler.py           # CollectionScheduler (cron, incremental, backfill)
│   │   ├── rate_limiter.py        # RateLimiter (token bucket per source)
│   │   └── retry_handler.py       # RetryHandler (exponential backoff per source)
│   │
│   ├── storage/
│   │   ├── __init__.py
│   │   ├── writer.py              # JobWriter (insert/update jobs, companies)
│   │   ├── raw_store.py           # RawResponseStore (MinIO for raw responses)
│   │   └── batch_writer.py        # BatchJobWriter (bulk insert for large collections)
│   │
│   ├── observability/
│   │   ├── __init__.py
│   │   ├── metrics.py             # CollectionMetrics (Prometheus)
│   │   ├── tracker.py             # CollectionTracker (per-source per-run tracking)
│   │   └── logger.py              # Structured collection logger
│   │
│   └── ai/
│       ├── __init__.py
│       ├── extraction.py          # AIExtractionService (Ollama-based field extraction)
│       ├── classification.py      # AIClassificationService (role, industry classification)
│       └── categorization.py      # AICategorizationService (tech stack categorization)
```

### Responsibility Breakdown

| Package | Responsibility |
|---------|---------------|
| `core/` | Base types, abstractions, configuration, error hierarchy |
| `collectors/` | HTTP/HTML/RSS collection with rate limiting and retry |
| `sources/` | Source-specific adapters (one per job source) |
| `parsers/` | Structured field extraction from raw responses |
| `normalizers/` | Canonicalization of companies, skills, locations, salaries |
| `deduplicators/` | Multi-strategy deduplication (exact, fuzzy, cross-source) |
| `rankers/` | Quality, freshness, and priority scoring |
| `enrichment/` | Job augmentation (company metadata, tech classification) |
| `search/` | Full-text search, skill search, query building |
| `pipeline/` | End-to-end orchestration, scheduling, rate limiting |
| `storage/` | Database writes, raw response archival |
| `observability/` | Metrics, tracking, structured logging |
| `ai/` | Ollama-based extraction, classification, categorization |

---

## Section 3: Job Source Architecture

### Source Abstraction

Every job source implements the same `JobSourceAdapter` interface, enabling uniform treatment across the pipeline:

```python
class JobSourceAdapter(ABC):
    """
    Adapter for a single job source (e.g., Greenhouse, Lever).
    
    Every source implements:
      - collect(): fetch raw job postings from the source
      - parse(): convert raw responses to ParsedJob objects
      - normalize(): source-specific normalization before the global pipeline
    
    The adapter encapsulates all source-specific logic.
    Adding a new source = implementing this interface.
    """

    @property
    @abstractmethod
    def source_name(self) -> str:
        """Unique source identifier: 'greenhouse', 'lever', 'wellfound'."""
        ...

    @property
    @abstractmethod
    def source_type(self) -> SourceType:
        """API | HTML_SCRAPE | RSS | MANUAL"""
        ...

    @abstractmethod
    async def collect(
        self,
        mode: CollectionMode,      # full | incremental | backfill
        since: datetime | None,    # last successful collection time
    ) -> CollectionResult:
        """
        Fetch raw job postings from the source.
        
        Returns:
          - raw_responses: list of raw response bytes (JSON, HTML, XML)
          - metadata: source-specific pagination info, rate limit state
          - errors: any per-item errors encountered
        """
        ...

    @abstractmethod
    async def parse(
        self,
        raw_responses: list[RawResponse],
    ) -> list[ParsedJob]:
        """
        Convert raw responses to ParsedJob objects.
        
        Each source has different response structure.
        This method extracts the source-specific fields.
        """
        ...

    @abstractmethod
    async def normalize_source(
        self,
        parsed: list[ParsedJob],
    ) -> list[PartiallyNormalizedJob]:
        """
        Source-specific normalization.
        
        Some sources provide data that needs source-specific cleanup
        before the global normalization pipeline runs.
        """
        ...
```

### Collector Abstraction

```python
class AbstractCollector(ABC):
    """
    Responsible for HTTP communication with a job source.
    
    Separated from source adapter to allow reuse:
      - HttpCollector: REST API calls (Greenhouse, Lever, RemoteOK)
      - HtmlCollector: HTML page fetching (Wellfound, YC Jobs, WeWorkRemotely)
      - RssCollector: RSS feed parsing (for sources that offer RSS)
    """

    @abstractmethod
    async def fetch(
        self,
        url: str,
        headers: dict | None = None,
        params: dict | None = None,
        method: str = "GET",
    ) -> CollectorResponse: ...

    @abstractmethod
    async def fetch_paginated(
        self,
        base_url: str,
        pagination: PaginationStrategy,
        max_pages: int = 100,
    ) -> AsyncIterator[CollectorResponse]: ...
```

### Parser Abstraction

```python
class AbstractParser(ABC):
    """
    Parses raw response content into source-agnostic ParsedJob.
    
    Each source adapter composes the parsers it needs:
      - JSONParser: for REST API sources
      - HTMLParser: for scraped sources
      - FieldExtractor: shared extraction logic
    """

    @abstractmethod
    async def parse(self, raw: RawResponse) -> list[ParsedJob]: ...
```

### Normalizer Abstraction

```python
class AbstractNormalizer(ABC):
    """
    Normalizes a specific dimension of job data.
    
    Each normalizer is a composable unit:
      - CompanyNormalizer: match + canonicalize company names
      - SkillNormalizer: canonicalize skill names
      - LocationNormalizer: extract city/state/country
      - SalaryNormalizer: standardize amount + interval
    """

    @abstractmethod
    async def normalize(self, job: PartiallyNormalizedJob) -> NormalizedJob: ...
```

### Adding a New Source

To add a new job source:

```
1. Create source file: sources/{name}.py
2. Implement JobSourceAdapter (collect + parse + normalize_source)
3. Add source configuration to config.py (base_url, rate_limit, schedule)
4. Register in SourceRegistry
5. (Optional) Add source-specific parser if response format is unique
6. (Optional) Add source-specific normalizer if normalization is unique
7. Seed job_sources table with the new source metadata
```

Estimated effort per source:
- REST API source (Greenhouse, Lever): 1-2 days
- Static HTML scrape (Wellfound, YC Jobs): 2-4 days
- Complex scrape (LinkedIn, Indeed): 1-2 weeks

---

## Section 4: Collection Pipeline

### Pipeline Flow

```
Scheduler triggers collection
       │
       ▼
┌──────────────────────────────────────────────────────────────────────┐
│  1. Source Selection                                                 │
│     SourceRegistry.get_active_sources()                              │
│     Filter: is_active=True, not rate_limited, health_ok             │
│     Return: list of source adapters to collect                      │
└──────────────────────────────┬───────────────────────────────────────┘
                               │
                               ▼
┌──────────────────────────────────────────────────────────────────────┐
│  2. Collection Preparation                                          │
│     For each source:                                                │
│       - Determine collection mode (full | incremental | backfill)   │
│       - Load source config (base_url, api_key, rate_limit)          │
│       - Load last run timestamp (from collection_tracker)           │
│       - Create collector instance (HttpCollector / HtmlCollector)   │
└──────────────────────────────┬───────────────────────────────────────┘
                               │
                               ▼
┌──────────────────────────────────────────────────────────────────────┐
│  3. Collection Execution                                            │
│     For each source (potentially in parallel):                      │
│       │                                                             │
│       ├── 3a. Acquire rate limit token (token bucket)              │
│       │                                                             │
│       ├── 3b. Execute HTTP request (with retry + timeout)          │
│       │     ├── Success → store raw response in MinIO              │
│       │     ├── Rate limited → wait and retry                      │
│       │     ├── Server error (5xx) → retry with backoff            │
│       │     ├── Client error (4xx) → log error, alert if critical  │
│       │     └── Timeout → retry once, then skip                    │
│       │                                                             │
│       └── 3c. Handle pagination (if applicable)                    │
│             ├── API sources: page parameter, cursor, offset        │
│             ├── Scraped sources: next page link, load more button  │
│             └── Continue until: no more pages OR max_pages reached │
└──────────────────────────────┬───────────────────────────────────────┘
                               │
                               ▼
┌──────────────────────────────────────────────────────────────────────┐
│  4. Raw Response Archival                                          │
│     Store raw response in MinIO:                                   │
│       raw_responses/{source_name}/{run_id}/{page_number}.{ext}     │
│     Archived for: audit, re-processing, debugging                 │
└──────────────────────────────┬───────────────────────────────────────┘
                               │
                               ▼
┌──────────────────────────────────────────────────────────────────────┐
│  5. Parsing                                                         │
│     For each raw response:                                          │
│       ├── 5a. Source-specific parse (adapter.parse())              │
│       │     - JSON: extract fields from JSON structure             │
│       │     - HTML: extract fields via BeautifulSoup selectors     │
│       │                                                             │
│       └── 5b. Common field extraction                              │
│             - Description cleaning (HTML → Markdown)               │
│             - Skill extraction (from description)                  │
│             - Tech stack identification                            │
│             - Salary extraction (regex from description)           │
│             - Location extraction (field + regex)                  │
└──────────────────────────────┬───────────────────────────────────────┘
                               │
                               ▼
┌──────────────────────────────────────────────────────────────────────┐
│  6. Normalization                                                   │
│     For each parsed job:                                            │
│       ├── Company normalizer (match/create companies table)        │
│       ├── Location normalizer (city → state → country)             │
│       ├── Skill normalizer (canonical skill names)                 │
│       ├── Salary normalizer (standardize amount + interval)        │
│       ├── Employment type normalizer (canonical types)             │
│       └── Description normalizer (clean HTML → markdown)          │
└──────────────────────────────┬───────────────────────────────────────┘
                               │
                               ▼
┌──────────────────────────────────────────────────────────────────────┐
│  7. Deduplication                                                   │
│     Check against existing jobs in database:                        │
│       ├── Exact: (source_id, external_id, user_id) → mark duplicate │
│       ├── URL: source_url already exists → mark duplicate           │
│       ├── Fuzzy: similar title + same company → mark possible dup   │
│       └── Cross-source: same company + same title across sources    │
│                                                                     │
│     Non-duplicate jobs proceed. Duplicates are marked (not deleted).│
└──────────────────────────────┬───────────────────────────────────────┘
                               │
                               ▼
┌──────────────────────────────────────────────────────────────────────┐
│  8. Quality Scoring                                                 │
│     For each new job:                                               │
│       ├── Completeness score (how many fields are populated)        │
│       ├── Freshness score (posted_at recency)                      │
│       ├── Confidence score (source reliability + parse quality)    │
│       └── Overall quality score (weighted combination)             │
└──────────────────────────────┬───────────────────────────────────────┘
                               │
                               ▼
┌──────────────────────────────────────────────────────────────────────┐
│  9. Enrichment                                                      │
│     For each new job:                                               │
│       ├── Company enrichment (description, industry, size)         │
│       ├── Tech classification (categorize tech_stack)              │
│       ├── Role classification (level: junior/mid/senior)           │
│       └── Location enrichment (timezone, region)                   │
└──────────────────────────────┬───────────────────────────────────────┘
                               │
                               ▼
┌──────────────────────────────────────────────────────────────────────┐
│  10. Storage                                                        │
│      Batch write new jobs to PostgreSQL:                            │
│        ├── INSERT into jobs table                                   │
│        ├── UPDATE existing jobs if re-collected                     │
│        ├── INSERT/UPDATE companies table                            │
│        └── Update collection_tracker (last_run, count, status)     │
└──────────────────────────────┬───────────────────────────────────────┘
                               │
                               ▼
┌──────────────────────────────────────────────────────────────────────┐
│  11. Event Publishing                                               │
│      For each new non-duplicate job:                                │
│        ├── Publish JobDiscovered event                              │
│        └── (Consumed by: Job Matching Service, Notification)        │
│                                                                     │
│      For each duplicate:                                            │
│        └── Publish JobDeduplicated event (for analytics)           │
└──────────────────────────────────────────────────────────────────────┘
                               │
                               ▼
┌──────────────────────────────────────────────────────────────────────┐
│  12. Run Completion                                                 │
│      └── Update metrics (Prometheus)                                │
│      └── Log run summary (source, count, errors, duration)         │
│      └── Update source health check                                │
└──────────────────────────────────────────────────────────────────────┘
```

### Collection Modes

| Mode | Description | When Used | Behavior |
|------|-------------|-----------|----------|
| `full` | Fetch all available job postings | First-time setup, source re-sync, disaster recovery | No `since` parameter. May fetch thousands of pages. |
| `incremental` | Fetch only new/updated postings since last run | Scheduled runs (every 1-4 hours) | Passes `since` or `updated_at` parameter if source supports it. |
| `backfill` | Fetch historical postings with date range | Gap filling after outage, new source setup | Uses date-range parameters, processed page by page. |

### Rate Limiting Strategy

```yaml
RateLimiting:
  algorithm: "token_bucket"
  
  per_source:
    greenhouse:
      tokens_per_minute: 60       # Greenhouse API limit
      max_burst: 10
      cooldown_seconds: 60        # backoff on 429
    
    lever:
      tokens_per_minute: 60       # Lever API limit
      max_burst: 10
      cooldown_seconds: 60
    
    remoteok:
      tokens_per_minute: 30       # Conservative for free API
      max_burst: 5
      cooldown_seconds: 120
    
    wellfound:
      tokens_per_minute: 10       # Aggressive for scraping
      max_burst: 3
      cooldown_seconds: 300       # Longer cooldown for scrape
    
    yc_jobs:
      tokens_per_minute: 15
      max_burst: 5
      cooldown_seconds: 120
    
    weworkremotely:
      tokens_per_minute: 10
      max_burst: 3
      cooldown_seconds: 300
```

### Retry Strategy

```yaml
RetryStrategy:
  default:
    max_retries: 3
    backoff: "exponential"
    initial_delay_seconds: 5
    max_delay_seconds: 300
    jitter: true
  
  per_status:
    429 (rate limit):
      max_retries: 3
      backoff: "fixed"
      delay_seconds: 60    # respect Retry-After header
      read_retry_after: true
    
    5xx (server error):
      max_retries: 3
      backoff: "exponential"
      initial_delay: 10
      max_delay: 120
    
    timeout:
      max_retries: 2
      backoff: "linear"
      delay_seconds: 15
      timeout_multiplier: 1.5    # increase timeout on each retry
    
    connection_error:
      max_retries: 2
      backoff: "exponential"
      initial_delay: 30
      max_delay: 300
```

### Scheduling

| Source | Collection Mode | Frequency | Best Time | Max Duration |
|--------|---------------|-----------|-----------|-------------|
| Greenhouse | Incremental | Every 2 hours | Off-peak | 15 min |
| Lever | Incremental | Every 2 hours | Off-peak | 15 min |
| RemoteOK | Incremental | Every 4 hours | Off-peak | 5 min |
| Wellfound | Incremental | Every 6 hours | Night (UTC) | 30 min |
| YC Jobs | Incremental | Every 6 hours | Night (UTC) | 15 min |
| WeWorkRemotely | Incremental | Every 6 hours | Night (UTC) | 15 min |
| All sources | Full | Weekly (Sunday) | Early morning | 2 hours |

---

## Section 5: Greenhouse Integration

### Source Overview

Greenhouse provides a public REST API for job board listings. Many companies use Greenhouse as their ATS and expose their open positions via a standardized JSON API.

**API Base:** `https://boards-api.greenhouse.io/v1/boards/{board_token}/jobs`  
**Documentation:** Greenhouse Job Board API (public, no auth required for read-only)

### Collection Strategy

```
Endpoint: GET /v1/boards/{board_token}/jobs
  Parameters:
    content=true         # Include full job description
    page=N               # Page number (1-based)
    per_page=100         # Max 100 per page

Response:
  {
    "jobs": [ { id, title, location, ... } ],
    "meta": { "page": 1, "per_page": 100, "total": 500, "count": 100 }
  }

Content endpoint: GET /v1/boards/{board_token}/jobs/{id}
  Parameters: (none)
  Response: Full job details with description, metadata, etc.

Strategy:
  - List endpoint: fetch all job IDs (paginated, 100 per page)
  - Content endpoint: fetch full details for each job (in parallel, N at a time)
  - Incremental: some boards support ?since_id=N for incremental collection
  - Fallback: re-fetch all and match by external_id + updated_at
```

### Board Token Discovery

Greenhouse doesn't have a central directory of company boards. The system maintains a list of known board tokens:

```yaml
CompanyBoardTokens:
  source: manual + community-maintained list
  storage: PostgreSQL (company_boards table or config file)
  refresh: periodic check for new companies
  initial_seed: ["acmecorp", "techstartup", ...]  # from known customers
```

### Field Mapping

| Greenhouse Field | Job Table Column | Extraction Method |
|-----------------|------------------|-------------------|
| `id` | `external_id` | Direct |
| `title` | `role_title` | Direct |
| `location.name` | `location`, `city` | Parse location string |
| `departments[].name` | `department` | Direct |
| `offices[].location` | `location` | Direct |
| `metadata[].value` | Various | Source-specific mapping |
| `content` | `description_raw` | Direct (HTML) |
| `absolute_url` | `source_url` | Direct |
| `internal_posted_at` | `posted_at` | Direct |
| `updated_at` | `updated_at` | Direct |
| `employment_type` (metadata) | `employment_type` | From metadata |
| `salary` (custom field) | `salary_min/max` | From metadata (rare) |

### Company Extraction

Greenhouse provides company info in the board metadata:

```
Endpoint: GET /v1/boards/{board_token}
Response includes: name, url, description, company_website, social_media_links
```

This is used to populate/update the `companies` table.

### Error Handling

| Error | Detection | Handling |
|-------|-----------|----------|
| Board not found | HTTP 404 | Remove board from active list, alert |
| Rate limited | HTTP 429 | Respect Retry-After, wait, retry |
| Server error | HTTP 500+ | Retry 3x with backoff, then skip run |
| Timeout | Request exceeds 30s | Retry with increased timeout, then skip |
| Malformed response | JSON parse error | Log raw response, skip page, alert |
| Empty board | 0 jobs returned | No action, log success |
| Board token invalid | Repeated 404s | Remove from active list, flag for admin |

### Greenhouse-Specific Normalization

| Normalization | Logic |
|--------------|-------|
| Location string | "San Francisco, CA" → city: "San Francisco", state: "CA" |
| Department | "Engineering" → department: "Engineering" |
| Employment type | "full-time" metadata → employment_type: "full_time" |
| Salary (if present) | Custom metadata field → salary_min, salary_max, salary_currency |

---

## Section 6: Lever Integration

### Source Overview

Lever provides a public REST API for their job board listings. Like Greenhouse, many companies use Lever as their ATS.

**API Base:** `https://api.lever.co/v0/postings/{company}` (legacy) or Lever's newer job board API  
**Alternative:** Many Lever customers have a public job board at `https://jobs.lever.co/{company}`

### Collection Strategy

```
Lever API endpoint: GET https://api.lever.co/v0/postings/{company}?mode=json
  No pagination — returns all open postings in one response

Response: Array of posting objects:
  [{
    "id": "abc-123",
    "text": "Senior Software Engineer",    # title
    "description": "...",                   # HTML description
    "descriptionText": "...",               # plain text description
    "lists": [{ "text": "Requirements", "content": "..." }],
    "categories": {
      "location": "San Francisco, CA",
      "commitment": "Full-Time",
      "team": "Engineering",
      "department": "Engineering"
    },
    "workplaceType": "remote",
    "hostedUrl": "https://jobs.lever.co/company/abc-123",
    "createdAt": 1700000000000,
    "updatedAt": 1700000000000
  }]

Strategy:
  - Single API call per company (no pagination needed)
  - Incremental: re-fetch all and diff by updatedAt
  - Parallelism: fetch multiple companies concurrently (rate limited)
```

### Company Discovery

Lever doesn't have a directory API. Companies must be registered:

```
Sources for company list:
  - Manual registration (user adds their target companies)
  - Community-maintained list of Lever-using companies
  - Future: discover from Job posts mentioning "Powered by Lever"
  - Storage: PostgreSQL (companies table with lever_company_slug field)
```

### Field Mapping

| Lever Field | Job Table Column | Extraction Method |
|------------|------------------|-------------------|
| `id` | `external_id` | Direct |
| `text` | `role_title` | Direct |
| `categories.location` | `location`, `city`, `state` | Parse location string |
| `categories.commitment` | `employment_type` | Map: "Full-Time" → "full_time" |
| `categories.team` | `team` | Direct |
| `categories.department` | `department` | Direct |
| `description` | `description_raw` | Direct (HTML) |
| `descriptionText` | `description_md` | Direct (plain text, convert to md) |
| `lists` | `requirements`, `responsibilities` | Parse structured lists |
| `hostedUrl` | `source_url` | Direct |
| `workplaceType` | `location_type` | "remote" → "remote", "onsite" → "onsite" |
| `createdAt` | `posted_at` | Unix ms → timestamptz |
| `updatedAt` | (not stored) | Used for dedup/update detection |

### Structured List Parsing

Lever's `lists` field provides structured sections:

```yaml
lists: [
  { "text": "Requirements", "content": "<ul><li>5+ years Python</li>..." },
  { "text": "Responsibilities", "content": "<ul><li>Build APIs</li>..." },
  { "text": "Benefits", "content": "<ul><li>Health insurance</li>..." },
  { "text": "Nice-to-Haves", "content": "<ul><li>Kubernetes experience</li>..." }
]

Mapping:
  "Requirements" → requirements[]
  "Responsibilities" → responsibilities[]
  "Benefits" → benefits[]
  "Nice-to-Haves" → preferred_qualifications[]
  "What You'll Do" → responsibilities[]
  "About You" → requirements[]
  Unknown → description only (don't split)
```

### Error Handling

| Error | Detection | Handling |
|-------|-----------|----------|
| Company not found | HTTP 404 | Remove from active list, alert |
| Rate limited | HTTP 429 | Respect Retry-After, wait, retry |
| Server error | HTTP 500+ | Retry 3x with backoff, then skip |
| Empty response | 0 postings returned | Log success, no action needed |
| Malformed lists | lists field missing or unexpected structure | Skip list parsing, use descriptionText only |
| API version change | Response structure differs from expected | Log raw response, flag for maintainer |

### Lever-Specific Normalization

| Normalization | Logic |
|--------------|-------|
| Commitment mapping | "Full-Time" → "full_time", "Part-Time" → "part_time", "Contract" → "contract", "Internship" → "internship" |
| Workplace type | "remote" → location_type: "remote", "onsite" → "onsite", "hybrid" → "hybrid" |
| Location string | Same as Greenhouse: parse "City, State" |
| Description HTML → MD | Use html2text or similar for consistent cleaning |

---

## Section 7: Remote Job Sources

### RemoteOK

**Source Type:** API (JSON)  
**Base URL:** `https://remoteok.com/api`  
**Auth:** None (free, public API)  

**Collection Strategy:**

```
Endpoint: GET https://remoteok.com/api
  Parameters: (none — returns all current listings)
  Response: Array of job objects (200-500 jobs)

Endpoint: GET https://remoteok.com/api?tag=python
  Parameters: tag filter (optional, for targeted collection)

Key fields:
  - id (external_id)
  - company (company name string)
  - position (role_title)
  - location (mostly "Remote" or "🌍")
  - tags (tech_stack — array of skill strings)
  - date (posted_at — ISO date string)
  - url (source_url)
  - description (HTML)

Strategy:
  - Single API call, no pagination
  - Incremental: re-fetch all, match by external_id, detect expiry by absence
  - Run every 4 hours
```

**Challenges:**
- No incremental API (always returns all jobs)
- Company data is name-only (no company detail)
- Description can be malformed HTML
- Tags are self-reported by the poster (may be inaccurate)

### WeWorkRemotely

**Source Type:** HTML Scrape  
**Base URL:** `https://weworkremotely.com`  
**Auth:** None  

**Collection Strategy:**

```
Scrape target: GET https://weworkremotely.com/remote-jobs
  (Also: /remote-jobs?category=dev, /remote-jobs?category=design)

Navigation:
  - Main page lists featured + recent jobs
  - Category pages for filtering
  - Individual job page for details

Parsing (BeautifulSoup):
  - Job listing selector: li.job-listing
  - Title: span.title a
  - Company: span.company
  - Category/type: span.company strong (before company name)
  - Job URL: a.href (relative)
  - Posted date: time@datetime or relative text ("3 days ago")
  - Description: div.listing-container (on job detail page)
  - Apply link: a.apply

Strategy:
  - Scrape category listing pages for job URLs
  - Fetch each job detail page (rate limited, parallel N at a time)
  - Incremental: re-scrape listing pages, check external_id by URL
  - Run every 6 hours
```

**Challenges:**
- No API — requires HTML scraping (brittle to layout changes)
- No structured location (all jobs are remote, but may specify timezone: "US Time Zones")
- Job descriptions vary wildly in format
- No salary information
- Company data is name-only

### YC Jobs

**Source Type:** HTML Scrape  
**Base URL:** `https://www.ycombinator.com/jobs`  
**Auth:** None  

**Collection Strategy:**

```
Scrape target: GET https://www.ycombinator.com/jobs?page=N
  Pagination: ?page parameter
  Response: HTML listing cards for Y Combinator startup jobs

Parsing:
  - Job card: div.job-card (or current selector)
  - Company name: a.company-link
  - Role title: div.job-title
  - Location: div.location
  - Tags: span.job-tag (tech stack, role type)
  - Posted date: relative text ("Posted X days ago")
  - Job URL: a.href (to detail page or company jobs page)

Detail page scraping (if available):
  - Full description
  - Requirements
  - Apply link

Strategy:
  - Scrape listing pages (page 1 through N)
  - Extract basic info from listing card
  - Fetch detail page if available
  - Company info: separate YC company directory (optional)
  - Run every 6 hours
```

**Challenges:**
- YC Jobs may change layout frequently
- Descriptions are on company sites, not standardized
- Some listings link to external company career pages (not parseable)
- No salary information
- Companies are YC startups (fast-changing job status)

### Wellfound (AngelList)

**Source Type:** HTML Scrape  
**Base URL:** `https://wellfound.com/jobs`  
**Auth:** Optional (for advanced filters)  

**Collection Strategy:**

```
Scrape target: GET https://wellfound.com/jobs
  (Public page, no auth required for basic listings)

Query parameters:
  - page=N
  - role_type[]=engineering,design,product
  - remote=yes
  - location[]=San+Francisco

Parsing (BeautifulSoup + JSON data in page):
  - Wellfound embeds job data in JSON within the page HTML
  - Parse the JSON blob for structured data (preferred)
  - Fall back to HTML parsing if JSON structure changes

Key fields (from JSON payload):
  - id (external_id)
  - title (role_title)
  - company_name (company name)
  - locations[] (location strings)
  - remote (boolean)
  - salary_min, salary_max (salary information)
  - salary_currency, salary_interval
  - equity (boolean)
  - description (HTML or markdown)
  - url (source_url)
  - posted_at (timestamp)
  - tags[] (tech_stack)
  - role_type (employment_type)
  - company (company object: id, name, logo, description, size, stage)

Strategy:
  - Fetch listing pages (paginated)
  - Extract JSON data blob from page HTML
  - Parse structured job data
  - Company data is rich (logo, description, size, stage)
  - Run every 6 hours
```

**Challenges:**
- Wellfound may block scrapers (User-Agent rotation, rate limiting)
- JSON data structure can change without notice
- Some jobs link externally (redirect to company site)
- Equity information is sparse and not standardized
- Company stage (seed, series A) is useful metadata but not always present

---

## Section 8: Normalized Job Model

### Logical Model

The Normalized Job is the canonical output of the discovery pipeline. It feeds all downstream consumers: matching, tailoring, ATS evaluation, search, analytics.

```yaml
NormalizedJob:
  # Identity
  id: UUID
  source_id: UUID                          # FK to job_sources
  external_id: "abc-123-greenhouse"        # Source's job ID (unique within source)
  source_url: "https://boards.greenhouse.io/acme/jobs/123"
  
  # Company
  company:
    id: UUID | null                        # FK to companies (after normalization)
    name: "Acme Corp"                      # Canonical name
    original_name: "Acme Corporation Inc." # As written on source
    website: "https://acme.com"
    logo_url: "https://logo.clearbit.com/acme.com"
    industry: "Software"
    size_range: "501-1000"
    founded_year: 2015
  
  # Role
  role_title: "Senior Software Engineer"
  role_level: "senior"                     # junior | mid | senior | staff | principal | director | vp
  department: "Engineering"
  team: "Platform"
  
  # Location
  location:
    raw: "San Francisco, CA (Remote)"
    location_type: "remote"                # remote | onsite | hybrid
    city: "San Francisco"
    state: "CA"
    country: "USA"
    timezone: "America/Los_Angeles"        # from enrichment
  
  # Compensation
  salary:
    min: 150000
    max: 200000
    currency: "USD"
    interval: "yearly"                     # yearly | hourly | monthly
    equity: true
    equity_details: "0.1% - 0.5%"
  
  # Employment
  employment_type: "full_time"             # full_time | part_time | contract | freelance | internship
  
  # Description
  description:
    raw: "<div>...</div>"                  # Original HTML/XML from source
    markdown: "# Role...\n\n## Requirements..."  # Cleaned markdown
    text: "We are looking for..."          # Plain text (no formatting)
  
  # Structured fields (extracted from description)
  requirements:
    - "5+ years of experience in software development"
    - "Strong proficiency in Python"
    - "Experience with distributed systems"
  
  responsibilities:
    - "Design and implement microservices"
    - "Mentor junior engineers"
    - "Participate in on-call rotation"
  
  tech_stack:
    - name: "Python"
      category: "language"
      source: "requirements"
    - name: "FastAPI"
      category: "backend_framework"
    - name: "PostgreSQL"
      category: "database"
    - name: "Docker"
      category: "devops"
    - name: "AWS"
      category: "cloud"
    - name: "Kubernetes"
      category: "devops"
      source: "preferred"
  
  benefits:
    - "Health, dental, and vision insurance"
    - "Unlimited PTO"
    - "401(k) matching"
    - "Remote-first culture"
  
  preferred_qualifications:
    - "Experience with Kubernetes"
    - "Published open source projects"
  
  # Timing
  posted_at: "2026-06-08T12:00:00Z"        # When the job was posted on source
  expires_at: "2026-07-08T12:00:00Z"       # When the job expires (if available)
  scraped_at: "2026-06-09T01:00:00Z"       # When we collected it
  
  # Status
  status: "active"                          # active | expired | filled | unknown
  is_duplicate: false
  duplicate_of: UUID | null
  
  # Quality
  quality:
    overall: 0.85                           # 0.0 - 1.0
    completeness: 0.90                      # how many fields are populated
    freshness: 0.95                         # how recent the posting is
    confidence: 0.88                        # source reliability + parse quality
    match_priority: 75                      # computed priority score (0-100)
  
  # Enrichment
  enrichment:
    company_confirmed: true
    tech_stack_classified: true
    role_classified: true
    location_geocoded: false
  
  # Audit
  created_at: "2026-06-09T01:00:00Z"
  updated_at: "2026-06-09T01:00:00Z"
```

### Database Mapping

The NormalizedJob maps to the existing `jobs` table in PostgreSQL (defined in `schema_v2.md` Section 5.3). Key mapping:

| NormalizedJob Field | jobs Table Column | Type |
|--------------------|-------------------|------|
| source_id | source_id | UUID FK |
| external_id | external_id | VARCHAR(500) |
| source_url | source_url | TEXT |
| company.id | company_id | UUID FK |
| role_title | role_title | VARCHAR(255) |
| role_level | role_level | VARCHAR(100) |
| department | department | VARCHAR(255) |
| team | team | VARCHAR(255) |
| location.raw | location | VARCHAR(255) |
| location.location_type | location_type | VARCHAR(50) |
| location.city | city | VARCHAR(255) |
| location.state | state | VARCHAR(255) |
| location.country | country | VARCHAR(100) |
| salary.min | salary_min | INTEGER |
| salary.max | salary_max | INTEGER |
| salary.currency | salary_currency | VARCHAR(10) |
| salary.interval | salary_interval | VARCHAR(50) |
| salary.equity | equity_offered | BOOLEAN |
| employment_type | employment_type | VARCHAR(50) |
| description.raw | description_raw | TEXT |
| description.markdown | description_md | TEXT |
| requirements[] | requirements | TEXT[] |
| responsibilities[] | responsibilities | TEXT[] |
| tech_stack[].name | tech_stack | TEXT[] (flattened) |
| benefits[] | benefits | TEXT[] |
| preferred_qualifications[] | preferred_qualifications | TEXT[] |
| posted_at | posted_at | TIMESTAMPTZ |
| expires_at | expires_at | TIMESTAMPTZ |
| scraped_at | scraped_at | TIMESTAMPTZ |
| status | status | VARCHAR(50) |
| is_duplicate | is_duplicate | BOOLEAN |
| duplicate_of | duplicate_of | UUID |
| match_priority | match_priority | INTEGER |
| quality.overall | (not stored) | Computed at query time |

---

## Section 9: Job Parsing Engine

### Architecture

```
Raw response (JSON / HTML / XML)
       │
       ▼
┌──────────────────────────────────────────────┐
│ 1. Format Detection                           │
│    JSON → JSON Parser                         │
│    HTML → HTML Parser                         │
│    XML  → RSS/XML Parser                      │
└──────────────┬───────────────────────────────┘
               │
               ▼
┌──────────────────────────────────────────────┐
│ 2. Source-Specific Parse                      │
│    Extract fields from source's structure    │
│    Produce source-agnostic ParsedJob dict    │
└──────────────┬───────────────────────────────┘
               │
               ▼
┌──────────────────────────────────────────────┐
│ 3. Description Processing                    │
│    HTML → Markdown (html2text)               │
│    Strip scripts, styles, tracking pixels    │
│    Normalize whitespace                      │
│    Extract plain text version                │
└──────────────┬───────────────────────────────┘
               │
               ▼
┌──────────────────────────────────────────────┐
│ 4. Structured Field Extraction                │
│                                               │
│    ┌──────────────────────────┐              │
│    │ Skill Extractor         │               │
│    │ - From tech_stack field  │              │
│    │ - From description text  │              │
│    │ - From requirements     │               │
│    │ - From tags/labels       │              │
│    └──────────────────────────┘              │
│                                               │
│    ┌──────────────────────────┐              │
│    │ Salary Extractor        │               │
│    │ - From dedicated field  │              │
│    │ - From description text │               │
│    │   (regex: $XXX,XXX/yr)  │              │
│    │ - From benefits section │               │
│    └──────────────────────────┘              │
│                                               │
│    ┌──────────────────────────┐              │
│    │ Location Extractor      │               │
│    │ - From dedicated field  │              │
│    │ - From description text │               │
│    │ - Parse "City, ST"      │               │
│    │ - Detect remote/hybrid  │               │
│    └──────────────────────────┘              │
│                                               │
│    ┌──────────────────────────┐              │
│    │ Requirement Extractor   │               │
│    │ - From requirements list│               │
│    │ - From description      │               │
│    │   (sections, bullets)   │               │
│    │ - AI-assisted (fallback)│               │
│    └──────────────────────────┘              │
│                                               │
│    ┌──────────────────────────┐              │
│    │ Tech Stack Classifier   │               │
│    │ - Categorize each tech  │               │
│    │   (language, framework, │               │
│    │    database, cloud, etc)│               │
│    └──────────────────────────┘              │
└──────────────┬───────────────────────────────┘
               │
               ▼
┌──────────────────────────────────────────────┐
│ 5. ParsedJob Output                          │
│    Source-agnostic, partially extracted      │
│    Ready for normalization pipeline          │
└──────────────────────────────────────────────┘
```

### Field Extractor Design

```python
class FieldExtractor:
    """
    Extracts structured fields from a ParsedJob.
    
    Uses multiple strategies in priority order:
      1. Direct field mapping (from source API response)
      2. Regex extraction (from description text)
      3. Section-based extraction (from structured sections)
      4. AI-assisted extraction (Ollama — fallback)
    """

    async def extract_skills(self, job: ParsedJob) -> list[Skill]: ...
    async def extract_salary(self, job: ParsedJob) -> Salary | None: ...
    async def extract_location(self, job: ParsedJob) -> Location: ...
    async def extract_requirements(self, job: ParsedJob) -> list[str]: ...
    async def extract_tech_stack(self, job: ParsedJob) -> list[Tech]: ...
    async def extract_role_level(self, job: ParsedJob) -> str | None: ...
```

### Skill Extraction Strategy

```
Priority 1: From dedicated field
  If source provides tech_stack / tags / skills array → use directly
  Examples: RemoteOK (tags field), Wellfound (tags field)

Priority 2: From requirements list
  Parse each requirement item for skill mentions
  "Strong proficiency in Python" → Python
  "Experience with React and TypeScript" → React, TypeScript

Priority 3: From description text (regex + keyword matching)
  Match known skill keywords in description body
  Match bullet points and paragraph text
  Use synonym expansion ("JS" → "JavaScript")

Priority 4: From job title
  "Senior Python Engineer" → Python
  "React Developer" → React

Priority 5: AI-assisted (Ollama)
  Send description to LLM for full skill extraction
  Used when rule-based extraction confidence < 0.7
```

### Salary Extraction Strategy

```
Priority 1: From dedicated field
  Source provides salary_min, salary_max directly
  Examples: Wellfound, some Greenhouse/Lever custom metadata

Priority 2: From description text (regex)
  Patterns:
    $150,000 - $200,000 (with interval)
    $150k - $200k
    150K - 200K USD
    $100 - $150/hr
    70,000 - 90,000 GBP/year
    100k - 150k + equity
    €80.000 - €100.000

Priority 3: From benefits section
  "Competitive salary: $150k - $200k"
  "Salary range: $130,000 to $180,000"

Priority 4: AI-assisted (Ollama)
  For jobs with no explicit salary data
  Infer from role, seniority, location, company size
  Output: estimated range with confidence score
```

### Location Extraction Strategy

```
Priority 1: From dedicated field
  Source provides location, city, state, country
  Examples: Greenhouse (location.name), Lever (categories.location)

Priority 2: Parse location string
  "San Francisco, CA" → city: "San Francisco", state: "CA"
  "San Francisco, CA (Remote)" → city + remote
  "Remote - US" → location_type: "remote", country: "US"
  "Remote (EST timezone)" → location_type: "remote", timezone hint
  "London, UK" → city: "London", country: "UK"
  "New York, NY" → city: "New York", state: "NY"

Priority 3: Detect location type
  Keywords in title or description:
    "Remote", "Remote-first", "Work from home" → remote
    "Hybrid", "Flexible" → hybrid
    "On-site", "In-office" → onsite
  If none detected → default to onsite

Priority 4: AI-assisted (Ollama)
  Complex location strings that regex can't parse
  Extract from description: "Our office is in downtown Austin"
```

---

## Section 10: Job Normalization Engine

### Company Normalization

**Pipeline:**

```
Company name from source
       │
       ├── 1. Normalize: lowercase, strip punctuation, strip legal suffixes
       │     "Acme Corporation, Inc." → "acme corporation"
       │     "Google LLC" → "google"
       │
       ├── 2. Fuzzy match against companies table
       │     Levenshtein distance <= 2 for strings > 5 chars
       │     Trigram similarity (pg_trgm) >= 0.8
       │
       ├── 3. If match found → link to company_id
       │     Update company metadata if source provides richer data
       │
       ├── 4. If no match → create new company record
       │     normalized_name: normalized version
       │     is_confirmed: false (needs verification)
       │
       └── 5. Enrich company metadata (if available from source):
             website, logo_url, description, industry, size_range
```

**Known Mappings (curated list):**

| Source Name | Canonical Name | Notes |
|------------|---------------|-------|
| Google, Google Inc, Google LLC | Google | Always map |
| Amazon, Amazon.com, Amazon Web Services | Amazon (separate: AWS) | AWS as separate tech |
| Meta, Facebook | Meta | |
| Microsoft Corporation, Microsoft | Microsoft | |
| Apple Inc., Apple | Apple | |
| Netflix, Netflix Inc. | Netflix | |

### Location Normalization

**Pipeline:**

```
Location string from source
       │
       ├── 1. Parse structured fields (city, state, country)
       │     "San Francisco, CA, USA" → city, state, country
       │     "Remote - US" → location_type: remote, country: US
       │
       ├── 2. Normalize state names
       │     "CA" → "CA" (2-letter kept)
       │     "California" → "CA"
       │     "california" → "CA"
       │
       ├── 3. Normalize country names
       │     "US", "USA", "United States", "United States of America" → "USA"
       │     "UK", "United Kingdom" → "GBR"
       │     "Remote-India" → country: "IND", location_type: "remote"
       │
       ├── 4. Detect location type (if not explicit)
       │     Keywords in string trigger location_type detection
       │
       └── 5. Enrich (optional):
             timezone from city/state/country
             region (US West Coast, US East Coast, Europe, APAC)
```

### Skill Normalization

Reuses the same `SkillNormalizer` from the Resume Import & Normalization Engine (Section 10 of that document). The same canonical skill database, alias mapping, and fuzzy matching logic applies.

**Key additions for job skills:**

```
Job-specific skill context:
  - Skill extraction from requirements (required vs preferred)
  - Skill extraction from description (mentioned vs emphasized)
  - Skill categorization: some technologies are tools, not skills
    (Jira is a tool, not a skill; Git is a tool)
```

### Salary Normalization

**Pipeline:**

```
Raw salary data
       │
       ├── 1. Normalize amount
       │     "$150,000" → 150000
       │     "€100.000" → 100000 (EUR)
       │     "£80,000" → 80000 (GBP)
       │
       ├── 2. Normalize interval
       │     "per year", "/year", "/yr", "annual" → yearly
       │     "per hour", "/hour", "/hr" → hourly
       │     "per month", "/month", "/mo" → monthly
       │     If not specified → yearly (default for salary roles)
       │
       ├── 3. Handle ranges
       │     "$150,000 - $200,000" → min: 150000, max: 200000
       │     "Up to $180,000" → min: null, max: 180000
       │     "From $150,000" → min: 150000, max: null
       │     "Competitive" → both null
       │
       ├── 4. Handle multiple currencies
       │     Store as provided, do not convert
       │     Conversion happens at presentation layer (service layer)
       │
       └── 5. AI-assisted (fallback)
             For descriptions with implicit salary signals
             "six-figure salary" → estimated range (low confidence)
             "top-of-market compensation" → no extraction
```

### Employment Type Normalization

| Source Value | Canonical Value |
|-------------|-----------------|
| Full-Time, Full Time, Fulltime, Full time | full_time |
| Part-Time, Part Time, Parttime, Part time | part_time |
| Contract, Contractor, Contract-to-hire | contract |
| Freelance, Freelancer, Independent | freelance |
| Internship, Intern, Co-op | internship |
| Temporary, Temp | contract |
| Volunteer | other |

### Description Normalization

**Pipeline:**

```
Raw description HTML/XML
       │
       ├── 1. Strip non-content elements
       │     Remove: <script>, <style>, <iframe>, tracking pixels
       │     Remove: empty elements, hidden elements
       │
       ├── 2. Convert HTML to Markdown
       │     html2text or similar
       │     Preserve: headings, lists, bold, italic
       │     Convert: <ul>/<ol> → - / 1., <h1-3> → #/##/###
       │
       ├── 3. Normalize whitespace
       │     Collapse multiple newlines → double newline
       │     Remove trailing/leading whitespace per line
       │
       ├── 4. Extract sections (if structured)
       │     Detect: "Requirements", "Responsibilities", "About Us", "Benefits"
       │     Split into sections for structured storage
       │
       └── 5. Store both versions
             description_raw: original HTML
             description_md: cleaned markdown
```

---

## Section 11: Deduplication Engine

### Deduplication Strategies

The engine applies multiple strategies in sequence. A job is marked as duplicate if ANY strategy matches.

**Strategy 1: Exact ID Dedup (highest confidence)**

```
Match criteria:
  - same source_id
  - same external_id

Confidence: 1.0 (definitive)
Action: Mark is_duplicate=true, duplicate_of=existing_job.id

Example:
  Greenhouse job id=123456 collected today
  Greenhouse job id=123456 collected yesterday
  → Exact duplicate, skip insert
```

**Strategy 2: URL Dedup (high confidence)**

```
Match criteria:
  - same source_url (normalized: strip trailing /, ?params)
  - same source_id

Confidence: 0.95
Action: Mark is_duplicate=true, duplicate_of=existing_job.id

Example:
  Lever job url=https://jobs.lever.co/acme/abc-123
  Lever job url=https://jobs.lever.co/acme/abc-123?utm_source=board
  → URL normalized, matched
```

**Strategy 3: Title + Company Exact Dedup (medium-high confidence)**

```
Match criteria:
  - same normalized company name (from companies table)
  - same normalized role_title (lowercase, strip whitespace)
  - approximate posted_at (within 30 days)
  - different sources OR same source

Confidence: 0.85
Action:
  - If same source → definitive duplicate
  - If different sources → probable duplicate, mark is_duplicate=true
  - Keep the earlier-posted job as primary

Example:
  Greenhouse: "Senior Software Engineer" at Acme Corp (posted Jun 1)
  Lever: "Senior Software Engineer" at Acme Corp (posted Jun 2)
  → Same role, same company, cross-source duplicate
```

**Strategy 4: Title + Company Fuzzy Dedup (medium confidence)**

```
Match criteria:
  - Same normalized company
  - Role title similarity (trigram similarity) >= 0.85
  - Same employment type
  - Approximate location similarity
  - Posted within 14 days

Confidence: 0.75
Action: Mark is_duplicate=true, but flag for review
  - If flagged as false positive → human can unmark
  - Learning: store correction for future automation

Example:
  "Sr. Software Engineer" vs "Senior Software Engineer" same company
  "Software Engineer - Backend" vs "Backend Software Engineer"
  → Fuzzy match (title similarity 0.88)
```

**Strategy 5: AI Semantic Dedup (future, low-medium confidence)**

```
Match criteria:
  - Same company
  - Semantic similarity of role_title + description >= 0.9
  - Uses Ollama embeddings on title + summary

Confidence: 0.70
Action: Flag as probable duplicate for human review

Example:
  "Platform Engineer" vs "Infrastructure Engineer" same company
  → Different titles, but description is nearly identical
  → AI detects posting was re-titled and re-posted
```

### Deduplication Engine

```python
class DeduplicationEngine:
    """
    Orchestrates all deduplication strategies.
    
    Flow:
      1. Run strategies in priority order (highest confidence first)
      2. If any strategy matches → stop, mark duplicate
      3. If no strategy matches → new job, proceed
      4. Cross-source dedup runs only after company normalization
    """

    async def check(
        self, job: NormalizedJob
    ) -> DedupResult: ...


class DedupResult:
    is_duplicate: bool
    confidence: float
    matching_job_id: UUID | None
    strategy: str           # exact_id | exact_url | exact_title_company | fuzzy_title_company | ai_semantic
    match_details: dict     # What matched (scores, fields)
```

### Cross-Source Dedup

Cross-source deduplication is harder because each source gives the job a different `external_id`. The engine relies on:

1. **Company normalization first** — if companies don't match, dedup can't proceed
2. **Title normalization** — standardize role titles before comparison
3. **Location comparison** — same city/state across sources
4. **Description similarity** — to catch the same JD posted on multiple boards

```yaml
CrossSourceDedup:
  enabled: true
  run_after: company_normalization
  
  strategy_weights:
    exact_title_company: 0.85
    fuzzy_title_company: 0.75
    ai_semantic: 0.70
  
  threshold:
    mark_duplicate: 0.80        # Auto-mark if confidence >= 0.80
    flag_for_review: 0.60       # Flag if 0.60 <= confidence < 0.80
    ignore: 0.60                # Don't mark below 0.60
```

### Handling Reposted Jobs

A job that the same company posts again after some time (not a duplicate but a re-opening):

```yaml
RepostedJobDetection:
  criteria:
    - Same company
    - Same role_title (or very similar)
    - Different external_id
    - Previous job status = "expired" or "filled"
    - Time delta > 14 days
    
  action:
    - Previous job: mark as "superseded" (new status)
    - New job: create as new, link to previous via superseded_by/supersedes
    
  confidence: 0.80
```

### Dedup Cleanup (Post-Processing)

After all new jobs are processed in a batch:

```
1. For each source run, check for jobs that no longer appear:
   - Jobs in DB that were from this source but not in this collection
   - Wait for N consecutive absences before marking as expired
   - Threshold: 3 consecutive missed collections → status = "expired"
   
2. For expired jobs:
   - Set status = "expired"
   - Publish JobExpired event
   - Do not hard-delete (IR-16 from domain model)
```

---

## Section 12: Job Quality Scoring

### Scoring Dimensions

Each job is scored on four dimensions after collection and normalization:

**1. Completeness Score (0.0 - 1.0)**

Measures how many fields are populated:

```yaml
CompletenessFields:
  - role_title:              weight 0.15 (required)
  - company.name:            weight 0.15 (required)
  - location.raw:            weight 0.10
  - location.location_type:  weight 0.05
  - description.markdown:    weight 0.15 (required)
  - salary.min or max:       weight 0.10
  - employment_type:         weight 0.05
  - requirements[]:          weight 0.10
  - tech_stack[]:            weight 0.10
  - posted_at:               weight 0.05

Formula:
  completeness = sum(field_present * weight) / total_weight
  Required fields (role_title, company, description):
    If any missing → completeness *= 0.5 (penalty)
```

**2. Freshness Score (0.0 - 1.0)**

Measures how recently the job was posted:

```yaml
FreshnessFormula:
  age_days = (now - posted_at).days
  
  if age_days <= 7:
    freshness = 1.0
  elif age_days <= 14:
    freshness = 0.9
  elif age_days <= 30:
    freshness = 0.7
  elif age_days <= 60:
    freshness = 0.4
  else:
    freshness = 0.2
  
  # If posted_at is null → default to 0.5
```

**3. Confidence Score (0.0 - 1.0)**

Measures how reliable the source and parse quality are:

```yaml
ConfidenceFormula:
  source_reliability:
    api_sources (Greenhouse, Lever, RemoteOK): 0.95
    json_embedded (Wellfound): 0.85
    html_scrape (YC Jobs, WeWorkRemotely): 0.75
  
  parse_quality:
    all_fields_extracted: 1.0
    some_fields_extracted: 0.8
    most_fields_missing: 0.5
    parse_errors: 0.3
  
  formula:
    confidence = source_reliability * parse_quality
```

**4. Overall Score (0.0 - 1.0)**

Weighted combination used for sorting and prioritization:

```yaml
OverallFormula:
  weights:
    completeness: 0.35
    freshness: 0.30
    confidence: 0.20
    (reserved for future: relevance: 0.15)
  
  overall = (
    completeness * 0.35 +
    freshness * 0.30 +
    confidence * 0.20
  )
  
  # Boost for jobs with salary data
  if salary_present:
    overall += 0.05 (max 1.0)
  
  # Boost for jobs posted within last 3 days
  if age_days <= 3:
    overall = min(overall + 0.05, 1.0)
```

### Match Priority Computation

```yaml
MatchPriority:
  # Integer 0-100, used for sorting job listings
  
  formula:
    priority = round(overall_score * 100)
  
  # Adjustments:
    - Fresh jobs (posted < 3 days): priority += 5
    - Salary present: priority += 10
    - Remote jobs: priority += 3
    - From high-reliability source: priority += 2
    - Incomplete (completeness < 0.5): priority -= 20
    - Expired: priority = 0
```

---

## Section 13: Job Enrichment Engine

### Company Metadata Enrichment

```python
class CompanyEnricher:
    """
    Enriches company records with additional metadata.
    
    Sources:
      - From job source (some sources provide company description, industry)
      - Company website scraping (AI-assisted: extract description from homepage)
      - Crunchbase/Clearbit-like open data (future)
      - Manual curation
    """

    async def enrich(
        self, company: Company, source_info: dict | None = None
    ) -> Company: ...
```

**Enrichment fields:**

| Field | Source | Priority |
|-------|--------|----------|
| website | Job source, company website URL | High |
| description | Company homepage scraping (first 200 chars) | High |
| industry | AI classification from description | Medium |
| size_range | Crunchbase-like data, manual | Low |
| founded_year | Crunchbase-like data, manual | Low |
| logo_url | Clearbit Logo API (free, open), job source | Medium |
| linkedin_url | Search or manual | Low |

### Tech Stack Classification

```python
class TechClassifier:
    """
    Classifies extracted technologies into categories.
    
    Categories:
      - language: Python, JavaScript, Go, Rust
      - backend_framework: FastAPI, Django, Spring, Rails, Express
      - frontend_framework: React, Angular, Vue, Svelte
      - database: PostgreSQL, MongoDB, Redis, DynamoDB
      - cloud: AWS, GCP, Azure, DigitalOcean
      - devops: Docker, Kubernetes, Terraform, Jenkins, GitHub Actions
      - messaging: Kafka, RabbitMQ, SQS, Redis Streams
      - monitoring: Datadog, New Relic, Grafana, Prometheus
      - mobile: iOS, Android, React Native, Flutter, Swift
      - ai_ml: TensorFlow, PyTorch, HuggingFace, LangChain
      - tool: Git, Jira, Confluence, Figma, Notion
      - methodology: Agile, Scrum, TDD, CI/CD, Microservices
    """

    CATEGORIES: dict[str, list[str]] = {
        "language": ["python", "javascript", "typescript", "go", "rust", "java", ...],
        "backend_framework": ["fastapi", "django", "flask", "spring", "rails", ...],
        # ...
    }

    async def classify(self, technologies: list[str]) -> list[ClassifiedTech]: ...
```

### Role Level Classification

```python
class RoleClassifier:
    """
    Infers the role's seniority level from title and description.
    
    Levels:
      - junior: "Junior", "Associate", "Entry Level", "New Grad"
      - mid: "Software Engineer", "Developer", "Engineer II"
      - senior: "Senior", "Sr.", "Staff", "Lead"
      - staff: "Staff", "Principal", "Tech Lead"
      - director: "Director", "Head of", "VP"
      - executive: "VP", "SVP", "C-level", "Chief"
    
    Strategy:
      1. Title keyword matching (highest priority)
      2. Years of experience in requirements (if available)
      3. AI-assisted (Ollama) for ambiguous titles
    """

    async def classify(self, job: NormalizedJob) -> str | None: ...
```

### Location Enrichment

```python
class LocationEnricher:
    """
    Enriches location data with geographic information.
    
    Enrichments:
      - Timezone: from city/state/country
      - Region: "US West Coast", "US East Coast", "Europe", "APAC"
      - Country code: from country name
      - Remote metadata: is this location truly remote-compatible?
    
    Uses:
      - Built-in timezone database (pytz/zoneinfo)
      - City→Timezone mapping (static file)
      - No external API calls for V1
    """

    async def enrich(self, location: Location) -> EnrichedLocation: ...
```

---

## Section 14: Search Architecture

### Search Query Types

**1. Keyword Search (Full-Text Search)**

```yaml
Target: job.description_md (GIN-indexed with to_tsvector)
Also: job.role_title, job.company.name (via JOIN)
Engine: PostgreSQL Full-Text Search (to_tsvector / to_tsquery)

Query types:
  - Simple keywords: "Python backend engineer"
  - Phrase search: "Senior Staff Engineer" (with <-> operator)
  - Exclusion: "Python -Junior" (exclude junior roles)
  - Boolean: "Python AND (FastAPI OR Django)"

Ranking: ts_rank with normalization
```

**2. Skill Search**

```yaml
Target: job.tech_stack (TEXT[], GIN-indexed with @> operator)
Query: WHERE tech_stack @> ARRAY['Python', 'FastAPI']
       WHERE 'Python' = ANY(tech_stack)

Benefits:
  - Exact match on known skills
  - Fast GIN index lookup
  - No NLP needed for skill search

Combined: skill + keyword search
  WHERE tech_stack @> ARRAY['Python']
    AND to_tsvector('english', description_md) @@ to_tsquery('senior & engineer')
```

**3. Location Search**

```yaml
Target: job.location_type, job.city, job.state, job.country
Query:
  - Remote only: WHERE location_type = 'remote'
  - City: WHERE city = 'San Francisco'
  - State: WHERE state = 'CA'
  - Country: WHERE country = 'USA'
  - Combined: remote AND country = 'USA'

Hybrid search:
  - User says "Remote US" → location_type=remote AND country=USA
  - User says "San Francisco" → city=San Francisco (or onsite/hybrid)
```

**4. Company Search**

```yaml
Target: companies.name (GIN-indexed with to_tsvector)
Also: companies.normalized_name for exact matching
Query:
  - WHERE to_tsvector('english', companies.name) @@ to_tsquery('acme')
  - WHERE companies.normalized_name LIKE '%acme%'
```

**5. Combined Search**

```yaml
All search types can be combined into a single query:
  - Skills: tech_stack @> ARRAY['Python']
  - Location: location_type = 'remote' AND country = 'USA'
  - Keywords: to_tsvector('english', description_md) @@ to_tsquery('senior & engineer')
  - Company: company_id IN (SELECT id FROM companies WHERE name ILIKE '%acme%')
  - Employment: employment_type = 'full_time'
  - Freshness: posted_at >= NOW() - INTERVAL '14 days'
  - Salary: salary_max >= 150000
```

### Search Query Builder

```python
class SearchQueryBuilder:
    """
    Builds complex search queries from user input.
    
    Input: free-form text + structured filters
    Output: SQLAlchemy query with appropriate WHERE clauses + ordering
    
    Parses free-form text for:
      - Skills: detects skill names from query
      - Locations: detects location keywords ("remote", "San Francisco", "US")
      - Role levels: detects level keywords ("senior", "junior")
      - Companies: detects company name mentions
      - Salary: detects salary mentions ("150k", "$150,000")
      - Keywords: remaining text becomes FTS query
    """

    async def build(
        self,
        query_text: str,
        filters: SearchFilters | None = None,
        user_id: UUID | None = None,
    ) -> SearchQuery: ...


class SearchFilters:
    skills: list[str] | None
    location_type: str | None       # remote | onsite | hybrid
    city: str | None
    state: str | None
    country: str | None
    employment_type: str | None
    role_level: str | None
    salary_min: int | None
    salary_max: int | None
    posted_within_days: int | None
    company_ids: list[UUID] | None
    source_ids: list[UUID] | None
    exclude_company_ids: list[UUID] | None
```

### Index Strategy

| Index Type | Table | Columns | Purpose | Size (10M jobs) |
|-----------|-------|---------|---------|-----------------|
| GIN (tsvector) | jobs | to_tsvector('english', description_md) | Full-text keyword search | ~5GB |
| GIN (array) | jobs | tech_stack | Skill-based search | ~2GB |
| GIN (array) | jobs | requirements | Requirement search | ~3GB |
| B-tree | jobs | posted_at DESC | Freshness sorting | ~200MB |
| B-tree | jobs | (user_id, status) WHERE deleted_at IS NULL | User-specific queries | ~200MB |
| B-tree | jobs | company_id | Company filter | ~200MB |
| B-tree | jobs | location_type | Remote/onsite filter | ~50MB |
| B-tree | jobs | employment_type | Employment type filter | ~50MB |
| B-tree | jobs | salary_max | Salary filter | ~200MB |
| B-tree | jobs | role_title | Exact title search | ~300MB |
| B-tree | jobs | (source_id, external_id) | Dedup lookup | ~300MB |
| GIN (trgm) | companies | name | Fuzzy company search | ~100MB |
| B-tree | jobs | scraped_at | Expiry detection | ~200MB |

### Pagination Strategy

```yaml
Default pagination: cursor-based (keyset pagination)
  Cursor: (posted_at DESC, id) — unique sort key
  Benefits:
    - Stable under concurrent updates
    - O(1) per page (no OFFSET)
    - Works with distributed databases

Alternative: offset-based for simple queries
  Used when: simple filters, admin views, low concurrency
  Max offset: 10000 (prevent deep pagination abuse)

Page size: configurable (default 20, max 100)
```

### Future Semantic Search

```yaml
SemanticSearch:
  target: job.description_md (vector embeddings)
  engine: Qdrant (future integration)
  model: nomic-embed-text (Ollama)
  
  flow:
    1. Embed query text → vector
    2. Search Qdrant for similar job vectors
    3. Join with PostgreSQL for metadata
    4. Rank by semantic similarity + freshness
    
  hybrid_search (future):
    - Combine FTS score + semantic score
    - weight: FTS 0.4, semantic 0.6
    - Re-rank result set for relevance
```

---

## Section 15: Scheduling Architecture

### Scheduler Design

```python
class CollectionScheduler:
    """
    Manages collection schedules for all job sources.
    
    Responsibilities:
      - Periodic collection (cron-based)
      - Incremental collection (delta-based)
      - Backfill collection (historical gap filling)
      - Failure recovery (missed runs)
      - Source health monitoring
    """

    async def run_scheduled(self) -> None:
        """Main entry point. Checks all schedules and triggers collections."""
        ...

    async def run_source(
        self, source_name: str, mode: CollectionMode
    ) -> CollectionReport: ...

    async def run_all(self, mode: CollectionMode) -> list[CollectionReport]:
        """Run all sources in the specified mode."""
        ...
```

### Schedule Configuration

```yaml
Schedules:
  greenhouse:
    cron: "0 */2 * * *"              # Every 2 hours
    mode: incremental
    max_duration_minutes: 15
    retry_on_failure: true
    retry_delay_minutes: 30
  
  lever:
    cron: "0 */2 * * *"              # Every 2 hours
    mode: incremental
    max_duration_minutes: 15
    retry_on_failure: true
    retry_delay_minutes: 30
  
  remoteok:
    cron: "0 */4 * * *"              # Every 4 hours
    mode: full                        # No incremental API available
    max_duration_minutes: 5
    retry_on_failure: true
    retry_delay_minutes: 60
  
  wellfound:
    cron: "30 */6 * * *"             # Every 6 hours (at :30 past)
    mode: incremental
    max_duration_minutes: 30
    retry_on_failure: true
    retry_delay_minutes: 60
  
  yc_jobs:
    cron: "0 */6 * * *"              # Every 6 hours
    mode: incremental
    max_duration_minutes: 15
    retry_on_failure: true
    retry_delay_minutes: 60
  
  weworkremotely:
    cron: "30 */6 * * *"             # Every 6 hours
    mode: incremental
    max_duration_minutes: 15
    retry_on_failure: true
    retry_delay_minutes: 60

  # Weekly full sync (all sources)
  weekly_full_sync:
    cron: "0 3 * * 0"                 # Every Sunday at 3 AM
    mode: full
    max_duration_minutes: 120
    retry_on_failure: true
    retry_delay_minutes: 60
```

### Collection Mode Selection

```yaml
ModeSelection:
  # Normal operation (source has been running)
  if source.last_run_at and source.last_run_at > now - 24h:
    mode = incremental
  
  # First run or gap > 24 hours since last run
  elif source.last_run_at is None or source.last_run_at < now - 24h:
    mode = full
  
  # Backfill mode (for new sources or after extended outage)
  elif source.backfill_needed:
    mode = backfill
    backfill_since = source.backfill_start_date
  
  # Weekly full sync overrides for all sources
  if is_weekly_full_sync:
    mode = full
```

### Failure Recovery

```yaml
FailureRecovery:
  source_level:
    # Source failed during collection
    if max_retries_exhausted:
      - Mark source as degraded (not dead)
      - Log error with full diagnostics
      - Alert on-call if consecutive_failures >= 3
      - Retry on next scheduled run (not earlier)
    
    # Source has been failing for extended period
    if consecutive_failures >= 5:
      - Mark source as inactive (is_active = false)
      - Alert team
      - Require manual re-activation after fix
    
    # Source recovered after failures
    if consecutive_failures > 0 and current_run_successful:
      - Reset consecutive_failures = 0
      - Set is_active = true (if was deactivated)
      - Log recovery event
  
  job_level:
    # Individual job failed to parse
    - Log the failure with job identifier
    - Store raw response for manual re-processing
    - Continue collecting remaining jobs
    - Do NOT block the entire collection for one bad job
  
  gap_recovery:
    # Source was down for N hours
    - On next successful run, set mode = full (not incremental)
    - Re-collect all data to fill the gap
    - Dedup engine handles existing vs new jobs
```

### Scheduler Implementation Notes

| Aspect | Design |
|--------|--------|
| Cron engine | APScheduler (Python) or system cron calling a management command |
| Concurrency | One collection per source (no parallel collections for same source) |
| Overlap protection | Skip if previous run is still in progress |
| Timezone | UTC for all scheduling |
| Missed runs | If system was down, check missed schedules on startup and run |
| Idempotency | Re-collecting the same data produces the same result (dedup handles) |

---

## Section 16: AI Assisted Extraction

### Architecture

```
Jobs needing AI extraction
       │
       ├── Description-based extraction (no structured fields)
       ├── Low-confidence rule-based extraction (< 0.7)
       ├── Complex location parsing (regex failed)
       ├── Salary inference (no explicit salary data)
       └── Role level classification (ambiguous titles)
       │
       ▼
┌──────────────────────────────────────────────────────────────────────┐
│                      AI Extraction Pipeline                          │
│                                                                      │
│  ┌─────────────────────────────────────────────────────────────┐     │
│  │  1. Context Assembly                                        │     │
│  │     Build prompt context from job data:                     │     │
│  │     - role_title, company.name, description_md              │     │
│  │     - Already-extracted fields (for augmentation)           │     │
│  │     - Extraction task instruction                           │     │
│  └────────────────────────────┬────────────────────────────────┘     │
│                               │                                      │
│                               ▼                                      │
│  ┌─────────────────────────────────────────────────────────────┐     │
│  │  2. Model Selection (from AI Integration Layer)              │     │
│  │     Task: job_classification                                 │     │
│  │     Primary: Llama 3.1 8B (speed tier — fast, sufficient)    │     │
│  │     Fallback: Qwen 2.5 7B                                    │     │
│  │     Priority: speed (classification should be fast)          │     │
│  └────────────────────────────┬────────────────────────────────┘     │
│                               │                                      │
│                               ▼                                      │
│  ┌─────────────────────────────────────────────────────────────┐     │
│  │  3. Prompt Rendering (from AI Integration Layer)             │     │
│  │     Template: job_extraction_v1                              │     │
│  │     Variables: role_title, description, existing_fields      │     │
│  │     Format: structured JSON output                           │     │
│  └────────────────────────────┬────────────────────────────────┘     │
│                               │                                      │
│                               ▼                                      │
│  ┌─────────────────────────────────────────────────────────────┐     │
│  │  4. Execution                                               │     │
│  │     Ollama API call (or configured provider)                 │     │
│  │     Timeout: 30s                                            │     │
│  │     Max tokens: 1024                                        │     │
│  │     Temperature: 0.1 (low variability for extraction)        │     │
│  └────────────────────────────┬────────────────────────────────┘     │
│                               │                                      │
│                               ▼                                      │
│  ┌─────────────────────────────────────────────────────────────┐     │
│  │  5. Validation + Integration                                │     │
│  │     Parse JSON response                                     │     │
│  │     Validate against expected schema                        │     │
│  │     If confidence < 0.7 → flag for review                   │     │
│  │     Merge with rule-based results (higher confidence wins)   │     │
│  └────────────────────────────┬────────────────────────────────┘     │
│                               │                                      │
│                               ▼                                      │
│  ┌─────────────────────────────────────────────────────────────┐     │
│  │  6. Recording                                              │     │
│  │     Record in AgentRun + LLMResponse (via AI Domain)        │     │
│  │     Log: task, model, tokens, latency, confidence           │     │
│  │     Store: raw LLM response for audit                      │     │
│  └─────────────────────────────────────────────────────────────┘     │
└──────────────────────────────────────────────────────────────────────┘
```

### AI Tasks for Job Discovery

| Task | Model | When | Output | Confidence Threshold |
|------|-------|------|--------|---------------------|
| Skill extraction | Llama 3.1 8B | Rule-based confidence < 0.7 | Skills with categories | 0.80 |
| Salary extraction | Llama 3.1 8B | No salary field in response | Salary range + interval | 0.75 |
| Requirement extraction | Llama 3.1 8B | No structured requirements list | Requirements + responsibilities | 0.80 |
| Role classification | Llama 3.1 8B | All jobs (augmentation) | Role level + department | 0.85 |
| Industry classification | Qwen 2.5 7B | Company with no industry | Industry category | 0.75 |
| Location parsing | Llama 3.1 8B | Regex failed to parse | City, state, country, type | 0.85 |
| Job categorization | Llama 3.1 8B | New jobs (tagging) | Category tags (backend, frontend, devops, etc.) | 0.80 |
| Company extraction | Qwen 2.5 7B | Ambiguous company name | Canonical company name | 0.85 |
| Tech stack enrichment | Llama 3.1 8B | All jobs with description | Categorized tech stack | 0.80 |
| Description summarization | Llama 3.1 8B | Long descriptions | 2-3 sentence summary | 0.80 |

### Extraction Prompt Template Design

Each AI task has a dedicated prompt template stored in the PromptManager (from the AI Integration Layer):

```yaml
Template: job_skill_extraction_v1
Category: job_discovery
Variables: [role_title, company_name, description_md]
Output: { "skills": [{"name": "...", "category": "..."}], "confidence": 0.0 }
Estimated_input_tokens: 2000
Model: llama3.1:8b
Temperature: 0.1
```

### AI vs Rule-Based Strategy

```
For each extraction field:

1. Run rule-based extraction first (fast, no model needed)
2. Compute rule-based confidence
3. If confidence >= threshold → use rule-based result
4. If confidence < threshold → queue for AI extraction
5. AI runs asynchronously (batch processing)
6. If AI confidence >= threshold → update job record
7. If AI confidence < threshold → flag for human review

Benefits:
  - ~80% of jobs are handled by rules alone (fast, no GPU)
  - ~15% of jobs get AI augmentation
  - ~5% of jobs need human review
  - No job blocks on AI extraction
```

### Batch AI Processing

```yaml
BatchProcessing:
  trigger: "after each collection run"
  
  queue: "jobs_with_low_confidence"
  
  batch_size: 50                # AI calls per batch
  max_concurrent: 2             # Concurrent AI calls (Ollama queue)
  
  priority:
    - High: jobs with salary extraction confidence < 0.7
    - Medium: jobs with skill extraction confidence < 0.7
    - Low: jobs flagged for enrichment (tech stack, categorization)
  
  schedule: "continuous (process queue as jobs arrive)"
  rate_limit: "10 AI calls per minute"  # Don't overwhelm Ollama
```

---

## Section 17: Observability

### Collection Metrics (Prometheus)

| Metric | Type | Labels | Description |
|--------|------|--------|-------------|
| `job_collections_total` | Counter | source, status | Total collection runs |
| `job_collection_duration_seconds` | Histogram | source | Collection run duration |
| `job_collection_jobs_total` | Counter | source, result (new/dup/error) | Jobs collected per run |
| `job_collection_errors_total` | Counter | source, error_type | Collection errors |
| `job_collection_rate_limit_hits_total` | Counter | source | Rate limit hits |
| `job_collection_pages_total` | Counter | source | Pages fetched |
| `job_collection_consecutive_failures` | Gauge | source | Consecutive failed runs |
| `job_collection_last_success_timestamp` | Gauge | source | Last successful run |
| `job_collection_lag_seconds` | Gauge | source | Time since last successful run |

### Source Health Metrics

| Metric | Type | Labels | Description |
|--------|------|--------|-------------|
| `job_source_active` | Gauge | source | 1 = active, 0 = inactive |
| `job_source_healthy` | Gauge | source | 1 = healthy, 0 = degraded/unhealthy |
| `job_source_response_time_ms` | Histogram | source, endpoint | API response time |
| `job_source_http_status` | Counter | source, status_code | HTTP response codes |
| `job_source_parsing_success_rate` | Gauge | source | % of jobs successfully parsed |

### Job Freshness Metrics

| Metric | Type | Labels | Description |
|--------|------|--------|-------------|
| `job_total_active` | Gauge | source | Total active jobs in DB |
| `job_freshness_days` | Histogram | source | Age of jobs in days |
| `job_expired_total` | Counter | source | Jobs marked as expired |
| `job_duplicate_rate` | Gauge | source | % of collected jobs that were duplicates |
| `job_ai_extraction_rate` | Gauge | task | % of jobs needing AI extraction |

### Storage Metrics

| Metric | Type | Labels | Description |
|--------|------|--------|-------------|
| `job_storage_total` | Gauge | table | Total rows per table |
| `job_storage_size_bytes` | Gauge | table | Table size on disk |
| `job_index_size_bytes` | Gauge | index | Index size |
| `job_raw_storage_bytes` | Gauge | source | MinIO raw response storage |
| `job_queries_per_second` | Gauge | query_type | Search query throughput |

### Dashboards (Grafana)

| Dashboard | Purpose | Key Panels |
|-----------|---------|------------|
| Collection Overview | System health | Collection success rate, active sources, jobs collected/hour, error rate |
| Source Performance | Per-source detail | Response time, job count, error breakdown, rate limit hits |
| Job Inventory | Data quality | Active jobs by source, freshness distribution, completeness distribution |
| Dedup Analysis | Deduplication health | Duplicate rate, match strategy breakdown, false positive rate |
| AI Extraction | AI pipeline health | AI call volume, confidence distribution, model latency, token usage |
| Search Performance | Query performance | QPS, latency p50/p99, cache hit rate, top queries |

### Structured Logging

All collection events log structured JSON:

```json
{
  "event": "job_collection_run",
  "source": "greenhouse",
  "mode": "incremental",
  "duration_ms": 12400,
  "jobs_collected": {
    "new": 45,
    "duplicates": 120,
    "expired": 8,
    "errors": 1
  },
  "pages_fetched": 5,
  "rate_limited": false,
  "errors": ["Failed to parse job 123456: missing title"],
  "timestamp": "2026-06-09T02:00:00Z"
}
```

---

## Section 18: Scalability Review

### Assumptions

| Parameter | Value | Basis |
|-----------|-------|-------|
| Total jobs in DB | 10,000,000 | 3-year accumulation |
| Monthly new jobs | ~500,000 | ~16,000 per day across all sources |
| Monthly expired jobs | ~400,000 | Jobs expire after 30-60 days |
| Active jobs at any time | ~2,000,000 | Only active (not expired) |
| Search queries per day | 1,000,000 | 100K users × 10 searches/day |
| Peak search QPS | ~50 | 2× average |
| AI extraction requests/day | ~50,000 | ~10% of new jobs need AI |
| Raw response storage | ~50 GB/year | JSON/HTML responses archived |
| Job dedup checks per run | ~16,000/day | Each new job checked against existing |

### Storage Estimates

| Table | Row Count | Row Size | Total Size | Index Size | Total |
|-------|-----------|----------|------------|------------|-------|
| jobs | 10,000,000 | ~2 KB | 20 GB | 10 GB | 30 GB |
| companies | 1,000,000 | ~500 B | 500 MB | 200 MB | 700 MB |
| job_sources | 50 | ~200 B | 10 KB | — | 10 KB |
| saved_jobs | 2,000,000 | ~200 B | 400 MB | 200 MB | 600 MB |
| rejected_jobs | 500,000 | ~200 B | 100 MB | 100 MB | 200 MB |
| job_matches | 20,000,000 | ~500 B | 10 GB | 5 GB | 15 GB |
| **Total DB** | | | **~31 GB** | **~15.5 GB** | **~46.5 GB** |

### Partitioning Strategy

The `jobs` table is the largest and benefits from partitioning:

```yaml
Partitioning:
  table: jobs
  partition_key: scraped_at (monthly range)
  
  benefits:
    - Faster expiry scans (scan only current month)
    - Faster inserts (no contention on large table)
    - Efficient archival (detach old partitions)
    - Faster VACUUM (per-partition)
  
  partition_scheme:
    - jobs_2026_01: jobs scraped in January 2026
    - jobs_2026_02: jobs scraped in February 2026
    - ...
    - jobs_active: (future) materialized view or partial index for active jobs
  
  retention:
    - Keep last 24 months active
    - Archive partitions older than 24 months to read-only tablespace
    - Delete partitions older than 36 months (or archive to cold storage)
```

### Caching Strategy

| Cache | Key | Value | TTL | Size (est.) | Benefit |
|-------|-----|-------|-----|-------------|---------|
| Skill catalog | skill name → canonical | CanonicalSkill | 1 hour | 5 MB | Avoid DB lookup per new job |
| Company index | company name → ID | CompanyRef | 1 hour | 50 MB | Fast company matching |
| Location index | location string → parsed | ParsedLocation | 24 hours | 10 MB | Avoid re-parsing same location |
| Search results | query hash → job IDs | list[UUID] | 5 minutes | 100 MB | Cache popular searches |
| Source health | source → health status | HealthStatus | 30 seconds | 1 KB | Reduce health check load |
| Active job count | source → count | int | 5 minutes | 1 KB | Dashboard metrics |

### Performance Optimization

```yaml
InsertOptimization:
  # Batch inserts for new jobs
  batch_size: 500
  strategy: 
    - Collect all new jobs from a source run
    - Batch insert in single transaction
    - Use PostgreSQL COPY for large backfills
    
  write_concern:
    - Normal operation: commit every 500 jobs
    - Backfill: commit every 1000 jobs
  
  conflict_handling:
    - ON CONFLICT (source_id, external_id, user_id) DO UPDATE
    - Update description, tech_stack, salary if changed
    - Update expiration, status if changed

QueryOptimization:
  # Search queries use covered indexes where possible
  # Dashboard queries use materialized views (future)
  # Heavy analytics queries read from read replica (future)

IndexMaintenance:
  - REINDEX CONCURRENTLY during low-traffic periods
  - VACUUM jobs table daily (or more frequently with high churn)
  - ANALYZE jobs table after large collection runs
```

### Concurrency Model

```yaml
CollectionConcurrency:
  # Per-source: only one collection at a time
  # Across sources: parallel collections
  
  max_concurrent_collections: 3     # Total concurrent source runs
  max_concurrent_per_source: 1      # Don't run same source twice
  
  # For API-heavy sources (Greenhouse, Lever): fetch jobs in parallel
  # For scrape-heavy sources (Wellfound, YC Jobs): single-threaded
  
SearchConcurrency:
  # Search is read-heavy, many concurrent queries
  # PostgreSQL connection pool for search: 20 connections
  # Application connection pool for search: 10 connections
  
  max_concurrent_searches: 50       # Application-level limit
  search_timeout_ms: 5000           # Kill slow queries
```

### AI Extraction Throughput

| Model | Jobs per Day | GPU Required |
|-------|-------------|-------------|
| Llama 3.1 8B (Q4) | ~50,000 | Shared with other tasks |
| Qwen 2.5 7B (Q4) | ~50,000 | Shared with other tasks |

At 50K AI jobs per day and 10-30 second per extraction, the AI pipeline needs ~140-420 compute-minutes per day. A single GPU can handle this easily.

---

## Section 19: Open Source Tooling

### Tool Comparison

**Web Scraping & HTTP:**

| Tool | Role | License | Strengths | Weaknesses |
|------|------|---------|-----------|------------|
| httpx | HTTP client | BSD | Async, HTTP/2, connection pooling | No browser JS |
| aiohttp | HTTP client | Apache 2.0 | High-performance, websockets | Slightly more complex API |
| Playwright | Browser automation | Apache 2.0 | JS rendering, stealth mode | Heavy (~200MB), slower |
| Scrapy | Scraping framework | BSD | Battle-tested, middleware, pipelines | Synchronous, heavy for simple tasks |
| BeautifulSoup4 | HTML parsing | MIT | Mature, lenient parser, easy API | Slower than lxml |
| lxml | XML/HTML parsing | BSD | Fastest parser, full XPath | Less lenient than BS4 |
| Trafilatura | Text extraction | GPL v3 | Excellent at extracting main content from HTML | Not for structured data |

**Recommendation:**
- **Primary HTTP:** httpx (async, FastAPI-compatible)
- **Primary HTML parsing:** BeautifulSoup4 + lxml backend
- **Content extraction:** Trafilatura for description cleaning
- **Future JS rendering:** Playwright (only for LinkedIn/Indeed if needed)
- **Not recommended:** Scrapy (synchronous, doesn't align with async architecture)

**Data Processing:**

| Tool | Role | License | Strengths |
|------|------|---------|-----------|
| Pandas | Data manipulation | BSD | Excellent for batch processing, dedup, analytics |
| Polars | DataFrame (Rust) | MIT | Faster than pandas, async-compatible |
| dateutil | Date parsing | Apache 2.0 | Handles all date formats |
| python-levenshtein | String similarity | GPL v2 | Fast Levenshtein for fuzzy matching |
| rapidfuzz | Fuzzy string matching | MIT | Fast, no GPL dependency |
| pycountry | Country data | LGPL v2.1 | Country names, codes, subdivisions |

**Recommendation:** Polars over Pandas (async-native, faster), rapidfuzz for fuzzy matching

**Search:**

| Tool | Role | License | Strengths |
|------|------|---------|-----------|
| PostgreSQL FTS | Full-text search | PostgreSQL | Built-in, no extra service, GIN indexes |
| pg_trgm | Trigram similarity | PostgreSQL | Fuzzy text matching, company dedup |
| Qdrant | Vector search | Apache 2.0 | Semantic search, self-hosted, FastAPI client |

**Recommendation:** PostgreSQL FTS for V1 (no extra infrastructure), Qdrant for V2 semantic search

**Scheduling:**

| Tool | Role | License | Strengths |
|------|------|---------|-----------|
| APScheduler | Python scheduler | MIT | Cron-like, in-process, persistent jobs |
| Celery Beat | Distributed scheduler | BSD | Production-grade, Redis backend | 
| systemd timers | OS scheduler | GPL v2 | Simple, reliable, no Python overhead |

**Recommendation:** APScheduler for simplicity (single process), Celery Beat if distributed workers needed

**Observability:**

| Tool | Role | License | Strengths |
|------|------|---------|-----------|
| Prometheus | Metrics | Apache 2.0 | Industry standard, pull model |
| Grafana | Dashboards | Apache 2.0 | Rich dashboards, alerting |
| structlog | Structured logging | Apache 2.0 | Pythonic, JSON output, FastAPI integration |

### Recommended Stack Summary

| Layer | Primary Tool | Secondary | Fallback |
|-------|-------------|-----------|----------|
| HTTP client | httpx | aiohttp | requests (sync) |
| HTML parsing | BeautifulSoup4 + lxml | Trafilatura | — |
| Data processing | Polars | — | Pandas |
| Fuzzy matching | rapidfuzz | python-levenshtein | — |
| Date parsing | dateutil | — | — |
| Full-text search | PostgreSQL FTS (pg_trgm) | — | — |
| Vector search | Qdrant (future) | — | — |
| Scheduling | APScheduler | Celery Beat | Cron |
| Metrics | Prometheus + Grafana | — | — |
| Logging | structlog | — | — |

---

## Section 20: Final Recommendations

### Architecture Decisions

| Decision | Choice | Rationale | Risk | Mitigation |
|----------|--------|-----------|------|------------|
| Collection abstraction | JobSourceAdapter interface | Add new sources without pipeline changes | Source-specific quirks leak | Well-defined contract + per-source tests |
| API vs scrape | API first, scrape when no API | APIs are stable, structured, rate-limited | Fewer sources available | Scrape fallback for popular sources without APIs |
| FTS engine | PostgreSQL FTS | No extra infrastructure, GIN indexes, good enough | Less powerful than Elasticsearch | Qdrant for semantic search in V2 |
| Dedup strategy | Multi-strategy (exact → URL → fuzzy → AI) | Catch all duplicate types | Complexity | Clear precedence + confidence thresholds |
| Job storage | Single jobs table (partitioned by month) | Simple query model, no JOINs for basic search | Large table size | Partitioning + partial indexes |
| Raw response storage | MinIO | Immutable audit log, re-processing capability | Extra storage cost | Lifecycle policies (30-day for raw) |
| Company dedup | Fuzzy match + manual curation | Works without external API | Initial seed required | User corrections improve over time |
| Salary extraction | Regex + AI fallback | No salary API exists, must extract from text | Low coverage for some sources | Confidence scoring surfaces uncertainty |
| AI augmentation | Async batch processing | No job blocks on AI | Stale data for newly collected jobs | AI processing within minutes of collection |
| Scheduling | APScheduler in-process | Simple, no external dependency | Not distributed by default | Wrap in Celery Beat if scaling |

### Risk Assessment

| Risk | Probability | Impact | Mitigation |
|------|------------|--------|------------|
| Source API changes | Medium | High | Monitor API responses, alert on structural changes |
| Source goes offline | Low | Medium | Source health monitoring, degrade gracefully |
| Scraping target changes layout | Medium | High | CSS selector tests in CI, alert on parse failure |
| Rate limiting escalates to blocking | Low | Medium | Respect Retry-After, User-Agent rotation, IP rotation (future) |
| Dedup false positive | Medium | Medium | Fuzzy dedup flags rather than auto-marks |
| Dedup false negative | Medium | Medium | Cross-source dedup catches most; expiry handles rest |
| Storage growth exceeds estimates | Low | Medium | Partitioning + archival strategy; monitor growth |
| Search performance degrades | Medium | Medium | Partial indexes, query optimization, materialized views |
| AI extraction quality drops | Low | Low | Confidence thresholds, evaluation datasets, model version pinning |
| Data accuracy (bad job listings) | High | Low | Users report bad listings; quality scoring surfaces low-confidence jobs |

### Production Checklist

- [ ] Job source configurations loaded (API keys, base URLs, rate limits)
- [ ] `job_sources` table seeded with all Phase 1 sources
- [ ] Dedup indexes created (source_id + external_id unique constraint)
- [ ] FTS index created on `jobs.description_md`
- [ ] GIN indexes created on `tech_stack`, `requirements`
- [ ] Companies table seeded with known company mappings
- [ ] Skill catalog loaded for skill normalization
- [ ] All source adapters tested with real API/scrape responses
- [ ] Rate limiter configured per source
- [ ] Retry handler configured with exponential backoff
- [ ] Raw response storage configured (MinIO bucket + lifecycle policy)
- [ ] Schedules configured for all sources (incremental + weekly full sync)
- [ ] Prometheus metrics endpoint configured and scraping
- [ ] Grafana dashboards created (Collection Overview, Source Performance)
- [ ] Structured logging configured (JSON output, log shipping)
- [ ] AI extraction templates loaded into PromptManager
- [ ] Batch AI processing queue configured
- [ ] Expiry detection schedule configured
- [ ] Alert on: consecutive failures >= 3, collection lag > 12h, parser error rate > 10%

### Future Improvements

| Feature | Priority | Description | Timeline |
|---------|----------|-------------|----------|
| LinkedIn integration | High | LinkedIn API or scraping for broadest coverage | V1.2 |
| Indeed integration | High | Indeed API or scraping for broadest coverage | V1.2 |
| Naukri integration | Medium | Indian job market coverage | V1.3 |
| Monster integration | Medium | Additional coverage | V1.3 |
| Elasticsearch search | Medium | Replace PostgreSQL FTS for better search quality | V1.3 |
| Qdrant semantic search | Medium | Vector search on job descriptions for matching | V2.0 |
| Company enrichment API | Low | Clearbit/Crunchbase-like enrichment | V1.3 |
| Automated source discovery | Low | Discover new companies using Greenhouse/Lever from job URLs | V2.0 |
| Job trend analytics | Low | Track how many jobs require each skill over time | V2.0 |
| Salary prediction model | Low | ML model to estimate salary from job + company + location | V2.1 |
| User-collected jobs | Medium | Allow users to submit job URLs for collection | V1.2 |
| Resume-driven job search | Low | Semantic matching: find jobs similar to user's resume | V2.0 |
| Real-time collection | Low | WebSocket/SSE for instant job notifications | V2.1 |
| Multi-language collection | Medium | Extract jobs in non-English languages | V1.3 |

---

*End of Job Discovery Engine Architecture (v1.0)*
