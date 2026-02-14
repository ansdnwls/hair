import './globals.css';
import type { ReactNode } from 'react';
import TenantHeader from '@/components/tenant-header';

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="ko">
      <body>
        <main className="mx-auto max-w-6xl p-5 md:p-8">
          <TenantHeader />
          <section className="rounded-2xl bg-white/80 p-4 shadow-sm ring-1 ring-stone-200/80 md:p-6">{children}</section>
        </main>
      </body>
    </html>
  );
}
