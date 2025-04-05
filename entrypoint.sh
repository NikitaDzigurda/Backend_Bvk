#!/bin/bash

cd /app
poetry run alembic upgrade head
poetry run fastapi run /app/main.py
