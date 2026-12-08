const valor = process.env.VITE_API_URL?.trim();
let destino;
try {
  destino = new URL(valor);
} catch {
  console.error('Configure VITE_API_URL con el origen HTTPS público de la API.');
  process.exit(1);
}

const hostname = destino.hostname.toLowerCase();
if (destino.protocol !== 'https:' || valor !== destino.origin ||
    destino.username || destino.password ||
    hostname === 'localhost' || hostname === '127.0.0.1' ||
    hostname.endsWith('.invalid') || hostname.endsWith('.example') ||
    hostname.endsWith('.test')) {
  console.error('VITE_API_URL debe ser un origen HTTPS real, sin ruta ni barra final.');
  process.exit(1);
}

console.log(`Destino público de la API: ${destino.origin}`);
