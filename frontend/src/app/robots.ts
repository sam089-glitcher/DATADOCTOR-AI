import type { MetadataRoute } from 'next';

export default function robots(): MetadataRoute.Robots {
  const site = process.env.NEXT_PUBLIC_SITE_URL || 'https://datadoctor-ai-seven.vercel.app';
  return { rules: { userAgent: '*', allow: '/$', disallow: '/' }, sitemap: new URL('/sitemap.xml', site).href };
}
