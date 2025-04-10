#!/bin/bash
cd /app
dos2unix *
poetry run alembic upgrade head
poetry run fastapi run /app/main.py
