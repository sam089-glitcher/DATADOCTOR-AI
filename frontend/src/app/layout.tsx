import './globals.css';
import type { Metadata } from 'next';
import './fonts/plus-jakarta-sans.css';
import './fonts/space-grotesk.css';
import { WorkspaceProvider } from '@/context/workspace-context';

export const metadata: Metadata = {
  title: 'DataDoctor AI | Data quality and PostgreSQL monitoring',
  metadataBase: new URL(process.env.NEXT_PUBLIC_SITE_URL || 'https://datadoctor-ai-seven.vercel.app'),
  openGraph: {
    title: 'DataDoctor AI | Data quality and PostgreSQL monitoring',
    description: 'Investigate data changes and compare machine learning results.',
    images: ['/images/hero-data-sculpture.jpg'],
  },
  description:
    'Analyze data quality, detect class imbalance and bias, train real ML models, and build reversible optimization pipelines.',
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-canvas text-ink antialiased">
        <WorkspaceProvider>{children}</WorkspaceProvider>
      </body>
    </html>
  );
}
