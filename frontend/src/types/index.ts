// TypeScript types for the application

export interface UploadResponse {
  job_id: string;
  status: string;
  total_items: number;
  message: string;
}

export interface StatusResponse {
  job_id: string;
  status: 'processing' | 'completed' | 'failed';
  progress: {
    research: number;
    audit: number;
    reporter: number;
    negotiate: number;
  };
  current_phase: string;
  errors: string[];
}

export interface AuditResult {
  item: string;
  supplier: string;
  po_price: number;
  market_avg: number;
  market_min: number;
  market_max: number;
  price_gap: number;
  price_gap_pct: number;
  status: 'overpriced' | 'fair' | 'underpriced';
  savings_potential: number;
  sources: string[];
  sample_size: number;
}

export interface ReportResponse {
  job_id: string;
  status: string;
  overall_report: string;
  audit_results: AuditResult[];
  negotiation_drafts: Record<string, string>;
  summary: {
    total_items: number;
    overpriced_count: number;
    total_savings: number;
    fair_count: number;
    underpriced_count: number;
  };
  failed_items: string[];
  errors: string[];
}
