
# main.py

import logging

from config.paths import create_directories
from config.settings import settings
from config.logging import setup_logging


def main():

    create_directories()

    logger = setup_logging()

    logger.info("=" * 60)
    logger.info("Starting %s", settings.app.name)
    logger.info("Version: %s", settings.app.version)
    logger.info("Environment: %s", settings.app.environment)
    logger.info("Embedding model: %s", settings.models.embedding_model)
    logger.info("Reranker model: %s", settings.models.reranker_model)
    logger.info("Generator: %s", settings.models.ollama_model)
    logger.info("Project foundation initialised successfully.")
    logger.info("=" * 60)


if __name__ == "__main__":
    main()