import sys
from loguru import logger
from app.services.storage import storage

def main():
    logger.info("Initializing Website Intelligence Platform...")
    
    # Initialize storage structure and verify permissions
    storage.initialize()
    
    # Entry point for orchestrating workflows and agents
    logger.info("Platform initialized. Ready for operations.")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        logger.warning("Execution interrupted by user.")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        sys.exit(1)

