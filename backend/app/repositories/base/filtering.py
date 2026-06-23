from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import Any


class FilterOperator(enum.Enum):
    """Supported filter operations for query building."""

    EQ = "eq"
    NEQ = "neq"
    GT = "gt"
    GTE = "gte"
    LT = "lt"
    LTE = "lte"
    IN = "in"
    NOT_IN = "not_in"
    LIKE = "like"
    ILIKE = "ilike"
    CONTAINS = "contains"
    OVERLAP = "overlap"
    IS_NULL = "is_null"
    NOT_NULL = "not_null"
    JSON_EXTRACT = "json_extract"


@dataclass
class FilterSpec:
    """A single filter condition."""

    field: str
    op: FilterOperator
    value: Any = None


@dataclass
class FilterSet:
    """A conjunction (AND) of filter specifications."""

    filters: list[FilterSpec] = field(default_factory=list)


class SortDirection(enum.Enum):
    ASC = "asc"
    DESC = "desc"


@dataclass
class SortSpec:
    """A single sort specification."""

    field: str
    direction: SortDirection = SortDirection.ASC
