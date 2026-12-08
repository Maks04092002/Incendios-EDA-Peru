const configurada = import.meta.env?.VITE_API_URL?.trim();
const local = ['localhost', '127.0.0.1', '[::1]'].includes(window.location.hostname);
const base = configurada || (local ? 'http://127.0.0.1:8001' : null);
export async function api(path, token, options={}) {
  if (!base) throw new Error('La API no está configurada para este despliegue.');
  const headers = {...options.headers};
  if (token) headers.Authorization = `Bearer ${token}`;
  if (options.body) headers['Content-Type'] = 'application/json';
  const res = await fetch(base+path, {...options,headers});
  if (!res.ok) {
    let detail; try { detail=await res.json(); } catch { detail={}; }
    const error=new Error(typeof detail.detail==='string'?detail.detail:`Solicitud fallida (HTTP ${res.status})`);
    error.status=res.status; throw error;
  }
  return res;
}
export async function json(path,token,options) {return (await api(path,token,options)).json();}
