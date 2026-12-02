"""Local entry point that serves the demonstration database.

Equivalent to: DATABASE_URL=sqlite:///cyberstead-demo.db python run.py
Populate or reset the demo data first with:
    DATABASE_URL=sqlite:///cyberstead-demo.db python scripts/reset_demo.py --yes
"""
import os
from pathlib import Path

# Must be set before the app (and config.py) is imported. load_dotenv does not
# override existing variables, so .env cannot point this at another database.
os.environ["DATABASE_URL"] = "sqlite:///cyberstead-demo.db"

DEMO_DB = Path(__file__).resolve().parent / "instance" / "cyberstead-demo.db"

from app import create_app  # noqa: E402

if not DEMO_DB.exists():
    print(
        "No demo database yet. Run:\n"
        "  DATABASE_URL=sqlite:///cyberstead-demo.db python scripts/reset_demo.py --yes"
    )

app = create_app()

if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=int(os.environ.get("DEMO_PORT", 5001)),
        debug=app.config["APP_ENV"] == "development",
    )
