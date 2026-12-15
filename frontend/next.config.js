module.exports = {
  devIndicators: false,
  async rewrites() {
    const origin = process.env.HYDROSITE_API_ORIGIN || 'http://127.0.0.1:8000';
    return [{
      source: '/api/v1/:path*',
      destination: `${origin}/api/v1/:path*`,
    }];
  },
};
