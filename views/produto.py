"""
views/produto.py
================
Telas do arquivo principal "Visão Produto Portabilidade" (seção 8.1 da retomada).
Todos os canais, competência pela data de cadastro.

Múltipla: Visão Geral, Pré-CIP, Perdas e Custo, Refin, Bancos, Rede e Comercial, Risco Aberto,
          Contratos e Grupos.
Comum:    Visão Geral, Perdas e Custo, Bancos, Rede e Comercial.
"""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import config as C
import contexto as CX
import metricas as MT
import regras as R
import ui
from metricas import p17, tudo, intenc, ret, quit_, vivas, cancelado_status


def _nome(produto):
    return "PORTABILIDADE MÚLTIPLA" if produto == "mult" else "PORTABILIDADE COMUM"


def _base(produto):
    return p17 if produto == "mult" else tudo


def _totais(produto, fr):
    return MT.derivadas(MT.calcular(fr, MT.funil(produto, "cad")))


def _mes_anterior(produto, ini):
    """Custo CIP do mês fechado anterior ao início do período (DATEADD -1 mês)."""
    df = CX.base()[produto]
    i = pd.Timestamp(ini)
    a_ini, a_fim = (i - pd.DateOffset(months=1)).normalize(), i - pd.Timedelta(days=1)
    fr = MT.recortes(df, a_ini.date(), a_fim.date(), False)
    sub = fr["cad"][_base(produto)(fr["cad"]) & intenc(fr["cad"])]
    return sub["QTD_PEDIDOS_CIP"].sum() * C.TARIFA_CIP


def _var_custo(atual, anterior):
    if not anterior or anterior < 100:
        return "mês anterior sem base comparável"
    v = (atual - anterior) / anterior
    return ("▲ " if v >= 0 else "▼ ") + ui.pct(abs(v), 1) + " vs mês anterior fechado"


