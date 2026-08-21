import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import api from '../api/api';
import { useAuth } from '../context/AuthContext';

export default function Dashboard() {
  const [expedientes, setExpedientes] = useState([]);
  const [loading, setLoading] = useState(true);
  const { user } = useAuth();

  useEffect(() => {
    fetchExpedientes();
  }, []);

  const fetchExpedientes = async () => {
    try {
      const response = await api.get('/expedientes/');
      setExpedientes(response.data);
    } catch (error) {
      console.error('Error fetching expedientes:', error);
    } finally {
      setLoading(false);
    }
  };

  const formatDate = (dateStr) => {
    return new Date(dateStr).toLocaleDateString('es-EC', {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
    });
  };

  const statusColors = {
    abierto: '#38a169',
    'en proceso': '#d69e2e',
    sentenciado: '#2563eb',
    archivado: '#718096',
  };

  if (loading) {
    return <div className="loading">Cargando expedientes...</div>;
  }

  return (
    <div className="dashboard">
      <div className="dashboard-header">
        <h1>Expedientes</h1>
        {user && (user.role === 'judge' || user.role === 'secretary' || user.role === 'admin') && (
          <Link to="/expedientes/new" className="btn-primary">
            + Nuevo Expediente
          </Link>
        )}
      </div>
      {expedientes.length === 0 ? (
        <div className="empty-state">
          <p>No hay expedientes registrados</p>
          <p style={{ fontSize: '0.85rem', marginTop: '0.5rem' }}>
            Cree un expediente para comenzar a gestionar audiencias judiciales
          </p>
        </div>
      ) : (
        <div className="meetings-grid">
          {expedientes.map((exp) => (
            <Link to={`/expedientes/${exp.id}`} key={exp.id} className="meeting-card">
              <div className="expediente-card-header">
                <h3>{exp.title}</h3>
                <span
                  className="status-badge"
                  style={{ background: statusColors[exp.status] || '#718096' }}
                >
                  {exp.status}
                </span>
              </div>
              <div className="meeting-meta">
                <span className="case-number">{exp.case_number}</span>
                <span className="date">{formatDate(exp.created_at)}</span>
              </div>
              <div className="meeting-info">
                {exp.plaintiff && exp.defendant ? (
                  <span>{exp.plaintiff} vs. {exp.defendant}</span>
                ) : exp.plaintiff ? (
                  <span>Demandante: {exp.plaintiff}</span>
                ) : null}
                <span>{exp.court_name || 'Unidad judicial no especificada'}</span>
                <span>{exp.judge_name || 'Juez no asignado'}</span>
                <span className="meetings-count">{exp.meetings_count} audiencia{exp.meetings_count !== 1 ? 's' : ''}</span>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
