Good. Before writing a single node in n8n or a single line of code, we need to avoid a common engineering ritual:

Excitement
    ↓
Build 20 workflows
    ↓
Realize architecture is wrong
    ↓
Rewrite everything
    ↓
Question life choices

For this project, architecture first.

Project Vision

Build an AI-powered Job Search Operating System that:

1. Finds matching jobs automatically
2. Tailors resumes
3. Evaluates ATS compatibility
4. Improves resumes iteratively
5. Assists with job applications
6. Tracks applications
7. Prepares interview strategy
8. Learns from outcomes

Not a “resume generator”.

Not a “job scraper”.

A complete career agent system.

⸻

Phase 1: Foundation (Week 1)

Goal:

Create the data model and basic infrastructure.

No AI yet.

No automation yet.

Just foundations.

Deliverables

Database

PostgreSQL

Tables:

users
master_resumes
jobs
tailored_resumes
applications
ats_scores
interview_processes

Storage

Store:

Master Resume
Tailored Resumes
Generated PDFs

Backend

FastAPI

Modules:

/app
    /jobs
    /resume
    /ats
    /applications
    /interviews

Frontend

Next.js

Pages:

Dashboard
Jobs
Applications
Resumes
Settings

⸻

Phase 2: Job Discovery Engine

Goal:

Automatically discover jobs.

⸻

Sources

Start simple.

Only:

* Lever
* Greenhouse

Why?

Because they expose structured job data.

LinkedIn is a bot-detection minefield disguised as a website.

⸻

Workflow

Daily Trigger
      ↓
Search Jobs
      ↓
Extract JD
      ↓
Store in DB

Store:

{
  "company": "",
  "role": "",
  "location": "",
  "description": "",
  "url": ""
}

⸻

Phase 3: Resume Intelligence

Goal:

Create a resume tailoring engine.

This is the heart of the system.

⸻

Inputs

Master Resume
Job Description

⸻

Outputs

Tailored Resume

⸻

Rules

Never fabricate:

❌

Expert in LangGraph

when you’ve never touched it.

✔

Currently learning LangGraph and Agentic AI systems

Truth survives interviews better.

⸻

Phase 4: ATS Scoring Engine

Goal:

Evaluate compatibility.

⸻

Agent receives:

Resume
JD

Returns:

{
  "ats_score": 87,
  "missing_keywords": [],
  "strengths": [],
  "weaknesses": []
}

⸻

Loop

Tailor Resume
      ↓
ATS Score
      ↓
>= 85?

If No:

Improve Resume
      ↓
ATS Score Again

Maximum:

3 attempts

Otherwise you’ll create a philosophical debate between two LLMs endlessly editing bullet points.

⸻

Phase 5: Resume Versioning

Every generated resume is stored.

Example:

Master Resume
├── OpenAI_v1
├── OpenAI_v2
├── Anthropic_v1
├── Google_v1

Store:

Resume PDF
Resume Markdown
ATS Score
JD Snapshot

⸻

Phase 6: Application Tracker

Goal:

Single source of truth.

Store:

{
  "company": "",
  "role": "",
  "resume_used": "",
  "ats_score": 92,
  "status": "Applied"
}

Statuses:

Saved
Ready
Applied
OA
Interview
Rejected
Offer

⸻

Phase 7: Application Agent

Important:

Do NOT start here.

Most people want:

Step 1:
Auto Apply Everywhere

Bad idea.

First:

Find Good Jobs

Then:

Generate Good Resume

Then:

Apply

⸻

V1

Human Approval

Job Found
     ↓
Resume Generated
     ↓
ATS 90
     ↓
Approve?
     ↓
Apply

Much safer.

⸻

Phase 8: Interview Intelligence

After application:

Agent researches:

* Company
* Interview rounds
* Technologies
* Typical questions

Sources:

* Reddit
* Glassdoor
* Engineering blogs

Store:

{
  "company": "Example",
  "expected_rounds": [
    "Recruiter",
    "Technical",
    "System Design"
  ]
}

⸻

Phase 9: Analytics Engine

Track:

Applications Sent
Callbacks
Interviews
Offers

Metrics:

Resume Success Rate
ATS Average
Best Companies
Best Resume Version
Most Effective Keywords

⸻

Phase 10: Self-Learning Agent

Future version.

Example:

Resume A:
20% callback
Resume B:
3% callback

Agent learns:

Resume A works better

Future resumes become closer to A.

This is where the system becomes genuinely intelligent rather than a collection of prompts glued together with optimism.

⸻

Recommended Tech Stack

Since your long-term goal is AI Engineering:

Frontend

* Next.js App Router
* ShadCN
* Tailwind

Backend

* FastAPI

Database

* PostgreSQL

ORM

* SQLAlchemy

AI

* OpenAI initially
* Later DeepSeek/Qwen

Workflow

* n8n

Browser Automation

* Playwright

Storage

* MinIO (local)
* S3 (production)

Vector DB (Later)

* Qdrant

⸻

What We Build First

Not n8n.

Not AI.

Not scraping.

First, define the core database schema and architecture.

If the data model is wrong, every workflow becomes a carefully automated mess. The database is the skeleton. Everything else is just organs arguing with each other.