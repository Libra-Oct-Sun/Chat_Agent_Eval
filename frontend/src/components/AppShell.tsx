import { ReactNode } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { LayoutDashboard, MessageSquare, Database, Layers, ListTodo, Settings } from 'lucide-react';
import './AppShell.css';

interface AppShellProps {
  children: ReactNode;
}

const navItems = [
  { path: '/', icon: LayoutDashboard, label: '总览' },
  { path: '/multi-turn', icon: MessageSquare, label: '多轮评测' },
  { path: '/rag', icon: Database, label: 'RAG 评测' },
  { path: '/combined', icon: Layers, label: '组合评测' },
  { path: '/tasks', icon: ListTodo, label: '异步任务' },
  { path: '/settings', icon: Settings, label: '系统配置' },
];

export function AppShell({ children }: AppShellProps) {
  const location = useLocation();

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="sidebar-header">
          <h1 className="sidebar-title">客服 Agent 评测</h1>
        </div>
        <nav className="sidebar-nav">
          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive = location.pathname === item.path;
            return (
              <Link
                key={item.path}
                to={item.path}
                className={`nav-item ${isActive ? 'nav-item-active' : ''}`}
              >
                <Icon size={20} />
                <span>{item.label}</span>
              </Link>
            );
          })}
        </nav>
      </aside>
      <main className="main-content">
        {children}
      </main>
    </div>
  );
}
