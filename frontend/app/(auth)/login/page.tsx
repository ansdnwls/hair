'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';

import { apiPost } from '@/components/api';

export default function LoginPage() {
  const router = useRouter();

  const [email, setEmail] = useState('owner@example.com');
  const [password, setPassword] = useState('Passw0rd!');
  const [out, setOut] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  async function onLogin() {
    setLoading(true);
    setError('');
    try {
      const r = await apiPost('/api/auth/login', { email, password });
      window.localStorage.setItem('jwt', r.jwt);
      setOut(JSON.stringify(r, null, 2));
      const params = new URLSearchParams(window.location.search);
      const returnUrl = params.get('returnUrl') || '/';
      router.push(returnUrl);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'login_failed');
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="space-y-3">
      <h2 className="text-2xl font-bold">Login</h2>
      <input
        className="w-full rounded border p-2"
        value={email}
        onChange={(e) => setEmail(e.target.value)}
      />
      <input
        className="w-full rounded border p-2"
        type="password"
        value={password}
        onChange={(e) => setPassword(e.target.value)}
      />
      {error ? <p className="text-xs text-red-600">{error}</p> : null}
      <button className="rounded bg-black px-4 py-2 text-white disabled:opacity-40" onClick={onLogin} disabled={loading}>
        {loading ? 'Logging in...' : 'Login'}
      </button>
      <pre className="overflow-auto rounded bg-slate-100 p-3 text-xs">{out}</pre>
    </section>
  );
}
