import asyncio
import os
from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from handlers import routers
from fastapi.middleware.cors import CORSMiddleware

from service.recognition_service import background_ml_worker

logging.basicConfig(level=logging.INFO, format='[%(asctime)s] [%(name)s] [%(levelname)s]: %(message)s')

if not os.path.exists("user-uploads"):
    os.mkdir("user-uploads")

if not os.path.exists("temp"):
    os.mkdir("temp")

@asynccontextmanager
async def lifespan(app: FastAPI):
    asyncio.create_task(background_ml_worker())
    yield

app = FastAPI(lifespan=lifespan, description="Backend for presentation and document analyzer")

origins = ["*"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for router in routers:
    app.include_router(router)
