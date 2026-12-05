import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { api, setUsuarioAtual } from "./api";

type Ctx = { eu: any; permissoes: string[]; usuarios: any[]; trocar: (id: string) => void; pode: (p: string) => boolean; recarregar: () => void };
const C = createContext<Ctx>({ eu: null, permissoes: [], usuarios: [], trocar: () => {}, pode: () => false, recarregar: () => {} });
export const useUsuario = () => useContext(C);

export function UsuarioProvider({ children }: { children: ReactNode }) {
  const [id, setId] = useState(localStorage.getItem("usuario") || "u-lucas");
  const [d, setD] = useState<any>({ usuario: null, permissoes: [], usuarios: [] });
  const carregar = () => { setUsuarioAtual(id); api.eu().then(setD).catch(() => {}); };
  useEffect(carregar, [id]);
  const trocar = (n: string) => { localStorage.setItem("usuario", n); setId(n); };
  return (
    <C.Provider value={{ eu: d.usuario, permissoes: d.permissoes, usuarios: d.usuarios, trocar, pode: (p) => d.permissoes.includes(p), recarregar: carregar }}>
      {children}
    </C.Provider>
  );
}
