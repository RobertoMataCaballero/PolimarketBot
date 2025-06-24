import os

env_key = os.getenv("PolyKey")
if env_key is None:
    print("Undefined key")
    env_key = "Undefined key"

env_address = os.getenv("PolyAddress")
if env_address is None:
    print("Undefined address")
    env_address = "Undefined address"

polymarket_key: str = env_key
polymarket_address: str = env_address
