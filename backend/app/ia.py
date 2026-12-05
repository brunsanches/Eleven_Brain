"""Seleção do modo de IA. IA_PROVIDER=bedrock usa Amazon Bedrock (credenciais da AWS no backend);
qualquer outro valor (padrão: demo) usa respostas determinísticas, sem modelo de IA ao vivo."""
import os

PROVIDER = os.environ.get("IA_PROVIDER", "demo").lower()


def ativo():
    return PROVIDER == "bedrock"


def rotulo():
    return "Amazon Bedrock (Claude)" if ativo() else "Modo demonstração — respostas determinísticas, sem IA ao vivo"
