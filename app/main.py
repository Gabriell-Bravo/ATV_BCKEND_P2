from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from app.core.exceptions import BusinessError
from app.routers import clientes, filiais, locacoes, manutencoes, veiculos

app = FastAPI(
    title="API Locadora de Veículos",
    description="Sistema de aluguel de carros com regras de domínio e máquina de estados.",
    version="1.0.0",
)

app.include_router(filiais.router)
app.include_router(clientes.router)
app.include_router(veiculos.router)
app.include_router(locacoes.router)
app.include_router(manutencoes.router)


def _serialize_validation_errors(errors: list[dict]) -> list[dict]:
    serialized: list[dict] = []
    for error in errors:
        item = dict(error)
        ctx = item.get("ctx")
        if isinstance(ctx, dict):
            item["ctx"] = {
                key: str(value) for key, value in ctx.items()
            }
        serialized.append(item)
    return serialized


@app.exception_handler(BusinessError)
async def business_error_handler(_: Request, exc: BusinessError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.error_code,
            "message": exc.message,
            "details": exc.details,
        },
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(
    _: Request, exc: RequestValidationError
) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content={
            "error": "VALIDATION_ERROR",
            "message": "Dados de entrada inválidos.",
            "details": {"errors": _serialize_validation_errors(exc.errors())},
        },
    )


@app.exception_handler(ValidationError)
async def pydantic_validation_handler(_: Request, exc: ValidationError) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content={
            "error": "VALIDATION_ERROR",
            "message": "Dados de entrada inválidos.",
            "details": {"errors": _serialize_validation_errors(exc.errors())},
        },
    )


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
