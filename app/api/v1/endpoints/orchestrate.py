from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field, HttpUrl
from app.orchestration.orchestrator import AgentOrchestrator, AgentRunStatus
from app.orchestration.production_registry import get_production_registry

router = APIRouter(
    prefix="/orchestrate",
    tags=["Orchestration"],
)


class OrchestrateRequest(BaseModel):
    url: HttpUrl = Field(..., description="Target website URL")
    max_pages: int = Field(default=3, ge=1, le=10, description="Max pages to crawl per website")
    max_results: int = Field(default=5, ge=1, le=10, description="Max competitors to discover")
    location: str | None = Field(default=None, description="Optional target company location to restrict search (e.g. Bangalore)")


class OrchestrateResponse(BaseModel):
    status: str
    duration_seconds: float
    results: dict
    report: dict | None = None


@router.post("", response_model=OrchestrateResponse)
async def orchestrate_workflow(request: OrchestrateRequest):
    try:
        registry = get_production_registry()
        orchestrator = AgentOrchestrator(registry)

        # Run the full orchestrated workflow
        result = await orchestrator.execute(
            requested_agents=["report_generator"],
            request={
                "url": str(request.url),
                "max_pages": request.max_pages,
                "max_results": request.max_results,
                "location": request.location,
            },
        )

        # Build response payload
        results_summary = {}
        for name, run_result in result.results.items():
            results_summary[name] = {
                "status": run_result.status.value,
                "duration_seconds": run_result.duration_seconds,
                "error": run_result.error,
            }

        report_output = None
        if "report_generator" in result.results and result.results["report_generator"].status == AgentRunStatus.SUCCESS:
            report_output = result.results["report_generator"].output

        total_duration = 0.0
        if result.started_at and result.completed_at:
            total_duration = (result.completed_at - result.started_at).total_seconds()

        return OrchestrateResponse(
            status="success" if result.all_succeeded else "partial_failure",
            duration_seconds=round(total_duration, 2),
            results=results_summary,
            report=report_output,
        )

    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Orchestrated execution failed: {exc}",
        )
