import { useEffect, useState } from "react";
import { Users, ShieldCheck, Scale, Trash2, Plus, Lock } from "lucide-react";
import { api } from "../api";
import { useAuth } from "../auth";

export default function Gestao() {
  const { pode } = useAuth();
  const [cfg, setCfg] = useState<any>(null);
  const [aba, setAba] = useState("colab");
  const [erro, setErro] = useState("");
  const VZ = { nome: "", login: "", senha: "", classificacao: "", perfil: "Estagiário" };
  const [novo, setNovo] = useState({ ...VZ });
  const [novoPerfil, setNovoPerfil] = useState("");
  const admin = pode("gerir_usuarios");
  useEffect(() => { api.gestao().then(setCfg).catch((e) => setErro(e.message)); }, []);
  const post = async (rota: string, body: any) => {
    setErro("");
    try { setCfg(await api.gestaoPost(rota, body)); } catch (e: any) { setErro(e.message); }
  };
  if (!cfg) return <div className="text-slate-500">{erro || "Carregando…"}</div>;
  const perms = Object.entries(cfg.catalogo_permissoes) as [string, string][];
  const tabs = [{ id: "colab", l: "Colaboradores", i: Users }, { id: "perfis", l: "Perfis e permissões", i: ShieldCheck }, { id: "eleg", l: "Elegibilidade", i: Scale }];
  return (
    <div>
      <h1 className="text-3xl font-bold">Gestão</h1>
      <p className="text-slate-700 mt-2">Colaboradores do DJ, perfis de acesso e permissões no sistema.</p>
      {!admin && <div className="mt-4 text-sm bg-amber-50 border border-amber-200 text-amber-800 rounded-lg p-3 flex gap-2"><Lock className="w-4 h-4 mt-0.5" />Somente leitura: seu perfil não tem a permissão “Gerir colaboradores, perfis e permissões”.</div>}
      {erro && <div className="mt-4 text-sm text-rose-700 bg-rose-50 rounded-lg p-3">{erro}</div>}
      <div className="flex gap-2 mt-6 border-b border-slate-200">
        {tabs.map((t) => <button key={t.id} onClick={() => setAba(t.id)} className={`flex items-center gap-2 px-4 py-2 text-sm -mb-px border-b-2 ${aba === t.id ? "border-brand-600 text-brand-700 font-medium" : "border-transparent text-slate-600"}`}><t.i className="w-4 h-4" />{t.l}</button>)}
      </div>

      {aba === "colab" && (
        <div className="card mt-5 overflow-hidden">
          <table className="w-full text-sm">
            <thead className="bg-slate-50 text-slate-500 text-xs"><tr><th className="text-left p-3">Nome</th><th className="text-left p-3">Login</th><th className="text-left p-3">Classificação</th><th className="text-left p-3">Perfil</th><th className="p-3">Ativo</th><th></th></tr></thead>
            <tbody className="divide-y">
              {cfg.usuarios.map((u: any) => (
                <tr key={u.id}>
                  <td className="p-3 font-medium">{u.nome}</td><td className="p-3 text-slate-600 font-mono text-xs">{u.login}</td><td className="p-3 text-xs text-slate-600">{u.classificacao}</td>
                  <td className="p-3"><select disabled={!admin} value={u.perfil} onChange={(e) => post("usuarios", { ...u, perfil: e.target.value })} className="border border-slate-200 rounded-md px-2 py-1 bg-white">
                    {Object.keys(cfg.perfis).map((p) => <option key={p}>{p}</option>)}</select></td>
                  <td className="p-3 text-center"><input type="checkbox" disabled={!admin} checked={u.ativo !== false} onChange={(e) => post("usuarios", { ...u, ativo: e.target.checked })} /></td>
                  <td className="p-3 text-right">{admin && <button onClick={() => post("usuarios/remover", { id: u.id })} className="text-slate-400 hover:text-rose-600"><Trash2 className="w-4 h-4" /></button>}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {admin && (
            <div className="p-3 bg-slate-50 flex gap-2 flex-wrap">
              <input value={novo.nome} onChange={(e) => setNovo({ ...novo, nome: e.target.value })} placeholder="Nome" className="flex-1 border border-slate-200 rounded-md px-3 py-2 text-sm" />
              <input value={novo.login} onChange={(e) => setNovo({ ...novo, login: e.target.value })} placeholder="Login" className="w-28 border border-slate-200 rounded-md px-3 py-2 text-sm" />
              <input type="password" value={novo.senha} onChange={(e) => setNovo({ ...novo, senha: e.target.value })} placeholder="Senha inicial" className="w-28 border border-slate-200 rounded-md px-3 py-2 text-sm" />
              <input value={novo.classificacao} onChange={(e) => setNovo({ ...novo, classificacao: e.target.value })} placeholder="Ano · área" className="w-28 border border-slate-200 rounded-md px-3 py-2 text-sm" />
              <select value={novo.perfil} onChange={(e) => setNovo({ ...novo, perfil: e.target.value })} className="border border-slate-200 rounded-md px-2 text-sm bg-white">{Object.keys(cfg.perfis).map((p) => <option key={p}>{p}</option>)}</select>
              <button onClick={() => { post("usuarios", novo); setNovo({ ...VZ }); }} className="btn"><Plus className="w-4 h-4" />Adicionar</button>
            </div>
          )}
        </div>
      )}

      {aba === "perfis" && (
        <div className="card mt-5 overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-slate-50 text-slate-500 text-xs"><tr><th className="text-left p-3">Perfil</th>{perms.map(([k, v]) => <th key={k} className="p-3 font-medium max-w-[110px]" title={v}>{v.split(" ")[0]} {v.split(" ")[1]}…</th>)}<th></th></tr></thead>
            <tbody className="divide-y">
              {Object.entries(cfg.perfis).map(([nome, ps]: any) => (
                <tr key={nome}>
                  <td className="p-3 font-medium">{nome}</td>
                  {perms.map(([k]) => <td key={k} className="p-3 text-center"><input type="checkbox" disabled={!admin} checked={ps.includes(k)}
                    onChange={(e) => post("perfis", { nome, permissoes: e.target.checked ? [...ps, k] : ps.filter((x: string) => x !== k) })} /></td>)}
                  <td className="p-3">{admin && nome !== "Administrador" && <button onClick={() => post("perfis/remover", { nome })} className="text-slate-400 hover:text-rose-600"><Trash2 className="w-4 h-4" /></button>}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <div className="p-3 text-xs text-slate-500 border-t">{perms.map(([k, v]) => <div key={k}><b>{v.split(" ")[0]} {v.split(" ")[1]}</b>: {v}</div>)}</div>
          {admin && <div className="p-3 bg-slate-50 flex gap-2"><input value={novoPerfil} onChange={(e) => setNovoPerfil(e.target.value)} placeholder="Novo perfil (ex.: Analista de processos sênior)" className="flex-1 border border-slate-200 rounded-md px-3 py-2 text-sm" />
            <button onClick={() => { post("perfis", { nome: novoPerfil, permissoes: ["visualizar"] }); setNovoPerfil(""); }} className="btn"><Plus className="w-4 h-4" />Criar perfil</button></div>}
        </div>
      )}

      {aba === "eleg" && (
        <div className="card mt-5 p-5 text-sm">
          <div className="font-medium">Critério de renda para atendimento pelo DJ</div>
          <div className="text-slate-500 text-xs mt-1">Usado no passo “Confirmar elegibilidade” da triagem. Ajuste conforme a regra vigente do DJ.</div>
          <div className="flex items-center gap-2 mt-3">Renda familiar até
            <input type="number" disabled={!admin} defaultValue={cfg.elegibilidade?.renda_familiar_max_sm} onBlur={(e) => post("elegibilidade", { renda_familiar_max_sm: e.target.value })} className="w-20 border border-slate-200 rounded-md px-2 py-1" /> salários mínimos</div>
        </div>
      )}
    </div>
  );
}
