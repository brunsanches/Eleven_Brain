import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowRight, Bell, Loader2 } from "lucide-react";
import { api } from "../api";
import { Voltar } from "../components/ui";
import { useUsuario } from "../usuario";

const AREAS = ["Cível", "Trabalhista", "Família", "Consumidor", "Fazenda Pública", "Outros"];
const POLOS = [{ v: "", l: "Identificar pelo relato" }, { v: "autor", l: "Autor (quem pede)" }, { v: "reu", l: "Réu (quem é cobrado)" }, { v: "locatario", l: "Inquilino" }, { v: "locador", l: "Locador" }];
const EXEMPLO = "Sou inquilina, estou com 3 meses de aluguel atrasado porque perdi o emprego. Recebi uma notificação da imobiliária dizendo que se eu não pagar em 30 dias vão entrar com ação de despejo. Tenho o contrato escrito e a notificação aqui comigo.";
const EXEMPLOS = [
  { l: "Exemplo: locação", a: "Cível", t: EXEMPLO },
  { l: "Exemplo: usucapião", a: "Outros", t: "Moro há 18 anos numa casa na zona leste sem escritura. Comprei de um conhecido com contrato de gaveta e pago o IPTU no meu nome desde 2012. Agora um suposto herdeiro do antigo dono apareceu dizendo que vai pedir a casa de volta." },
  { l: "Exemplo: consumidor", a: "Outros", t: "Meu nome foi negativado por uma dívida de cartão que eu não reconheço. Já liguei no banco várias vezes e não resolveram. Tenho os protocolos de atendimento e o print da negativação no Serasa." },
];
const ETAPAS = ["Estruturando o relato (Claude)", "Buscando casos semelhantes", "Aplicando a orientação vigente", "Redigindo a orientação com fontes"];

export default function NovaDemanda() {
  const nav = useNavigate();
  const { pode } = useUsuario();
  const [relato, setRelato] = useState("");
  const [area, setArea] = useState("Outros");
  const [polo, setPolo] = useState("");
  const [loading, setLoading] = useState(false);
  const [etapa, setEtapa] = useState(0);
  const [erro, setErro] = useState("");

  const enviar = async () => {
    setLoading(true); setErro(""); setEtapa(0);
    const timer = setInterval(() => setEtapa((e) => Math.min(e + 1, ETAPAS.length - 1)), 2800);
    try {
      const t = await api.triagem({ relato, area: area === "Outros" ? undefined : area, polo: polo || undefined });
      nav(`/triagem/${t.id}`);
    } catch (e: any) { setErro(e.message); }
    clearInterval(timer); setLoading(false);
  };

  return (
    <div>
      <div className="flex justify-between"><Voltar to="/" /><Bell className="w-5 h-5 text-slate-600" /></div>
      <h1 className="text-3xl font-bold mt-6">Nova demanda</h1>
      <p className="text-slate-700 mt-2">Conte-nos um pouco sobre o caso para encontrarmos orientações relevantes.</p>
      <div className="card mt-6 p-5">
        <div className="flex justify-between items-center">
          <label className="font-semibold text-sm">Descrição do caso <span className="text-rose-500">*</span></label>
          {!relato && <div className="flex gap-3">{EXEMPLOS.map((e) => <button key={e.l} onClick={() => { setRelato(e.t); setArea(e.a); }} className="text-xs text-brand-600 hover:underline">{e.l}</button>)}</div>}
        </div>
        <textarea value={relato} onChange={(e) => setRelato(e.target.value.slice(0, 800))} rows={5}
          placeholder="Ex.: Inquilino relata atraso no pagamento do aluguel e já recebeu notificação de despejo."
          className="w-full mt-3 resize-none outline-none text-[15px] leading-relaxed" />
        <div className="text-right text-xs text-slate-400">{relato.length}/800</div>
      </div>
      <div className="mt-6">
        <div className="text-sm text-slate-800 mb-3">Área de interesse (opcional — “Outros” deixa a IA identificar)</div>
        <div className="flex gap-3 flex-wrap">
          {AREAS.map((a) => (
            <button key={a} onClick={() => setArea(a)} className={`rounded-full px-5 py-2 text-sm border ${area === a ? "border-brand-500 bg-brand-50 text-brand-700" : "border-transparent bg-slate-100 text-slate-700"}`}>{a}</button>
          ))}
        </div>
      </div>
      <div className="mt-6">
        <div className="text-sm text-slate-800 mb-3">Quem é o assistido no conflito?</div>
        <div className="flex gap-3 flex-wrap">
          {POLOS.map((p) => (
            <button key={p.v} onClick={() => setPolo(p.v)} className={`rounded-full px-4 py-2 text-sm border ${polo === p.v ? "border-brand-500 bg-brand-50 text-brand-700" : "border-transparent bg-slate-100 text-slate-700"}`}>{p.l}</button>
          ))}
        </div>
      </div>
      {erro && <div className="mt-4 text-sm text-rose-700 bg-rose-50 rounded-lg p-3">{erro}</div>}
      <div className="flex justify-end mt-8 items-center gap-4">
        {loading && <div className="text-sm text-slate-500 flex items-center gap-2"><Loader2 className="w-4 h-4 animate-spin" />{ETAPAS[etapa]}…</div>}
        {!pode("criar_triagem") && <span className="text-xs text-amber-700">Seu perfil não pode criar triagens.</span>}
        <button disabled={!relato.trim() || loading || !pode("criar_triagem")} onClick={enviar} className="btn">Buscar casos <ArrowRight className="w-4 h-4" /></button>
      </div>
    </div>
  );
}