# ================================================================== VISÃO GERAL
def visao_geral(produto: str):
    ini, fim = CX.periodo()
    fr = CX.frames(produto, so_rede=False)
    t = _totais(produto, fr)
    ui.faixa(f"Visão Geral · {_nome(produto)}", ini, fim)
    base = _base(produto)
    c = st.columns(5)
    if produto == "mult":
        cad = fr["cad"]
        sub = cad[base(cad) & intenc(cad)]
        grupos_i = sub["idAgrupador"].nunique()
        grupos_e = sub[quit_(sub)]["idAgrupador"].nunique()
        ui.card(c[0], "Intencionado", ui.num(t["Intencionado"]),
                f"{ui.num(grupos_i)} grupos · {ui.moeda(t['Valor intencionado'])}", C.AZUL)
        ui.card(c[1], "Retornado", ui.num(t["Retornado"]),
                f"{ui.pct(t['Taxa de retorno'], 1)} · {ui.moeda(t['Valor retornado'])}", C.AZUL)
        ui.card(c[2], "Efetivado", ui.num(t["Efetivado"]),
                f"{ui.pct(t['Taxa de efetivação'], 1)} · {ui.moeda(t['Valor efetivado'])}", C.LARANJA)
        ui.card(c[3], "Custo CIP", ui.moeda(t["Custo CIP"]), _var_custo(t["Custo CIP"], _mes_anterior(produto, ini)),
                C.AMARELO)
        ui.card(c[4], "Ticket médio por grupo", ui.moeda(MT.div(t["Valor efetivado"], grupos_e)),
                f"{ui.num(grupos_e)} grupos efetivados", C.LARANJA)
    else:
        ui.card(c[0], "Cadastradas", ui.num(t["Cadastradas"]), f"{ui.moeda(t['Valor cadastrado'])} em base de comissão",
                C.CINZA)
        ui.card(c[1], "Assinadas", ui.num(t["Assinadas"]), f"{ui.pct(t['Taxa de assinatura'], 1)} das cadastradas")
        ui.card(c[2], "Enviadas à CIP", ui.num(t["Intencionado"]),
                f"{ui.pct(t['Taxa de chegada à CIP'], 1)} das cadastradas", C.AZUL)
        ui.card(c[3], "Retornadas", ui.num(t["Retornado"]), f"{ui.pct(t['Taxa de retorno'], 1)} das enviadas", C.AZUL)
        ui.card(c[4], "Efetivadas", ui.num(t["Efetivado"]), f"{ui.moeda(t['Valor efetivado'])} efetivados", C.LARANJA)

    # Evolução mês a mês: série completa, sem o filtro de período (decisão de propósito).
    df = CX.base()[produto]
    df = df[base(df)].assign(MES=lambda d: d["DATA_CAD"].dt.to_period("M"))
    ev = df.groupby("MES").agg(Cadastradas=("CODIGO", "size"),
                               Intencionado=("QTD_PEDIDOS_CIP", lambda s: (s >= 1).sum()))
    ev["Retornado"] = df[intenc(df) & ret(df)].groupby("MES").size()
    ev["Efetivado"] = df[intenc(df) & quit_(df)].groupby("MES").size()
    ev = ev.fillna(0)
    nomes = ({"Cadastradas": "Digitadas", "Intencionado": "Enviadas à CIP", "Retornado": "Saldo retornado",
              "Efetivado": "Pagas"} if produto == "comum" else
             {"Cadastradas": "Cadastradas", "Intencionado": "Intencionado", "Retornado": "Retornado",
              "Efetivado": "Efetivado"})
    cores = [C.CINZA, C.AZUL, C.AZUL_CLARO, C.LARANJA]
    fig = go.Figure()
    x = [ui.mes_br(p) for p in ev.index.to_timestamp()]
    for (col, nome), cor in zip(nomes.items(), cores):
        fig.add_bar(x=x, y=ev[col], name=nome, marker_color=cor, text=ev[col].map(ui.num), textposition="outside")
    fig.update_layout(title=ui.titulo("EVOLUÇÃO MÊS A MÊS", "mês corrente em andamento; sem filtro de período"), barmode="group")
    ui.layout(fig, 360)
    fig.update_traces(textangle=0, cliponaxis=False)
    fig.update_yaxes(visible=False)
    st.plotly_chart(fig, width="stretch", config=ui.CONFIG_GRAFICO)

    safra = (ev["Intencionado"] / ev["Cadastradas"]).fillna(0)
    fig = go.Figure()
    fig.add_bar(y=x, x=safra, orientation="h", name="Já foi à CIP", marker_color=C.AZUL,
                text=safra.map(lambda v: ui.pct(v, 1)), textposition="inside")
    fig.add_bar(y=x, x=1 - safra, orientation="h", name="Ainda não foi", marker_color=C.AMARELO,
                text=(1 - safra).map(lambda v: ui.pct(v, 1)), textposition="inside")
    fig.update_layout(title="QUANTO DA SAFRA DO MÊS JÁ FOI À CIP", barmode="stack")
    ui.layout(fig, 260)
    fig.update_xaxes(visible=False)
    st.plotly_chart(fig, width="stretch", config=ui.CONFIG_GRAFICO)
    if produto == "comum":
        ui.rodape("Portabilidade comum, sem agrupador. Competência pela data de cadastro. "
                  "Efetivado quando o saldo devedor foi quitado.")
    else:
        ui.rodape("Competência pela data de cadastro. Efetivado quando o saldo devedor foi quitado.")


