import Link from 'next/link';

export default function HomePage() {
  return (
    <div className="space-y-6">
      <h1 className="text-3xl font-bold">Salon AI Style Sheet (B2B)</h1>
      <p>MVP console and tablet flows are scaffolded.</p>
      <div className="grid grid-cols-2 gap-3">
        <Link href="/signup" className="rounded bg-black px-4 py-2 text-white">Tenant Sign-up</Link>
        <Link href="/login" className="rounded bg-black px-4 py-2 text-white">Login</Link>
        <Link href="/console/dashboard" className="rounded bg-black px-4 py-2 text-white">Owner Console</Link>
        <Link href="/tablet/capture" className="rounded bg-black px-4 py-2 text-white">Tablet Mode</Link>
      </div>
    </div>
  );
}
