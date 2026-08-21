import { useState, useEffect } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import api from '../api/api';

export default function NewMeeting() {
  const navigate = useNavigate();
  const { expedienteId } = useParams();
  const [expediente, setExpediente] = useState(null);
  const [formData, setFormData] = useState({
    title: '',
    description: '',
    meeting_date: '',
    case_number: '',
    court_name: '',
    judge_name: '',
  });
  const [loading, setLoading] = useState(false);
  const [loadingExpediente, setLoadingExpediente] = useState(!!expedienteId);
  const [error, setError] = useState('');

  useEffect(() => {
    if (expedienteId) {
      fetchExpediente();
    }
  }, [expedienteId]);

  const fetchExpediente = async () => {
    try {
      const response = await api.get(`/expedientes/${expedienteId}`);
      setExpediente(response.data);
      setFormData((prev) => ({
        ...prev,
        case_number: response.data.case_number || '',
        court_name: response.data.court_name || '',
        judge_name: response.data.judge_name || '',
      }));
    } catch (err) {
      console.error('Error fetching expediente:', err);
    } finally {
      setLoadingExpediente(false);
    }
  };

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData((prev) => ({ ...prev, [name]: value }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      let response;
      if (expedienteId) {
        response = await api.post(`/expedientes/${expedienteId}/meetings`, formData);
      } else {
        response = await api.post('/meetings/', formData);
      }
      navigate(`/meetings/${response.data.id}`);
    } catch (err) {
      setError(err.response?.data?.detail || 'Error al crear audiencia');
    } finally {
      setLoading(false);
    }
  };

  if (loadingExpediente) {
    return <div className="loading">Cargando expediente...</div>;
  }

  return (
    <div className="form-container">
      <h1>Nueva Audiencia</h1>
      {expediente && (
        <div className="expediente-context">
          <p>
            Expediente: <strong>{expediente.case_number}</strong> - {expediente.title}
          </p>
        </div>
      )}
      {error && <div className="error-message">{error}</div>}
      <form onSubmit={handleSubmit}>
        <div className="form-group">
          <label htmlFor="title">Titulo *</label>
          <input
            type="text"
            id="title"
            name="title"
            value={formData.title}
            onChange={handleChange}
            placeholder="Ej: Audiencia de Juicio Oral"
            required
          />
        </div>
        {!expedienteId && (
          <div className="form-group">
            <label htmlFor="case_number">Numero de Caso</label>
            <input
              type="text"
              id="case_number"
              name="case_number"
              value={formData.case_number}
              onChange={handleChange}
              placeholder="Ej: 2026-001-OD"
            />
          </div>
        )}
        <div className="form-group">
          <label htmlFor="court_name">Unidad Judicial</label>
          <input
            type="text"
            id="court_name"
            name="court_name"
            value={formData.court_name}
            onChange={handleChange}
            placeholder="Ej: Juzgado de Lo Penal"
          />
        </div>
        <div className="form-group">
          <label htmlFor="judge_name">Juez</label>
          <input
            type="text"
            id="judge_name"
            name="judge_name"
            value={formData.judge_name}
            onChange={handleChange}
            placeholder="Ej: Dr. Juan Perez"
          />
        </div>
        <div className="form-group">
          <label htmlFor="meeting_date">Fecha y Hora *</label>
          <input
            type="datetime-local"
            id="meeting_date"
            name="meeting_date"
            value={formData.meeting_date}
            onChange={handleChange}
            required
          />
        </div>
        <div className="form-group">
          <label htmlFor="description">Descripcion</label>
          <textarea
            id="description"
            name="description"
            value={formData.description}
            onChange={handleChange}
            placeholder="Descripcion de la audiencia"
            rows={3}
          />
        </div>
        <div className="form-actions">
          <button type="button" className="btn-secondary" onClick={() => navigate(-1)}>
            Cancelar
          </button>
          <button type="submit" className="btn-primary" disabled={loading}>
            {loading ? 'Creando...' : 'Crear Audiencia'}
          </button>
        </div>
      </form>
    </div>
  );
}
