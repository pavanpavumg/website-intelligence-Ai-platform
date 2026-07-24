from app.agents.crawler import WebCrawlerAgent
from app.agents.competitors import CompetitorDiscoveryAgent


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
