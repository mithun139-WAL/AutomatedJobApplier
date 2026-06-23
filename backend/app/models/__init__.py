"""
Central models registry.

Import this module early (e.g., in main.py or database.py) to ensure all
SQLAlchemy models are registered before any mapper configuration occurs.
This resolves circular dependency issues between domains.

Import order matters due to cross-domain relationships:
- Identity is the root (no dependencies)
- ATS is referenced by Resume
- Jobs is referenced by Resume and Applications
- Resume references ATS
- Applications references Resume and Jobs
- Others follow...
"""

# Import all domain models to register them with SQLAlchemy's Base.metadata
from app.domains.identity import models as identity_models  # noqa: F401
from app.domains.ats import models as ats_models  # noqa: F401 - Resume references ATSOptimizationRun
from app.domains.jobs import models as jobs_models  # noqa: F401
from app.domains.resume import models as resume_models  # noqa: F401
from app.domains.applications import models as applications_models  # noqa: F401
from app.domains.interviews import models as interviews_models  # noqa: F401
from app.domains.ai import models as ai_models  # noqa: F401
from app.domains.analytics import models as analytics_models  # noqa: F401
from app.domains.research import models as research_models  # noqa: F401
from app.core.audit import AuditLog  # noqa: F401