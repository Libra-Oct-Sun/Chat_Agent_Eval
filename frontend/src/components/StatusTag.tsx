import './StatusTag.css';
import type { EvaluationStatus, AsyncTaskStatus } from '../types/api';

interface StatusTagProps {
  status: EvaluationStatus | AsyncTaskStatus | string;
  size?: 'sm' | 'md';
}

const statusConfig: Record<string, { label: string; variant: string }> = {
  completed: { label: '完成', variant: 'success' },
  partial: { label: '部分完成', variant: 'warning' },
  failed: { label: '失败', variant: 'error' },
  pending: { label: '等待中', variant: 'info' },
  running: { label: '运行中', variant: 'info' },
  cancelled: { label: '已取消', variant: 'secondary' },
};

export function StatusTag({ status, size = 'md' }: StatusTagProps) {
  const config = statusConfig[status] || { label: status, variant: 'secondary' };
  
  return (
    <span className={`status-tag status-tag-${config.variant} status-tag-${size}`}>
      {config.label}
    </span>
  );
}
