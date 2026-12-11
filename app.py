"""
app.py
======
Painel de Portabilidade (Múltipla e Comum) da Monitoria e Desempenho.
Roda só na rede interna da Facta, na máquina FPC-2375, lendo o FAC-DB53 em modo leitura.

    streamlit run app.py
"""

from datetime import date
from functools import partial

import streamlit as st

import config as C
import contexto as CX
import dados
import ui
from views import inicio as VI, produto as VP, rede as VR

st.set_page_config(page_title="Portabilidade", page_icon="📊", layout="wide")
ui.estilo()

# ------------------------------------------------------------------ período (o mesmo em todas as telas)
# 08/12/2026: o período saiu do fim da barra lateral (ficava depois das 23 telas) e foi para o alto da
# página; as telas foram para o menu do topo, agrupadas por visão.
hoje = date.today()
if "periodo" not in st.session_state:
    st.session_state["periodo"] = (hoje.replace(day=1), hoje)


def barra_periodo():
    esq, dir_ = st.columns([4, 1.3], vertical_alignment="bottom")
    with dir_:
        escolha = st.date_input("Período", value=st.session_state["periodo"], format="DD/MM/YYYY",
                                min_value=date(2026, 6, 1), max_value=hoje, key="periodo_widget")
        if isinstance(escolha, (tuple, list)) and len(escolha) == 2:
            st.session_state["periodo"] = (escolha[0], escolha[1])
    # Releitura fora do ciclo: só aparece com ?chave=<PORT_CHAVE_ATUALIZAR> no endereço.
    if C.CHAVE_ATUALIZAR and st.query_params.get("chave") == C.CHAVE_ATUALIZAR:
        with esq:
            if st.button("Reler o banco agora"):
                dados.carregar.clear()
                st.rerun()

# ------------------------------------------------------------------ telas
def pg(func, titulo, url, *args):
    return st.Page(partial(func, *args) if args else func, title=titulo, url_path=url)


paginas = {"": [st.Page(VI.inicio, title="Início", url_path="inicio", default=True)]}
paginas["Produto · Múltipla"] = [
    pg(VP.visao_geral, "Visão Geral", "mult-visao-geral", "mult"),
    pg(VP.pre_cip, "Pré-CIP", "mult-pre-cip"),
    pg(VP.perdas_custo, "Perdas e Custo", "mult-perdas-custo", "mult"),
    pg(VP.refin, "Refin da Portabilidade", "mult-refin"),
    pg(VP.bancos, "Bancos", "mult-bancos", "mult"),
    pg(VP.rede_comercial, "Rede e Comercial", "mult-rede-comercial", "mult"),
    pg(VP.risco_aberto, "Risco Aberto", "mult-risco-aberto"),
    pg(VP.contratos_grupos, "Contratos e Grupos", "mult-contratos-grupos"),
]
paginas["Produto · Comum"] = [
    pg(VP.visao_geral, "Visão Geral", "comum-visao-geral", "comum"),
    pg(VP.perdas_custo, "Perdas e Custo", "comum-perdas-custo", "comum"),
    pg(VP.bancos, "Bancos", "comum-bancos", "comum"),
    pg(VP.rede_comercial, "Rede e Comercial", "comum-rede-comercial", "comum"),
]
paginas["Rede · Múltipla"] = [
    pg(VR.rede_portabilidade, "Rede Portabilidade", "rede-mult-portabilidade", "mult"),
    pg(VR.rede_refin, "Rede Refin", "rede-mult-refin"),
    pg(VR.bancos, "Bancos", "rede-mult-bancos", "mult"),
    pg(VR.ranking, "Ranking", "rede-mult-ranking", "mult"),
    pg(VR.assinado_por_dia, "Assinado por dia · Regional", "rede-mult-assinado-regional", "mult", "regional"),
    pg(VR.assinado_por_dia, "Assinado por dia · Coordenador", "rede-mult-assinado-coordenador", "mult", "coordenador"),
]
paginas["Rede · Comum"] = [
    pg(VR.rede_portabilidade, "Rede Portabilidade", "rede-comum-portabilidade", "comum"),
    pg(VR.bancos, "Bancos", "rede-comum-bancos", "comum"),
    pg(VR.ranking, "Ranking", "rede-comum-ranking", "comum"),
    pg(VR.assinado_por_dia, "Assinado por dia · Regional", "rede-comum-assinado-regional", "comum", "regional"),
    pg(VR.assinado_por_dia, "Assinado por dia · Coordenador", "rede-comum-assinado-coordenador", "comum",
       "coordenador"),
]

CX.base()  # carrega (ou reaproveita) a base antes de abrir a tela
tela = st.navigation(paginas, position="top")
barra_periodo()
tela.run()
