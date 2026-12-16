"""FastAPI melayani UI dan API pada origin yang sama."""
import logging
import os
from contextlib import asynccontextmanager
from importlib.resources import files
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict, Field, field_validator

from .engine import ChatEngine, clean_text

class Question(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(min_length=1, max_length=1000)
    model: Literal["transformer", "indobert"] = "transformer"

    @field_validator("text")
    @classmethod
    def validate_text(cls, value):
        result = clean_text(value)
        if not result:
            raise ValueError("Pertanyaan kosong.")
        return result

class Answer(BaseModel):
    model: Literal["transformer"]
    intent: str
    kategori: str
    confidence: float = Field(ge=0, le=1)
    respons: str
    fallback: bool
    reason: Literal["low_confidence", "out_of_scope"] | None
    threshold: float

def create_app(factory=ChatEngine):
    @asynccontextmanager
    async def lifespan(app):
        root = Path(os.environ.get("CAMPUSCARE_ROOT", Path.cwd()))
        print("Memuat IndoBERT lokal dan menguji 21 output. Mohon tunggu.", flush=True)
        app.state.engine = factory(root)
        print("IndoBERT siap | 21 intent | CPU", flush=True)
        try:
            yield
        finally:
            app.state.engine = None

    api = FastAPI(title="CampusCare | IndoBERT", version="1.0", lifespan=lifespan)
    api.add_middleware(CORSMiddleware,
        allow_origins=["http://127.0.0.1:5500", "http://localhost:5500",
                       "http://127.0.0.1:8000", "http://localhost:8000"],
        allow_methods=["GET", "POST"], allow_headers=["Content-Type"])

    @api.get("/health")
    def health(request: Request):
        engine = request.app.state.engine
        return {"status": "ok", "model": "transformer", "name": "IndoBERT",
                "num_labels": len(engine.kb), "device": "cpu", "threshold": engine.threshold}

    @api.post("/chat", response_model=Answer)
    @api.post("/predict", response_model=Answer)
    def chat(data: Question, request: Request):
        try:
            return request.app.state.engine.answer(data.text)
        except Exception:
            logging.exception("Inferensi IndoBERT gagal.")
            raise HTTPException(status_code=503, detail="Model gagal memproses pertanyaan.")

    # Hanya tiga aset UI yang dapat diakses. Folder model tidak dibagikan.
    def asset(name, mime):
        return Response(files("frontend").joinpath(name).read_bytes(), media_type=mime,
                        headers={"Cache-Control": "no-store"})

    @api.get("/", include_in_schema=False)
    def index():
        return asset("index.html", "text/html")

    @api.get("/style.css", include_in_schema=False)
    def css():
        return asset("style.css", "text/css")

    @api.get("/script.js", include_in_schema=False)
    def javascript():
        return asset("script.js", "text/javascript")

    return api

app = create_app()
