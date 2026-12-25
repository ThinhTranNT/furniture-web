import createNextIntlPlugin from 'next-intl/plugin';

const withNextIntl = createNextIntlPlugin('./i18n/request.ts');

export function parseMediaOrigin(value) {
  const origin = value || 'http://localhost:8000';
  const url = new URL(origin);
  if (!['http:', 'https:'].includes(url.protocol) || origin !== url.origin) {
    throw new Error('MEDIA_PUBLIC_BASE_URL must be an HTTP(S) origin in canonical form without a trailing slash, path, query, or fragment');
  }
  return url;
}

const mediaUrl = parseMediaOrigin(process.env.MEDIA_PUBLIC_BASE_URL);

/** @type {import('next').NextConfig} */
export const nextConfig = {
  output: "standalone",
  poweredByHeader: false,
  // sharp loads its image library at run time, so the build cannot see it needs copying.
  // Without it the server silently sends every photo at full size.
  outputFileTracingIncludes: { "/*": ["./node_modules/@img/**/*"] },
  async rewrites() {
    return [{ source: "/media/products/:path*", destination: `${mediaUrl.origin}/media/products/:path*` }];
  },
  images: {
    unoptimized: ['localhost', '127.0.0.1', '[::1]'].includes(mediaUrl.hostname),
    remotePatterns: [
      {
        protocol: "https",
        hostname: "images.unsplash.com",
      },
      {
        protocol: "https",
        hostname: "static.wixstatic.com",
      },
      {
        protocol: mediaUrl.protocol.slice(0, -1),
        hostname: mediaUrl.hostname,
        ...(mediaUrl.port ? { port: mediaUrl.port } : {}),
        pathname: "/media/products/**",
      },
    ],
  },
};

export default withNextIntl(nextConfig);
