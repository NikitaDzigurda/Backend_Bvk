FROM python:3.12-apline

WORKDIR /app

RUN pip install poetry

COPY . /app

RUN poetry install

RUN poetry add uvicorn[standard]

RUN poetry add alembic

RUN chmod +x ./entrypoint.sh

RUN apk add cherokee --update-cache --repository http://dl-3.alpinelinux.org/alpine/edge/testing/ --allow-untrusted
EXPOSE 8000


ENTRYPOINT ["bash", "./entrypoint.sh"]
