from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies import (
    get_intelligence_manager,
)
from app.schemas.analyze import (
    AnalyzeRequest,
    AnalyzeResponse,
)

router = APIRouter(
    prefix="/analyze",
    tags=["Analysis"],
)


@router.post(
    "",
    response_model=AnalyzeResponse,
)
async def analyze(
    request: AnalyzeRequest,
    manager=Depends(
        get_intelligence_manager,
    ),
):

    try:
        report = await manager.analyze(
            str(request.url),
            [str(x) for x in request.competitors],
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Analysis failed: {exc}",
        )

    def clean_empty_fields(d):
        if isinstance(d, dict):
            return {
                k: clean_empty_fields(v)
                for k, v in d.items()
                if v is not None and (not isinstance(v, (list, dict, set)) or len(v) > 0)
            }
        elif isinstance(d, list):
            cleaned_list = [clean_empty_fields(v) for v in d]
            return [v for v in cleaned_list if v is not None and (not isinstance(v, (list, dict, set)) or len(v) > 0)]
        return d

    raw_report = report.model_dump() if hasattr(report, "model_dump") else report
    cleaned_report = clean_empty_fields(raw_report)

    return AnalyzeResponse(
        status="completed",
        job_id="sync-analysis",
        message="Analysis completed successfully.",
        report=cleaned_report,
    )
