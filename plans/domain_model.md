# Domain Model Specification
## AI-Powered Job Search Operating System

**Document Type:** Domain Model Specification  
**Classification:** Architecture — Pre-Implementation  
**Version:** 1.0  
**Status:** Canonical Reference

---

## Table of Contents

1. [System Overview](#1-system-overview)
2. [Core Business Capabilities](#2-core-business-capabilities)
3. [Domain Breakdown](#3-domain-breakdown)
4. [Entity Identification](#4-entity-identification)
5. [Domain Relationships](#5-domain-relationships)
6. [Lifecycle Modeling](#6-lifecycle-modeling)
7. [Business Rules](#7-business-rules)
8. [Event Modeling](#8-event-modeling)
9. [Future AI Agent Design](#9-future-ai-agent-design)
10. [Future RAG Design](#10-future-rag-design)
11. [Mermaid Diagrams](#11-mermaid-diagrams)
12. [Final Architecture Recommendations](#12-final-architecture-recommendations)

---

## 1. System Overview

### 1.1 What This System Is

The Job Search Operating System (JSOS) is an AI-powered platform that manages the complete job search lifecycle on behalf of a user. It is not a job board. It is not a resume builder. It is an autonomous system that performs the cognitive and operational work of a job search: finding opportunities, evaluating fit, preparing materials, submitting applications, and learning from outcomes.

The system operates as a continuous loop — discovering jobs, evaluating them against the user's profile, generating optimized application materials, tracking the application through the hiring process, and feeding outcomes back into the system to improve future performance.

### 1.2 Who Uses It

In V1, the system supports a single user with full administrative control. The architecture is designed from the outset for future SaaS expansion supporting thousands of users, each with complete data isolation.

### 1.3 The Problem It Solves

A modern job search involves:
- Monitoring dozens of job boards daily
- Writing tailored resumes for each role
- Passing automated ATS filters before a human ever sees the application
- Tracking applications across dozens of companies
- Preparing for interviews by researching companies and roles
- Analyzing what's working and what isn't

Each of these tasks is cognitive, repetitive, and time-consuming. This system automates all of them. The human's job becomes: review, approve, and decide. Everything else is delegated to the system.

### 1.4 Design Philosophy

**Data before workflows.** The domain model comes before agents, prompts, or automation. Every AI action produces data that is stored, versioned, and auditable. No workflow runs without a corresponding data record.

**Append-only for intelligence.** Every evaluation, every agent run, every LLM response is preserved. The system learns from history. Deleting history destroys the feedback loop.

**Human in the loop by default.** Until explicitly configured otherwise, every AI-generated artifact requires human review before action. The system advises. The human decides.

---

## 2. Core Business Capabilities

The system has ten core capabilities. These are the fundamental things the platform must do, independent of technology or implementation.

### Capability 1: Job Discovery
Continuously find job postings from external sources that match the user's criteria. De-duplicate, clean, and store them.

### Capability 2: Job-Profile Matching
Evaluate each discovered job against the user's profile, skills, experience, and preferences. Score the fit and surface the most relevant opportunities.

### Capability 3: Resume Management
Maintain one or more authoritative master resumes. Track every version of every resume ever generated.

### Capability 4: Resume Tailoring
Generate a customized version of the user's resume for a specific job. Preserve honesty — no fabrications. Emphasize what matches the job description.

### Capability 5: ATS Evaluation
Score the tailored resume against the job description using ATS simulation. Identify missing keywords, format issues, and relevance gaps.

### Capability 6: Iterative Optimization
If the ATS score is below the threshold, generate an improved resume and re-evaluate. Repeat until the score is acceptable or the maximum iteration count is reached.

### Capability 7: Application Tracking
Record every application submitted. Track the status through every stage of the hiring funnel. Preserve the complete event history.

### Capability 8: Interview Intelligence
Once an interview process begins, provide company research and preparation materials. Track every round, its outcome, and the feedback.

### Capability 9: AI Observability
Record every AI agent execution and every LLM call. Track inputs, outputs, costs, latency, and errors. Make the AI layer fully auditable.

### Capability 10: Analytics and Learning
Aggregate performance metrics. Identify what is working — which resumes get callbacks, which keywords convert, which companies respond. Feed this intelligence back into future decisions.

---

## 3. Domain Breakdown

The system is organized into nine bounded contexts. Each domain owns its data, its rules, and its logic. No domain reaches into another domain's data directly. Communication between domains happens through domain events.

---

### Domain 1: Identity Domain

**Purpose:** Manages who is using the system, their authentication state, professional profile, and behavioral preferences.

**Responsibilities:**
- Register and authenticate users
- Store professional profile information used for matching and tailoring
- Store behavioral preferences that control automation thresholds and notification behavior
- Manage account state (active, suspended, verified)

**Business Rules:**
- Every other domain entity must be owned by a user. No orphaned data.
- A user's email is the unique identity key. It cannot be changed without re-verification.
- The professional profile is optional but degrades system quality if empty. The system should prompt users to complete it.
- Auto-apply preferences are disabled by default and require explicit enablement.
- Salary preferences and company blacklists are respected by all downstream domains.

**Future Expansion:**
- Organization accounts for team job searches (recruiter mode)
- OAuth login with LinkedIn for profile auto-population
- Role-based access control for team members
- SaaS billing integration tied to the user identity
- Multi-workspace support (personal vs. contract job search)

---

### Domain 2: Resume Domain

**Purpose:** Manages the complete lifecycle of all resume content — from the user's original master resume to every AI-tailored version generated for specific jobs.

**Responsibilities:**
- Store and version master resumes (human-authored)
- Parse and structure resume content for AI processing
- Store every AI-generated resume version with full lineage
- Manage file storage references for PDF and document files
- Bridge to the vector database for future semantic search

**Business Rules:**
- A master resume is never automatically modified by the system. It is always the user's canonical document.
- A resume version is always derived from exactly one master resume.
- A resume version intended for a specific job is linked to exactly one job.
- Version numbering is scoped to the (master resume, job) pair — not globally.
- A resume version cannot be used for an application until it has been approved (either by the user or, in auto-approve mode, by crossing the ATS threshold).
- Resume content must be stored in both structured JSON (for AI editing) and markdown (for human display).
- File references are pointers to S3 — the domain stores the key, not the file.

**Future Expansion:**
- Resume quality scoring independent of any specific job
- Resume gap analysis against career goals
- Resume parsing from uploaded documents (PDF/DOCX → structured JSON)
- Multi-language resume support
- Skills graph generation from resume content

---

### Domain 3: Job Domain

**Purpose:** Manages the discovery, storage, classification, and matching of external job postings.

**Responsibilities:**
- Store job postings collected from external sources
- De-duplicate jobs across sources
- Classify jobs by source, role level, work mode, tech stack, and company
- Match jobs against a user's profile and produce a match score
- Track the lifecycle of each job (active, expired, filled)

**Business Rules:**
- A job is considered a duplicate if it comes from the same source with the same external ID for the same user. Duplicates are marked, not deleted.
- A job with no external ID (manually entered) is always treated as unique.
- Job match analysis requires a user profile with at least a target role defined.
- Match score is calculated against a specific master resume. One job can have multiple match scores if the user has multiple master resumes.
- A job's description must be stored in both raw (original) and cleaned (markdown) form. AI processing always uses the cleaned form.
- Jobs are never hard-deleted. Expired or filled jobs are marked with status, preserved for analytics.

**Future Expansion:**
- Salary intelligence (compare offered salary to market rates)
- Company relationship graph (avoid previously-rejected companies)
- Job trend analysis (which skills are in demand)
- Job similarity clustering (find related roles)
- Semantic job search using vector embeddings

---

### Domain 4: ATS Domain

**Purpose:** Manages the AI-driven evaluation of resumes against job descriptions, and the iterative optimization loop that improves resume quality until a target score is reached.

**Responsibilities:**
- Evaluate a specific resume version against a specific job description
- Produce quantitative scores (overall, keyword match, format, relevance)
- Produce qualitative analysis (strengths, weaknesses, recommendations)
- Manage the optimization loop (generate → score → compare → improve → repeat)
- Track the history of every evaluation and every optimization run

**Business Rules:**
- An ATS evaluation always belongs to exactly one (resume version, job) pair.
- An ATS evaluation is immutable once created. It is never updated. If re-evaluated, a new row is created.
- An optimization run has a maximum iteration count (default: 3). After this limit, the run stops regardless of score. This prevents infinite loops between AI agents.
- An optimization run has a configurable target score (default: 85/100). The run is considered successful when this score is reached.
- Only the final resume version from a completed optimization run can be marked as the "winner" and made eligible for application.
- The ATS score stored on a resume version is a denormalized snapshot. The canonical score lives in the evaluation record.
- An optimization run that produces no evaluations (due to errors) is marked as failed.

**Future Expansion:**
- Real ATS simulation per company (Greenhouse, Lever, Workday have different parsers)
- Human expert scoring alongside AI scoring
- Score explanation in plain language for the candidate
- Industry-specific keyword libraries
- Format compliance checking (tables, columns, fonts)

---

### Domain 5: Application Domain

**Purpose:** Tracks every job application from first expression of interest through final outcome, with a complete immutable event history.

**Responsibilities:**
- Record every application submitted
- Track the current status of each application
- Maintain a complete, immutable event log of every status change and action
- Enforce valid status transitions
- Record submission metadata (when, how, via what channel)

**Business Rules:**
- A user can only have one application per job. There is no concept of "re-applying" in V1 — the existing application is updated.
- An application cannot be created without a valid job record.
- An application cannot move to "Applied" without a resume version being attached.
- The ATS score at the time of submission must be captured and frozen — it cannot change after submission even if the resume is later re-evaluated.
- Every status change must produce an application event. The event log is the authoritative record of what happened and when.
- The application event log is append-only. Events are never updated or deleted.
- An application that reaches "Rejected" or "Withdrawn" cannot be re-activated (a new application must be created).
- Applications in "Saved" or "Ready" state have not been submitted and therefore have no applied_at timestamp.

**Future Expansion:**
- Automated follow-up scheduling
- Cover letter generation and version tracking
- Application portal integrations (Greenhouse, Lever apply-by-API)
- Communication log (emails sent/received per application)
- Multi-submission tracking (same job, different applications via referral vs. portal)

---

### Domain 6: Interview Domain

**Purpose:** Tracks the complete interview process for each application that progresses past the application stage, including every round, the AI-generated preparation materials, and the post-round feedback.

**Responsibilities:**
- Create and maintain an interview record when an application enters an interview state
- Track every interview round (type, scheduling, outcome)
- Store AI-generated company research
- Store AI-generated interview preparation materials
- Record post-round feedback and ratings

**Business Rules:**
- An interview process belongs to exactly one application. An application can have at most one interview process.
- An interview process is created when an application moves to "Screening" status. It is not created at the "Applied" stage.
- An interview round cannot be completed without a status and outcome recorded.
- Interview feedback is the candidate's own self-assessment and any recruiter-provided notes. It is subjective and stored separately from the objective round data.
- Company research and interview prep are AI-generated and are attached to the interview (not the individual round), because they apply to the entire process.
- Interview rounds are ordered by round_number. They must be created in order (round 2 cannot be created before round 1 is scheduled).

**Future Expansion:**
- Integration with calendar APIs for scheduling
- Automated interview note-taking from meeting transcripts
- Question bank from community-sourced data (Glassdoor, Reddit)
- Offer negotiation tracking and guidance
- Post-offer decision support (compare offers side by side)

---

### Domain 7: AI Domain

**Purpose:** Provides complete observability and auditability for every AI operation in the system. Every agent execution and every LLM call is recorded with its full context, cost, and outcome.

**Responsibilities:**
- Record every agent execution (input, output, status, timing, cost)
- Record every individual LLM API call (prompts, response, tokens, cost)
- Manage the prompt template library with versioning
- Track agent errors and retries
- Enable cost attribution per feature and per user

**Business Rules:**
- Every agent run must be created in "Pending" state before execution begins. The record exists before the work starts.
- An agent run's status must always reflect actual execution state. It must not be marked "Completed" until all LLM calls it triggered have completed.
- An LLM response is always linked to the agent run that triggered it (or recorded standalone if triggered directly).
- Prompt templates are versioned. When a prompt is improved, the version number is incremented. The old version is never deleted.
- Cost tracking is mandatory. Every LLM call records its token count and calculated cost. This feeds the analytics domain.
- Agent run records are never deleted. They are the audit trail of the system's autonomous actions.
- A prompt template with is_active=False will not be used by any agent. This is the rollback mechanism.

**Future Expansion:**
- Multi-agent orchestration (one parent run spawning child runs)
- Agent performance benchmarking (which model performs best for ATS scoring?)
- Cost budgeting per user per period
- A/B testing of prompt versions with statistical significance tracking
- Tool call logging for future function-calling agents
- Agent memory and context management

---

### Domain 8: Research Domain

**Purpose:** Manages all AI-generated and human-curated knowledge about companies and roles that supports interview preparation and decision-making.

**Responsibilities:**
- Store AI-generated company research (culture, tech stack, recent news, interview process)
- Store AI-generated interview preparation materials (expected questions, suggested answers, behavioral stories)
- Support future knowledge retrieval via vector search

**Note on Domain Placement:** In V1, research data lives on the Interview entity as JSONB fields. As the system scales, this domain should be extracted as a separate bounded context with its own persistence. The domain is defined here to establish intent and future extraction points.

**Business Rules:**
- Company research is linked to an interview process. It is researched at the point an interview begins.
- Research data has a freshness timestamp. Research older than 30 days should be flagged for refresh.
- Interview prep materials are generated from: the job description, the company research, and the user's past interview feedback.
- Research data is AI-generated but should be presented to the user as potentially inaccurate and in need of verification.

**Future Expansion:**
- Persistent company profiles (research once, reuse across applications)
- Community-sourced interview intelligence (aggregated, anonymized)
- Real-time company news feeds
- Glassdoor/LinkedIn scraping for interview difficulty signals
- Offer intelligence (salary ranges, signing bonus norms per company)

---

### Domain 9: Analytics Domain

**Purpose:** Aggregates and presents intelligence about the user's job search performance, enabling data-driven decisions and eventual self-learning behavior.

**Responsibilities:**
- Pre-aggregate performance metrics by time period
- Identify patterns in what works (which resumes, keywords, companies)
- Track funnel conversion rates (found → matched → applied → interview → offer)
- Provide data to the self-learning agent for future resume improvement

**Business Rules:**
- Analytics data is derived, not authoritative. It is computed from the application, resume, and ATS domains.
- Aggregation runs on a scheduled basis (nightly for daily metrics, weekly for weekly).
- A metrics record covers exactly one time period for one user. No overlapping periods of the same type.
- The best-performing resume is determined by callback rate (applications that reached Screening or beyond / total applications using that resume).
- Response rate = (applications with at least one status change past "Applied") / (total "Applied" applications).
- Analytics data older than the user's account should not exist (no synthetic data).

**Future Expansion:**
- Predictive modeling (likelihood of callback given job, resume, and company)
- Market intelligence (how competitive is this role relative to others you're applying to?)
- Career path analysis (where are people with your background getting hired?)
- A/B testing of resume variations (did v2 outperform v1 for this type of role?)

---

## 4. Entity Identification

### 4.1 Identity Domain

#### Aggregate Root: User
**Purpose:** The root identity and access boundary for all user data in the system. Every other aggregate is owned by a user and cannot be accessed across user boundaries.

**Lifecycle:** Created on registration. Deactivated on account closure (soft delete). Never physically deleted — historical data must be preserved.

**Ownership:** Self-owned. The root of all ownership.

**Relationships:** Owns all domain entities.

---

#### Entity: UserProfile
**Purpose:** The professional data that feeds the matching and tailoring engines. Separate from authentication to keep the auth table lean and allow independent updates.

**Lifecycle:** Created after user registration (can be empty initially). Updated by the user. Read by the Job Matching Service and Resume Tailoring Service.

**Ownership:** Belongs to exactly one User. 1:1 relationship.

---

#### Entity: UserPreferences
**Purpose:** Behavioral configuration for automation. Controls ATS thresholds, auto-apply behavior, daily application limits, salary filters, and company blacklists.

**Lifecycle:** Created with default values on registration. Updated by the user. Read by every automated workflow before it acts.

**Ownership:** Belongs to exactly one User. 1:1 relationship.

---

#### Value Objects (Identity Domain):
- **Email** — Validated format, uniqueness enforced system-wide
- **SkillSet** — Ordered list of skills with optional proficiency levels
- **CareerGoal** — Target role, target seniority level, target industries
- **SalaryExpectation** — Minimum, maximum, currency, negotiability flag
- **NotificationChannel** — Type (email/webhook) + address + enabled flag

---

#### Domain Services (Identity Domain):
- **UserOnboardingService** — Orchestrates account creation, profile initialization, and preference defaults
- **ProfileCompletenessService** — Calculates profile completeness percentage; recommends missing fields

---

### 4.2 Resume Domain

#### Aggregate Root: MasterResume
**Purpose:** The user's canonical, human-authored resume. This is the source of truth for all resume content. All versions are derived from it. It is never auto-modified.

**Lifecycle:** Created when user uploads or creates a resume. Parsed by AI into structured form. Active until user archives it (soft delete). Can have multiple instances per user (e.g., one for engineering, one for management).

**Ownership:** Belongs to one User.

**Relationships:** Has many ResumeFiles. Has many ResumeVersions. Has many ATSOptimizationRuns.

---

#### Entity: ResumeFile
**Purpose:** A file storage reference for a resume (PDF, DOCX, or markdown). The actual file lives in S3; this entity holds the key and metadata.

**Lifecycle:** Created when a file is uploaded. Marked is_primary=False when superseded. Never deleted (files are retained for legal/audit reasons).

**Ownership:** Belongs to one MasterResume.

---

#### Aggregate Root: ResumeVersion
**Purpose:** An AI-generated tailored version of a master resume for a specific job. This is the artifact that gets evaluated by ATS and submitted in applications.

**Lifecycle:** Created by the Resume Tailoring Service. Evaluated by the ATS Service. Approved (automatically or manually). Used in an Application. Immutable after approval.

**Ownership:** Derived from one MasterResume. Targeted at one Job (or no job for generic versions).

**Relationships:** Has many ATSEvaluations. Has one ResumeEmbedding. Used in Applications.

---

#### Entity: ResumeEmbedding
**Purpose:** A pointer into the Qdrant vector database for a resume version. Bridges the relational world and the vector world.

**Lifecycle:** Created when a resume version is embedded. Updated when re-embedded with a different model. Points to a specific vector by Qdrant collection + point ID.

**Ownership:** Belongs to one ResumeVersion.

---

#### Value Objects (Resume Domain):
- **ResumeContent** — Markdown text + parsed JSON structure (sections: summary, experience, education, skills, projects). Immutable once set on a version.
- **ATSSnapshot** — The ATS score + threshold + pass/fail status at the moment of approval. Frozen value.
- **TailoringNotes** — AI-generated explanation of what was changed from master resume and why.
- **ParsingStatus** — Enumeration: PENDING | PROCESSING | COMPLETED | FAILED

---

#### Domain Services (Resume Domain):
- **ResumeParsingService** — Extracts structured JSON content from uploaded PDF/DOCX
- **ResumeVersioningService** — Manages version numbering scoped to (master_resume, job)
- **ResumeApprovalService** — Enforces approval rules (score threshold, human review)

---

### 4.3 Job Domain

#### Aggregate Root: Job
**Purpose:** A single job posting. The raw material of the entire workflow. Every downstream operation (tailoring, evaluating, applying) references a specific job.

**Lifecycle:** Discovered by a scraper or entered manually. Deduplicated. Matched against user profile. Transitions through active → expired/filled. Never deleted.

**Ownership:** Scoped to one User (in V1). In SaaS mode, global jobs with user-specific match records.

**Relationships:** Has many JobMatches. Has many ResumeVersions. Has many ATSEvaluations. Has one Application.

---

#### Entity: JobMatch
**Purpose:** The result of running the job matching algorithm against a user's master resume. Represents the AI's assessment of fit.

**Lifecycle:** Created by the Job Matching Agent after a job is discovered. Reviewed by the user (is_interested flag). Never modified by the system after creation — a new match replaces an old one.

**Ownership:** Belongs to one User and one Job.

---

#### Value Objects (Job Domain):
- **JobSource** — Enumeration: LINKEDIN | LEVER | GREENHOUSE | WELLFOUND | NAUKRI | INDEED | MANUAL | OTHER
- **Salary** — Minimum, maximum, currency. May be null if not disclosed.
- **Location** — City, region, country, plus WorkMode (REMOTE | ONSITE | HYBRID)
- **TechStack** — Ordered list of technologies extracted from the job description
- **MatchScore** — Numeric score 0-100 + match_reasons (why it matches) + match_gaps (what is missing). Immutable once set.
- **EmploymentType** — FULL_TIME | PART_TIME | CONTRACT | FREELANCE | INTERNSHIP | OTHER
- **RoleLevel** — JUNIOR | MID | SENIOR | STAFF | PRINCIPAL | DIRECTOR | VP | OTHER

---

#### Domain Services (Job Domain):
- **JobDeduplicationService** — Detects and marks duplicate postings before storage
- **JobClassificationService** — Extracts structured fields (tech stack, level, work mode) from raw description
- **JobMatchingService** — Computes match score between a job and a user's master resume

---

### 4.4 ATS Domain

#### Aggregate Root: ATSOptimizationRun
**Purpose:** The parent record for an iterative resume optimization session. Tracks the full loop: generate → score → improve → repeat. Owns all evaluations produced during the run.

**Lifecycle:** Created when a user (or agent) initiates an optimization for a (job, master_resume) pair. Progresses through iterations. Completes when score threshold is reached or max iterations are exhausted.

**Ownership:** Belongs to one User, references one Job and one MasterResume.

**Relationships:** Has many ATSEvaluations. References a final winning ResumeVersion.

---

#### Entity: ATSEvaluation
**Purpose:** A single evaluation of a resume version against a job description. Immutable record of the AI's assessment at one point in time.

**Lifecycle:** Created by the ATS Evaluator Agent after each resume generation. Never modified. If re-evaluated, a new evaluation is created.

**Ownership:** Belongs to one ATSOptimizationRun. References one ResumeVersion and one Job.

---

#### Value Objects (ATS Domain):
- **ATSScore** — Overall score (0-100) + sub-scores (keyword_match, format, relevance). Immutable.
- **KeywordAnalysis** — Matched keywords + missing keywords. Extracted from both resume and JD.
- **EvaluationInsight** — Strengths (list), Weaknesses (list), Recommendations (list). AI-generated, structured.
- **OptimizationTarget** — Target score + max iterations + configured threshold for this run.
- **RunStatus** — RUNNING | COMPLETED | MAX_ITERATIONS_REACHED | FAILED

---

#### Domain Services (ATS Domain):
- **ATSEvaluatorService** — Calls the LLM to evaluate a resume version against a job, returns an ATSEvaluation
- **OptimizationLoopService** — Orchestrates the generate → evaluate → decide loop with iteration tracking

---

### 4.5 Application Domain

#### Aggregate Root: Application
**Purpose:** The single authoritative record of a user's application to a specific job. Owns its complete event history.

**Lifecycle:** Created in SAVED state when a user expresses interest. Progresses through the hiring funnel. Reaches a terminal state (ACCEPTED, REJECTED, WITHDRAWN) at the end.

**Ownership:** Belongs to one User. References one Job.

**Relationships:** References one ResumeVersion. Has many ApplicationEvents. Has one Interview.

---

#### Entity: ApplicationEvent
**Purpose:** An immutable event in the life of an application. The event log is the authoritative history of what happened and when. Used for analytics (time-in-stage).

**Lifecycle:** Created on every state change, user action, or system action. Never modified. Never deleted.

**Ownership:** Belongs to one Application.

---

#### Value Objects (Application Domain):
- **ApplicationStatus** — Enumeration of all valid states (see Lifecycle section)
- **SubmissionChannel** — How the application was submitted: COMPANY_PORTAL | EMAIL | REFERRAL | LINKEDIN_EASY_APPLY | AGENT
- **ATSScoreAtApply** — The frozen ATS score at the moment of submission. A value object because it must not change after capture.
- **EventType** — STATUS_CHANGE | NOTE_ADDED | DOCUMENT_UPLOADED | FOLLOW_UP_SENT | AGENT_ACTION | SYSTEM_UPDATE

---

#### Domain Services (Application Domain):
- **ApplicationStatusTransitionService** — Enforces valid status transitions and rejects invalid ones
- **ApplicationEventRecorder** — Creates ApplicationEvent records on every state change

---

### 4.6 Interview Domain

#### Aggregate Root: Interview
**Purpose:** The complete interview process for one application. Contains all rounds, all prep materials, and all feedback.

**Lifecycle:** Created when an application moves to SCREENING. Completed when all rounds are done and an outcome is recorded. Linked to the application's outcome.

**Ownership:** Belongs to one User via the Application. 1:1 with Application.

**Relationships:** Has many InterviewRounds. Each InterviewRound has one InterviewFeedback.

---

#### Entity: InterviewRound
**Purpose:** A single interview session within a process. One company with 4 rounds = 4 InterviewRound entities.

**Lifecycle:** Created when a round is scheduled. Updated with status as it proceeds. Completed when outcome is recorded.

**Ownership:** Belongs to one Interview.

---

#### Entity: InterviewFeedback
**Purpose:** The candidate's self-assessment and any received feedback for a completed round. Subjective and qualitative.

**Lifecycle:** Created after a round is completed. Can be updated (feedback is an ongoing reflection).

**Ownership:** Belongs to one InterviewRound. 1:1 relationship.

---

#### Value Objects (Interview Domain):
- **InterviewRoundType** — RECRUITER_SCREENING | HR_ROUND | TECHNICAL_PHONE | TECHNICAL_ONSITE | CODING_CHALLENGE | SYSTEM_DESIGN | BEHAVIORAL | MANAGER_ROUND | FINAL_ROUND | OFFER_DISCUSSION | OTHER
- **InterviewOutcome** — PASSED | FAILED | PENDING | UNKNOWN
- **CompanyResearch** — Structured research: company mission, products, tech stack, culture signals, recent news, typical interview process, Glassdoor signals. AI-generated.
- **InterviewPrepKit** — Key topics + expected questions + suggested answers + behavioral stories + questions to ask. AI-generated.
- **Rating** — Integer 1-5 with label. Used for technical, communication, cultural_fit, overall ratings.

---

#### Domain Services (Interview Domain):
- **InterviewResearchService** — Orchestrates AI-based company research generation
- **InterviewPrepService** — Generates interview preparation materials from JD + company research + user history

---

### 4.7 AI Domain

#### Aggregate Root: AgentRun
**Purpose:** The execution record of one AI agent invocation. Created before execution begins. Updated as the agent works. Owns all LLM responses produced during the run.

**Lifecycle:** Created in PENDING state. Transitions to RUNNING on start. Transitions to COMPLETED, FAILED, or CANCELLED on finish.

**Ownership:** Optionally belongs to a User (system-level runs may be user-agnostic).

**Relationships:** Has many LLMResponses.

---

#### Entity: LLMResponse
**Purpose:** A single LLM API call. The atomic unit of AI computation. Stores the complete prompt/response pair for debugging, cost tracking, and prompt analysis.

**Lifecycle:** Created immediately after each LLM call completes. Never modified. Never deleted.

**Ownership:** Belongs to one AgentRun.

---

#### Entity: PromptTemplate
**Purpose:** A versioned, reusable prompt definition. The library of AI instructions.

**Lifecycle:** Created by a developer or system admin. Versioned on improvement. Retired by setting is_active=False.

**Ownership:** System-level (not user-scoped). Shared across all users and agents.

---

#### Value Objects (AI Domain):
- **AgentRunStatus** — PENDING | RUNNING | COMPLETED | FAILED | CANCELLED
- **TriggerContext** — How the run was initiated: SCHEDULED | MANUAL | EVENT | WEBHOOK | API
- **TokenUsage** — Input tokens + output tokens + cost in USD. Immutable once recorded.
- **PromptVersion** — Version number + is_active flag + category. Ensures prompt lineage is traceable.
- **LLMProvider** — OPENAI | ANTHROPIC | DEEPSEEK | GOOGLE | MISTRAL | LOCAL | OTHER

---

#### Domain Services (AI Domain):
- **AgentRunFactory** — Creates and initializes AgentRun records before execution
- **LLMCostCalculator** — Calculates cost from token count and model pricing tables
- **PromptRenderer** — Resolves a PromptTemplate with variable substitution before sending to LLM

---

### 4.8 Research Domain

#### Value Object: CompanyResearch
*(As defined in Interview Domain above. When extracted to its own domain, it becomes an Aggregate Root.)*

#### Value Object: InterviewPrepKit
*(As defined above.)*

---

### 4.9 Analytics Domain

#### Aggregate Root: ApplicationMetrics
**Purpose:** Pre-aggregated job search performance data for a specific user and time period. The materialized view of the user's job search health.

**Lifecycle:** Created by the Analytics Agent on a nightly cron. Never manually created. Never modified after creation (append-only periods). Superseded by a new period calculation for the same period if data changes materially.

**Ownership:** Belongs to one User. One record per (user, period_type, period_start).

---

#### Value Objects (Analytics Domain):
- **MetricPeriod** — Period type (DAILY | WEEKLY | MONTHLY | QUARTERLY) + start date + end date
- **FunnelMetrics** — Jobs found, jobs matched, applied, screened, interviewed, offered. Counts per period.
- **QualityMetrics** — Average ATS score, response rate, callback rate. Derived ratios.
- **TopKeywords** — Ranked list of keywords with frequency and match rate. Identifies what's working.

---

#### Domain Services (Analytics Domain):
- **MetricsAggregationService** — Computes all metrics for a period from raw application, ATS, and resume data
- **PerformanceInsightService** — Identifies patterns and produces human-readable insights from metrics

---

## 5. Domain Relationships

### 5.1 Primary Ownership Hierarchy

```
User (1)
 ├── UserProfile (1:1)
 ├── UserPreferences (1:1)
 │
 ├── MasterResume (1:many)
 │     ├── ResumeFile (1:many)
 │     └── ResumeVersion (1:many per job)
 │           └── ResumeEmbedding (1:1)
 │
 ├── Job (1:many)
 │     └── JobMatch (1:many, one per resume)
 │
 ├── Application (1:many, one per job)
 │     ├── ApplicationEvent (1:many, append-only)
 │     └── Interview (1:1)
 │           └── InterviewRound (1:many)
 │                 └── InterviewFeedback (1:1)
 │
 ├── AgentRun (1:many)
 │     └── LLMResponse (1:many)
 │
 └── ApplicationMetrics (1:many, one per period)
```

### 5.2 Cross-Domain References

```
ResumeVersion → references → Job (one version is tailored for one job)
ResumeVersion → referenced by → Application (resume used in this application)
ResumeVersion → has many → ATSEvaluation

ATSOptimizationRun → owns → ATSEvaluation (1:many)
ATSOptimizationRun → references → Job
ATSOptimizationRun → references → MasterResume
ATSOptimizationRun → references final → ResumeVersion

Application → references → Job
Application → references → ResumeVersion
Application → triggers creation of → Interview

AgentRun → may reference → Job (if triggered by job discovery)
AgentRun → may reference → ResumeVersion (if triggered by tailoring)
AgentRun → may reference → Application (if triggered by application)

ApplicationMetrics → references → MasterResume (best performing)
```

### 5.3 Cardinality Reference

| Relationship | Cardinality | Notes |
|---|---|---|
| User → UserProfile | 1:1 | One profile per user |
| User → UserPreferences | 1:1 | One preferences record per user |
| User → MasterResume | 1:many | User can have multiple master resumes |
| MasterResume → ResumeFile | 1:many | Original + generated files |
| MasterResume → ResumeVersion | 1:many | Many tailored versions |
| ResumeVersion → Job | many:1 | Each version targets one job |
| ResumeVersion → ResumeEmbedding | 1:1 | One embedding per version |
| ResumeVersion → ATSEvaluation | 1:many | Can be evaluated multiple times |
| Job → JobMatch | 1:many | One match per (job, master_resume) |
| Job → ResumeVersion | 1:many | Many tailored versions per job |
| Job → Application | 1:1 per user | One application per user per job |
| Job → ATSOptimizationRun | 1:many | Multiple runs possible |
| ATSOptimizationRun → ATSEvaluation | 1:many | One per iteration |
| Application → ApplicationEvent | 1:many | Full event history |
| Application → Interview | 1:1 | One interview process per application |
| Interview → InterviewRound | 1:many | One per interview session |
| InterviewRound → InterviewFeedback | 1:1 | One feedback per round |
| AgentRun → LLMResponse | 1:many | Multiple LLM calls per agent |

---

## 6. Lifecycle Modeling

### 6.1 Job Lifecycle

```
DISCOVERED
    │
    ├──[Duplicate Detected]──→ DUPLICATE (terminal — record preserved, suppressed from UI)
    │
    ▼
MATCHING
    │
    ▼
MATCHED
    │
    ├──[User Disinterested]──→ DISMISSED (soft terminal — can be un-dismissed)
    │
    ▼
TAILORING
    │
    ▼
ATS_EVALUATING
    │
    ▼
READY_TO_APPLY
    │
    ├──[User Applies]──────→ APPLIED
    │
    └──[Job Closes]────────→ EXPIRED (terminal)
                                │
                           FILLED (sub-state of expired)
```

**Valid transitions:**

| From | To | Trigger |
|---|---|---|
| DISCOVERED | DUPLICATE | Deduplication service |
| DISCOVERED | MATCHING | Job stored, match job queued |
| MATCHING | MATCHED | Job Matching Agent completes |
| MATCHED | DISMISSED | User marks not interested |
| MATCHED | TAILORING | User approves, tailoring begins |
| TAILORING | ATS_EVALUATING | Resume version generated |
| ATS_EVALUATING | TAILORING | Score below threshold, iterate |
| ATS_EVALUATING | READY_TO_APPLY | Score above threshold |
| READY_TO_APPLY | APPLIED | Application submitted |
| Any active state | EXPIRED | Scraper detects job closed |

---

### 6.2 Resume Version Lifecycle

```
DRAFT
  │
  ▼
TAILORING_IN_PROGRESS
  │
  ├──[Tailoring Failed]──→ TAILORING_FAILED (terminal for this version)
  │
  ▼
ATS_PENDING
  │
  ▼
ATS_EVALUATED
  │
  ├──[Score >= Threshold]──→ APPROVED (eligible for application)
  │
  ├──[Score < Threshold, iterations remain]──→ SUPERSEDED (a new version will be created)
  │
  └──[Score < Threshold, max iterations]──→ MAX_ITERATIONS_REACHED (human must review)
```

**Valid transitions:**

| From | To | Trigger |
|---|---|---|
| DRAFT | TAILORING_IN_PROGRESS | Resume Tailor Agent starts |
| TAILORING_IN_PROGRESS | ATS_PENDING | Resume generated successfully |
| TAILORING_IN_PROGRESS | TAILORING_FAILED | Agent error |
| ATS_PENDING | ATS_EVALUATED | ATS Evaluator Agent completes |
| ATS_EVALUATED | APPROVED | Score ≥ threshold OR human approves manually |
| ATS_EVALUATED | SUPERSEDED | A new iteration is created for this job |
| ATS_EVALUATED | MAX_ITERATIONS_REACHED | No more iterations available |
| APPROVED | SUBMITTED | Application submitted using this version |

---

### 6.3 ATS Optimization Run Lifecycle

```
INITIATED
    │
    ▼
RUNNING ←─────────────────────────┐
    │                             │
    ├──[Generate Resume Version]  │
    │                             │
    ├──[Evaluate via ATS Agent]   │
    │                             │
    ├──[Score < Target AND iterations_left > 0]──→ (loop back) ──┘
    │
    ├──[Score >= Target]──────────→ COMPLETED
    │
    ├──[iterations_completed == max_iterations]──→ MAX_ITERATIONS_REACHED
    │
    └──[Agent Error]──────────────→ FAILED
```

**The optimization loop (maximum 3 iterations by default):**

```
Iteration 1: Generate v1 → Evaluate → Score 72 → Below threshold → continue
Iteration 2: Generate v2 → Evaluate → Score 81 → Below threshold → continue
Iteration 3: Generate v3 → Evaluate → Score 88 → Above threshold → COMPLETED
```

or:

```
Iteration 3: Generate v3 → Evaluate → Score 79 → Below threshold → MAX_ITERATIONS_REACHED
```

---

### 6.4 Application Lifecycle

```
SAVED
  │
  ├──[Resume tailored, ATS score met]──→ READY
  │
READY
  │
  ├──[Application submitted]──→ APPLIED
  │
  ├──[User decides not to apply]──→ WITHDRAWN (terminal)
  │
APPLIED
  │
  ├──[Recruiter contacts]──→ SCREENING
  │
  ├──[No response, 30+ days]── (stays in APPLIED, follow-up triggered)
  │
  ├──[Rejection received]──→ REJECTED (terminal)
  │
SCREENING
  │
  ├──[Passes screening]──→ ONLINE_ASSESSMENT or TECHNICAL_ROUND
  │
  ├──[Rejected at screening]──→ REJECTED (terminal)
  │
ONLINE_ASSESSMENT
  │
  ├──[Passes OA]──→ TECHNICAL_ROUND
  ├──[Fails OA]──→ REJECTED (terminal)
  │
TECHNICAL_ROUND
  │
  ├──[Passes]──→ MANAGER_ROUND or HR_ROUND
  ├──[Fails]──→ REJECTED (terminal)
  │
MANAGER_ROUND
  │
  ├──[Passes]──→ HR_ROUND or OFFER
  ├──[Fails]──→ REJECTED (terminal)
  │
HR_ROUND
  │
  ├──[Passes]──→ OFFER
  ├──[Fails]──→ REJECTED (terminal)
  │
OFFER
  │
  ├──[Candidate accepts]──→ ACCEPTED (terminal)
  ├──[Candidate declines]──→ WITHDRAWN (terminal)
  ├──[Company rescinds]──→ REJECTED (terminal)
```

**Terminal states:** ACCEPTED, REJECTED, WITHDRAWN. An application in a terminal state cannot transition further.

---

### 6.5 Interview Round Lifecycle

```
SCHEDULED
    │
    ├──[Rescheduled]──→ RESCHEDULED ──→ SCHEDULED
    │
    ├──[Candidate no-shows]──→ NO_SHOW
    │
    ├──[Interview happens]──→ COMPLETED
    │
    └──[Cancelled]──→ CANCELLED
```

---

## 7. Business Rules

### 7.1 Identity Rules

**IR-01:** Every entity in the system (Job, Application, Resume, etc.) must have an owning User. Orphaned data is not permitted.

**IR-02:** A user's email address is unique across the entire system. It cannot be shared between accounts.

**IR-03:** Auto-apply is disabled by default. It must be explicitly enabled by the user and acknowledged as carrying risk.

**IR-04:** The daily application limit (default: 10) is enforced by the Application Agent. The agent will not submit applications past this limit without user override.

**IR-05:** Blacklisted companies are respected by all agents. A job from a blacklisted company will not be matched, tailored, or applied to — even if the match score is high.

---

### 7.2 Resume Rules

**IR-06:** A master resume is never modified by any agent. It belongs entirely to the user.

**IR-07:** A resume version is always derived from exactly one master resume. The lineage (master → version) must always be traceable.

**IR-08:** A resume version intended for a specific job is linked to exactly one job. A version cannot be shared across jobs.

**IR-09:** Version numbering is scoped to the (master_resume, job) pair. It starts at 1 and increments on each new iteration. Two different jobs each have their own version 1.

**IR-10:** A resume version must have at least one ATS evaluation before it can be approved for application.

**IR-11:** A resume version becomes immutable after it is used in an application. It cannot be modified after submission.

**IR-12:** Resume content must never fabricate experience. The tailoring rule is: rephrase, emphasize, and reorder real experience. The prohibition: add skills, technologies, or roles that did not exist in the master resume.

---

### 7.3 Job Rules

**IR-13:** A job is considered a duplicate if it appears from the same source platform with the same external ID for the same user. Duplicates are marked and hidden from the UI but not deleted.

**IR-14:** A job without an external ID (manually entered) is always treated as unique.

**IR-15:** A job's raw description is immutable after first storage. The markdown version can be cleaned and re-cleaned, but the original is preserved.

**IR-16:** A job's tech stack is extracted by the Job Classification Service and stored as a structured list. This extraction is AI-assisted and may be imperfect.

**IR-17:** A match score is computed against a specific master resume. If a user has three master resumes, a job will have up to three match records.

---

### 7.4 ATS Rules

**IR-18:** An ATS evaluation is immutable once created. If re-evaluation is needed, a new evaluation record is created. The old record is preserved.

**IR-19:** The maximum iterations for an optimization run is 3 by default. This is configurable per run. There is a system-wide hard cap of 5 iterations regardless of configuration.

**IR-20:** An optimization run that exceeds max iterations is marked MAX_ITERATIONS_REACHED. The best-scoring version from the run is flagged for human review. The run does not automatically fail.

**IR-21:** The target ATS score is configurable per run (default: 85). It cannot be set below 50 (no point in submitting a known-poor resume) or above 100.

**IR-22:** An optimization run can only be started if no other optimization run is currently RUNNING for the same (user, job, master_resume) combination.

---

### 7.5 Application Rules

**IR-23:** A user can only have one application per job. Re-applying requires withdrawing the existing application first (future feature).

**IR-24:** An application cannot be submitted without a resume version attached.

**IR-25:** An application cannot be submitted without the resume version being in APPROVED state.

**IR-26:** The ATS score is captured and frozen at the moment of application. This score belongs to the application, not just the resume version.

**IR-27:** Every status change must produce an ApplicationEvent. Status changes without events are not permitted.

**IR-28:** ApplicationEvents are append-only. They cannot be updated or deleted.

**IR-29:** An application in a terminal state (ACCEPTED, REJECTED, WITHDRAWN) cannot have its status changed by any agent. Human override only.

**IR-30:** An application's applied_at timestamp can only be set once. It cannot be changed after it is set.

---

### 7.6 Interview Rules

**IR-31:** An Interview record is created when an Application moves to SCREENING status. It is not created earlier.

**IR-32:** An Application can have at most one Interview record.

**IR-33:** InterviewRounds are ordered. Round N+1 cannot be created until Round N has a scheduled_at date.

**IR-34:** InterviewFeedback can only be created for a round that has status COMPLETED.

**IR-35:** Company research is linked to the Interview (the whole process), not to individual rounds.

---

### 7.7 AI Rules

**IR-36:** Every agent run must be created in PENDING state before execution begins. The record precedes the work.

**IR-37:** An agent run must capture total tokens, total cost, and duration on completion. These fields cannot be null on a completed run.

**IR-38:** A prompt template with is_active=False must not be used by any agent. The PromptRenderer must validate this before rendering.

**IR-39:** Prompt templates are never deleted. They are retired by setting is_active=False. This preserves audit history.

**IR-40:** An LLMResponse is always linked to the agent run that produced it. Unlinked LLM responses are only permitted for direct API testing.

---

### 7.8 Analytics Rules

**IR-41:** Analytics records are derived data. They must not be manually created or edited.

**IR-42:** One ApplicationMetrics record exists per (user, period_type, period_start) combination. No duplicates.

**IR-43:** A best_performing_resume is determined by callback rate (applications using this resume that reached SCREENING or beyond / total applications using this resume). Minimum 3 applications required before a resume is considered "ranked."

**IR-44:** Response rate is calculated only from applications in APPLIED state or beyond. SAVED and READY applications are excluded.

---

## 8. Event Modeling

Domain events are the language of the system. They decouple producers from consumers and enable the event-driven architecture.

---

### JobDiscovered
**Description:** A new job posting has been found and stored.  
**Trigger:** Job scraper successfully fetches and stores a new job  
**Producer:** Job Domain (Job Scraper Agent)  
**Consumers:**
- Job Domain: Deduplication check
- Job Domain: Job Matching Service (trigger match analysis)
- Notification Service: Alert user to new job (if configured)

---

### JobDeduplicated
**Description:** A job has been identified as a duplicate of an existing record.  
**Trigger:** Deduplication service detects matching (source, external_id, user_id)  
**Producer:** Job Domain  
**Consumers:**
- Job Domain: Suppress from active job list
- Analytics Domain: Count deduplication events

---

### JobMatchCompleted
**Description:** The matching algorithm has scored a job against a user's master resume.  
**Trigger:** Job Matching Agent completes successfully  
**Producer:** Job Domain (Job Matching Agent)  
**Consumers:**
- Application Domain: Surface the job in the matched jobs queue
- Notification Service: Notify user of high-score match (if score > threshold)

---

### JobExpired
**Description:** A job posting has been detected as no longer active on the source platform.  
**Trigger:** Scraper detects job removed from source, or scraper confirms expiry date passed  
**Producer:** Job Domain  
**Consumers:**
- Application Domain: Flag any SAVED applications for this job as requiring user action

---

### ResumeParsed
**Description:** A newly uploaded master resume has been successfully parsed into structured JSON.  
**Trigger:** Resume Parsing Service completes  
**Producer:** Resume Domain  
**Consumers:**
- Resume Domain: Mark parsing_status as COMPLETED
- Job Domain: Trigger re-matching of all active jobs against new resume (if it's the default)

---

### ResumeVersionCreated
**Description:** An AI-tailored resume version has been generated for a specific job.  
**Trigger:** Resume Tailor Agent completes generation  
**Producer:** Resume Domain (Resume Tailor Agent)  
**Consumers:**
- ATS Domain: Trigger ATS evaluation
- AI Domain: Update AgentRun with output reference

---

### ATSEvaluationCompleted
**Description:** An ATS evaluation has been produced for a (resume_version, job) pair.  
**Trigger:** ATS Evaluator Agent completes  
**Producer:** ATS Domain  
**Consumers:**
- ATS Domain: ATSOptimizationRun checks if score threshold is met
- Resume Domain: Update denormalized ats_score on ResumeVersion

---

### ATSScorePassedThreshold
**Description:** An ATS evaluation produced a score at or above the configured threshold.  
**Trigger:** ATSOptimizationRun loop evaluation checks score and finds it acceptable  
**Producer:** ATS Domain  
**Consumers:**
- ATS Domain: Mark run as COMPLETED, mark final_resume_version_id
- Resume Domain: Mark resume version as APPROVED (or queue for human review)
- Notification Service: Notify user that resume is ready to apply

---

### ATSScoreFailedThreshold
**Description:** An ATS evaluation produced a score below the configured threshold.  
**Trigger:** ATSOptimizationRun evaluation check  
**Producer:** ATS Domain  
**Consumers:**
- ATS Domain: Check iteration count. If below max, trigger next iteration (ResumeVersionRequested). If at max, mark MAX_ITERATIONS_REACHED.

---

### ATSOptimizationRunCompleted
**Description:** An optimization run has reached a terminal state (completed, max iterations, or failed).  
**Trigger:** ATSOptimizationRun lifecycle transition  
**Producer:** ATS Domain  
**Consumers:**
- Notification Service: Notify user of run result
- Analytics Domain: Record optimization run outcome for metrics

---

### ApplicationCreated
**Description:** A user has expressed intent to apply to a job (status: SAVED).  
**Trigger:** User action in UI, or agent recommendation accepted  
**Producer:** Application Domain  
**Consumers:**
- Job Domain: Update job status to track that an application exists

---

### ApplicationSubmitted
**Description:** An application has been formally submitted to a company.  
**Trigger:** Application status changes to APPLIED  
**Producer:** Application Domain  
**Consumers:**
- Application Domain: Set applied_at timestamp, freeze ATS score
- Analytics Domain: Increment daily application count
- Notification Service: Confirm submission to user

---

### ApplicationStatusChanged
**Description:** An application has moved from one status to another.  
**Trigger:** Any status transition  
**Producer:** Application Domain  
**Consumers:**
- Application Domain: Create ApplicationEvent record
- Interview Domain: Create Interview record (when transitioning to SCREENING)
- Analytics Domain: Update funnel metrics

---

### InterviewScheduled
**Description:** An interview round has been scheduled with a date and time.  
**Trigger:** User enters scheduling details for a round  
**Producer:** Interview Domain  
**Consumers:**
- Research Domain (future): Trigger company research generation
- Notification Service: Send calendar reminder to user

---

### InterviewRoundCompleted
**Description:** An interview round has been completed and its outcome recorded.  
**Trigger:** User marks a round as completed and records the outcome  
**Producer:** Interview Domain  
**Consumers:**
- Interview Domain: Update current_round on Interview
- Application Domain: Trigger status update if outcome is definitive (REJECTED)

---

### InterviewFeedbackRecorded
**Description:** The candidate has recorded self-assessment feedback for a completed round.  
**Trigger:** User submits feedback form  
**Producer:** Interview Domain  
**Consumers:**
- Analytics Domain: Aggregate feedback scores for self-improvement tracking
- AI Domain (future Self-Learning Agent): Feed ratings into improvement loop

---

### OfferReceived
**Description:** An application has reached OFFER status.  
**Trigger:** User changes application status to OFFER  
**Producer:** Application Domain  
**Consumers:**
- Notification Service: Congratulate user, present offer analysis
- Analytics Domain: Increment offer count

---

### AgentRunStarted
**Description:** An AI agent has begun execution.  
**Trigger:** Agent execution begins  
**Producer:** AI Domain  
**Consumers:**
- AI Domain: Update AgentRun to RUNNING status

---

### AgentRunCompleted
**Description:** An AI agent has successfully completed execution.  
**Trigger:** Agent execution finishes without error  
**Producer:** AI Domain  
**Consumers:**
- AI Domain: Finalize cost calculation, update AgentRun to COMPLETED
- Analytics Domain: Aggregate cost metrics

---

### AgentRunFailed
**Description:** An AI agent has failed during execution.  
**Trigger:** Unhandled exception or LLM error during agent execution  
**Producer:** AI Domain  
**Consumers:**
- AI Domain: Record error_message and error_trace
- Notification Service: Alert user (if the failed run was user-triggered)
- AI Domain: Evaluate retry eligibility

---

### MetricsCalculated
**Description:** The analytics agent has completed a metrics aggregation cycle.  
**Trigger:** Nightly cron schedule  
**Producer:** Analytics Domain  
**Consumers:**
- Analytics Domain: Persist new ApplicationMetrics record
- Notification Service: Send weekly report (if configured)

---

## 9. Future AI Agent Design

The system's intelligence is delivered through specialized agents. Each agent is single-purpose, stateless within a run, and produces a verifiable data artifact. No agent takes action without creating a record.

---

### Agent 1: Job Scout Agent

**Category:** Discovery  
**Trigger:** Scheduled (nightly cron) or user-triggered  
**Responsibility:** Searches configured job sources for new postings matching the user's profile criteria.

**Inputs:**
- User's target role, skills, location preferences
- Configured job sources (Lever, Greenhouse, etc.)
- Last scrape timestamp (to fetch only new jobs)
- Company blacklist

**Outputs:**
- New Job records stored in the database
- `JobDiscovered` events emitted

**Behavior:**
- Searches each source with the user's criteria
- Fetches job description, requirements, tech stack
- Checks for duplicates before storing
- Does not evaluate or score — discovery only

**Interactions:** Triggers Job Matcher Agent upon completion.

---

### Agent 2: Job Matcher Agent

**Category:** Intelligence  
**Trigger:** Responds to `JobDiscovered` event  
**Responsibility:** Evaluates how well a discovered job fits the user's profile and master resume.

**Inputs:**
- Job description (structured)
- User's master resume (structured JSON)
- User's career goals and preferences

**Outputs:**
- JobMatch record with match_score, match_reasons, match_gaps
- `JobMatchCompleted` event emitted

**Behavior:**
- Uses LLM to compare job requirements against user experience
- Produces a structured score with reasoning
- Does not rank across jobs — only evaluates the single job against the user

**Interactions:** Reads from Job Domain and Resume Domain. Writes to Job Domain.

---

### Agent 3: Resume Tailor Agent

**Category:** Generation  
**Trigger:** User initiates tailoring for a specific (job, master_resume) pair, or ATS optimization loop requests a new version  
**Responsibility:** Generates an ATS-optimized, honest tailored resume for a specific job.

**Inputs:**
- Master resume (structured JSON)
- Job description (cleaned markdown)
- Current ATS evaluation feedback (on iterations 2+: recommendations from previous evaluation)
- Tailoring rules (no fabrication constraint)

**Outputs:**
- New ResumeVersion record with content_markdown and content_json
- `ResumeVersionCreated` event emitted
- Tailoring notes explaining changes

**Behavior:**
- Reorders and rephrases existing experience to match JD language
- Surfaces matching skills from the master resume
- Does not add skills or experience not present in the master resume
- On iteration 2+, specifically addresses recommendations from the previous ATS evaluation

**Interactions:** Reads from Resume Domain and Job Domain. Writes to Resume Domain. Triggers ATS Evaluator Agent.

---

### Agent 4: ATS Evaluator Agent

**Category:** Evaluation  
**Trigger:** Responds to `ResumeVersionCreated` event within an optimization run  
**Responsibility:** Scores a resume version against a job description using ATS simulation logic.

**Inputs:**
- Resume version content (markdown)
- Job description (cleaned markdown)
- Evaluation target score and iteration number

**Outputs:**
- ATSEvaluation record with ats_score, sub-scores, matched_keywords, missing_keywords, strengths, weaknesses, recommendations
- `ATSEvaluationCompleted` event emitted

**Behavior:**
- Simulates what an ATS system would score
- Identifies keyword gaps with specific recommendations
- Produces structured recommendations that the Resume Tailor Agent can act on in the next iteration
- Does not modify anything — evaluation only

**Interactions:** Reads from Resume Domain and Job Domain. Writes to ATS Domain.

---

### Agent 5: Application Agent

**Category:** Action  
**Trigger:** User explicitly approves an application for submission  
**Responsibility:** Submits the application to the external platform via browser automation.

**Inputs:**
- Application record
- Approved ResumeVersion
- Job URL and application portal type
- User credentials (stored securely, not in the domain model)

**Outputs:**
- Application status updated to APPLIED
- application_url recorded
- `ApplicationSubmitted` event emitted

**Behavior:**
- Uses Playwright for browser automation
- Fills forms with user data
- Uploads resume PDF from S3
- Records confirmation URL
- Will NOT submit unless application is in READY state and resume is APPROVED
- Will NOT submit if daily application limit is reached

**Interactions:** Reads from Application, Resume, and Job domains. Writes to Application Domain.

---

### Agent 6: Interview Research Agent

**Category:** Intelligence  
**Trigger:** Responds to `InterviewScheduled` event  
**Responsibility:** Researches the company and generates interview preparation materials.

**Inputs:**
- Company name and website
- Job description
- Interview round type (technical, behavioral, etc.)
- User's past interview feedback (for personalized prep)

**Outputs:**
- company_research JSONB attached to the Interview record
- interview_prep JSONB attached to the Interview record
- `CompanyResearchCompleted` event emitted

**Behavior:**
- Searches public sources for company information
- Generates likely interview questions based on round type and job
- Generates suggested answers based on the user's resume
- Generates behavioral stories mapped to STAR format from the user's experience

**Interactions:** Reads from Interview, Resume, and Job domains. Writes to Interview Domain.

---

### Agent 7: Analytics Agent

**Category:** Insight  
**Trigger:** Scheduled (nightly for daily metrics, weekly for weekly metrics)  
**Responsibility:** Aggregates raw operational data into performance metrics.

**Inputs:**
- All Application records for the user in the target period
- All ATSEvaluation records in the period
- All ResumeVersion records used in the period
- Previous period metrics (for trend calculation)

**Outputs:**
- New ApplicationMetrics record
- `MetricsCalculated` event emitted

**Behavior:**
- Computes funnel conversion at each stage
- Identifies best-performing resume by callback rate
- Identifies top-performing keywords
- Computes response rate, interview rate, offer rate

**Interactions:** Reads from Application, ATS, Resume, and Job domains. Writes to Analytics Domain.

---

### Agent 8: Self-Learning Agent (Phase 10 — Future)

**Category:** Learning  
**Trigger:** Monthly or on significant outcome events (offer received, pattern detected)  
**Responsibility:** Analyzes historical performance data to improve future resume tailoring.

**Inputs:**
- ApplicationMetrics history (multiple periods)
- Resume versions with their callback rates
- ATS scores vs. actual outcomes (did high ATS = callback?)
- Interview feedback patterns

**Behavior:**
- Identifies which resume characteristics correlate with callbacks
- Updates UserProfile skills priorities based on what's working
- Generates insights for the user
- Does NOT auto-modify master resumes — produces recommendations only

---

## 10. Future RAG Design

RAG (Retrieval-Augmented Generation) enhances AI outputs by grounding them in relevant retrieved context. Each vector collection represents a semantic knowledge store.

---

### Collection 1: Resume Embeddings

**What gets embedded:** ResumeVersion content (full text of each version)  
**When to embed:** After each resume version is created and parsed  
**Why:** Enables semantic matching of a job description against all resume versions. "Find me the resume version most similar to this job description."

**Query patterns:**
- Job description → find most relevant resume version to start tailoring from
- Resume version → find similar resumes in my history (to avoid duplicating work)

**Embedding model:** text-embedding-3-large or nomic-embed-text  
**Update strategy:** Embed once per version. Versions are immutable, so no re-embedding needed.

---

### Collection 2: Job Description Embeddings

**What gets embedded:** Job description (cleaned markdown)  
**When to embed:** When a job is stored and parsed  
**Why:** Enables semantic job matching beyond keyword overlap. "Find me jobs semantically similar to my profile."

**Query patterns:**
- User profile → find semantically similar jobs (soft matching)
- Job description → find similar past jobs I've applied to (to reuse tailored content)
- Resume content → find jobs that match this resume (future reverse matching)

**Embedding model:** text-embedding-3-large  
**Update strategy:** Embed once. Job descriptions don't change after storage.

---

### Collection 3: Company Research Embeddings

**What gets embedded:** company_research JSONB content (flattened to text)  
**When to embed:** After Interview Research Agent completes  
**Why:** Enables Q&A over company knowledge. "What is Google's stance on system design interviews based on past research?"

**Query patterns:**
- Interview question → retrieve relevant company context
- "What technologies does this company use?" → retrieve from embedded research

**Embedding model:** text-embedding-3-large  
**Update strategy:** Re-embed when company_research is refreshed (>30 days old).

---

### Collection 4: Interview Q&A Embeddings

**What gets embedded:** actual_questions field from InterviewRounds (questions + answers)  
**When to embed:** After InterviewRound is completed and questions are recorded  
**Why:** Enables a personal interview knowledge base. "Have I been asked this type of question before? What answer did I give?"

**Query patterns:**
- New interview question → find similar past questions and answers
- Round type → retrieve all past questions from similar rounds

**Embedding model:** text-embedding-3-small (lower cost, sufficient for short text)  
**Update strategy:** Embed once per round completion. Questions don't change.

---

### Collection 5: Prompt Template Embeddings (Future)

**What gets embedded:** Prompt template text  
**Why:** Enables few-shot prompt selection. "Find the prompt template that has been most effective for similar tasks."  
**Query patterns:** Agent task description → retrieve most relevant prompt template

---

### RAG Architecture Principle

The vector databases do not replace the relational database. They augment it.

```
Relational DB (PostgreSQL)
  → Authoritative data store
  → Source of truth for all records
  → Used for transactional queries

Vector DB (Qdrant)
  → Semantic search index
  → Augments AI inputs with relevant retrieved context
  → Never the only copy of any data

Bridge: resume_embeddings, job_embeddings tables
  → Map Qdrant point IDs back to PostgreSQL records
  → Enable hybrid queries (semantic search → filter by SQL conditions)
```

---

## 11. Mermaid Diagrams

### 11.A High-Level Domain Diagram

```mermaid
graph TB
    subgraph Identity["Identity Domain"]
        U[User]
        UP[UserProfile]
        UPREF[UserPreferences]
    end

    subgraph Resume["Resume Domain"]
        MR[MasterResume]
        RV[ResumeVersion]
        RF[ResumeFile]
        RE[ResumeEmbedding]
    end

    subgraph Jobs["Job Domain"]
        J[Job]
        JM[JobMatch]
    end

    subgraph ATS["ATS Domain"]
        AOR[ATSOptimizationRun]
        AE[ATSEvaluation]
    end

    subgraph Applications["Application Domain"]
        A[Application]
        AEV[ApplicationEvent]
    end

    subgraph Interviews["Interview Domain"]
        IV[Interview]
        IR[InterviewRound]
        IF[InterviewFeedback]
    end

    subgraph AI["AI Domain"]
        AR[AgentRun]
        LR[LLMResponse]
        PT[PromptTemplate]
    end

    subgraph Analytics["Analytics Domain"]
        AM[ApplicationMetrics]
    end

    U -->|owns| MR
    U -->|owns| J
    U -->|owns| A
    U -->|has| UP
    U -->|has| UPREF
    U -->|has| AM

    MR -->|generates| RV
    MR -->|stored as| RF
    RV -->|vectorized as| RE
    RV -->|tailored for| J

    J -->|matched via| JM
    J -->|applied to via| A
    J -->|evaluated in| AOR

    AOR -->|produces| AE
    AE -->|scores| RV

    A -->|tracks via| AEV
    A -->|triggers| IV

    IV -->|contains| IR
    IR -->|receives| IF

    AR -->|produces| LR
    U -->|triggers| AR
```

---

### 11.B Domain Relationship Diagram

```mermaid
erDiagram
    USER ||--o{ MASTER_RESUME : "owns"
    USER ||--|| USER_PROFILE : "has"
    USER ||--|| USER_PREFERENCES : "has"
    USER ||--o{ JOB : "discovers"
    USER ||--o{ APPLICATION : "submits"
    USER ||--o{ AGENT_RUN : "triggers"
    USER ||--o{ APPLICATION_METRICS : "measured by"

    MASTER_RESUME ||--o{ RESUME_VERSION : "generates"
    MASTER_RESUME ||--o{ RESUME_FILE : "stored as"
    MASTER_RESUME ||--o{ ATS_OPTIMIZATION_RUN : "optimized via"

    RESUME_VERSION }o--|| JOB : "tailored for"
    RESUME_VERSION ||--o{ ATS_EVALUATION : "scored by"
    RESUME_VERSION ||--o| RESUME_EMBEDDING : "vectorized as"
    RESUME_VERSION }o--o| APPLICATION : "used in"

    JOB ||--o{ JOB_MATCH : "matched to"
    JOB ||--o{ ATS_OPTIMIZATION_RUN : "optimized for"
    JOB ||--o{ ATS_EVALUATION : "evaluated against"

    ATS_OPTIMIZATION_RUN ||--o{ ATS_EVALUATION : "produces"
    ATS_OPTIMIZATION_RUN }o--o| RESUME_VERSION : "final version"

    APPLICATION ||--o{ APPLICATION_EVENT : "tracks"
    APPLICATION ||--o| INTERVIEW : "triggers"

    INTERVIEW ||--o{ INTERVIEW_ROUND : "contains"
    INTERVIEW_ROUND ||--o| INTERVIEW_FEEDBACK : "receives"

    AGENT_RUN ||--o{ LLM_RESPONSE : "produces"
```

---

### 11.C Business Workflow Diagram

```mermaid
flowchart TD
    A([Job Scout Agent\nRuns Nightly]) --> B[Job Discovered]
    B --> C{Duplicate?}
    C -->|Yes| D[Mark Duplicate\nSuppress from UI]
    C -->|No| E[Store Job]
    E --> F[Job Matcher Agent]
    F --> G[Match Score Calculated]
    G --> H{Score Above\nMatch Threshold?}
    H -->|No| I[Job Dismissed\nfrom Queue]
    H -->|Yes| J[Notify User\nJob Matched]
    J --> K{User\nInterested?}
    K -->|No| L[Mark Not Interested]
    K -->|Yes| M[Resume Tailor Agent]
    M --> N[Resume Version v1 Created]
    N --> O[ATS Evaluator Agent]
    O --> P[ATS Score Calculated]
    P --> Q{Score >=\nTarget?}
    Q -->|Yes| R[Resume Approved]
    Q -->|No| S{Max\nIterations?}
    S -->|No| T[Resume Tailor Agent\nImprove with Recommendations]
    T --> O
    S -->|Yes| U[Human Review\nRequired]
    U --> V{User\nApproves?}
    V -->|No| W[Archive Run]
    V -->|Yes| R
    R --> X{Auto-Apply\nEnabled?}
    X -->|No| Y[Ready to Apply\nAwaiting User Action]
    X -->|Yes| Z[Application Agent\nSubmits Application]
    Y --> Z
    Z --> AA[Application Submitted]
    AA --> AB[Track Status\nApplication Events]
    AB --> AC{Response\nReceived?}
    AC -->|Rejection| AD[Record Rejection\nUpdate Analytics]
    AC -->|Interview| AE[Interview Research Agent\nGenerate Company Research]
    AE --> AF[Interview Prep Kit Generated]
    AF --> AG[Track Interview Rounds]
    AG --> AH{Outcome?}
    AH -->|Rejected| AD
    AH -->|Offer| AI[Record Offer]
    AI --> AJ{Accept?}
    AJ -->|Yes| AK([Accepted 🎉])
    AJ -->|No| AL[Withdraw Application]
    AD --> AM[Analytics Agent\nUpdate Metrics]
    AK --> AM
```

---

### 11.D Lifecycle State Diagrams

#### Application Lifecycle

```mermaid
stateDiagram-v2
    [*] --> SAVED : User expresses interest

    SAVED --> READY : Resume approved\nATS threshold met
    SAVED --> WITHDRAWN : User decides not to apply

    READY --> APPLIED : Application submitted
    READY --> WITHDRAWN : User decides not to apply

    APPLIED --> SCREENING : Recruiter contacts
    APPLIED --> REJECTED : Rejection received

    SCREENING --> ONLINE_ASSESSMENT : Screening passed
    SCREENING --> TECHNICAL_ROUND : Screening passed
    SCREENING --> REJECTED : Rejected at screening

    ONLINE_ASSESSMENT --> TECHNICAL_ROUND : OA passed
    ONLINE_ASSESSMENT --> REJECTED : OA failed

    TECHNICAL_ROUND --> MANAGER_ROUND : Technical passed
    TECHNICAL_ROUND --> HR_ROUND : Technical passed
    TECHNICAL_ROUND --> REJECTED : Technical failed

    MANAGER_ROUND --> HR_ROUND : Passed
    MANAGER_ROUND --> OFFER : Passed directly
    MANAGER_ROUND --> REJECTED : Failed

    HR_ROUND --> OFFER : Passed
    HR_ROUND --> REJECTED : Failed

    OFFER --> ACCEPTED : Candidate accepts
    OFFER --> WITHDRAWN : Candidate declines
    OFFER --> REJECTED : Offer rescinded

    WITHDRAWN --> [*]
    REJECTED --> [*]
    ACCEPTED --> [*]
```

#### ATS Optimization Run Lifecycle

```mermaid
stateDiagram-v2
    [*] --> INITIATED : User triggers optimization

    INITIATED --> RUNNING : First iteration starts

    RUNNING --> RUNNING : Score below threshold\nIterations remaining
    note right of RUNNING
        Each loop:
        1. Generate ResumeVersion
        2. Evaluate via ATS Agent
        3. Check score vs target
    end note

    RUNNING --> COMPLETED : Score >= target
    RUNNING --> MAX_ITERATIONS_REACHED : Max iterations used
    RUNNING --> FAILED : Agent error

    COMPLETED --> [*]
    MAX_ITERATIONS_REACHED --> [*]
    FAILED --> [*]
```

#### Resume Version Lifecycle

```mermaid
stateDiagram-v2
    [*] --> DRAFT : Version created

    DRAFT --> TAILORING_IN_PROGRESS : Tailor Agent starts

    TAILORING_IN_PROGRESS --> ATS_PENDING : Resume generated
    TAILORING_IN_PROGRESS --> TAILORING_FAILED : Agent error

    ATS_PENDING --> ATS_EVALUATED : ATS Evaluator completes

    ATS_EVALUATED --> APPROVED : Score >= threshold\nOR human approves
    ATS_EVALUATED --> SUPERSEDED : New iteration created
    ATS_EVALUATED --> MAX_ITERATIONS_REACHED : No iterations left

    APPROVED --> SUBMITTED : Used in application

    TAILORING_FAILED --> [*]
    SUPERSEDED --> [*]
    MAX_ITERATIONS_REACHED --> [*]
    SUBMITTED --> [*]
```

---

## 12. Final Architecture Recommendations

### 12.1 Scalability

**Partition high-volume tables.** `audit_logs` and `llm_responses` will grow fastest. Partition both tables by `created_at` monthly using PostgreSQL declarative partitioning. Each partition is managed independently and old partitions can be archived to cold storage without affecting the active table.

**Pre-aggregate analytics.** Never run dashboard queries against raw `applications` and `ats_evaluations` tables. The Analytics Domain exists precisely to prevent this. The nightly aggregation run ensures dashboards are always reading from a single pre-computed row, not joining millions of records.

**Scope indexes to active data.** Use partial indexes (e.g., `WHERE deleted_at IS NULL`) to keep index sizes manageable as data grows. An index on all 10 million job records is far less useful than an index on the 50k active ones.

**Connection pooling from day one.** Use PgBouncer in transaction mode between the application and PostgreSQL. This is invisible in development but critical at scale.

**Async everywhere in the application layer.** FastAPI + asyncpg means the server can handle thousands of concurrent requests with minimal threads. This is the standard architecture for AI systems where many requests are I/O-bound waiting for LLM responses.

---

### 12.2 Maintainability

**One module per domain.** The folder structure mirrors the domain model. An engineer looking for resume logic goes to `domains/resume/`. They do not need to read job code to understand resume code. This is the single most important maintainability decision in the architecture.

**Business rules in the domain, not in routes.** The FastAPI router is a thin HTTP adapter. Business logic — including all the rules in Section 7 — lives in domain services, not in route handlers. This keeps routes testable and prevents logic from fragmenting across files.

**Migrations are the source of truth for schema.** The Alembic migration file history is the authoritative record of every schema change, when it happened, and why. Never modify the database schema without a corresponding migration.

**Append-only tables require no update logic.** `audit_logs`, `application_events`, and `llm_responses` have no UPDATE paths. No partial update bugs, no optimistic locking edge cases. They just grow.

---

### 12.3 Extensibility

**JSONB for flexible AI outputs.** `company_research`, `interview_prep`, `match_reasons`, `match_gaps`, and `recommendations` are stored as JSONB. Their schema will evolve as AI capabilities improve. JSONB absorbs this evolution without migrations. The caveat: don't query inside JSONB in hot paths. Extract the fields you query frequently into typed columns.

**Value objects for evolving business rules.** When `ATSScore` needs new sub-scores, or `MatchScore` needs new reasoning categories, you add a field to the value object. The change is contained. Nothing downstream breaks unless they reference the new field.

**Agent plug-in model.** Each agent is a single-purpose, stateless function with defined inputs and outputs. Adding a new agent means: define its input, define its output, register it in the AI Domain. The existing agents do not change.

**Event bus for domain decoupling.** When the Research Domain is eventually extracted from the Interview Domain, the transition is clean: the Interview Domain emits a `InterviewScheduled` event, the Research Domain subscribes. No direct dependency. This is only possible because the event model was designed up front.

---

### 12.4 Event-Driven Architecture Readiness

The domain event catalog in Section 8 is the contract. Every event has a defined producer and defined consumers. When the system is simple, these events are handled synchronously within the monolith (a service calls another service directly after emitting an event). As the system grows:

**Phase 1 (current):** In-process events. Direct service calls. No message broker.

**Phase 2 (growth):** Add a lightweight message broker (Redis Streams or PostgreSQL LISTEN/NOTIFY). Events are written to a queue. Consumers process asynchronously. Decouples the Job Scout Agent from the Job Matcher Agent — they no longer share a transaction.

**Phase 3 (scale):** Full event streaming (Kafka or Redpanda). Each domain is a separate service. Events flow through the broker. The `JobDiscovered` event can trigger dozens of consumers independently.

The architecture supports this progression because the domain model defines clear boundaries today. You don't need Kafka for one user. You do need clean domain boundaries so that when you do need Kafka, the domain logic is already separated.

---

### 12.5 Multi-Tenant Readiness

The architecture is designed for SaaS from the start through one mechanism: **every table has a `user_id` foreign key.**

This single design decision enables:

**Row Level Security (RLS).** PostgreSQL RLS policies can enforce at the database level that a user can only see their own rows. The application layer never has to filter manually — the DB does it automatically. This is the most robust multi-tenancy isolation available.

```
-- Conceptual RLS policy (not yet active in V1)
CREATE POLICY user_isolation ON jobs
    USING (user_id = current_setting('app.current_user_id')::uuid);
```

**Tenant isolation without schema separation.** In V1, all users share tables. In SaaS, RLS policies activate. No schema migration required — the user_id column is already there.

**Future organization tenancy.** When an "organization" concept is needed (multiple users under one account), an `organization_id` can be added alongside `user_id`. The existing data model accommodates this without structural change.

**Analytics separation by design.** The Analytics Domain is already user-scoped. Billing, usage metering, and per-tenant cost attribution are straightforward extensions.

---

### 12.6 Summary: The Architecture Hierarchy

```
Domain Model (this document)
    ↓
  defines
    ↓
Database Schema (tables, columns, constraints, indexes)
    ↓
  implemented by
    ↓
SQLAlchemy Models (Python representation of the schema)
    ↓
  exposed via
    ↓
FastAPI Services and Routes (HTTP API)
    ↓
  consumed by
    ↓
Next.js Frontend and n8n Agents
```

**Every layer must be consistent with the layer above it.** A database column that has no corresponding domain concept is a smell. A domain concept with no database representation is a gap. This document is the reference that keeps all layers aligned.

---

*End of Domain Model Specification*  
*Next step: Use this document to drive database schema design and SQLAlchemy model implementation.*
