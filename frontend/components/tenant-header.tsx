'use client';

import Link from 'next/link';
import { useEffect, useMemo, useState } from 'react';

import { apiGet } from '@/components/api';

type MeResponse = {
  tenant?: { id?: string; name?: string | null };
  role?: string;
};

type SettingsResponse = {
  logo_url?: string | null;
};

function isLikelyUrl(value: string) {
  return value.startsWith('http://') || value.startsWith('https://') || value.startsWith('/');
}

export default function TenantHeader() {
  const [brandText, setBrandText] = useState('Salon AI');
  const [logoUrl, setLogoUrl] = useState<string>('');
  const [role, setRole] = useState<string>('');

  const token = useMemo(() => {
    if (typeof window === 'undefined') return '';
    return window.localStorage.getItem('jwt') || '';
  }, []);

  useEffect(() => {
    async function load() {
      if (!token) return;
      try {
        const [me, settings] = await Promise.all([
          apiGet('/api/auth/me', token) as Promise<MeResponse>,
          apiGet('/api/tenant/settings', token) as Promise<SettingsResponse>,
        ]);
        const rawLogo = (settings.logo_url || '').trim();
        const tenantName = (me.tenant?.name || '').trim();
        setRole(me.role || '');
        if (rawLogo && isLikelyUrl(rawLogo)) {
          setLogoUrl(rawLogo);
          setBrandText(tenantName || 'Salon AI');
          return;
        }
        setLogoUrl('');
        setBrandText(rawLogo || tenantName || 'Salon AI');
      } catch {
        // keep default brand when unauthenticated pages are open
      }
    }
    load();
  }, [token]);

  const navItems = [
    { href: '/console/dashboard', label: 'Dashboard' },
    { href: '/console/settings', label: 'Settings' },
    { href: '/tablet/capture', label: 'Tablet' },
  ];

  return (
    <header className="mb-8 rounded-2xl border border-stone-200 bg-white/85 p-4 shadow-sm backdrop-blur">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          {logoUrl ? (
            <img src={logoUrl} alt="Tenant logo" className="h-11 w-11 rounded-lg border border-stone-200 object-cover" />
          ) : (
            <div className="flex h-11 w-11 items-center justify-center rounded-lg bg-gradient-to-br from-amber-500 to-orange-600 text-sm font-bold text-white">
              {(brandText || 'S').slice(0, 1).toUpperCase()}
            </div>
          )}
          <div>
            <p className="text-xs uppercase tracking-[0.2em] text-stone-500">Salon AI B2B</p>
            <p className="text-lg font-semibold text-stone-900">{brandText}</p>
          </div>
        </div>
        <nav className="flex items-center gap-2">
          {navItems.map((item) => (
            <Link key={item.href} href={item.href} className="rounded-lg border border-stone-200 px-3 py-1.5 text-sm text-stone-700 hover:bg-stone-100">
              {item.label}
            </Link>
          ))}
          {role ? <span className="rounded-lg bg-stone-900 px-2.5 py-1 text-xs text-white">{role}</span> : null}
        </nav>
      </div>
    </header>
  );
}
