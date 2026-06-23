# Analytics & Career Intelligence Engine Architecture

**Version:** 1.0
**Date:** 2026-06-11
**System:** AI-Powered Job Search Operating System
**Classification:** Architecture — Pre-Implementation
**Stack:** Python 3.13+, FastAPI, SQLAlchemy 2.0, PostgreSQL 16, DuckDB, ClickHouse (V2), Redis, Ollama, Apache Superset

---

## Table of Contents

1. [System Overview](#section-1-system-overview)
2. [Project Structure](#section-2-project-structure)
3. [Analytics Pipeline](#section-3-analytics-pipeline)
4. [Application Analytics Engine](#section-4-application-analytics-engine)
5. [Interview Analytics Engine](#section-5-interview-analytics-engine)
6. [Resume Performance Engine](#section-6-resume-performance-engine)
7. [ATS Intelligence Engine](#section-7-ats-intelligence-engine)
8. [Company Intelligence Analytics](#section-8-company-intelligence-analytics)
9. [Skill Intelligence Engine](#section-9-skill-intelligence-engine)
10. [Career Recommendation Engine](#section-10-career-recommendation-engine)
11. [Learning Intelligence Engine](#section-11-learning-intelligence-engine)
12. [Predictive Intelligence Engine](#section-12-predictive-intelligence-engine)
13. [AI Enrichment Engine](#section-13-ai-enrichment-engine)
14. [Dashboard Architecture](#section-14-dashboard-architecture)
15. [Reporting Engine](#section-15-reporting-engine)
16. [Data Warehouse Strategy](#section-16-data-warehouse-strategy)
17. [Observability](#section-17-observability)
18. [Testing Strategy](#section-18-testing-strategy)
19. [Scalability Review](#section-19-scalability-review)
20. [Open Source Tooling](#section-20-open-source-tooling)
21. [Final Recommendations](#section-21-final-recommendations)

---

## Section 1: System Overview

### Purpose

The Analytics & Career Intelligence Engine transforms raw job-search activity data — applications, interviews, ATS evaluations, resume versions, company interactions — into actionable career intelligence. It is the feedback loop that closes the gap between job-seeking behavior and career outcomes.

Every application submitted, every interview completed, every ATS evaluation scored feeds into this engine. The output is not just charts and numbers — it is specific, actionable intelligence: which resumes perform best for which roles, which skills drive interview success, which companies respond fastest, which learning investments yield the highest career return.

### Responsibilities

| Responsibility | Description |
|---|---|
| Data collection | Ingest raw events from application tracking, interview tracking, ATS evaluations, resume versions, company research, user profile changes |
| Aggregation | Roll up raw events into time-bucketed metrics (hourly, daily, weekly, monthly, quarterly, yearly) |
| Feature extraction | Derive analytical features: conversion rates, velocities, trends, distributions, percentiles, correlations |
| Analysis | Compute performance metrics across dimensions: role, company, industry, resume, skill, time |
| Insight generation | Produce human-readable, actionable insights: "Your interview conversion rate dropped 15% this month" |
| Recommendation generation | Generate career recommendations: roles to target, skills to learn, companies to prioritize |
| Reporting | Compile periodic reports: weekly digest, monthly performance report, career growth report |
| Dashboard support | Serve pre-computed data for real-time dashboards (Apache Superset, Metabase) |
| Predictive modeling | Estimate probabilities: interview likelihood, offer probability, resume success rate |

### Boundaries

| Inside Scope | Outside Scope |
|---|---|
| Metric computation and aggregation | Raw event storage (owned by tracking domain) |
| Analytical feature extraction | Application submission logic |
| Insight and recommendation generation | Interview scheduling |
| Predictive modeling (deterministic + ML) | Resume tailoring |
| Report compilation | ATS evaluation execution |
| Dashboard data serving | Company research collection |
| Career intelligence synthesis | Notification delivery |
| Trend and pattern detection | User notification preferences |
| Learning gap analysis | Course/learning content delivery |

### Inputs

| Input | Source | Frequency |
|---|---|---|
| Application events (created, status changed) | Application Tracking Engine | Real-time / batch |
| Interview events (scheduled, completed, outcome) | Interview Intelligence Engine | Real-time / batch |
| ATS evaluation scores | ATS Evaluation Engine | Per evaluation |
| Resume version metadata | Resume Tailoring Engine | Per version |
| Resume embedding snapshots | Resume Import Engine | Per version |
| Company research data | Company Research Engine | Per company |
| User profile + preferences | Identity domain | On change |
| Job match scores | Job Matching Engine | Per match |
| Browser automation events | Browser Automation Layer | Per submission attempt |
| User feedback (explicit ratings, corrections) | Application Tracking | On feedback |

### Outputs

| Output | Description | Consumer |
|---|---|---|
| Application metrics | Counts, rates, velocities, distributions by dimension | Dashboards, reports |
| Interview metrics | Conversion rates, success rates, funnels | Dashboards, reports |
| Resume performance metrics | ATS scores by version, conversion by resume | Resume optimizer, dashboards |
| ATS intelligence | Score trends, keyword effectiveness, optimization ROI | ATS optimizer |
| Company intelligence | Response rates, response times, success rates by company | Application strategy, dashboards |
| Skill intelligence | Interview-driving skills, rejection-causing skills, trends | Career recommendations |
| Career recommendations | Target roles, priority companies, skills to learn | User career dashboard |
| Learning plans | Skill roadmaps, knowledge gaps, interview weaknesses | Learning dashboard |
| Predictive scores | Interview probability, offer probability, resume success | Application strategy |
| Periodic reports | Weekly/monthly/career performance reports | User email, dashboard |

### Success Metrics

| Metric | Target | Measurement |
|---|---|---|
| Insight accuracy | >90% | User feedback rating on insights |
| Recommendation relevance | >80% | User adoption rate of recommendations |
| Prediction accuracy | >75% | Actual vs predicted outcomes (MAPE) |
| Dashboard load time | <500ms | P95 latency for dashboard queries |
| Report generation time | <30s | P95 for monthly report |
| Data freshness | <15min | Max lag between event and analytics availability |
| Aggregate query performance | <100ms | P95 for materialized view queries |
| AI enrichment confidence | >0.70 | Average confidence score across all AI-enriched outputs |

### Architecture Diagram

```
+------------------------------------------------------------------+
|                        Event Sources                                |
|  Application   Interview   ATS        Resume    Company   User     |
|  Events        Events      Scores     Versions  Research  Profile  |
+------+----------+----------+----------+----------+----------+------+
       |          |          |          |          |          |
       v          v          v          v          v          v
+------------------------------------------------------------------+
|                     Data Ingestion Layer                           |
|  +----------------+  +----------------+  +-----------------------+ |
|  | Event Bus      |  | Batch Loader   |  | Analytics Event      | |
|  | (Redis Streams)|  | (DuckDB/CSV)   |  | Handler (validate +  | |
|  +----------------+  +----------------+  | normalize)            | |
|                                          +-----------------------+ |
+----------------------------+---------------------------------------+
                             |
                             v
+------------------------------------------------------------------+
|                     Processing Layer                               |
|  +----------------+  +----------------+  +-----------------------+ |
|  | Aggregation    |  | Feature        |  | Analysis Engine      | |
|  | Engine         |  | Extraction     |  | (metrics, trends,    | |
|  | (hourly/daily  |  | (rates,        |  |  funnels)            | |
|  |  /weekly/month)|  |  velocities,   |  |                       | |
|  +----------------+  |  distributions)|  +-----------------------+ |
|                      +----------------+                           |
+----------------------------+---------------------------------------+
                             |
                             v
+------------------------------------------------------------------+
|                     Intelligence Layer                             |
|  +----------------+  +----------------+  +-----------------------+ |
|  | Insight        |  | Recommendation |  | Predictive Engine    | |
|  | Generator      |  | Engine         |  | (probabilities,      | |
|  | (rules + AI)   |  | (deterministic)|  |  trends)             | |
|  +----------------+  +----------------+  +-----------------------+ |
|  +----------------+  +----------------+                           |
|  | Learning       |  | Career         |                           |
|  | Intelligence   |  | Intelligence   |                           |
|  +----------------+  +----------------+                           |
+----------------------------+---------------------------------------+
                             |
                             v
+------------------------------------------------------------------+
|                     AI Enrichment Layer (Ollama)                   |
|  +----------------+  +----------------+  +-----------------------+ |
|  | Insight        |  | Trend          |  | Career Analysis      | |
|  | Summarization  |  | Detection      |  | (narrative gen)     | |
|  | (confidence    |  | (confidence    |  |                       | |
|  |  >= 0.70)      |  |  >= 0.65)      |  |                       | |
|  +----------------+  +----------------+  +-----------------------+ |
+----------------------------+---------------------------------------+
                             |
                             v
+------------------------------------------------------------------+
|                      Storage Layer                                |
|  +----------------+  +----------------+  +-----------------------+ |
|  | PostgreSQL     |  | DuckDB         |  | ClickHouse (V2)      | |
|  | (materialized  |  | (analytical    |  | (real-time agg)      | |
|  |  views +       |  |  queries,      |  |                       | |
|  |  aggregation   |  |  report gen)   |  |                       | |
|  |  tables)       |  |                |  |                       | |
|  +----------------+  +----------------+  +-----------------------+ |
|  +----------------+  +----------------+                           |
|  | Redis Cache    |  | S3/MinIO      |                           |
|  | (dashboard     |  | (historical   |                           |
|  |  hot data)     |  |  exports,     |                           |
|  |                |  |  reports)     |                           |
|  +----------------+  +----------------+                           |
+----------------------------+---------------------------------------+
                             |
                             v
+------------------------------------------------------------------+
|                     Presentation Layer                            |
|  +----------------+  +----------------+  +-----------------------+ |
|  | Apache Superset|  | Metabase       |  | FastAPI Analytics    | |
|  | (rich          |  | (self-service  |  | Routes (REST for    | |
|  |  dashboards)   |  |  analytics)    |  |  custom dashboards) | |
|  +----------------+  +----------------+  +-----------------------+ |
+------------------------------------------------------------------+
```

---

## Section 2: Project Structure

### Directory Layout

```
backend/app/
+-- analytics/
|   +-- __init__.py
|   +-- core/
|   |   +-- __init__.py
|   |   +-- base.py                  # Metric base class, MetricRegistry, MetricResult
|   |   +-- config.py                # Analytics config (retention, thresholds)
|   |   +-- errors.py                # AnalyticsError hierarchy
|   |   +-- types.py                 # MetricPeriod, MetricDimension, AggregationType, InsightSeverity
|   +-- collectors/
|   |   +-- __init__.py
|   |   +-- base.py                  # AbstractCollector (interface for all data collectors)
|   |   +-- application_collector.py # Application events, status histories, timelines
|   |   +-- interview_collector.py   # Interview rounds, outcomes, feedback
|   |   +-- ats_collector.py         # ATS evaluations, scores, keyword analyses
|   |   +-- resume_collector.py      # Resume versions, embeddings, performance
|   |   +-- company_collector.py     # Company research, response data
|   |   +-- skill_collector.py       # Skill data from resumes, JDs, evaluations
|   |   +-- user_collector.py        # User profile, preferences, feedback
|   +-- aggregators/
|   |   +-- __init__.py
|   |   +-- base.py                  # AbstractAggregator (time-bucketed aggregation)
|   |   +-- hourly.py                # Hourly aggregation (rolling 24h windows)
|   |   +-- daily.py                 # Daily aggregation (calendar day)
|   |   +-- weekly.py                # Weekly aggregation (ISO week)
|   |   +-- monthly.py               # Monthly aggregation (calendar month)
|   |   +-- quarterly.py             # Quarterly aggregation
|   |   +-- yearly.py                # Yearly aggregation
|   +-- features/
|   |   +-- __init__.py
|   |   +-- base.py                  # AbstractFeatureExtractor
|   |   +-- conversion_rates.py      # Interview rate, offer rate, response rate
|   |   +-- velocities.py            # Application velocity, interview velocity
|   |   +-- distributions.py         # Score distributions, role distributions
|   |   +-- percentiles.py           # Percentile rankings, comparative scores
|   |   +-- correlations.py          # Metric correlations (ATS vs interview rate)
|   |   +-- trends.py                # Trend lines, moving averages, seasonality
|   +-- metrics/
|   |   +-- __init__.py
|   |   +-- base.py                  # AbstractMetricCalculator
|   |   +-- application_metrics.py   # Metrics from Section 4
|   |   +-- interview_metrics.py     # Metrics from Section 5
|   |   +-- resume_metrics.py        # Metrics from Section 6
|   |   +-- ats_metrics.py           # Metrics from Section 7
|   |   +-- company_metrics.py       # Metrics from Section 8
|   |   +-- skill_metrics.py         # Metrics from Section 9
|   +-- insights/
|   |   +-- __init__.py
|   |   +-- base.py                  # AbstractInsightGenerator (rule-based + AI)
|   |   +-- application_insights.py  # "You've applied to 12 jobs this week"
|   |   +-- interview_insights.py    # "Your interview conversion dropped 15%"
|   |   +-- resume_insights.py       # "Resume v3 outperforms v2 by 12 ATS points"
|   |   +-- ats_insights.py          # "Kubernetes appears in 80% of successful apps"
|   |   +-- company_insights.py      # "Company X responds 2x faster than average"
|   |   +-- skill_insights.py        # "TypeScript appears in 70% of interviews"
|   |   +-- trend_insights.py        # "Your application velocity is trending up 20% MoM"
|   |   +-- comparative_insights.py  # "You perform better at startups than enterprises"
|   +-- recommendations/
|   |   +-- __init__.py
|   |   +-- base.py                  # AbstractRecommendationEngine
|   |   +-- role_recommender.py      # "Senior Engineer at Series B startups"
|   |   +-- company_recommender.py   # "Prioritize these 5 companies"
|   |   +-- skill_recommender.py     # "Learn Kubernetes - 60% of target roles require it"
|   |   +-- resume_recommender.py    # "Add 'system design' to your resume"
|   +-- prediction/
|   |   +-- __init__.py
|   |   +-- base.py                  # AbstractPredictor (deterministic + statistical)
|   |   +-- interview_probability.py # P(interview | application + profile + history)
|   |   +-- offer_probability.py     # P(offer | interview + feedback + profile)
|   |   +-- resume_success.py        # P(success | resume + role + company type)
|   |   +-- response_probability.py  # P(company responds | company + application)
|   |   +-- growth_opportunity.py    # Career growth potential score
|   +-- learning/
|   |   +-- __init__.py
|   |   +-- base.py                  # AbstractLearningEngine
|   |   +-- skill_gap_analyzer.py    # Required vs possessed skill gap analysis
|   |   +-- roadmap_generator.py     # Skill learning roadmaps (ordered by impact)
|   |   +-- interview_weakness.py    # Weakness identification from interview feedback
|   |   +-- study_planner.py         # Time-bounded study plan generation
|   |   +-- knowledge_base.py        # Cached learning resources, course mappings
|   +-- enrichment/
|   |   +-- __init__.py
|   |   +-- base.py                  # AbstractAIEnricher
|   |   +-- summary_generator.py     # AI-generated insight summaries
|   |   +-- trend_detector.py        # AI-driven trend identification
|   |   +-- narrative_generator.py   # Career narrative, performance story
|   |   +-- confidence_scorer.py     # Confidence scoring for AI outputs
|   +-- reports/
|   |   +-- __init__.py
|   |   +-- base.py                  # AbstractReport (template, render, export)
|   |   +-- weekly.py                # Weekly performance report
|   |   +-- monthly.py               # Monthly performance report
|   |   +-- career.py                # Career growth report (quarterly)
|   |   +-- performance.py           # Performance deep-dive report
|   |   +-- growth.py                # Skill growth and learning report
|   +-- warehouse/
|   |   +-- __init__.py
|   |   +-- base.py                  # AbstractWarehouseManager
|   |   +-- materialized_views.py    # Materialized view definitions and refresh
|   |   +-- aggregation_tables.py    # Pre-computed aggregation table management
|   |   +-- historical_store.py      # Historical data archival and retrieval
|   |   +-- export.py               # Data export to DuckDB/ClickHouse
|   +-- dashboards/
|   |   +-- __init__.py
|   |   +-- base.py                  # AbstractDashboardProvider
|   |   +-- career_dashboard.py      # Data provider for career dashboard
|   |   +-- resume_dashboard.py      # Data provider for resume dashboard
|   |   +-- application_dashboard.py # Data provider for application dashboard
|   |   +-- interview_dashboard.py   # Data provider for interview dashboard
|   |   +-- learning_dashboard.py    # Data provider for learning dashboard
|   +-- career_intelligence/
|       +-- __init__.py
|       +-- base.py                  # AbstractCareerIntelligenceEngine
|       +-- profile_builder.py       # Builds comprehensive career profile from all data
|       +-- trajectory_analyzer.py   # Analyzes career trajectory, growth rate
|       +-- market_position.py       # User's position in job market (comparative)
|       +-- opportunity_scorer.py    # Scores career opportunities holistically
```

### Responsibility Breakdown

| Package | Responsibility |
|---|---|
| `core/` | Metric base classes, type definitions, configuration, error hierarchy |
| `collectors/` | Data ingestion from domain services and event handlers |
| `aggregators/` | Time-bucketed metric aggregation at multiple granularities |
| `features/` | Analytical feature derivation (rates, velocities, distributions) |
| `metrics/` | Domain-specific metric calculations |
| `insights/` | Rule-based + AI-enhanced insight generation |
| `recommendations/` | Deterministic recommendation computation |
| `prediction/` | Statistical and deterministic predictive models |
| `learning/` | Skill gap analysis, roadmap generation, study planning |
| `enrichment/` | AI-powered enrichment with confidence thresholds |
| `reports/` | Periodic report generation and export |
| `warehouse/` | Materialized views, aggregation tables, historical storage |
| `dashboards/` | Data providers for external dashboard tools |
| `career_intelligence/` | Cross-domain career intelligence synthesis |

---

## Section 3: Analytics Pipeline

### Workflow

```
+------------------------------------------------------------------+
|                      Analytics Pipeline                            |
|                                                                   |
|  +--------------+                                                  |
|  | 1. Data      |                                                  |
|  |    Collection|                                                  |
|  +------+-------+                                                  |
|         |                                                          |
|         |  Collectors pull from:                                   |
|         |  - Event bus (real-time)                                 |
|         |  - Domain repositories (batch)                           |
|         |  - Materialized views (aggregated)                       |
|         |                                                          |
|         v                                                          |
|  +--------------+                                                  |
|  | 2. Data      |  Validate: completeness, consistency, dedup      |
|  |    Validation|  Reject: malformed events, out-of-range values  |
|  +------+-------+  Flag: anomalies for review                      |
|         |                                                          |
|         v                                                          |
|  +--------------+                                                  |
|  | 3. Raw Events|  Write validated events to analytics_raw_events  |
|  |    Storage   |  (append-only, immutable)                        |
|  +------+-------+                                                  |
|         |                                                          |
|         v                                                          |
|  +--------------+                                                  |
|  | 4. Event ->  |  Transform raw events into analytical facts      |
|  |    Fact      |  - ApplicationCreated -> app_fact               |
|  |    Mapping   |  - InterviewCompleted -> interview_fact          |
|  +------+-------+  - ATSEvaluationCreated -> ats_fact              |
|         |                                                          |
|         v                                                          |
|  +--------------+                                                  |
|  | 5. Time-     |  Aggregate facts into time buckets               |
|  |    Bucket    |  - Hourly: rolling 24h window                    |
|  |    Aggregat. |  - Daily: calendar day snapshots                |
|  +------+-------+  - Weekly: ISO week                             |
|         |          - Monthly: calendar month                       |
|         |          - Quarterly / Yearly                            |
|         v                                                          |
|  +--------------+                                                  |
|  | 6. Dimension |  Aggregate across dimensions:                    |
|  |    Rollup    |  - By role, company, resume, skill, ATS bin      |
|  +------+-------+  - By industry, company size, location           |
|         |          - By time period, trend direction               |
|         v                                                          |
|  +--------------+                                                  |
|  | 7. Feature   |  Derive analytical features:                     |
|  |    Extraction|  - Conversion rates (app -> interview -> offer) |
|  +------+-------+  - Velocities (apps/day, interviews/week)        |
|         |          - Distributions (score histograms, role splits) |
|         |          - Percentiles (user vs market)                  |
|         |          - Trends (7d MA, 30d MA, WoW, MoM)             |
|         v                                                          |
|  +--------------+                                                  |
|  | 8. Metric    |  Calculate domain metrics (Sections 4-9)         |
|  |    Computat. |  Store in metric store (MV + tables)             |
|  +------+-------+                                                  |
|         |                                                          |
|         v                                                          |
|  +--------------+                                                  |
|  | 9. Insight   |  Rule-based insight generation from deltas       |
|  |    Generator |  - Compare current vs previous period            |
|  +------+-------+  - Compare user vs cohort benchmarks             |
|         |          - Detect anomalies, trends, patterns            |
|         |          - AI enrichment for narrative + context         |
|         v                                                          |
|  +--------------+                                                  |
|  |10. Recommend.|  Deterministic recommendation generation         |
|  |    Generator |  - Rank by impact x feasibility                  |
|  +------+-------+  - Filter by user preferences                   |
|         |          - Weight by confidence                           |
|         v                                                          |
|  +--------------+                                                  |
|  |11. Reporting |  - Write to dashboard data stores                |
|  |    & Serving |  - Compile reports (weekly, monthly, career)     |
|  +--------------+  - Cache hot data in Redis                       |
|                     - Export to DuckDB for analytical queries       |
|                     - Push to Superset / Metabase data sources      |
+------------------------------------------------------------------+
```

### Pipeline Execution Model

```
+------------------------------------------------------------------+
|                      Execution Schedule                            |
|                                                                   |
|  Event Stream (real-time):                                        |
|  +--------------------------------------------------------------+ |
|  | Event -> Collector -> Validator -> Fact Transformer -> Cache  | |
|  | Triggered by: event bus subscription                          | |
|  | Latency: <1s from event to fact                              | |
|  +--------------------------------------------------------------+ |
|                                                                   |
|  Scheduled Jobs (DuckDB / cron / n8n):                            |
|  +--------------------------------------------------------------+ |
|  | Hourly:   Roll 24h windows, update velocity metrics          | |
|  | Daily:    Calendar day aggregation, MV refresh                | |
|  | Weekly:   ISO week aggregation, insight batch, trend detect   | |
|  | Monthly:  Month aggregation, report generation, predictions   | |
|  | Quarterly: Career report, long-term trend analysis            | |
|  +--------------------------------------------------------------+ |
|                                                                   |
|  On-Demand:                                                       |
|  +--------------------------------------------------------------+ |
|  | Dashboard load -> Query cache -> Miss -> MV -> Return        | |
|  | Report request -> Generate from warehouse -> Cache -> Return  | |
|  | Ad-hoc analysis -> DuckDB query on exported data             | |
|  +--------------------------------------------------------------+ |
+------------------------------------------------------------------+
```

### Data Flow Rules

| Rule | Description |
|---|---|
| Immutable raw events | Raw analytics events are append-only, never updated. Corrections create new events. |
| Idempotent aggregation | Daily aggregation is idempotent. Re-running produces identical results. |
| Backfill support | All aggregations support backfill with a reprocess_from parameter. |
| Graceful degradation | If AI enrichment fails, insights fall back to rule-based only. Dashboards never depend on AI. |
| Event ordering | Events carry occurred_at timestamps. Late-arriving events accepted up to 7 days late, then quarantined. |
| Retention tiers | Raw events: 90 days. Hourly aggregates: 30 days. Daily aggregates: 1 year. Monthly: permanent. |

---

## Section 4: Application Analytics Engine

### Metrics Architecture

```
+------------------------------------------------------------------+
|                     Application Analytics Engine                   |
|                                                                   |
|  Application Events (created, status_changed, status_history)     |
|         |                                                          |
|         v                                                          |
|  +--------------------------------------------------------------+ |
|  | Fact: application_fact                                        | |
|  |   Dimensions: user_id, role_id, company_id, resume_id,        | |
|  |               source_id, day, week, month, year               | |
|  |   Measures: is_submitted, is_withdrawn, days_in_pipeline,     | |
|  |             status_transition_count, source_type               | |
|  +--------------------------------------------------------------+ |
|         |                                                          |
|         v                                                          |
|  +--------------------------------------------------------------+ |
|  | Aggregation Pipeline                                           | |
|  | SELECT time_bucket, dimension(s),                              | |
|  |   COUNT(*) AS applications_submitted,                          | |
|  |   COUNT(DISTINCT company_id) AS unique_companies,              | |
|  |   COUNT(DISTINCT role_id) AS unique_roles,                     | |
|  |   AVG(days_in_pipeline) AS avg_pipeline_days,                  | |
|  |   ...                                                           | |
|  | FROM application_fact                                          | |
|  | GROUP BY time_bucket, dimension(s)                             | |
|  +--------------------------------------------------------------+ |
|                                                                   |
|  Materialized Views:                                              |
|  - mv_applications_daily         | daily counts by dimension      |
|  - mv_applications_weekly        | weekly rollup                  |
|  - mv_applications_monthly       | monthly rollup                 |
|  - mv_applications_velocity      | rolling 7/14/30 day velocities |
|  - mv_applications_by_role       | per-role metrics               |
|  - mv_applications_by_company    | per-company metrics            |
|  - mv_applications_by_resume     | per-resume metrics             |
|  - mv_applications_funnel        | application stage counts       |
+------------------------------------------------------------------+
```

### Metrics Definitions

| Metric | Definition | Dimensions | Periods |
|---|---|---|---|
| Applications Submitted | Count of submission events | Role, company, industry, resume, source, day | Daily, weekly, monthly, all-time |
| Applications By Role | Count grouped by job role | Role, time | Weekly, monthly |
| Applications By Company | Count grouped by company | Company, industry, size | Weekly, monthly |
| Applications By Industry | Count grouped by industry | Industry, time | Monthly, quarterly |
| Applications By Resume | Count grouped by resume version | Resume version, role | Per-version, all-time |
| Application Velocity | Apps per day (rolling 7d, 14d, 30d avg) | Overall, role, company type | Daily (rolling) |
| Application Conversion Rate | % reaching each pipeline stage | Role, resume, company | Weekly, monthly |
| Application Response Rate | % receiving any response | Role, company, industry | Monthly |
| Time to Response | Avg days from submission to first response | Company, role, industry | Monthly |
| Application Diversity | Unique companies + roles applied to | None | Weekly, monthly |
| Pipeline Distribution | % of apps in each status | Status, time | Weekly, monthly |

### Architecture

```
Computation Model:

Real-time Updates (event-driven):
1. Application event published to bus
2. ApplicationCollector receives event
3. Validates and transforms to application_fact
4. Writes fact to analytics_facts table
5. Invalidates Redis cache keys for affected time buckets
6. Returns immediately - aggregation happens async

Scheduled Aggregation:
- Hourly: INSERT INTO mv_applications_hourly FROM application_fact WHERE occurred_at >= NOW() - 25h
- Daily: REFRESH MATERIALIZED VIEW CONCURRENTLY mv_applications_daily
- Weekly: AGGREGATE from daily views with ISO week boundaries
- Monthly: AGGREGATE from daily views with calendar month boundaries

Query Path:
- Dashboard requests -> Check Redis cache -> Hit: return / Miss: query MV -> Cache result -> Return
```

---

## Section 5: Interview Analytics Engine

### Metrics Architecture

```
Input Events: InterviewCreated, InterviewRoundCompleted,
              InterviewFeedbackSubmitted, InterviewOutcomeRecorded

+-----------+    +-----------+    +-----------+    +---------------+
| Interview |--->| Fact      |--->| Funnel    |--->| Metrics       |
| Events    |    | Builder   |    | Analyzer  |    | Calculator    |
+-----------+    +-----------+    +-----------+    +-------+-------+
                                                            |
                                                            v
+--------------------------------------------------------------+
|                     Interview Funnel                          |
|                                                              |
|  +----------+   +----------+   +----------+   +------------+ |
|  | Applied  |-->| Screened |-->| Interview|-->| Offer      | |
|  | (100%)   |   | (X%)     |   | (Y%)     |   | (Z%)      | |
|  +----------+   +----------+   +----------+   +------------+ |
|                                                              |
|  Stage        | Definition                 | Calculation    |
|  Screen Rate  | % of apps that get screen  | screen/apps    |
|  Interview    | % of apps that become int.  | interview/apps |
|  Rate         |                             |                |
|  Round        | % progressing N to N+1      | round_N+1/N   |
|  Offer Rate   | % of int. resulting in offer| offers/interviews|
|  Success Rate | % of offers accepted        | accepts/offers |
+--------------------------------------------------------------+
```

### Metrics Definitions

| Metric | Definition | Dimensions | Periods |
|---|---|---|---|
| Interview Rate | Interviews per application (rolling) | Role, resume, company type, ATS bin | Weekly, monthly |
| Interview Conversion | % of applications -> interviews | Role, resume, company, ATS score | Monthly, all-time |
| Interview By Resume | Interviews per resume version | Resume version, role | Per-version |
| Interview By Role | Interviews grouped by role | Role, time | Monthly |
| Interview By ATS Score | Rate binned by ATS score range | Score bin | Monthly, all-time |
| Interview Success Rate | % resulting in offer | Role, company, round type | Monthly, all-time |
| Interview Velocity | Interviews per week (rolling) | None | Weekly |
| Round Completion Rate | % completing each round | Round type, role | Monthly |
| Avg Interview Duration | Avg days from screen to offer | Role, company | Monthly |
| Feedback Sentiment | Avg sentiment from feedback | Role, company, round type | Monthly |
| Interview By Source | Rate by application source | Source (LinkedIn, referral, etc.) | Monthly |
| Time-to-Interview | Avg days from app to first interview | Company, role | Monthly |

### Architecture

```
Funnel Analysis Model:

Stage 0: Applications Submitted
Stage 1: Screening / Phone Screen
Stage 2: Technical Interview
Stage 3: On-site / Virtual On-site
Stage 4: Final Round
Stage 5: Offer
Stage 6: Accepted

For each stage:
- Conversion rate: stage_N / stage_N-1
- Drop-off rate: 1 - conversion_rate
- Average time in stage
- Score correlation: avg ATS score at each stage

Comparisons:
- By resume: which resume has highest screen->interview rate
- By role type: which roles have highest interview->offer rate
- By company size: startups vs enterprise
- By ATS score bin: what score threshold predicts interview

Materialized Views:
mv_interviews_daily, mv_interviews_weekly, mv_interviews_monthly,
mv_interviews_funnel, mv_interviews_by_resume, mv_interviews_by_role,
mv_interviews_by_ats_bin, mv_interviews_velocity
```

---

## Section 6: Resume Performance Engine

### Analysis Architecture

For each resume version, track:

```
v1 (base)  --->  Tailor for Job A  --->  ATS Score: 72  --->  0 apps
    |                                                              |
    +---------->  Tailor for Job B  --->  ATS Score: 85  --->  3 apps
                              |                   1 interview
                              |                   0 offers

v2 (optimized) --> Tailor for Job C --->  ATS Score: 91 --->  5 apps
    |                              |                   2 interviews
    |                              |                   1 offer
    +----------> Tailor for Job D --->  ATS Score: 88 --->  2 apps
                                             0 interviews
```

Metrics per Resume Version:

| Metric | v1_base | v2_optimized | v3_targeted |
|---|---|---|---|
| ATS Score (avg) | 78 | 90 | 86 |
| Applications | 12 | 18 | 8 |
| Interviews | 2 | 5 | 3 |
| Interview Rate | 16.7% | 27.8% | 37.5% |
| Offers | 0 | 2 | 1 |
| Offer Rate | 0% | 11.1% | 12.5% |
| Best Role | SWE | Sr. SWE | Staff SWE |
| Worst Role | PM | SWE | SWE |

### Analysis Dimensions

| Analysis | Method | Output |
|---|---|---|
| Resume Version Performance | Per-version agg of apps, interviews, offers | Ranked version list with conversion rates |
| ATS Score by Version | Avg, min, max, median per version | Score distribution per version |
| Keyword Performance | Per keyword: count, avg ATS, interview rate | Keyword effectiveness ranking |
| Skill Performance | Per skill: demand, presence, interview corr | Skill contribution to success |
| Role Performance | Per role: best version | Role-version fit matrix |
| Resume Conversion Rate | apps->interviews->offers per version | Conversion funnel per version |
| ATS Score vs Outcome | Correlation of ATS with interview/offer | Score threshold analysis |
| Section Performance | Per-section contribution to score | Section improvement priority |
| Tailoring Effectiveness | Delta pre/post tailoring for same JD | Tailoring ROI metric |

### Architecture

```
Data Sources:
  ResumeRepository (versions, sections, skills)
  ATSEvaluationRepository (scores, keyword analyses)
  ApplicationRepository (applications by resume_id)
  InterviewRepository (interviews by application -> resume)

Collector: ResumeCollector
  1. On ResumeVersion created: capture version metadata
  2. On ATSEvaluation created: capture score + keyword data
  3. On Application created: link resume -> application
  4. On Interview created: link resume -> interview via application
  5. Write resume_fact: {version_id, score, app_id, interview_id}

Analysis Pipeline:
  1. Group resume_fact by version_id
  2. For each version: count apps, interviews, offers; calc rates
  3. For each keyword: count occurrences; correlate with ATS, interview rate
  4. Version comparison: delta in all metrics, statistical significance
  5. Write results to resume_performance table

Materialized Views:
  mv_resume_performance_by_version, mv_resume_performance_by_role,
  mv_keyword_performance, mv_resume_score_distribution,
  mv_resume_conversion_funnel
```

---

## Section 7: ATS Intelligence Engine

### Analysis Architecture

```
Analysis Stream:

1. Score Distribution Analysis
   - Histogram (buckets: 0-20, 21-40, 41-60, 61-80, 81-90, 91-95, 96-100)
   - Distribution by role, industry, resume version
   - Median, mean, mode, stddev, P25, P75

2. Score Trend Analysis
   - Daily/weekly/monthly avg score
   - 7-day MA, 30-day MA
   - WoW change, MoM change
   - Trend direction (improving, declining, stable)

3. Score vs Interview Rate
   - Per score bin: interview rate
   - Threshold score where interview rate accelerates
   - Per-role score threshold analysis
   - Correlation coefficient (Pearson)

4. Score vs Offer Rate
   - Per score bin: offer rate
   - Threshold score for offer probability
   - Per-company score analysis

5. Optimization Effectiveness
   - Score delta after optimization iteration
   - Delta by optimization strategy
   - Score degradation tracking
   - Optimization ROI: score_improvement / iterations
   - Time to reach target score
```

### Score Threshold Analysis

```
Score Bin     | Apps | Interviews | Int. Rate | Offers | Offer Rate
--------------|------|------------|-----------|--------|-----------
0-20          | 12   | 0          | 0%        | 0      | 0%
21-40         | 28   | 1          | 3.6%      | 0      | 0%
41-60         | 45   | 4          | 8.9%      | 0      | 0%
61-80         | 89   | 18         | 20.2%     | 4      | 4.5%
81-90         | 67   | 24         | 35.8%     | 8      | 11.9%
91-95         | 34   | 16         | 47.1%     | 7      | 20.6%
96-100        | 12   | 8          | 66.7%     | 5      | 41.7%

Threshold Analysis:
- Interview Rate Acceleration Point: Score >= 75 (15% -> 30%)
- Offer Rate Acceleration Point:     Score >= 85 (7% -> 15%)
- Optimal Target Score: >= 85
```

### Architecture

```
Data Sources:
  ATSEvaluationRepository (scores, keyword analyses, iterations)
  ApplicationRepository (linked evaluations)
  InterviewRepository (linked via application)
  ATSOptimizationRunRepository (optimization history)

Metrics:
  Distribution: score_histogram, percentile_rankings
  Trend: daily_avg_score, weekly_avg_score, monthly_avg_score
  Correlation: score_interview_corr, score_offer_corr
  Optimization: delta_per_iteration, time_to_target, ROI_per_strategy
  Threshold: interview_rate_acceleration_point, offer_rate_acceleration_point

Materialized Views:
  mv_ats_score_distribution, mv_ats_score_trends, mv_ats_score_by_role,
  mv_ats_score_by_keyword, mv_ats_score_vs_interview, mv_ats_score_vs_offer,
  mv_ats_optimization_effectiveness, mv_ats_thresholds
```

---

## Section 8: Company Intelligence Analytics

### Analysis Architecture

For every company the user interacts with:

```
Company: Acme Corp
Industry: SaaS / Enterprise Software
Size: 500-1000 employees
Location: Remote-friendly

Interaction History:
| Date     | Role      | Response | Interview | Outcome   |
|----------|-----------|----------|-----------|-----------|
| 2026-01  | SWE       | 5 days   | Yes       | Offer     |
| 2026-03  | Sr. SWE   | 3 days   | Yes       | Rejected  |
| 2026-05  | Staff SWE | 12 days  | No        | No response |

Metrics per Company:
| Metric              | Definition                  | Value    |
|---------------------|-----------------------------|----------|
| Applications        | Total apps submitted        | 3        |
| Response Rate       | % that responded            | 66.7%    |
| Avg Response Time   | Days to first response      | 6.7 days |
| Interview Rate      | Apps -> Interview           | 66.7%    |
| Offer Rate          | Apps -> Offer               | 33.3%    |
| Success Rate        | Interviews -> Offer         | 50.0%    |
| Avg ATS Score       | Avg of all evaluations      | 86       |
| Best Role           | Highest success role        | SWE      |
```

### Aggregation Dimensions

| Analysis | Method | Output |
|---|---|---|
| Responsive Companies | Ranked by response rate > 0% | Ranked list with rate + time |
| Fastest Responding | Ranked by avg response time (asc) | Ranked list with avg days |
| Most Successful | Ranked by offer rate | Ranked list with offer rate |
| Industry Trends | Per-industry avg rates | Industry comparison table |
| Technology Trends | Per-tech correlation with response | Tech demand heatmap |
| Company Size Analysis | Per-size-bucket metrics | Size performance comparison |
| Geography Analysis | Per-location response time | Location responsiveness |
| Repeat Application Success | Success rate change on 2nd+ app | Repeat application delta |

### Architecture

```
Data Sources:
  ApplicationRepository (by company_id, status timeline)
  InterviewRepository (linked via application -> company)
  CompanyResearchRepository (company metadata)
  ATSEvaluationRepository (scores linked to applications)

Computation:
  1. Group all applications by company_id
  2. For each company:
     a. Count total applications
     b. Count with any response -> response rate
     c. Calculate avg days to first response
     d. Count interviews generated -> interview rate
     e. Count offers received -> offer rate
     f. Calculate avg ATS score for this company
     g. Identify best-performing role at this company
  3. Aggregate by industry, company size, geography
  4. Rank companies by each metric
  5. Compute trends: monthly changes in response rates

Materialized Views:
  mv_company_performance, mv_company_response_times,
  mv_company_industry_metrics, mv_company_technology_trends,
  mv_company_size_metrics, mv_company_rankings
```

---

## Section 9: Skill Intelligence Engine

### Analysis Architecture

For every skill mentioned in any JD, resume, or evaluation:

```
Skill: Kubernetes
Category: Infrastructure / DevOps

Demand Analysis:
  - Times requested in JDs:       47
  - % of JDs requesting it:       63%
  - Trend:                        ^ Rising (15% QoQ)
  - Top roles requesting:         DevOps (80%), SWE (45%), SRE (90%)

Supply Analysis:
  - On user's resume:            Yes
  - Times user's resume had it:  3 versions
  - Skill strength:              Advanced

Impact Analysis:
  - Interview correlation:       +23% when present
  - Offer correlation:           +8% when present
  - Avg ATS score delta:         +4.5 points when present
  - Confidence:                  High (N=47 applications)
```

### Analysis Dimensions

| Analysis | Method | Output |
|---|---|---|
| Skills Causing Interviews | Chi-square test (p<0.05) for each skill vs interview outcome | Ranked list with effect size |
| Skills Causing Rejections | Correlation with rejection rate | Ranked list |
| Most Requested Skills | Frequency in all JDs applied to | Demand ranking |
| Skill Trends | Monthly frequency linear regression | Trending up/down/stable |
| Emerging Skills | Up trend + <25% market saturation | Early-stage opportunities |
| Skill Gap Analysis | Required vs possessed | Gap list with priority score |
| Skill Cluster Analysis | Co-occurrence matrix, hierarchical clustering | Skill clusters |
| Skill Overlap | Overlap with target role requirements | Readiness score per role |
| Skill Salary Correlation | Correlation with salary band | Salary impact per skill |

### Architecture

```
Data Sources:
  JobRepository (skill extractions from JD descriptions)
  ResumeRepository (skill extractions from resume versions)
  ATSEvaluationRepository (keyword match analysis)
  ApplicationRepository (linked jobs + outcomes)
  InterviewRepository (linked outcomes)

Skill Extraction Pipeline:
  1. Extract skills from JDs (AI enrichment, Section 13)
  2. Extract skills from resumes (Resume Import Engine)
  3. Normalize skill names (K8s -> Kubernetes, ReactJS -> React)
  4. Categorize skills (language, framework, tool, platform)
  5. Map to skill taxonomy
  6. Store in skill_fact table

Statistical Analysis:
  For each skill:
  1. Frequency analysis: count in JDs, count on resumes
  2. Trend analysis: linear regression on monthly frequency
  3. Correlation analysis:
     a. Interview correlation: Chi-square test
        H0: skill presence and interview outcome are independent
     b. Offer correlation: same test for offer outcome
     c. ATS score impact: two-sample t-test (present vs absent)
  4. Effect size: Cohen's d for ATS, odds ratio for conversion
  5. Cluster analysis: hierarchical clustering on co-occurrence

Materialized Views:
  mv_skill_demand, mv_skill_impact, mv_skill_gap,
  mv_skill_trends, mv_skill_clusters, mv_skill_role_relevance
```

---

## Section 10: Career Recommendation Engine

### Recommendation Architecture

All recommendations are deterministic (rules + scoring, no AI):

```
Recommendation Framework:

For each candidate recommendation:
Score = Impact x Feasibility x Confidence

Impact: how much this improves career outcomes (0-100)
  - Interview rate increase
  - Offer rate increase
  - ATS score increase
  - Salary increase

Feasibility: how easy to implement (0-100)
  - Time required
  - Resources needed
  - User's current skill level
  - Market availability

Confidence: statistical reliability (0-100)
  - Sample size (N applications)
  - Effect size
  - Statistical significance (p-value)
  - Consistency across segments
```

### Recommendation Types

| Recommendation | Inputs | Scoring | Output |
|---|---|---|---|
| Roles To Target | Past performance, skill match, demand, interview success rate | Weighted: success_history x skill_match x demand | Ranked roles with fit score |
| Companies To Prioritize | Response rate, offer rate, response time, ATS, preferences | Weighted: response_rate x offer_rate / response_time | Ranked companies with priority score |
| Skills To Learn | Skill gaps, demand trend, interview correlation, difficulty | Impact x Feasibility | Ranked skills with learning ROI |
| Projects To Build | Missing skills, portfolio gaps, complexity, career impact | Gap_fill x impact / complexity | Ranked project ideas |
| Resume Improvements | Low sections, missing keywords, ATS feedback | ATS_delta x keyword_importance | Ranked improvements with expected ATS gain |
| Application Strategy | Timing, source effectiveness, company tier | Source_effectiveness x timing | Strategic recommendations |

### Algorithms

**Role Recommendation Algorithm:**
```
For each role type:

1. Past Success (0-40): interview_rate x 20 + offer_rate x 20
   (if no data: market avg x 0.5)

2. Skill Fit (0-30): % of required skills possessed x 30
   (weighted by skill importance in JDs)

3. Market Demand (0-20): (role_openings / max_openings) x 20

4. Growth Potential (0-10): salary growth + seniority progression

5. Total (0-100): Past_Success + Skill_Fit + Demand + Growth
   (if confidence < 0.3, reduce score by 50%)
```

**Company Prioritization Algorithm:**
```
For each company:

1. Response Rate (0-25): (responses / applications) x 25
2. Offer Rate (0-25): (offers / applications) x 25
3. Response Speed (0-20): MAX(0, 20 - (avg_days / 30 x 20))
4. Fit (0-20): avg ATS score x 0.2
5. Preference (0-10): size match + industry match + location match
6. Total (0-100): Sum of above

Minimum N >= 3 for reliable scoring; if N < 3 use market average
```

### Architecture Flow

```
1. Trigger: on-demand or weekly batch
2. Load inputs: profile, history, resume, company, skill, market data
3. Compute sub-scores: role, company, skill, resume recommenders
4. Apply thresholds: remove below min confidence, N minimum
5. Rank and limit: top N per category (default 10)
6. Store: recommendations table with score + reasoning
7. AI Enrichment: optional narrative generation (Section 13)

Materialized Views:
  mv_recommendations_active, mv_recommendations_history,
  mv_recommendation_effectiveness
```

---

## Section 11: Learning Intelligence Engine

### Architecture

```
Inputs:
  Skill Gap Analysis (Section 9)
  Interview Weakness Analysis (Section 5)
  Resume Weakness Analysis (Section 6)
  Career Recommendations (Section 10)
  Technology Demand Trends (Section 8)
  User Preferences (format, time commitment)

Generators:

1. Skill Roadmaps
   Input: target role, current skills, skill gaps
   Output: ordered learning path with dependencies
   Method:
   - Identify target role skill requirements
   - Compute gap: required - possessed
   - Order by: dependency (basics first), impact (high first)
   - Group: foundation -> intermediate -> advanced
   - Estimate duration per phase

2. Learning Plans
   Input: roadmap, time commitment, deadline
   Output: weekly study plan with topics and resources
   Method:
   - Allocate hours per skill based on priority
   - Suggest resources (free: docs, tutorials, repos)
   - Create weekly milestones
   - Include practice projects

3. Knowledge Gaps
   Input: interview feedback, ATS keyword misses, JD analysis
   Output: specific knowledge gaps with severity
   Method:
   - Extract concepts from feedback where user struggled
   - Extract keywords from JDs where user scored low
   - Cross-reference with resume skills
   - Severity = importance x frequency x gap_size

4. Interview Weaknesses
   Input: feedback, round outcomes, question types
   Output: weakness profile with examples and improvement plan
   Method:
   - Categorize feedback (behavioral, technical, system design)
   - Score each category: negative / total
   - Extract specific topics from feedback text
   - Generate targeted improvement actions

5. Technology Recommendations
   Input: company trends, role requirements, gaps
   Output: ranked technology learning recommendations
   Method:
   - Score: demand_trend x company_adoption x gap
   - Filter: exclude known technologies
   - Rank by career impact (interview rate increase potential)
```

### Skill Roadmap Structure

```
Target Role: Staff Software Engineer

Phase 1: Foundation (Weeks 1-4)
  - System Design Fundamentals
    - Scalability patterns (CQRS, Event Sourcing)
    - Distributed systems concepts
    - Practice: Design a URL shortener
  - Advanced Kubernetes
    - Custom controllers, Operator pattern
    - Practice: Build a simple operator

Phase 2: Intermediate (Weeks 5-8)
  - Technical Leadership
    - Architecture decision records
    - Technical specification writing
  - Performance Engineering
    - Profiling, optimization, load testing

Phase 3: Advanced (Weeks 9-12)
  - Platform Engineering
    - Internal developer platform design
    - Golden path patterns
  - Mentoring and Interviewing

Estimated commitment: 8-10 hours/week
Target completion: 12 weeks
```

---

## Section 12: Predictive Intelligence Engine

### Prediction Architecture

Design Principle:
- Deterministic/statistical models FIRST
- AI enrichment SECOND (for narrative, not prediction)
- All predictions must have explainable components
- All predictions must include confidence intervals

```
| Method              | When Used                 | Model Type     |
|---------------------|---------------------------|----------------|
| Logistic Regression | N >= 30 samples           | Statistical    |
| Naive Bayes         | N >= 10, categorical       | Statistical    |
| Decision Tree       | N >= 50, interpretability | ML             |
| Random Forest       | N >= 100, accuracy priority| ML             |
| Baseline Rate       | N < 10                    | Heuristic      |
| Market Average      | N = 0                     | Fallback       |
```

### Prediction Models

| Prediction | Features | Method | Output |
|---|---|---|---|
| Interview Probability | ATS score, role match, company response rate, past rate, resume age, timing | Logistic regression or baseline rate | P(interview) 0-100%, CI |
| Offer Probability | Round reached, feedback score, company offer rate, role offer rate, user success rate | Logistic regression or baseline rate | P(offer) 0-100%, CI |
| Resume Success | ATS score percentile, keyword coverage, section scores, resume age, role+industry match | Weighted composite + logistic | P(success) 0-100%, drivers |
| Company Response Prob. | Historic response rate, industry avg, user ATS for this type, company size | Baseline rate x user factor | P(response within N days) |
| Career Growth Opp. | Skill growth rate, interview success trend, role progression, prestige trend | Composite score (deterministic) | Growth potential 0-100 |

### Interview Probability Algorithm

```
P(interview | application) = base_rate x role_factor x company_factor x score_factor x resume_factor

Where:
  base_rate = user's overall interview rate
    (if N < 10: use 0.15 market average)

  role_factor = user_interview_rate_for_role / user_overall_rate
    (if N < 5: use 1.0)

  company_factor = company_interview_rate / industry_avg
    (if no data: use 1.0)

  score_factor = sigmoid((ats_score - 75) / 10)
    (at ATS=75: 0.5, at ATS=85: 0.73, at ATS=95: 0.88)

  resume_factor = resume_interview_rate / best_resume_rate
    (if only one version: use 1.0)

Confidence:
  High (N >= 30): +/-5%  |  Medium (N >= 10): +/-10%  |  Low (N < 10): +/-20%
```

### Offer Probability Algorithm

```
P(offer | interview) = base_rate x round_factor x feedback_factor x company_factor

Where:
  base_rate = user's interview->offer rate
    (if N < 5: use 0.20 market average)

  round_factor = stage multiplier
    (round 1: 0.3, round 2: 0.5, round 3: 0.7, round 4+: 0.9)

  feedback_factor = positive_feedback / total_feedback
    (if none: use 1.0)

  company_factor = company_offers / company_interviews
    (if no data: use industry avg)

P(offer) = min(combined, 0.95)
```

### Architecture

```
Pre-computation (daily batch):
  - Update base_rates, role_factors, company_factors
  - Refit logistic regression if N crossed thresholds
  - Store coefficients and performance metrics

On-demand (per application or per recommendation):
  - Load pre-computed factors
  - Compute using deterministic formula
  - Look up confidence from sample size table
  - Return prediction + confidence + factor breakdown

Validation (weekly batch):
  - Compare predictions to actual outcomes
  - Compute MAPE, calibration curves
  - Alert if accuracy drops below threshold
  - Recalibrate if needed

Materialized Views:
  mv_prediction_base_rates, mv_prediction_factors,
  mv_prediction_accuracy, mv_prediction_calibration
```

---

## Section 13: AI Enrichment Engine

### Architecture

Role: AI enriches, never decides.
All analytics, insights, and recommendations are deterministic first.
AI adds narrative, summarization, and pattern detection.

```
Enrichment Type        | Input                        | Output
-----------------------|------------------------------|-----------------------
Insight Summary        | Metric deltas, trends,       | 2-3 sentence NL
                       | comparison data              |
-----------------------|------------------------------|-----------------------
Trend Detection        | Time-series metrics (90d)    | Trend labels:
                       |                              | accelerating, declining
                       |                              | cyclical, stable
-----------------------|------------------------------|-----------------------
Recommendation         | Deterministic recommendations| "Why this matters"
Narrative              | + user profile + market data | context
-----------------------|------------------------------|-----------------------
Career Analysis        | Full profile + trajectory   | Career narrative,
                       | + comparative market data    | strengths, growth areas
-----------------------|------------------------------|-----------------------
Skill Classification   | Raw skill text              | Normalized name + category
-----------------------|------------------------------|-----------------------
Company Sentiment      | Interview feedback text     | Sentiment score + themes
```

### Enrichment Pipeline

```
For every enrichment call:

1. Check threshold eligibility
   - Sufficient data (N >= minimum)?
   - Enrichment enabled for this user?
   - Daily quota not exceeded?
   (If any fails -> return deterministic-only)

2. Assemble context (deterministic, no PII)
   - Metric values, deltas, trends
   - Rankings, distributions
   - Role, level (no name, email, etc.)

3. Select model:
   - Simple summarization: llama3.1:8b (fast)
   - Complex analysis: qwen2.5:32b (quality)
   - Career narrative: qwen2.5:32b

4. Execute with structured output (JSON schema)
   - Include confidence self-assessment in prompt

5. Validate output:
   - Parse JSON, validate schema
   - Check confidence >= 0.70 threshold
   - Check for hallucination
   - Retry once on validation failure

6. Apply threshold:
   - >= 0.70: include enrichment
   - < 0.70: fall back to deterministic

7. Record: log to llm_responses table
   - Enrichment is always supplemental, never primary

Confidence Thresholds:
| Enrichment Type      | Min Conf | Retry | Fallback        |
|----------------------|----------|-------|-----------------|
| Insight Summary      | 0.70     | 1x    | Deterministic   |
| Trend Detection      | 0.65     | No    | Statistical     |
| Recommendation Narr. | 0.75     | 1x    | Deterministic   |
| Career Analysis      | 0.80     | 2x    | Human note      |
| Skill Classification | 0.85     | 1x    | Rule-based      |
| Company Sentiment    | 0.70     | No    | Keyword-based   |
```

### Integration Points

```
Insights Generator:
  1. Rule-based: "Your interview conversion dropped 15% this month."
  2. AI: "This may be because you applied to more senior roles (Staff+)
     where competition is higher. Consider strengthening system design."
  3. Combined: rule + AI (if confidence >= 0.70)

Trend Detector:
  1. Statistical: slope = +2.3 apps/week, R2 = 0.87
  2. AI: "Your velocity is steadily increasing. 11 apps/week vs 7 last month."
  3. Combined: statistical + AI descriptive

Recommendation Narrative:
  1. Deterministic: "Learn Kubernetes - 60% of target roles require it."
  2. AI: "K8s is #1 requested in platform engineering. Candidates with it
     get 40% more interviews. Basic proficiency in 4-6 weeks."
  3. Combined: deterministic + AI context
```

---

## Section 14: Dashboard Architecture

### Dashboard Architecture

```
Data Flow:

Materialized Views ----> Redis Cache (TTL: 15min)
     |                       |
     |                       +---> Superset (SQL query -> cache)
     |                       +---> Metabase (SQL query -> cache)
     |                       +---> FastAPI REST (JSON API)
     |
     +---> DuckDB (analytical exports) -> Ad-hoc analysis

Dashboard Definitions:

| Dashboard          | Data Sources          | Update  | Consumer  |
|--------------------|-----------------------|---------|-----------|
| Career Dashboard   | All analytics MV      | Daily   | Superset  |
| Resume Dashboard   | Resume + ATS MV       | Per-ver | Superset  |
| App Dashboard      | Application + Company | Daily   | Superset  |
| Interview Dashboard| Interview + Feedback  | Weekly  | Superset  |
| Learning Dashboard | Skill + Gap + Rec     | Weekly  | Metabase  |
```

### Dashboard Specifications

**Career Dashboard:**
| Section | Content | Source |
|---|---|---|
| Overview | KPIs: total apps, interviews, offers | mv_apps_monthly, mv_interviews_monthly |
| App Trend | 90-day velocity chart (daily, 7d MA) | mv_applications_velocity |
| Funnel | App -> Screen -> Interview -> Offer -> Accept | mv_interviews_funnel |
| Int. Rate Trend | Monthly interview rate chart | mv_interviews_monthly |
| ATS Trend | Monthly avg ATS line chart | mv_ats_score_trends |
| Top Skills | Interview-driving + missing (top 10) | mv_skill_impact, mv_skill_gap |
| Insights | 5 most recent high-confidence | Insights table |
| Recommendations | Top 5 active | mv_recommendations_active |

**Resume Dashboard:**
| Section | Content | Source |
|---|---|---|
| Versions | Version list with ATS stats | mv_resume_performance_by_version |
| ATS Distribution | Histogram of all ATS scores | mv_ats_score_distribution |
| Score vs Interview | Scatter: ATS vs interview outcome | mv_ats_score_vs_interview |
| Keyword Perf. | Top/bottom keywords by impact | mv_keyword_performance |
| Section Perf. | Per-section ATS contribution | ATS evaluation detail |
| Version Compare | Side-by-side v1 vs v2 vs v3 | mv_resume_performance_by_version |

**Application Dashboard:**
| Section | Content | Source |
|---|---|---|
| Volume | Daily app count (30-day) | mv_applications_daily |
| Pipeline | Current apps by stage | mv_applications_funnel |
| By Role | App count + interview rate by role | mv_applications_by_role |
| By Company | App count + response rate | mv_company_performance |
| Response Times | Distribution of response times | mv_company_response_times |
| Source Perf. | Interview rate by source | mv_applications_by_source |

**Interview Dashboard:**
| Section | Content | Source |
|---|---|---|
| Summary | Total by round type, role | mv_interviews_monthly |
| Funnel | Round-by-round completion rates | mv_interviews_funnel |
| By Resume | Rate per resume version | mv_interviews_by_resume |
| By ATS Score | Rate by score bin | mv_interviews_by_ats_bin |
| Feedback | Sentiment trend, themes | Feedback analysis |
| Success Rate | Offer rate by role, company, round | mv_interviews_by_role |

**Learning Dashboard:**
| Section | Content | Source |
|---|---|---|
| Skill Gap | Required vs possessed by category | mv_skill_gap |
| Skill Demand | Trending skills (up/down) | mv_skill_trends |
| Learning Plan | Current plan progress | Learning plan table |
| Recommended Skills | Top skills with ROI | Skill recommender |
| Weaknesses | Weakness profile from feedback | Weakness analysis |
| Tech Recommendations | Tech to learn ranked by impact | Technology recommender |

---

## Section 15: Reporting Engine

### Report Architecture

```
Report Structure:

Metadata:
  - report_type: weekly | monthly | career | performance | growth
  - period: {start_date, end_date}
  - generated_at: timestamp
  - user_id: UUID

Sections:
  - Executive Summary (AI-enriched, 2-3 paragraphs)
  - Key Metrics (table of top KPIs with deltas)
  - Performance Analysis (charts + commentary)
  - Insights (top 5 rule-based + top 3 AI-enriched)
  - Recommendations (top 5 by category)
  - Trend Analysis (30/60/90 day trends with direction)
  - Action Items (prioritized next steps)

Format:
  - HTML (email-ready)
  - PDF (downloadable)
  - JSON (API-consumable)
```

### Report Types

| Report | Frequency | Content | AI Enrichment |
|---|---|---|---|
| Weekly Digest | Weekly (Mon) | Last week apps, interviews, changes, top insight, quick stats | Summary paragraph |
| Monthly Report | Monthly (1st) | Full KPIs, trends, insights, recs, comparison to previous | Exec summary, trend analysis |
| Career Report | Quarterly | Trajectory, skill growth, role progression, market position, strategy | Career narrative, market analysis |
| Performance Report | On-demand | Deep dive into any metric with context | Deep analysis section |
| Growth Report | Monthly | Skill acquisition, learning milestones, interview improvement | Learning narrative |

### Report Generation Flow

```
1. Trigger: scheduled (cron) or on-demand (API)
2. Load template: select report type template + sections
3. Gather data: query MVs, insights, recommendations; compute deltas
4. Build sections: render independently (charts as base64 PNGs for email)
5. AI enrichment (optional, per section): summary, narrative; apply confidence
6. Assemble report: merge sections into final document (HTML, PDF, JSON)
7. Store + deliver: S3 (reports/{user_id}/{type}/{date}.html), events table, event bus
8. Cache: 24h TTL, invalidate on new data for this period
```

---

## Section 16: Data Warehouse Strategy

### Storage Architecture

```
Tiered Storage Strategy:

Tier 1: Hot Storage (PostgreSQL)
  Purpose: current data, dashboard queries, live analytics
  Retained: 90 days raw, 1 year daily aggregates
  Format: materialized views, aggregation tables
  Query speed: <100ms P95
  Size: ~50GB at 100k users

Tier 2: Warm Storage (DuckDB)
  Purpose: analytical queries, ad-hoc analysis, report generation
  Retained: full history (indefinite)
  Format: columnar Parquet files in S3/MinIO
  Query speed: <1s for most queries
  Size: ~200GB at 100k users, 100M apps

Tier 3: Cold Storage (S3/MinIO)
  Purpose: archived raw events, compliance, ML training data
  Retained: 7 years (configurable)
  Format: compressed JSON Lines (gzip)
  Size: ~2TB at 100k users, billions of events

V2 Path: ClickHouse
  Migrate when PostgreSQL MV performance degrades (>1s P95) or >500GB hot.
  DuckDB -> ClickHouse migration is straightforward (both columnar).
```

### Materialized Views

Complete list of all materialized views organized by domain:

**Application Analytics (8):**
mv_applications_daily, mv_applications_weekly, mv_applications_monthly,
mv_applications_velocity, mv_applications_by_role, mv_applications_by_company,
mv_applications_by_resume, mv_applications_funnel

**Interview Analytics (8):**
mv_interviews_daily, mv_interviews_weekly, mv_interviews_monthly,
mv_interviews_funnel, mv_interviews_by_resume, mv_interviews_by_role,
mv_interviews_by_ats_bin, mv_interviews_velocity

**Resume & ATS (12):**
mv_resume_performance_by_version, mv_resume_performance_by_role,
mv_keyword_performance, mv_resume_score_distribution, mv_resume_conversion_funnel,
mv_ats_score_distribution, mv_ats_score_trends, mv_ats_score_by_role,
mv_ats_score_vs_interview, mv_ats_score_vs_offer,
mv_ats_optimization_effectiveness, mv_ats_thresholds

**Company Intelligence (6):**
mv_company_performance, mv_company_response_times, mv_company_industry_metrics,
mv_company_technology_trends, mv_company_size_metrics, mv_company_rankings

**Skill Intelligence (6):**
mv_skill_demand, mv_skill_impact, mv_skill_gap,
mv_skill_trends, mv_skill_clusters, mv_skill_role_relevance

**Recommendations & Predictions (6):**
mv_recommendations_active, mv_recommendations_history,
mv_prediction_base_rates, mv_prediction_factors,
mv_prediction_accuracy, mv_prediction_calibration

### Refresh Strategy

```
Hourly:
  REFRESH MV CONCURRENTLY mv_applications_daily (affected partitions)
  REFRESH MV CONCURRENTLY mv_applications_velocity
  REFRESH MV CONCURRENTLY mv_interviews_velocity

Every 6 hours:
  REFRESH MV CONCURRENTLY mv_company_performance
  REFRESH MV CONCURRENTLY mv_skill_impact
  REFRESH MV CONCURRENTLY mv_keyword_performance
  REFRESH MV CONCURRENTLY mv_ats_score_vs_interview

Daily (midnight):
  REFRESH ALL materialized views CONCURRENTLY
  Rebuild daily aggregation tables
  Export daily Parquet to S3 (for DuckDB)
  Archive events >90 days to S3 cold storage
  Run data quality checks
  Generate insights batch (rule-based)

Weekly (Sunday):
  Recompute predictive model coefficients
  Regenerate insights (including AI enrichment batch)
  Regenerate recommendations
  Run prediction validation
  Generate weekly reports

Monthly (1st):
  Generate monthly reports
  Rebuild quarterly rollups
  Run full data quality audit
  Export full monthly snapshot to DuckDB
  Prune expired data
```

---

## Section 17: Observability

### Analytics Pipeline Health

| Metric | Type | Alert Threshold |
|---|---|---|
| Data ingestion latency (event->fact) | Gauge | >60s warning, >300s critical |
| MV refresh duration | Gauge | >15min warning, >30min critical |
| MV staleness (last refresh) | Gauge | >24h warning, >48h critical |
| Event processing error rate | Counter | >1% warning, >5% critical |
| Data quality check failures | Gauge | Any -> critical |
| Dashboard query latency | Histogram | P95 >1s warning, >5s critical |
| Report generation time | Gauge | >60s warning, >300s critical |
| Cache hit ratio (Redis) | Gauge | <0.5 warning, <0.2 critical |

### Insight & Recommendation Metrics

| Metric | Type | Alert Threshold |
|---|---|---|
| Insight accuracy (user feedback) | Gauge | <80% warning, <60% critical |
| Insight generation rate | Counter | Sudden drop -> warning |
| Recommendation relevance (adoption) | Gauge | <70% warning, <50% critical |
| Recommendations delivered/period | Counter | Track volume |
| AI enrichment avg confidence | Gauge | <0.65 warning, <0.50 critical |
| AI enrichment rate (enriched/attempted)| Gauge | <50% warning, <25% critical |

### Prediction Metrics

| Metric | Type | Alert Threshold |
|---|---|---|
| Prediction MAPE (overall) | Gauge | >30% warning, >50% critical |
| Interview probability MAPE | Gauge | >40% per model warning |
| Offer probability MAPE | Gauge | >40% warning, >50% critical |
| Prediction calibration (Brier score) | Gauge | >0.15 warning, >0.25 critical |
| Model staleness (days since refit) | Gauge | >30d warning |

---

## Section 18: Testing Strategy

### Testing Methodology

**1. Analytics Accuracy Tests**
Method: Seed known data, run calculator, compare to hand-computed expected values. Test edge cases: empty data, single record, max values, DST transitions, leap years. Coverage: every metric (Sections 4-9).

**2. Aggregation Accuracy Tests**
Method: Seed events across time boundaries. Verify hourly->daily->weekly->monthly rollups. Verify dimension rollups. Test CONCURRENTLY refresh behavior. Coverage: every aggregation level.

**3. Insight Quality Tests**
Method: Define expected insights for given patterns. Seed data that triggers each rule. Verify correct insight with correct severity. Test no false positives. Coverage: every insight rule.

**4. Recommendation Accuracy Tests**
Method: Seed known profile + data. Run recommender. Verify top N results match expected. Test thresholds and score computation. Coverage: every recommendation type.

**5. Prediction Accuracy Tests**
Method: Hold out 20% test set. Run predictions. Compute MAPE, calibration curve, Brier score. Compare against baseline (market average). Verify confidence intervals contain actual rate.

**6. Regression Tests**
Method: Run full suite against current code. Compare to stored baseline. Alert on: metric change >5%, insight count change, prediction MAPE increase. CI pipeline integration.

**7. Integration Tests**
Method: Publish test events. Wait for aggregation. Query MVs. Query dashboard endpoints. Verify data fidelity through entire pipeline.

### Test Data Strategy

```
Synthetic Data Generation:
- 100 test users with varied profiles
- 1,000 test applications with realistic status histories
- 200 test interviews with rounds, feedback, outcomes
- 500 test ATS evaluations with scores, keywords
- 50 test resume versions
- 200 test companies with varied response patterns
- Skill profiles with known strengths and gaps

Design Patterns:
- Users with high interview rates (test insight detection)
- Users with declining performance (test trend detection)
- Users with specific skill gaps (test recommendations)
- Edge cases: zero data, single application, thousands of apps

Baseline Storage:
- analytics_test_baselines table (metadata)
- Parquet files in S3 (full result sets)
- Git LFS (CI reproducibility)
```

---

## Section 19: Scalability Review

### Storage Estimates at 100k Users

Assumptions: 100k users, 100M applications (avg 1k/user), billions of events, 10M ATS evaluations, 5M interviews, 500K resume versions.

| Table/View | Rows | Size (GB) | Growth/mo |
|---|---|---|---|
| analytics_raw_events | 2B | 500 | 15 |
| analytics_facts | 500M | 120 | 4 |
| Daily agg tables | 36.5M | 10 | 0.3 |
| Weekly agg tables | 5.2M | 2 | 0.05 |
| Monthly agg tables | 1.2M | 0.5 | 0.01 |
| Materialized views | Varies | 30 | 1 |
| Insights | 10M | 3 | 0.1 |
| Recommendations | 1M | 0.5 | 0.02 |
| Predictions | 500K | 0.2 | 0.01 |
| DuckDB Parquet | N/A | 80 | 3 |
| Redis cache | N/A | 5 (RAM) | N/A |
| S3 cold storage | N/A | 2000 | 60 |
| Total Hot (PG) | | ~200 | ~6 |
| Total Warm (DuckDB) | | ~80 | ~3 |
| Total Cold (S3) | | ~2000 | ~60 |

### Bottlenecks & Mitigations

| Bottleneck | Impact | Mitigation |
|---|---|---|
| Raw event table growth | Query degrades | Tiered: 90d hot, then cold |
| MV refresh time | Increases with data | CONCURRENTLY, partition pruning |
| Dashboard query load | Cache churn | Redis with aggressive TTLs |
| DuckDB on large Parquet | Query latency | Partition by month + user hash |
| Insight batch generation | Processing time | Parallel by user cohort |
| Recommendation recompute | Resource intensive | Weekly only, incremental |

### Performance Targets

| Operation | Target (P95) | Degraded | Critical |
|---|---|---|---|
| Dashboard page load | <500ms | >1s | >3s |
| MV refresh | <5min | >15min | >30min |
| Metric computation (daily) | <30min all | >1h | >3h |
| Insight batch generation | <1h all | >3h | >6h |
| Recommendation recompute | <2h all | >4h | >8h |
| Report generation | <30s | >60s | >300s |
| Event -> fact latency | <1s | >5s | >30s |
| Redis cache hit ratio | >0.80 | <0.50 | <0.20 |

### V2 Scaling Path

```
100k -> 1M Users:
1. Move from PostgreSQL MVs to ClickHouse
   - ClickHouse has 10-100x faster aggregation queries
   - Built-in materialized views with real-time updates
   - Columnar storage optimized for analytical workloads

2. Shard by tenant group (if multi-tenant) or user hash
   - Each shard handles N users independently
   - Aggregation queries run in parallel across shards

3. Replace Redis with Redis Cluster
   - Distribute cache across multiple nodes
   - Higher throughput for dashboard queries

4. Tier DuckDB -> ClickHouse for warm storage
   - ClickHouse replaces DuckDB for analytical queries
   - DuckDB remains for local ad-hoc analysis

5. Batch processing -> streaming (Kafka)
   - Kafka replaces batch exports for real-time analytics
   - ClickHouse Kafka engine consumes directly from topics
```

---

## Section 20: Open Source Tooling

### Tool Comparison

| Tool | Category | Strengths | Weaknesses | When to Use |
|---|---|---|---|---|
| PostgreSQL | Primary DB | MVCC, MVs, extensions, mature | Not columnar, slower for analytical queries >100GB | Primary data store, materialized views, hot tier |
| DuckDB | Analytical DB | Embeddable, columnar, Parquet-native, fast single-node | No server mode, no user mgmt, single-node | Ad-hoc analytics, report gen, warm tier queries |
| ClickHouse | Analytical DB | Real-time aggregations, 10-100x faster than PG for analytics, columnar | Operational complexity, less mature tooling | V2: replace PG MVs for analytics at scale |
| Redis | Cache | Sub-ms latency, TTL, data structures | RAM-bound, no persistence needed for cache | Dashboard hot data cache, session cache |
| Apache Superset | Dashboards | Rich visualizations, SQL-native, RBAC, scheduling | Heavier than Metabase, requires more setup | Rich dashboards, career/app/interview dashboards |
| Metabase | Dashboards | Simple setup, self-service, great UX | Less powerful visualizations than Superset | Learning dashboard, self-service analytics |
| Ollama | AI | Self-hosted, no API costs, wide model support | Slower than cloud APIs, GPU-dependent | AI enrichment (Section 13) |

### Recommended Stack (V1)

```
PostgreSQL 16          -- Primary data store, materialized views
DuckDB                 -- Analytical queries, report generation
Redis 7                -- Dashboard cache, session cache
Apache Superset        -- Rich dashboards (career, app, interview, resume)
Metabase               -- Self-service analytics, learning dashboard
Ollama                 -- AI enrichment (llama3.1:8b, qwen2.5:32b)
MinIO/S3               -- Cold storage, report storage, Parquet export
n8n                    -- Pipeline scheduling (cron alternative)
```

### Recommended Stack (V2)

```
PostgreSQL 16          -- Primary data store (non-analytical)
ClickHouse             -- Analytical storage, real-time aggregations
Redis Cluster          -- Distributed dashboard cache
Apache Superset        -- All dashboards (replaces Metabase at scale)
Apache Kafka           -- Event streaming for real-time analytics
Ollama                 -- AI enrichment
MinIO/S3               -- Cold storage, Parquet export
Apache Airflow         -- Pipeline orchestration (replaces n8n at scale)
```

---

## Section 21: Final Recommendations

### Architecture Decisions

| Decision | Rationale |
|---|---|
| Deterministic first, AI second | Ensures analytics work without AI dependency. AI is enrichment only. |
| Materialized views as primary query layer | Pre-computed aggregates provide <100ms dashboard queries. No table scans. |
| Tiered storage (PG -> DuckDB -> S3) | Cost-effective: hot data in RAM/SSD, warm in columnar, cold in object storage. |
| Metrics as code (MetricCalculator classes) | Testable, versionable, debuggable. Each metric is a single responsibility. |
| Insights as rule engine | Rules are deterministic, testable, transparent. AI adds narrative, not logic. |
| Recommendations as scoring functions | Score = Impact x Feasibility x Confidence. Fully explainable. |
| Predictions as deterministic formulas + logistic regression | Simple, interpretable, calibratable. AI does not predict. |
| DuckDB over ClickHouse for V1 | DuckDB is embeddable, zero-infrastructure. ClickHouse adds operational complexity. |

### Risk Assessment

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Insight accuracy degrades over time | Medium | High | User feedback loop, periodic retraining of thresholds |
| Materialized views become stale | Low | Medium | Monitoring staleness, CONCURRENTLY refresh, alerts |
| DuckDB file size grows unbounded | Low | Low | Retention policy, S3 archival at 90 days |
| AI enrichment costs (GPU) increase | Medium | Medium | Strict confidence thresholds, rate limits, model selection |
| Prediction models become inaccurate | Medium | Medium | Weekly validation, automatic recalibration, fallback to baseline |
| Dashboard query performance degrades | Low | High | Redis cache, query optimization, ClickHouse migration path |
| Data quality issues from event sources | Medium | High | Validation at ingestion, anomaly detection, data quality checks |
| Pipeline execution time grows with users | Medium | Medium | Parallel execution, user cohorting, ClickHouse V2 path |

### Production Checklist

**Pre-deployment:**
- [ ] All materialized views defined and tested with realistic data volumes
- [ ] Metric calculators tested against hand-computed values
- [ ] Insight rules verified with synthetic data
- [ ] Recommendation algorithms validated with known profiles
- [ ] Prediction models calibrated against holdout datasets
- [ ] Redis cache warm-up strategy implemented
- [ ] DuckDB export pipeline tested end-to-end
- [ ] Dashboard data sources configured in Superset/Metabase
- [ ] AI enrichment confidence thresholds validated
- [ ] Event ingestion pipeline tested at expected throughput

**Monitoring (post-deployment):**
- [ ] Dashboard response time P95 < 500ms
- [ ] MV refresh time < 5min for all views
- [ ] Event processing latency < 1s P95
- [ ] Cache hit ratio > 0.80
- [ ] Insight accuracy (user feedback) > 80%
- [ ] Prediction MAPE < 30%
- [ ] AI enrichment rate > 50%
- [ ] No data quality check failures

**Capacity Planning:**
- [ ] PostgreSQL storage at 60% of provisioned (trigger scale at 80%)
- [ ] DuckDB Parquet storage monitored monthly
- [ ] Redis memory usage below 75%
- [ ] GPU utilization for Ollama enrichment < 80%
- [ ] Report generation time < 30s P95

### Future Improvements

| Improvement | When | Impact |
|---|---|---|
| ClickHouse migration | PostgreSQL >500GB or MV refresh >15min | 10-100x query speed improvement |
| Real-time enrichment with streaming Kafka | Event volume >1000/second | Sub-second analytics updates |
| ML model for predictions (XGBoost/LightGBM) | N > 10,000 per prediction type | 5-10% prediction accuracy improvement |
| Automated A/B testing for insights | Insight rules > 50 | Data-driven insight optimization |
| Natural language queries on analytics | Superset + LLM integration | Democratized analytics access |
| Anomaly detection on user metrics | Production data patterns established | Proactive alerting on performance changes |
| Multi-tenant analytics isolation | >1 tenant on platform | Tenant-specific aggregations and MVs |
| Automated insight rule discovery | >6 months production data | ML-generated insight patterns |
| Cross-user anonymized benchmarks | >10k users with sufficient data | Comparative analytics ("you vs peers") |
| Reinforcement learning for recommendations | >1 year of user feedback data | Self-optimizing recommendation engine |
