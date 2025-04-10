import os

from fastapi import FastAPI
from handlers import routers
from fastapi.middleware.cors import CORSMiddleware

if not os.path.exists("user-uploads"):
    os.mkdir("user-uploads")

app = FastAPI()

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


@app.get("/")
def root():
    return "z"

