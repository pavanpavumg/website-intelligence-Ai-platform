from app.ai.providers.factory import AIProviderFactory
from .prompt_manager import PromptManager


class InsightGenerator:

    def __init__(self, provider=None):

        self.provider = provider or AIProviderFactory.create()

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
