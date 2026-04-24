import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '../api/client';
import { Card, CardHeader, CardContent } from '../components/Card';
import { Button } from '../components/Button';
import { StatusTag } from '../components/StatusTag';
import { RefreshCw, X, Eye } from 'lucide-react';
import { format } from 'date-fns';
import { zhCN } from 'date-fns/locale';
import '../pages/MultiTurnPage.css';

export function TasksPage() {
  const [selectedTaskId, setSelectedTaskId] = useState<string | null>(null);
  const queryClient = useQueryClient();

  // 获取所有任务列表
  const { data: tasks = [], isLoading } = useQuery({
    queryKey: ['tasks'],
    queryFn: async () => {
      const response = await api.listTasks();
      return response.data;
    },
    refetchInterval: 3000, // 每3秒刷新一次
  });

  const cancelMutation = useMutation({
    mutationFn: async (taskId: string) => {
      const response = await api.cancelTask(taskId);
      return response.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['tasks'] });
    },
  });

  const getProgressPercent = (task: any) => {
    if (task.progress_total === 0) return 0;
    return Math.round((task.progress_completed / task.progress_total) * 100);
  };

  return (
    <div className="page-container">
      <div className="page-header">
        <div>
          <h1 className="page-title">异步任务</h1>
          <p className="page-subtitle">查看和管理评测任务</p>
        </div>
        <Button
          variant="secondary"
          onClick={() => queryClient.invalidateQueries({ queryKey: ['tasks'] })}
        >
          <RefreshCw size={16} />
          刷新
        </Button>
      </div>

      <Card>
        <CardHeader title="任务列表" subtitle={`共 ${tasks.length} 个任务`} />
        <CardContent>
          {isLoading ? (
            <div className="loading-state">加载中...</div>
          ) : tasks.length > 0 ? (
            <div className="evaluation-table">
              <table>
                <thead>
                  <tr>
                    <th>任务 ID</th>
                    <th>模式</th>
                    <th>类型</th>
                    <th>状态</th>
                    <th>进度</th>
                    <th>创建时间</th>
                    <th>操作</th>
                  </tr>
                </thead>
                <tbody>
                  {tasks.map((task: any) => (
                    <tr key={task.task_id}>
                      <td className="eval-name">{task.task_id}</td>
                      <td>{task.mode}</td>
                      <td>{task.request_kind}</td>
                      <td>
                        <StatusTag status={task.status} size="sm" />
                      </td>
                      <td>
                        <div className="progress-bar">
                          <div
                            className="progress-fill"
                            style={{ width: `${getProgressPercent(task)}%` }}
                          />
                          <span className="progress-text">
                            {task.progress_completed}/{task.progress_total}
                          </span>
                        </div>
                      </td>
                      <td className="eval-time">
                        {task.started_at
                          ? format(new Date(task.started_at), 'yyyy-MM-dd HH:mm', { locale: zhCN })
                          : '-'}
                      </td>
                      <td>
                        <div style={{ display: 'flex', gap: 'var(--space-2)' }}>
                          {task.cancellable && (
                            <Button
                              size="sm"
                              variant="danger"
                              onClick={() => cancelMutation.mutate(task.task_id)}
                              disabled={cancelMutation.isPending}
                            >
                              <X size={14} />
                              取消
                            </Button>
                          )}
                          {task.evaluation_id && (
                            <Button
                              size="sm"
                              variant="ghost"
                              onClick={() => {
                                // 跳转到评测详情
                                window.location.href = `/evaluations/${task.evaluation_id}`;
                              }}
                            >
                              <Eye size={14} />
                              查看结果
                            </Button>
                          )}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="empty-state">
              <p>暂无任务记录</p>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
