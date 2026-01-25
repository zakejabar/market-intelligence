'use client';

import { useState } from 'react';
import UploadSection from '@/components/UploadSection';
import ProgressTerminal from '@/components/ProgressTerminal';
import ReportViewer from '@/components/ReportViewer';
import DataCharts from '@/components/DataCharts';
import DraftEditor from '@/components/DraftEditor';
import type { ReportResponse } from '@/types';

type Stage = 'upload' | 'processing' | 'results';

export default function Home() {
  const [stage, setStage] = useState<Stage>('upload');
  const [jobId, setJobId] = useState<string>('');
  const [totalItems, setTotalItems] = useState<number>(0);
  const [reportData, setReportData] = useState<ReportResponse | null>(null);

  const handleUploadSuccess = (id: string, items: number) => {
    setJobId(id);
    setTotalItems(items);
    setStage('processing');
  };

  const handleWorkflowComplete = (report: ReportResponse) => {
    setReportData(report);
    setStage('results');
  };

  const handleReset = () => {
    setStage('upload');
    setJobId('');
    setTotalItems(0);
    setReportData(null);
  };

  return (
    <main className="min-h-screen p-8">
      {/* Header */}
      <div className="max-w-7xl mx-auto mb-8">
        <h1 className="text-4xl font-bold text-green mb-2">
          AMI - Agentic Market Intelligence
        </h1>
        <p className="text-secondary">
          AI-powered procurement audit system using LangGraph
        </p>
      </div>

      <div className="max-w-7xl mx-auto">
        {/* Upload Stage */}
        {stage === 'upload' && (
          <UploadSection onUploadSuccess={handleUploadSuccess} />
        )}

        {/* Processing Stage */}
        {stage === 'processing' && (
          <>
            <div className="mb-4 p-4 bg-blue-900/20 border border-blue-500 rounded">
              <p className="text-blue-400">
                🚀 Processing {totalItems} items... This may take a few minutes.
              </p>
            </div>
            <ProgressTerminal
              jobId={jobId}
              onComplete={handleWorkflowComplete}
            />
          </>
        )}

        {/* Results Stage */}
        {stage === 'results' && reportData && (
          <>
            {/* Summary Stats */}
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
              <div className="terminal-window text-center">
                <div className="text-3xl font-bold text-green">
                  {reportData.summary.total_items}
                </div>
                <div className="text-sm text-secondary">Total Items</div>
              </div>
              <div className="terminal-window text-center">
                <div className="text-3xl font-bold text-red">
                  {reportData.summary.overpriced_count}
                </div>
                <div className="text-sm text-secondary">Overpriced</div>
              </div>
              <div className="terminal-window text-center">
                <div className="text-3xl font-bold text-yellow">
                  Rp {reportData.summary.total_savings.toLocaleString()}
                </div>
                <div className="text-sm text-secondary">Potential Savings</div>
              </div>
              <div className="terminal-window text-center">
                <div className="text-3xl font-bold text-blue">
                  {reportData.summary.fair_count}
                </div>
                <div className="text-sm text-secondary">Fair Priced</div>
              </div>
            </div>

            {/* AI Report */}
            <ReportViewer report={reportData.overall_report} />

            {/* Charts */}
            <DataCharts
              auditResults={reportData.audit_results}
              summary={reportData.summary}
            />

            {/* Negotiation Drafts */}
            {Object.keys(reportData.negotiation_drafts).length > 0 && (
              <div className="mt-6">
                <h2 className="text-2xl font-bold text-green mb-4">
                  ✉️ Negotiation Drafts
                </h2>
                <DraftEditor drafts={reportData.negotiation_drafts} />
              </div>
            )}

            {/* Failed Items Warning */}
            {reportData.failed_items.length > 0 && (
              <div className="mt-6 p-4 bg-yellow-900/20 border border-yellow-500 rounded">
                <p className="text-yellow-400 font-bold mb-2">
                  ⚠️ Failed to research {reportData.failed_items.length} items:
                </p>
                <ul className="text-yellow-300 text-sm list-disc list-inside">
                  {reportData.failed_items.map((item, i) => (
                    <li key={i}>{item}</li>
                  ))}
                </ul>
              </div>
            )}

            {/* Reset Button */}
            <div className="mt-8 text-center">
              <button
                onClick={handleReset}
                className="terminal-button"
              >
                🔄 Start New Audit
              </button>
            </div>
          </>
        )}
      </div>
    </main>
  );
}
