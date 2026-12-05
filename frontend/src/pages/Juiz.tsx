import { useEffect, useRef, useState } from "react";
import { useParams } from "react-router-dom";
import { Gavel, Loader2, Send } from "lucide-react";
import { api, citar } from "../api";
import { Voltar } from "../components/ui";

export default function Juiz() {
  const { id } = useParams();
  const [msgs, setMsgs] = useState<any[]>([]);
  const [txt, setTxt] = useState("");
  const [loading, setLoading] = useState(false);
  const [modo, setModo] = useState("");
  const fim = useRef<HTMLDivElement>(null);
  const enviar = async (lista: any[]) => {
    setLoading(true);
    try { const r = await api.juiz(id!, lista); setModo(r.modo_ia); setMsgs([...lista, { role: "assistant", content: r.resposta }]); }
    catch (e: any) { setMsgs([...lista, { role: "assistant", content: `Erro: ${e.message}` }]); }
    setLoading(false);
  };
  useEffect(() => { enviar([]); }, [id]);
  useEffect(() => { fim.current?.scrollIntoView({ behavior: "smooth" }); }, [msgs, loading]);
  const mandar = () => { if (!txt.trim()) return; const l = [...msgs, { role: "user", content: txt }]; setMsgs(l); setTxt(""); enviar(l); };
  return (
    <div>
      <Voltar to={`/triagem/${id}/orientacao`} />
      <h1 className="text-3xl font-bold mt-6 flex items-center gap-3"><Gavel className="w-7 h-7 text-brand-600" /> Juiz simulado</h1>
      <p className="text-slate-700 mt-2">Treino: a Dra. Helena Duarte (juíza fictícia) questiona você sobre o caso, com base apenas no que está registrado.</p>
      <div className="text-xs text-amber-800 bg-amber-50 rounded-md px-3 py-2 mt-3">Simulação para treinamento. Não representa decisão judicial real nem indica o resultado do caso. {modo && `IA: ${modo}.`}</div>
      <div className="card mt-5 p-4 space-y-3 min-h-[320px]">
        {msgs.map((m, i) => (
          <div key={i} className={`flex ${m.role === "user" ? "justify-end" : ""}`}>
            <div className={`max-w-[85%] rounded-xl px-4 py-3 text-sm whitespace-pre-line ${m.role === "user" ? "bg-brand-600 text-white" : "bg-slate-100 text-slate-800"}`}>
              {m.role === "assistant" && <div className="text-[11px] font-semibold text-brand-700 mb-1">Dra. Helena Duarte (simulada)</div>}{citar(m.content)}
            </div>
          </div>
        ))}
        {loading && <div className="text-sm text-slate-500 flex items-center gap-2"><Loader2 className="w-4 h-4 animate-spin" />A juíza está analisando…</div>}
        <div ref={fim} />
      </div>
      <div className="flex gap-3 mt-3">
        <input value={txt} onChange={(e) => setTxt(e.target.value)} onKeyDown={(e) => e.key === "Enter" && mandar()} placeholder="Responda como faria em audiência…" className="flex-1 rounded-lg border border-slate-200 px-3 py-2 text-sm outline-none focus:border-brand-500" />
        <button disabled={loading || !txt.trim()} onClick={mandar} className="btn"><Send className="w-4 h-4" /></button>
      </div>
    </div>
  );
}
