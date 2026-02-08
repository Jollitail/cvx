"""Person and entity resolution models."""

from datetime import datetime

from sqlalchemy import BigInteger, DateTime, Float, Index, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from tesseract.db.postgres import Base


class Person(Base):
    """A canonical person entity (the resolved identity)."""

    __tablename__ = "persons"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    canonical_name: Mapped[str] = mapped_column(String(500), nullable=False)
    given_name: Mapped[str | None] = mapped_column(String(200))
    family_name: Mapped[str | None] = mapped_column(String(200))
    middle_name: Mapped[str | None] = mapped_column(String(200))

    # Classification
    entity_type: Mapped[str] = mapped_column(
        String(50), nullable=False, default="person"
    )  # person, organisation
    role: Mapped[str | None] = mapped_column(String(200))  # councillor, mp, senator, etc.
    party: Mapped[str | None] = mapped_column(String(200))
    electorate: Mapped[str | None] = mapped_column(String(200))
    jurisdiction: Mapped[str | None] = mapped_column(
        String(50)
    )  # federal, state_vic, local_melbourne

    # Metadata
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    metadata: Mapped[dict] = mapped_column(JSONB, default=dict)

    # Audit
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    __table_args__ = (
        Index("idx_persons_name", "canonical_name"),
        Index("idx_persons_family", "family_name"),
        Index("idx_persons_type", "entity_type"),
        Index("idx_persons_jurisdiction", "jurisdiction"),
    )


class SourceRecord(Base):
    """A raw record from a specific data source, linked to a canonical entity."""

    __tablename__ = "source_records"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    entity_id: Mapped[int | None] = mapped_column(BigInteger, index=True)
    source_type: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # mcc, aec, asic, tvfy, etc.
    source_id: Mapped[str | None] = mapped_column(String(200))
    source_url: Mapped[str | None] = mapped_column(Text)

    raw_data: Mapped[dict] = mapped_column(JSONB, nullable=False)
    normalized_data: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)

    ingested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    source_updated: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    __table_args__ = (
        Index("idx_source_records_source", "source_type", "source_id"),
    )


class EntityAlias(Base):
    """Known names/aliases for an entity."""

    __tablename__ = "entity_aliases"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    entity_id: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    alias_name: Mapped[str] = mapped_column(String(500), nullable=False, index=True)
    alias_type: Mapped[str | None] = mapped_column(String(50))  # formal, title, abbreviation
    source_type: Mapped[str | None] = mapped_column(String(50))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class EntityResolutionLog(Base):
    """Audit log for all entity resolution decisions."""

    __tablename__ = "entity_resolution_log"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    entity_a_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    entity_b_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    action: Mapped[str] = mapped_column(
        String(20), nullable=False
    )  # auto_merge, manual_merge, manual_reject, auto_reject
    match_score: Mapped[float | None] = mapped_column(Float)
    decided_by: Mapped[str | None] = mapped_column(String(100))  # 'system' or reviewer
    decided_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    reason: Mapped[str | None] = mapped_column(Text)
    splink_details: Mapped[dict | None] = mapped_column(JSONB)
