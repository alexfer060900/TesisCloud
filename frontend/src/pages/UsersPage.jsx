import { useState, useEffect, useCallback } from 'react';
import api from '../api/api';

const ROLE_OPTIONS = [
  { value: 'admin', label: 'Administrador' },
  { value: 'judge', label: 'Juez' },
  { value: 'secretary', label: 'Secretario/a' },
  { value: 'viewer', label: 'Solo lectura' },
];

const EMPTY_FORM = {
  username: '',
  email: '',
  full_name: '',
  role: 'viewer',
  password: '',
};

export default function UsersPage() {
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [formError, setFormError] = useState('');
  const [fieldErrors, setFieldErrors] = useState({});

  const [showForm, setShowForm] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [formData, setFormData] = useState(EMPTY_FORM);
  const [saving, setSaving] = useState(false);

  const fetchUsers = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const response = await api.get('/auth/users');
      setUsers(response.data);
    } catch (err) {
      console.error('Error fetching users:', err);
      setError('No se pudieron cargar los usuarios');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchUsers();
  }, [fetchUsers]);

  const resetForm = () => {
    setFormData(EMPTY_FORM);
    setEditingId(null);
    setShowForm(false);
    setFormError('');
    setFieldErrors({});
  };

  const validate = () => {
    const errors = {};
    if (!editingId) {
      if (!formData.username.trim() || formData.username.trim().length < 3) {
        errors.username = 'Mínimo 3 caracteres';
      }
      if (!formData.password || formData.password.length < 6) {
        errors.password = 'Mínimo 6 caracteres';
      }
    }
    const email = formData.email.trim();
    if (!email || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
      errors.email = 'Email inválido';
    }
    if (!formData.full_name.trim()) {
      errors.full_name = 'Campo obligatorio';
    }
    setFieldErrors(errors);
    return Object.keys(errors).length === 0;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setFormError('');
    if (!validate()) return;
    setSaving(true);
    try {
      if (editingId) {
        const payload = {
          full_name: formData.full_name.trim(),
          email: formData.email.trim(),
          role: formData.role,
        };
        if (formData.password) {
          payload.password = formData.password;
        }
        await api.put(`/auth/users/${editingId}`, payload);
      } else {
        await api.post('/auth/register', {
          username: formData.username.trim(),
          email: formData.email.trim(),
          password: formData.password,
          full_name: formData.full_name.trim(),
          role: formData.role,
        });
      }
      resetForm();
      fetchUsers();
    } catch (err) {
      console.error('Error saving user:', err);
      setFormError(err.response?.data?.detail || 'No se pudo guardar el usuario');
    } finally {
      setSaving(false);
    }
  };

  const handleEdit = (u) => {
    setEditingId(u.id);
    setFormData({
      username: u.username,
      email: u.email,
      full_name: u.full_name,
      role: u.role,
      password: '',
    });
    setShowForm(true);
    setFormError('');
    setFieldErrors({});
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const handleToggleActive = async (u) => {
    const newState = u.is_active === 'active' ? 'inactive' : 'active';
    const actionLabel = newState === 'active' ? 'activar' : 'desactivar';
    if (!window.confirm(`¿Deseas ${actionLabel} la cuenta de ${u.username}?`)) return;
    try {
      await api.put(`/auth/users/${u.id}`, { is_active: newState });
      fetchUsers();
    } catch (err) {
      console.error('Error toggling user:', err);
      setError(err.response?.data?.detail || `No se pudo ${actionLabel} el usuario`);
    }
  };

  const handleDelete = async (u) => {
    if (!window.confirm(`¿Eliminar permanentemente a ${u.username}? Sus registros de auditoria se conservaran sin usuario asociado.`)) return;
    try {
      await api.delete(`/auth/users/${u.id}`);
      if (editingId === u.id) resetForm();
      fetchUsers();
    } catch (err) {
      console.error('Error deleting user:', err);
      setError(err.response?.data?.detail || 'No se pudo eliminar el usuario');
    }
  };

  const formatDate = (dateStr) => {
    return new Date(dateStr).toLocaleDateString('es-EC', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
    });
  };

  return (
    <div className="dashboard">
      <div className="dashboard-header">
        <h1>Gestión de Usuarios</h1>
        {!showForm && (
          <button className="btn-primary" onClick={() => { setShowForm(true); setEditingId(null); setFormData(EMPTY_FORM); }}>
            + Nuevo Usuario
          </button>
        )}
      </div>

      {error && <div className="error-message">{error}</div>}

      {showForm && (
        <div className="users-form-panel">
          <h2>{editingId ? `Editar usuario: ${formData.username}` : 'Nuevo Usuario'}</h2>
          {formError && <div className="error-message">{formError}</div>}
          <form onSubmit={handleSubmit}>
            <div className="users-form-grid">
              <div className="form-group">
                <label htmlFor="username">Usuario *</label>
                <input
                  type="text"
                  id="username"
                  value={formData.username}
                  onChange={(e) => setFormData({ ...formData, username: e.target.value })}
                  placeholder="Ej: jrodriguez"
                  maxLength={100}
                  disabled={!!editingId}
                  className={fieldErrors.username ? 'form-input-error' : ''}
                />
                {fieldErrors.username && <div className="field-error">{fieldErrors.username}</div>}
              </div>
              <div className="form-group">
                <label htmlFor="full_name">Nombre completo *</label>
                <input
                  type="text"
                  id="full_name"
                  value={formData.full_name}
                  onChange={(e) => setFormData({ ...formData, full_name: e.target.value })}
                  placeholder="Ej: Juan Rodríguez"
                  maxLength={255}
                  className={fieldErrors.full_name ? 'form-input-error' : ''}
                />
                {fieldErrors.full_name && <div className="field-error">{fieldErrors.full_name}</div>}
              </div>
              <div className="form-group">
                <label htmlFor="email">Email *</label>
                <input
                  type="email"
                  id="email"
                  value={formData.email}
                  onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                  placeholder="Ej: jrodriguez@judicial.gob.ec"
                  maxLength={255}
                  className={fieldErrors.email ? 'form-input-error' : ''}
                />
                {fieldErrors.email && <div className="field-error">{fieldErrors.email}</div>}
              </div>
              <div className="form-group">
                <label htmlFor="role">Rol *</label>
                <select
                  id="role"
                  value={formData.role}
                  onChange={(e) => setFormData({ ...formData, role: e.target.value })}
                >
                  {ROLE_OPTIONS.map((opt) => (
                    <option key={opt.value} value={opt.value}>{opt.label}</option>
                  ))}
                </select>
              </div>
              <div className="form-group">
                <label htmlFor="password">
                  {editingId ? 'Nueva contraseña (opcional)' : 'Contraseña *'}
                </label>
                <input
                  type="password"
                  id="password"
                  value={formData.password}
                  onChange={(e) => setFormData({ ...formData, password: e.target.value })}
                  placeholder={editingId ? 'Dejar vacío para no cambiar' : 'Mínimo 6 caracteres'}
                  maxLength={128}
                  className={fieldErrors.password ? 'form-input-error' : ''}
                />
                {fieldErrors.password && <div className="field-error">{fieldErrors.password}</div>}
              </div>
            </div>
            <div className="users-form-actions">
              <button type="submit" className="btn-primary" disabled={saving}>
                {saving ? 'Guardando...' : editingId ? 'Guardar Cambios' : 'Crear Usuario'}
              </button>
              <button type="button" className="btn-secondary" onClick={resetForm} disabled={saving}>
                Cancelar
              </button>
            </div>
          </form>
        </div>
      )}

      {loading && !users.length ? (
        <div className="loading">Cargando usuarios...</div>
      ) : (
        <table className="data-table">
          <thead>
            <tr>
              <th>Usuario</th>
              <th>Nombre</th>
              <th>Email</th>
              <th>Rol</th>
              <th>Estado</th>
              <th>Creado</th>
              <th>Acciones</th>
            </tr>
          </thead>
          <tbody>
            {users.map((u) => (
              <tr key={u.id} className={u.is_active !== 'active' ? 'row-inactive' : ''}>
                <td>{u.username}</td>
                <td>{u.full_name}</td>
                <td>{u.email}</td>
                <td><span className={`user-role-badge role-${u.role}`}>{u.role}</span></td>
                <td>
                  <span className={`status-pill ${u.is_active === 'active' ? 'pill-active' : 'pill-inactive'}`}>
                    {u.is_active === 'active' ? 'Activo' : 'Inactivo'}
                  </span>
                </td>
                <td className="cell-nowrap">{formatDate(u.created_at)}</td>
                <td className="cell-nowrap">
                  <button className="btn-action" onClick={() => handleEdit(u)}>Editar</button>
                  <button
                    className="btn-action"
                    onClick={() => handleToggleActive(u)}
                    title={u.is_active === 'active' ? 'Desactivar cuenta' : 'Activar cuenta'}
                  >
                    {u.is_active === 'active' ? 'Desactivar' : 'Activar'}
                  </button>
                  <button className="btn-action btn-action-danger" onClick={() => handleDelete(u)}>
                    Eliminar
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
