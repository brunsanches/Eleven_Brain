import { useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { CheckCircle2, Circle, Download, Info, AlertTriangle, ShieldAlert, Loader2, Plus, HelpCircle, Gavel, Lightbulb, BadgeCheck, FileSearch, MessagesSquare } from "lucide-react";
import { useAuth } from "../auth";
import { Link } from "react-router-dom";
import { api, citar, fmtData } from "../api";
import { useTriagem } from "../useTriagem";
import { FonteChip, useFonte } from "../components/Fonte";
import { Semaforo, Simulado, Voltar } from "../components/ui";

const NIVEL: Record<string, string> = { bloqueio: "Bloqueio", urgente: "Urgente", revisao: "Revisão", aviso: "Atenção" };

export default function Orientacao() {
  const { id } = useParams();
  const { t: t0, erro } = useTriagem(id);
  const [tAprov, setTAprov] = useState<any>(null);
  const t = tAprov || t0;
  const { pode } = useAuth();
  const [coment, setComent] = useState("");
  const [minuta, setMinuta] = useState("");
  const [apont, setApont] = useState<any>(null);
  const [mLoad, setMLoad] = useState(false);
  const [mErro, setMErro] = useState("");
  const open = useFonte();
  const nav = useNavigate();
  const [info, setInfo] = useState("");
  const [loading, setLoading] = useState(false);
  if (erro) return <div className="text-rose-700">{erro}</div>;
  if (!t) return <div className="text-slate-500">Carregando…</div>;

  const atualizar = async () => {
    setLoading(true);
    try {
      const n = await api.triagem({ relato: t.relato, informacao_adicional: [t.informacao_adicional, info].filter(Boolean).join(" "), area: t.campos.area, polo: t.campos.polo_assistido === "indefinido" ? undefined : t.campos.polo_assistido, anterior_id: t.id });
      nav(`/triagem/${n.id}/atualizada`);
    } finally { setLoading(false); }
  };
  const faltando = t.checklist.filter((c: any) => c.status === "faltando");
  const sugeridos = t.checklist.filter((c: any) => c.status === "sugerido");
  const aprovar = async () => setTAprov(await api.aprovar(t.id, coment));
  const analisarMinuta = async () => { setMLoad(true); setMErro(""); try { setApont(await api.minuta(t.id, minuta)); } catch (e: any) { setMErro(e.message); } setMLoad(false); };
  const ap = apont || t.minuta;

  return (
    <div>
      <div className="flex justify-between items-center"><Voltar to={`/triagem/${t.id}`} />
        <button onClick={() => window.print()} className="no-print text-sm font-medium text-brand-600 flex items-center gap-1">Exportar <Download className="w-4 h-4" /></button>
      </div>
      <div className="flex items-center gap-3 mt-6"><h1 className="text-3xl font-bold">Orientação recomendada</h1><Simulado /></div>
      <p className="text-slate-700 mt-2">Com base nos casos encontrados e na orientação interna vigente, sugerimos:</p>

      <div className="mt-5"><Semaforo s={t.semaforo} /></div>

      {t.gatilhos.length > 0 && (
        <div className="mt-4 space-y-2">
          {t.gatilhos.map((g: any) => (
            <div key={g.id} className={`rounded-xl border p-4 flex gap-3 ${g.nivel === "revisao" || g.nivel === "aviso" ? "bg-amber-50 border-amber-200" : "bg-rose-50 border-rose-200"}`}>
              {g.nivel === "bloqueio" ? <ShieldAlert className="w-5 h-5 text-rose-600 shrink-0" /> : <AlertTriangle className={`w-5 h-5 shrink-0 ${g.nivel === "revisao" || g.nivel === "aviso" ? "text-amber-600" : "text-rose-600"}`} />}
              <div className="text-sm"><span className="font-semibold mr-1">{NIVEL[g.nivel]}:</span>{g.mensagem}
                <div className="mt-2 flex gap-2 flex-wrap"><FonteChip id={g.fonte} triagem={t.id} />{(g.casos || []).map((c: string) => <FonteChip key={c} id={`caso:${c}`} />)}</div></div>
            </div>
          ))}
        </div>
      )}

      {t.checklist.length > 0 && (
        <div className="mt-5 rounded-xl border border-emerald-200 bg-emerald-50/60 p-5">
          <div className="flex items-center gap-3"><CheckCircle2 className="w-6 h-6 text-emerald-600" />
            <h2 className="font-semibold text-lg">Solicitar os seguintes documentos:</h2>
            <span className="ml-auto text-xs text-slate-600">{faltando.length} faltando · {t.checklist.length - faltando.length - sugeridos.length} informados{sugeridos.length > 0 && ` · ${sugeridos.length} sugeridos`}</span></div>
          <ul className="mt-3 space-y-2 pl-1">
            {t.checklist.map((c: any) => (
              <li key={c.documento} className="flex items-center gap-3 text-[15px]">
                {c.status === "informado" ? <CheckCircle2 className="w-5 h-5 text-emerald-600 shrink-0" /> : c.status === "sugerido" ? <Lightbulb className="w-5 h-5 text-sky-600 shrink-0" /> : <Circle className="w-5 h-5 text-slate-400 shrink-0" />}
                <span className={c.status === "informado" ? "text-slate-500 line-through decoration-slate-300" : ""}>{c.nome}</span>
                {c.status === "informado" && <span className="text-[11px] text-emerald-700">já informado no relato</span>}
                
              </li>
            ))}
          </ul>
        </div>
      )}

      {t.perguntas.length > 0 && (
        <div className="mt-5 card p-5">
          <h2 className="font-semibold flex items-center gap-2"><HelpCircle className="w-5 h-5 text-brand-600" /> Perguntas que faltam fazer ao assistido</h2>
          <ul className="mt-3 space-y-2 text-sm list-disc pl-6 text-slate-700">{t.perguntas.map((p: any) => <li key={p.campo}>{p.pergunta}</li>)}</ul>
        </div>
      )}

      {t.proximos_passos.length > 0 && (
        <>
          <h2 className="font-semibold text-lg mt-7">Próximos passos</h2>
          <ol className="mt-3 space-y-3">
            {t.proximos_passos.map((p: any, i: number) => (
              <li key={p.id} className="flex gap-3 text-[15px]"><span className="w-6 h-6 rounded-full bg-brand-600 text-white text-xs grid place-items-center shrink-0">{i + 1}</span>{p.texto}</li>
            ))}
          </ol>
        </>
      )}

      {t.casos_semelhantes.length > 0 && (
        <div className="mt-7 card p-5">
          <h2 className="font-semibold flex items-center gap-2"><Gavel className="w-5 h-5 text-brand-600" /> Resultados e encaminhamentos de casos semelhantes</h2>
          <div className="text-[11px] text-slate-500">Descrição de registros anteriores — não indica a chance de êxito deste caso.</div>
          {t.redacao.comparacao_decisoes && <p className="mt-2 text-[15px] leading-relaxed">{citar(t.redacao.comparacao_decisoes)}</p>}
          <div className="mt-3 divide-y border rounded-lg">
            {t.casos_semelhantes.map((c: any) => (
              <div key={c.id} className="p-3 text-sm flex gap-3 items-start">
                <span className="text-xs font-semibold w-36 shrink-0">{c.situacao === "Concluído" ? c.resultado_rotulo : "Em andamento"}</span>
                <div className="flex-1 text-slate-700">{c.titulo}<div className="text-xs text-slate-500 mt-0.5">Encaminhamento: {c.encaminhamento || "—"}{c.desfecho && ` · ${c.desfecho}`}</div></div>
                <FonteChip id={c.fonte} />
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="mt-7 card p-5">
        <div className="text-xs font-semibold text-brand-600 uppercase tracking-wide">Análise do assistente · {t.modo_ia}</div>
        <p className="mt-2 text-[15px] leading-relaxed">{t.redacao.recomendacao}</p>
        <ul className="mt-3 space-y-3">
          {t.redacao.justificativas.map((j: any, i: number) => (
            <li key={i} className="text-sm text-slate-700">{j.texto}<div className="mt-1 flex flex-wrap gap-1.5">{j.fontes.map((f: string) => <FonteChip key={f} id={f} triagem={t.id} />)}</div></li>
          ))}
        </ul>
      </div>

      {t.aprovacao ? (
        <div className="mt-5 rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm flex gap-3"><BadgeCheck className="w-5 h-5 text-emerald-600" />
          <div>Aprovado por <b>{t.aprovacao.por}</b> ({t.aprovacao.perfil}) em {fmtData(t.aprovacao.em)} {t.aprovacao.em.slice(11, 16)}{t.aprovacao.comentario && <> — “{t.aprovacao.comentario}”</>}</div></div>
      ) : t.revisao_humana && (
        <div className="mt-5 no-print card p-5 border-rose-200">
          <div className="font-semibold text-sm flex items-center gap-2"><BadgeCheck className="w-4 h-4 text-rose-600" /> Revisão humana</div>
          {pode("aprovar_revisao") ? (
            <div className="flex gap-3 mt-3"><input value={coment} onChange={(e) => setComent(e.target.value)} placeholder="Comentário do supervisor (opcional)" className="flex-1 rounded-lg border border-slate-200 px-3 py-2 text-sm" />
              <button onClick={aprovar} className="btn">Aprovar triagem</button></div>
          ) : <div className="text-xs text-slate-500 mt-2">Aguardando um Supervisor (juiz/orientador). Seu perfil não pode aprovar.</div>}
        </div>
      )}

      <div className="mt-5 no-print card p-5">
        <div className="font-semibold text-sm flex items-center gap-2"><Plus className="w-4 h-4" /> Adicionar informação ao caso</div>
        <div className="flex gap-3 mt-3">
          <input value={info} onChange={(e) => setInfo(e.target.value)} placeholder="Ex.: Ontem um oficial de justiça entregou a citação de uma ação de despejo."
            className="flex-1 rounded-lg border border-slate-200 px-3 py-2 text-sm outline-none focus:border-brand-500" />
          <button disabled={!info.trim() || loading || !pode("criar_triagem")} onClick={atualizar} className="btn">{loading && <Loader2 className="w-4 h-4 animate-spin" />}Atualizar orientação</button>
        </div>
      </div>

      <div className="mt-5 no-print card p-5">
        <div className="font-semibold text-sm flex items-center gap-2"><FileSearch className="w-4 h-4 text-brand-600" /> Conferir minuta de petição inicial (fictícia)</div>
        <textarea rows={6} value={minuta} onChange={(e) => setMinuta(e.target.value)} placeholder="Cole aqui a minuta fictícia da petição inicial…" className="w-full mt-3 rounded-lg border border-slate-200 px-3 py-2 text-sm outline-none focus:border-brand-500" />
        <div className="flex justify-end mt-2"><button disabled={minuta.trim().length < 80 || mLoad || !pode("criar_triagem")} onClick={analisarMinuta} className="btn">{mLoad && <Loader2 className="w-4 h-4 animate-spin" />}Analisar minuta</button></div>
        {mErro && <div className="text-sm text-rose-700 mt-2">{mErro}</div>}
        {ap && (
          <div className="mt-3">
            <div className="text-xs text-amber-800 bg-amber-50 rounded-md px-3 py-2">{ap.aviso} <span className="text-slate-500">({ap.origem})</span></div>
            <ul className="mt-3 space-y-2">{ap.apontamentos.map((a: any, i: number) => (
              <li key={i} className="text-sm border border-slate-200 rounded-lg p-3"><span className="text-[11px] font-semibold uppercase text-brand-700 mr-2">{a.categoria}</span>{a.descricao}
                {a.trecho_minuta && <div className="text-xs text-slate-500 mt-1">Trecho: “{a.trecho_minuta}”</div>}
                <div className="mt-1 flex gap-1.5 flex-wrap">{a.fontes.map((f: string) => <FonteChip key={f} id={f} triagem={t.id} />)}</div></li>))}</ul>
          </div>
        )}
      </div>

      <div className="mt-5 no-print card p-5 flex items-center gap-4">
        <MessagesSquare className="w-6 h-6 text-brand-600" />
        <div className="flex-1 text-sm"><div className="font-semibold">Treinar com o juiz simulado</div><div className="text-slate-500 text-xs">Um agente de IA faz o papel de um(a) juiz(a) fictício(a) e questiona você sobre este caso.</div></div>
        <Link to={`/triagem/${t.id}/juiz`} className="btn">Iniciar simulação</Link>
      </div>

      <div className="mt-5 rounded-xl bg-brand-50 border border-brand-100 p-4 flex items-center gap-3 text-xs text-slate-700">
        <Info className="w-5 h-5 text-brand-600 shrink-0" />
        <div className="flex-1">Esta recomendação se baseia em {t.casos_semelhantes.length} casos anteriores{t.orientacao && <> e na orientação interna “{t.orientacao.titulo}” ({t.orientacao.id} {t.orientacao.versao}, vigente desde {fmtData(t.orientacao.vigente_desde)})</>}. Apoio à triagem — não substitui a análise do orientador.</div>
        <button onClick={() => open(t.orientacao?.fonte || "orientacao:OI-GERAL@v1")} className="text-brand-600 font-medium whitespace-nowrap">Ver fontes →</button>
      </div>
      <div className="mt-3 flex flex-wrap gap-1.5">{t.fontes.map((f: string) => <FonteChip key={f} id={f} triagem={t.id} />)}</div>
    </div>
  );
}
