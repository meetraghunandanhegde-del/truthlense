import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import LandingPage from './pages/LandingPage';
import AppShell from './components/layout/AppShell';
import NewAnalysisPage from './pages/NewAnalysisPage';
import AnalysisProgressPage from './pages/AnalysisProgressPage';
import ResultsPage from './pages/ResultsPage';
import { HistoryPage } from './pages/HistoryPage';
import { HowItWorksPage } from './pages/HowItWorksPage';
import SearchPage from './pages/SearchPage';
import ForwardCheckPage from './pages/ForwardCheckPage';
import { SettingsPage } from './pages/SettingsPage';
import { OverviewPage } from './pages/OverviewPage';

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route path="/app" element={<AppShell />}>
          <Route index element={<OverviewPage />} />
          <Route path="new" element={<NewAnalysisPage />} />
          <Route path="search" element={<SearchPage />} />
          <Route path="forward-check" element={<ForwardCheckPage />} />
          <Route path="analysis/:id/progress" element={<AnalysisProgressPage />} />
          <Route path="analysis/:id" element={<ResultsPage />} />
          <Route path="results/:id" element={<ResultsPage />} />
          <Route path="history" element={<HistoryPage />} />
          <Route path="how-it-works" element={<HowItWorksPage />} />
          <Route path="settings" element={<SettingsPage />} />
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
