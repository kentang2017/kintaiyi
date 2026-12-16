"""Streamlit Cloud entry point — runs apps/streamlit_app.py as the main script.

The kintaiyi package must be installed (``pip install -e ".[app]"``).
"""

import runpy
from pathlib import Path

_APP_PATH = Path(__file__).resolve().parent / "apps" / "streamlit_app.py"

runpy.run_path(str(_APP_PATH), run_name="__main__")
