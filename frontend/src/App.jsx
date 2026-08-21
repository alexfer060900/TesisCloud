import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import Navbar from './components/Navbar';
import Login from './pages/Login';
import Dashboard from './pages/Dashboard';
import NewExpediente from './pages/NewExpediente';
import ExpedienteDetail from './pages/ExpedienteDetail';
import NewMeeting from './pages/NewMeeting';
import MeetingDetail from './pages/MeetingDetail';
import UsersPage from './pages/UsersPage';
import AuditPage from './pages/AuditPage';

function PrivateRoute({ children }) {
  const { user, loading } = useAuth();
  if (loading) return <div className="loading">Cargando...</div>;
  return user ? children : <Navigate to="/login" />;
}

function PublicRoute({ children }) {
  const { user, loading } = useAuth();
  if (loading) return <div className="loading">Cargando...</div>;
  return user ? <Navigate to="/dashboard" /> : children;
}

function RoleRoute({ roles, children }) {
  const { user, loading } = useAuth();
  if (loading) return <div className="loading">Cargando...</div>;
  if (!user) return <Navigate to="/login" />;
  if (!roles.includes(user.role)) return <Navigate to="/dashboard" />;
  return children;
}

function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<PublicRoute><Login /></PublicRoute>} />
      <Route path="/dashboard" element={<PrivateRoute><Dashboard /></PrivateRoute>} />
      <Route path="/expedientes/new" element={<RoleRoute roles={['admin', 'judge', 'secretary']}><NewExpediente /></RoleRoute>} />
      <Route path="/expedientes/:id" element={<PrivateRoute><ExpedienteDetail /></PrivateRoute>} />
      <Route path="/expedientes/:expedienteId/meetings/new" element={<RoleRoute roles={['admin', 'judge', 'secretary']}><NewMeeting /></RoleRoute>} />
      <Route path="/meetings/:id" element={<PrivateRoute><MeetingDetail /></PrivateRoute>} />
      <Route path="/usuarios" element={<RoleRoute roles={['admin']}><UsersPage /></RoleRoute>} />
      <Route path="/auditoria" element={<RoleRoute roles={['admin']}><AuditPage /></RoleRoute>} />
      <Route path="*" element={<Navigate to="/dashboard" />} />
    </Routes>
  );
}

function App() {
  return (
    <AuthProvider>
      <Router>
        <Navbar />
        <main className="main-content">
          <AppRoutes />
        </main>
      </Router>
    </AuthProvider>
  );
}

export default App;
