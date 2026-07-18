import { BrowserRouter as Router, Routes, Route, useNavigate } from 'react-router-dom';
import { useState, useEffect } from 'react';
import Dashboard from './pages/Dashboard';
import Leads from './pages/Leads';
import LeadDetail from './pages/LeadDetail';
import Calls from './pages/Calls';
import CallDetail from './pages/CallDetail';
import PartsSearch from './pages/PartsSearch';
import Settings from './pages/Settings';
import Login from './pages/Login';
import AdminDashboard from './pages/AdminDashboard';
import CraigslistPost from './pages/CraigslistPost';
import BuySellLanding from './pages/BuySellLanding';
import Chatbot from './pages/Chatbot';
import UnderConstruction from './pages/UnderConstruction';
import SessionExpiredModal from './components/SessionExpiredModal';

function AppRoutes() {
  const [sessionExpired, setSessionExpired] = useState(false);
  const navigate = useNavigate();

  useEffect(() => {
    const handleSessionExpired = () => setSessionExpired(true);
    window.addEventListener('session-expired', handleSessionExpired);
    return () => window.removeEventListener('session-expired', handleSessionExpired);
  }, []);

  const handleGoHome = () => {
    setSessionExpired(false);
    navigate('/');
  };

  return (
    <>
      {sessionExpired && <SessionExpiredModal onGoHome={handleGoHome} />}
      <Routes>
        <Route path="/" element={<BuySellLanding />} />
        <Route path="/login" element={<Login />} />
        <Route path="/admin_login" element={<Login />} />
        <Route path="/buysell" element={<BuySellLanding />} />
        <Route path="/under-construction" element={<UnderConstruction />} />

        {/* Dashboard Routes */}
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/leads" element={<Leads />} />
        <Route path="/leads/:id" element={<LeadDetail />} />
        <Route path="/leads/:id/craigslist_post" element={<CraigslistPost />} />
        <Route path="/calls" element={<Calls />} />
        <Route path="/calls/:id" element={<CallDetail />} />
        <Route path="/parts_search" element={<PartsSearch />} />
        <Route path="/chatbot" element={<Chatbot />} />
        <Route path="/settings" element={<Settings />} />

        {/* Admin Routes */}
        <Route path="/admin_dashboard" element={<AdminDashboard />} />
      </Routes>
    </>
  );
}

function App() {
  return (
    <Router>
      <AppRoutes />
    </Router>
  );
}

export default App;
