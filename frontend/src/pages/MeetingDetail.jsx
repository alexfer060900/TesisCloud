import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import api from '../api/api';
import { useAuth } from '../context/AuthContext';

export default function MeetingDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();
  const canManage = user && ['admin', 'judge', 'secretary'].includes(user.role);
  const canValidate = user && ['judge', 'secretary'].includes(user.role);
  const [meeting, setMeeting] = useState(null);
  const [audioFile, setAudioFile] = useState(null);
  const [transcription, setTranscription] = useState(null);
  const [acts, setActs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [transcribing, setTranscribing] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [speakerLabels, setSpeakerLabels] = useState({});
  const [savingLabels, setSavingLabels] = useState(false);
  const [transcribingTime, setTranscribingTime] = useState(0);
  const [editingActId, setEditingActId] = useState(null);
  const [editedContent, setEditedContent] = useState({});
  const [savingAct, setSavingAct] = useState(false);

  useEffect(() => {
    fetchMeetingData();
  }, [id]);

  useEffect(() => {
    if (!transcribing) {
      setTranscribingTime(0);
      return;
    }
    const interval = setInterval(() => {
      setTranscribingTime((prev) => prev + 1);
    }, 1000);
    return () => clearInterval(interval);
  }, [transcribing]);

  const fetchMeetingData = async () => {
    try {
      const meetingRes = await api.get(`/meetings/${id}`);
      setMeeting(meetingRes.data);

      const audioRes = await api.get(`/meetings/${id}/audio`);
      setAudioFile(audioRes.data);

      if (audioRes.data?.transcription) {
        setTranscription(audioRes.data.transcription);
        setSpeakerLabels(audioRes.data.transcription.speaker_labels || {});
      }
    } catch (err) {
      if (err.response?.status !== 404) {
        console.error('Error fetching meeting:', err);
      }
    }

    try {
      const actsRes = await api.get(`/acts/meeting/${id}`);
      setActs(actsRes.data);
    } catch (err) {
      console.error('Error fetching acts:', err);
    }

    setLoading(false);
  };

  const handleValidateAct = async (act) => {
    if (!window.confirm('Validar esta acta? Quedara bloqueada y no podra editarse hasta revertir la validacion.')) return;
    setError('');
    setSuccess('');
    try {
      const res = await api.put(`/acts/${act.id}/validate`);
      setActs((prev) => prev.map((a) => (a.id === act.id ? res.data : a)));
      setSuccess('Acta validada correctamente');
    } catch (err) {
      console.error('Error validating act:', err);
      setError(err.response?.data?.detail || 'Error al validar el acta');
    }
  };

  const handleRevertValidation = async (act) => {
    if (!window.confirm('Revertir la validacion de esta acta? Volvera a estado pendiente y podra editarse.')) return;
    setError('');
    setSuccess('');
    try {
      const res = await api.put(`/acts/${act.id}/revert-validation`);
      setActs((prev) => prev.map((a) => (a.id === act.id ? res.data : a)));
      setSuccess('Validacion revertida. El acta vuelve a estado pendiente');
    } catch (err) {
      console.error('Error reverting validation:', err);
      setError(err.response?.data?.detail || 'Error al revertir la validacion');
    }
  };

  const handleUpload = async (e) => {
    const file = e.target.files[0];
    if (!file) return;

    setUploading(true);
    setError('');
    setSuccess('');

    const formData = new FormData();
    formData.append('file', file);

    try {
      await api.post(`/meetings/${id}/upload-audio`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      setSuccess('Audio subido correctamente');
      fetchMeetingData();
    } catch (err) {
      setError(err.response?.data?.detail || 'Error al subir audio');
    } finally {
      setUploading(false);
    }
  };

  const handleTranscribe = async () => {
    setTranscribing(true);
    setError('');
    setSuccess('');
    try {
      await api.post(`/meetings/${id}/transcribe`);
      setSuccess('Transcripcion completada');
      fetchMeetingData();
    } catch (err) {
      setError(err.response?.data?.detail || 'Error en la transcripcion');
    } finally {
      setTranscribing(false);
    }
  };

  const handleGenerateAct = async () => {
    setGenerating(true);
    setError('');
    setSuccess('');
    try {
      await api.post('/acts/generate', { meeting_id: id });
      setSuccess('Acta judicial generada correctamente');
      fetchMeetingData();
    } catch (err) {
      setError(err.response?.data?.detail || 'Error al generar acta');
    } finally {
      setGenerating(false);
    }
  };

  const handleSaveSpeakerLabels = async () => {
    setSavingLabels(true);
    setError('');
    setSuccess('');
    try {
      await api.put(`/meetings/${id}/speaker-labels`, speakerLabels);
      setSuccess('Etiquetas de hablantes guardadas correctamente');
      fetchMeetingData();
    } catch (err) {
      setError(err.response?.data?.detail || 'Error al guardar etiquetas');
    } finally {
      setSavingLabels(false);
    }
  };

  const handleLabelChange = (speaker, label) => {
    setSpeakerLabels((prev) => ({ ...prev, [speaker]: label }));
  };

  const startEditAct = (act) => {
    setEditingActId(act.id);
    setEditedContent(JSON.parse(JSON.stringify(act.content)));
  };

  const cancelEditAct = () => {
    setEditingActId(null);
    setEditedContent({});
  };

  const updateActField = (path, value) => {
    setEditedContent((prev) => {
      const copy = JSON.parse(JSON.stringify(prev));
      const keys = path.split('.');
      let obj = copy;
      for (let i = 0; i < keys.length - 1; i++) {
        obj = obj[keys[i]];
      }
      obj[keys[keys.length - 1]] = value;
      return copy;
    });
  };

  const updateCompareciente = (index, field, value) => {
    setEditedContent((prev) => {
      const copy = JSON.parse(JSON.stringify(prev));
      copy.acta_judicial.comparecientes[index][field] = value;
      return copy;
    });
  };

  const addCompareciente = () => {
    setEditedContent((prev) => {
      const copy = JSON.parse(JSON.stringify(prev));
      if (!copy.acta_judicial.comparecientes) copy.acta_judicial.comparecientes = [];
      copy.acta_judicial.comparecientes.push({
        nombre_identificado: '',
        identificacion_simulada: '',
        calidad_procesal: '',
        representacion: '',
      });
      return copy;
    });
  };

  const removeCompareciente = (index) => {
    setEditedContent((prev) => {
      const copy = JSON.parse(JSON.stringify(prev));
      copy.acta_judicial.comparecientes.splice(index, 1);
      return copy;
    });
  };

  const updateResolucion = (index, field, value) => {
    setEditedContent((prev) => {
      const copy = JSON.parse(JSON.stringify(prev));
      copy.acta_judicial.resoluciones_o_acuerdos[index][field] = value;
      return copy;
    });
  };

  const addResolucion = () => {
    setEditedContent((prev) => {
      const copy = JSON.parse(JSON.stringify(prev));
      if (!copy.acta_judicial.resoluciones_o_acuerdos) copy.acta_judicial.resoluciones_o_acuerdos = [];
      const num = copy.acta_judicial.resoluciones_o_acuerdos.length + 1;
      copy.acta_judicial.resoluciones_o_acuerdos.push({
        codigo_resolucion: `RES-${String(num).padStart(3, '0')}`,
        descripcion: '',
      });
      return copy;
    });
  };

  const removeResolucion = (index) => {
    setEditedContent((prev) => {
      const copy = JSON.parse(JSON.stringify(prev));
      copy.acta_judicial.resoluciones_o_acuerdos.splice(index, 1);
      return copy;
    });
  };

  const handleSaveAct = async (actId) => {
    setSavingAct(true);
    setError('');
    setSuccess('');
    try {
      await api.put(`/acts/${actId}`, { content: editedContent });
      setSuccess('Acta guardada correctamente');
      setEditingActId(null);
      setEditedContent({});
      fetchMeetingData();
    } catch (err) {
      setError(err.response?.data?.detail || 'Error al guardar acta');
    } finally {
      setSavingAct(false);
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

  const formatDuration = (seconds) => {
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins}m ${secs}s`;
  };

  const formatTimestamp = (seconds) => {
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;
  };

  const speakerColors = ['#2563eb', '#dc2626', '#059669', '#d97706', '#7c3aed', '#0891b2', '#be185d', '#4b5563'];

  const getSpeakerColor = (speaker, allSpeakers) => {
    if (!speaker || !allSpeakers) return speakerColors[0];
    const idx = allSpeakers.indexOf(speaker);
    return idx >= 0 ? speakerColors[idx % speakerColors.length] : speakerColors[0];
  };

  const getDisplayName = (speaker) => {
    if (!speaker) return 'Desconocido';
    return speakerLabels[speaker] || speaker;
  };

  const getDetectedSpeakers = () => {
    if (transcription?.speakers && transcription.speakers.length > 0) {
      return transcription.speakers;
    }
    if (transcription?.segments && transcription.segments.length > 0) {
      const unique = [...new Set(transcription.segments.map((s) => s.speaker).filter(Boolean))];
      return unique.length > 0 ? unique : ['Desconocido'];
    }
    return [];
  };

  const detectedSpeakers = transcription ? getDetectedSpeakers() : [];

  if (loading) {
    return <div className="loading">Cargando detalles...</div>;
  }

  if (!meeting) {
    return <div className="error">Audiencia no encontrada</div>;
  }

  return (
    <div className="meeting-detail">
      <button className="btn-back" onClick={() => {
        if (meeting.expediente_id) {
          navigate(`/expedientes/${meeting.expediente_id}`);
        } else {
          navigate('/dashboard');
        }
      }}>
        &larr; Volver
      </button>

      <div className="meeting-header">
        <h1>{meeting.title}</h1>
        <div className="meeting-meta">
          <span>{meeting.case_number || 'Sin numero de caso'}</span>
          <span>{formatDate(meeting.meeting_date)}</span>
        </div>
      </div>

      <div className="meeting-info-grid">
        <div className="info-item">
          <label>Unidad Judicial</label>
          <span>{meeting.court_name || 'No especificado'}</span>
        </div>
        <div className="info-item">
          <label>Juez</label>
          <span>{meeting.judge_name || 'No asignado'}</span>
        </div>
      </div>

      {error && <div className="error-message">{error}</div>}
      {success && <div className="success-message">{success}</div>}

      <div className="workflow-section">
        <h2>1. Audio</h2>
        {audioFile ? (
          <div className="audio-info">
            <p><strong>Archivo:</strong> {audioFile.original_filename}</p>
            <p><strong>Tamano:</strong> {(audioFile.file_size_bytes / 1024 / 1024).toFixed(2)} MB</p>
            {audioFile.duration_seconds && (
              <p><strong>Duracion:</strong> {formatDuration(audioFile.duration_seconds)}</p>
            )}
          </div>
        ) : canManage ? (
          <div className="upload-section">
            <p>No hay audio subido. Suba un archivo de audio para comenzar.</p>
            <label className="file-input-label">
              <input
                type="file"
                accept="audio/*"
                onChange={handleUpload}
                disabled={uploading}
                style={{ display: 'none' }}
              />
              <span className="btn-primary">
                {uploading ? 'Subiendo...' : 'Seleccionar Audio'}
              </span>
            </label>
          </div>
        ) : (
          <p className="text-muted">Modo solo lectura: contacte a un juez o secretario para subir el audio.</p>
        )}
      </div>

      <div className="workflow-section">
        <h2>2. Transcripcion</h2>
        {transcription ? (
          <div className="transcription-preview">
            <div className="transcription-meta">
              <p><strong>Idioma detectado:</strong> {transcription.language_detected || 'N/A'}</p>
              <p><strong>Modelo:</strong> {transcription.whisper_model || 'N/A'}</p>
              {transcription.processing_time_seconds && (
                <p><strong>Tiempo de procesamiento:</strong> {formatDuration(parseFloat(transcription.processing_time_seconds))}</p>
              )}
            </div>
            {detectedSpeakers.length > 0 && (
              <div className="speakers-list">
                <strong>Participantes detectados ({detectedSpeakers.length}):</strong>
                <p className="text-muted" style={{fontSize: '0.8rem', marginBottom: '0.75rem'}}>
                  Asigne un rol a cada participante. Puede cambiar las etiquetas y guardar.
                </p>
                <div className="speaker-labels-grid">
                  {detectedSpeakers.map((spk) => (
                    <div key={spk} className="speaker-label-row">
                      <span
                        className="speaker-tag"
                        style={{ borderColor: getSpeakerColor(spk, detectedSpeakers), color: getSpeakerColor(spk, detectedSpeakers) }}
                      >
                        {spk}
                      </span>
                      <select
                        className="speaker-role-select"
                        value={speakerLabels[spk] || ''}
                        onChange={(e) => handleLabelChange(spk, e.target.value)}
                      >
                        <option value="">Sin asignar</option>
                        <option value="Juez">Juez</option>
                        <option value="Secretario">Secretario/a</option>
                        <option value="Fiscal">Fiscal</option>
                        <option value="Defensa">Defensa</option>
                        <option value="Testigo">Testigo</option>
                        <option value="Demandante">Demandante</option>
                        <option value="Demandado">Demandado</option>
                        <option value="Perito">Perito</option>
                        <option value="Otro">Otro</option>
                      </select>
                      {speakerLabels[spk] && (
                        <span className="speaker-assigned-label">{speakerLabels[spk]}</span>
                      )}
                    </div>
                  ))}
                </div>
                {canManage && (
                  <button
                    className="btn-save-labels"
                    onClick={handleSaveSpeakerLabels}
                    disabled={savingLabels}
                  >
                    {savingLabels ? 'Guardando...' : 'Guardar Etiquetas'}
                  </button>
                )}
              </div>
            )}
            {transcription.segments && transcription.segments.length > 0 ? (
              <div className="diarized-transcription">
                {transcription.segments.map((seg, idx) => (
                  <div key={idx} className="transcription-segment">
                    <span className="segment-timestamp">{formatTimestamp(seg.start)}</span>
                    <span
                      className="segment-speaker"
                      style={{ color: getSpeakerColor(seg.speaker, detectedSpeakers) }}
                    >
                      {getDisplayName(seg.speaker)}:
                    </span>
                    <span className="segment-text">{seg.text}</span>
                  </div>
                ))}
              </div>
            ) : (
              <div className="transcription-text">
                <p>{transcription.full_text}</p>
              </div>
            )}
          </div>
        ) : audioFile ? (
          transcribing ? (
            <div className="transcription-loading">
              <div className="spinner"></div>
              <p><strong>Transcribiendo audio...</strong></p>
              <p className="text-muted" style={{ fontSize: '0.85rem' }}>
                Tiempo transcurrido: {Math.floor(transcribingTime / 60)}m {transcribingTime % 60}s
              </p>
              <p className="text-muted" style={{ fontSize: '0.8rem' }}>
                El modelo Whisper esta procesando el audio en CPU. Esto puede tardar entre 3 y 10 minutos dependiendo de la duracion del audio.
              </p>
            </div>
          ) : canManage ? (
            <button className="btn-primary" onClick={handleTranscribe}>
              Iniciar Transcripcion
            </button>
          ) : (
            <p className="text-muted">Modo solo lectura: no puede iniciar la transcripcion.</p>
          )
        ) : (
          <p className="text-muted">Primero debe subir un audio</p>
        )}
      </div>

      <div className="workflow-section">
        <h2>3. Generar Acta Judicial</h2>
        {transcription ? (
          canManage ? (
            <button
              className="btn-primary"
              onClick={handleGenerateAct}
              disabled={generating}
            >
              {generating ? 'Generando acta con Gemini...' : 'Generar Acta Judicial'}
            </button>
          ) : (
            <p className="text-muted">Modo solo lectura: no puede generar actas.</p>
          )
        ) : (
          <p className="text-muted">Primero debe transcribir el audio</p>
        )}
      </div>

      {acts.length > 0 && (
        <div className="acts-section">
          <h2>Actas Generadas</h2>
          {acts.map((act) => {
            const isEditing = editingActId === act.id;
            const isValidated = act.is_validated === 'true';
            const content = isEditing ? editedContent : act.content;
            const acta = content?.acta_judicial || content || {};

            return (
              <div key={act.id} className={`act-card ${isValidated ? 'act-validated' : ''}`}>
                <div className="act-header">
                  <h3>{act.act_type}</h3>
                  <span className="act-date">{formatDate(act.created_at)}</span>
                </div>
                <div className="act-meta">
                  <span>Modelo: {act.llm_model_used || 'N/A'}</span>
                  <span className={`validation-badge ${isValidated ? 'badge-validated' : 'badge-pending'}`}>
                    {isValidated
                      ? `Validada${act.validated_by_name ? ` por ${act.validated_by_name}` : ''}`
                      : 'Pendiente de validacion'}
                  </span>
                </div>

                <div className="act-editable-form">
                  <div className="act-section">
                    <h4>Informacion General</h4>
                    <div className="act-field">
                      <label>Tipo de Diligencia</label>
                      {isEditing ? (
                        <input type="text" value={acta.tipo_diligencia || ''} onChange={(e) => updateActField('acta_judicial.tipo_diligencia', e.target.value)} />
                      ) : (
                        <p>{acta.tipo_diligencia || 'No especificado'}</p>
                      )}
                    </div>
                    <div className="act-field">
                      <label>Marco Normativo</label>
                      {isEditing ? (
                        <input type="text" value={acta.marco_normativo || ''} onChange={(e) => updateActField('acta_judicial.marco_normativo', e.target.value)} />
                      ) : (
                        <p>{acta.marco_normativo || 'No especificado'}</p>
                      )}
                    </div>
                    <div className="act-field-row">
                      <div className="act-field">
                        <label>Fecha de Registro</label>
                        {isEditing ? (
                          <input type="text" value={acta.fecha_registro || ''} onChange={(e) => updateActField('acta_judicial.fecha_registro', e.target.value)} />
                        ) : (
                          <p>{acta.fecha_registro || 'No especificado'}</p>
                        )}
                      </div>
                      <div className="act-field">
                        <label>Unidad Judicial</label>
                        {isEditing ? (
                          <input type="text" value={acta.unidad_judicial || ''} onChange={(e) => updateActField('acta_judicial.unidad_judicial', e.target.value)} />
                        ) : (
                          <p>{acta.unidad_judicial || 'No especificado'}</p>
                        )}
                      </div>
                    </div>
                  </div>

                  <div className="act-section">
                    <div className="act-section-header">
                      <h4>Comparecientes</h4>
                      {isEditing && (
                        <button className="btn-add-item" onClick={addCompareciente}>+ Agregar</button>
                      )}
                    </div>
                    {(acta.comparecientes || []).length === 0 ? (
                      <p className="text-muted">No hay comparecientes registrados</p>
                    ) : (
                      (acta.comparecientes || []).map((comp, idx) => (
                        <div key={idx} className="act-compareciente">
                          <div className="compareciente-header">
                            <strong>{isEditing ? '' : `#${idx + 1}`}</strong>
                            {isEditing && (
                              <button className="btn-remove-item" onClick={() => removeCompareciente(idx)}>Eliminar</button>
                            )}
                          </div>
                          <div className="act-field-row">
                            <div className="act-field">
                              <label>Nombre</label>
                              {isEditing ? (
                                <input type="text" value={comp.nombre_identificado || ''} onChange={(e) => updateCompareciente(idx, 'nombre_identificado', e.target.value)} />
                              ) : (
                                <p>{comp.nombre_identificado || 'No identificado'}</p>
                              )}
                            </div>
                            <div className="act-field">
                              <label>Identificacion</label>
                              {isEditing ? (
                                <input type="text" value={comp.identificacion_simulada || ''} onChange={(e) => updateCompareciente(idx, 'identificacion_simulada', e.target.value)} />
                              ) : (
                                <p>{comp.identificacion_simulada || 'N/A'}</p>
                              )}
                            </div>
                          </div>
                          <div className="act-field-row">
                            <div className="act-field">
                              <label>Calidad Procesal</label>
                              {isEditing ? (
                                <input type="text" value={comp.calidad_procesal || ''} onChange={(e) => updateCompareciente(idx, 'calidad_procesal', e.target.value)} />
                              ) : (
                                <p>{comp.calidad_procesal || 'No especificado'}</p>
                              )}
                            </div>
                            <div className="act-field">
                              <label>Representacion</label>
                              {isEditing ? (
                                <input type="text" value={comp.representacion || ''} onChange={(e) => updateCompareciente(idx, 'representacion', e.target.value)} />
                              ) : (
                                <p>{comp.representacion || 'No especificado'}</p>
                              )}
                            </div>
                          </div>
                        </div>
                      ))
                    )}
                  </div>

                  <div className="act-section">
                    <h4>Desarrollo de la Diligencia</h4>
                    <div className="act-field">
                      <label>Resumen Tecnico Juridico</label>
                      {isEditing ? (
                        <textarea rows={6} value={acta.desarrollo?.resumen_tecnico_juridico || ''} onChange={(e) => updateActField('acta_judicial.desarrollo.resumen_tecnico_juridico', e.target.value)} />
                      ) : (
                        <p>{acta.desarrollo?.resumen_tecnico_juridico || 'No especificado'}</p>
                      )}
                    </div>
                    <div className="act-field">
                      <label>Observaciones Secretariales</label>
                      {isEditing ? (
                        <textarea rows={4} value={acta.desarrollo?.observaciones_secretariales || ''} onChange={(e) => updateActField('acta_judicial.desarrollo.observaciones_secretariales', e.target.value)} />
                      ) : (
                        <p>{acta.desarrollo?.observaciones_secretariales || 'No especificado'}</p>
                      )}
                    </div>
                  </div>

                  <div className="act-section">
                    <div className="act-section-header">
                      <h4>Resoluciones y Acuerdos</h4>
                      {isEditing && (
                        <button className="btn-add-item" onClick={addResolucion}>+ Agregar</button>
                      )}
                    </div>
                    {(acta.resoluciones_o_acuerdos || []).length === 0 ? (
                      <p className="text-muted">No hay resoluciones registradas</p>
                    ) : (
                      (acta.resoluciones_o_acuerdos || []).map((res, idx) => (
                        <div key={idx} className="act-resolucion">
                          <div className="compareciente-header">
                            {isEditing ? (
                              <input type="text" className="resolucion-codigo" value={res.codigo_resolucion || ''} onChange={(e) => updateResolucion(idx, 'codigo_resolucion', e.target.value)} />
                            ) : (
                              <strong>{res.codigo_resolucion || 'RES'}</strong>
                            )}
                            {isEditing && (
                              <button className="btn-remove-item" onClick={() => removeResolucion(idx)}>Eliminar</button>
                            )}
                          </div>
                          <div className="act-field">
                            {isEditing ? (
                              <textarea rows={3} value={res.descripcion || ''} onChange={(e) => updateResolucion(idx, 'descripcion', e.target.value)} />
                            ) : (
                              <p>{res.descripcion || 'No especificado'}</p>
                            )}
                          </div>
                        </div>
                      ))
                    )}
                  </div>
                </div>

                <div className="act-actions">
                  {isEditing ? (
                    <>
                      <button className="btn-primary" onClick={() => handleSaveAct(act.id)} disabled={savingAct}>
                        {savingAct ? 'Guardando...' : 'Guardar Cambios'}
                      </button>
                      <button className="btn-secondary" onClick={cancelEditAct}>Cancelar</button>
                    </>
                  ) : (
                    <>
                      {canManage && !isValidated && (
                        <button className="btn-primary" onClick={() => startEditAct(act)}>Editar Acta</button>
                      )}
                      {canValidate && !isValidated && (
                        <button className="btn-validate" onClick={() => handleValidateAct(act)}>
                          Validar Acta
                        </button>
                      )}
                      {canValidate && isValidated && (
                        <button className="btn-secondary" onClick={() => handleRevertValidation(act)}>
                          Revertir Validacion
                        </button>
                      )}
                      <button
                        className="btn-secondary"
                        onClick={async () => {
                          try {
                            const token = localStorage.getItem('token');
                            const res = await fetch(`/api/acts/${act.id}/export-pdf`, {
                              headers: { Authorization: `Bearer ${token}` },
                            });
                            if (!res.ok) throw new Error('Error al descargar PDF');
                            const blob = await res.blob();
                            const url = URL.createObjectURL(blob);
                            const a = document.createElement('a');
                            a.href = url;
                            a.download = `acta_${act.id}.pdf`;
                            a.click();
                            URL.revokeObjectURL(url);
                          } catch (err) {
                            console.error('Error downloading PDF:', err);
                          }
                        }}
                      >
                        Descargar PDF
                      </button>
                    </>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
