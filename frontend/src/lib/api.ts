// TEMPORARY: Use local proxy to bypass CORS
// const API_BASE_URL = 'http://localhost:8000';
// const API_BASE_URL = 'https://n8n.internaltools.biz/webhook-test/upload';
const API_BASE_URL = '/api/proxy'; // Calls local Next.js API route

export async function uploadCSV(file: File) {
    const formData = new FormData();
    formData.append('file', file);

    const response = await fetch(`${API_BASE_URL}`, {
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
