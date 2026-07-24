from __future__ import annotations

from .prompt_manager import PromptManager


class InsightGenerator:

    def __init__(self, provider):

        self.provider = provider

    async def generate(
        self,
        report,
    ):

        prompt = PromptManager.executive_report(
            report
        )

        return await self.provider.generate(
            prompt
        )
