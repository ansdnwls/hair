'use client';

import { ChangeEvent, useEffect, useMemo, useState } from 'react';
import { useRouter } from 'next/navigation';

import { apiPost } from '@/components/api';

type CustomerType = 'ADULT' | 'KIDS';
type Gender = 'male' | 'female';

export default function CapturePage() {
  const router = useRouter();
  const [customerType, setCustomerType] = useState<CustomerType>('ADULT');
  const [guardianConsent, setGuardianConsent] = useState(false);
  const [gender, setGender] = useState<Gender>('male');
  const [file, setFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  const token = useMemo(() => {
    if (typeof window === 'undefined') return '';
    return window.localStorage.getItem('jwt') || '';
  }, []);

  const isKids = customerType === 'KIDS';
  const canSubmit = Boolean(file) && (!isKids || guardianConsent);

  useEffect(() => {
    const savedType = window.sessionStorage.getItem('customer_type');
    const savedConsent = window.sessionStorage.getItem('guardian_consent');

    if (savedType === 'ADULT' || savedType === 'KIDS') setCustomerType(savedType);
    if (savedConsent === 'true') setGuardianConsent(true);
  }, []);

  useEffect(() => {
    window.sessionStorage.setItem('customer_type', customerType);
    window.sessionStorage.setItem('guardian_consent', String(guardianConsent));
  }, [customerType, guardianConsent]);

  useEffect(() => {
    if (!file) {
      setPreviewUrl('');
      return;
    }

    const objectUrl = URL.createObjectURL(file);
    setPreviewUrl(objectUrl);
    return () => URL.revokeObjectURL(objectUrl);
  }, [file]);

  function onPickFile(e: ChangeEvent<HTMLInputElement>) {
    const picked = e.target.files?.[0] || null;
    setFile(picked);
  }

  function startNewCustomer() {
    setCustomerType('ADULT');
    setGuardianConsent(false);
    setGender('male');
    setFile(null);
    setError('');
    window.sessionStorage.setItem('customer_type', 'ADULT');
    window.sessionStorage.setItem('guardian_consent', 'false');
  }

  async function submitHairJob() {
    if (!token) {
      router.push('/login?returnUrl=%2Ftablet%2Fcapture');
      return;
    }

    if (!file || !canSubmit) return;

    setSubmitting(true);
    setError('');

    try {
      const contentType = file.type || 'image/jpeg';
      const presign = await apiPost('/api/uploads/presign', { content_type: contentType }, token);

      const uploadResponse = await fetch(presign.upload_url, {
        method: 'PUT',
        headers: { 'Content-Type': contentType },
        body: file,
      });

      if (!uploadResponse.ok) {
        throw new Error(`upload_failed_${uploadResponse.status}`);
      }

      const job = await apiPost(
        '/api/jobs/hair-grid',
        {
          input_image_url: presign.file_url,
          gender,
          customer_type: customerType,
          guardian_consent: isKids ? guardianConsent : false,
        },
        token
      );

      router.push(`/tablet/jobs/${job.job_id}`);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'create_job_failed');
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="space-y-4">
      <h2 className="text-2xl font-bold">Capture/Upload</h2>

      <section className="rounded-xl bg-white p-4 shadow-sm">
        <label className="mb-2 block text-sm font-semibold">Customer Type</label>
        <div className="flex gap-2">
          <button
            className={`rounded border px-3 py-2 ${customerType === 'ADULT' ? 'bg-black text-white' : ''}`}
            onClick={() => {
              setCustomerType('ADULT');
              setGuardianConsent(false);
            }}
          >
            Adult
          </button>
          <button
            className={`rounded border px-3 py-2 ${customerType === 'KIDS' ? 'bg-black text-white' : ''}`}
            onClick={() => setCustomerType('KIDS')}
          >
            Kids (Guardian Consent)
          </button>
        </div>
      </section>

      {isKids ? (
        <section className="rounded-xl bg-white p-4 shadow-sm">
          <label className="flex items-start gap-2 text-sm">
            <input
              type="checkbox"
              checked={guardianConsent}
              onChange={(e) => setGuardianConsent(e.target.checked)}
              className="mt-1"
            />
            <span>
              I confirm guardian consent for temporary processing of this child photo for AI consultation preview.
            </span>
          </label>
          {!guardianConsent ? <p className="mt-2 text-xs text-red-600">Guardian consent is required for kids mode.</p> : null}
        </section>
      ) : null}

      <section className="rounded-xl bg-white p-4 shadow-sm">
        <label className="mb-2 block text-sm font-semibold">Preset</label>
        <div className="flex gap-2">
          <button className={`rounded border px-3 py-2 ${gender === 'male' ? 'bg-black text-white' : ''}`} onClick={() => setGender('male')}>
            Male
          </button>
          <button className={`rounded border px-3 py-2 ${gender === 'female' ? 'bg-black text-white' : ''}`} onClick={() => setGender('female')}>
            Female
          </button>
        </div>
      </section>

      <section className="rounded-xl bg-white p-4 shadow-sm">
        <label className="mb-2 block text-sm font-semibold">Upload Photo</label>
        <input type="file" accept="image/*" onChange={onPickFile} />
        {previewUrl ? <img src={previewUrl} alt="preview" className="mt-3 h-40 w-40 rounded object-cover" /> : null}
      </section>

      <section className="rounded-xl bg-white p-4 shadow-sm">
        <p className="text-sm text-slate-700">Selected customer type and consent values are included automatically in the job request.</p>
        {error ? <p className="mt-2 text-xs text-red-600">{error}</p> : null}
        <div className="mt-3 flex gap-2">
          <button onClick={startNewCustomer} className="rounded border px-4 py-2">
            Start New Customer
          </button>
          <button
            onClick={submitHairJob}
            disabled={!canSubmit || submitting}
            className="rounded bg-black px-4 py-2 text-white disabled:opacity-40"
          >
            {submitting ? 'Generating...' : 'Generate Hair Preview'}
          </button>
        </div>
      </section>
    </div>
  );
}
