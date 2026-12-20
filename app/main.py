"""FastAPI uygulaması: REST API + web arayüzü.

Çalıştırma:  python -m uvicorn app.main:app --reload
Arayüz:      http://127.0.0.1:8000
API belgesi: http://127.0.0.1:8000/docs   (Swagger, otomatik üretilir)
"""

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, File, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.config import load_settings
from app.exceptions import AppError
from app.schemas import DocumentOut, ErrorOut, SearchRequest, SearchResponseOut, StatsOut
from app.services.search_service import SearchService, build_default_service

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("semantik_arama")

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"
ERROR_RESPONSES = {400: {"model": ErrorOut}, 404: {"model": ErrorOut}, 409: {"model": ErrorOut},
                   413: {"model": ErrorOut}, 415: {"model": ErrorOut}, 422: {"model": ErrorOut}}


def create_app(service: SearchService | None = None) -> FastAPI:
    """Uygulama fabrikası.

    Testlerde sahte embedder'lı bir servis verilir; normal çalışmada
    gerçek model başlangıçta (lifespan) bir kez yüklenir.
    """

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if service is None:
            settings = load_settings()
            logger.info("Embedding modeli yükleniyor: %s (ilk çalıştırmada indirilir)", settings.model_name)
            app.state.service = build_default_service(settings)
            logger.info("Hazır. Arayüz: http://127.0.0.1:8000")
        else:
            app.state.service = service
        yield

    app = FastAPI(
        title="Semantik Arama Motoru",
        description="Vektör veritabanı (ChromaDB) tabanlı, metnin anlamına göre arama yapan motor.",
        version="1.0.0",
        lifespan=lifespan,
    )

    def get_service(request: Request) -> SearchService:
        return request.app.state.service

    # Tüm uygulama hataları tek yerden, tutarlı bir JSON biçimiyle döner.
    @app.exception_handler(AppError)
    async def handle_app_error(_: Request, exc: AppError):
        logger.warning("%s: %s", exc.code, exc.message)
        return JSONResponse(status_code=exc.status_code, content={"error": exc.code, "detail": exc.message})

    # FastAPI'nin kendi doğrulama hataları (ör. top_k=50) da aynı biçime çevrilir.
    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(_: Request, exc: RequestValidationError):
        first = exc.errors()[0] if exc.errors() else {}
        field = ".".join(str(p) for p in first.get("loc", []) if p != "body")
        message = f"Geçersiz istek: '{field}' alanı hatalı ({first.get('msg', '')})."
        return JSONResponse(status_code=422, content={"error": "validation_error", "detail": message})

    @app.get("/api/health", response_model=StatsOut, tags=["Sistem"])
    def health(svc: SearchService = Depends(get_service)):
        return {"status": "ok", **svc.stats()}

    @app.post("/api/documents", response_model=DocumentOut, status_code=201,
              responses=ERROR_RESPONSES, tags=["Belgeler"])
    async def upload_document(file: UploadFile = File(...), svc: SearchService = Depends(get_service)):
        content = await file.read()
        record = svc.ingest(file.filename or "adsiz.txt", content)
        logger.info("Yüklendi: %s (%d parça)", record.filename, record.chunk_count)
        return record.__dict__

    @app.get("/api/documents", response_model=list[DocumentOut], tags=["Belgeler"])
    def list_documents(svc: SearchService = Depends(get_service)):
        return [r.__dict__ for r in svc.list_documents()]

    @app.get("/api/documents/{document_id}", response_model=DocumentOut, responses=ERROR_RESPONSES, tags=["Belgeler"])
    def get_document(document_id: str, svc: SearchService = Depends(get_service)):
        return svc.get_document(document_id).__dict__

    @app.delete("/api/documents/{document_id}", status_code=204, responses=ERROR_RESPONSES, tags=["Belgeler"])
    def delete_document(document_id: str, svc: SearchService = Depends(get_service)):
        svc.delete_document(document_id)

    @app.post("/api/search", response_model=SearchResponseOut, responses=ERROR_RESPONSES, tags=["Arama"])
    def search(body: SearchRequest, svc: SearchService = Depends(get_service)):
        response = svc.search(body.query, body.top_k, body.document_id, body.only_relevant)
        return {
            "query": response.query,
            "took_ms": response.took_ms,
            "only_relevant": response.only_relevant,
            "filtered_out": response.filtered_out,
            "results": [hit.__dict__ for hit in response.results],
        }

    # Web arayüzü
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

    @app.get("/", include_in_schema=False)
    def index():
        return FileResponse(STATIC_DIR / "index.html")

    return app


app = create_app()
