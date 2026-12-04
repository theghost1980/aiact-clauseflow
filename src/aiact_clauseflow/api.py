"""FastAPI application.

Tenant is resolved from the `X-Tenant-Id` header (in production this would come
from an authenticated session/JWT). Domain errors are mapped to 4xx responses.

Endpoints that return a case are annotated with the domain type (`Case`);
FastAPI serialises them through the declared `response_model`.
"""
from __future__ import annotations

import os

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse

from . import __version__
from .clauses.base import ClauseRegistry, registry
from .domain import (
    Case,
    IncompleteAssessment,
    NotAuthorised,
    TransitionNotAllowed,
    UnknownClause,
)
from .schemas import (
    AddRiskRequest,
    AuditEventResponse,
    CaseResponse,
    CreateCaseRequest,
    RiskResponse,
    SignOffRequest,
    TransitionRequest,
)
from .service import RiskWorkflowService
from .store import Database

# Environment variable that points at the SQLite file (default: in-memory).
DB_PATH_ENV = "AIACT_CLAUSEFLOW_DB"


def create_app(db: Database | None = None,
               clauses: ClauseRegistry | None = None) -> FastAPI:
    database = db or Database(os.environ.get(DB_PATH_ENV, ":memory:"))
    clause_registry = clauses or registry
    service = RiskWorkflowService(database, clause_registry)

    # FastAPI 0.165.1 enables native OpenTelemetry by default. Its logging path
    # calls opentelemetry._logs.get_logger(), which is incompatible with the
    # resolved opentelemetry-api 1.46.0 (TypeError at request time). We do not
    # use telemetry here, so disable it explicitly.
    app = FastAPI(
        title="aiact-clauseflow",
        version=__version__,
        telemetry={"tracing": False, "metrics": False, "logs": False},
    )
    app.state.db = database
    app.state.service = service

    def get_service() -> RiskWorkflowService:
        return service

    def get_tenant_id(x_tenant_id: str = Header(..., alias="X-Tenant-Id")) -> str:
        tenant_id = x_tenant_id.strip()
        if not tenant_id:
            raise HTTPException(status_code=422,
                                detail="X-Tenant-Id must not be empty or whitespace")
        return tenant_id

    @app.exception_handler(TransitionNotAllowed)
    async def _transition_not_allowed(request: Request, exc: TransitionNotAllowed):
        return JSONResponse(status_code=409, content={
            "error": "transition_not_allowed", "detail": str(exc)})

    @app.exception_handler(NotAuthorised)
    async def _not_authorised(request: Request, exc: NotAuthorised):
        return JSONResponse(status_code=403, content={
            "error": "not_authorised", "detail": str(exc)})

    @app.exception_handler(IncompleteAssessment)
    async def _incomplete(request: Request, exc: IncompleteAssessment):
        return JSONResponse(status_code=422, content={
            "error": "incomplete_assessment", "detail": str(exc)})

    @app.exception_handler(UnknownClause)
    async def _unknown_clause(request: Request, exc: UnknownClause):
        return JSONResponse(status_code=404, content={
            "error": "unknown_clause", "detail": str(exc)})

    @app.exception_handler(KeyError)
    async def _not_found(request: Request, exc: KeyError):
        return JSONResponse(status_code=404, content={
            "error": "not_found", "detail": "case not found"})

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "version": __version__}

    @app.post("/cases", response_model=CaseResponse, status_code=201)
    def create_case(body: CreateCaseRequest, tenant: str = Depends(get_tenant_id),
                    svc: RiskWorkflowService = Depends(get_service)) -> Case:
        return svc.create_case(tenant_id=tenant, title=body.title,
                               author_id=body.author_id, clause_id=body.clause_id)

    @app.get("/cases/{case_id}", response_model=CaseResponse)
    def get_case(case_id: str, tenant: str = Depends(get_tenant_id),
                 svc: RiskWorkflowService = Depends(get_service)) -> Case:
        return svc.get_case(tenant, case_id)

    @app.post("/cases/{case_id}/risks", response_model=RiskResponse, status_code=201)
    def add_risk(case_id: str, body: AddRiskRequest, tenant: str = Depends(get_tenant_id),
                 svc: RiskWorkflowService = Depends(get_service)) -> RiskResponse:
        return RiskResponse.model_validate(svc.add_risk(
            tenant_id=tenant, case_id=case_id, actor_id=body.actor_id,
            actor_role=body.actor_role.value, title=body.title,
            severity=body.severity.value, legal_citation=body.legal_citation,
            mitigation=body.mitigation, tested=body.tested,
        ))

    @app.post("/cases/{case_id}/transitions", response_model=CaseResponse)
    def transition(case_id: str, body: TransitionRequest,
                   tenant: str = Depends(get_tenant_id),
                   svc: RiskWorkflowService = Depends(get_service)) -> Case:
        return svc.transition(
            tenant_id=tenant, case_id=case_id, to_state=body.to_state.value,
            actor_id=body.actor_id, actor_role=body.actor_role.value,
        )

    @app.post("/cases/{case_id}/sign-off", response_model=CaseResponse)
    def sign_off(case_id: str, body: SignOffRequest,
                 tenant: str = Depends(get_tenant_id),
                 svc: RiskWorkflowService = Depends(get_service)) -> Case:
        return svc.sign_off(
            tenant_id=tenant, case_id=case_id, actor_id=body.actor_id,
            actor_role=body.actor_role.value,
        )

    @app.get("/cases/{case_id}/audit", response_model=list[AuditEventResponse])
    def audit(case_id: str, tenant: str = Depends(get_tenant_id),
              svc: RiskWorkflowService = Depends(get_service)) -> list[AuditEventResponse]:
        return [AuditEventResponse.model_validate(e)
                for e in svc.audit_trail(tenant, case_id)]

    return app


app = create_app()
