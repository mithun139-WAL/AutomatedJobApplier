# Performance Report

## Bundle Size Audit

### Current Frontend Dependencies

| Package | Approx Size (gzipped) | Critical? | Notes |
|---|---|---|---|
| `next` | 120KB | Yes | Framework |
| `react` + `react-dom` | 45KB | Yes | UI library |
| `@tanstack/react-query` | 14KB | Yes | Server state |
| `recharts` | 35KB | No (analytics only) | Charts — code-splittable |
| `lucide-react` | ~8KB (tree-shaken) | No | Icons — tree-shaken |
| `radix-ui` | ~15KB (tree-shaken) | No | UI primitives — tree-shaken |
| `class-variance-authority` + `clsx` + `tailwind-merge` | 3KB | Yes | Utilities |
| `tailwindcss` | ~20KB (CSS) | Yes | Styling |
| **Total estimated** | **~260KB** | | |

### New Components Bundle Impact

| Component | Est. Size (gzipped) | Impact |
|---|---|---|
| `ScoreGauge` | 0.8KB | Negligible |
| `SkillsMatrix` | 0.5KB | Negligible |
| `SuggestionCard` | 0.6KB | Negligible |
| `CompareView` | 1.2KB | Negligible |
| `LoadingSkeleton` | 0.4KB | Negligible |
| `EmptyState` | 0.5KB | Negligible |
| `ResumeAIPanel` | 2.5KB | Small |
| Cover Letters page | 3KB | Small |
| Research page | 3KB | Small |
| Interview Prep page | 4KB | Small |
| **New total** | **~16.5KB** | **6% increase** |

## API Call Analysis

### Current API Calls (Dashboard Pages)

| Page | Calls on Load | Frequency | Dedup Strategy |
|---|---|---|---|
| `/jobs` | 3 (jobs, resumes, companies) | Per visit | Query cache (stale: 30s) |
| `/resumes` | 1 (resumes) | Per visit | Query cache (stale: 30s) |
| `/applications` | 1 (apps) | Per visit | Query cache (stale: 30s) |
| `/applications/[id]` | 2 (app, events) | Per visit | Query cache (stale: 30s) |
| `/interviews` | 1 (apps) | Per visit | Query cache (stale: 30s) |
| `/analytics` | 2 (apps, funnel) | Per visit | Query cache (stale: 30s) |
| `/cover-letters` | 2 (jobs, resumes) | Per visit | Query cache (stale: 30s) |
| `/research` | 1 (jobs) | Per visit | Query cache (stale: 30s) |
| `/interviews/prep` | 2 (jobs, resumes) | Per visit | Query cache (stale: 30s) |

### Mutation Calls (User-Triggered)

| Action | Endpoint | Frequency |
|---|---|---|
| ATS Evaluation | POST /jobs/{id}/match | On demand |
| Resume Tailor | POST /jobs/{id}/tailor | On demand |
| Cover Letter | POST /cover-letters/generate | On demand |
| Company Research | POST /ai/agents/company-research | On demand |
| Interview Prep | POST /ai/agents/interview-prep | On demand |
| AI Analytics | POST /ai/agents/analytics | On demand |

### Query Cache Configuration

```typescript
// Current (from Providers.tsx):
new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      refetchOnWindowFocus: false,
      staleTime: 30000, // 30s
    },
  },
});
```

## Performance Improvements

### 1. Query Cache Deduplication
- All pages share the same query keys for shared resources (`jobs`, `resumes`)
- React Query automatically deduplicates concurrent requests
- `staleTime: 30s` prevents redundant refetches within same session

### 2. No Duplicate Requests
- Jobs data fetched once, reused across `cover-letters`, `research`, `interviews/prep` pages
- Resumes data fetched once, reused across `resumes`, `cover-letters`, `interviews/prep` pages

### 3. Code Splitting (Next.js App Router)
- Each page is automatically code-split by Next.js
- New pages don't affect initial bundle size
- `/analytics` page (with recharts) only loads charts when navigated to

### 4. Mutation Cache Invalidation
- After mutations, React Query invalidates relevant query keys
- Prevents stale data display without full page reload

## Recommendations

### High Priority
- Add `staleTime: 60000` for resume and job lists (data rarely changes during session)

### Medium Priority
- Implement optimistic updates for resume edit/delete mutations
- Add prefetching for jobs list on dashboard layout mount

### Low Priority
- Lazy load `recharts` for analytics page (already auto-split by App Router)
- Add `keepPreviousData` for job search pagination
