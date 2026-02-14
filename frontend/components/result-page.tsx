'use client';

import { useEffect, useMemo, useRef, useState } from 'react';
import { useRouter } from 'next/navigation';

import { apiGet, apiPost } from '@/components/api';

type JobType = 'HAIR_GRID' | 'COLOR_GRID';
type Role = 'OWNER' | 'STAFF';
type ResultMode = 'hair' | 'color' | 'final';
type CustomerType = 'ADULT' | 'KIDS';

type FeatureFlags = {
  share_link: boolean;
  feedback: boolean;
  kids_mode: boolean;
};

type TenantSettings = {
  cta_label?: string;
  cta_url?: string | null;
  retention_selfie_hours: number;
  retention_result_hours: number;
  kids_retention_selfie_hours: number;
  kids_retention_result_hours: number;
  monthly_cap_amount?: number;
};

type BillingSummary = {
  base_fee: number;
  cap: number;
  usage_counts: {
    hair: number;
    color: number;
  };
  estimated_amount: number;
};

type VariantMeta = {
  tags?: string[];
  maintenance_level?: '쉬움' | '보통' | '어려움';
  retention_weeks?: number;
  combo?: string[];
  warnings?: string[];
};

type Variant = {
  id: string;
  slot_index: number;
  label: string;
  image_url: string;
  meta: VariantMeta;
};

type Props = {
  mode: ResultMode;
  role: Role;
  jobId: string;
  jobType: JobType;
  customerType: CustomerType;
  tenantId: string;
  token: string;
  tenantSettings: TenantSettings;
  billing: BillingSummary;
  variants: Variant[];
  jobMeta?: Record<string, unknown>;
  aiRecoReason?: string;
  featureFlags: FeatureFlags;
};

const copyByMode: Record<ResultMode, { header: string; subheader: string }> = {
  hair: {
    header: '추천 헤어 미리보기',
    subheader: '후보 2~3개를 비교해서 가장 마음에 드는 스타일을 골라보세요.',
  },
  color: {
    header: '전체 염색 컬러 미리보기',
    subheader: '선택한 헤어는 유지하고, 컬러만 바꿔서 비교합니다.',
  },
  final: {
    header: '최종 선택',
    subheader: '이 화면을 디자이너에게 보여주면 상담이 훨씬 빨라져요.',
  },
};

function formatKRW(value: number): string {
  return `KRW ${value.toLocaleString('ko-KR')}`;
}

function modeFromJobType(jobType: JobType): ResultMode {
  if (jobType === 'HAIR_GRID') return 'hair';
  return 'color';
}

