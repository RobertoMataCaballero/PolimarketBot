import os
import sys

is_debug_active = False

if os.getcwd().startswith("C:"):
    is_debug_active = True
    print("Debug mode is active")


def is_test() -> bool:
    """Check if the current environment is a test environment."""
    present_in_environment_variable = os.environ.get("PYTEST_CURRENT_TEST") is not None
    present_in_modules = "pytest" in sys.modules
    return present_in_environment_variable or present_in_modules
