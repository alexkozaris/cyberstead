"""Gunicorn settings. Binds to localhost by default (override with PORT)."""
import os

bind = f"127.0.0.1:{os.environ.get('PORT', 5000)}"
workers = 2
reload = os.environ.get("APP_ENV", "development") == "development"