# ================================================================== PRÉ-CIP (múltipla)
def pre_cip():
    ini, fim = CX.periodo()
    fr = CX.frames("mult", so_rede=False)
    ui.faixa("Pré-CIP · PORTABILIDADE MÚLTIPLA", ini, fim)
    cad = fr["cad"]
    cad = cad[p17(cad)]
    sem = cad[cad["QTD_PEDIDOS_CIP"] == 0]
    canc = sem[cancelado_status(sem)]
    fila = sem[~cancelado_status(sem)]
    n = len(cad)
    c = st.columns(4)
    ui.card(c[0], "Cadastradas", ui.num(n), f"{ini:%d/%m} a {fim:%d/%m}", C.CINZA)
    ui.card(c[1], "Sem pedido CIP", ui.num(len(sem)), f"não chegou à CIP, {ui.pct(MT.div(len(sem), n), 1)} do total",
            C.AMARELO)
    ui.card(c[2], "Perda definitiva", ui.num(len(canc)), f"cancelado, {ui.pct(MT.div(len(canc), n), 1)} do total",
            C.VERMELHO)
    ui.card(c[3], "Fila viva", ui.num(len(fila)), f"em aberto, {ui.pct(MT.div(len(fila), n), 1)} do total", C.AMARELO)

    ui.secao("Por que cancelou antes da CIP", "considera apenas as canceladas")
    m = canc.groupby("MOTIVO_PRE_CIP").agg(**{"Perda definitiva": ("CODIGO", "size"),
                                               "Valor da perda definitiva": ("basecomissao", "sum")})
    m = m.sort_values("Perda definitiva", ascending=False).rename_axis("Motivo")
    ui.matriz(MT.com_total(m, {"Perda definitiva": len(canc), "Valor da perda definitiva": canc["basecomissao"].sum()}),
              {"Perda definitiva": "num", "Valor da perda definitiva": "moeda"})

    g1, g2, g3 = st.columns(3)
    with g1:
        st_ = fila.groupby("STATUS_NOME", dropna=False).size().rename("Contratos").reset_index()
        st_["STATUS_NOME"] = st_["STATUS_NOME"].fillna("(sem status)")
        ui.barras_h(st_, "STATUS_NOME", "Contratos", C.AMARELO, "ONDE A FILA VIVA ESTÁ PARADA", "num")
    faixa = fila.assign(FAIXA=fila["ORDEM_CADASTRO"].map(dict(enumerate(R.FAIXAS_CADASTRO, 1))))
    cor_faixa = {1: C.CINZA, 2: C.CINZA, 3: C.AMARELO, 4: C.VERMELHO}
    for col, titulo, agg in ((g2, "IDADE DA FILA VIVA", "size"), (g3, "QUANTO ESTÁ PARADO", "valor")):
        with col:
            if agg == "size":
                d = faixa.groupby(["ORDEM_CADASTRO", "FAIXA"]).size().rename("v").reset_index()
            else:
                d = faixa.groupby(["ORDEM_CADASTRO", "FAIXA"])["basecomissao"].sum().rename("v").reset_index()
            fig = go.Figure(go.Bar(x=d["FAIXA"], y=d["v"], marker_color=[cor_faixa[o] for o in d["ORDEM_CADASTRO"]],
                                   text=d["v"].map(ui.num if agg == "size" else ui.moeda), textposition="outside"))
            fig.update_layout(title=titulo)
            ui.layout(fig, 360)
            fig.update_yaxes(visible=False)
            st.plotly_chart(fig, width="stretch", config=ui.CONFIG_GRAFICO)
    ui.rodape("Competência pela data de cadastro. Perda definitiva: status cancelado sem pedido à CIP. "
              "Fila viva: sem pedido à CIP e não cancelada.")


