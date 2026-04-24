export type EvaluationMode = 'multi_turn' | 'rag' | 'combined';
export type EvaluationStatus = 'completed' | 'partial' | 'failed';
export type AsyncTaskStatus = 'pending' | 'running' | 'completed' | 'failed' | 'cancelled';

export interface ArtifactInfo {
  name: string;
  download_url: string;
  media_type: string;
}

export interface EvaluationResponse {
  evaluation_id: string;
  mode: EvaluationMode;
  status: EvaluationStatus;
  name?: string;
  created_at: string;
  result: Record<string, any>;
  artifacts: ArtifactInfo[];
}

export interface StoredEvaluationSummary {
  evaluation_id: string;
  mode: EvaluationMode;
  status: EvaluationStatus;
  name?: string;
  created_at: string;
}

export interface HealthResponse {
  storage_dir: string;
  task_dir: string;
}

export interface BatchProgressItem {
  index: number;
  name: string;
  status?: string;
  started_at?: string;
  finished_at?: string;
  result_status?: string;
}

export interface TaskStatusResponse {
  task_id: string;
  mode: EvaluationMode;
  request_kind: 'single' | 'batch';
  status: AsyncTaskStatus;
  progress_completed: number;
  progress_total: number;
  progress_percent: number;
  progress_items?: BatchProgressItem[];
  evaluation_id?: string;
  cancellable: boolean;
  cancel_reason?: string;
  started_at?: string;
  finished_at?: string;
}

export interface MultiTurnEvaluationRequest {
  case_data: Record<string, any>;
  name?: string;
  persist?: boolean;
  csat_scores?: any;
  exception_results?: any[];
  backend_config?: any;
}

export interface MultiTurnBatchItem {
  case_data: Record<string, any>;
  name?: string;
  csat_scores?: any;
  exception_results?: any[];
}

export interface MultiTurnBatchEvaluationRequest {
  items: MultiTurnBatchItem[];
  persist?: boolean;
  backend_config?: any;
}

export interface RAGEvaluationRequest {
  case_data: Record<string, any>;
  name?: string;
  persist?: boolean;
  backend_config?: any;
}

export interface RAGBatchItem {
  case_data: Record<string, any>;
  name?: string;
}

export interface RAGBatchEvaluationRequest {
  items: RAGBatchItem[];
  persist?: boolean;
  backend_config?: any;
}

export interface CombinedEvaluationRequest {
  multi_turn_case: Record<string, any>;
  rag_case: Record<string, any>;
  name?: string;
  persist?: boolean;
  csat_scores?: any;
  exception_results?: any[];
  backend_config?: any;
}

export interface CombinedBatchItem {
  multi_turn_case: Record<string, any>;
  rag_case: Record<string, any>;
  name?: string;
  csat_scores?: any;
  exception_results?: any[];
}

export interface CombinedBatchEvaluationRequest {
  items: CombinedBatchItem[];
  persist?: boolean;
  backend_config?: any;
}
