"""
ui.py
=====
Peças visuais comuns: cabeçalho azul, cards, formatação pt-BR, matriz com linha de total
e a régua de cores (amarelo na média ou acima, vermelho abaixo; invertida em perda).
"""

from datetime import date

import numpy as np
import pandas as pd
import streamlit as st

import config as C

# 07/12/2026: na nuvem o tema do repositório é o claro do Portal; as cores das peças acompanham.
if C.NUVEM:
    T = dict(card="#ffffff", borda="#d6deeb", titulo="#4b5a75", sub="#6b7a94", valor="#0f1a33",
             fonte="#0f1a33", total="#e8eef8", bom="#A86B00", ruim="#C0392B")
else:
    T = dict(card="#141414", borda="#262626", titulo="#bdbdbd", sub="#9e9e9e", valor="#ffffff",
             fonte="#e0e0e0", total="#1b1b1b", bom=C.AMARELO, ruim=C.VERMELHO)
# bom/ruim: texto da régua nas matrizes (no claro o amarelo vira âmbar escuro para dar leitura)

# 08/12/2026 (Mike: "organize e corrija de maneira mais limpa"): cards do mesmo tamanho e com valor na
# cor neutra (a cor da régua vira só um filete à esquerda), títulos de seção num padrão só, mais respiro.
CSS = f"""
<style>
.block-container {{padding-top: 3.6rem; padding-bottom: 2.5rem; max-width: 1400px;}}
.faixa {{background:{C.AZUL_ESCURO}; color:#fff; padding:.6rem 1rem; border-radius:6px;
         font-weight:700; letter-spacing:.04em; text-transform:uppercase; margin:.2rem 0 1rem 0;
         display:flex; justify-content:space-between; align-items:center; font-size:.95rem;}}
.faixa small {{font-weight:400; text-transform:none; letter-spacing:0; opacity:.85; font-size:.85rem;}}
.card {{background:{T['card']}; border:1px solid {T['borda']}; border-left:4px solid {T['borda']};
        border-radius:8px; padding:.75rem 1rem; min-height:112px; margin-bottom:.6rem;
        display:flex; flex-direction:column; justify-content:flex-start;}}
.card .t {{font-size:.74rem; color:{T['titulo']}; text-transform:uppercase; letter-spacing:.04em;
           font-weight:600; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;}}
.card .v {{font-size:1.45rem; font-weight:700; margin:.25rem 0 .15rem 0; color:{T['valor']};
           white-space:nowrap; overflow:hidden; text-overflow:ellipsis;}}
.card .s {{font-size:.78rem; color:{T['sub']}; line-height:1.25;}}
.secao {{font-size:.85rem; font-weight:700; color:{T['titulo']}; text-transform:uppercase;
         letter-spacing:.04em; border-bottom:1px solid {T['borda']}; padding-bottom:.3rem;
         margin:1.4rem 0 .6rem 0;}}
.secao span {{font-weight:400; text-transform:none; letter-spacing:0; color:{T['sub']}; font-size:.8rem;}}
.rodape {{color:{T['sub']}; font-size:.78rem; margin-top:1rem; padding-top:.5rem;
          border-top:1px solid {T['borda']};}}
div[data-testid="stPlotlyChart"] {{margin-bottom:.4rem;}}
</style>
"""


def estilo():
    st.markdown(CSS, unsafe_allow_html=True)


# ------------------------------------------------------------------ formatação pt-BR
def _br(txt: str) -> str:
    return txt.replace(",", "X").replace(".", ",").replace("X", ".")


def _vazio(v) -> bool:
    return v is None or isinstance(v, str) or pd.isna(v)


def num(v) -> str:
    if _vazio(v):
        return ""
    return _br(f"{v:,.0f}")


def moeda(v) -> str:
    if _vazio(v):
        return ""
    return "R$ " + _br(f"{v:,.2f}")


def pct(v, casas: int = 2) -> str:
    if _vazio(v):
        return ""
    return _br(f"{v * 100:,.{casas}f}") + "%"


MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]


def mes_br(d) -> str:
    d = pd.Timestamp(d)
    return f"{MESES[d.month - 1]}/{d:%y}"


def data_br(d) -> str:
    return pd.Timestamp(d).strftime("%d/%m/%Y")


# ------------------------------------------------------------------ blocos
def faixa(titulo: str, ini: date | None = None, fim: date | None = None, extra: str = ""):
    periodo = f"{data_br(ini)} a {data_br(fim)}" if ini else "sem filtro de período (posição de hoje)"
    st.markdown(f'<div class="faixa"><span>{titulo}</span><small>{periodo}{extra}</small></div>',
                unsafe_allow_html=True)


def card(col, titulo: str, valor: str, sub: str = "", cor: str | None = None):
    """Valor sempre na cor neutra; a cor da régua (se houver) marca só o filete da esquerda."""
    filete = cor or C.AZUL
    valor = valor if str(valor).strip() else "—"
    col.markdown(f'<div class="card" style="border-left-color:{filete}" title="{titulo}">'
                 f'<div class="t">{titulo}</div><div class="v">{valor}</div>'
                 f'<div class="s">{sub or "&nbsp;"}</div></div>', unsafe_allow_html=True)


def secao(titulo: str, nota: str = ""):
    """Título de seção (tabela ou bloco de gráficos), o mesmo em todas as telas."""
    extra = f" <span>· {nota}</span>" if nota else ""
    st.markdown(f'<div class="secao">{titulo}{extra}</div>', unsafe_allow_html=True)


