import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { Loader2, Search, Pencil, Users } from "lucide-react";
import { api, fmtData } from "../api";
import { useAuth } from "../auth";
import { SituacaoBadge, Simulado, Voltar } from "../components/ui";

export default function Caso() {
  const { id } = useParams();
  const nav = useNavigate();
  const { pode } = useAuth();
  const [c, setC] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [erro, setErro] = useState("");
  useEffect(() => { api.caso(id!).then(setC).catch((e) => setErro(e.message)); }, [id]);
  if (erro) return <div className="text-rose-700">{erro}</div>;
  if (!c) return <div className="text-slate-500">Carregando…</div>;
  const analisar = async () => { setLoading(true); try { const t = await api.triagem({ caso_id: c.id }); nav(`/triagem/${t.id}`); } catch (e: any) { setErro(e.message); } setLoading(false); };
  const L = ({ k, v }: any) => <div><dt className="text-xs text-slate-500">{k}</dt><dd className="text-sm">{v || "—"}</dd></div>;
  return (
    <div>
      <Voltar to="/historico" />
      <div className="flex items-center gap-3 mt-6 flex-wrap"><h1 className="text-2xl font-bold">#{c.id} — {c.titulo}</h1><Simulado /></div>
      <div className="mt-2"><SituacaoBadge situacao={c.situacao} resultado={c.resultado} rotulo={c.resultado_rotulo} /></div>
      <div className="flex gap-3 mt-4 flex-wrap">
        <button disabled={loading || !pode("criar_triagem")} onClick={analisar} className="btn">{loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Search className="w-4 h-4" />}Buscar contexto e orientação</button>
        {c.ultima_triagem && <Link to={`/triagem/${c.ultima_triagem}/orientacao`} className="btn-ghost">Ver última triagem</Link>}
        {pode("criar_triagem") && <Link to={`/nova?id=${c.id}`} className="btn-ghost"><Pencil className="w-4 h-4" />Editar fatos/documentos</Link>}
      </div>
      <div className="card p-5 mt-5"><dl className="grid sm:grid-cols-2 gap-4">
        <L k="Área" v={c.area} /><L k="Tipo de demanda" v={c.tipo_rotulo} />
        <div className="sm:col-span-2"><L k="Resumo dos fatos" v={c.resumo_fatos} /></div>
        <div className="sm:col-span-2"><L k="Questão jurídica" v={c.questao_juridica} /></div>
        <L k="Documentos apresentados" v={c.documentos_apresentados_nomes.join(", ")} /><L k="Documentos pendentes" v={c.documentos_pendentes_nomes.join(", ")} />
        <L k="Encaminhamento" v={c.encaminhamento} /><L k="Resultado" v={c.situacao === "Concluído" ? c.resultado_rotulo : "Em andamento"} />
        <L k="Fonte do registro" v={`${c.fonte?.sistema} · ${c.fonte?.registro} · ${fmtData(c.fonte?.data_registro)}`} /><L k="Supervisor" v={c.supervisor_nome} />
      </dl></div>
      <div className="card p-5 mt-4"><div className="font-semibold text-sm flex items-center gap-2"><Users className="w-4 h-4" />Estagiários responsáveis</div>
        <ul className="mt-2 text-sm space-y-1">{c.responsaveis.map((r: any) => <li key={r.usuario}><b>{r.nome}</b> — {r.papel}</li>)}</ul></div>
      <div className="card p-5 mt-4"><div className="font-semibold text-sm">Relações no modelo de conhecimento</div>
        <ul className="mt-2 text-xs text-slate-600 space-y-1">{c.relacoes.map((r: any, i: number) => <li key={i}><code>{r.de}</code> <b>{r.relacao}</b> <code>{r.para}</code></li>)}</ul></div>
    </div>
  );
}
