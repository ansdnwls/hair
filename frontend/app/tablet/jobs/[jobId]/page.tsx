'use client';

import { useEffect, useMemo, useState } from 'react';
import { useParams } from 'next/navigation';

import { apiGet } from '@/components/api';
import ResultPage, { modeFromJobType } from '@/components/result-page';

type JobResponse = {
  id: string;
  status: 'QUEUED' | 'RUNNING' | 'SUCCEEDED' | 'FAILED';
  type: 'HAIR_GRID' | 'COLOR_GRID';
  customer_type?: 'ADULT' | 'KIDS';
  guardian_consent?: boolean;
  progress?: number;
  meta?: Record<string, unknown>;
  reason?: string;
  variants: Array<{
    id: string;
    slot_index: number;
    image_url: string;
    label: string;
    meta?: Record<string, unknown>;
  }>;
};

export default function JobResultPage() {
  const params = useParams<{ jobId: string }>();
  const jobId = params.jobId;

  const [token, setToken] = useState<string>('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string>('');

  const [me, setMe] = useState<any>(null);
  const [job, setJob] = useState<JobResponse | null>(null);
  const [settings, setSettings] = useState<any>(null);
  const [billing, setBilling] = useState<any>(null);

  const polling = useMemo(() => {
    if (!job) return true;
    if (job.status === 'FAILED') return false;
    if (job.status === 'SUCCEEDED' && job.variants.length > 0) return false;
    return true;
  }, [job]);

  useEffect(() => {
    const jwt = window.localStorage.getItem('jwt') || '';
    setToken(jwt);
  }, []);

  useEffect(() => {
    if (!token || !jobId) return;

    let mounted = true;
    let timer: ReturnType<typeof setTimeout> | null = null;

    async function fetchAll() {
      try {
        const meRes = await apiGet('/api/auth/me', token);
        const [jobRes, settingsRes, billingRes] = await Promise.all([
          apiGet(`/api/jobs/${jobId}`, token),
          apiGet('/api/tenant/settings', token),
          apiGet('/api/billing/summary', token),
        ]);

        if (!mounted) return;
        setMe(meRes);
        setJob(jobRes);
        setSettings(settingsRes);
        setBilling(billingRes);
        setError('');
      } catch (err) {
        if (!mounted) return;
        setError(err instanceof Error ? err.message : 'failed_to_fetch');
      } finally {
        if (mounted) setLoading(false);
      }
    }

    fetchAll().then(() => {
      if (mounted && polling) {
        timer = setTimeout(fetchAll, 2000);
      }
    });

    return () => {
      mounted = false;
      if (timer) clearTimeout(timer);
    };
  }, [token, jobId, polling]);

  if (!token) return <div className="rounded bg-white p-4">로그인이 필요합니다.</div>;
  if (loading) return <div className="rounded bg-white p-4">결과를 불러오는 중입니다...</div>;
  if (error) return <div className="rounded bg-white p-4 text-red-600">{error}</div>;
  if (!job || !settings || !billing || !me) return <div className="rounded bg-white p-4">데이터가 없습니다.</div>;

  if (job.status === 'FAILED') {
    return (
      <div className="space-y-3 rounded bg-white p-4">
        <h2 className="text-xl font-bold">결과 생성 안내</h2>
        <p className="text-sm text-slate-600">다시 촬영하거나 같은 조건으로 다시 생성해보세요.</p>
        <p className="text-xs text-slate-500">사유: {job.reason || 'generation_failed'}</p>
        <div className="flex gap-2">
          <a href="/tablet/capture" className="rounded border px-3 py-2">사진 다시 촬영</a>
          <a href={`/tablet/jobs/${jobId}`} className="rounded border px-3 py-2">다시 시도</a>
        </div>
      </div>
    );
  }

  if (polling) {
    return (
      <div className="space-y-2 rounded bg-white p-4">
        <h2 className="text-xl font-bold">결과 처리 중</h2>
        <p className="text-sm text-slate-600">생성이 완료되면 자동으로 결과가 표시됩니다.</p>
        <p className="text-sm text-slate-600">진행률: {job.progress ?? 0}%</p>
      </div>
    );
  }

  return (
    <ResultPage
      mode={modeFromJobType(job.type)}
      role={me.role}
      jobId={job.id}
      jobType={job.type}
      customerType={job.customer_type || 'ADULT'}
      tenantId={me.tenant.id}
      token={token}
      tenantSettings={{
        cta_label: settings.cta_label,
        cta_url: settings.cta_url,
        retention_selfie_hours: settings.retention_selfie_hours,
        retention_result_hours: settings.retention_result_hours,
        kids_retention_selfie_hours: settings.kids_retention_selfie_hours,
        kids_retention_result_hours: settings.kids_retention_result_hours,
        monthly_cap_amount: settings.monthly_cap_amount,
      }}
      billing={{
        base_fee: billing.base_fee,
        cap: billing.cap,
        usage_counts: {
          hair: billing.usage_counts.hair,
          color: billing.usage_counts.color,
        },
        estimated_amount: billing.estimated_amount,
      }}
      variants={job.variants.map((v) => ({
        id: v.id,
        slot_index: v.slot_index,
        image_url: v.image_url,
        label: v.label || `#${v.slot_index}`,
        meta: {
          tags: Array.isArray(v.meta?.tags) ? (v.meta?.tags as string[]) : [],
          maintenance_level: (v.meta?.maintenance_level as '쉬움' | '보통' | '어려움' | undefined) || undefined,
          retention_weeks: typeof v.meta?.retention_weeks === 'number' ? (v.meta?.retention_weeks as number) : undefined,
          combo: Array.isArray(v.meta?.combo) ? (v.meta?.combo as string[]) : [],
          warnings: Array.isArray(v.meta?.warnings) ? (v.meta?.warnings as string[]) : [],
        },
      }))}
      jobMeta={job.meta || {}}
      aiRecoReason={typeof job.meta?.ai_reco_reason === 'string' ? (job.meta.ai_reco_reason as string) : undefined}
      featureFlags={{ share_link: false, feedback: false, kids_mode: true }}
    />
  );
}
