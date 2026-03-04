import sys
from subprocess import CalledProcessError, check_call

try:
    import curses
except ImportError as exc:
    if sys.platform.startswith("win"):
        try:
            check_call([sys.executable, "-m", "pip", "install", "windows-curses"])
        except (CalledProcessError, OSError) as install_error:
            raise ImportError("Failed to install windows-curses") from install_error
        import curses
    else:
        raise exc

__all__ = ["curses"]
