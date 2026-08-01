from __future__ import annotations

import asyncio
import sys
from dotenv import load_dotenv
from loguru import logger

# Load environment keys
load_dotenv()

from app.orchestration.orchestrator import AgentOrchestrator, AgentRunStatus
from app.orchestration.production_registry import get_production_registry


async def main():
    target_url = sys.argv[1] if len(sys.argv) > 1 else "https://groww.in/"
    max_results = int(sys.argv[2]) if len(sys.argv) > 2 else 3

    logger.info(f"=== Starting Orchestration Mode Workflow ===")
    logger.info(f"Target URL: {target_url}")
    logger.info(f"Max Competitors: {max_results}")

    # Initialize production orchestration components
    registry = get_production_registry()
    orchestrator = AgentOrchestrator(registry)

    # Run the full 9-agent pipeline
    logger.info("Resolving stage dependencies...")
    result = await orchestrator.execute(
        requested_agents=["report_generator"],
        request={
            "url": target_url,
            "max_pages": 3,
            "max_results": max_results,
        },
    )

    logger.info("\n=== Workflow Execution Summary ===")
    for name, run_result in result.results.items():
        status_tag = "[OK]" if run_result.status == AgentRunStatus.SUCCESS else "[FAIL]" if run_result.status == AgentRunStatus.FAILURE else "[SKIP]"
        error_msg = f" (Error: {run_result.error})" if run_result.error else ""
        logger.info(f"{status_tag} {name}: {run_result.status.value.upper()} in {run_result.duration_seconds:.2f}s{error_msg}")

    if "report_generator" in result.results and result.results["report_generator"].status == AgentRunStatus.SUCCESS:
        report = result.results["report_generator"].output
        logger.info("\n=== Executive Summary ===")
        print(report.get("summary", "No summary available."))
        
        logger.info("\n=== Key Strengths ===")
        for strength in report.get("strengths", []):
            print(f"- {strength}")
            
        logger.info("\n=== Actionable Recommendations ===")
        for rec in report.get("recommendations", []):
            print(f"- {rec}")
    else:
        logger.error("\nWorkflow report generation failed or was skipped.")


if __name__ == "__main__":
    asyncio.run(main())
