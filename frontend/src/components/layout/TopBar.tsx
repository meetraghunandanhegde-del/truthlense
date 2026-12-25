import { useEffect, useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { Menu, Sun, Moon, HelpCircle } from 'lucide-react';
import { checkHealth } from '../../api';
import { useTheme } from '../../hooks/useTheme';

interface TopBarProps {
  onMenuClick: () => void;
}

const routeTitles: Record<string, string> = {
  '/app': 'Workspace Overview',
  '/app/new': 'New Analysis',
  '/app/forward-check': 'Check a Forward',
  '/app/search': 'Search News',
  '/app/history': 'Analysis History',
  '/app/how-it-works': 'How It Works',
  '/app/settings': 'Settings & Status',
};

export default function TopBar({ onMenuClick }: TopBarProps) {
  const location = useLocation();
  const [healthy, setHealthy] = useState<boolean | null>(null);
  const { theme, toggleTheme } = useTheme();

  const title = (() => {
    if (location.pathname.includes('/progress')) return 'Analyzing…';
    if (location.pathname.match(/\/app\/(analysis|results)\/\d+$/)) return 'Analysis Results';
    return routeTitles[location.pathname] ?? 'TruthLens';
  })();

  useEffect(() => {
    checkHealth()
      .then((d) => setHealthy(d.status === 'ok' || d.status === 'healthy'))
      .catch(() => setHealthy(false));
  }, []);

  return (
    <header className="h-14 bg-white dark:bg-slate-900 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between px-4 shrink-0 no-print">
      <div className="flex items-center gap-3">
        <button
          type="button"
          className="md:hidden p-1.5 rounded-lg text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-800"
          onClick={onMenuClick}
          aria-label="Open menu"
        >
          <Menu size={20} />
        </button>
        <h1 className="text-base font-semibold text-slate-800 dark:text-slate-100">{title}</h1>
      </div>

      <div className="flex items-center gap-3">
        {/* Health indicator */}
        <div
          className="flex items-center gap-1.5"
          title={healthy === null ? 'Checking…' : healthy ? 'API online' : 'API offline'}
        >
          <span
            className={`w-2 h-2 rounded-full ${
              healthy === null
                ? 'bg-slate-300 animate-pulse'
                : healthy
                ? 'bg-green-500'
                : 'bg-red-500'
            }`}
          />
          <span className="text-xs text-slate-500 dark:text-slate-400 hidden sm:inline">
            {healthy === null ? 'Checking' : healthy ? 'Online' : 'Offline'}
          </span>
        </div>

        {/* Working Theme Toggle */}
        <button
          type="button"
          onClick={toggleTheme}
          className="p-1.5 rounded-lg text-slate-500 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 hover:text-slate-700 dark:hover:text-slate-200 transition-colors"
          aria-label={theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'}
          title={theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'}
        >
          {theme === 'dark' ? <Sun size={18} /> : <Moon size={18} />}
        </button>

        {/* Help */}
        <Link
          to="/app/how-it-works"
          className="p-1.5 rounded-lg text-slate-500 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 hover:text-slate-700 dark:hover:text-slate-200 transition-colors"
          aria-label="How TruthLens works"
          title="How TruthLens works"
        >
          <HelpCircle size={18} />
        </Link>
      </div>
    </header>
  );
}
