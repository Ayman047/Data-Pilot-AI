
import json

from typing import Any

from fastapi import FastAPI, UploadFile, File, HTTPException
from pydantic import BaseModel, Field

from backend.services.dataset_service import read_dataset

from backend.services.storage_service import (
    save_dataset,
    get_dataset,
    get_dataset_file,
    list_datasets,
    delete_dataset
)

from backend.services.analysis_service import (
    list_analysis_tools,
    run_analysis
)

from analysis.profiler import profile_dataset


app = FastAPI(title="DataPilot AI")


MAX_FILE_SIZE = 25 * 1024 * 1024


# ============================================================================
# REQUEST MODELS
# ============================================================================

class AnalysisRequest(BaseModel):

    tool: str = Field(
        min_length=1,
        max_length=100
    )

    parameters: dict[str, Any] = Field(
        default_factory=dict
    )


# ============================================================================
# HEALTH CHECK
# ============================================================================

@app.get("/api/health")
def health_check():

    from urllib.request import urlopen
    connected = available = False
    try:
        with urlopen("http://127.0.0.1:11434/api/tags", timeout=2) as response:
            models = json.load(response)["models"]
        connected = True
        available = any(m.get("name") == "qwen3:1.7b" for m in models)
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return {"status": "running", "model": "qwen3:1.7b", "ollama": connected,
            "ollama_connected": connected, "model_available": available}


# ============================================================================
# UPLOAD AND STORE DATASET
# ============================================================================

@app.post("/api/datasets")
async def upload_dataset(file: UploadFile = File(...)):

    try:

        content = await file.read(MAX_FILE_SIZE + 1)

        if len(content) > MAX_FILE_SIZE:

            raise ValueError(
                "File exceeds 25 MB limit"
            )

        df = read_dataset(
            file.filename,
            content
        )

        profile = profile_dataset(df)

        cols = df.columns.tolist()

        rows = json.loads(
            df.to_json(
                orient="records",
                date_format="iso"
            )
        )

        metadata = save_dataset(
            file.filename,
            content,
            profile
        )

        return {
            "id": metadata["id"],
            "name": metadata["name"],
            "size": metadata["size"],
            "created_at": metadata["created_at"],
            "cols": cols,
            "rows": rows,
            "profile": profile
        }

    except ValueError as e:

        raise HTTPException(
            status_code=400,
            detail=str(e)
        )


# ============================================================================
# LIST STORED DATASETS
# ============================================================================

@app.get("/api/datasets")
def get_all_datasets():

    datasets = list_datasets()

    return {
        "count": len(datasets),
        "datasets": datasets
    }


# ============================================================================
# RETRIEVE STORED DATASET
# ============================================================================

@app.get("/api/datasets/{dataset_id}")
def retrieve_dataset(dataset_id: str):

    try:

        metadata = get_dataset(dataset_id)

        file_path = get_dataset_file(dataset_id)

        content = file_path.read_bytes()

        df = read_dataset(
            metadata["name"],
            content
        )

        cols = df.columns.tolist()

        rows = json.loads(
            df.to_json(
                orient="records",
                date_format="iso"
            )
        )

        return {
            "id": metadata["id"],
            "name": metadata["name"],
            "size": metadata["size"],
            "created_at": metadata["created_at"],
            "cols": cols,
            "rows": rows,
            "profile": metadata["profile"]
        }

    except ValueError as e:

        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

    except FileNotFoundError as e:

        raise HTTPException(
            status_code=404,
            detail=str(e)
        )


# ============================================================================
# DELETE STORED DATASET
# ============================================================================

@app.delete("/api/datasets/{dataset_id}")
def remove_dataset(dataset_id: str):

    try:

        return delete_dataset(dataset_id)

    except ValueError as e:

        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

    except FileNotFoundError as e:

        raise HTTPException(
            status_code=404,
            detail=str(e)
        )


# ============================================================================
# LIST AVAILABLE ANALYTICAL TOOLS
# ============================================================================

@app.get("/api/analysis/tools")
def get_analysis_tools():

    return list_analysis_tools(
        allow_sql=False
    )


# ============================================================================
# EXECUTE ANALYTICAL TOOL
# ============================================================================

@app.post("/api/datasets/{dataset_id}/analysis")
def analyse_dataset(
    dataset_id: str,
    request: AnalysisRequest
):

    try:

        return run_analysis(
            dataset_id=dataset_id,
            tool_name=request.tool,
            parameters=request.parameters,
            allow_sql=False
        )

    except ValueError as e:

        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

    except FileNotFoundError as e:

        raise HTTPException(
            status_code=404,
            detail=str(e)
        )


class AgentRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    synthesize: bool = False


class ExplorationRequest(BaseModel):
    budget: int = Field(default=24, ge=1, le=64, strict=True)
    insight_limit: int = Field(default=20, ge=1, le=100, strict=True)


@app.post('/api/datasets/{dataset_id}/agent')
def ask_agent(dataset_id: str, request: AgentRequest):
    from backend.agent.planned_graph import run_planned_agent
    try:
        result = run_planned_agent(dataset_id, request.question)
        if request.synthesize and result.get("status") == "success":
            from backend.agent.response_synthesis import select_findings
            result["selected_insights"], result["synthesis_status"] = select_findings(
                request.question, result["answer"], result.get("insights", []))
        return result
    except FileNotFoundError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@app.post('/api/datasets/{dataset_id}/explore')
def explore_dataset(dataset_id: str, request: ExplorationRequest):
    from backend.agent.planned_graph import run_dataset_exploration
    try:
        return run_dataset_exploration(dataset_id, request.budget, request.insight_limit)
    except FileNotFoundError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@app.post('/api/reports/export/{format}')
def export_report(format: str, report: dict[str, Any]):
    from fastapi.responses import Response
    from backend.report_export import csv_export, pdf_export
    if format not in ('csv', 'pdf'):
        raise HTTPException(400, 'Unsupported export format')
    try:
        content = csv_export(report) if format == 'csv' else pdf_export(report)
    except (ValueError, TypeError, AttributeError) as exc:
        raise HTTPException(400, 'Invalid report snapshot') from exc
    return Response(content, media_type='text/csv' if format == 'csv' else 'application/pdf',
                    headers={'Content-Disposition': f'attachment; filename="report.{format}"'})
