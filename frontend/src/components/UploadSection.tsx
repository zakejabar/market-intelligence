'use client';

import { useState, useCallback } from 'react';
import { Upload, FileText } from 'lucide-react';
import { uploadCSV } from '@/lib/api';
import type { UploadResponse } from '@/types';

interface UploadSectionProps {
    onUploadSuccess: (jobId: string, totalItems: number) => void;
}

export default function UploadSection({ onUploadSuccess }: UploadSectionProps) {
    const [file, setFile] = useState<File | null>(null);
    const [uploading, setUploading] = useState(false);
    const [dragging, setDragging] = useState(false);
    const [error, setError] = useState<string | null>(null);

    const handleDragOver = useCallback((e: React.DragEvent) => {
        e.preventDefault();
        setDragging(true);
    }, []);

    const handleDragLeave = useCallback((e: React.DragEvent) => {
        e.preventDefault();
        setDragging(false);
    }, []);

    const handleDrop = useCallback((e: React.DragEvent) => {
        e.preventDefault();
        setDragging(false);

        const droppedFile = e.dataTransfer.files[0];
        if (droppedFile && droppedFile.name.endsWith('.csv')) {
            setFile(droppedFile);
            setError(null);
        } else {
            setError('Please upload a CSV file');
        }
    }, []);

    const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
        const selectedFile = e.target.files?.[0];
        if (selectedFile) {
            setFile(selectedFile);
            setError(null);
        }
    };

    const handleUpload = async () => {
        if (!file) return;

        setUploading(true);
        setError(null);

        try {
            const response: UploadResponse = await uploadCSV(file);
            onUploadSuccess(response.job_id, response.total_items);
        } catch (err) {
            setError('Upload failed. Please try again.');
            console.error(err);
        } finally {
            setUploading(false);
        }
    };

    return (
        <div className="terminal-window">
            <div className="terminal-header">$ ami-agent --mode upload</div>

            <div
                className={`upload-zone ${dragging ? 'dragging' : ''}`}
                onDragOver={handleDragOver}
                onDragLeave={handleDragLeave}
                onDrop={handleDrop}
                onClick={() => document.getElementById('file-input')?.click()}
            >
                <FileText className="mx-auto mb-4 text-accent-green" size={48} />
                <p className="text-lg mb-2">
                    {file ? file.name : 'Drop CSV file here or click to browse'}
                </p>
                <p className="text-sm text-secondary">
                    Format: item_name, supplier, po_price
                </p>

                <input
                    id="file-input"
                    type="file"
                    accept=".csv"
                    onChange={handleFileChange}
                    className="hidden"
                />
            </div>

            {error && (
                <div className="mt-4 p-3 bg-red-900/20 border border-red-500 rounded text-red-400">
                    ⚠️ {error}
                </div>
            )}

            {file && (
                <div className="mt-4 flex gap-4">
                    <button
                        onClick={handleUpload}
                        disabled={uploading}
                        className="terminal-button flex items-center gap-2"
                    >
                        <Upload size={16} />
                        {uploading ? 'Uploading...' : 'Start Audit'}
                    </button>

                    <button
                        onClick={() => setFile(null)}
                        disabled={uploading}
                        className="terminal-button"
                    >
                        Clear
                    </button>
                </div>
            )}
        </div>
    );
}
