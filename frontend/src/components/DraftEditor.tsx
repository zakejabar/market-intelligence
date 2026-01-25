'use client';

import { useState } from 'react';
import { Copy, Download, Check } from 'lucide-react';

interface DraftEditorProps {
    drafts: Record<string, string>;
}

export default function DraftEditor({ drafts }: DraftEditorProps) {
    const items = Object.keys(drafts);
    const [selectedItem, setSelectedItem] = useState<string>(items[0] || '');
    const [editedDraft, setEditedDraft] = useState<string>(drafts[items[0]] || '');
    const [copied, setCopied] = useState(false);

    const handleSelectItem = (item: string) => {
        setSelectedItem(item);
        setEditedDraft(drafts[item]);
        setCopied(false);
    };

    const handleCopy = async () => {
        try {
            await navigator.clipboard.writeText(editedDraft);
            setCopied(true);
            setTimeout(() => setCopied(false), 2000);
        } catch (err) {
            console.error('Failed to copy:', err);
        }
    };

    const handleDownload = () => {
        const blob = new Blob([editedDraft], { type: 'text/plain' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `negotiation_${selectedItem.replace(/\s+/g, '_')}.txt`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
    };

    if (items.length === 0) {
        return (
            <div className="terminal-window">
                <div className="terminal-header">$ ls negotiation_drafts/</div>
                <p className="text-secondary">No drafts generated (no overpriced items found)</p>
            </div>
        );
    }

    return (
        <div className="terminal-window">
            <div className="terminal-header">$ vim negotiation_drafts/{selectedItem.replace(/\s+/g, '_')}.txt</div>

            {/* Item Selector */}
            <div className="draft-selector">
                {items.map(item => (
                    <button
                        key={item}
                        onClick={() => handleSelectItem(item)}
                        className={`terminal-button ${selectedItem === item ? 'bg-accent-green text-bg-dark' : ''}`}
                    >
                        {item}
                    </button>
                ))}
            </div>

            {/* Draft Editor */}
            <textarea
                value={editedDraft}
                onChange={(e) => setEditedDraft(e.target.value)}
                className="terminal-textarea"
                placeholder="Edit negotiation draft..."
            />

            {/* Actions */}
            <div className="draft-actions">
                <button
                    onClick={handleCopy}
                    className="terminal-button flex items-center gap-2"
                >
                    {copied ? (
                        <>
                            <Check size={16} />
                            Copied!
                        </>
                    ) : (
                        <>
                            <Copy size={16} />
                            Copy to Clipboard
                        </>
                    )}
                </button>

                <button
                    onClick={handleDownload}
                    className="terminal-button flex items-center gap-2"
                >
                    <Download size={16} />
                    Download
                </button>
            </div>

            <p className="text-sm text-secondary mt-4">
                💡 Tip: Edit the draft to match your tone before sending to supplier
            </p>
        </div>
    );
}
