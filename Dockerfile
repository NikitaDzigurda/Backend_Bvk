FROM python:3.12.10-bookworm

RUN apt update && apt install libreoffice -y
RUN sudo apt-get update
RUN sudo apt-get install build-essential libpoppler-cpp-dev pkg-config python-dev

WORKDIR /app

RUN echo starting...

RUN pip install python-poppler

RUN pip install poetry

COPY . /app

RUN poetry install

RUN poetry add uvicorn[standard]

RUN poetry add alembic

RUN chmod +x ./entrypoint.sh

# RUN apk add cherokee --update-cache --repository http://dl-3.alpinelinux.org/alpine/edge/testing/ --allow-untrusted
EXPOSE 8000
RUN apt install dos2unix
RUN dos2unix *

ENTRYPOINT ["bash", "./entrypoint.sh"]
