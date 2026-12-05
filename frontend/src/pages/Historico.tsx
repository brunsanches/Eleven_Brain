import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { FileText, ChevronRight, Search } from "lucide-react";
import { api, fmtData } from "../api";
import { useAuth } from "../auth";
import { SituacaoBadge } from "../components/ui";

export default function Historico() {
  const { estagiarios } = useAuth();
  const [cat, setCat] = useState<any>(null);
  const [rows, setRows] = useState<any[] | null>(null);
  const [f, setF] = useState<Record<string, string>>({ q: "", area: "", tipo_demanda: "", situacao: "", resultado: "", responsavel: "" });
  useEffect(() => { api.catalogo().then(setCat); }, []);
  useEffect(() => { const h = setTimeout(() => api.casos(f).then(setRows), 250); return () => clearTimeout(h); }, [f]);
  const sel = "border border-slate-200 rounded-lg px-2 py-1.5 text-sm bg-white";
  return (
    <div>
      <h1 className="text-3xl font-bold">Histórico de demandas</h1>
      <p className="text-slate-700 mt-2">Casos registrados (Law Office simulado + cadastros no Eleven Brain).</p>
      <div className="card p-3 mt-5 flex flex-wrap gap-2 items-center">
        <div className="flex items-center gap-2 rounded-lg bg-slate-100 px-3 py-1.5 flex-1 min-w-[200px]"><Search className="w-4 h-4 text-slate-400" />
          <input value={f.q} onChange={(e) => setF({ ...f, q: e.target.value })} placeholder="Buscar por texto…" className="bg-transparent outline-none text-sm flex-1" /></div>
        {cat && <>
          <select className={sel} value={f.area} onChange={(e) => setF({ ...f, area: e.target.value })}><option value="">Área</option>{cat.areas.map((a: string) => <option key={a}>{a}</option>)}</select>
          <select className={sel} value={f.tipo_demanda} onChange={(e) => setF({ ...f, tipo_demanda: e.target.value })}><option value="">Tipo</option>{Object.entries(cat.tipos).map(([k, v]: any) => <option key={k} value={k}>{v}</option>)}</select>
          <select className={sel} value={f.situacao} onChange={(e) => setF({ ...f, situacao: e.target.value })}><option value="">Situação</option>{cat.situacoes.map((s: string) => <option key={s}>{s}</option>)}</select>
          <select className={sel} value={f.resultado} onChange={(e) => setF({ ...f, resultado: e.target.value })}><option value="">Resultado</option><option value="em_andamento">Sem resultado</option>{Object.entries(cat.resultados).map(([k, v]: any) => <option key={k} value={k}>{v}</option>)}</select>
          <select className={sel} value={f.responsavel} onChange={(e) => setF({ ...f, responsavel: e.target.value })}><option value="">Responsável</option>{estagiarios.map((u: any) => <option key={u.id} value={u.id}>{u.nome}</option>)}</select>
        </>}
      </div>
      <div className="text-xs text-slate-500 mt-3">{rows ? `${rows.length} caso(s)` : "Carregando…"}</div>
      <div className="space-y-3 mt-2">
        {rows?.map((r) => (
          <Link key={r.id} to={`/casos/${r.id}`} className="card p-4 flex items-center gap-4 hover:border-brand-200">
            <span className="w-10 h-10 rounded-full bg-brand-50 text-brand-600 grid place-items-center shrink-0"><FileText className="w-5 h-5" /></span>
            <div className="flex-1 min-w-0"><div className="font-semibold text-sm">#{r.id} — {r.titulo}</div>
              <div className="text-xs text-slate-500 mt-0.5">{r.area} · {r.tipo_rotulo} · {fmtData(r.data)}</div>
              <div className="text-xs text-slate-500 mt-0.5">{r.responsaveis.map((x: any) => `${x.nome} (${x.papel.toLowerCase()})`).join(" · ")}</div></div>
            <SituacaoBadge situacao={r.situacao} resultado={r.resultado} rotulo={r.resultado_rotulo} />
            <ChevronRight className="w-5 h-5 text-slate-400" />
          </Link>
        ))}
      </div>
    </div>
  );
}
