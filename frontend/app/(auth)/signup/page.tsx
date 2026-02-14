'use client';

import { useState } from 'react';
import { apiPost } from '@/components/api';

export default function SignupPage() {
  const [tenant_name, setTenantName] = useState('Demo Salon');
  const [owner_email, setEmail] = useState('owner@example.com');
  const [password, setPassword] = useState('Passw0rd!');
  const [out, setOut] = useState('');

  return (
    <section className="space-y-3">
      <h2 className="text-2xl font-bold">Tenant Sign-up</h2>
      <input className="w-full rounded border p-2" value={tenant_name} onChange={(e) => setTenantName(e.target.value)} />
      <input className="w-full rounded border p-2" value={owner_email} onChange={(e) => setEmail(e.target.value)} />
      <input className="w-full rounded border p-2" type="password" value={password} onChange={(e) => setPassword(e.target.value)} />
      <button
        className="rounded bg-black px-4 py-2 text-white"
        onClick={async () => {
          const r = await apiPost('/api/auth/signup-tenant', { tenant_name, owner_email, password });
          localStorage.setItem('jwt', r.jwt);
          setOut(JSON.stringify(r, null, 2));
        }}
      >
        Create Tenant
      </button>
      <pre className="overflow-auto rounded bg-slate-100 p-3 text-xs">{out}</pre>
    </section>
  );
}
