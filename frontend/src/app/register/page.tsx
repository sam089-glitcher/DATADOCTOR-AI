'use client';

import { useEffect } from 'react';
import { useRouter } from 'next/navigation';

export default function RegisterRedirectPage() {
  const router = useRouter();
  useEffect(() => {
    router.replace('/auth?mode=register');
  }, [router]);
  return <div className="min-h-screen bg-canvas" />;
}
