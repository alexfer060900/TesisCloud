import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

export default function Navbar() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <nav className="navbar">
      <Link to="/dashboard" className="navbar-brand">
        Plataforma Judicial
      </Link>
      <div className="navbar-menu">
        {user && (
          <>
            <Link to="/dashboard" className="navbar-link">
              Expedientes
            </Link>
            {user.role === 'admin' && (
              <>
                <Link to="/usuarios" className="navbar-link">
                  Usuarios
                </Link>
                <Link to="/auditoria" className="navbar-link">
                  Auditoria
                </Link>
              </>
            )}
            <span className="user-info">
              {user.full_name}
              <span className={`user-role-badge role-${user.role}`}>{user.role}</span>
            </span>
            <button className="btn-logout" onClick={handleLogout}>
              Cerrar Sesion
            </button>
          </>
        )}
      </div>
    </nav>
  );
}
