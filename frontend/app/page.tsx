import Link from 'next/link';

export default function HomePage() {
  return (
    <div className="space-y-8">
      <section className="overflow-hidden rounded-2xl border border-stone-200 bg-gradient-to-br from-stone-900 via-stone-800 to-orange-900 p-6 text-white md:p-10">
        <p className="text-xs uppercase tracking-[0.24em] text-amber-200">Salon AI Style Sheet</p>
        <h1 className="mt-3 max-w-3xl text-3xl font-bold leading-tight md:text-5xl">
          상담 전환율을 높이는
          <br />
          B2B 헤어/컬러 미리보기 플랫폼
        </h1>
        <p className="mt-4 max-w-2xl text-sm text-stone-200 md:text-base">
          매장별 브랜드, 태블릿 촬영 플로우, 키즈 안전정책, 과금/보관정책까지 운영 가능한 수준으로 통합합니다.
        </p>
        <div className="mt-6 flex flex-wrap gap-3">
          <Link href="/login" className="rounded-lg bg-white px-5 py-2.5 text-sm font-semibold text-stone-900 transition hover:bg-amber-50">
            로그인
          </Link>
          <Link href="/signup" className="rounded-lg border border-white/30 px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-white/10">
            회원사 등록
          </Link>
        </div>
      </section>

      <section className="grid gap-4 md:grid-cols-3">
        <article className="rounded-xl border border-stone-200 bg-white p-5 shadow-sm">
          <p className="text-xs font-semibold uppercase tracking-[0.18em] text-stone-500">Tablet Flow</p>
          <h2 className="mt-2 text-lg font-semibold text-stone-900">촬영부터 비교까지</h2>
          <p className="mt-2 text-sm text-stone-600">촬영/업로드 후 헤어-컬러 미리보기를 생성하고 A/B 비교로 빠르게 확정합니다.</p>
          <Link href="/tablet/capture" className="mt-4 inline-block text-sm font-semibold text-amber-700 hover:text-amber-800">
            태블릿 모드 시작 →
          </Link>
        </article>

        <article className="rounded-xl border border-stone-200 bg-white p-5 shadow-sm">
          <p className="text-xs font-semibold uppercase tracking-[0.18em] text-stone-500">Owner Console</p>
          <h2 className="mt-2 text-lg font-semibold text-stone-900">매장 운영 설정</h2>
          <p className="mt-2 text-sm text-stone-600">브랜드 로고/텍스트, 스타일/컬러 카탈로그, 직원 관리, 사용량/과금을 한 화면에서 관리합니다.</p>
          <Link href="/console/dashboard" className="mt-4 inline-block text-sm font-semibold text-amber-700 hover:text-amber-800">
            대시보드 열기 →
          </Link>
        </article>

        <article className="rounded-xl border border-stone-200 bg-white p-5 shadow-sm">
          <p className="text-xs font-semibold uppercase tracking-[0.18em] text-stone-500">Kids-safe Mode</p>
          <h2 className="mt-2 text-lg font-semibold text-stone-900">키즈 보호 정책 내장</h2>
          <p className="mt-2 text-sm text-stone-600">보호자 동의 필수, 짧은 보관 TTL, 공유 제한으로 아동 데이터 리스크를 줄입니다.</p>
          <Link href="/console/settings" className="mt-4 inline-block text-sm font-semibold text-amber-700 hover:text-amber-800">
            정책 확인 →
          </Link>
        </article>
      </section>

      <section className="rounded-2xl border border-stone-200 bg-white p-6 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="text-xs uppercase tracking-[0.2em] text-stone-500">Ready For Launch</p>
            <p className="mt-1 text-lg font-semibold text-stone-900">운영 배포 전 최종 점검이 가능한 상태입니다.</p>
          </div>
          <Link href="/login" className="rounded-lg bg-stone-900 px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-stone-700">
            운영 테스트 계속하기
          </Link>
        </div>
      </section>
    </div>
  );
}
