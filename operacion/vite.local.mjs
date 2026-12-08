const origenBackend = Number(process.env.RC4_PORT_API || '38584');
export default {
  preview: {
    host: '127.0.0.1',
    port: Number(process.env.RC4_PORT_WEB || '38811'),
    strictPort: true,
    headers: { 'Referrer-Policy': 'strict-origin-when-cross-origin', 'X-Content-Type-Options': 'nosniff' },
    proxy: { '/api': { target: 'http://127.0.0.1:' + origenBackend } },
  },
};