# ================================================================== PERDAS E CUSTO
def perdas_custo(produto: str):
    ini, fim = CX.periodo()
    fr = CX.frames(produto, so_rede=False)
    t = _totais(produto, fr)
    base = _base(produto)
    ui.faixa(f"Perdas e Custo · {_nome(produto)}", ini, fim)
    cad = fr["cad"][base(fr["cad"])]
    it = cad[intenc(cad)]
    custo_dec = it[it["MOTIVO"] == "Decurso de prazo"]["QTD_PEDIDOS_CIP"].sum() * C.TARIFA_CIP
    c = st.columns(5 if produto == "comum" else 4)
    i = 0
    if produto == "comum":
        canc = cad["TIPOANALISE"].isin(C.CANCELADOS).sum()
        ui.card(c[0], "Canceladas", ui.num(canc), f"{ui.pct(MT.div(canc, len(cad)), 1)} das cadastradas", C.VERMELHO)
        i = 1
    ui.card(c[i], "Pedidos à CIP", ui.num(t["Pedidos CIP"]), "pedidos enviados, a R$15,72 cada", C.AZUL)
    ui.card(c[i + 1], "Custo CIP", ui.moeda(t["Custo CIP"]),
            f"{ui.num(t['Efetivado'])} efetivados de {ui.num(t['Intencionado'])} intencionados", C.AMARELO)
    ui.card(c[i + 2], "Custo por efetivado", ui.moeda(t["Custo por efetivado"]),
            f"{ui.pct(t['Taxa de efetivação'], 1)} de efetivação", C.AMARELO)
    ui.card(c[i + 3], "Custo do decurso", ui.moeda(custo_dec),
            f"{ui.pct(MT.div(custo_dec, t['Custo CIP']), 1)} do custo, sem retorno", C.VERMELHO)

    g1, g2 = st.columns(2)
    with g1:
        sem_ret = t["Intencionado"] - t["Retornado"]
        sem_pg = t["Retornado"] - t["Efetivado"]
        fig = go.Figure(go.Waterfall(
            x=["Intencionado", "Sem retorno SD", "Sem pgto SD", "Efetivado"],
            measure=["absolute", "relative", "relative", "total"],
            y=[t["Intencionado"], -sem_ret, -sem_pg, 0],
            text=[ui.num(t["Intencionado"]), ui.num(-sem_ret), ui.num(-sem_pg), ui.num(t["Efetivado"])],
            textposition="outside", connector=dict(line=dict(color=ui.T["borda"])),
            increasing=dict(marker_color=C.CINZA), decreasing=dict(marker_color=C.VERMELHO),
            totals=dict(marker_color=C.LARANJA)))
        fig.update_layout(title="ONDE O FUNIL VAZA DEPOIS DA CIP")
        ui.layout(fig, 380)
        fig.update_yaxes(visible=False)
        st.plotly_chart(fig, width="stretch", config=ui.CONFIG_GRAFICO)
    enc = it[it["MOTIVO_ENCERRADO"] == "Encerrado"]
    perd = (enc.groupby("MOTIVO").size() - enc[quit_(enc)].groupby("MOTIVO").size()
            .reindex(enc["MOTIVO"].unique(), fill_value=0)).rename("Perdidos").reset_index()
    perd = perd[perd["Perdidos"] > 0]
    with g2:
        ui.barras_h(perd, "MOTIVO", "Perdidos", C.VERMELHO, "POR QUE PERDEMOS", "num", 380)
    org = enc.assign(PERD=(~quit_(enc)).astype(int)).groupby("ORIGEM_PERDA")["PERD"].sum().reset_index()
    org = org[org["PERD"] > 0].sort_values("PERD")
    fig = go.Figure(go.Bar(y=org["ORIGEM_PERDA"], x=org["PERD"], orientation="h", text=org["PERD"].map(ui.num),
                           textposition="outside",
                           marker_color=[C.AMARELO if o == "Interno, tem ação" else C.VERMELHO
                                         for o in org["ORIGEM_PERDA"]]))
    fig.update_layout(title="DE QUEM É A PERDA")
    ui.layout(fig, 260)
    fig.update_xaxes(visible=False)
    st.plotly_chart(fig, width="stretch", config=ui.CONFIG_GRAFICO)

    ui.secao("Por canal")
    med = MT.funil(produto, "cad")
    tab = MT.derivadas(MT.calcular(fr, med, ["CANAL"]))
    dec = it[it["MOTIVO"] == "Decurso de prazo"].groupby("CANAL")["QTD_PEDIDOS_CIP"].sum() * C.TARIFA_CIP
    tab["Custo do decurso"] = dec
    efe = cad[intenc(cad) & quit_(cad)]
    tab["Pagos fora do dia"] = efe[efe["DIAS_ATE_PAGAMENTO"] > 0].groupby("CANAL").size()
    tab["Pagos fora do dia"] = tab["Pagos fora do dia"].fillna(0).where(tab["Efetivado"] > 0)
    tot = dict(t)
    tot["Custo do decurso"] = custo_dec
    tot["Pagos fora do dia"] = int((efe["DIAS_ATE_PAGAMENTO"] > 0).sum())
    cols = ["Pedidos CIP", "Custo CIP", "Efetivado", "Custo por efetivado", "Custo do decurso", "Pagos fora do dia"]
    tab = tab.sort_values("Pedidos CIP", ascending=False)[cols]
    tab.index = tab.index.fillna("(Em branco)")
    ui.matriz(MT.com_total(tab.rename_axis("Canal"), tot),
              {"Pedidos CIP": "num", "Custo CIP": "moeda", "Efetivado": "num", "Custo por efetivado": "moeda",
               "Custo do decurso": "moeda", "Pagos fora do dia": "num"})
    ui.rodape("Competência pela data de cadastro. Pedido é cada envio liberado à CIP, contado uma vez por dia, "
              "a R$15,72. Tarifa a confirmar com o Financeiro.")


