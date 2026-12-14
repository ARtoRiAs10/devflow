import { Link, useLocation, useNavigate } from 'react-router-dom';
import { clearToken } from '../api';

const links = [
  { to: '/',         icon: '⊞', label: 'Dashboard' },
  { to: '/users',    icon: '👤', label: 'Users'     },
  { to: '/products', icon: '📦', label: 'Products'  },
];

export default function Navbar() {
  const { pathname } = useLocation();
  const navigate = useNavigate();
  const handleLogout = () => { clearToken(); navigate('/login', { replace: true }); };
  return (
    <aside className="w-56 bg-gray-900 flex flex-col shrink-0 h-full">
      {/* Logo */}
      <div className="px-6 py-5 border-b border-gray-700">
        <span className="font-mono text-lg font-semibold text-white">DevFlow</span>
        <p className="text-xs text-gray-400 mt-0.5">Admin Dashboard</p>
      </div>

      {/* Nav links */}
      <nav className="flex-1 p-3 space-y-0.5">
        {links.map(({ to, icon, label }) => {
          const active = pathname === to;
          return (
            <Link
              key={to}
              to={to}
              className={[
                'flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm transition-colors',
                active
                  ? 'bg-indigo-600 text-white font-medium'
                  : 'text-gray-400 hover:bg-gray-800 hover:text-white',
              ].join(' ')}
            >
              <span className="text-base leading-none">{icon}</span>
              {label}
            </Link>
          );
        })}
      </nav>

      {/* Footer */}
      <div className="px-4 py-4 border-t border-gray-700 space-y-2">
        <button onClick={handleLogout} className="text-xs text-gray-400 hover:text-white">↩ Sign out</button>
        <p className="text-xs text-gray-500 font-mono">v1.0.0</p>
        <p className="text-xs text-gray-600 mt-0.5">Amazon SDE 1 Project</p>
      </div>
    </aside>
  );
}
