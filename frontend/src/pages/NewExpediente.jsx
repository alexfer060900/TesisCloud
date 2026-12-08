import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import api from '../api/api';

const MATERIAS = {
  'Materia Civil': [
    'Procedimiento Ordinario',
    'Procedimiento Sumario',
    'Procedimiento Ejecutivo',
    'Procedimiento Monitorio',
    'Procedimiento Voluntario',
  ],
  'Materia de Familia, Niñez y Adolescencia': [
    'Juicios de Alimentos',
    'Divorcio Contencioso',
    'Divorcio por Mutuo Consentimiento',
    'Tenencia, Visitas y Patria Potestad',
    'Autorizaciones de venta de bienes',
  ],
  'Materia Laboral': [
    'Procedimiento Sumario Laboral',
  ],
  'Materia Contenciosa Administrativa y Tributaria': [
    'Procedimiento Ordinario Contencioso',
    'Procedimiento Sumario Contencioso',
  ],
  'Materia Constitucional': [
    'Acción de Protección',
    'Habeas Corpus',
    'Habeas Data',
    'Acción de Acceso a la Información Pública',
    'Acción Extraordinaria de Protección',
  ],
  'Materia Penal': [
    'Procedimiento Ordinario',
    'Procedimiento Directo',
    'Procedimiento Abreviado',
    'Ejercicio Privado de la Acción (Querella)',
    'Procedimiento Expedito',
  ],
};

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
    judge_id: '',
    materia: '',
    procedimiento: '',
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
    setFormData((prev) => {
      const updated = { ...prev, [name]: value };
      if (name === 'materia') {
        updated.procedimiento = '';
      }
      return updated;
    });
    setFieldErrors((prev) => ({ ...prev, [name]: undefined }));
  };

  const handleJudgeChange = (e) => {
    const judgeId = e.target.value;
    setFormData((prev) => ({
      ...prev,
      judge_id: judgeId,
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
    if (!formData.plaintiff.trim()) {
      errs.plaintiff = 'El campo Actor / Victima es obligatorio';
    }
    if (!formData.defendant.trim()) {
      errs.defendant = 'El campo Demandado / Procesado es obligatorio';
    }
    if (!formData.court_name.trim()) {
      errs.court_name = 'La Unidad Judicial es obligatoria';
    }
    if (!formData.materia) {
      errs.materia = 'La materia es obligatoria';
    }
    if (!formData.procedimiento) {
      errs.procedimiento = 'El procedimiento es obligatorio';
    }
    if (!formData.judge_id) {
      errs.judge_id = 'Debe asignar un juez responsable';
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
        plaintiff: formData.plaintiff.trim(),
        defendant: formData.defendant.trim(),
        court_name: formData.court_name.trim(),
      };
      const response = await api.post('/expedientes/', payload);
      navigate(`/expedientes/${response.data.id}`);
    } catch (err) {
      setError(err.response?.data?.detail || 'Error al crear expediente');
    } finally {
      setLoading(false);
    }
  };

  const procedimientosDisponibles = formData.materia ? MATERIAS[formData.materia] || [] : [];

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
          <label htmlFor="materia">Materia *</label>
          <select
            id="materia"
            name="materia"
            value={formData.materia}
            onChange={handleChange}
            className={fieldErrors.materia ? 'form-input-error' : ''}
          >
            <option value="">Seleccionar materia...</option>
            {Object.keys(MATERIAS).map((m) => (
              <option key={m} value={m}>{m}</option>
            ))}
          </select>
          {fieldErrors.materia && (
            <div className="field-error">{fieldErrors.materia}</div>
          )}
        </div>
        {formData.materia && (
          <div className="form-group">
            <label htmlFor="procedimiento">Procedimiento *</label>
            <select
              id="procedimiento"
              name="procedimiento"
              value={formData.procedimiento}
              onChange={handleChange}
              className={fieldErrors.procedimiento ? 'form-input-error' : ''}
            >
              <option value="">Seleccionar procedimiento...</option>
              {procedimientosDisponibles.map((p) => (
                <option key={p} value={p}>{p}</option>
              ))}
            </select>
            {fieldErrors.procedimiento && (
              <div className="field-error">{fieldErrors.procedimiento}</div>
            )}
          </div>
        )}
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
          <label htmlFor="plaintiff">Actor / Victima *</label>
          <input
            type="text"
            id="plaintiff"
            name="plaintiff"
            value={formData.plaintiff}
            onChange={handleChange}
            placeholder="Ej: Maria Lopez"
            className={fieldErrors.plaintiff ? 'form-input-error' : ''}
          />
          {fieldErrors.plaintiff && (
            <div className="field-error">{fieldErrors.plaintiff}</div>
          )}
        </div>
        <div className="form-group">
          <label htmlFor="defendant">Demandado / Procesado *</label>
          <input
            type="text"
            id="defendant"
            name="defendant"
            value={formData.defendant}
            onChange={handleChange}
            placeholder="Ej: Juan Perez"
            className={fieldErrors.defendant ? 'form-input-error' : ''}
          />
          {fieldErrors.defendant && (
            <div className="field-error">{fieldErrors.defendant}</div>
          )}
        </div>
        <div className="form-group">
          <label htmlFor="court_name">Unidad Judicial *</label>
          <input
            type="text"
            id="court_name"
            name="court_name"
            value={formData.court_name}
            onChange={handleChange}
            placeholder="Ej: Juzgado de Lo Civil"
            className={fieldErrors.court_name ? 'form-input-error' : ''}
          />
          {fieldErrors.court_name && (
            <div className="field-error">{fieldErrors.court_name}</div>
          )}
        </div>
        <div className="form-group">
          <label htmlFor="judge_id">Juez Responsable *</label>
          <select
            id="judge_id"
            name="judge_id"
            value={formData.judge_id}
            onChange={handleJudgeChange}
            className={fieldErrors.judge_id ? 'form-input-error' : ''}
          >
            <option value="">Seleccionar juez...</option>
            {judges.map((j) => (
              <option key={j.id} value={j.id}>
                {j.full_name} ({j.username})
              </option>
            ))}
          </select>
          {fieldErrors.judge_id && (
            <div className="field-error">{fieldErrors.judge_id}</div>
          )}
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
