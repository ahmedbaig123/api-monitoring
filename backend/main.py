
from pydantic import BaseModel, Field
from typing import Any
from fastapi import HTTPException
from backend.diagnostics import diagnose_api
from fastapi import FastAPI
from backend.monitor import check_api
from backend.history import save_result, get_history

app = FastAPI(
    title="API Health Checker",
    description="Monitor API availability and performance",
    version="1.0.0"
)

class DiagnosticRequest(BaseModel):
    result: dict[str, Any]
    history: list[dict[str, Any]] = Field(default_factory=list)

@app.get("/")
def home():
    return {
        "message": "API Health Checker is running"
    }

@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }

@app.get("/monitor")
def monitor_endpoint(url: str):
    result = check_api(url)
    save_result(result)
    return result

@app.get("/history")
def monitoring_history():
    return get_history()

@app.post("/diagnose")
def run_diagnostics(payload: DiagnosticRequest):
    try:
        report = diagnose_api(
            payload.result,
            payload.history
        )
        return {"diagnosis":report}

    except Exception as e:
        raise HTTPException(
            status_code=502,
            detail=f"AI diagnosis failed: {str(e)}"
        )

    
