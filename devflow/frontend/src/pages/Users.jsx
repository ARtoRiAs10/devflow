import { useEffect, useState, useCallback } from 'react';
import { getUsers, createUser, updateUser, deleteUser } from '../api';
import Modal from '../components/Modal';
import StatusBadge from '../components/StatusBadge';
import Field, { Input } from '../components/Field';

const EMPTY_FORM = { email: '', username: '', full_name: '', password: '' };

export default function Users() {
  const [users,   setUsers]   = useState([]);
  const [total,   setTotal]   = useState(0);
  const [loading, setLoading] = useState(true);
  const [error,   setError]   = useState('');
  const [modal,   setModal]   = useState(null); // 'create' | { user } (edit)
  const [form,    setForm]    = useState(EMPTY_FORM);
  const [saving,  setSaving]  = useState(false);
  const [search,  setSearch]  = useState('');

  const load = useCallback(() => {
    setLoading(true);
    getUsers(0, 100)
      .then(d => { setUsers(d.users); setTotal(d.total); })
      .catch(() => setError('Failed to load users'))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => { load(); }, [load]);

  const openCreate = () => { setForm(EMPTY_FORM); setModal('create'); };
  const openEdit   = (u) => { setForm({ full_name: u.full_name || '', is_active: u.is_active }); setModal({ user: u }); };
  const closeModal = () => { setModal(null); setError(''); };

  const handleSave = async () => {
    setSaving(true);
    setError('');
    try {
      if (modal === 'create') {
        await createUser({ ...form, password: form.password || undefined });
      } else {
        await updateUser(modal.user.id, form);
      }
      closeModal();
      load();
    } catch {
      setError('Save failed — check required fields');
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (u) => {
    if (!confirm(`Soft-delete user "${u.username}"? They will be deactivated.`)) return;
    await deleteUser(u.id).catch(() => {});
    load();
  };

  const visible = users.filter(u =>
    !search ||
    u.username.includes(search) ||
    u.email.includes(search) ||
    (u.full_name || '').toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="p-8 max-w-6xl">
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Users</h1>
          <p className="text-sm text-gray-500 mt-0.5">{total} total accounts</p>
        </div>
        <button
          onClick={openCreate}
          className="px-4 py-2 bg-indigo-600 text-white text-sm rounded-lg hover:bg-indigo-700 font-medium transition-colors"
        >
          + Add User
        </button>
      </div>

      {/* Search */}
      <div className="mb-4">
        <input
          value={search}
          onChange={e => setSearch(e.target.value)}
          placeholder="Search by username, email or name…"
          className="w-full max-w-sm px-3 py-2 text-sm border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500"
        />
      </div>

      {/* Table */}
      <div className="bg-white rounded-xl border border-gray-200 overflow-hidden">
        {loading ? (
          <div className="py-16 text-center text-gray-400 text-sm">Loading…</div>
        ) : (
          <table className="w-full text-sm">
            <thead className="bg-gray-50 border-b border-gray-200">
              <tr>
                {['ID', 'Username', 'Email', 'Full Name', 'Status', 'Created', 'Actions'].map(h => (
                  <th key={h} className="text-left px-4 py-3 text-xs font-medium text-gray-500">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {visible.map(u => (
                <tr key={u.id} className="hover:bg-gray-50 transition-colors">
                  <td className="px-4 py-3 text-xs text-gray-400 font-mono">#{u.id}</td>
                  <td className="px-4 py-3 font-mono text-xs font-medium text-gray-800">{u.username}</td>
                  <td className="px-4 py-3 text-xs text-gray-500">{u.email}</td>
                  <td className="px-4 py-3 text-xs text-gray-600">{u.full_name || <span className="text-gray-300">—</span>}</td>
                  <td className="px-4 py-3"><StatusBadge active={u.is_active} /></td>
                  <td className="px-4 py-3 text-xs text-gray-400 font-mono">
                    {new Date(u.created_at).toLocaleDateString()}
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex gap-2">
                      <button
                        onClick={() => openEdit(u)}
                        className="text-xs text-indigo-600 hover:text-indigo-800 font-medium"
                      >
                        Edit
                      </button>
                      <button
                        onClick={() => handleDelete(u)}
                        className="text-xs text-red-500 hover:text-red-700 font-medium"
                      >
                        Delete
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
              {!visible.length && (
                <tr>
                  <td colSpan={7} className="px-4 py-12 text-center text-gray-400 text-sm">
                    {search ? 'No users match your search' : 'No users yet — click Add User to create one'}
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        )}
      </div>

      {/* Create modal */}
      {modal === 'create' && (
        <Modal title="Create User" onClose={closeModal} onSubmit={handleSave} submitLabel={saving ? 'Creating…' : 'Create User'}>
          <div className="space-y-4">
            {error && <p className="text-xs text-red-500 bg-red-50 px-3 py-2 rounded-lg">{error}</p>}
            <Field label="Email" required>
              <Input type="email" placeholder="alice@example.com" value={form.email}
                onChange={e => setForm(f => ({ ...f, email: e.target.value }))} />
            </Field>
            <Field label="Username" required>
              <Input placeholder="alice" value={form.username}
                onChange={e => setForm(f => ({ ...f, username: e.target.value }))} />
            </Field>
            <Field label="Full Name">
              <Input placeholder="Alice Smith" value={form.full_name}
                onChange={e => setForm(f => ({ ...f, full_name: e.target.value }))} />
            </Field>
            <Field label="Password (min 8 chars, enables login)">
              <Input type="password" placeholder="••••••••" value={form.password || ''}
                onChange={e => setForm(f => ({ ...f, password: e.target.value }))} />
            </Field>
          </div>
        </Modal>
      )}

      {/* Edit modal */}
      {modal?.user && (
        <Modal title={`Edit @${modal.user.username}`} onClose={closeModal} onSubmit={handleSave} submitLabel={saving ? 'Saving…' : 'Save Changes'}>
          <div className="space-y-4">
            {error && <p className="text-xs text-red-500 bg-red-50 px-3 py-2 rounded-lg">{error}</p>}
            <Field label="Full Name">
              <Input placeholder="Full Name" value={form.full_name || ''}
                onChange={e => setForm(f => ({ ...f, full_name: e.target.value }))} />
            </Field>
            <Field label="Status">
              <select
                value={form.is_active ? 'active' : 'inactive'}
                onChange={e => setForm(f => ({ ...f, is_active: e.target.value === 'active' }))}
                className="w-full px-3 py-2 text-sm border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500"
              >
                <option value="active">Active</option>
                <option value="inactive">Inactive</option>
              </select>
            </Field>
          </div>
        </Modal>
      )}
    </div>
  );
}
