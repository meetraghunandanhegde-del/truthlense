import { NavLink } from 'react-router-dom';
import { clsx } from 'clsx';
import {
  ScanSearch,
  LayoutDashboard,
  PlusCircle,
  Search,
  MessageSquare,
  History,
  HelpCircle,
  Settings,
  X,
} from 'lucide-react';

interface SidebarProps {
  open: boolean;
  onClose: () => void;
}

const navItems = [
  { label: 'Overview', to: '/app', icon: LayoutDashboard },
  { label: 'New Analysis', to: '/app/new', icon: PlusCircle },
  { label: 'Check a Forward', to: '/app/forward-check', icon: MessageSquare },
  { label: 'Search News', to: '/app/search', icon: Search },
  { label: 'Analysis History', to: '/app/history', icon: History },
  { label: 'How It Works', to: '/app/how-it-works', icon: HelpCircle },
  { label: 'Settings', to: '/app/settings', icon: Settings },
];

export default function Sidebar({ open, onClose }: SidebarProps) {
  return (
    <>
      {/* Mobile overlay */}
      {open && (
        <div
          className="fixed inset-0 z-20 bg-black/30 md:hidden"
          onClick={onClose}
          aria-hidden="true"
        />
      )}

      {/* Sidebar */}
      <aside
        className={clsx(
          'fixed md:static inset-y-0 left-0 z-30 w-64 flex flex-col bg-white dark:bg-slate-900 border-r border-slate-200/80 dark:border-slate-800 no-print',
          'transition-transform duration-200 ease-in-out',
          open ? 'translate-x-0' : '-translate-x-full md:translate-x-0'
        )}
      >
        {/* Logo */}
        <div className="flex items-center justify-between px-5 py-5 border-b border-slate-100 dark:border-slate-800">
          <NavLink to="/app" className="flex items-center gap-2.5 group">
            <div className="w-8 h-8 bg-slate-900 dark:bg-blue-600 rounded-lg flex items-center justify-center shadow-sm">
              <ScanSearch className="text-white" size={18} />
            </div>
            <span className="text-lg font-bold text-slate-800 dark:text-slate-100 tracking-tight">
              Truth<span className="text-slate-500 dark:text-blue-400">Lens</span>
            </span>
          </NavLink>
          <button
            className="md:hidden p-1 rounded text-slate-400 hover:text-slate-600"
            onClick={onClose}
            aria-label="Close sidebar"
          >
            <X size={18} />
          </button>
        </div>

        {/* Navigation */}
        <nav className="flex-1 px-3 py-5 space-y-1 overflow-y-auto">
          {navItems.map(({ label, to, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/app'}
              className={({ isActive }) =>
                clsx(
                  'sidebar-link',
                  isActive
                    ? 'bg-slate-100 dark:bg-slate-800 text-slate-900 dark:text-white font-semibold'
                    : 'text-slate-600 dark:text-slate-400 hover:bg-slate-50 dark:hover:bg-slate-800/60 hover:text-slate-800 dark:hover:text-slate-200'
                )
              }
              onClick={onClose}
            >
              <Icon size={17} className="shrink-0" />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        {/* Footer */}
        <div className="px-5 py-4 border-t border-slate-100 dark:border-slate-800">
          <p className="text-xs font-medium text-slate-500 dark:text-slate-400">TruthLens v1.0.0</p>
          <p className="text-xs text-slate-400 dark:text-slate-500 mt-0.5">AI-assisted verification</p>
        </div>
      </aside>
    </>
  );
}
