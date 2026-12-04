"""Pydantic v2 request/response schemas for the API."""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from .domain import Role, Severity, State


class CreateCaseRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    author_id: str = Field(min_length=1, max_length=120)
    clause_id: str = Field(default="EU_AIA_ART_9", min_length=1, max_length=80)


class AddRiskRequest(BaseModel):
    actor_id: str = Field(min_length=1, max_length=120)
    actor_role: Role
    title: str = Field(min_length=1, max_length=200)
    severity: Severity
    legal_citation: str = Field(default="", max_length=300)
    mitigation: str | None = Field(default=None, max_length=2000)
    tested: bool = False


class TransitionRequest(BaseModel):
    to_state: State
    actor_id: str = Field(min_length=1, max_length=120)
    actor_role: Role


class SignOffRequest(BaseModel):
    actor_id: str = Field(min_length=1, max_length=120)
    actor_role: Role


class RiskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    severity: Severity
    legal_citation: str
    mitigation: str | None
    tested: bool


class CaseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    tenant_id: str
    title: str
    author_id: str
    clause_id: str
    state: State
    reviewer_id: str | None
    risks: list[RiskResponse]


class AuditEventResponse(BaseModel):
    event_type: str
    actor_id: str
    actor_role: str
    from_state: str | None
    to_state: str | None
    created_at: str
    entry_hash: str
