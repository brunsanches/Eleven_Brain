import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { api, setToken } from "./api";

type Ctx = { eu: any; permissoes: string[]; estagiarios: any[]; modoIa: string; pode: (p: string) => boolean;
  entrar: (u: string, s: string) => Promise<void>; sair: () => void; pronto: boolean };
const C = createContext<Ctx>(null as any);
export const useAuth = () => useContext(C);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [d, setD] = useState<any>(null);
  const [pronto, setPronto] = useState(false);
  const carregar = () => api.eu().then(setD).catch(() => setD(null)).finally(() => setPronto(true));
  useEffect(() => {
    if (localStorage.getItem("token")) carregar(); else setPronto(true);
    const h = () => setD(null);
    window.addEventListener("sessao-expirada", h);
    return () => window.removeEventListener("sessao-expirada", h);
  }, []);
  const entrar = async (u: string, s: string) => { const r = await api.login(u, s); setToken(r.token); await carregar(); };
  const sair = () => { setToken(""); setD(null); };
  return (
    <C.Provider value={{ eu: d?.usuario, permissoes: d?.permissoes || [], estagiarios: d?.estagiarios || [], modoIa: d?.modo_ia || "",
      pode: (p) => (d?.permissoes || []).includes(p), entrar, sair, pronto }}>
      {children}
    </C.Provider>
  );
}
