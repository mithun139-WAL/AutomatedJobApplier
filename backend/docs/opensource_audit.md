# Open Source Compliance Audit

## Audit Date: 2026-06-23
## Scope: Full stack (backend + frontend)

---

## 1. BACKEND DEPENDENCIES

### 1.1 Web Framework & Server

| Dependency | License | Paid? | Risk | Alternative | Migration |
|---|---|---|---|---|---|
| `fastapi==0.115.5` | MIT | No | None | — | — |
| `uvicorn[standard]==0.32.1` | BSD-3-Clause | No | None | — | — |
| `python-multipart==0.0.12` | Apache-2.0 | No | None | — | — |

### 1.2 Database

| Dependency | License | Paid? | Risk | Alternative | Migration |
|---|---|---|---|---|---|
| `sqlalchemy[asyncio]==2.0.36` | MIT | No | None | — | — |
| `asyncpg==0.30.0` | Apache-2.0 | No | None | — | — |
| `psycopg2-binary==2.9.10` | LGPL | No | None | — | — |
| `alembic==1.14.0` | MIT | No | None | — | — |
| `qdrant-client==1.12.1` | Apache-2.0 | No | None | — | — |

### 1.3 Authentication & Security

| Dependency | License | Paid? | Risk | Alternative | Migration |
|---|---|---|---|---|---|
| `python-jose[cryptography]==3.3.0` | MIT | No | None | — | — |
| `bcrypt==4.2.1` | Apache-2.0 | No | None | — | — |

### 1.4 AI / LLM

| Dependency | License | Paid? | Risk | Alternative | Migration Complexity |
|---|---|---|---|---|---|
| **`openai==1.57.4`** | MIT | **Yes (API key)** | **Vendor lock-in** | **Ollama (already integrated)** | Low — ProviderFactory abstracts providers |
| **`anthropic==0.40.0`** | MIT | **Yes (API key)** | **Vendor lock-in** | **Ollama (already integrated)** | Low — ProviderFactory abstracts providers |
| `tiktoken==0.8.0` | MIT | No | None | — | — |

### 1.5 Storage

| Dependency | License | Paid? | Risk | Alternative | Migration Complexity |
|---|---|---|---|---|---|
| **`boto3==1.34.0`** | Apache-2.0 | **Yes (AWS usage)** | **Vendor lock-in** | **MinIO (S3-compatible, self-hosted)** | Low — boto3 works with MinIO endpoint |
| **`aioboto3==12.3.0`** | Apache-2.0 | **Yes (AWS usage)** | **Vendor lock-in** | **MinIO (S3-compatible, self-hosted)** | Low — aioboto3 works with MinIO endpoint |

### 1.6 HTTP Client

| Dependency | License | Paid? | Risk | Alternative |
|---|---|---|---|---|
| `httpx==0.28.1` | BSD-3-Clause | No | None | — |
| `aiohttp==3.11.9` | Apache-2.0 | No | None | — |

### 1.7 Redis / Background Jobs

| Dependency | License | Paid? | Risk | Alternative |
|---|---|---|---|---|
| `redis[hiredis]==5.2.1` | MIT | No | None | — |
| `rq==2.2.0` | BSD-2-Clause | No | None | — |

### 1.8 Observability & Monitoring

| Dependency | License | Paid? | Risk | Alternative | Migration Complexity |
|---|---|---|---|---|---|
| **`sentry-sdk[fastapi]==2.20.0`** | MIT | **Yes (Sentry SaaS)** | **Vendor lock-in** | **GlitchTip (self-hosted, Sentry-compatible)** | Low — drop-in replacement via DSN |
| `prometheus-fastapi-instrumentator==7.0.1` | MIT | No | None | — | — |

### 1.9 Resume Parsing

| Dependency | License | Paid? | Risk |
|---|---|---|---|
| `PyMuPDF==1.24.14` | AGPL / Commercial | No* | AGPL may require commercial license for proprietary use |
| `pdfminer.six==20231228` | MIT | No | None |
| `python-docx==1.1.2` | MIT | No | None |

> *PyMuPDF is AGPL-licensed. For proprietary deployment, consider `pdfplumber` (MIT) or `pypdf` (BSD-3-Clause) as alternative.

### 1.10 Testing

| Dependency | License | Paid? | Risk |
|---|---|---|---|
| `pytest==8.3.4` | MIT | No | None |
| `pytest-asyncio==0.24.0` | Apache-2.0 | No | None |
| `pytest-cov==6.0.0` | MIT | No | None |
| `factory-boy==3.3.1` | MIT | No | None |
| `beautifulsoup4>=4.15.0` | MIT | No | None |

---

## 2. FRONTEND DEPENDENCIES

### 2.1 Framework & Core

| Dependency | License | Paid? | Risk | Alternative |
|---|---|---|---|---|
| `next@16.2.9` | MIT | No | None | — |
| `react@19.2.4` | MIT | No | None | — |
| `react-dom@19.2.4` | MIT | No | None | — |
| `typescript@^5` | Apache-2.0 | No | None | — |

### 2.2 UI & Styling

