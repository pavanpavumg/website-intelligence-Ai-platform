from app.agents.competitors import CompetitorDiscoveryAgent
from app.agents.crawler import WebCrawlerAgent


class AgentRegistry:
    def __init__(self):
        self._agents = {}

    def register(self, agent):
        self._agents[agent.name] = agent

    def get(self, name):
        return self._agents[name]


registry = AgentRegistry()

registry.register(WebCrawlerAgent())
registry.register(CompetitorDiscoveryAgent())
