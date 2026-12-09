import Link from "next/link";

export default function NotFound() {
  return (
    <div className="mx-auto max-w-xl px-4 py-24 text-center">
      <p className="text-sm font-semibold text-brand">404</p>
      <h1 className="mt-2 text-3xl font-bold">Page not found</h1>
      <p className="mt-3 text-muted">The page you are looking for does not exist or has moved.</p>
      <Link href="/" className="mt-6 inline-block rounded-lg bg-brand px-4 py-2 text-sm font-semibold text-white dark:text-[#0b0e17]">
        Go to the checker
      </Link>
    </div>
  );
}
