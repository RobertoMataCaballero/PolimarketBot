# Reference:
# https://realpython.com/python-logging/
import logging
import os
import sys
import time

from source.config.debug import is_debug_active


LOGGER_NAME = "PolyLogger"
logger = logging.getLogger(LOGGER_NAME)


def show_only_debug(record):
    return record.levelname == "DEBUG" or record.levelname == "INFO"


def create_logs_dir() -> str:
    # Get the absolute path to the current file's directory (logger.py's folder)
    current_file_dir = os.path.dirname(os.path.abspath(__file__))

    # Navigate to the repository root (Polymarket-bot directory)
    project_root = os.path.join(current_file_dir, os.pardir, os.pardir)
    project_root = os.path.abspath(project_root)  # Resolve '..' properly

    # Path to the logs directory at the project root
    logs_dir = os.path.join(project_root, "logs")
    os.makedirs(logs_dir, exist_ok=True)  # Create the logs directory if not exists

    # Full path to the log file
    log_file_path = os.path.join(logs_dir, "app.log")

    # Ensure that the log file exists
    if not os.path.exists(log_file_path):
        with open(log_file_path, "a", encoding="utf-8"):
            pass  # Creates the file if it does not exist

    # `log_file_path` now points to "Polymarket-bot/logs/app.log"

    return log_file_path


def setup_logger():
    logger.setLevel(logging.DEBUG)

    # Unix system already includes timestamps in the output
    console_format = "{levelname} - {filename}:{lineno} ({funcName}) - {message}"
    file_format = "{asctime} - {levelname} - {filename}:{lineno} ({funcName}) - {message}"

    if is_debug_active:
        console_format = file_format

    console_formatter = logging.Formatter(
        fmt=console_format,
        datefmt="%Y-%m-%d %H:%M:%S",
        style="{"
    )

    file_formatter = logging.Formatter(
        fmt=file_format,
        datefmt="%Y-%m-%d %H:%M:%S.%f",
        style="{"
    )

    if is_debug_active:
        console_formatter = file_formatter

    create_console_debug_handler(console_formatter)
    create_console_error_handler(console_formatter)
    create_file_handler(file_formatter)


def create_console_debug_handler(formatter: logging.Formatter):
    console_handler = logging.StreamHandler(sys.stdout)
    if is_debug_active:
        console_handler.setLevel(logging.DEBUG)
    else:
        console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)
    console_handler.addFilter(show_only_debug)
    logger.addHandler(console_handler)


def create_console_error_handler(formatter: logging.Formatter):
    console_handler = logging.StreamHandler(sys.stderr)
    console_handler.setLevel(logging.WARNING)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)


def create_file_handler(formatter: logging.Formatter):
    log_file_path = create_logs_dir()
    file_handler = logging.FileHandler(filename=log_file_path,
                                       mode="a",
                                       encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)


def debug():
    logger.debug("Just checking in!")
    logger.info("Stay informed!")
    sys.stdout.flush()
    logger.warning("Stay curious!")
    logger.error("Stay put!")
    logger.critical("Stay safe!")
    sys.stderr.flush()


setup_logger()
if is_debug_active:
    print("Logger handlers: ", logger.handlers)
    sys.stdout.flush()
    sys.stderr.flush()
