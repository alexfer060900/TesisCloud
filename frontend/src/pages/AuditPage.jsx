import { useState, useEffect, useCallback } from 'react';
import api from '../api/api';

const ACTION_OPTIONS = [
  { value: '', label: 'Todas las acciones' },
  { value: 'create', label: 'Crear' },
  { value: 'read', label: 'Leer' },
  { value: 'update', label: 'Actualizar' },
  { value: 'delete', label: 'Eliminar' },
  { value: 'login', label: 'Inicio de sesión' },
  { value: 'transcribe', label: 'Transcripción' },
  { value: 'generate_acta', label: 'Generar acta' },
  { value: 'export', label: 'Exportar' },
];

const RESOURCE_OPTIONS = [
  { value: '', label: 'Todos los recursos' },
  { value: 'user', label: 'Usuario' },
  { value: 'expediente', label: 'Expediente' },
  { value: 'meeting', label: 'Audiencia' },
  { value: 'audio_file', label: 'Audio' },
  { value: 'transcription', label: 'Transcripción' },
  { value: 'judicial_act', label: 'Acta judicial' },
];

const ACTION_LABELS = {
  create: 'Crear',
  read: 'Leer',
  update: 'Actualizar',
  delete: 'Eliminar',
  login: 'Login',
  transcribe: 'Transcribir',
  generate_acta: 'Generar acta',
  export: 'Exportar',
};

export default function AuditPage() {
  const [logs, setLogs] = useState([]);
  const [users, setUsers] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pageSize] = useState(25);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [filterUser, setFilterUser] = useState('');
  const [filterAction, setFilterAction] = useState('');
  const [filterResource, setFilterResource] = useState('');
  const [expandedId, setExpandedId] = useState(null);

  const totalPages = Math.max(1, Math.ceil(total / pageSize));

  const fetchLogs = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const params = { page, page_size: pageSize };
      if (filterUser) params.user_id = filterUser;
      if (filterAction) params.action = filterAction;
      if (filterResource) params.resource_type = filterResource;
      const response = await api.get('/audit/', { params });
      setLogs(response.data.items);
      setTotal(response.data.total);
    } catch (err) {
      console.error('Error fetching audit logs:', err);
      setError('No se pudieron cargar los registros de auditoría');
    } finally {
      setLoading(false);
    }
  }, [page, pageSize, filterUser, filterAction, filterResource]);

  useEffect(() => {
    fetchLogs();
  }, [fetchLogs]);

  useEffect(() => {
    const fetchUsers = async () => {
      try {
        const response = await api.get('/auth/users');
        setUsers(response.data);
      } catch (err) {
        console.error('Error fetching users:', err);
      }
    };
    fetchUsers();
  }, []);

  const handleFilterChange = (setter) => (e) => {
    setter(e.target.value);
    setPage(1);
    setExpandedId(null);
  };

  const formatDateTime = (dateStr) => {
    return new Date(dateStr).toLocaleString('es-EC', {
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit',
    });
  };

  const actionClass = (action) => `audit-action audit-action-${action}`;

  return (
    <div className="dashboard">
      <div className="dashboard-header">
        <h1>Auditoría</h1>
        <button className="btn-secondary" onClick={fetchLogs} disabled={loading}>
          Actualizar
        </button>
      </div>

      <div className="audit-filters">
        <select value={filterUser} onChange={handleFilterChange(setFilterUser)}>
          <option value="">Todos los usuarios</option>
          {users.map((u) => (
            <option key={u.id} value={u.id}>{u.username}</option>
          ))}
        </select>
        <select value={filterAction} onChange={handleFilterChange(setFilterAction)}>
          {ACTION_OPTIONS.map((opt) => (
            <option key={opt.value} value={opt.value}>{opt.label}</option>
          ))}
        </select>
        <select value={filterResource} onChange={handleFilterChange(setFilterResource)}>
          {RESOURCE_OPTIONS.map((opt) => (
            <option key={opt.value} value={opt.value}>{opt.label}</option>
          ))}
        </select>
      </div>

      {error && <div className="error-message">{error}</div>}

      {loading && !logs.length ? (
        <div className="loading">Cargando registros...</div>
      ) : logs.length === 0 ? (
        <div className="empty-state">
          <p>No hay registros de auditoría con estos filtros</p>
        </div>
      ) : (
        <>
          <table className="data-table">
            <thead>
              <tr>
                <th>Fecha y hora</th>
                <th>Usuario</th>
                <th>Acción</th>
                <th>Recurso</th>
                <th>IP</th>
              </tr>
            </thead>
            <tbody>
              {logs.map((log) => (
                <tr
                  key={log.id}
                  className={log.details ? 'row-expandable' : ''}
                  onClick={() => log.details && setExpandedId(expandedId === log.id ? null : log.id)}
                >
                  <td className="cell-nowrap">{formatDateTime(log.timestamp)}</td>
                  <td>{log.username || '—'}</td>
                  <td><span className={actionClass(log.action)}>{ACTION_LABELS[log.action] || log.action}</span></td>
                  <td>{log.resource_type || '—'}</td>
                  <td className="cell-nowrap">{log.ip_address || '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>

          {logs.some((l) => l.details) && (
            <p className="text-muted" style={{ fontSize: '0.8rem' }}>
              Haga clic en una fila para ver detalles adicionales
            </p>
          )}
          {expandedId && (() => {
            const log = logs.find((l) => l.id === expandedId);
            return log?.details ? (
              <div className="audit-details">
                <strong>Detalles del registro:</strong>
                <pre>{JSON.stringify(log.details, null, 2)}</pre>
              </div>
            ) : null;
          })()}

          <div className="pagination">
            <button
              className="btn-secondary"
              disabled={page <= 1 || loading}
              onClick={() => setPage(page - 1)}
            >
              Anterior
            </button>
            <span className="pagination-info">
              Página {page} de {totalPages} — {total} registro{total !== 1 ? 's' : ''}
            </span>
            <button
              className="btn-secondary"
              disabled={page >= totalPages || loading}
              onClick={() => setPage(page + 1)}
            >
              Siguiente
            </button>
          </div>
        </>
      )}
    </div>
  );
}
