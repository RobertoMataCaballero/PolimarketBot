import os

is_debug_active = False

if os.getcwd().startswith("C:"):
    is_debug_active = True
    print("Debug mode is active")
