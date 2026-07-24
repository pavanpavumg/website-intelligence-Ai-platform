from fastapi import APIRouter
from fastapi import Depends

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

    report = await manager.analyze(
        str(request.url),
        [str(x) for x in request.competitors],
    )

    return AnalyzeResponse(
        status="completed",
        job_id="sync-analysis",
        message="Analysis completed successfully.",
    )
