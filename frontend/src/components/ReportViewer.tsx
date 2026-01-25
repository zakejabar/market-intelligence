'use client';

interface ReportViewerProps {
    report: string;
}

export default function ReportViewer({ report }: ReportViewerProps) {
    return (
        <div className="terminal-window">
            <div className="terminal-header">$ cat audit_report.txt</div>

            <div className="whitespace-pre-wrap">
                {report.split('\n').map((line, i) => (
                    <div key={i} className="terminal-line">
                        {line || '\u00A0'} {/* Non-breaking space for empty lines */}
                    </div>
                ))}
            </div>
        </div>
    );
}
