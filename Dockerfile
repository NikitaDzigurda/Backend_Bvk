FROM python:3.12

WORKDIR /app

RUN pip install poetry

COPY . /app

RUN poetry install

RUN poetry add uvicorn[standard]

RUN poetry add alembic

# RUN chmod +x ./entrypoint.sh

EXPOSE 8000

ENTRYPOINT ["bash", "./entrypoint.sh"]
