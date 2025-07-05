import os

from source.logger.logger import logger

env_key = os.getenv("PolyKey")
if env_key is None:
    logger.critical("⚠️ Missing configuration: Undefined key")
    env_key = "Undefined key"

env_address = os.getenv("PolyAddress")
if env_address is None:
    logger.critical("⚠️ Missing configuration: Undefined address")
    env_address = "Undefined address"

polymarket_key: str = env_key
polymarket_address: str = env_address
