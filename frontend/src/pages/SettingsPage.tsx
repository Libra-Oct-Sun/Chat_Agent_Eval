import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '../api/client';
import { Card, CardHeader, CardContent } from '../components/Card';
import { Button } from '../components/Button';
import { Input } from '../components/Input';
import { Save, RefreshCw } from 'lucide-react';
import './SettingsPage.css';

export function SettingsPage() {
  const queryClient = useQueryClient();
  const [llmConfig, setLlmConfig] = useState({
    provider: '',
    api_key: '',
    api_base: '',
    model: '',
    temperature: 0.7,
    max_tokens: 2000,
  });
  const [embeddingConfig, setEmbeddingConfig] = useState({
    provider: '',
    api_key: '',
    api_base: '',
    model: '',
  });

  const { data: health } = useQuery({
    queryKey: ['health'],
    queryFn: async () => {
      const response = await api.health();
      return response.data;
    },
  });

  const { data: config } = useQuery({
    queryKey: ['config'],
    queryFn: async () => {
      const response = await api.getConfig();
      return response.data;
    },
    onSuccess: (data) => {
      if (data.llm) {
        setLlmConfig(data.llm);
      }
      if (data.embedding) {
        setEmbeddingConfig(data.embedding);
      }
    },
  });

  const updateLlmMutation = useMutation({
    mutationFn: async (data: any) => {
      const response = await api.updateLlmConfig(data);
      return response.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['config'] });
      alert('LLM 配置已更新');
    },
  });

  const testLlmMutation = useMutation({
    mutationFn: async () => {
      const response = await api.testLlmConnection();
      return response.data;
    },
    onSuccess: (data) => {
      if (data.success) {
        alert(`测试成功！\n响应: ${data.response}`);
      } else {
        alert(`测试失败！\n错误: ${data.message}`);
      }
    },
    onError: (error: any) => {
      alert(`测试失败！\n${error.response?.data?.detail || error.message}`);
    },
  });

  const updateEmbeddingMutation = useMutation({
    mutationFn: async (data: any) => {
      const response = await api.updateEmbeddingConfig(data);
      return response.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['config'] });
      alert('Embedding 配置已更新');
    },
  });

  const reloadMutation = useMutation({
    mutationFn: async () => {
      const response = await api.reloadConfig();
      return response.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['config'] });
      alert('配置已重新加载');
    },
  });

  return (
    <div className="page-container">
      <div className="page-header">
        <div>
          <h1 className="page-title">系统配置</h1>
          <p className="page-subtitle">管理 API Key 和系统设置</p>
        </div>
        <Button
          variant="secondary"
          onClick={() => reloadMutation.mutate()}
          disabled={reloadMutation.isPending}
        >
          <RefreshCw size={16} />
          重新加载配置
        </Button>
      </div>

      <div className="settings-grid">
        <Card>
          <CardHeader title="系统信息" />
          <CardContent>
            <div className="info-list">
              <div className="info-item">
                <span className="info-label">存储目录:</span>
                <span className="info-value">{health?.storage_dir || '-'}</span>
              </div>
              <div className="info-item">
                <span className="info-label">任务目录:</span>
                <span className="info-value">{health?.task_dir || '-'}</span>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader title="LLM 配置" subtitle="配置大语言模型 API" />
          <CardContent>
            <div className="config-form">
              <Input
                label="Provider"
                value={llmConfig.provider}
                onChange={(e) => setLlmConfig({ ...llmConfig, provider: e.target.value })}
                placeholder="openai"
              />
              <Input
                label="API Key"
                type="password"
                value={llmConfig.api_key}
                onChange={(e) => setLlmConfig({ ...llmConfig, api_key: e.target.value })}
                placeholder="sk-..."
              />
              <Input
                label="API Base (可选)"
                value={llmConfig.api_base}
                onChange={(e) => setLlmConfig({ ...llmConfig, api_base: e.target.value })}
                placeholder="https://api.openai.com/v1"
              />
              <Input
                label="Model"
                value={llmConfig.model}
                onChange={(e) => setLlmConfig({ ...llmConfig, model: e.target.value })}
                placeholder="gpt-4"
              />
              <div className="form-row">
                <Input
                  label="Temperature"
                  type="number"
                  step="0.1"
                  min="0"
                  max="2"
                  value={llmConfig.temperature}
                  onChange={(e) => setLlmConfig({ ...llmConfig, temperature: parseFloat(e.target.value) })}
                />
                <Input
                  label="Max Tokens"
                  type="number"
                  value={llmConfig.max_tokens}
                  onChange={(e) => setLlmConfig({ ...llmConfig, max_tokens: parseInt(e.target.value) })}
                />
              </div>
              <Button
                onClick={() => updateLlmMutation.mutate(llmConfig)}
                disabled={updateLlmMutation.isPending}
              >
                <Save size={16} />
                保存 LLM 配置
              </Button>
              <Button
                variant="secondary"
                onClick={() => testLlmMutation.mutate()}
                disabled={testLlmMutation.isPending}
              >
                {testLlmMutation.isPending ? '测试中...' : '测试连接'}
              </Button>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader title="Embedding 配置" subtitle="配置向量化模型 API" />
          <CardContent>
            <div className="config-form">
              <Input
                label="Provider"
                value={embeddingConfig.provider}
                onChange={(e) => setEmbeddingConfig({ ...embeddingConfig, provider: e.target.value })}
                placeholder="openai"
              />
              <Input
                label="API Key"
                type="password"
                value={embeddingConfig.api_key}
                onChange={(e) => setEmbeddingConfig({ ...embeddingConfig, api_key: e.target.value })}
                placeholder="sk-..."
              />
              <Input
                label="API Base (可选)"
                value={embeddingConfig.api_base}
                onChange={(e) => setEmbeddingConfig({ ...embeddingConfig, api_base: e.target.value })}
                placeholder="https://api.openai.com/v1"
              />
              <Input
                label="Model"
                value={embeddingConfig.model}
                onChange={(e) => setEmbeddingConfig({ ...embeddingConfig, model: e.target.value })}
                placeholder="text-embedding-ada-002"
              />
              <Button
                onClick={() => updateEmbeddingMutation.mutate(embeddingConfig)}
                disabled={updateEmbeddingMutation.isPending}
              >
                <Save size={16} />
                保存 Embedding 配置
              </Button>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
