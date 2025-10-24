#!/usr/bin/env python
import os
import sys
from pathlib import Path

if __name__ == "__main__":
    # ensure we can run with .env
    from dotenv import load_dotenv
    base_dir = Path(__file__).resolve().parent
    env_path = base_dir / "portgame" / ".env"
    if env_path.exists():
        load_dotenv(env_path)
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "portgame.settings")
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError("Couldn't import Django") from exc
    execute_from_command_line(sys.argv)
