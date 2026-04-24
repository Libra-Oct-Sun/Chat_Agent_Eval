import { useQuery } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { api } from '../api/client';
import { Card, CardHeader, CardContent } from '../components/Card';
import { StatusTag } from '../components/StatusTag';
import { format } from 'date-fns';
import { zhCN } from 'date-fns/locale';
import './DashboardPage.css';

export function DashboardPage() {
  const navigate = useNavigate();
  
  const { data: evaluations, isLoading } = useQuery({
    queryKey: ['evaluations'],
    queryFn: async () => {
      const response = await api.listEvaluations();
      return response.data;
    },
  });

  if (isLoading) {
    return <div className="page-container">加载中...</div>;
  }

  const stats = {
    total: evaluations?.length || 0,
    completed: evaluations?.filter(e => e.status === 'completed').length || 0,
    multiTurn: evaluations?.filter(e => e.mode === 'multi_turn').length || 0,
    rag: evaluations?.filter(e => e.mode === 'rag').length || 0,
    combined: evaluations?.filter(e => e.mode === 'combined').length || 0,
  };

  const handleNavigateToMode = (mode: string) => {
    if (mode === 'multi_turn') {
      navigate('/multi-turn');
    } else if (mode === 'rag') {
      navigate('/rag');
    } else if (mode === 'combined') {
      navigate('/combined');
    }
  };

  return (
    <div className="page-container">
      <div className="page-header">
        <h1 className="page-title">总览</h1>
        <p className="page-subtitle">客服 Agent 评测系统整体概览</p>
      </div>

      <div className="metrics-grid">
        <Card hover>
          <CardContent>
            <div className="metric-card">
              <div className="metric-label">总评测数</div>
              <div className="metric-value">{stats.total}</div>
            </div>
          </CardContent>
        </Card>
        <Card hover>
          <CardContent>
            <div className="metric-card">
              <div className="metric-label">完成数</div>
              <div className="metric-value">{stats.completed}</div>
            </div>
          </CardContent>
        </Card>
        <Card hover onClick={() => navigate('/multi-turn')} style={{ cursor: 'pointer' }}>
          <CardContent>
            <div className="metric-card">
              <div className="metric-label">多轮评测</div>
              <div className="metric-value">{stats.multiTurn}</div>
            </div>
          </CardContent>
        </Card>
        <Card hover onClick={() => navigate('/rag')} style={{ cursor: 'pointer' }}>
          <CardContent>
            <div className="metric-card">
              <div className="metric-label">RAG 评测</div>
              <div className="metric-value">{stats.rag}</div>
            </div>
          </CardContent>
        </Card>
        <Card hover onClick={() => navigate('/combined')} style={{ cursor: 'pointer' }}>
          <CardContent>
            <div className="metric-card">
              <div className="metric-label">组合评测</div>
              <div className="metric-value">{stats.combined}</div>
            </div>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader title="最近评测" />
        <CardContent>
          <div className="evaluation-list">
            {evaluations?.slice(0, 10).map((evaluation) => (
              <div 
                key={evaluation.evaluation_id} 
                className="evaluation-item"
                onClick={() => handleNavigateToMode(evaluation.mode)}
                style={{ cursor: 'pointer' }}
              >
                <div className="evaluation-info">
                  <div className="evaluation-name">
                    {evaluation.name || evaluation.evaluation_id}
                  </div>
                  <div className="evaluation-meta">
                    <span className="evaluation-mode">{evaluation.mode}</span>
                    <span className="evaluation-time">
                      {format(new Date(evaluation.created_at), 'yyyy-MM-dd HH:mm', { locale: zhCN })}
                    </span>
                  </div>
                </div>
                <StatusTag status={evaluation.status} size="sm" />
              </div>
            ))}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
