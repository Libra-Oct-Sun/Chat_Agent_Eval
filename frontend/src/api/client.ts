import axios from 'axios';
import type {
  EvaluationResponse,
  StoredEvaluationSummary,
  HealthResponse,
  TaskStatusResponse,
  MultiTurnEvaluationRequest,
  MultiTurnBatchEvaluationRequest,
  RAGEvaluationRequest,
  RAGBatchEvaluationRequest,
  CombinedEvaluationRequest,
  CombinedBatchEvaluationRequest,
} from '../types/api';

const client = axios.create({
  baseURL: '/api/v1',
  headers: {
    'Content-Type': 'application/json',
  },
});

export const api = {
  // Health
  health: () => axios.get<HealthResponse>('/health'),

  // Evaluations
  listEvaluations: () => client.get<StoredEvaluationSummary[]>('/evaluations'),
  getEvaluation: (id: string) => client.get<EvaluationResponse>(`/evaluations/${id}`),

  // Multi-turn
  createMultiTurnEvaluation: (data: MultiTurnEvaluationRequest) =>
    client.post<EvaluationResponse>('/evaluations/multi-turn', data),
  createMultiTurnBatchEvaluation: (data: MultiTurnBatchEvaluationRequest) =>
    client.post<EvaluationResponse>('/evaluations/multi-turn/batch', data),
  submitMultiTurnTask: (data: MultiTurnEvaluationRequest) =>
    client.post<TaskStatusResponse>('/tasks/multi-turn', data),
  submitMultiTurnBatchTask: (data: MultiTurnBatchEvaluationRequest) =>
    client.post<TaskStatusResponse>('/tasks/multi-turn/batch', data),

  // RAG
  createRAGEvaluation: (data: RAGEvaluationRequest) =>
    client.post<EvaluationResponse>('/evaluations/rag', data),
  createRAGBatchEvaluation: (data: RAGBatchEvaluationRequest) =>
    client.post<EvaluationResponse>('/evaluations/rag/batch', data),
  submitRAGTask: (data: RAGEvaluationRequest) =>
    client.post<TaskStatusResponse>('/tasks/rag', data),
  submitRAGBatchTask: (data: RAGBatchEvaluationRequest) =>
    client.post<TaskStatusResponse>('/tasks/rag/batch', data),

  // Combined
  createCombinedEvaluation: (data: CombinedEvaluationRequest) =>
    client.post<EvaluationResponse>('/evaluations/combined', data),
  createCombinedBatchEvaluation: (data: CombinedBatchEvaluationRequest) =>
    client.post<EvaluationResponse>('/evaluations/combined/batch', data),
  submitCombinedTask: (data: CombinedEvaluationRequest) =>
    client.post<TaskStatusResponse>('/tasks/combined', data),
  submitCombinedBatchTask: (data: CombinedBatchEvaluationRequest) =>
    client.post<TaskStatusResponse>('/tasks/combined/batch', data),

  // Tasks
  listTasks: () => client.get<TaskStatusResponse[]>('/tasks'),
  getTask: (taskId: string) => client.get<TaskStatusResponse>(`/tasks/${taskId}`),
  cancelTask: (taskId: string) => client.post<TaskStatusResponse>(`/tasks/${taskId}/cancel`),

  // Configuration
  getConfig: () => client.get<any>('/config'),
  updateConfig: (data: any) => client.put<any>('/config', data),
  reloadConfig: () => client.post<any>('/config/reload'),
  getLlmConfig: () => client.get<any>('/config/llm'),
  updateLlmConfig: (data: any) => client.put<any>('/config/llm', data),
  getEmbeddingConfig: () => client.get<any>('/config/embedding'),
  updateEmbeddingConfig: (data: any) => client.put<any>('/config/embedding', data),
  testLlmConnection: () => client.post<any>('/config/test-llm'),
};
