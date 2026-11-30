"""Application entry point:  python main.py"""
import sys

try:
    from lms.ui.app import App
except ImportError as exc:  # most likely a missing dependency
    sys.exit(f"Missing dependency ({exc}).\nInstall with:  pip install -r requirements.txt")

if __name__ == "__main__":
    App().mainloop()
