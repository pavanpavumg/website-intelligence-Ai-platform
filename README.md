# Website Intelligence Platform

A modular, agentic framework designed to crawl, process, analyze, and generate comprehensive reports on websites. This repository is structured to support multi-agent collaboration, planning, and tool use.

## Folder Structure

```text
website-intelligence-platform/
├── app/                      # Core application source code
│   ├── agents/               # AI agents specialized in specific tasks
│   │   ├── base/             # Base classes and agent interfaces
│   │   ├── crawler/          # Web scraping and page discovery agent
│   │   ├── competitor/       # Competitor analysis and monitoring agent
│   │   ├── seo/              # SEO auditing and crawling agent
│   │   ├── performance/      # Speed and technical performance auditing agent
│   │   ├── content_gap/      # Content gap and topic analysis agent
│   │   ├── recommendation/   # Actionable recommendation generator agent
│   │   └── report/           # Report compiling and exporting agent
│   ├── tools/                # Reusable tools and custom utility actions for agents
│   ├── schemas/              # Pydantic models, JSON schemas, and data structures
│   ├── prompts/              # LLM prompt templates and configurations
│   ├── workflows/            # Multi-agent coordination and state machines
│   ├── orchestrator/         # Executive orchestrator managing agent execution
│   ├── router/               # Query and task routing layer
│   ├── planner/              # Task planning, goal decomposition, and reasoning
│   ├── services/             # Integrations with external services (APIs, Vector DBs)
│   ├── config/               # Settings, environment configuration, and constants
│   ├── utils/                # General utility helper functions
│   └── main.py               # Main application entry point
├── storage/                  # Local persistence and output directories
│   ├── crawls/               # Raw and processed crawl data
│   ├── cache/                # Cached network requests, embeds, and LLM responses
│   ├── reports/              # Compiled output reports (PDF, Markdown, HTML)
│   └── logs/                 # Operational log files
├── tests/                    # Unit, integration, and system tests
├── docs/                     # System design documentation and developer guides
├── scripts/                  # Helper script utilities for deployment, setup, database tasks
├── .env                      # Local environment variables configuration (ignored by git)
├── requirements.txt          # Python dependencies list
└── pyproject.toml            # Project metadata and tool configuration
```

## Getting Started

1. **Configuration**:
   Copy or rename `.env` and fill in the required API keys and environment configurations:
   ```bash
   # Add API keys and configuration parameters here
   ```

1.5. **Activate Virtual Environment**:
   Depending on your terminal's current directory:
   * If you are in the workspace root (`Pavan Ai`):
     ```powershell
     .\website-intelligence-platform\.venv\Scripts\Activate.ps1
     ```
   * If you are inside the project folder (`website-intelligence-platform`):
     ```powershell
     .\.venv\Scripts\Activate.ps1
     ```

2. **Dependencies**:
   Install the required Python packages:
   ```bash
   pip install -r requirements.txt
   ```

3. **Development & Testing**:
   Run tests to verify the setup:
   ```bash
   pytest
   ```


Interactive Documentation: Open http://127.0.0.1:8000/docs in your web browser to view, test, and query all endpoints.


Alternative Redoc API View: Open http://127.0.0.1:8000/redoc.



.\.venv\Scripts\python.exe -m app.main

python -m app.main


cd website-intelligence-platform
.\.venv\Scripts\Activate.ps1


coverage run -m pytest
coverage report

.\.venv\Scripts\python.exe -m http.server 5173 --directory frontend

$env:PYTHONPATH="."
.\.venv\Scripts\python.exe -m app.main



# Navigate to the project root directory
cd "c:\Users\TezHealth\Desktop\Pavan Ai\website-intelligence-platform"

# Activate the virtual environment
.\.venv\Scripts\Activate.ps1

# Run the Python HTTP server to serve the frontend folder
.\.venv\Scripts\python.exe -m http.server 5173 --directory frontend

http://localhost:5173/