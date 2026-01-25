'use client';

import { useState, useEffect } from 'react';
import { CheckCircle2, Loader2, Circle } from 'lucide-react';
import { getStatus, getReport } from '@/lib/api';
import type { StatusResponse, ReportResponse } from '@/types';

interface ProgressTerminalProps {
    jobId: string;
    onComplete: (report: ReportResponse) => void;
}

interface ProgressBarProps {
    label: string;
    progress: number;
    icon: 'loading' | 'done' | 'pending';
}

function ProgressBar({ label, progress, icon }: ProgressBarProps) {
    const getIcon = () => {
        if (icon === 'done') return <CheckCircle2 size={16} className="text-green" />;
        if (icon === 'loading') return <Loader2 size={16} className="text-blue animate-spin" />;
        return <Circle size={16} className="text-secondary" />;
    };

    return (
        <div className="progress-container">
            <div className="progress-label">
                {getIcon()}
                <span>{label}</span>
                <span className="ml-auto text-secondary">{progress}%</span>
            </div>
            <div className="progress-bar">
                <div
                    className="progress-fill"
                    style={{ width: `${progress}%` }}
                />
            </div>
        </div>
    );
}

export default function ProgressTerminal({ jobId, onComplete }: ProgressTerminalProps) {
    const [status, setStatus] = useState<StatusResponse | null>(null);
    const [logs, setLogs] = useState<string[]>([
        '> Initializing agent workflow...',
        '> Job ID: ' + jobId,
    ]);

    useEffect(() => {
        const interval = setInterval(async () => {
            try {
                const data: StatusResponse = await getStatus(jobId);
                setStatus(data);

                // Add log messages based on progress
                if (data.progress.research === 100 && !logs.includes('> Research complete')) {
                    setLogs(prev => [...prev, '> Research complete']);
                }
                if (data.progress.audit === 100 && !logs.includes('> Audit complete')) {
                    setLogs(prev => [...prev, '> Audit complete']);
                }
                if (data.progress.reporter === 100 && !logs.includes('> Report generated')) {
                    setLogs(prev => [...prev, '> Report generated']);
                }

                // Fetch final report when complete
                if (data.status === 'completed') {
                    clearInterval(interval);
                    setLogs(prev => [...prev, '> Workflow complete! Fetching results...']);

                    const report: ReportResponse = await getReport(jobId);
                    onComplete(report);
                }
            } catch (error) {
                console.error('Error fetching status:', error);
            }
        }, 2000); // Poll every 2 seconds

        return () => clearInterval(interval);
    }, [jobId, onComplete, logs]);

    if (!status) {
        return (
            <div className="terminal-window">
                <div className="terminal-header">$ agent-workflow --job-id {jobId}</div>
                <div className="flex items-center gap-2">
                    <Loader2 className="animate-spin text-green" size={20} />
                    <span>Connecting to agent...</span>
                </div>
            </div>
        );
    }

    const getProgressIcon = (progress: number, currentPhase: string, nodeName: string): 'loading' | 'done' | 'pending' => {
        if (progress === 100) return 'done';
        if (currentPhase === nodeName) return 'loading';
        return 'pending';
    };

    return (
        <div className="terminal-window">
            <div className="terminal-header">$ agent-workflow --job-id {jobId}</div>

            {/* Progress Bars */}
            <div className="mb-6">
                <ProgressBar
                    label="🔍 Researching market prices"
                    progress={status.progress.research}
                    icon={getProgressIcon(status.progress.research, status.current_phase, 'research')}
                />
                <ProgressBar
                    label="📊 Analyzing price gaps"
                    progress={status.progress.audit}
                    icon={getProgressIcon(status.progress.audit, status.current_phase, 'audit')}
                />
                <ProgressBar
                    label="📝 Generating AI report"
                    progress={status.progress.reporter}
                    icon={getProgressIcon(status.progress.reporter, status.current_phase, 'reporter')}
                />
                <ProgressBar
                    label="✉️ Creating negotiation drafts"
                    progress={status.progress.negotiate}
                    icon={getProgressIcon(status.progress.negotiate, status.current_phase, 'negotiate')}
                />
            </div>

            {/* Terminal Logs */}
            <div className="border-t border-terminal-border pt-4">
                {logs.map((log, i) => (
                    <div key={i} className="terminal-line text-sm text-secondary">
                        {log}
                    </div>
                ))}
                {status.status === 'processing' && (
                    <div className="terminal-line text-sm text-green flex items-center gap-1">
                        <span>Processing</span>
                        <span className="cursor" />
                    </div>
                )}
            </div>

            {/* Errors */}
            {status.errors.length > 0 && (
                <div className="mt-4 p-3 bg-red-900/20 border border-red-500 rounded">
                    <p className="text-red-400 font-bold mb-2">⚠️ Errors:</p>
                    {status.errors.map((error, i) => (
                        <p key={i} className="text-red-300 text-sm">{error}</p>
                    ))}
                </div>
            )}
        </div>
    );
}
