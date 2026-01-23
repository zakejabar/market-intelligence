"""
AMI FastAPI Application
"""
import asyncio
import csv
import io
from uuid import uuid4
from typing import List, Dict, Any
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.agent import agent_app, AgentState
from app.storage import save_job, get_job


# ============================================================================
# FASTAPI APP
# ============================================================================

app = FastAPI(
    title="AMI - Agentic Market Intelligence",
    description="AI-powered procurement audit system",
    version="1.0.0"
)

# CORS middleware for Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # Next.js default port
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================================
# PYDANTIC MODELS
# ============================================================================

class UploadResponse(BaseModel):
    job_id: str
    status: str
    total_items: int
    message: str


class StatusResponse(BaseModel):
    job_id: str
    status: str
    progress: Dict[str, int]
    current_phase: str
    errors: List[str]


class ReportResponse(BaseModel):
    job_id: str
    status: str
    overall_report: str
    audit_results: List[Dict]
    negotiation_drafts: Dict[str, str]
    summary: Dict[str, Any]
    failed_items: List[str]
    errors: List[str]


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def parse_csv(file_content: str) -> List[Dict]:
    """Parse CSV content into list of items"""
    items = []
    reader = csv.DictReader(io.StringIO(file_content))
    
    for row in reader:
        items.append({
            "name": row.get("item_name", "").strip(),
            "supplier": row.get("supplier", "").strip(),
            "po_price": float(row.get("po_price", 0))
        })
    
    return items


async def run_agent_workflow(job_id: str, items: List[Dict]):
    """Run the LangGraph agent workflow in background"""
    try:
        # Initialize state
        initial_state: AgentState = {
            "job_id": job_id,
            "status": "processing",
            "items": items,
            "market_research": {},
            "audit_results": [],
            "overall_report": "",
            "negotiation_drafts": {},
            "research_progress": 0,
            "audit_progress": 0,
            "report_progress": 0,
            "negotiate_progress": 0,
            "errors": [],
            "failed_items": []
        }
        
        # Save initial state
        save_job(job_id, initial_state)
        
        # Run the agent
        print(f"[API] Starting agent workflow for job {job_id}")
        final_state = await agent_app.ainvoke(initial_state)
        
        print(f"[API] Agent workflow completed for job {job_id}")
        
    except Exception as e:
        print(f"[API] Error in agent workflow: {e}")
        # Update job with error status
        error_state = get_job(job_id)
        if error_state:
            error_state["status"] = "failed"
            error_state["errors"].append(f"Workflow error: {str(e)}")
            save_job(job_id, error_state)


# ============================================================================
# API ENDPOINTS
# ============================================================================

@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "service": "AMI - Agentic Market Intelligence",
        "status": "running",
        "version": "1.0.0"
    }


@app.post("/upload", response_model=UploadResponse)
async def upload_csv(file: UploadFile = File(...)):
    """
    Upload CSV file to start audit
    
    CSV format:
    - item_name: Name of the item
    - supplier: Supplier name
    - po_price: Purchase order price (numeric)
    """
    try:
        # Read and decode file
        content = await file.read()
        file_content = content.decode("utf-8")
        
        # Parse CSV
        items = parse_csv(file_content)
        
        if not items:
            raise HTTPException(status_code=400, detail="CSV file is empty or invalid")
        
        # Generate job ID
        job_id = str(uuid4())
        
        # Start agent workflow in background
        asyncio.create_task(run_agent_workflow(job_id, items))
        
        return UploadResponse(
            job_id=job_id,
            status="processing",
            total_items=len(items),
            message=f"Audit started for {len(items)} items"
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing file: {str(e)}")


@app.get("/status/{job_id}", response_model=StatusResponse)
async def get_status(job_id: str):
    """
    Get real-time progress for a job
    
    Frontend should poll this endpoint every 2 seconds
    """
    job = get_job(job_id)
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    # Determine current phase
    if job["research_progress"] < 100:
        current_phase = "research"
    elif job["audit_progress"] < 100:
        current_phase = "audit"
    elif job["report_progress"] < 100:
        current_phase = "reporter"
    elif job["negotiate_progress"] < 100:
        current_phase = "negotiate"
    else:
        current_phase = "completed"
    
    return StatusResponse(
        job_id=job_id,
        status=job.get("status", "processing"),
        progress={
            "research": job.get("research_progress", 0),
            "audit": job.get("audit_progress", 0),
            "reporter": job.get("report_progress", 0),
            "negotiate": job.get("negotiate_progress", 0)
        },
        current_phase=current_phase,
        errors=job.get("errors", [])
    )


@app.get("/report/{job_id}", response_model=ReportResponse)
async def get_report(job_id: str):
    """
    Get final audit report
    
    Only call this when status is 'completed'
    """
    job = get_job(job_id)
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    if job.get("status") != "completed":
        raise HTTPException(
            status_code=400,
            detail=f"Report not ready. Current status: {job.get('status')}"
        )
    
    # Calculate summary statistics
    audit_results = job.get("audit_results", [])
    overpriced_items = [r for r in audit_results if r["status"] == "overpriced"]
    total_savings = sum(r["savings_potential"] for r in overpriced_items)
    
    return ReportResponse(
        job_id=job_id,
        status=job["status"],
        overall_report=job.get("overall_report", ""),
        audit_results=audit_results,
        negotiation_drafts=job.get("negotiation_drafts", {}),
        summary={
            "total_items": len(audit_results),
            "overpriced_count": len(overpriced_items),
            "total_savings": total_savings,
            "fair_count": len([r for r in audit_results if r["status"] == "fair"]),
            "underpriced_count": len([r for r in audit_results if r["status"] == "underpriced"])
        },
        failed_items=job.get("failed_items", []),
        errors=job.get("errors", [])
    )


# ============================================================================
# RUN SERVER
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