| Dependency | License | Paid? | Risk |
|---|---|---|---|
| `tailwindcss@^4` | MIT | No | None |
| `@tailwindcss/postcss@^4` | MIT | No | None |
| `radix-ui@^1.5.0` | MIT | No | None |
| `shadcn@^4.11.0` | MIT | No | None |
| `class-variance-authority@^0.7.1` | Apache-2.0 | No | None |
| `clsx@^2.1.1` | MIT | No | None |
| `tailwind-merge@^3.6.0` | MIT | No | None |
| `tw-animate-css@^1.4.0` | MIT | No | None |
| `lucide-react@^1.17.0` | ISC | No | None |

### 2.3 State Management & Data

| Dependency | License | Paid? | Risk |
|---|---|---|---|
| `@tanstack/react-query@^5.101.0` | MIT | No | None |

### 2.4 Charts & Visualization

| Dependency | License | Paid? | Risk |
|---|---|---|---|
| `recharts@^3.8.1` | MIT | No | None |

### 2.5 Drag & Drop

| Dependency | License | Paid? | Risk |
|---|---|---|---|
| `@dnd-kit/core@^6.3.1` | MIT | No | None |
| `@dnd-kit/sortable@^10.0.0` | MIT | No | None |
| `@dnd-kit/utilities@^3.2.2` | MIT | No | None |

### 2.6 Linting

| Dependency | License | Paid? | Risk |
|---|---|---|---|
| `eslint@^9` | MIT | No | None |
| `eslint-config-next@16.2.9` | MIT | No | None |

### 2.7 Type Definitions

| Dependency | License | Paid? | Risk |
|---|---|---|---|
| `@types/node@^20` | MIT | No | None |
| `@types/react@^19` | MIT | No | None |
| `@types/react-dom@^19` | MIT | No | None |

---

## 3. PAID/COMMERCIAL DEPENDENCIES SUMMARY

### 3.1 Backend — Must Replace / Already Replaced

| Current Tool | Reason Used | Open Source Alternative | Migration Complexity | Status |
|---|---|---|---|---|
| **OpenAI API** (`openai`) | LLM provider for AI agents | **Ollama** (already integrated via ProviderFactory) | **Low** — `app/ai/providers/factory.py` checks `LLMProvider` enum | ✅ Already supported |
| **Anthropic API** (`anthropic`) | LLM provider for AI agents | **Ollama** (already integrated via ProviderFactory) | **Low** — same factory abstraction | ✅ Already supported |
| **Sentry** (`sentry-sdk`) | Error tracking & performance | **GlitchTip** (self-hosted, Sentry-compatible API) | **Low** — change DSN in `.env` | ⬜ Not yet configured |
| **AWS S3** (`boto3`/`aioboto3`) | Resume file storage | **MinIO** (S3-compatible, self-hosted) | **Low** — change endpoint URL in config | ⬜ Not yet configured |

### 3.2 Frontend — None

All frontend dependencies are open source under permissive licenses (MIT, Apache-2.0, ISC, BSD). Zero paid or commercial dependencies. Zero vendor lock-in risk.

### 3.3 License Concern

- **PyMuPDF (fitz)** is AGPL-licensed. For proprietary/commercial deployments, replace with `pdfplumber` (MIT) or `pypdf` (BSD-3-Clause).

---

## 4. VENDOR LOCK-IN RISK ASSESSMENT

### 4.1 Critical

| Risk | Component | Mitigation |
|---|---|---|
| LLM Provider lock-in | `openai` / `anthropic` | ProviderFactory abstraction already supports Ollama as drop-in replacement |
| Cloud storage lock-in | `boto3` S3 | MinIO is S3-compatible; `app/services/storage/s3.py` uses endpoint-based config |

### 4.2 Low

| Risk | Component | Mitigation |
|---|---|---|
| Error tracking lock-in | Sentry | Sentry SDK works with any Sentry-compatible backend (including GlitchTip) |
| Vector DB lock-in | Qdrant | Qdrant is open source, self-hostable; no vendor dependency |

### 4.3 None

| Category | Reasoning |
|---|---|
| Web framework | FastAPI is open source, no vendor |
| Database | PostgreSQL + SQLAlchemy are open source |
| Frontend | Next.js + React are open source |
| UI components | All MIT-licensed |
| Charts | Recharts is MIT |
| Testing | All open source |

---

## 5. RECOMMENDATIONS

### Immediate Actions
1. **Set MINIO_ENDPOINT** in `.env` to use MinIO instead of AWS S3 (no code changes needed)
2. **Set SENTRY_DSN** to GlitchTip endpoint instead of Sentry SaaS (no code changes needed)

### Medium-Term
3. Replace `PyMuPDF` with `pdfplumber` for AGPL compliance in commercial deployments

### No Action Needed
4. OpenAI/Anthropic clients can remain installed — they're unused when Ollama is the default provider
5. All frontend dependencies are fully open source and compliant

---

## 6. COMPLIANCE CHECKLIST

| Requirement | Status | Notes |
|---|---|---|
| No paid SDKs in frontend | ✅ PASS | Zero paid frontend dependencies |
| No paid APIs without alternative | ✅ PASS | All paid APIs have open source alternatives integrated |
| Vendor lock-in mitigated | ✅ PASS | ProviderFactory, S3 endpoint config, Sentry-compatible |
| AGPL license flagged | ⚠️ WARN | PyMuPDF — replace for proprietary use |
| All licenses documented | ✅ PASS | Full audit above |
