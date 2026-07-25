from fastapi import APIRouter, Depends, HTTPException, status

from app.agents.crawler import WebCrawlerAgent
from app.core.context import AgentContext
from app.models.reports.website_report import WebsiteReport
from app.schemas.crawler import CrawlerInput

router = APIRouter(
    prefix="/crawler",
    tags=["Crawler"],
)


async def get_context() -> AgentContext:
    """
    Build request context.

    Later this will include:
        - user
        - request id
        - tenant
        - permissions
    """
    return AgentContext()


@router.post(
    "/crawl",
    response_model=WebsiteReport,
    status_code=status.HTTP_200_OK,
    summary="Crawl a website",
)
async def crawl_website(
    request: CrawlerInput,
    context: AgentContext = Depends(get_context),
) -> WebsiteReport:
    """
    Crawl a website using the configured provider.
    """
    agent = WebCrawlerAgent()

    try:
        return await agent.run(
            context=context,
            data=request,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        )
