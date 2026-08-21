import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import api from '../api/api';

export default function NewExpediente() {
  const navigate = useNavigate();
  const [judges, setJudges] = useState([]);
  const [formData, setFormData] = useState({
    case_number: '',
    title: '',
    description: '',
    plaintiff: '',
    defendant: '',
    court_name: '',
    judge_name: '',
    judge_id: '',
    status: 'abierto',
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [fieldErrors, setFieldErrors] = useState({});

  useEffect(() => {
    const fetchJudges = async () => {
      try {
        const response = await api.get('/auth/judges');
        setJudges(response.data);
      } catch (err) {
        console.error('Error fetching judges:', err);
      }
    };
    fetchJudges();
  }, []);

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData((prev) => ({ ...prev, [name]: value }));
    setFieldErrors((prev) => ({ ...prev, [name]: undefined }));
  };

  const handleJudgeChange = (e) => {
    const judgeId = e.target.value;
    const selected = judges.find((j) => j.id === judgeId);
    setFormData((prev) => ({
      ...prev,
      judge_id: judgeId,
      judge_name: selected ? selected.full_name : '',
    }));
  };

  const validate = () => {
    const errs = {};
    if (!formData.case_number.trim()) {
      errs.case_number = 'El numero de expediente es obligatorio';
    } else if (formData.case_number.trim().length < 4) {
      errs.case_number = 'Debe tener al menos 4 caracteres';
    }
    if (!formData.title.trim()) {
      errs.title = 'El titulo del caso es obligatorio';
    } else if (formData.title.trim().length < 5) {
      errs.title = 'El titulo debe tener al menos 5 caracteres';
    }
    return errs;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    const errs = validate();
    if (Object.keys(errs).length > 0) {
      setFieldErrors(errs);
      return;
    }
    setFieldErrors({});
    setLoading(true);
    try {
      const payload = {
        ...formData,
        case_number: formData.case_number.trim(),
        title: formData.title.trim(),
        description: formData.description.trim(),
      };
      const response = await api.post('/expedientes/', payload);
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
            maxLength={100}
            className={fieldErrors.case_number ? 'form-input-error' : ''}
          />
          {fieldErrors.case_number && (
            <div className="field-error">{fieldErrors.case_number}</div>
          )}
          <div className="form-hint">Formato sugerido: anio-numero-origen (ej: 2026-001-OD)</div>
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
            maxLength={500}
            className={fieldErrors.title ? 'form-input-error' : ''}
          />
          {fieldErrors.title && (
            <div className="field-error">{fieldErrors.title}</div>
          )}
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
          <label htmlFor="judge_id">Juez Responsable</label>
          <select
            id="judge_id"
            name="judge_id"
            value={formData.judge_id}
            onChange={handleJudgeChange}
          >
            <option value="">Sin asignar</option>
            {judges.map((j) => (
              <option key={j.id} value={j.id}>
                {j.full_name} ({j.username})
              </option>
            ))}
          </select>
          <div className="form-hint">Se autocompleta el nombre; tambien puede escribirlo manualmente abajo</div>
        </div>
        <div className="form-group">
          <label htmlFor="judge_name">Nombre del Juez (texto del expediente)</label>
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