# ================================================================== REFIN (múltipla)
def refin():
    ini, fim = CX.periodo()
    fr = CX.frames("mult", so_rede=False)
    ui.faixa("Refin da Portabilidade · PORTABILIDADE MÚLTIPLA", ini, fim)
    cad = fr["cad"]
    ef = cad[p17(cad) & intenc(cad) & quit_(cad)]
    por_refin = ef[ef["TIPO_AF_PAGA"] == 18]
    por_irma = ef[ef["TIPO_AF_PAGA"] == 17]
    provis = por_irma[por_irma["PORTS_NO_PRAZO_GRUPO"] >= 1]
    sem = len(ef) - len(por_refin) - len(por_irma)
    c = st.columns(5)
    ui.card(c[0], "Efetivado", ui.num(len(ef)), "contratos pagos no período", C.LARANJA)
    ui.card(c[1], "Pago pelo refin", ui.num(len(por_refin)),
            f"{ui.pct(MT.div(len(por_refin), len(ef)), 0)} dos efetivados", C.LARANJA)
    ui.card(c[2], "Fora do fluxo", ui.num(len(por_irma)), "pagos por uma portabilidade irmã", C.AMARELO)
    ui.card(c[3], "Valor fora do fluxo", ui.moeda(por_irma["basecomissao"].sum()),
            f"{ui.pct(MT.div(por_irma['basecomissao'].sum(), ef['basecomissao'].sum()), 0)} do valor efetivado",
            C.AMARELO)
    ui.card(c[4], "Ainda pode cair", ui.num(len(provis)),
            "nenhum caso dentro do prazo" if len(provis) == 0 else
            f"{ui.moeda(provis['basecomissao'].sum())} em base de comissão", C.AMARELO)

    g1, g2 = st.columns(2)
    with g1:
        fig = go.Figure(go.Bar(x=["Refin", "Irmã", "Sem pagador identificado"],
                               y=[len(por_refin), len(por_irma), sem],
                               marker_color=[C.LARANJA, C.AMARELO, C.CINZA],
                               text=[ui.num(v) for v in (len(por_refin), len(por_irma), sem)], textposition="outside",
                               customdata=[ui.moeda(por_refin["basecomissao"].sum()),
                                           ui.moeda(por_irma["basecomissao"].sum()),
                                           ui.moeda(ef["basecomissao"].sum() - por_refin["basecomissao"].sum()
                                                    - por_irma["basecomissao"].sum())],
                               hovertemplate="%{x}: %{y}<br>%{customdata}<extra></extra>"))
        fig.update_layout(title="QUEM PAGOU O GRUPO")
        ui.layout(fig, 340)
        fig.update_yaxes(visible=False)
        st.plotly_chart(fig, width="stretch", config=ui.CONFIG_GRAFICO)
    consolidada = por_irma[~por_irma.index.isin(provis.index)]
    gap = consolidada.groupby("CANAL")["basecomissao"].sum().rename("Valor").reset_index()
    with g2:
        ui.barras_h(gap, "CANAL", "Valor", C.AMARELO, "ONDE ESTÁ O GAP (irmã consolidada)", "moeda", 340)

    ui.secao("Por canal")
    if ef.empty:   # 07/12/2026: período sem contrato pago (ex.: começo do mês) quebrava a tabela
        st.caption("Nenhum contrato pago no período.")
        return

    def linha(d):
        r = d[d["TIPO_AF_PAGA"] == 18]
        i = d[d["TIPO_AF_PAGA"] == 17]
        return pd.Series({
            "Contratos pagos": len(d), "Pagos pelo refin": len(r), "Pagos por irmã": len(i),
            "Sem pagador": len(d) - len(r) - len(i), "Valor total pago": d["basecomissao"].sum(),
            "Valor pelo refin": r["basecomissao"].sum(), "Valor pago por irmã": i["basecomissao"].sum()})

    tab = ef.groupby(ef["CANAL"].fillna("(Em branco)")).apply(linha)
    # Cobertura das safras fechadas: meses de cadastro anteriores ao mês corrente, sem o filtro de período.
    tudo_ = CX.base()["mult"]
    hoje = CX.base()["hoje"]
    mad = tudo_[p17(tudo_) & intenc(tudo_) & quit_(tudo_)
                & (tudo_["DATA_CAD"] < pd.Timestamp(hoje).replace(day=1))]
    cob = mad.groupby(mad["CANAL"].fillna("(Em branco)")).apply(
        lambda d: MT.div((d["TIPO_AF_PAGA"] == 18).sum(), len(d)))
    tab["Cobertura safras fechadas"] = cob
    tot = linha(ef).to_dict()
    tot["Cobertura safras fechadas"] = MT.div((mad["TIPO_AF_PAGA"] == 18).sum(), len(mad))
    fm = {c: "num" for c in ["Contratos pagos", "Pagos pelo refin", "Pagos por irmã", "Sem pagador"]}
    fm.update({c: "moeda" for c in ["Valor total pago", "Valor pelo refin", "Valor pago por irmã"]})
    fm["Cobertura safras fechadas"] = "pct"
    ui.matriz(MT.com_total(tab.sort_values("Contratos pagos", ascending=False).rename_axis("Canal"), tot), fm)
    ui.rodape("Refin é a operação consolidada que quita as portabilidades do grupo. Quando quem paga é uma irmã, "
              "o caso foge do fluxo. No mês corrente a cobertura aparece baixa por maturação.")


