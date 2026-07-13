# Frontend Integration Audit

## Component ↔ API ↔ Service ↔ Database Matrix

---

## 1. JOBS PAGE (`/jobs`)

| UI Component | API Endpoint | Backend Service | Database Table | Status |
|---|---|---|---|---|
| Job list table | `GET /api/v1/jobs/search` | `JobRepository.search` | `jobs` | ✅ |
| Manual job entry form | `POST /api/v1/jobs` | `JobRepository.create` | `jobs` | ✅ |
| Import from URL | `POST /api/v1/jobs/import` | `JobImportService` | `jobs` | ✅ |
| MATCH button | `POST /api/v1/jobs/{id}/match` | `JobService.match_job()` | `job_matches` | ✅ |
| ATS button | `POST /api/v1/ats/evaluate-ai` | `ResumeService.evaluate_resume()` | `ats_evaluations` | ✅ |
| VERSIONS browser | `GET /api/v1/jobs/{id}/versions` | `ResumeVersionRepository.list_by_job` | `resume_versions` | ✅ |

### Missing Integrations
- None identified — all existing job page features are connected

---

## 2. RESUMES PAGE (`/resumes`)

| UI Component | API Endpoint | Backend Service | Database Table | Status |
|---|---|---|---|---|
| Resume list table | `GET /api/v1/resumes` | `MasterResumeRepository.list_by_user` | `master_resumes` | ✅ |
| Upload zone (PDF/DOCX) | `POST /api/v1/resumes/upload` | `ResumeUploadService` | `resume_files`, `resume_versions` | ✅ |
| Manual entry form | `POST /api/v1/resumes` | `MasterResumeRepository.create` | `master_resumes` | ✅ |
| Edit resume | `PUT /api/v1/resumes/{id}` | `MasterResumeRepository.update` | `master_resumes` | ✅ |
| Delete resume | `DELETE /api/v1/resumes/{id}` | `MasterResumeRepository.soft_delete` | `master_resumes` | ✅ |
| ATS Evaluation tab | `POST /api/v1/jobs/{id}/match` | `ResumeService.evaluate_resume()` | `ats_evaluations` | ✅ *New* |
| Resume Tailor tab | `POST /api/v1/jobs/{id}/tailor` | `ResumeService.tailor_resume()` | `resume_versions` | ✅ *New* |

### Missing Integrations
- Resume embedding generation not exposed in UI (used internally for matching)

---

## 3. COVER LETTERS PAGE (`/cover-letters`) — **New**

| UI Component | API Endpoint | Backend Service | Database Table | Status |
|---|---|---|---|---|
| Job selector | `GET /api/v1/jobs/search` | `JobRepository.search` | `jobs` | ✅ |
| Resume selector | `GET /api/v1/resumes` | `MasterResumeRepository.list_by_user` | `master_resumes` | ✅ |
| Generate button | `POST /api/v1/cover-letters/generate` | `CoverLetterService.generate_cover_letter()` | `cover_letters` | ✅ *New* |
| Copy button | N/A — client-side | N/A | N/A | ✅ *New* |
| Download button | N/A — client-side | N/A | N/A | ✅ *New* |
| History panel | `GET /api/v1/cover-letters/by-job/{id}` | `CoverLetterRepository.list_by_job` | `cover_letters` | ✅ *New* |
| Clear button | N/A — client-side | N/A | N/A | ✅ *New* |

---

## 4. COMPANY RESEARCH PAGE (`/research`) — **New**

| UI Component | API Endpoint | Backend Service | Database Table | Status |
|---|---|---|---|---|
| Job selector | `GET /api/v1/jobs/search` | `JobRepository.search` | `jobs` | ✅ |
| Company name input | N/A — form state | N/A | N/A | ✅ |
| Research button | `POST /api/v1/ai/agents/company-research` | `InterviewService.research_company()` | `company_research` | ✅ *New* |
| Results display | N/A — response data | N/A | N/A | ✅ *New* |

---

## 5. INTERVIEW PREP PAGE (`/interviews/prep`) — **New**

| UI Component | API Endpoint | Backend Service | Database Table | Status |
|---|---|---|---|---|
| Job selector | `GET /api/v1/jobs/search` | `JobRepository.search` | `jobs` | ✅ |
| Resume selector | `GET /api/v1/resumes` | `MasterResumeRepository.list_by_user` | `master_resumes` | ✅ |
| Prep button | `POST /api/v1/ai/agents/interview-prep` | `InterviewService.prepare_interview()` | `interview_preparation` | ✅ *New* |
| Questions display | N/A — response data | N/A | N/A | ✅ *New* |
| Topics display | N/A — response data | N/A | N/A | ✅ *New* |
| Stories display | N/A — response data | N/A | N/A | ✅ *New* |

---

