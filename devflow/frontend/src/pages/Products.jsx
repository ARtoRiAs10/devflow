import { useEffect, useState, useCallback } from 'react';
import { getProducts, createProduct, updateProduct, adjustStock, deleteProduct } from '../api';
import Modal from '../components/Modal';
import StatusBadge from '../components/StatusBadge';
import Field, { Input } from '../components/Field';

const EMPTY = { name: '', description: '', price: '', stock: 0, sku: '', category: '' };

export default function Products() {
  const [products, setProducts] = useState([]);
  const [total,    setTotal]    = useState(0);
  const [loading,  setLoading]  = useState(true);
  const [modal,    setModal]    = useState(null);
  const [form,     setForm]     = useState(EMPTY);
  const [saving,   setSaving]   = useState(false);
  const [error,    setError]    = useState('');
  const [catFilter,setCatFilter]= useState('');

  const load = useCallback(() => {
    setLoading(true);
    getProducts(0, 100, catFilter)
      .then(d => { setProducts(d.products); setTotal(d.total); })
      .catch(() => setError('Failed to load products'))
      .finally(() => setLoading(false));
  }, [catFilter]);

  useEffect(() => { load(); }, [load]);

  const openCreate = () => { setForm(EMPTY); setModal('create'); };
  const openEdit   = (p) => {
    setForm({ name: p.name, description: p.description || '', price: p.price, stock: p.stock, sku: p.sku || '', category: p.category || '' });
    setModal({ product: p });
  };
  const closeModal = () => { setModal(null); setError(''); };

  const handleSave = async () => {
    setSaving(true); setError('');
    try {
      const payload = { ...form, price: parseFloat(form.price), stock: parseInt(form.stock, 10) };
      if (modal === 'create') {
        await createProduct(payload);
      } else {
        await updateProduct(modal.product.id, payload);
      }
      closeModal(); load();
    } catch { setError('Save failed — check required fields'); }
    finally { setSaving(false); }
  };

  const handleStock = async (id, delta) => {
    await adjustStock(id, delta).catch(() => {});
    load();
  };

  const handleDelete = async (p) => {
    if (!confirm(`Soft-delete "${p.name}"?`)) return;
    await deleteProduct(p.id).catch(() => {});
    load();
  };

  const categories = [...new Set(products.map(p => p.category).filter(Boolean))];

  return (
    <div className="p-8 max-w-6xl">
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Products</h1>
          <p className="text-sm text-gray-500 mt-0.5">{total} items in catalogue</p>
        </div>
        <button
          onClick={openCreate}
          className="px-4 py-2 bg-indigo-600 text-white text-sm rounded-lg hover:bg-indigo-700 font-medium"
        >
          + Add Product
        </button>
      </div>

      {/* Filter bar */}
      <div className="flex gap-2 mb-4">
        <button
          onClick={() => setCatFilter('')}
          className={['px-3 py-1.5 text-xs rounded-lg border font-medium transition-colors',
            !catFilter ? 'bg-indigo-600 text-white border-indigo-600' : 'border-gray-300 text-gray-500 hover:bg-gray-50'].join(' ')}
        >
          All
        </button>
        {categories.map(cat => (
          <button
            key={cat}
            onClick={() => setCatFilter(cat)}
            className={['px-3 py-1.5 text-xs rounded-lg border font-medium transition-colors capitalize',
              catFilter === cat ? 'bg-indigo-600 text-white border-indigo-600' : 'border-gray-300 text-gray-500 hover:bg-gray-50'].join(' ')}
          >
            {cat}
          </button>
        ))}
      </div>

      {/* Table */}
      <div className="bg-white rounded-xl border border-gray-200 overflow-hidden">
        {loading ? (
          <div className="py-16 text-center text-gray-400 text-sm">Loading…</div>
        ) : (
          <table className="w-full text-sm">
            <thead className="bg-gray-50 border-b border-gray-200">
              <tr>
                {['ID','Name','Category','Price','Stock','Status','Actions'].map(h => (
                  <th key={h} className="text-left px-4 py-3 text-xs font-medium text-gray-500">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {products.map(p => (
                <tr key={p.id} className="hover:bg-gray-50 transition-colors">
                  <td className="px-4 py-3 text-xs text-gray-400 font-mono">#{p.id}</td>
                  <td className="px-4 py-3 text-xs font-medium text-gray-800 max-w-[180px] truncate">{p.name}</td>
                  <td className="px-4 py-3">
                    {p.category
                      ? <span className="bg-gray-100 text-gray-600 text-xs px-2 py-0.5 rounded capitalize">{p.category}</span>
                      : <span className="text-gray-300 text-xs">—</span>}
                  </td>
                  <td className="px-4 py-3 text-xs font-mono text-gray-700">${p.price.toFixed(2)}</td>
                  <td className="px-4 py-3">
                    <div className="flex items-center gap-1.5">
                      <button
                        onClick={() => handleStock(p.id, -1)}
                        className="w-6 h-6 flex items-center justify-center rounded border border-gray-300 text-gray-500 hover:bg-red-50 hover:border-red-300 hover:text-red-600 text-xs font-bold"
                      >−</button>
                      <span className={['text-xs font-mono font-semibold w-8 text-center',
                        p.stock === 0 ? 'text-red-600' : p.stock < 10 ? 'text-amber-600' : 'text-gray-700'].join(' ')}>
                        {p.stock}
                      </span>
                      <button
                        onClick={() => handleStock(p.id, 1)}
                        className="w-6 h-6 flex items-center justify-center rounded border border-gray-300 text-gray-500 hover:bg-green-50 hover:border-green-300 hover:text-green-600 text-xs font-bold"
                      >+</button>
                    </div>
                  </td>
                  <td className="px-4 py-3"><StatusBadge active={p.is_active} /></td>
                  <td className="px-4 py-3">
                    <div className="flex gap-2">
                      <button onClick={() => openEdit(p)} className="text-xs text-indigo-600 hover:text-indigo-800 font-medium">Edit</button>
                      <button onClick={() => handleDelete(p)} className="text-xs text-red-500 hover:text-red-700 font-medium">Delete</button>
                    </div>
                  </td>
                </tr>
              ))}
              {!products.length && (
                <tr>
                  <td colSpan={7} className="px-4 py-12 text-center text-gray-400 text-sm">
                    No products yet — click Add Product to get started
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        )}
      </div>

      {/* Create modal */}
      {modal === 'create' && (
        <Modal title="Add Product" onClose={closeModal} onSubmit={handleSave} submitLabel={saving ? 'Creating…' : 'Create Product'}>
          <div className="space-y-4">
            {error && <p className="text-xs text-red-500 bg-red-50 px-3 py-2 rounded-lg">{error}</p>}
            <Field label="Name" required>
              <Input placeholder="Widget Pro" value={form.name} onChange={e => setForm(f => ({...f, name: e.target.value}))} />
            </Field>
            <div className="grid grid-cols-2 gap-3">
              <Field label="Price (USD)" required>
                <Input type="number" step="0.01" min="0" placeholder="29.99" value={form.price}
                  onChange={e => setForm(f => ({...f, price: e.target.value}))} />
              </Field>
              <Field label="Initial Stock">
                <Input type="number" min="0" placeholder="100" value={form.stock}
                  onChange={e => setForm(f => ({...f, stock: e.target.value}))} />
              </Field>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <Field label="Category">
                <Input placeholder="widgets" value={form.category} onChange={e => setForm(f => ({...f, category: e.target.value}))} />
              </Field>
              <Field label="SKU">
                <Input placeholder="WGT-001" value={form.sku} onChange={e => setForm(f => ({...f, sku: e.target.value}))} />
              </Field>
            </div>
            <Field label="Description">
              <textarea
                placeholder="Optional product description…"
                value={form.description}
                onChange={e => setForm(f => ({...f, description: e.target.value}))}
                rows={3}
                className="w-full px-3 py-2 text-sm border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500 resize-none"
              />
            </Field>
          </div>
        </Modal>
      )}

      {/* Edit modal */}
      {modal?.product && (
        <Modal title={`Edit: ${modal.product.name}`} onClose={closeModal} onSubmit={handleSave} submitLabel={saving ? 'Saving…' : 'Save Changes'}>
          <div className="space-y-4">
            {error && <p className="text-xs text-red-500 bg-red-50 px-3 py-2 rounded-lg">{error}</p>}
            <Field label="Name" required>
              <Input value={form.name} onChange={e => setForm(f => ({...f, name: e.target.value}))} />
            </Field>
            <div className="grid grid-cols-2 gap-3">
              <Field label="Price (USD)">
                <Input type="number" step="0.01" min="0" value={form.price}
                  onChange={e => setForm(f => ({...f, price: e.target.value}))} />
              </Field>
              <Field label="Category">
                <Input value={form.category} onChange={e => setForm(f => ({...f, category: e.target.value}))} />
              </Field>
            </div>
            <Field label="Description">
              <textarea value={form.description} onChange={e => setForm(f => ({...f, description: e.target.value}))}
                rows={3} className="w-full px-3 py-2 text-sm border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500 resize-none" />
            </Field>
          </div>
        </Modal>
      )}
    </div>
  );
}
