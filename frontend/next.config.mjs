/** @type {import('next').NextConfig} */
const nextConfig = {
  ...(process.env.STANDALONE === '1' ? {output: 'standalone',images:{unoptimized:true}} : {}),
  ...(process.env.DD_LOW_MEMORY === '1' ? {experimental:{cpus:1}} : {}),
  reactStrictMode: true,
  poweredByHeader: false,
  async headers() {
    const api = new URL(process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000').origin;
    const policy = [
      "default-src 'self'", "base-uri 'self'", "frame-ancestors 'none'", "object-src 'none'",
      "form-action 'self'", "img-src 'self' data: blob:", "font-src 'self' data:",
      "connect-src 'self' " + api + (process.env.NODE_ENV === 'development' ? ' ws: wss:' : ''),
      "style-src 'self' 'unsafe-inline'",
      "script-src 'self' 'unsafe-inline'" + (process.env.NODE_ENV === 'development' ? " 'unsafe-eval'" : ''),
    ].join('; ');
    return [{ source: '/:path*', headers: [
      { key: 'Content-Security-Policy', value: policy },
      { key: 'Referrer-Policy', value: 'strict-origin-when-cross-origin' },
      { key: 'X-Content-Type-Options', value: 'nosniff' },
    ] }];
  },
  distDir: process.env.NEXT_DIST_DIR || '.next',
  webpack: (config, { dev }) => {
    if (dev) {
      config.cache = false;
    }
    return config;
  },
};
export default nextConfig;