# ================================================================== BANCOS
def bancos(produto: str):
    ini, fim = CX.periodo()
    fr = CX.frames(produto, so_rede=False)
    t = _totais(produto, fr)
    base = _base(produto)
    ui.faixa(f"Bancos · {_nome(produto)}", ini, fim)
    cad = fr["cad"][base(fr["cad"])]
    portados = cad[cad["BANCO_PORTADO"] != 999]["BANCO_PORTADO"].nunique()
    por_banco = cad.groupby("BANCO_NOME").size().sort_values(ascending=False)
    top5 = MT.div(por_banco.head(5).sum(), por_banco.sum())
    c = st.columns(4)
    ui.card(c[0], "Bancos portados", ui.num(portados), f"5 maiores concentram {ui.pct(top5, 1)}")
    ui.card(c[1], "Valor cadastrado", ui.moeda(t["Valor cadastrado"]),
            f"{ui.num(t['Cadastradas'])} portabilidades cadastradas")
    ui.card(c[2], "Taxa de retorno", ui.pct(t["Taxa de retorno"]),
            f"{ui.num(t['Retornado'])} retornos de {ui.num(t['Intencionado'])} intencionados", C.AZUL)
    ui.card(c[3], "Taxa de efetivação", ui.pct(t["Taxa de efetivação"]),
            f"{ui.moeda(t['Valor efetivado'])} efetivados", C.LARANJA)
    ui.secao("Por banco")
    tab = MT.derivadas(MT.calcular(fr, MT.funil(produto, "cad"), ["BANCO_NOME"]))
    tab = tab.sort_values("Cadastradas", ascending=False)
    cols = ["Cadastradas", "Valor cadastrado", "Taxa de chegada à CIP", "Intencionado", "Valor intencionado",
            "Retornado", "Valor retornado", "Taxa de retorno", "Efetivado", "Valor efetivado", "Taxa de efetivação",
            "Efetivação sobre retornado", "Intenções vivas", "Valor em risco"]
    tab = MT.com_total(tab[cols].rename_axis("Banco"), t).rename(columns={
        "Intenções vivas": "Intenções vivas no período", "Valor em risco": "Valor em risco no período"})
    fm = {}
    for col in tab.columns[1:]:
        fm[col] = "pct" if col.startswith(("Taxa", "Efetivação")) else "moeda" if col.startswith("Valor") else "num"
    ui.matriz(tab, fm, {"Taxa de retorno": "desempenho", "Efetivação sobre retornado": "desempenho"}, altura=600)
    ui.rodape("Nome do banco pelo código de compensação do BACEN. Chegada à CIP sobre as cadastradas, "
              "retorno sobre o intencionado, efetivação sobre o retornado.")


