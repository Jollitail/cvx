"""Profile API endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from tesseract.db.postgres import get_db
from tesseract.models.person import Person

router = APIRouter()


class PersonResponse(BaseModel):
    """API response schema for a person."""

    id: int
    canonical_name: str
    given_name: str | None = None
    family_name: str | None = None
    entity_type: str
    role: str | None = None
    party: str | None = None
    electorate: str | None = None
    jurisdiction: str | None = None
    confidence: float

    model_config = {"from_attributes": True}


class PersonListResponse(BaseModel):
    """Paginated list of persons."""

    items: list[PersonResponse]
    total: int
    page: int
    page_size: int


@router.get("", response_model=PersonListResponse)
async def list_profiles(
    page: int = 1,
    page_size: int = 50,
    entity_type: str | None = None,
    jurisdiction: str | None = None,
    search: str | None = None,
    db: AsyncSession = Depends(get_db),
) -> PersonListResponse:
    """List person profiles with optional filtering."""
    query = select(Person).where(Person.deleted_at.is_(None))

    if entity_type:
        query = query.where(Person.entity_type == entity_type)
    if jurisdiction:
        query = query.where(Person.jurisdiction == jurisdiction)
    if search:
        query = query.where(Person.canonical_name.ilike(f"%{search}%"))

    # Count total
    count_query = select(Person.id).where(Person.deleted_at.is_(None))
    if entity_type:
        count_query = count_query.where(Person.entity_type == entity_type)
    if jurisdiction:
        count_query = count_query.where(Person.jurisdiction == jurisdiction)
    if search:
        count_query = count_query.where(Person.canonical_name.ilike(f"%{search}%"))

    result = await db.execute(count_query)
    total = len(result.all())

    # Fetch page
    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    items = result.scalars().all()

    return PersonListResponse(
        items=[PersonResponse.model_validate(p) for p in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{profile_id}", response_model=PersonResponse)
async def get_profile(
    profile_id: int,
    db: AsyncSession = Depends(get_db),
) -> PersonResponse:
    """Get a single person profile by ID."""
    result = await db.execute(
        select(Person).where(Person.id == profile_id, Person.deleted_at.is_(None))
    )
    person = result.scalar_one_or_none()
    if person is None:
        raise HTTPException(status_code=404, detail="Profile not found")
    return PersonResponse.model_validate(person)
