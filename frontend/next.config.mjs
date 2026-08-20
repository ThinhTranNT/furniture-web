import createNextIntlPlugin from 'next-intl/plugin';

const withNextIntl = createNextIntlPlugin('./i18n/request.ts');
const mediaUrl = 'https://media.goldenocean-interior.com';

/** @type {import('next').NextConfig} */
const nextConfig = {
  output: "standalone",
  poweredByHeader: false,
  async rewrites() {
    return [{ source: "/media/products/:path*", destination: `${mediaUrl}/media/products/:path*` }];
  },
  images: {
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
        protocol: "https",
        hostname: "media.goldenocean-interior.com",
        pathname: "/media/products/**",
      },
    ],
  },
};

export default withNextIntl(nextConfig);