# ================================================================== REDE E COMERCIAL
def rede_comercial(produto: str):
    ini, fim = CX.periodo()
    fr = CX.frames(produto, so_rede=False)
    ui.faixa(f"Rede e Comercial · {_nome(produto)}", ini, fim)
    canais = sorted(fr["cad"]["CANAL"].dropna().unique())
    escolha = st.multiselect("Canal", canais, default=canais, key=f"rc_canal_{produto}")
    fr = {k: v[v["CANAL"].isin(escolha)] for k, v in fr.items()}
    t = _totais(produto, fr)
    c = st.columns(4)
    ui.card(c[0], "Intencionado", ui.num(t["Intencionado"]), "contratos que chegaram à CIP", C.AZUL)
    ui.card(c[1], "Taxa de retorno", ui.pct(t["Taxa de retorno"]),
            f"{ui.num(t['Retornado'])} saldos retornados", C.AZUL)
    ui.card(c[2], "Taxa de efetivação", ui.pct(t["Taxa de efetivação"]), f"{ui.num(t['Efetivado'])} contratos pagos",
            C.LARANJA)
    ui.card(c[3], "Valor efetivado", ui.moeda(t["Valor efetivado"]),
            f"de {ui.moeda(t['Valor intencionado'])} intencionados", C.LARANJA)
    ui.secao("Por canal")
    nivel = st.radio("Abrir por", ["Canal", "Canal e gestor"], horizontal=True, key=f"rc_nivel_{produto}")
    chaves = ["CANAL"] if nivel == "Canal" else ["CANAL", "GESTOR"]
    tab = MT.derivadas(MT.calcular(fr, MT.funil(produto, "cad"), chaves))
    cols = ["Cadastradas", "Intencionado", "Valor intencionado", "Retornado", "Taxa de retorno", "Efetivado",
            "Taxa de efetivação", "Valor efetivado"]
    tab = tab.sort_values("Intencionado", ascending=False)[cols].reset_index()
    for k in chaves:
        tab[k] = tab[k].fillna("(Em branco)")
    tab = MT.com_total(tab.set_index(chaves), t).rename(columns={"CANAL": "Canal", "GESTOR": "Gestor"})
    fm = {c: ("pct" if c.startswith("Taxa") else "moeda" if c.startswith("Valor") else "num") for c in cols}
    ui.matriz(tab, fm, {"Taxa de retorno": "desempenho", "Taxa de efetivação": "desempenho"})

    df = CX.base()[produto]
    df = df[_base(produto)(df) & df["CANAL"].isin(escolha) & intenc(df)]
    ev = df.assign(MES=df["DATA_CAD"].dt.to_period("M").dt.to_timestamp()).groupby(["MES", "CANAL"]).apply(
        lambda d: quit_(d).mean()).rename("Taxa de efetivação").reset_index()
    ev["MES"] = ev["MES"].map(ui.mes_br)
    fig = px.line(ev, x="MES", y="Taxa de efetivação", color="CANAL", markers=True,
                  color_discrete_sequence=C.PALETA_CANAL,
                  title=ui.titulo("EVOLUÇÃO DA CONVERSÃO POR CANAL",
                                "mês corrente em andamento; a conversão sobe conforme a safra amadurece"))
    ui.layout(fig, 340)
    fig.update_yaxes(tickformat=".0%")
    fig.update_xaxes(type="category", title=None)
    st.plotly_chart(fig, width="stretch", config=ui.CONFIG_GRAFICO)


# ================================================================== RISCO ABERTO (múltipla)
def risco_aberto():
    fr = CX.frames("mult", so_rede=False)
    ui.faixa("Risco Aberto · PORTABILIDADE MÚLTIPLA")
    d = fr["tudo"]
    d = d[p17(d) & vivas(d)]
    fora = d[d["IDADE_PEDIDO"] > C.PRAZO_CIP_DIAS_UTEIS]
    c = st.columns(4)
    ui.card(c[0], "Intenções vivas", ui.num(len(d)), "pedido à CIP sem retorno do saldo", C.AMARELO)
    ui.card(c[1], "Valor em risco", ui.moeda(d["basecomissao"].sum()), "base de comissão", C.VERMELHO)
    ui.card(c[2], "Idade média do pedido", f"{ui._br(f'{d.IDADE_PEDIDO.mean():.1f}')} dias úteis" if len(d) else "",
            "desde o dia seguinte ao primeiro pedido", C.AMARELO)
    ui.card(c[3], "Fora do prazo de 5 dias úteis", ui.num(len(fora)), ui.moeda(fora["basecomissao"].sum()),
            C.VERMELHO)
    g1, g2 = st.columns(2)
    with g1:
        fx = d.groupby(["ORDEM_FAIXA", "FAIXA_IDADE"]).size().rename("v").reindex(
            pd.MultiIndex.from_tuples([(1, "Até 1 dia útil"), (2, "2 a 3 dias úteis"), (3, "4 dias úteis"),
                                       (4, "5 dias, último do prazo"), (5, "6 dias ou mais, fora do prazo")],
                                      names=["ORDEM_FAIXA", "FAIXA_IDADE"]), fill_value=0).reset_index()
        cores = {5: C.VERMELHO, 4: C.AMARELO}
        fig = go.Figure(go.Bar(x=fx["FAIXA_IDADE"], y=fx["v"], text=fx["v"].map(ui.num), textposition="outside",
                               marker_color=[cores.get(o, C.CINZA) for o in fx["ORDEM_FAIXA"]]))
        fig.update_layout(title="HÁ QUANTO TEMPO ESTÁ NA CIP")
        ui.layout(fig, 360)
        fig.update_yaxes(visible=False)
        st.plotly_chart(fig, width="stretch", config=ui.CONFIG_GRAFICO)
    with g2:
        b = d.groupby("BANCO_NOME").size().rename("Contratos").reset_index().nlargest(15, "Contratos")
        ui.barras_h(b, "BANCO_NOME", "Contratos", C.AMARELO, "QUEM ESTÁ SEGURANDO O SALDO", "num", 360)
    ui.secao("Por canal")
    nivel = st.radio("Abrir por", ["Canal", "Canal e gestor", "Canal, gestor e corretor"], horizontal=True,
                     key="ra_nivel")
    chaves = {"Canal": ["CANAL"], "Canal e gestor": ["CANAL", "GESTOR"],
              "Canal, gestor e corretor": ["CANAL", "GESTOR", "CORRETOR_NOME"]}[nivel]
    dd = d.copy()
    for k in chaves:
        dd[k] = dd[k].fillna("(Em branco)")
    tab = dd.groupby(chaves).agg(**{"Intenções vivas": ("CODIGO", "size"), "Valor em risco": ("basecomissao", "sum"),
                                    "Bancos envolvidos": ("BANCO_PORTADO", "nunique"),
                                    "Pedido mais antigo": ("IDADE_PEDIDO", "max")})
    tab = tab.sort_values("Intenções vivas", ascending=False)
    tot = {"Intenções vivas": len(d), "Valor em risco": d["basecomissao"].sum(),
           "Bancos envolvidos": d["BANCO_PORTADO"].nunique(), "Pedido mais antigo": d["IDADE_PEDIDO"].max()}
    tab = MT.com_total(tab, tot).rename(columns={"CANAL": "Canal", "GESTOR": "Gestor", "CORRETOR_NOME": "Corretor"})
    ui.matriz(tab, {"Intenções vivas": "num", "Valor em risco": "moeda", "Bancos envolvidos": "num",
                    "Pedido mais antigo": "num"})
    ui.rodape("Posição de agora, sem filtro de período. Oscila ao longo do dia porque a CIP responde durante o dia. "
              "Prazo de 5 dias úteis a partir do dia seguinte ao primeiro pedido, descontando feriados.")