export default function ResultPage(props: Props) {
  const { mode, role, jobId, jobType, customerType, tenantId, token, tenantSettings, billing, variants, jobMeta, aiRecoReason, featureFlags } = props;
  const router = useRouter();
  const [selectedId, setSelectedId] = useState<string | null>(variants[0]?.id ?? null);
  const [compareBucket, setCompareBucket] = useState<string[]>([]);
  const [finalSelectionId, setFinalSelectionId] = useState<string | null>(null);
  const [staffNote, setStaffNote] = useState('');
  const [noticeOpen, setNoticeOpen] = useState(false);
  const [beforeAfterOpen, setBeforeAfterOpen] = useState(false);
  const [abOpen, setAbOpen] = useState(false);
  const [originalImageUrl, setOriginalImageUrl] = useState<string | null>(null);
  const [recentCards, setRecentCards] = useState<Array<{ id: string; created_at: string; note_preview: string }>>([]);
  const viewedSent = useRef(false);

  useEffect(() => {
    setSelectedId((prev) => prev || variants[0]?.id || null);
  }, [variants]);

  const selectedVariant = useMemo(() => variants.find((v) => v.id === selectedId) ?? null, [selectedId, variants]);
  const abVariants = useMemo(() => variants.filter((v) => compareBucket.includes(v.id)).slice(0, 2), [compareBucket, variants]);

  const helperText = useMemo(() => {
    if (compareBucket.length === 0) return '마음에 드는 후보를 비교 담기로 2개 골라보세요.';
    if (compareBucket.length === 1) return '후보를 1개 더 담으면 A/B 비교가 가능합니다.';
    return 'A/B 비교에서 좌우 고정으로 더 쉽게 선택할 수 있어요.';
  }, [compareBucket.length]);

  const showCareGuide = Boolean(
    selectedVariant?.meta.maintenance_level ||
      selectedVariant?.meta.retention_weeks ||
      (selectedVariant?.meta.combo && selectedVariant.meta.combo.length > 0) ||
      (selectedVariant?.meta.warnings && selectedVariant.meta.warnings.length > 0)
  );

  const warning80 = billing.estimated_amount >= billing.cap * 0.8;
  const warningCap = billing.estimated_amount >= billing.cap;
  const showShare = featureFlags.share_link && !(featureFlags.kids_mode && customerType === 'KIDS');
  const selfieHours = customerType === 'KIDS' ? tenantSettings.kids_retention_selfie_hours : tenantSettings.retention_selfie_hours;
  const resultHours = customerType === 'KIDS' ? tenantSettings.kids_retention_result_hours : tenantSettings.retention_result_hours;

  function telemetry(event: string, payload: Record<string, unknown>) {
    void apiPost('/api/telemetry', { event, payload }, token).catch(() => {});
  }

  useEffect(() => {
    if (viewedSent.current) return;
    viewedSent.current = true;
    telemetry('result_viewed', { job_id: jobId, tenant_id: tenantId, type: jobType, customer_type: customerType });
  }, [jobId, jobType, tenantId, customerType]);

  function onSelect(variant: Variant) {
    setSelectedId(variant.id);
    telemetry('variant_selected', { job_id: jobId, variant_id: variant.id, slot_index: variant.slot_index });
  }

  function toggleCompareBucket() {
    if (!selectedVariant) return;
    setCompareBucket((prev) => {
      if (prev.includes(selectedVariant.id)) return prev.filter((id) => id !== selectedVariant.id);
      return [...prev, selectedVariant.id].slice(-4);
    });
  }

  async function openBeforeAfter() {
    if (!selectedVariant) return;
    telemetry('compare_opened', { mode: 'before_after', variant_ids: [selectedVariant.id] });
    if (!originalImageUrl) {
      const res = await apiGet(`/api/jobs/${jobId}/input-url`, token);
      setOriginalImageUrl(res.input_image_url || null);
    }
    setBeforeAfterOpen(true);
  }

  function openAB() {
    if (compareBucket.length < 2) return;
    telemetry('compare_opened', { mode: 'ab', variant_ids: compareBucket.slice(0, 2) });
    setAbOpen(true);
  }

  function setFinal() {
    if (!selectedVariant) return;
    setFinalSelectionId(selectedVariant.id);
    telemetry('final_set', { job_id: jobId, variant_id: selectedVariant.id });
  }

  async function saveConsultCard() {
    if (!finalSelectionId) return;
    await apiPost('/api/consult-cards', { job_id: jobId, variant_id: finalSelectionId, note: staffNote || null }, token);
    const cards = await apiGet('/api/consult-cards?limit=5', token);
    setRecentCards(cards.items || []);
  }

  function openCta() {
    if (!tenantSettings.cta_url) return;
    telemetry('cta_clicked', { tenant_id: tenantId, cta_url: tenantSettings.cta_url });
    window.open(tenantSettings.cta_url, '_blank');
  }

  async function regenerateSameInputs() {
    if (warningCap) return;
    const input = await apiGet(`/api/jobs/${jobId}/input-url`, token);
    if (jobType === 'HAIR_GRID') {
      const gender = String((jobMeta?.gender as string) || 'male');
      const res = await apiPost(
        '/api/jobs/hair-grid',
        {
          input_image_url: input.input_image_url,
          gender,
          customer_type: customerType,
          guardian_consent: customerType === 'KIDS' ? true : false,
        },
        token,
        { 'x-idempotency-key': `${jobId}-retry-same` }
      );
      telemetry('regenerate_clicked', { job_id: jobId, kind: 'same' });
      router.push(`/tablet/jobs/${res.job_id}`);
      return;
    }
    const selectedVariantId = String((jobMeta?.selected_variant_id as string) || selectedVariant?.id || '');
    if (!selectedVariantId) return;
    const res = await apiPost(
      '/api/jobs/color-grid',
      {
        input_image_url: input.input_image_url,
        selected_variant_id: selectedVariantId,
        customer_type: customerType,
        guardian_consent: customerType === 'KIDS' ? true : false,
      },
      token,
      { 'x-idempotency-key': `${jobId}-retry-same` }
    );
    telemetry('regenerate_clicked', { job_id: jobId, kind: 'same' });
    router.push(`/tablet/jobs/${res.job_id}`);
  }

  function goToCapture() {
    telemetry('regenerate_clicked', { job_id: jobId, kind: 'retake' });
    router.push('/tablet/capture');
  }

  function backToVariants() {
    telemetry('regenerate_clicked', { job_id: jobId, kind: 'reselect' });
    router.push(`/tablet/jobs/${jobId}`);
  }

  function startNewCustomer() {
    window.sessionStorage.setItem('customer_type', 'ADULT');
    window.sessionStorage.setItem('guardian_consent', 'false');
    router.push('/tablet/capture');
  }

  return (
    <div className="space-y-4 pb-28">
      <header className="rounded-xl bg-[var(--panel)] p-4 shadow-sm">
        <h2 className="text-2xl font-bold">{copyByMode[mode].header}</h2>
        <p className="mt-1 text-sm text-slate-700">{copyByMode[mode].subheader}</p>
      </header>

      <section className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {variants.map((variant) => {
          const selected = selectedId === variant.id;
          const inBucket = compareBucket.includes(variant.id);
          return (
            <button
              key={variant.id}
              onClick={() => onSelect(variant)}
              className={`rounded-xl border p-3 text-left ${selected ? 'border-black bg-amber-50' : 'border-slate-300 bg-white'}`}
            >
              {variant.image_url ? (
                <img src={variant.image_url} alt={variant.label} className="aspect-square w-full rounded object-cover" />
              ) : (
                <div className="aspect-square rounded bg-slate-100" />
              )}
              <div className="mt-2 flex items-center justify-between">
                <strong>{variant.label}</strong>
                {inBucket ? <span className="rounded bg-black px-2 py-0.5 text-xs text-white">비교담김</span> : null}
              </div>
            </button>
          );
        })}
      </section>

      <section className="rounded-xl bg-white p-4 shadow-sm">
        <h3 className="text-lg font-semibold">선택 요약</h3>
        <dl className="mt-2 grid gap-2 text-sm">
          <div className="flex justify-between"><dt>현재 단계</dt><dd>{jobType}</dd></div>
          <div className="flex justify-between"><dt>고객 유형</dt><dd>{customerType}</dd></div>
          <div className="flex justify-between"><dt>선택한 후보</dt><dd>{selectedVariant ? selectedVariant.label : '-'}</dd></div>
          <div className="flex justify-between"><dt>추천 포인트</dt><dd>{aiRecoReason || '-'}</dd></div>
        </dl>
        <div className="mt-3 flex flex-wrap gap-2">
          {(selectedVariant?.meta.tags ?? []).map((tag) => (
            <span key={tag} className="rounded-full bg-slate-100 px-3 py-1 text-xs">{tag}</span>
          ))}
        </div>
        <label className="mt-3 block text-sm font-medium">메모(직원용)</label>
        <textarea
          value={staffNote}
          onChange={(e) => setStaffNote(e.target.value)}
          placeholder="예) 앞머리 살짝 가볍게 / 컬은 과하지 않게 / 다운펌 같이"
          className="mt-1 min-h-20 w-full rounded border p-2"
        />
      </section>

      <section className="rounded-xl bg-white p-4 shadow-sm">
        <button className="flex w-full items-center justify-between" onClick={() => setNoticeOpen((v) => !v)}>
          <h3 className="text-lg font-semibold">미리보기 안내</h3>
          <span className="text-sm text-slate-500">{noticeOpen ? '접기' : '펼치기'}</span>
        </button>
        {noticeOpen ? (
          <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-slate-700">
            <li>이 결과는 상담용 AI 미리보기입니다. 실제 시술 결과와 100% 동일하지 않을 수 있어요.</li>
            <li>조명/각도/모발 상태(손상, 탈색, 곱슬)에 따라 표현이 달라질 수 있어요.</li>
            <li>최종 시술은 디자이너 상담 후 모발 상태에 맞게 조정됩니다.</li>
          </ul>
        ) : null}
      </section>

      <section className="rounded-xl bg-white p-4 shadow-sm">
        <h3 className="text-lg font-semibold">다음 단계</h3>
        <div className="mt-3 flex flex-wrap gap-2">
          <button onClick={openBeforeAfter} className="rounded bg-black px-4 py-2 text-white">디자이너에게 보여주기</button>
          <button onClick={saveConsultCard} disabled={!finalSelectionId} className="rounded border px-4 py-2 disabled:opacity-40">상담 카드 저장</button>
          <button onClick={openCta} disabled={!tenantSettings.cta_url} className="rounded border px-4 py-2 disabled:opacity-40">
            {tenantSettings.cta_label || '예약/상담'}
          </button>
          {showShare ? <button className="rounded border px-4 py-2">결과 링크 공유(옵션)</button> : null}
          <button onClick={startNewCustomer} className="rounded border px-4 py-2">새 고객 시작</button>
        </div>
      </section>

      {recentCards.length > 0 ? (
        <section className="rounded-xl bg-white p-4 shadow-sm">
          <h3 className="text-lg font-semibold">최근 상담 카드</h3>
          <ul className="mt-2 space-y-2 text-sm">
            {recentCards.map((card) => (
              <li key={card.id} className="rounded border p-2">
                <p className="font-medium">{new Date(card.created_at).toLocaleString('ko-KR')}</p>
                <p className="text-slate-600">{card.note_preview || '-'}</p>
              </li>
            ))}
          </ul>
        </section>
      ) : null}

      <section className="rounded-xl bg-white p-4 shadow-sm">
        <h3 className="text-lg font-semibold">다르게 보고 싶다면</h3>
        <div className="mt-2 space-y-2 text-sm">
          <button onClick={regenerateSameInputs} disabled={warningCap} className="w-full rounded border p-3 text-left disabled:opacity-40">
            <strong>같은 조건으로 한 번 더</strong>
            <p className="text-slate-600">랜덤성이 있어 결과가 조금 달라질 수 있어요.</p>
          </button>
          <button onClick={goToCapture} className="w-full rounded border p-3 text-left">
            <strong>사진 다시 촬영</strong>
            <p className="text-slate-600">정면/밝은 조명/안경·모자 제거 시 정확도가 올라가요.</p>
          </button>
          <button onClick={backToVariants} className="w-full rounded border p-3 text-left">
            <strong>후보 다시 선택</strong>
            <p className="text-slate-600">다른 후보 2~3개로 비교해보세요.</p>
          </button>
        </div>
      </section>

      {showCareGuide ? (
        <section className="rounded-xl bg-white p-4 shadow-sm">
          <h3 className="text-lg font-semibold">관리/시술 가이드(참고)</h3>
          <div className="mt-2 space-y-2 text-sm">
            {selectedVariant?.meta.maintenance_level ? <p>관리 난이도: {selectedVariant.meta.maintenance_level}</p> : null}
            {selectedVariant?.meta.retention_weeks ? <p>유지 기간(대략): {selectedVariant.meta.retention_weeks}주</p> : null}
            {(selectedVariant?.meta.combo ?? []).length > 0 ? <p>추천 시술 조합: {(selectedVariant?.meta.combo ?? []).join(' / ')}</p> : null}
            {(selectedVariant?.meta.warnings ?? []).length > 0 ? <p>주의: {(selectedVariant?.meta.warnings ?? []).join(' / ')}</p> : null}
          </div>
        </section>
      ) : null}

      <section className="rounded-xl bg-white p-4 shadow-sm">
        <h3 className="text-lg font-semibold">사진 보관 안내</h3>
        <p className="mt-2 text-sm text-slate-700">
          고객 사진은 기본 {selfieHours}시간, 결과 이미지는 {resultHours}시간 후 자동 삭제됩니다.
        </p>
      </section>

      {(role === 'OWNER' || role === 'STAFF') ? (
        <section className="rounded-xl bg-white p-4 shadow-sm">
          <h3 className="text-lg font-semibold">이번 달 사용량(매장용)</h3>
          <dl className="mt-2 grid gap-1 text-sm">
            <div className="flex justify-between"><dt>월 서버비</dt><dd>{formatKRW(billing.base_fee)}</dd></div>
            <div className="flex justify-between"><dt>헤어 생성</dt><dd>{billing.usage_counts.hair}</dd></div>
            <div className="flex justify-between"><dt>컬러 생성</dt><dd>{billing.usage_counts.color}</dd></div>
            <div className="flex justify-between"><dt>예상 청구액</dt><dd>{formatKRW(billing.estimated_amount)}</dd></div>
            <div className="flex justify-between"><dt>월 한도</dt><dd>{formatKRW(billing.cap)}</dd></div>
          </dl>
          {warning80 ? <p className="mt-2 rounded bg-amber-100 p-2 text-xs">월 한도의 80%에 도달했어요.</p> : null}
          {warningCap ? <p className="mt-2 rounded bg-red-100 p-2 text-xs">월 한도에 도달하여 추가 생성이 제한됩니다.</p> : null}
        </section>
      ) : null}

      <div className="fixed inset-x-0 bottom-0 border-t bg-white/95 p-3 backdrop-blur">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-2">
          <button onClick={openBeforeAfter} disabled={!selectedVariant} className="rounded border px-3 py-2 text-sm disabled:opacity-40">원본 비교</button>
          <button onClick={toggleCompareBucket} disabled={!selectedVariant} className="rounded border px-3 py-2 text-sm disabled:opacity-40">비교 담기</button>
          <button onClick={openAB} disabled={compareBucket.length < 2} className="rounded border px-3 py-2 text-sm disabled:opacity-40">A/B 비교</button>
          <button onClick={setFinal} disabled={!selectedVariant} className="rounded bg-black px-3 py-2 text-sm text-white disabled:opacity-40">이 스타일로 확정</button>
          <p className="ml-auto text-xs text-slate-600">{helperText}</p>
        </div>
      </div>

      {beforeAfterOpen && selectedVariant ? (
        <div className="fixed inset-0 z-40 flex items-center justify-center bg-black/70 p-4">
          <div className="w-full max-w-4xl rounded bg-white p-4">
            <div className="mb-3 flex items-center justify-between">
              <h4 className="font-semibold">원본 비교</h4>
              <button onClick={() => setBeforeAfterOpen(false)} className="rounded border px-2 py-1">닫기</button>
            </div>
            <div className="grid gap-3 sm:grid-cols-2">
              <div>
                <p className="mb-1 text-xs text-slate-500">원본</p>
                {originalImageUrl ? <img src={originalImageUrl} alt="before" className="aspect-square w-full rounded object-cover" /> : null}
              </div>
              <div>
                <p className="mb-1 text-xs text-slate-500">선택 결과</p>
                <img src={selectedVariant.image_url} alt="after" className="aspect-square w-full rounded object-cover" />
              </div>
            </div>
          </div>
        </div>
      ) : null}

      {abOpen && abVariants.length >= 2 ? (
        <div className="fixed inset-0 z-40 flex items-center justify-center bg-black/70 p-4">
          <div className="w-full max-w-4xl rounded bg-white p-4">
            <div className="mb-3 flex items-center justify-between">
              <h4 className="font-semibold">A/B 비교</h4>
              <button onClick={() => setAbOpen(false)} className="rounded border px-2 py-1">닫기</button>
            </div>
            <div className="grid gap-3 sm:grid-cols-2">
              <div>
                <p className="mb-1 text-xs text-slate-500">A</p>
                <img src={abVariants[0].image_url} alt={abVariants[0].label} className="aspect-square w-full rounded object-cover" />
              </div>
              <div>
                <p className="mb-1 text-xs text-slate-500">B</p>
                <img src={abVariants[1].image_url} alt={abVariants[1].label} className="aspect-square w-full rounded object-cover" />
              </div>
            </div>
          </div>
        </div>
      ) : null}
    </div>
  );
}

export { modeFromJobType };
export type { BillingSummary, FeatureFlags, TenantSettings, Variant };
