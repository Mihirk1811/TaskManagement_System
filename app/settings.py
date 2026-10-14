import json
from pathlib import Path


# Locate config.json in the same folder as this file
CONFIG_FILE = Path(__file__).with_name("config.json")


def load_settings():
    # Open the JSON file in read mode
    with CONFIG_FILE.open("r", encoding="utf-8") as file:

        # Convert JSON data into a Python dictionary
        settings = json.load(file)

    # Validate the required configuration
    if not isinstance(settings.get("app_name"), str):
        raise ValueError("'app_name' must be a string")

    if not isinstance(settings.get("request_logging"), bool):
        raise ValueError("'request_logging' must be true or false")

    if not isinstance(settings.get("add_response_headers"), bool):
        raise ValueError("'add_response_headers' must be true or false")

    return settings


# Load settings when this module is imported
settings = load_settings()
