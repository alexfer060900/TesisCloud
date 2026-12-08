import { useState, useEffect } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import api from '../api/api';
import { useAuth } from '../context/AuthContext';

export default function ExpedienteDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();
  const canManage = user && ['admin', 'judge', 'secretary'].includes(user.role);
  const [expediente, setExpediente] = useState(null);
  const [loading, setLoading] = useState(true);
  const [updating, setUpdating] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  useEffect(() => {
    fetchExpediente();
  }, [id]);

  const fetchExpediente = async () => {
    try {
      const response = await api.get(`/expedientes/${id}`);
      setExpediente(response.data);
    } catch (err) {
      console.error('Error fetching expediente:', err);
      if (err.response?.status === 404) {
        setError('Expediente no encontrado');
      }
    } finally {
      setLoading(false);
    }
  };

  const handleStatusChange = async (newStatus) => {
    setUpdating(true);
    setError('');
    setSuccess('');
    try {
      await api.put(`/expedientes/${id}`, { status: newStatus });
      setExpediente((prev) => ({ ...prev, status: newStatus }));
      setSuccess('Estado actualizado correctamente');
    } catch (err) {
      setError(err.response?.data?.detail || 'Error al actualizar estado');
    } finally {
      setUpdating(false);
    }
  };

  const handleDelete = async () => {
    if (!window.confirm('Eliminar este expediente y todas sus audiencias?')) return;
    try {
      await api.delete(`/expedientes/${id}`);
      navigate('/dashboard');
    } catch (err) {
      setError(err.response?.data?.detail || 'Error al eliminar expediente');
    }
  };

  const formatDate = (dateStr) => {
    return new Date(dateStr).toLocaleDateString('es-EC', {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  };

  const statusColors = {
    abierto: '#38a169',
    'en proceso': '#d69e2e',
    sentenciado: '#2563eb',
    archivado: '#718096',
  };

  if (loading) {
    return <div className="loading">Cargando expediente...</div>;
  }

  if (!expediente) {
    return <div className="error">Expediente no encontrado</div>;
  }

  return (
    <div className="meeting-detail">
      <button className="btn-back" onClick={() => navigate('/dashboard')}>
        &larr; Volver
      </button>

      <div className="meeting-header">
        <div className="expediente-title-row">
          <h1>{expediente.title}</h1>
          <span
            className="status-badge"
            style={{ background: statusColors[expediente.status] || '#718096' }}
          >
            {expediente.status}
          </span>
        </div>
        <div className="meeting-meta">
          <span className="case-number">{expediente.case_number}</span>
          <span>Creado: {formatDate(expediente.created_at)}</span>
        </div>
      </div>

      <div className="meeting-info-grid">
        <div className="info-item">
          <label>Actor / Victima</label>
          <span>{expediente.plaintiff || 'No especificado'}</span>
        </div>
        <div className="info-item">
          <label>Demandado / Procesado</label>
          <span>{expediente.defendant || 'No especificado'}</span>
        </div>
        <div className="info-item">
          <label>Materia</label>
          <span>{expediente.materia || 'No especificada'}</span>
        </div>
        <div className="info-item">
          <label>Procedimiento</label>
          <span>{expediente.procedimiento || 'No especificado'}</span>
        </div>
        <div className="info-item">
          <label>Unidad Judicial</label>
          <span>{expediente.court_name || 'No especificada'}</span>
        </div>
        <div className="info-item">
          <label>Juez</label>
          <span>
            {expediente.judge_name || 'No asignado'}
            {expediente.judge_username && (
              <em className="judge-account"> (cuenta: {expediente.judge_username})</em>
            )}
          </span>
        </div>
      </div>

      {expediente.description && (
        <div className="workflow-section">
          <h2>Descripcion del Caso</h2>
          <p>{expediente.description}</p>
        </div>
      )}

      {error && <div className="error-message">{error}</div>}
      {success && <div className="success-message">{success}</div>}

      <div className="workflow-section">
        <h2>Acciones</h2>
        <div className="expediente-actions">
          {canManage && (
            <div className="status-change-row">
              <label>Cambiar estado:</label>
              <select
                value={expediente.status}
                onChange={(e) => handleStatusChange(e.target.value)}
                disabled={updating}
              >
                <option value="abierto">Abierto</option>
                <option value="en proceso">En Proceso</option>
                <option value="sentenciado">Sentenciado</option>
                <option value="archivado">Archivado</option>
              </select>
            </div>
          )}
          {user && (user.role === 'admin' || user.role === 'judge' || user.role === 'secretary') && (
            <Link to={`/expedientes/${id}/meetings/new`} className="btn-primary">
              + Nueva Audiencia
            </Link>
          )}
          {user && user.role === 'admin' && (
            <button className="btn-danger" onClick={handleDelete}>
              Eliminar Expediente
            </button>
          )}
        </div>
      </div>

      <div className="workflow-section">
        <h2>Audiencias ({expediente.meetings?.length || 0})</h2>
        {!expediente.meetings || expediente.meetings.length === 0 ? (
          <div className="empty-state" style={{ padding: '1.5rem' }}>
            <p>No hay audiencias en este expediente</p>
            <p style={{ fontSize: '0.85rem', marginTop: '0.5rem' }}>
              Cree una audiencia para comenzar a transcribir audio
            </p>
          </div>
        ) : (
          <div className="meetings-list">
            {expediente.meetings
              .sort((a, b) => new Date(a.meeting_date) - new Date(b.meeting_date))
              .map((meeting) => (
                <Link
                  to={`/meetings/${meeting.id}`}
                  key={meeting.id}
                  className="meeting-list-item"
                >
                  <div className="meeting-list-header">
                    <h3>{meeting.title}</h3>
                    <span className="date">{formatDate(meeting.meeting_date)}</span>
                  </div>
                  <div className="meeting-list-info">
                    <span>{meeting.court_name || expediente.court_name || 'Sin unidad judicial'}</span>
                    <span>{meeting.judge_name || expediente.judge_name || 'Sin juez asignado'}</span>
                  </div>
                </Link>
              ))}
          </div>
        )}
      </div>
    </div>
  );
}
