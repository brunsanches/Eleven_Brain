const BASE = import.meta.env.VITE_API_BASE || "/api";

async function req(path: string, init?: RequestInit) {
  const r = await fetch(BASE + path, { headers: { "Content-Type": "application/json" }, ...init });
  const data = await r.json();
  if (!r.ok) throw new Error(data.erro || `Erro ${r.status}`);
  return data;
}

export const api = {
  triagem: (body: any) => req("/triagem", { method: "POST", body: JSON.stringify(body) }),
  getTriagem: (id: string) => req(`/triagens/${id}`),
  historico: () => req("/triagens"),
  fonte: (id: string, triagem?: string) => req(`/fonte?id=${encodeURIComponent(id)}${triagem ? `&triagem=${triagem}` : ""}`),
  orientacoes: () => req("/orientacoes"),
  casos: () => req("/casos"),
  publicar: (id: string, versao: string) => req("/orientacoes/publicar", { method: "POST", body: JSON.stringify({ id, versao }) }),
  resetar: () => req("/orientacoes/resetar", { method: "POST", body: "{}" }),
};

export function fonteLabel(f: string) {
  if (f.startsWith("caso:")) return `Caso #${f.slice(5)}`;
  if (f.startsWith("orientacao:")) return f.slice(11).replace("@", " ");
  if (f === "relato") return "Relato do assistido";
  return f;
}

export function fmtData(d?: string) {
  if (!d) return "";
  const [y, m, dd] = d.slice(0, 10).split("-");
  return `${dd}/${m}/${y}`;
}
