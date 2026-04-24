import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '../api/client';
import { Card, CardHeader, CardContent } from '../components/Card';
import { Button } from '../components/Button';
import { Modal } from '../components/Modal';
import { Input, Textarea } from '../components/Input';
import { StatusTag } from '../components/StatusTag';
import { Plus, Eye, Layers } from 'lucide-react';
import { format } from 'date-fns';
import { zhCN } from 'date-fns/locale';
import type { MultiTurnEvaluationRequest, MultiTurnBatchEvaluationRequest } from '../types/api';
import './MultiTurnPage.css';

export function MultiTurnPage() {
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [showBatchModal, setShowBatchModal] = useState(false);
  const [showDetailModal, setShowDetailModal] = useState(false);
  const [selectedEvalId, setSelectedEvalId] = useState<string | null>(null);
  const [formData, setFormData] = useState({
    name: '',
    caseData: '',
    persist: true,
  });
  const [batchFormData, setBatchFormData] = useState({
    items: '',
    persist: true,
  });
  const [formError, setFormError] = useState('');
  const [batchError, setBatchError] = useState('');

  const queryClient = useQueryClient();

  const { data: evaluations, isLoading } = useQuery({
    queryKey: ['evaluations'],
    queryFn: async () => {
      const response = await api.listEvaluations();
      return response.data.filter(e => e.mode === 'multi_turn');
    },
  });

  const { data: selectedEval } = useQuery({
    queryKey: ['evaluation', selectedEvalId],
    queryFn: async () => {
      if (!selectedEvalId) return null;
      const response = await api.getEvaluation(selectedEvalId);
      return response.data;
    },
    enabled: !!selectedEvalId,
  });

  const createMutation = useMutation({
    mutationFn: async (data: MultiTurnEvaluationRequest) => {
      const response = await api.createMultiTurnEvaluation(data);
      return response.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['evaluations'] });
      setShowCreateModal(false);
      setFormData({ name: '', caseData: '', persist: true });
      setFormError('');
    },
    onError: (error: any) => {
      setFormError(error.response?.data?.detail || '创建失败');
    },
  });

  const createBatchMutation = useMutation({
    mutationFn: async (data: MultiTurnBatchEvaluationRequest) => {
      const response = await api.createMultiTurnBatchEvaluation(data);
      return response.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['evaluations'] });
      setShowBatchModal(false);
      setBatchFormData({ items: '', persist: true });
      setBatchError('');
    },
    onError: (error: any) => {
      setBatchError(error.response?.data?.detail || '创建失败');
    },
  });

  const handleSubmit = () => {
    try {
      const caseData = JSON.parse(formData.caseData);
      createMutation.mutate({
        name: formData.name || undefined,
        case_data: caseData,
        persist: formData.persist,
      });
    } catch (e) {
      setFormError('JSON 格式错误');
    }
  };

  const handleBatchSubmit = () => {
    try {
      const items = JSON.parse(batchFormData.items);
      if (!Array.isArray(items)) {
        setBatchError('items 必须是数组格式');
        return;
      }
      createBatchMutation.mutate({
        items: items.map(item => ({
          case_data: item.case_data,
          name: item.name,
          csat_scores: item.csat_scores,
          exception_results: item.exception_results,
        })),
        persist: batchFormData.persist,
      });
    } catch (e) {
      setBatchError('JSON 格式错误');
    }
  };

  const handleViewDetail = (evalId: string) => {
    setSelectedEvalId(evalId);
    setShowDetailModal(true);
  };

  return (
    <div className="page-container">
      <div className="page-header">
        <div>
          <h1 className="page-title">多轮评测</h1>
          <p className="page-subtitle">评估客服 Agent 在多轮对话中的表现</p>
        </div>
        <div style={{ display: 'flex', gap: 'var(--space-3)' }}>
          <Button variant="secondary" onClick={() => setShowBatchModal(true)}>
            <Layers size={16} />
            批量评测
          </Button>
          <Button onClick={() => setShowCreateModal(true)}>
            <Plus size={16} />
            新建评测
          </Button>
        </div>
      </div>

      <Card>
        <CardHeader title="评测列表" subtitle={`共 ${evaluations?.length || 0} 条记录`} />
        <CardContent>
          {isLoading ? (
            <div className="loading-state">加载中...</div>
          ) : evaluations && evaluations.length > 0 ? (
            <div className="evaluation-table">
              <table>
                <thead>
                  <tr>
                    <th>名称</th>
                    <th>状态</th>
                    <th>创建时间</th>
                    <th>操作</th>
                  </tr>
                </thead>
                <tbody>
                  {evaluations.map((evaluation) => (
                    <tr key={evaluation.evaluation_id}>
                      <td className="eval-name">
                        {evaluation.name || evaluation.evaluation_id}
                      </td>
                      <td>
                        <StatusTag status={evaluation.status} size="sm" />
                      </td>
                      <td className="eval-time">
                        {format(new Date(evaluation.created_at), 'yyyy-MM-dd HH:mm', { locale: zhCN })}
                      </td>
                      <td>
                        <Button
                          size="sm"
                          variant="ghost"
                          onClick={() => handleViewDetail(evaluation.evaluation_id)}
                        >
                          <Eye size={14} />
                          查看
                        </Button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="empty-state">
              <p>暂无评测记录</p>
              <Button variant="secondary" onClick={() => setShowCreateModal(true)}>
                创建第一个评测
              </Button>
            </div>
          )}
        </CardContent>
      </Card>

      <Modal
        isOpen={showCreateModal}
        onClose={() => setShowCreateModal(false)}
        title="创建多轮评测"
        size="lg"
      >
        <div className="form-container">
          <Input
            label="评测名称（可选）"
            placeholder="例如：机票预订场景测试"
            value={formData.name}
            onChange={(e) => setFormData({ ...formData, name: e.target.value })}
          />
          <Textarea
            label="Case 数据（JSON 格式）"
            placeholder={`{
  "task_id": "机票预订_001",
  "scenario_category": "standard_flow",
  "dialog_flow": [
    {
      "turn_id": 1,
      "user_input": "我想订机票",
      "expected_intent": "book_flight",
      "expected_slots": {}
    }
  ]
}`}
            value={formData.caseData}
            onChange={(e) => setFormData({ ...formData, caseData: e.target.value })}
            rows={15}
            error={formError}
          />
          <div className="form-actions">
            <Button variant="secondary" onClick={() => setShowCreateModal(false)}>
              取消
            </Button>
            <Button onClick={handleSubmit} disabled={createMutation.isPending}>
              {createMutation.isPending ? '创建中...' : '创建评测'}
            </Button>
          </div>
        </div>
      </Modal>

      <Modal
        isOpen={showBatchModal}
        onClose={() => setShowBatchModal(false)}
        title="批量多轮评测"
        size="lg"
      >
        <div className="form-container">
          <Textarea
            label="批量 Case 数据（JSON 数组格式）"
            placeholder={`[
  {
    "name": "场景1",
    "case_data": {
      "task_id": "机票预订_001",
      "scenario_category": "standard_flow",
      "dialog_flow": [
        {
          "turn_id": 1,
          "user_input": "我想订机票",
          "expected_intent": "book_flight",
          "expected_slots": {}
        }
      ]
    }
  },
  {
    "name": "场景2",
    "case_data": {
      "task_id": "机票预订_002",
      "scenario_category": "standard_flow",
      "dialog_flow": [
        {
          "turn_id": 1,
          "user_input": "帮我查航班",
          "expected_intent": "query_flight",
          "expected_slots": {}
        }
      ]
    }
  }
]`}
            value={batchFormData.items}
            onChange={(e) => setBatchFormData({ ...batchFormData, items: e.target.value })}
            rows={20}
            error={batchError}
          />
          <div className="form-actions">
            <Button variant="secondary" onClick={() => setShowBatchModal(false)}>
              取消
            </Button>
            <Button onClick={handleBatchSubmit} disabled={createBatchMutation.isPending}>
              {createBatchMutation.isPending ? '创建中...' : '批量创建'}
            </Button>
          </div>
        </div>
      </Modal>

      <Modal
        isOpen={showDetailModal}
        onClose={() => {
          setShowDetailModal(false);
          setSelectedEvalId(null);
        }}
        title="评测详情"
        size="xl"
      >
        {selectedEval && (
          <div className="detail-container">
            <div className="detail-section">
              <h3>基本信息</h3>
              <div className="detail-grid">
                <div className="detail-item">
                  <span className="detail-label">评测 ID:</span>
                  <span className="detail-value">{selectedEval.evaluation_id}</span>
                </div>
                <div className="detail-item">
                  <span className="detail-label">名称:</span>
                  <span className="detail-value">{selectedEval.name || '-'}</span>
                </div>
                <div className="detail-item">
                  <span className="detail-label">状态:</span>
                  <StatusTag status={selectedEval.status} size="sm" />
                </div>
                <div className="detail-item">
                  <span className="detail-label">创建时间:</span>
                  <span className="detail-value">
                    {format(new Date(selectedEval.created_at), 'yyyy-MM-dd HH:mm:ss', { locale: zhCN })}
                  </span>
                </div>
              </div>
            </div>

            <div className="detail-section">
              <h3>评测结果</h3>
              <pre className="result-json">
                {JSON.stringify(selectedEval.result, null, 2)}
              </pre>
            </div>

            {selectedEval.artifacts && selectedEval.artifacts.length > 0 && (
              <div className="detail-section">
                <h3>产物文件</h3>
                <div className="artifacts-list">
                  {selectedEval.artifacts.map((artifact) => (
                    <a
                      key={artifact.name}
                      href={artifact.download_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="artifact-link"
                    >
                      {artifact.name}
                    </a>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </Modal>
    </div>
  );
}
