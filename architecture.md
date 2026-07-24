# Architecture Dependency Graph

Below is the dependency and import flow graph for the **Website Intelligence Platform**. This diagram maps out how HTTP requests transition through the schema validators, invoke AI agents, orchestrate intelligence analysis pipelines, check cache providers, and persist entities into the DB model layers.

## System Dependency Flow

```mermaid
graph TD
    subgraph Client Layer
        FastAPI_App["app/main.py"]
    end

    subgraph API Layer
        Router["app/api/v1/router.py"]
        Endpoints["app/api/v1/endpoints/*.py"]
        Schemas["app/schemas/*.py"]
        Dependencies["app/api/dependencies.py"]
    end

    subgraph AI & Agent Layer
        Agents["app/agents/competitors/<br>app/agents/crawler/"]
        LLM["app/ai/providers/<br>insight_generator.py"]
        Prompts["app/ai/prompts.py<br>prompt_manager.py"]
    end

    subgraph Service & Engine Layer
        CrawlManager["app/services/crawl_manager.py"]
        DiscoveryManager["app/services/competitors/manager.py"]
        IntelManager["app/services/intelligence/manager.py"]
        IntelPipeline["app/services/intelligence/pipeline.py"]
        Extractors["ContentExtractor<br>FeatureExtractor"]
        Detectors["TechnologyDetector<br>SEOAnalyzer"]
        Comparison["ComparisonEngine<br>ReportGenerator"]
    end

    subgraph Cache & Storage Layer
        Cache["app/cache/cache_manager.py<br>providers/memory.py"]
        Storage["app/services/storage/"]
    end

    subgraph Database Layer
        Base["app/db/base.py"]
        Mixins["app/db/mixins.py"]
        Models["app/models/*.py"]
    end

    FastAPI_App --> Router
    Router --> Endpoints
    Endpoints --> Schemas
    Endpoints --> Dependencies
    Dependencies --> IntelManager
    Endpoints --> Agents

    IntelManager --> IntelPipeline
    IntelPipeline --> Extractors
    IntelPipeline --> Detectors
    IntelPipeline --> Comparison
    
    Extractors --> CrawlManager
    CrawlManager --> Cache
    Comparison --> Models
    Models --> Base
    Models --> Mixins
```

## Architectural Highlights:
1. **API Layer**: Declares strict Pydantic inputs/outputs and caches singletons via dependency injection.
2. **AI & Agent Layer**: Decouples prompts and template formatting rules from LLM clients (using async Gemini providers).
3. **Intelligence Pipeline**: Coordinates a linear execution context (`IntelligenceContext`) across extractor filters, SEO rules, comparators, and report formatting.
4. **Cache Manager**: Uses SHA-256 keys to intercept requests and resolve cache values locally with set TTLs.
5. **Database Models**: Implements base declarative class mappings with shared UUID and Timestamp mixins.
