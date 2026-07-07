import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { getUsers, getProducts, getUserHealth, getProductHealth } from '../api';
import HealthCard from '../components/HealthCard';
import StatusBadge from '../components/StatusBadge';

function StatCard({ label, value, sub, color = 'indigo' }) {
  const colors = {
    indigo: 'bg-indigo-50 text-indigo-600 border-indigo-100',
    green:  'bg-green-50  text-green-600  border-green-100',
    amber:  'bg-amber-50  text-amber-600  border-amber-100',
    gray:   'bg-gray-50   text-gray-600   border-gray-200',
  };
  return (
    <div className={['rounded-xl border p-5', colors[color]].join(' ')}>
      <p className="text-xs font-medium opacity-70 mb-1">{label}</p>
      <p className="text-3xl font-bold">{value ?? '—'}</p>
      {sub && <p className="text-xs mt-1 opacity-60">{sub}</p>}
    </div>
  );
}

export default function Dashboard() {
  const [userHealth,    setUserHealth]    = useState(null);
  const [productHealth, setProductHealth] = useState(null);
  const [users,         setUsers]         = useState(null);
  const [products,      setProducts]      = useState(null);
  const [loading,       setLoading]       = useState(true);

  useEffect(() => {
    Promise.all([
      getUserHealth(),
      getProductHealth(),
      getUsers(0, 5),
      getProducts(0, 5),
    ]).then(([uh, ph, u, p]) => {
      setUserHealth(uh);
      setProductHealth(ph);
      setUsers(u);
      setProducts(p);
    }).finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="text-center text-gray-400">
          <div className="w-8 h-8 border-2 border-indigo-500 border-t-transparent rounded-full animate-spin mx-auto mb-3" />
          <p className="text-sm">Loading dashboard…</p>
        </div>
      </div>
    );
  }

  const activeProducts = products?.products?.filter(p => p.is_active).length ?? 0;

  return (
    <div className="p-8 max-w-6xl">
      {/* Page header */}
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
        <p className="text-sm text-gray-500 mt-1">DevFlow platform overview</p>
      </div>

      {/* Service health */}
      <section className="mb-8">
        <h2 className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-3">Service Health</h2>
        <div className="grid grid-cols-2 gap-4">
          <HealthCard
            name="User Service"
            health={userHealth}
            details={[
              ['Port', ':8000'],
              ['DB',   userHealth?.db ?? 'unknown'],
            ]}
          />
          <HealthCard
            name="Product Service"
            health={productHealth}
            details={[
              ['Port', ':8001'],
              ['DB',   productHealth?.db ?? 'unknown'],
            ]}
          />
        </div>
      </section>

      {/* Stats */}
      <section className="mb-8">
        <h2 className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-3">Platform Stats</h2>
        <div className="grid grid-cols-4 gap-4">
          <StatCard label="Total Users"       value={users?.total}         color="indigo" />
          <StatCard label="Active Users"      value={users?.users?.filter(u => u.is_active).length} sub="of last 5 loaded" color="green" />
          <StatCard label="Total Products"    value={products?.total}       color="amber"  />
          <StatCard label="Active (page)"     value={activeProducts}        sub="of last 5 loaded" color="gray"   />
        </div>
      </section>

      {/* Recent tables */}
      <div className="grid grid-cols-2 gap-6">
        {/* Recent Users */}
        <section>
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-xs font-semibold text-gray-400 uppercase tracking-wider">Recent Users</h2>
            <Link to="/users" className="text-xs text-indigo-600 hover:underline">View all →</Link>
          </div>
          <div className="bg-white rounded-xl border border-gray-200 overflow-hidden">
            <table className="w-full text-sm">
              <thead className="bg-gray-50 border-b border-gray-200">
                <tr>
                  <th className="text-left px-4 py-2.5 text-xs font-medium text-gray-500">Username</th>
                  <th className="text-left px-4 py-2.5 text-xs font-medium text-gray-500">Email</th>
                  <th className="text-left px-4 py-2.5 text-xs font-medium text-gray-500">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {(users?.users ?? []).slice(0, 5).map(u => (
                  <tr key={u.id} className="hover:bg-gray-50">
                    <td className="px-4 py-3 font-mono text-xs text-gray-700">{u.username}</td>
                    <td className="px-4 py-3 text-xs text-gray-500 truncate max-w-[140px]">{u.email}</td>
                    <td className="px-4 py-3"><StatusBadge active={u.is_active} /></td>
                  </tr>
                ))}
                {!users?.users?.length && (
                  <tr><td colSpan={3} className="px-4 py-6 text-center text-xs text-gray-400">No users yet</td></tr>
                )}
              </tbody>
            </table>
          </div>
        </section>

        {/* Recent Products */}
        <section>
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-xs font-semibold text-gray-400 uppercase tracking-wider">Recent Products</h2>
            <Link to="/products" className="text-xs text-indigo-600 hover:underline">View all →</Link>
          </div>
          <div className="bg-white rounded-xl border border-gray-200 overflow-hidden">
            <table className="w-full text-sm">
              <thead className="bg-gray-50 border-b border-gray-200">
                <tr>
                  <th className="text-left px-4 py-2.5 text-xs font-medium text-gray-500">Name</th>
                  <th className="text-right px-4 py-2.5 text-xs font-medium text-gray-500">Price</th>
                  <th className="text-right px-4 py-2.5 text-xs font-medium text-gray-500">Stock</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {(products?.products ?? []).slice(0, 5).map(p => (
                  <tr key={p.id} className="hover:bg-gray-50">
                    <td className="px-4 py-3 text-xs text-gray-700 truncate max-w-[140px]">{p.name}</td>
                    <td className="px-4 py-3 text-xs text-gray-600 text-right font-mono">\${p.price.toFixed(2)}</td>
                    <td className="px-4 py-3 text-xs text-right">
                      <span className={p.stock < 10 ? 'text-red-500 font-semibold' : 'text-gray-600'}>
                        {p.stock}
                      </span>
                    </td>
                  </tr>
                ))}
                {!products?.products?.length && (
                  <tr><td colSpan={3} className="px-4 py-6 text-center text-xs text-gray-400">No products yet</td></tr>
                )}
              </tbody>
            </table>
          </div>
        </section>
      </div>
    </div>
  );
}