## 6. ANALYTICS PAGE (`/analytics`)

| UI Component | API Endpoint | Backend Service | Database Table | Status |
|---|---|---|---|---|
| KPI cards | `GET /api/v1/applications` | `ApplicationRepository.list_by_user` | `applications` | ✅ |
| Pipeline bar chart | `GET /api/v1/applications/stats/funnel` | `ApplicationRepository.get_funnel_stats` | `applications` | ✅ |
| Status pie chart | `GET /api/v1/applications/stats/funnel` | `ApplicationRepository.get_funnel_stats` | `applications` | ✅ |
| AI Insights button | `POST /api/v1/ai/agents/analytics` | `AnalyticsService.generate_analytics()` | various | ✅ *New* |

### Missing Integrations
- ATS score trend chart — endpoint exists (`GET /api/v1/analytics/metrics/applications/trend`) but not connected in UI
- Match score trend — no dedicated frontend component yet

---

## 7. INTERVIEWS PAGE (`/interviews`)

| UI Component | API Endpoint | Backend Service | Database Table | Status |
|---|---|---|---|---|
| Pipeline list | `GET /api/v1/applications` | `ApplicationRepository.list_by_user` | `applications` | ✅ |
| Stat cards | N/A — computed client-side | N/A | N/A | ✅ |

### Missing Integrations
- Interview prep link now connects to `/interviews/prep` via sidebar sub-nav

---

## 8. APPLICATION DETAIL PAGE (`/applications/[id]`)

| UI Component | API Endpoint | Backend Service | Database Table | Status |
|---|---|---|---|---|
| Application detail | `GET /api/v1/applications/{id}` | `ApplicationRepository.get_by_id` | `applications` | ✅ |
| Events timeline | `GET /api/v1/applications/{id}/events` | `ApplicationEventRepository.list` | `application_events` | ✅ |
| Status update | `PATCH /api/v1/applications/{id}` | `ApplicationService.update_status` | `applications` | ✅ |
| Withdraw | `DELETE /api/v1/applications/{id}` | `ApplicationService.withdraw` | `applications` | ✅ |
| Notes auto-save | `PATCH /api/v1/applications/{id}` | `ApplicationService.update` | `applications` | ✅ |

---

## 9. SYS CONSOLE (`/observability`)

| UI Component | API Endpoint | Backend Service | Database Table | Status |
|---|---|---|---|---|
| Agent dashboard | `GET /api/v1/observability/dashboard` | `ObservabilityService.get_dashboard` | `agent_runs` | ✅ |
| Agent runs table | `GET /api/v1/ai/agent-runs` | `AgentService.list_runs` | `agent_runs` | ✅ |
| Run detail modal | `GET /api/v1/ai/agent-runs/{id}` | `AgentService.get_run_detail` | `agent_runs`, `llm_responses` | ✅ |
| CLI commands | Various POST endpoints | Various agent services | `agent_runs` | ✅ |

---

## ENDPOINT USAGE SUMMARY

| Category | Total | Used | Unused | Coverage |
|---|---|---|---|---|
| Identity | 8 | 3 (login, signup, me) | 5 | 38% |
| Resume | 10 | 7 | 3 (version diff, approve, create version) | 70% |
| Jobs | 14 | 8 | 6 (saved/rejected lists) | 57% |
| ATS | 2 | 2 | 0 | 100% |
| Applications | 6 | 5 | 1 | 83% |
| Interviews | 2 | 1 | 1 | 50% |
| **AI** | **11** | **8** | **3** (job-scrape, resume-tailor direct) | **73%** |
| Analytics | 2 | 1 | 1 | 50% |
| Research | 3 | 0 | 3 | 0% |
| Cover Letters | 6 | 4 | 2 | 67% |
| Observability | 3 | 3 | 0 | 100% |

---

## BROKEN INTEGRATIONS

| Path | Issue | Status |
|---|---|---|
| `POST /api/v1/ai/agents/resume-tailor` | Exists but no direct UI call (used via `/jobs/{id}/tailor`) | ✅ Wired via job tailoring |
| `POST /api/v1/ai/agents/job-scrape` | Exists, only callable from CLI in Sys Console | ✅ Intended |
| `GET /api/v1/resumes/versions/{version_id}/diff/{new_id}` | Diff endpoint exists but not exposed in UI | ⬜ Low priority |

---

## MISSING INTEGRATIONS

| Feature | Endpoint | Priority |
|---|---|---|
| ATS score trend chart | `GET /api/v1/analytics/metrics/applications/trend` | Medium |
| Resume version diff UI | `GET /api/v1/resumes/versions/{v1}/diff/{v2}` | Low |
| Saved/rejected job lists | `GET /api/v1/jobs/saved`, `/api/v1/jobs/rejected` | Low |
