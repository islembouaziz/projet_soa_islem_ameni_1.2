"""Calcéo: decimal arithmetic, a pedagogical HTTP registry, and the web client."""
from decimal import Decimal, localcontext, ROUND_HALF_EVEN
from enum import Enum
from pathlib import Path
from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

ROOT = Path(__file__).resolve().parents[1]
app = FastAPI(title="Calcéo — service de calcul REST", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["null", "http://localhost:8100", "http://127.0.0.1:8100"],
                   allow_methods=["GET", "POST"], allow_headers=["Content-Type"])

class Operation(str, Enum):
    add = "add"
    subtract = "subtract"
    multiply = "multiply"
    divide = "divide"

Number = Annotated[Decimal, Field(ge=Decimal("-1e12"), le=Decimal("1e12"), max_digits=25, decimal_places=12, allow_inf_nan=False)]

class Calculation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    a: Number
    b: Number
    operation: Operation

class Result(BaseModel):
    value: str
    expression: str
    operation: str
    rounded: bool

def plain(value: Decimal) -> str:
    if value == 0:
        return "0"
    text = format(value, "f")
    return text.rstrip("0").rstrip(".") if "." in text else text

@app.post("/calculate", response_model=Result)
def calculate(request: Calculation):
    """Exact decimal addition/subtraction/multiplication; division to 12 places."""
    a, b, op = request.a, request.b, request.operation
    if op == Operation.divide and b == 0:
        raise HTTPException(422, detail={"code": "DIVISION_BY_ZERO", "message": "La division par zéro est impossible."})
    with localcontext() as context:
        context.prec = 60
        if op == Operation.add:
            value = a + b
        elif op == Operation.subtract:
            value = a - b
        elif op == Operation.multiply:
            value = a * b
        else:
            value = a / b
        rounded = False
        if op == Operation.divide:
            result = value.quantize(Decimal("0.000000000001"), rounding=ROUND_HALF_EVEN)
            rounded = value != result
            value = result
    symbol = {Operation.add: "+", Operation.subtract: "−", Operation.multiply: "×", Operation.divide: "÷"}[op]
    return Result(value=plain(value), expression=f"{plain(a)} {symbol} {plain(b)}", operation=op.value, rounded=rounded)

@app.get("/health")
def health():
    return {"status": "ready", "service": "calceo-rest", "arithmetic": "decimal", "division_decimal_places": 12}

class ServiceEntry(BaseModel):
    name: Literal["CalculatorService"]
    endpoint: str = Field(pattern=r"^http://(127\.0\.0\.1|localhost):7100/CalculatorService$")
    wsdl_url: str = Field(pattern=r"^http://(127\.0\.0\.1|localhost):7100/CalculatorService\?wsdl$")
    description: str = Field(max_length=200)

# This HTTP registry is shared between processes. It is not a UDDI implementation.
registry: dict[str, ServiceEntry] = {}

@app.put("/registry/CalculatorService", response_model=ServiceEntry)
def register(entry: ServiceEntry):
    registry[entry.name] = entry
    return entry

@app.get("/registry/CalculatorService", response_model=ServiceEntry)
def discover():
    entry = registry.get("CalculatorService")
    if entry is None:
        raise HTTPException(503, detail={"code": "SERVICE_NOT_REGISTERED", "message": "Le service SOAP n’est pas encore publié dans l’annuaire."})
    return entry

app.mount("/assets", StaticFiles(directory=ROOT / "web" / "assets"), name="assets")

@app.get("/", include_in_schema=False)
@app.get("/index.html", include_in_schema=False)
def index():
    return FileResponse(ROOT / "web" / "index.html")

@app.get("/presentation.html", include_in_schema=False)
def presentation():
    return FileResponse(ROOT / "web" / "presentation.html")
