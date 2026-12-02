from fastapi import FastAPI

from app.routers import auth

app = FastAPI(title="ARTH Project Management Platform")
app.include_router(auth.router)
