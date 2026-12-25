import { useState } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import { RefreshCw, Shield, Trash2, Info, CheckCircle2 } from 'lucide-react';
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { Badge } from '../components/ui/Badge';
import { useSystemStatus } from '../hooks/useSystemStatus';
import { useTheme } from '../hooks/useTheme';
import { api } from '../lib/api';

export function SettingsPage() {
  const queryClient = useQueryClient();
  const { data: status, refetch, isRefetching } = useSystemStatus();
  const { theme, setTheme: handleThemeChange } = useTheme();
  const [clearing, setClearing] = useState(false);
  const [clearFeedback, setClearFeedback] = useState<string | null>(null);

  const handleClearHistory = async () => {
    if (
      !window.confirm(
        'Clear all locally stored analyses, claims, sources, and evidence? This cannot be undone.'
      )
    ) {
      return;
    }
    setClearing(true);
    setClearFeedback(null);
    try {
      const res = await api.clearHistory();
      await queryClient.invalidateQueries({ queryKey: ['history'] });
      setClearFeedback(res.message || 'Local analysis history cleared.');
    } catch (err: any) {
      setClearFeedback(`Error: ${err.message || 'Could not clear history.'}`);
    } finally {
      setClearing(false);
    }
  };

  const tavilyConfigured = !!status?.database?.details?.tavily_configured;

  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-slate-900 dark:text-white tracking-tight">
            Settings &amp; System Status
          </h2>
          <p className="text-sm text-slate-500 mt-1">
            Service connectivity, LLM provider settings, theme preferences, and local storage management.
          </p>
        </div>
        <Button
          variant="outline"
          size="sm"
          onClick={() => refetch()}
          disabled={isRefetching}
          className="gap-2"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${isRefetching ? 'animate-spin' : ''}`} />
          Refresh Status
        </Button>
      </div>

      {/* Service Connectivity Grid */}
      <Card>
        <CardHeader>
          <CardTitle>System Connectivity Status</CardTitle>
          <CardDescription>
            Live status of backend services, Ollama LLM, external APIs, and local database (secrets never exposed).
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          {/* Backend API */}
          <div className="flex items-center justify-between p-3.5 rounded-lg border border-slate-200 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-900/40">
            <div>
              <p className="text-sm font-semibold text-slate-900 dark:text-slate-100">FastAPI Backend Engine</p>
              <p className="text-xs text-slate-500">v{status?.backend_version || '1.0.0'} · Port 8000</p>
            </div>
            <Badge variant="success">Operational</Badge>
          </div>

          {/* Demo Mode */}
          <div className="flex items-center justify-between p-3.5 rounded-lg border border-slate-200 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-900/40">
            <div>
              <p className="text-sm font-semibold text-slate-900 dark:text-slate-100">Demo Mode</p>
              <p className="text-xs text-slate-500">
                {status?.demo_mode
                  ? 'Active — sample articles and deterministic fallbacks enabled'
                  : 'Off — live API discovery active'}
              </p>
            </div>
            <Badge variant={status?.demo_mode ? 'warning' : 'success'}>
              {status?.demo_mode ? 'Demo Mode On' : 'Live Mode'}
            </Badge>
          </div>

          {/* Ollama Local LLM */}
          <div className="flex items-center justify-between p-3.5 rounded-lg border border-slate-200 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-900/40">
            <div>
              <div className="flex items-center gap-2">
                <p className="text-sm font-semibold text-slate-900 dark:text-slate-100">Ollama Local LLM</p>
                <Badge variant="neutral" size="sm">{status?.ollama.details?.model || 'llama3.2:3b'}</Badge>
              </div>
              <p className="text-xs text-slate-500 mt-0.5">{status?.ollama.message || 'Checking Ollama...'}</p>
            </div>
            <Badge variant={status?.ollama.status === 'operational' ? 'success' : 'warning'}>
              {status?.ollama.status || 'Offline'}
            </Badge>
          </div>

          {/* NewsAPI */}
          <div className="flex items-center justify-between p-3.5 rounded-lg border border-slate-200 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-900/40">
            <div>
              <p className="text-sm font-semibold text-slate-900 dark:text-slate-100">NewsAPI Discovery</p>
              <p className="text-xs text-slate-500">{status?.news_api.message || 'NewsAPI status'}</p>
            </div>
            <Badge variant={status?.news_api.status === 'operational' ? 'success' : 'neutral'}>
              {status?.news_api.status === 'operational' ? 'Configured' : 'Not Configured'}
            </Badge>
          </div>

          {/* Tavily Optional Search */}
          <div className="flex items-center justify-between p-3.5 rounded-lg border border-slate-200 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-900/40">
            <div>
              <p className="text-sm font-semibold text-slate-900 dark:text-slate-100">Tavily Web Search (Optional)</p>
              <p className="text-xs text-slate-500">
                {tavilyConfigured ? 'API key configured in backend/.env' : 'Not configured (post-MVP optional extension)'}
              </p>
            </div>
            <Badge variant={tavilyConfigured ? 'success' : 'neutral'}>
              {tavilyConfigured ? 'Configured' : 'Not Configured'}
            </Badge>
          </div>

          {/* SQLite DB */}
          <div className="flex items-center justify-between p-3.5 rounded-lg border border-slate-200 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-900/40">
            <div>
              <p className="text-sm font-semibold text-slate-900 dark:text-slate-100">Database Engine</p>
              <p className="text-xs text-slate-500">SQLite 3 (backend/data/truthlens.db)</p>
            </div>
            <Badge variant="success">Operational</Badge>
          </div>
        </CardContent>
      </Card>

      {/* Preferences & Theme */}
      <Card>
        <CardHeader>
          <CardTitle>Display &amp; Theme Preferences</CardTitle>
          <CardDescription>Toggle between research light mode (default) and dark mode.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex items-center gap-3">
            <Button
              variant={theme === 'light' ? 'primary' : 'outline'}
              size="sm"
              onClick={() => handleThemeChange('light')}
            >
              Light Theme (Default)
            </Button>
            <Button
              variant={theme === 'dark' ? 'primary' : 'outline'}
              size="sm"
              onClick={() => handleThemeChange('dark')}
            >
              Dark Theme
            </Button>
          </div>
        </CardContent>
      </Card>

      {/* Local Data Management */}
      <Card>
        <CardHeader>
          <CardTitle>Local Analysis Storage</CardTitle>
          <CardDescription>
            Remove locally stored verification reports from the SQLite database.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <p className="text-xs text-slate-600 dark:text-slate-400">
              Deletes all saved analyses, claims, retrieved sources, and evidence records stored on this machine.
            </p>
            <Button
              variant="danger"
              size="sm"
              loading={clearing}
              onClick={handleClearHistory}
              leftIcon={<Trash2 className="w-3.5 h-3.5" />}
            >
              Clear Local Analysis History
            </Button>
          </div>
          {clearFeedback && (
            <div className="flex items-center gap-2 text-xs text-emerald-700 bg-emerald-50 border border-emerald-200 rounded-lg px-3 py-2">
              <CheckCircle2 className="w-4 h-4 shrink-0" />
              <span>{clearFeedback}</span>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Application Information & Safety */}
      <Card className="border-slate-200 dark:border-slate-800">
        <CardHeader>
          <div className="flex items-center gap-2">
            <Shield className="w-5 h-5 text-brand-600" />
            <CardTitle>Application Information &amp; Security</CardTitle>
          </div>
        </CardHeader>
        <CardContent className="text-xs text-slate-600 dark:text-slate-400 space-y-2 leading-relaxed">
          <div className="flex items-center gap-2 text-slate-700 dark:text-slate-300 font-medium">
            <Info className="w-4 h-4 text-blue-600 shrink-0" />
            <span>TruthLens v1.0.0 — Understand the evidence behind the headline.</span>
          </div>
          <p>
            API keys and sensitive tokens are strictly managed in backend server environment variables (<code>backend/.env</code>) and are never transmitted to or rendered in client-side bundles.
          </p>
          <p>
            TruthLens is an AI-assisted research tool. It analyzes individual claims, highlights evidence and uncertainty, and never serves as an absolute truth detector or legal/medical/financial advisor.
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
