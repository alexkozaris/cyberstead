"""Local entry point. `app` is the WSGI callable served by Gunicorn (run:app)."""
import os
import sys
from app import create_app

app = create_app()

if __name__ == "__main__":
    # Serve with Gunicorn (config in gunicorn.conf.py).
    os.execvp(sys.executable, [sys.executable, "-m", "gunicorn", "run:app"])
