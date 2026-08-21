import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import api from '../api/api';

export default function NewExpediente() {
  const navigate = useNavigate();
  const [formData, setFormData] = useState({
    case_number: '',
    title: '',
    description: '',
    plaintiff: '',
    defendant: '',
    court_name: '',
    judge_name: '',
    status: 'abierto',
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData((prev) => ({ ...prev, [name]: value }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const response = await api.post('/expedientes/', formData);
      navigate(`/expedientes/${response.data.id}`);
    } catch (err) {
      setError(err.response?.data?.detail || 'Error al crear expediente');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="form-container">
      <h1>Nuevo Expediente</h1>
      {error && <div className="error-message">{error}</div>}
      <form onSubmit={handleSubmit}>
        <div className="form-group">
          <label htmlFor="case_number">Numero de Expediente *</label>
          <input
            type="text"
            id="case_number"
            name="case_number"
            value={formData.case_number}
            onChange={handleChange}
            placeholder="Ej: 2026-001-OD"
            required
          />
        </div>
        <div className="form-group">
          <label htmlFor="title">Titulo del Caso *</label>
          <input
            type="text"
            id="title"
            name="title"
            value={formData.title}
            onChange={handleChange}
            placeholder="Ej: Prescripcion adquisitiva de dominio"
            required
          />
        </div>
        <div className="form-group">
          <label htmlFor="plaintiff">Demandante</label>
          <input
            type="text"
            id="plaintiff"
            name="plaintiff"
            value={formData.plaintiff}
            onChange={handleChange}
            placeholder="Ej: Maria Lopez"
          />
        </div>
        <div className="form-group">
          <label htmlFor="defendant">Demandado</label>
          <input
            type="text"
            id="defendant"
            name="defendant"
            value={formData.defendant}
            onChange={handleChange}
            placeholder="Ej: Juan Perez"
          />
        </div>
        <div className="form-group">
          <label htmlFor="court_name">Unidad Judicial</label>
          <input
            type="text"
            id="court_name"
            name="court_name"
            value={formData.court_name}
            onChange={handleChange}
            placeholder="Ej: Juzgado de Lo Civil"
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
            placeholder="Ej: Dr. Carlos Martinez"
          />
        </div>
        <div className="form-group">
          <label htmlFor="status">Estado</label>
          <select
            id="status"
            name="status"
            value={formData.status}
            onChange={handleChange}
          >
            <option value="abierto">Abierto</option>
            <option value="en proceso">En Proceso</option>
            <option value="sentenciado">Sentenciado</option>
            <option value="archivado">Archivado</option>
          </select>
        </div>
        <div className="form-group">
          <label htmlFor="description">Descripcion</label>
          <textarea
            id="description"
            name="description"
            value={formData.description}
            onChange={handleChange}
            placeholder="Descripcion breve del caso"
            rows={3}
          />
        </div>
        <div className="form-actions">
          <button type="button" className="btn-secondary" onClick={() => navigate(-1)}>
            Cancelar
          </button>
          <button type="submit" className="btn-primary" disabled={loading}>
            {loading ? 'Creando...' : 'Crear Expediente'}
          </button>
        </div>
      </form>
    </div>
  );
}
