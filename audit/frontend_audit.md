Frontend Phase 0 Stabilization Audit
===================================

Scope
-----
Inspected frontend Next.js app under frontend/src and chrome-extension. Focus: pages, components, API integrations, and missing/unused components.

Pages Verified
--------------
- Dashboard (frontend/src/app/(dashboard)/page.tsx and analytics/observability pages)
  - Existing Features: Dashboard layout, analytics widgets, observability console components
  - Connected APIs: /api/v1/analytics/dashboard, /api/v1/observability/* (via frontend API client)
  - Missing APIs: Some analytics endpoints call back-end services that use uuid.uuid4() user IDs; ensure API expects authenticated user
  - Missing Components: None critical

- Resume pages (frontend/src/app/(dashboard)/resumes/page.tsx and [id]/page.tsx)
  - Existing Features: List resumes, resume detail, version listing
  - Connected APIs: /api/v1/resumes endpoints
  - Missing APIs: Upload flow requires /resumes/upload; ensure cookie/JWT auth is wired (useAuth hook) and S3 presigned urls are supported
  - Missing Components: File uploader component appears present

- Jobs (frontend/src/app/(dashboard)/jobs/page.tsx)
  - Existing Features: Job list and search UI
  - Connected APIs: /api/v1/jobs/search, /api/v1/jobs/* endpoints
  - Missing APIs: Job import/backfill that requires job scraper; verify backend job import endpoint works with extension

- Applications (frontend/src/app/(dashboard)/applications/page.tsx and detail)
  - Existing Features: Application list and detail panels
  - Connected APIs: /api/v1/applications
  - Missing APIs: Status update flows and application event streams rely on backend endpoints that are implemented

- Interview Prep (frontend/src/app/(dashboard)/interviews/page.tsx)
  - Existing Features: Interview listing
  - Connected APIs: /api/v1/interviews
  - Missing APIs: Interview preparation generation via AI is available via /api/v1/agents/interview-prep

- Settings (profile pages under (dashboard)/profile)
  - Existing Features: Profile, preferences pages
  - Connected APIs: /api/v1/auth/me, /api/v1/auth/users/{id}/preferences

Broken / Missing API Integrations
--------------------------------
- Authentication: Frontend uses cookie-based or token-based flows (useAuth hook). Backend auth endpoints set cookies via set_auth_cookies in identity.router. Ensure Next.js fetch includes credentials. If not configured, many endpoints will fail auth.
- AI Agent endpoints: Frontend calls agent endpoints but backend often uses ephemeral uuid.uuid4() as user_id. This will cause mismatches for objects expected under current_user. Recommendation: enforce authenticated user on frontend and require backend to use current_user.

Unused Components
-----------------
- Several shared UI components exist (Button, Header, Sidebar). No obvious unused components found but a formal code search for unused exports would be recommended.

Recommendations
---------------
1. Verify client-side requests include credentials (fetch with credentials: 'include') for cookie-auth flow.
2. Align frontend expectations about user-scoped data with backend (do not assume API will generate consistent user data when backend uses uuid.uuid4()).

Evidence
--------
- Frontend files: frontend/src/app/(dashboard)/*, frontend/src/hooks/useAuth.tsx, frontend/src/lib/api.ts
