import os

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.routers import predict, ringkasan

load_dotenv()

app = FastAPI(title="API Prediksi Stok Apotek Puja", version="0.4.0")

origins = [o.strip() for o in os.getenv("ALLOWED_ORIGINS", "").split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(HTTPException)
async def http_error(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": {"code": f"HTTP_{exc.status_code}", "message": str(exc.detail)}},
    )


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={"error": {"code": "INPUT_TIDAK_VALID",
                           "message": "Data yang dikirim tidak valid.",
                           "detail": [e["msg"] for e in exc.errors()]}},
    )


@app.get("/health")
def health():
    return {"status": "ok"}


app.include_router(predict.router)
app.include_router(ringkasan.router)