# ================================================================== CONTRATOS E GRUPOS (múltipla)
def contratos_grupos():
    ini, fim = CX.periodo()
    fr = CX.frames("mult", so_rede=False)
    t = _totais("mult", fr)
    ui.faixa("Contratos e Grupos · PORTABILIDADE MÚLTIPLA", ini, fim)
    cad = fr["cad"]
    it = cad[p17(cad) & intenc(cad)]
    ef = it[quit_(it)]
    gi, ge = it["idAgrupador"].nunique(), ef["idAgrupador"].nunique()
    c = st.columns(4)
    ui.card(c[0], "Contratos efetivados", ui.num(len(ef)), "", C.LARANJA)
    ui.card(c[1], "Grupos efetivados", ui.num(ge), "", C.LARANJA)
    ui.card(c[2], "Contratos por grupo", ui._br(f"{MT.div(len(ef), ge):.2f}") if ge else "")
    ui.card(c[3], "Custo por negócio", ui.moeda(MT.div(t["Custo CIP"], ge)), "custo CIP por grupo efetivado", C.AMARELO)
    st.caption(f"Leitura dupla da efetivação: por contrato {ui.pct(t['Taxa de efetivação'], 0)}, "
               f"por grupo {ui.pct(MT.div(ge, gi), 0)}.")
    nomes = {5: "5 ou mais", 4: "4 contratos", 3: "3 contratos", 2: "2 contratos", 1: "1 contrato"}
    g = ef.drop_duplicates("idAgrupador")["CONTRATOS_TAMANHO"].value_counts().reindex([1, 2, 3, 4, 5], fill_value=0)
    fig = go.Figure(go.Bar(x=[nomes[i] for i in g.index], y=g.values, marker_color=C.CINZA,
                           text=[ui.num(v) for v in g.values], textposition="outside"))
    fig.update_layout(title=ui.titulo("QUANTOS CONTRATOS TEM CADA GRUPO", "grupos efetivados"))
    ui.layout(fig, 340)
    fig.update_yaxes(visible=False)
    st.plotly_chart(fig, width="stretch", config=ui.CONFIG_GRAFICO)
    ui.rodape("Contrato é cada portabilidade do grupo; negócio é o grupo (agrupador). "
              "Custo por negócio: custo CIP dividido pelos grupos efetivados.")
