from collections import OrderedDict

from .enums import CompetitorType
from .llm import MockCompetitorLLM
from .models import Competitor
from .providers.models import SearchCandidate


class CompetitorValidator:
    """
    Validates raw search candidates.
    """

    def __init__(self):

        self.llm = MockCompetitorLLM()

    def _remove_duplicates(
        self,
        candidates: list[SearchCandidate],
    ) -> list[SearchCandidate]:

        unique = OrderedDict()

        for candidate in candidates:
            unique[str(candidate.url)] = candidate

        return list(unique.values())

    def _remove_self(
        self,
        target_domain: str,
        candidates: list[SearchCandidate],
    ) -> list[SearchCandidate]:

        return [
            c
            for c in candidates
            if target_domain not in str(c.url)
        ]

    async def validate(
        self,
        target: str,
        candidates: list[SearchCandidate],
    ) -> list[Competitor]:

        candidates = self._remove_duplicates(candidates)

        candidates = self._remove_self(
            target,
            candidates,
        )

        llm_result = await self.llm.validate(
            target,
            [
                {
                    "name": c.title,
                    "domain": str(c.url),
                    "description": c.snippet,
                }
                for c in candidates
            ],
        )

        competitors = []

        for item in llm_result["competitors"]:

            competitors.append(
                Competitor(
                    name=item["name"],
                    domain=item["domain"],
                    competitor_type=CompetitorType(item["type"]),
                    confidence=item["confidence"],
                    description=item["description"],
                )
            )

        competitors.sort(
            key=lambda x: x.confidence,
            reverse=True,
        )

        return competitors
