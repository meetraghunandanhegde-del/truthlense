import { useEffect, useRef, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import {
  CheckCircle2,
  Circle,
  XCircle,
  AlertTriangle,
  X,
} from 'lucide-react';
import { clsx } from 'clsx';
import { getAnalysisStatus } from '../api';
import type { AnalysisStatus } from '../types';
import Spinner from '../components/ui/Spinner';
import Progress from '../components/ui/Progress';
import Button from '../components/ui/Button';

const STEP_NAMES = [
  'Fetching article',
  'Extracting content',
  'Identifying claims',
  'Retrieving evidence',
  'Verifying claims',
  'Analyzing language',
  'Generating report',
];

export default function AnalysisProgressPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [status, setStatus] = useState<AnalysisStatus | null>(null);
  const [error, setError] = useState<string | null>(null);
  const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(() => {
    if (!id) return;
    const analysisId = parseInt(id);

    const poll = async () => {
      try {
        const s = await getAnalysisStatus(analysisId);
        setStatus(s);
        if (s.status === 'completed') {
          if (intervalRef.current) clearInterval(intervalRef.current);
          navigate(`/app/analysis/${analysisId}`);
        } else if (s.status === 'failed') {
          if (intervalRef.current) clearInterval(intervalRef.current);
          setError(s.error_message ?? 'Analysis failed. Please try again.');
        }
      } catch {
        setError('Could not reach the server. Please check your connection.');
        if (intervalRef.current) clearInterval(intervalRef.current);
      }
    };

    poll();
    intervalRef.current = setInterval(poll, 1500);
    return () => { if (intervalRef.current) clearInterval(intervalRef.current); };
  }, [id, navigate]);

  function handleCancel() {
    if (intervalRef.current) clearInterval(intervalRef.current);
    navigate('/app/new');
  }

  const currentStep = status?.current_step ?? status?.progress_step ?? 0;
  const totalSteps = status?.total_steps ?? STEP_NAMES.length;
  const progressPct = status?.progress_percent ?? Math.round((currentStep / totalSteps) * 100);
  const currentMessage = status?.current_step_name ?? status?.progress_message;

  return (
    <div className="max-w-lg mx-auto py-8">
      <div className="text-center mb-8">
        <h2 className="text-2xl font-bold text-slate-900 dark:text-slate-100 mb-1">Analyzing Article</h2>
        <p className="text-slate-500 dark:text-slate-400 text-sm">Please wait while TruthLens processes the content.</p>
      </div>

      {error ? (
        <div className="bg-white dark:bg-slate-900 rounded-lg border border-red-200 dark:border-red-800/70 shadow-sm p-6 text-center space-y-4">
          <XCircle className="text-red-500 mx-auto" size={40} />
          <div>
            <h3 className="text-base font-semibold text-slate-800 dark:text-slate-100">Analysis Failed</h3>
            <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">{error}</p>
          </div>
          <Button variant="primary" onClick={() => navigate('/app/new')}>
            Try Again
          </Button>
        </div>
      ) : (
        <div className="bg-white dark:bg-slate-900 rounded-lg border border-slate-200 dark:border-slate-800 shadow-sm p-6 space-y-6">
          {/* Progress bar */}
          <Progress value={progressPct} label="Overall progress" />

          {/* Step list */}
          <div className="space-y-3">
            {STEP_NAMES.map((name, idx) => {
              const stepNum = idx + 1;
              const isDone = stepNum < currentStep;
              const isActive = stepNum === currentStep && (status?.status === 'running' || status?.status === 'queued' || !status?.status?.match(/completed|failed/));
              const isFailed = status?.status === 'failed' && stepNum === currentStep;
              const isPending = stepNum > currentStep;

              return (
                <div
                  key={name}
                  className={clsx(
                    'flex items-center gap-3 py-2 px-3 rounded-lg transition-colors',
                    isActive && 'bg-primary-50 dark:bg-blue-950/50',
                    isDone && 'opacity-80'
                  )}
                >
                  {isDone ? (
                    <CheckCircle2 size={18} className="text-green-500 shrink-0" />
                  ) : isActive ? (
                    <Spinner size="sm" className="shrink-0" />
                  ) : isFailed ? (
                    <XCircle size={18} className="text-red-500 shrink-0" />
                  ) : (
                    <Circle size={18} className="text-slate-300 dark:text-slate-600 shrink-0" />
                  )}

                  <span
                    className={clsx(
                      'text-sm',
                      isDone && 'text-slate-500 dark:text-slate-400 line-through',
                      isActive && 'text-primary-700 dark:text-blue-300 font-semibold',
                      isFailed && 'text-red-600 dark:text-red-400',
                      isPending && 'text-slate-400 dark:text-slate-500'
                    )}
                  >
                    {name}
                  </span>

                  <span className="text-xs text-slate-400 dark:text-slate-500 ml-auto">
                    {stepNum}/{totalSteps}
                  </span>
                </div>
              );
            })}
          </div>

          {/* Current step message */}
          {currentMessage && (
            <div className="flex items-center gap-2 bg-slate-50 dark:bg-slate-800/70 rounded-lg px-4 py-2.5 border border-slate-200 dark:border-slate-700">
              <AlertTriangle size={14} className="text-slate-400 dark:text-slate-500 shrink-0" />
              <p className="text-xs text-slate-600 dark:text-slate-300">{currentMessage}</p>
            </div>
          )}

          {/* Cancel */}
          <div className="text-center">
            <button
              onClick={handleCancel}
              className="inline-flex items-center gap-1.5 text-xs text-slate-400 dark:text-slate-500 hover:text-slate-600 dark:hover:text-slate-300 transition-colors"
            >
              <X size={12} />
              Cancel and go back
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
