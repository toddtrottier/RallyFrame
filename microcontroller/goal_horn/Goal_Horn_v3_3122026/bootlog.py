import sys

def log_exception(e, filename="boot_error.log"):
    try:
        with open(filename, "w") as f:
            sys.print_exception(e, f)
    except:
        # If even logging fails, just ignore
        pass