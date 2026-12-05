import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { FileText, ChevronRight, Search } from "lucide-react";
import { api, fmtData } from "../api";
import { Semaforo } from "../components/ui";

export default function Historico() {
  const [rows, setRows] = useState<any[] | null>(null);
  const [q, setQ] = useState("");
  useEffect(() => { api.historico().then(setRows); }, []);
  const f = (rows || []).filter((r) => (r.titulo + r.resumo).toLowerCase().includes(q.toLowerCase()));
  return (
    <div>
      <div className="flex justify-end"><div className="flex items-center gap-2 rounded-full bg-slate-100 px-4 py-2 w-72"><Search className="w-4 h-4 text-slate-400" />
        <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Buscar no histórico..." className="bg-transparent outline-none text-sm flex-1" /></div></div>
      <h1 className="text-3xl font-bold mt-6">Histórico de demandas</h1>
      <p className="text-slate-700 mt-2">Consulte triagens anteriores e suas orientações.</p>
      <div className="space-y-3 mt-6">
        {rows === null && <div className="text-slate-500">Carregando…</div>}
        {rows?.length === 0 && <div className="text-slate-500">Nenhuma triagem ainda. <Link to="/nova" className="text-brand-600">Criar nova demanda</Link></div>}
        {f.map((r) => (
          <Link key={r.id} to={r.anterior_id ? `/triagem/${r.id}/atualizada` : `/triagem/${r.id}/orientacao`} className="card p-5 flex items-center gap-4 hover:border-brand-200">
            <span className="w-11 h-11 rounded-full bg-brand-50 text-brand-600 grid place-items-center shrink-0"><FileText className="w-5 h-5" /></span>
            <div className="flex-1 min-w-0"><div className="font-semibold">{r.titulo}{r.anterior_id && <span className="ml-2 text-xs text-brand-600">(atualização)</span>}</div>
              <div className="text-sm text-slate-500 truncate">{r.resumo}</div><div className="text-xs text-slate-400 mt-1">{fmtData(r.criado_em)} {r.criado_em.slice(11, 16)}</div></div>
            <Semaforo s={r.semaforo} compact />
            <span className="text-xs text-slate-600 w-36 text-right">{r.status}</span>
            <ChevronRight className="w-5 h-5 text-slate-400" />
          </Link>
        ))}
      </div>
    </div>
  );
}
