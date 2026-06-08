"""One reported issue — what was found, why it matters, and what to do about it."""
from __future__ import annotations

import enum
import uuid

from sqlalchemy import Enum, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class FindingCategory(str, enum.Enum):
    CONTRADICTION = "contradiction"
    MISSING_REQUIREMENT = "missing_requirement"
    AMBIGUITY = "ambiguity"
    SECURITY = "security"
    SCALABILITY = "scalability"
    AVAILABILITY = "availability"
    IMPLEMENTATION_RISK = "implementation_risk"


class FindingSeverity(str, enum.Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class Finding(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "findings"

    analysis_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("analyses.id"), nullable=False)

    category: Mapped[FindingCategory] = mapped_column(
        Enum(FindingCategory, values_callable=lambda enum_cls: [member.value for member in enum_cls]),
        nullable=False,
    )
    severity: Mapped[FindingSeverity] = mapped_column(
        Enum(FindingSeverity, values_callable=lambda enum_cls: [member.value for member in enum_cls]),
        nullable=False,
    )
    source_agent: Mapped[str] = mapped_column(String(64), nullable=False)

    title: Mapped[str] = mapped_column(String(512), nullable=False)
    # These four mirror the reasoning contract every agent follows — keeping
    # them as separate columns is what lets the UI render each one in its own
    # labeled section instead of dumping a wall of text on the reviewer.
    evidence: Mapped[str | None] = mapped_column(Text, nullable=True)
    reasoning: Mapped[str | None] = mapped_column(Text, nullable=True)
    impact: Mapped[str | None] = mapped_column(Text, nullable=True)
    recommendation: Mapped[str | None] = mapped_column(Text, nullable=True)
    confidence: Mapped[float] = mapped_column(default=0.0)

    analysis: Mapped["Analysis"] = relationship(back_populates="findings")
