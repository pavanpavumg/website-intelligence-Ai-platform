from pydantic import BaseModel, HttpUrl, Field


class AnalyzeRequest(BaseModel):
    """
    Analyze a website.
    """

    url: HttpUrl = Field(
        ...,
        description="Target website URL",
    )

    competitors: list[HttpUrl] = Field(
        default_factory=list,
        description="Competitor URLs",
    )


class AnalyzeResponse(BaseModel):

    status: str

    job_id: str

    message: str
