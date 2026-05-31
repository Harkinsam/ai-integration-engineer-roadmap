"""Application entrypoint — extend with routers and services as stages progress."""

from fastapi import FastAPI

app = FastAPI(
    title="Mentorship Lab API",
    version="0.1.0",
    description="Grows from Stage 2 (REST) through agents and integration milestones.",
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


def create_app() -> FastAPI:
    return app
