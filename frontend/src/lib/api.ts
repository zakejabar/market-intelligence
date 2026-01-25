// API client for backend communication

const API_BASE_URL = 'http://localhost:8000';

export async function uploadCSV(file: File) {
    const formData = new FormData();
    formData.append('file', file);

    const response = await fetch(`${API_BASE_URL}/upload`, {
        method: 'POST',
        body: formData,
    });

    if (!response.ok) {
        throw new Error('Upload failed');
    }

    return response.json();
}

export async function getStatus(jobId: string) {
    const response = await fetch(`${API_BASE_URL}/status/${jobId}`);

    if (!response.ok) {
        throw new Error('Failed to fetch status');
    }

    return response.json();
}

export async function getReport(jobId: string) {
    const response = await fetch(`${API_BASE_URL}/report/${jobId}`);

    if (!response.ok) {
        throw new Error('Failed to fetch report');
    }

    return response.json();
}
