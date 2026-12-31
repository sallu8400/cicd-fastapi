import { useEffect, useState } from 'react';

export default function App() {
  const [products, setProducts] = useState([]);
  const [version, setVersion] = useState('...');
  const [name, setName] = useState('');
  const [price, setPrice] = useState('');
  const [error, setError] = useState('');

  async function api(path, options) {
    const res = await fetch(`/api${path}`, options);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return res.json();
  }

  useEffect(() => {
    api('/health').then((h) => setVersion(h.version)).catch(() => setVersion('offline'));
    api('/products').then(setProducts).catch((e) => setError(e.message));
  }, []);

  async function addProduct(e) {
    e.preventDefault();
    try {
      const created = await api('/products', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name, price: Number(price) }),
      });
      setProducts((old) => [...old, created]);
      setName('');
      setPrice('');
      setError('');
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <main className="container">
      {/* This comes from Jenkins (branch + build number), so you can see which deploy is live */}
      <div className="env-banner env-production">Version {version}</div>
      <h1>Jewellery Shop Jenkins</h1>

      <form onSubmit={addProduct}>
        <input placeholder="Name" value={name} onChange={(e) => setName(e.target.value)} required />
        <input placeholder="Price" type="number" min="1" value={price} onChange={(e) => setPrice(e.target.value)} required />
        <button>Add</button>
      </form>

      {error && <p className="error">Error: {error}</p>}

      <ul className="products">
        {products.map((p) => (
          <li key={p.id}>
            <span>{p.name}</span>
            <strong>₹{p.price.toLocaleString('en-IN')}</strong>
          </li>
        ))}
      </ul>
    </main>
  );
}
