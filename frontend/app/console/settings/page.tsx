'use client';

import { useEffect, useMemo, useState } from 'react';

import { apiGet, apiPatch } from '@/components/api';

type TenantSettings = {
  logo_url?: string | null;
  cta_label?: string;
  cta_url?: string | null;
};

export default function SettingsPage() {
  const token = useMemo(() => (typeof window === 'undefined' ? '' : window.localStorage.getItem('jwt') || ''), []);
  const [logoInput, setLogoInput] = useState('');
  const [ctaLabel, setCtaLabel] = useState('예약/상담');
  const [ctaUrl, setCtaUrl] = useState('');
  const [saving, setSaving] = useState(false);
  const [notice, setNotice] = useState('');

  useEffect(() => {
    async function load() {
      if (!token) return;
      const row = (await apiGet('/api/tenant/settings', token)) as TenantSettings;
      setLogoInput(row.logo_url || '');
      setCtaLabel(row.cta_label || '예약/상담');
      setCtaUrl(row.cta_url || '');
    }
    load();
  }, [token]);

  async function onSave() {
    if (!token) return;
    setSaving(true);
    setNotice('');
    try {
      await apiPatch(
        '/api/tenant/settings',
        {
          logo_url: logoInput.trim() || null,
          cta_label: ctaLabel.trim() || '예약/상담',
          cta_url: ctaUrl.trim() || null,
        },
        token
      );
      setNotice('저장되었습니다.');
    } catch (e) {
      setNotice(e instanceof Error ? e.message : 'save_failed');
    } finally {
      setSaving(false);
    }
  }

  const showsImage = logoInput.startsWith('http://') || logoInput.startsWith('https://') || logoInput.startsWith('/');

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-stone-900">브랜드 설정</h2>
        <p className="mt-1 text-sm text-stone-600">상단 브랜드 영역에 표시할 로고 이미지를 URL로 넣거나, 텍스트만 입력할 수 있습니다.</p>
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        <section className="rounded-xl border border-stone-200 bg-white p-4">
          <label className="mb-2 block text-sm font-semibold text-stone-800">로고 이미지 URL 또는 텍스트</label>
          <input
            value={logoInput}
            onChange={(e) => setLogoInput(e.target.value)}
            placeholder="https://... 또는 브랜드 텍스트"
            className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm outline-none ring-amber-500 focus:ring"
          />

          <label className="mb-2 mt-4 block text-sm font-semibold text-stone-800">CTA 라벨</label>
          <input
            value={ctaLabel}
            onChange={(e) => setCtaLabel(e.target.value)}
            placeholder="예약/상담"
            className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm outline-none ring-amber-500 focus:ring"
          />

          <label className="mb-2 mt-4 block text-sm font-semibold text-stone-800">CTA URL</label>
          <input
            value={ctaUrl}
            onChange={(e) => setCtaUrl(e.target.value)}
            placeholder="https://example.com/reservation"
            className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm outline-none ring-amber-500 focus:ring"
          />

          <div className="mt-4 flex items-center gap-2">
            <button onClick={onSave} disabled={saving} className="rounded-lg bg-stone-900 px-4 py-2 text-sm text-white disabled:opacity-40">
              {saving ? '저장 중...' : '설정 저장'}
            </button>
            {notice ? <span className="text-sm text-stone-600">{notice}</span> : null}
          </div>
        </section>

        <section className="rounded-xl border border-stone-200 bg-gradient-to-br from-stone-100 to-amber-50 p-4">
          <p className="mb-3 text-sm font-semibold text-stone-700">미리보기</p>
          <div className="flex items-center gap-3 rounded-lg bg-white p-3 shadow-sm">
            {showsImage ? (
              <img src={logoInput} alt="logo preview" className="h-10 w-10 rounded-md border border-stone-200 object-cover" />
            ) : (
              <div className="flex h-10 w-10 items-center justify-center rounded-md bg-gradient-to-br from-amber-500 to-orange-600 text-sm font-bold text-white">
                {(logoInput || 'S').slice(0, 1).toUpperCase()}
              </div>
            )}
            <div>
              <p className="text-sm text-stone-500">Salon AI B2B</p>
              <p className="text-base font-semibold text-stone-900">{logoInput || '브랜드 텍스트 미입력'}</p>
            </div>
          </div>
        </section>
      </div>
    </div>
  );
}
