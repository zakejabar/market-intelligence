"""
In-memory job storage for AMI agent
"""
from typing import Dict, Optional
from datetime import datetime

# In-memory store: {job_id: state_dict}
job_store: Dict[str, Dict] = {}


def save_job(job_id: str, state: Dict) -> None:
    """Save job state to in-memory store"""
    state["updated_at"] = datetime.now().isoformat()
    job_store[job_id] = state


def get_job(job_id: str) -> Optional[Dict]:
    """Retrieve job state from store"""
    return job_store.get(job_id)


def update_progress(job_id: str, node: str, progress: int) -> None:
    """Update progress for a specific node"""
    if job_id in job_store:
        progress_key = f"{node}_progress"
        job_store[job_id][progress_key] = progress
        job_store[job_id]["updated_at"] = datetime.now().isoformat()


def list_jobs() -> Dict[str, Dict]:
    """List all jobs (for debugging)"""
    return job_store


def delete_job(job_id: str) -> bool:
    """Delete a job from store"""
    if job_id in job_store:
        del job_store[job_id]
        return True
    return False
