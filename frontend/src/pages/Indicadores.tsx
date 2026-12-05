import { useEffect, useState } from "react";
import { Info } from "lucide-react";
import { api, fmtData } from "../api";
import { useAuth } from "../auth";

export default function Indicadores() {
  const { estagiarios } = useAuth();
  const [cat, setCat] = useState<any>(null);
  const [f, setF] = useState<Record<string, string>>({ area: "", tipo_demanda: "", responsavel: "" });
  const [d, setD] = useState<any>(null);
  useEffect(() => { api.catalogo().then(setCat); }, []);
  useEffect(() => { api.indicadores(f).then(setD); }, [f]);
  const sel = "border border-slate-200 rounded-lg px-2 py-1.5 text-sm bg-white";
  const max = d ? Math.max(1, ...d.distribuicao.map((x: any) => x.quantidade)) : 1;
  return (
    <div>
      <h1 className="text-3xl font-bold">Indicadores</h1>
      <p className="text-slate-700 mt-2">Estatísticas descritivas dos registros — demonstração com dados sintéticos.</p>
      {cat && <div className="card p-3 mt-5 flex flex-wrap gap-2">
        <select className={sel} value={f.area} onChange={(e) => setF({ ...f, area: e.target.value })}><option value="">Todas as áreas</option>{cat.areas.map((a: string) => <option key={a}>{a}</option>)}</select>
        <select className={sel} value={f.tipo_demanda} onChange={(e) => setF({ ...f, tipo_demanda: e.target.value })}><option value="">Todos os tipos</option>{Object.entries(cat.tipos).map(([k, v]: any) => <option key={k} value={k}>{v}</option>)}</select>
        <select className={sel} value={f.responsavel} onChange={(e) => setF({ ...f, responsavel: e.target.value })}><option value="">Todos os responsáveis</option>{estagiarios.map((u: any) => <option key={u.id} value={u.id}>{u.nome}</option>)}</select>
      </div>}
      {d && (
        <>
          <div className="grid sm:grid-cols-3 gap-3 mt-4 text-sm">
            <div className="card p-4"><div className="text-2xl font-bold">{d.n_incluidos}</div><div className="text-xs text-slate-500">casos incluídos no cálculo (concluídos com resultado classificado)</div></div>
            <div className="card p-4"><div className="text-2xl font-bold">{d.excluidos.em_andamento + d.excluidos.indeterminado}</div><div className="text-xs text-slate-500">excluídos: {d.excluidos.em_andamento} em andamento, {d.excluidos.indeterminado} indeterminados</div></div>
            <div className="card p-4"><div className="text-sm font-semibold">{fmtData(d.data_dos_dados)}</div><div className="text-xs text-slate-500">data do registro mais recente · filtros: {Object.keys(d.filtros).length ? Object.entries(d.filtros).map(([k, v]) => `${k}=${v}`).join(", ") : "nenhum"}</div></div>
          </div>
          {d.aviso && <div className="mt-4 rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900 flex gap-2"><Info className="w-4 h-4 mt-0.5 shrink-0" />{d.aviso}</div>}
          <div className="card p-5 mt-4">
            <div className="font-semibold text-sm">Distribuição dos resultados</div>
            <div className="space-y-3 mt-3">{d.distribuicao.map((x: any) => (
              <div key={x.categoria} className="flex items-center gap-3 text-sm">
                <div className="w-44 shrink-0">{x.rotulo}</div>
                <div className="flex-1 bg-slate-100 rounded h-5 overflow-hidden"><div className="h-5 bg-brand-500" style={{ width: `${(x.quantidade / max) * 100}%` }} /></div>
                <div className="w-24 text-right">{x.quantidade}{x.percentual != null && ` (${x.percentual}%)`}</div>
              </div>))}</div>
            <div className="text-[11px] text-slate-500 mt-3">Acordos são uma categoria própria e não são contados como vitórias. Não há estimativa de chance de êxito para casos novos.</div>
          </div>
          {d.documentos_em_favoraveis.length > 0 && (
            <div className="card p-5 mt-4">
              <div className="font-semibold text-sm">Documentos presentes em casos com resultado favorável ou parcialmente favorável</div>
              <ul className="mt-2 text-sm space-y-1">{d.documentos_em_favoraveis.map((x: any) => <li key={x.documento}>{x.documento}: {x.casos} de {x.de} casos</li>)}</ul>
              <div className="text-[11px] text-slate-500 mt-3">Frequência observada, não causalidade: a presença do documento não prova que ele causou o resultado.</div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