def rodape(texto: str):
    st.markdown(f'<div class="rodape">{texto}</div>', unsafe_allow_html=True)


# ------------------------------------------------------------------ matriz
def matriz(df: pd.DataFrame, formatos: dict, cores: dict | None = None, altura: int | None = None,
           ultima_e_total: bool = True):
    """
    formatos: coluna -> 'num' | 'moeda' | 'pct'
    cores:    coluna -> 'desempenho' (>= total amarelo) | 'perda' (> total vermelho)
    A referência da cor é a linha de total (o ALLSELECTED do Power BI).
    """
    cores = cores or {}
    fmt = {"num": num, "moeda": moeda, "pct": pct}
    # 08/12/2026: colunas de número sempre numéricas (o '' do total virava aviso do Arrow) e nada de
    # "None" nas colunas de texto.
    df = df.copy()
    for c in df.columns:
        if c in formatos:
            df[c] = pd.to_numeric(df[c].replace("", np.nan), errors="coerce")
        else:
            df[c] = df[c].astype(object).where(df[c].notna(), "").astype(str).replace({"None": "", "nan": ""})
    total = df.iloc[-1] if ultima_e_total and len(df) else None

    def pinta(col: pd.Series):
        regra = cores.get(col.name)
        if regra is None or total is None:
            return [""] * len(col)
        ref = total[col.name]
        out = []
        for i, v in enumerate(df[col.name]):   # compara pelos números, não pelo texto exibido
            if (ultima_e_total and i == len(col) - 1) or _vazio(v) or _vazio(ref):
                out.append("")
            elif regra == "desempenho":
                out.append(f"color:{T['bom'] if v >= ref else T['ruim']}; font-weight:600")
            else:
                out.append(f"color:{T['ruim'] if v > ref else T['bom']}; font-weight:600")
        return out

    def negrito_total(linha):
        if ultima_e_total and linha.name == len(df) - 1:
            return [f"font-weight:700; background-color:{T['total']}"] * len(linha)
        return [""] * len(linha)

    # O st.dataframe mostra "None" em célula nula mesmo com na_rep; por isso a tabela exibida já vai
    # formatada em texto ("–" quando não há valor), alinhada à direita, e as cores vêm dos números.
    txt = df.copy()
    config = {}
    for c, f in formatos.items():
        if c in txt.columns:
            txt[c] = [fmt[f](v) if not _vazio(v) else "–" for v in df[c]]
            try:
                config[c] = st.column_config.TextColumn(alignment="right")
            except TypeError:
                pass
    sty = txt.style.apply(pinta, axis=0).apply(negrito_total, axis=1)
    st.dataframe(sty, hide_index=True, width="stretch", column_config=config or None,
                 height=altura or min(35 * (len(df) + 1) + 4, 640))


def barras_h(df: pd.DataFrame, eixo: str, valor: str, cor: str, titulo: str, formato: str = "moeda",
             altura: int = 360):
    import plotly.express as px
    if df.empty:
        vazio(titulo, altura)
        return
    d = df.sort_values(valor)
    rot = d[valor].map({"moeda": moeda, "num": num, "pct": pct}[formato])
    fig = px.bar(d, x=valor, y=eixo, orientation="h", text=rot, title=titulo)
    fig.update_traces(marker_color=cor, textposition="outside", cliponaxis=False)
    # altura acompanha o número de barras, para o rótulo não espremer
    layout(fig, max(altura, 70 + 30 * len(d)))
    fig.update_xaxes(visible=False, range=[0, d[valor].max() * 1.35 if len(d) and d[valor].max() > 0 else 1])
    fig.update_yaxes(title=None)
    st.plotly_chart(fig, width="stretch", config=CONFIG_GRAFICO)


def vazio(titulo: str, altura: int = 200):
    """Gráfico sem dados: mesmo título dos outros e um aviso discreto, sem caixa azul."""
    st.markdown(f'<div style="height:{altura}px; padding:.4rem .2rem"><div style="font-size:13px; '
                f'font-weight:700; color:{T["titulo"]}">{titulo}</div><div style="color:{T["sub"]}; '
                f'font-size:.85rem; margin-top:.6rem">Sem dados no período selecionado.</div></div>',
                unsafe_allow_html=True)


CONFIG_GRAFICO = {"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d"]}


def titulo(texto: str, nota: str = "") -> str:
    """Título de gráfico: texto curto em maiúsculas e, se houver, uma nota menor na mesma linha."""
    return texto + (f"  <span style='font-size:11px;font-weight:400;color:{T['sub']}'>{nota}</span>"
                    if nota else "")


def layout(fig, altura: int):
    fig.update_layout(height=altura, margin=dict(l=10, r=40, t=50, b=10), paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", font=dict(color=T["fonte"], size=12),
                      title=dict(x=0, xanchor="left", font=dict(size=13, color=T["titulo"])),
                      legend=dict(title_text="", orientation="h", yanchor="bottom", y=1.0, xanchor="right", x=1),
                      separators=",.", hoverlabel=dict(font_size=12), bargap=0.25)
    t = fig.layout.title.text
    if t and not t.startswith("<b>"):
        partes = t.split("  <span", 1)
        fig.update_layout(title_text=f"<b>{partes[0]}</b>" + ("  <span" + partes[1] if len(partes) > 1 else ""))
    fig.update_traces(textfont_size=11, selector=dict(type="bar"))
    fig.update_xaxes(showgrid=False, automargin=True)
    fig.update_yaxes(showgrid=False, automargin=True)
