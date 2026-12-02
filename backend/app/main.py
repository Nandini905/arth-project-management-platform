from fastapi import FastAPI

from app.routers import auth, members, projects

app = FastAPI(title="ARTH Project Management Platform")
app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(members.router)
