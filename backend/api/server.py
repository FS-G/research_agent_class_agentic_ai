from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from composition import Container
from observability.logger import EventLogger
from schemas.models import AnalyzeRequest

from .stream import EventStream


class Api:
    """Builds the API-only FastAPI app (CORS-enabled) with a streaming route."""

    def __init__(self, settings):
        self.__settings = settings
        self.__graph = Container(settings).graph()
        self.__logger = EventLogger()

    def create(self):
        app = FastAPI(title="Solar Investment Advisor")
        app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_methods=["*"],
            allow_headers=["*"],
        )
        app.add_api_route("/", self.__root, methods=["GET"])
        app.add_api_route("/api/health", self.__health, methods=["GET"])
        app.add_api_route("/api/analyze", self.__analyze, methods=["POST"])
        return app

    async def __analyze(self, request: AnalyzeRequest):
        stream = EventStream(self.__graph, self.__logger)
        return StreamingResponse(
            stream.run(request.query),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    async def __root(self):
        return {"service": "Solar Investment Advisor API", "analyze": "POST /api/analyze"}

    async def __health(self):
        return {"status": "ok"}
