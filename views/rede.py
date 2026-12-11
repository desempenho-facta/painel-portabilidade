"""
views/rede.py
=============
Telas da Visão Rede (seção 8.2 da retomada e layout do .pbix de 16/11/2026).

Regras de toda tela daqui:
  * só a rede: REGIONAL preenchida e diferente de OUTRAS ESTRUTURAS (filtro de página);
  * digitado, cadastradas e carteira pela data de cadastro;
  * assinado, enviado à CIP, retornado, efetivado e perdas pela data de assinatura.
"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import config as C
import contexto as CX
import metricas as MT
import ui
from metricas import M, e, p17, r18, tudo, intenc, ret, quit_, assin

NIVEIS = {
    "Regional": ["REGIONAL"],
    "Coordenador": ["REGIONAL", "COORDENADOR_NOME"],
    "Loja": ["REGIONAL", "COORDENADOR_NOME", "CORRETOR_NOME"],
}
NOMES_COL = {"REGIONAL": "Regional", "COORDENADOR_NOME": "Coordenador", "COORDENADOR": "Coordenador",
             "CORRETOR_NOME": "Loja", "BANCO_NOME": "Banco"}
CANAIS_REDE = ["REDE PRÓPRIA", "CALL CENTER"]


def _rotulo_prod(produto):
    return "PORTABILIDADE MÚLTIPLA" if produto == "mult" else "PORTABILIDADE COMUM"


def _nivel(chave: str, opcoes: list[str]) -> list[str]:
    escolha = st.radio("Abrir por", opcoes, horizontal=True, key=chave)
    return NIVEIS[escolha]


def _preenche_chaves(tab: pd.DataFrame, chaves: list[str]) -> pd.DataFrame:
    tab = tab.reset_index()
    for c in chaves:
        tab[c] = tab[c].fillna("(Em branco)")
    return tab.rename(columns=NOMES_COL)


# ================================================================== BANCOS (rede)
def bancos(produto: str):
    ini, fim = CX.periodo()
    fr = CX.frames(produto, so_rede=True)
    base = p17 if produto == "mult" else tudo
    med = MT.funil(produto, recorte="ass")
    ui.faixa(f"Bancos · {_rotulo_prod(produto)}", ini, fim)

    tot = MT.derivadas(MT.calcular(fr, med))
    portados = fr["cad"][base(fr["cad"]) & (fr["cad"]["BANCO_PORTADO"] != 999)]["BANCO_PORTADO"].nunique()
    c = st.columns(4)
    ui.card(c[0], "Bancos portados", ui.num(portados))
    ui.card(c[1], "Valor cadastrado", ui.moeda(tot["Valor cadastrado"]), f"{ui.num(tot['Cadastradas'])} cadastradas")
    ui.card(c[2], "Taxa de retorno", ui.pct(tot["Taxa de retorno"]),
            f"{ui.num(tot['Retornado'])} retornos de {ui.num(tot['Intencionado'])} enviadas")
    ui.card(c[3], "Taxa de efetivação", ui.pct(tot["Taxa de efetivação"]), "sobre as enviadas à CIP")

    ui.secao("Por banco")
    tab = MT.derivadas(MT.calcular(fr, med, ["BANCO_NOME"]))
    tab = tab.sort_values("Cadastradas", ascending=False)
    cols = ["Cadastradas", "Valor cadastrado", "Assinadas", "Taxa de envio à CIP", "Intencionado",
            "Valor intencionado", "Taxa de retorno", "Retornado", "Valor retornado",
            "Efetivação sobre retornado", "Efetivado", "Valor efetivado", "Intenções vivas", "Valor em risco"]
    tab = MT.com_total(tab[cols], tot).rename(columns={
        "BANCO_NOME": "Banco", "Taxa de envio à CIP": "Envio à CIP", "Intencionado": "Enviadas à CIP",
        "Valor intencionado": "Valor enviado", "Retornado": "Retornadas",
        "Efetivação sobre retornado": "Conversão do saldo devolvido", "Efetivado": "Efetivadas"})
    ui.matriz(tab, {
        "Cadastradas": "num", "Valor cadastrado": "moeda", "Assinadas": "num", "Envio à CIP": "pct",
        "Enviadas à CIP": "num", "Valor enviado": "moeda", "Taxa de retorno": "pct", "Retornadas": "num",
        "Valor retornado": "moeda", "Conversão do saldo devolvido": "pct", "Efetivadas": "num",
        "Valor efetivado": "moeda", "Intenções vivas": "num", "Valor em risco": "moeda"},
        cores={"Taxa de retorno": "desempenho", "Conversão do saldo devolvido": "desempenho"}, altura=560)
    ui.rodape("Cadastro pela data de cadastro; demais etapas pela data de assinatura. "
              "Efetivação do card sobre as enviadas; conversão sobre os retornos.")


# ================================================================== REDE PORTABILIDADE
def rede_portabilidade(produto: str):
    ini, fim = CX.periodo()
    b = CX.base()
    fr = CX.frames(produto, so_rede=True)
    base = p17 if produto == "mult" else tudo
    ui.faixa(f"Rede Portabilidade · {_rotulo_prod(produto)}", ini, fim)

    med = {
        "Lojas com produção": M("cad", base, "distintos:CORRETOR"),
        "Digitado": M("cad", base),
        "Valor digitado": M("cad", base, "soma:basecomissao"),
        "Assinadas das digitadas": M("cad", e(base, assin)),
        "Enviadas à CIP": M("ass", e(base, intenc)),
        "Valor enviado à CIP": M("ass", e(base, intenc), "soma:basecomissao"),
        "Retornado": M("ass", e(base, intenc, ret)),
        "Valor retornado": M("ass", e(base, intenc, ret), "soma:basecomissao"),
        "Efetivado": M("ass", e(base, intenc, quit_)),
        "Valor efetivado": M("ass", e(base, intenc, quit_), "soma:basecomissao"),
    }

    def deriva(t):
        t["Aproveitamento da carteira"] = MT.div(t["Lojas com produção"], t["Lojas na carteira"])
        t["Valor médio por loja"] = MT.div(t["Valor digitado"], t["Lojas com produção"])
        t["Média valor digitado"] = MT.div(t["Valor digitado"], t["Digitado"])
        t["Taxa de assinatura"] = MT.div(t["Assinadas das digitadas"], t["Digitado"])
        t["Taxa de retorno"] = MT.div(t["Retornado"], t["Enviadas à CIP"])
        t["Conversão do saldo devolvido"] = MT.div(t["Efetivado"], t["Retornado"])
        t["Taxa de efetivação"] = MT.div(t["Efetivado"], t["Enviadas à CIP"])
        return t

    tot = MT.calcular(fr, med)
    tot["Lojas na carteira"] = MT.lojas_na_carteira(CX.carteira(), fim, b["hoje"], None)
    tot = deriva(tot)

    # Cards
    c = st.columns(3)
    if produto == "mult":
        port = fr["ass"][p17(fr["ass"]) & assin(fr["ass"])]
        refin = fr["ass"][r18(fr["ass"]) & assin(fr["ass"])]
        vp, vr = port["basecomissao"].sum(), refin["VLRAF"].sum()
        ui.card(c[0], "Valor assinado total (port + refin)", ui.moeda(vp + vr),
                f"{ui.num(len(port) + len(refin))} operações")
        ui.card(c[1], "Valor assinado port", ui.moeda(vp), f"{ui.num(len(port))} operações")
        ui.card(c[2], "Valor assinado refin", ui.moeda(vr), f"{ui.num(len(refin))} operações")
    else:
        a = fr["ass"][assin(fr["ass"])]
        ui.card(c[0], "Valor assinado", ui.moeda(a["basecomissao"].sum()), f"{ui.num(len(a))} operações")
        ui.card(c[1], "Valor enviado à CIP", ui.moeda(tot["Valor enviado à CIP"]),
                f"{ui.num(tot['Enviadas à CIP'])} enviadas")
        ui.card(c[2], "Valor efetivado", ui.moeda(tot["Valor efetivado"]),
                f"{ui.num(tot['Efetivado'])} contratos pagos")

    opcoes = ["Regional", "Coordenador", "Loja"] if produto == "mult" else ["Regional", "Coordenador"]
    ui.secao("Por estrutura")
    chaves = _nivel(f"nivel_rp_{produto}", opcoes)
    tab = MT.calcular(fr, med, chaves)
    cart = MT.lojas_na_carteira(CX.carteira(), fim, b["hoje"], chaves)
    tab = tab.join(cart.rename("Lojas na carteira"), how="outer")
    tab = deriva(tab).sort_index()

    if produto == "mult":
        cols = ["Lojas na carteira", "Aproveitamento da carteira", "Lojas com produção", "Valor médio por loja",
                "Digitado", "Valor digitado", "Média valor digitado", "Enviadas à CIP", "Valor enviado à CIP",
                "Retornado", "Valor retornado", "Efetivado", "Taxa de retorno", "Conversão do saldo devolvido",
                "Valor efetivado"]
        cores = {"Aproveitamento da carteira": "desempenho", "Taxa de retorno": "desempenho",
                 "Conversão do saldo devolvido": "desempenho"}
        ren = {"Valor digitado": "Valor digitado port", "Média valor digitado": "Média valor digitado port"}
    else:
        cols = ["Lojas na carteira", "Aproveitamento da carteira", "Lojas com produção", "Valor médio por loja",
                "Digitado", "Valor digitado", "Média valor digitado", "Assinadas das digitadas",
                "Taxa de assinatura", "Enviadas à CIP", "Valor enviado à CIP", "Retornado", "Valor retornado",
                "Efetivado", "Valor efetivado", "Taxa de retorno", "Taxa de efetivação"]
        cores = {"Aproveitamento da carteira": "desempenho", "Taxa de retorno": "desempenho",
                 "Taxa de efetivação": "desempenho"}
        ren = {"Digitado": "Digitados", "Retornado": "Retornadas", "Efetivado": "Efetivadas",
               "Valor enviado à CIP": "Valor enviado"}
    tab = _preenche_chaves(tab[cols], chaves)
    total = {k: v for k, v in tot.items()}
    tab = MT.com_total(tab.set_index(list(tab.columns[:len(chaves)])), total).rename(columns=ren)
    cores = {ren.get(k, k): v for k, v in cores.items()}
    formatos = {}
    for col in tab.columns:
        if col.startswith(("Taxa", "Aproveitamento", "Conversão")):
            formatos[col] = "pct"
        elif col.startswith(("Valor", "Média")):
            formatos[col] = "moeda"
        elif col not in ("Regional", "Coordenador", "Loja"):
            formatos[col] = "num"
    ui.matriz(tab, formatos, cores)

    # Gráficos
    ui.secao("Perdas e conversão", "rede e call")
    g1, g2 = st.columns(2)
    a = fr["ass"]
    a = a[base(a) & intenc(a) & a["CANAL"].isin(CANAIS_REDE)]
    if produto == "mult":
        # TIPO_MOTIVO = 'Perda' no .pbix: coluna sem definição registrada. Provisório: MOTIVO_ENCERRADO.
        perda = a[a["MOTIVO_ENCERRADO"] == "Encerrado"]
    else:
        lista = ["Benefício bloqueado", "Decurso de prazo", "Desaverbado por refin",
                 "Líquido menor que o permitido", "Margem excedida", "Não cobre SD tabela",
                 "Reprovação de saldo", "Retenção do credor"]
        perda = a[a["MOTIVO"].isin(lista)]
    pm = (perda.groupby("MOTIVO")["basecomissao"].sum()
          - perda[quit_(perda)].groupby("MOTIVO")["basecomissao"].sum().reindex(
              perda["MOTIVO"].unique(), fill_value=0)).rename("Valor perdido").reset_index()
    pm = pm[pm["Valor perdido"] > 0]
    with g1:
        ui.barras_h(pm, "MOTIVO", "Valor perdido", C.COR_GRAFICO_PERDA_REDE, "POR QUE NÃO EFETIVOU")

    # ONDE EFETIVA MELHOR: só bancos com mais de 40 retornados no próprio recorte do gráfico
    # (mesmo produto, data de assinatura). Decisão de 30/11: corrigido em relação ao .pbix, que usava
    # os retornados da múltipla por data de cadastro, inclusive na tela da comum.
    rr = a[ret(a)].groupby("BANCO_NOME").size()
    ee = a[ret(a) & quit_(a)].groupby("BANCO_NOME").size()
    ef = (ee.reindex(rr.index, fill_value=0) / rr).rename("Efetivação sobre retornado").reset_index()
    ef = ef[ef["BANCO_NOME"].isin(rr[rr > 40].index)]
    with g2:
        ui.barras_h(ef, "BANCO_NOME", "Efetivação sobre retornado", C.COR_GRAFICO_EFETIVA_REDE,
                    "ONDE EFETIVA MELHOR", formato="pct")
    if produto == "mult":
        ui.rodape("Apenas rede e call. Digitado e carteira pela data de cadastro; demais etapas pela data de "
                  "assinatura. Refins pagos amadurecem em semanas.")
    else:
        ui.rodape("Apenas rede e call. Portabilidade comum. Digitação pela data de cadastro; demais etapas pela "
                  "data de assinatura. Efetivação sobre as enviadas.")


# ================================================================== REDE REFIN
def rede_refin():
    ini, fim = CX.periodo()
    fr = CX.frames("mult", so_rede=True)
    ui.faixa("Rede Refin · PORTABILIDADE MÚLTIPLA", ini, fim)
    andamento = lambda d: ~d["TIPOANALISE"].isin(C.REFIN_NAO_ANDAMENTO)
    concluido = lambda d: d["TIPOANALISE"] == 16
    med = {
        "Digitados refin": M("cad", r18),
        "Valor digitado refin": M("cad", r18, "soma:VLRAF"),
        "Assinadas refin": M("ass", e(r18, assin)),
        "Valor assinado refin": M("ass", e(r18, assin), "soma:VLRAF"),
        "Refins em andamento": M("cad", e(r18, andamento)),
        "Concluídos refin": M("ass", e(r18, concluido)),
        "Valor concluído refin": M("ass", e(r18, concluido), "soma:VLRAF"),
    }

    def deriva(t):
        t["Média valor digitado refin"] = MT.div(t["Valor digitado refin"], t["Digitados refin"])
        t["Refins já pagos"] = MT.div(t["Concluídos refin"], t["Assinadas refin"])
        return t

    tot = deriva(MT.calcular(fr, med))
    ui.secao("Por estrutura")
    chaves = _nivel("nivel_refin", ["Regional", "Coordenador"])
    tab = deriva(MT.calcular(fr, med, chaves)).sort_index()
    cols = ["Digitados refin", "Valor digitado refin", "Média valor digitado refin", "Assinadas refin",
            "Valor assinado refin", "Refins em andamento", "Concluídos refin", "Valor concluído refin",
            "Refins já pagos"]
    tab = _preenche_chaves(tab[cols], chaves)
    tab = MT.com_total(tab.set_index(list(tab.columns[:len(chaves)])), tot)
    ui.matriz(tab, {c: ("pct" if c == "Refins já pagos" else "moeda" if c.startswith(("Valor", "Média"))
                        else "num") for c in cols}, {"Refins já pagos": "desempenho"})
    ui.rodape("Apenas rede e call. Digitados e em andamento pela data de cadastro; assinados e concluídos pela "
              "data de assinatura. Refins já pagos sobre os assinados.")


# ================================================================== RANKING
def ranking(produto: str):
    ini, fim = CX.periodo()
    fr = CX.frames(produto, so_rede=True)
    base = p17 if produto == "mult" else tudo
    ui.faixa(f"Ranking · {_rotulo_prod(produto)}", ini, fim)

    a = fr["ass"]
    a = a[base(a) & intenc(a)]
    motivos = sorted(a["MOTIVO"].unique())
    if produto == "comum":
        motivos = [m for m in motivos if m not in ("Inclusão com sucesso", "Outros", "Aguardando retorno CIP")]
    f1, f2 = st.columns(2)
    padrao = motivos.index("Retenção do credor") if "Retenção do credor" in motivos else 0
    motivo = f1.selectbox("Motivo", motivos, index=padrao, key=f"rk_mot_{produto}") if motivos else None
    bancos_lista = ["Todos"] + sorted(a["BANCO_NOME"].dropna().unique())
    banco = f2.selectbox("Banco", bancos_lista, key=f"rk_bco_{produto}")

    recorte = a[a["MOTIVO"] == motivo]
    if banco != "Todos":
        recorte = recorte[recorte["BANCO_NOME"] == banco]

    def tabela(chave):
        perd = recorte.groupby(chave).agg(**{"Contratos perdidos": ("CODIGO", "size"),
                                              "Valor perdido em comissão": ("basecomissao", "sum")})
        base_i = a.groupby(chave).agg(**{"Base intencionada": ("CODIGO", "size"),
                                         "Valor base": ("basecomissao", "sum")})
        t = perd.join(base_i, how="left")
        # Aparece quem tem perda no recorte (por data de assinatura). Decisão de 30/11: corrigido em
        # relação ao .pbix, que decidia quem aparece pelo "No recorte" por data de cadastro.
        t = t[t.index.notna() & (t["Contratos perdidos"] > 0)]
        t["Perda sobre a base"] = t["Contratos perdidos"] / t["Base intencionada"]
        t.insert(0, "Posição", MT.ranking(t["Perda sobre a base"]))
        # No Power BI o total da matriz soma só as linhas visíveis.
        tot = {k: t[k].sum() for k in ("Contratos perdidos", "Valor perdido em comissão",
                                         "Base intencionada", "Valor base")}
        tot["Perda sobre a base"] = MT.div(tot["Contratos perdidos"], tot["Base intencionada"])
        return t.sort_values("Posição"), tot

    tr, tot_r = tabela("REGIONAL")
    k = st.columns(3)
    ui.card(k[0], "Contratos perdidos", ui.num(len(recorte)), f"de {ui.num(len(a))} enviadas")
    ui.card(k[1], "Valor perdido", ui.moeda(recorte["basecomissao"].sum()),
            f"de {ui.moeda(a['basecomissao'].sum())} na base")
    ui.card(k[2], "Perda média da rede", ui.pct(MT.div(len(recorte), len(a))), "referência da rede")

    fmt = {"Posição": "num", "Contratos perdidos": "num", "Valor perdido em comissão": "moeda",
           "Base intencionada": "num", "Perda sobre a base": "pct"}
    cols = ["Posição", "Contratos perdidos", "Valor perdido em comissão", "Base intencionada", "Perda sobre a base"]
    ui.secao("Por regional")
    ui.matriz(MT.com_total(tr[cols].rename_axis("Regional"), tot_r), fmt, {"Perda sobre a base": "perda"})
    ui.secao("Por coordenador")
    tc, tot_c = tabela("COORDENADOR_NOME")
    ui.matriz(MT.com_total(tc[cols].rename_axis("Coordenador"), tot_c), fmt, {"Perda sobre a base": "perda"})
    ui.rodape("Quem não aparece no ranking não possui perda no motivo selecionado. "
              "Perdas e base pela data de assinatura.")


# ================================================================== ASSINADO POR DIA
def _assinado_diario(produto: str, chave: str) -> pd.DataFrame:
    a = CX.frames(produto, so_rede=True)["ass"]
    a = a[assin(a)]
    if produto == "mult":
        a = a[a["TIPO_OPERACAO"].isin([17, 18])]
        a = a.assign(VALOR=np.where(a["TIPO_OPERACAO"] == 17, a["basecomissao"], a["VLRAF"]),
                     PORT=np.where(a["TIPO_OPERACAO"] == 17, a["basecomissao"], 0.0),
                     REFIN=np.where(a["TIPO_OPERACAO"] == 18, a["VLRAF"], 0.0))
    else:
        a = a.assign(VALOR=a["basecomissao"], PORT=a["basecomissao"], REFIN=0.0)
    return a.groupby([chave, "DATA_ASSINATURA"])[["VALOR", "PORT", "REFIN"]].sum().reset_index()


def assinado_por_dia(produto: str, nivel: str):
    ini, fim = CX.periodo()
    chave = "REGIONAL" if nivel == "regional" else "COORDENADOR"
    ui.faixa(f"Assinado por dia · {nivel.capitalize()} · {_rotulo_prod(produto)}", ini, fim)
    d = _assinado_diario(produto, chave)
    if nivel == "coordenador":
        regs = ["Todas"] + sorted(CX.frames(produto, True)["ass"]["REGIONAL"].dropna().unique())
        reg = st.selectbox("Regional", regs, key=f"apd_reg_{produto}")
        if reg != "Todas":
            a = CX.frames(produto, True)["ass"]
            coords = set(a[a["REGIONAL"] == reg]["COORDENADOR"])
            d = d[d[chave].isin(coords)]
    media = d["VALOR"].mean() if len(d) else np.nan
    k = st.columns(3)
    ui.card(k[0], "Média da rede" if nivel == "regional" else "Média dos coordenadores", ui.moeda(media),
            "valor assinado médio por dia com assinatura")
    ui.card(k[1], "Total assinado", ui.moeda(d["VALOR"].sum()) if len(d) else "",
            f"{d[chave].nunique()} " + ("regionais" if nivel == "regional" else "coordenadores"))
    ui.card(k[2], "Maior dia", ui.moeda(d.groupby("DATA_ASSINATURA")["VALOR"].sum().max()) if len(d) else "",
            "soma de todos no dia", C.LARANJA)
    ui.secao("Por " + ("regional" if nivel == "regional" else "coordenador"),
             "barra = assinado no dia; linha laranja = maior dia de cada um")
    if d.empty:
        st.caption("Sem assinatura no período.")
        return
    dias = pd.date_range(ini, fim)
    for nome in sorted(d[chave].unique()):
        p = d[d[chave] == nome].set_index("DATA_ASSINATURA").reindex(dias)
        maior = p["VALOR"].max()
        fig = go.Figure()
        hover = ("%{x|%d/%m}: R$ %{y:,.2f}<br>Portabilidade R$ %{customdata[0]:,.2f}"
                 "<br>Refin R$ %{customdata[1]:,.2f}<extra></extra>") if produto == "mult" else \
            "%{x|%d/%m}: R$ %{y:,.2f}<extra></extra>"
        fig.add_bar(x=p.index, y=p["VALOR"], name="Total assinado", marker_color=C.AZUL_CLARO,
                    customdata=p[["PORT", "REFIN"]].fillna(0).values, hovertemplate=hover)
        fig.add_scatter(x=p.index, y=[maior] * len(p), name="Maior dia assinado", mode="lines",
                        line=dict(color=C.LARANJA, width=2), hoverinfo="skip")
        fig.add_annotation(x=p.index[-1], y=maior, text=ui.moeda(maior), showarrow=False, yshift=12,
                           font=dict(color=C.LARANJA, size=11), bgcolor=ui.T["card"],
                           xanchor="right")
        fig.update_layout(title=nome, showlegend=False)
        fig.update_xaxes(tickformat="%-d", dtick=86400000)
        ui.layout(fig, 220)
        fig.update_yaxes(visible=False)
        st.plotly_chart(fig, width="stretch", config=ui.CONFIG_GRAFICO)
