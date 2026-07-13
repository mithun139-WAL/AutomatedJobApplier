# UI Component Map

## Shared AI Components (`src/components/ai/`)

| Component | Props | States | Used In |
|---|---|---|---|
| `ScoreGauge` | score, maxScore, label, size | N/A — pure SVG | ResumeAIPanel (ATS eval) |
| `SkillsMatrix` | matched: string[], missing: string[] | N/A — pure render | Jobs page (match results) |
| `SuggestionCard` | title, items: {text, priority}[] | N/A — pure render | ResumeAIPanel (strengths/weaknesses/recommendations) |
| `CompareView` | original, tailored, changes | side-by-side / inline mode toggle | ResumeAIPanel (tailor results) |
| `LoadingSkeleton` | lines | N/A — pure render | All pages |
| `ScoreSkeleton` | none | N/A — pure render | ResumeAIPanel |
| `TableSkeleton` | rows | N/A — pure render | Resume list |
| `EmptyState` | icon, title, description, action | N/A — pure render | Cover Letters, Research, Interview Prep, ResumeAIPanel |
| `ResumeAIPanel` | resumeId, resumeContent | ats / tailor tab, loading, error, empty, success | Resumes page |

## Shared Layout Components (`src/components/shared/`)

| Component | Purpose | States | Pages |
|---|---|---|---|
| `Sidebar` | Navigation menu | N/A — static | All dashboard pages |
| `Header` | Logout button | N/A — static | All dashboard pages |
| `Providers` | QueryClient + AuthProvider | N/A — wrapper | Root layout |
| `withAuth` | Auth guard HOC | loading, redirect | Dashboard layout |

## UI Primitives (`src/components/ui/`)

| Component | Variants | States | Used By |
|---|---|---|---|
| `Button` | default, outline, secondary, ghost, destructive, link | disabled, loading | All pages |

## Page Components

### Jobs Page (`/jobs`)
| Sub-Component | Trigger | States | API |
|---|---|---|---|
| Job table | Auto-load | loading, empty, populated | GET /jobs/search |
| MatchReportPanel | MATCH button | loading, error, empty, success | POST /jobs/{id}/match |
| ATSReportPanel | ATS button | loading, error, empty, success | POST /ats/evaluate-ai |
| VersionBrowserPanel | VERSIONS button | loading, empty, success | GET /jobs/{id}/versions |
| Upload form | MANUAL_ENTRY button | form, submitting, success, error | POST /jobs |
| Import form | IMPORT button | form, submitting, success, error | POST /jobs/import |

### Resumes Page (`/resumes`)
| Sub-Component | Trigger | States | API |
|---|---|---|---|
| Resume table | Auto-load | loading, empty, populated | GET /resumes |
| Upload zone | UPLOAD button | drag-over, file-selected, uploading, done, error | POST /resumes/upload |
| Manual form | MANUAL_ENTRY button | form, submitting | POST /resumes |
| Inspection panel | Row click | profile/ai tab, viewing, editing, deleting | Various |
| ResumeAIPanel | AI_FEATURES tab | ats/tailor tab, loading, error, empty, success | Various |

### Cover Letters Page (`/cover-letters`)
| Sub-Component | Trigger | States | API |
|---|---|---|---|
| Job selector | Page load | loading, populated | GET /jobs/search |
| Resume selector | Page load | loading, populated | GET /resumes |
| Generate button | User click | idle, generating, error, success | POST /cover-letters/generate |
| Content display | After generate | empty, content, error | N/A |
| History panel | HISTORY button | loading, empty, populated | GET /cover-letters/by-job/{id} |

### Research Page (`/research`)
| Sub-Component | Trigger | States | API |
|---|---|---|---|
| Job selector | Page load | loading, populated | GET /jobs/search |
| Company input | Manual entry | focused, filled | N/A |
| Research button | User click | idle, researching, error, success | POST /ai/agents/company-research |
| Results display | After research | empty, sections | N/A |

### Interview Prep Page (`/interviews/prep`)
| Sub-Component | Trigger | States | API |
|---|---|---|---|
| Job selector | Page load | loading, populated | GET /jobs/search |
| Resume selector | Page load | loading, populated | GET /resumes |
| Round type selector | Page load | N/A — static | N/A |
| Prep button | User click | idle, preparing, error, success | POST /ai/agents/interview-prep |
| Results sections | After prep | empty, questions, topics, tips, stories | N/A |

### Analytics Page (`/analytics`)
| Sub-Component | Trigger | States | API |
|---|---|---|---|
| KPI cards | Auto-load | loading, populated | GET /applications |
| Pipeline bar chart | Auto-load | loading, empty, populated | GET /applications/stats/funnel |
| Status pie chart | Auto-load | loading, empty, populated | GET /applications/stats/funnel |
| AI Insights panel | AI_INSIGHTS button | hidden, loading, error, populated | POST /ai/agents/analytics |

## State Management Map

| State Type | Tool | Usage |
|---|---|---|
| Server state | TanStack Query v5 | All API data fetching |
| Server mutations | TanStack Query v5 | All POST/PUT/DELETE operations |
| UI state | React useState | Form inputs, modal visibility, active tabs, edit mode |
| Auth state | React Context | User session, login/logout |
| No global state store | — | Redux/Zustand NOT used |

## Loading States Summary

| Component | Skeleton | Spinner | Text |
|---|---|---|---|
| ScoreGauge | ScoreSkeleton | — | — |
| Resume table | TableSkeleton | — | "FETCHING..." |
| Cover letter content | LoadingSkeleton | — | — |
| Research results | LoadingSkeleton | — | — |
| Interview prep results | LoadingSkeleton | — | — |
| AI analytics | LoadingSkeleton | — | — |
| ATS evaluation | LoadingSkeleton | — | — |
| Tailor results | LoadingSkeleton | — | — |
| General page loading | — | — | "LOADING..." |

## Error States Summary

| Component | Error Display |
|---|---|
| All mutations | Red border with error message |
| ATS evaluation | Red border + ERROR: message |
| Tailor | Red border + ERROR: message |
| Cover letter | Red border + ERROR: message |
| Research | Red border + ERROR: message |
| Interview prep | Red border + ERROR: message |
| AI analytics | Red border + ERROR: message |

## Empty States

| Page | Empty State Content |
|---|---|
| Resumes | "DATABASE: NO_ENTRIES" with upload prompt |
| Cover Letters | "NO_CONTENT" with generate action |
| Research | "NO_RESEARCH" with company entry prompt |
| Interview Prep | "NO_PREP_YET" with job details prompt |
| Analytics charts | "No data yet" |
| Cover letter history | "NO PREVIOUS VERSIONS" |
