"""
FastAPI Backend for Semantic Kernel with DeepResearch
"""

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

###############################################
# AI Agents
###############################################
# API Routes
from api.routes.chat_ai import router as chat_ai_router
from api.routes.keyword_clearance import router as keyword_clearance_router
from api.routes.patent_clearance import router as patent_clearance_router
from api.routes.patent_search import router as patent_search_router
from api.routes.patent_structure_table import router as patent_structure_table_router
from api.routes.patent_whitespace import router as patent_whitespace_router
from api.routes.patent_whitespace_v2 import router as patent_whitespace_v2_router
from api.routes.patent_word_search import router as patent_word_search_router
from api.routes.enquiry import router as enquiry_router

# Config
from core.config import settings

# Schemas
from scheme.res import (
    HealthResponse,
)

# 環境変数を読み込み
load_dotenv()

# FastAPIアプリケーションを初期化
app = FastAPI(
    title=settings.API_TITLE,
    description=settings.API_DESCRIPTION,
    version=settings.API_VERSION,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS設定
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# APIルーターを登録
app.include_router(chat_ai_router)
app.include_router(patent_search_router)
app.include_router(patent_word_search_router)
app.include_router(patent_structure_table_router)
app.include_router(patent_clearance_router)
app.include_router(keyword_clearance_router)
app.include_router(patent_whitespace_router)
app.include_router(patent_whitespace_v2_router)
app.include_router(enquiry_router)


# Root - ヘルスチェックエンドポイント
@app.get("/", response_model=HealthResponse)
async def root():
    """ルートエンドポイント - API健康状態を返す"""
    return HealthResponse(
        status="healthy", message="AI Agent Server is running", version="1.0.0"
    )


# エラーハンドラー
@app.exception_handler(404)
async def not_found_handler(request, exc):
    return JSONResponse(status_code=404, content={"detail": "Endpoint not found"})


@app.exception_handler(500)
async def internal_error_handler(request, exc):
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8222, reload=True, log_level="info")
