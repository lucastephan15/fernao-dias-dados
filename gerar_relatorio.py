"""
Relatório estático de acidentes — Rodovia Fernão Dias (BR-381)
Fonte: Dados Abertos da PRF (datatran)

Filtro Fernão Dias:
  - UF == SP, OU
  - UF == MG e km >= 480 (km cresce no sentido BH→divisa SP em Extrema;
    km < 480 em MG corresponde ao Vale do Aço, fora da concessão Fernão Dias)
"""

from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.io import to_html

BASE = Path(__file__).parent
ARQUIVOS = ["datatran2024.csv", "datatran2025.csv", "datatran2026.csv"]
SAIDA = BASE / "relatorio_fernao_dias.html"


def carregar() -> pd.DataFrame:
    dfs = []
    for nome in ARQUIVOS:
        df = pd.read_csv(
            BASE / nome,
            sep=";",
            encoding="latin1",
            decimal=",",
            low_memory=False,
        )
        dfs.append(df)
    df = pd.concat(dfs, ignore_index=True)

    df = df[df["br"] == 381].copy()
    df["km"] = pd.to_numeric(df["km"], errors="coerce")
    fernao = (df["uf"] == "SP") | ((df["uf"] == "MG") & (df["km"] >= 480))
    df = df[fernao].copy()

    df["data"] = pd.to_datetime(df["data_inversa"], errors="coerce")
    df["hora"] = pd.to_datetime(df["horario"], format="%H:%M:%S", errors="coerce").dt.hour
    df["ano"] = df["data"].dt.year
    df["mes"] = df["data"].dt.to_period("M").dt.to_timestamp()
    df["dia_semana_ord"] = df["data"].dt.dayofweek  # 0=seg
    for c in ["mortos", "feridos_leves", "feridos_graves", "feridos", "pessoas", "ilesos"]:
        df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0).astype(int)
    df["latitude"] = pd.to_numeric(df["latitude"], errors="coerce")
    df["longitude"] = pd.to_numeric(df["longitude"], errors="coerce")
    df["gravidade"] = "Sem vítimas"
    df.loc[df["feridos"] > 0, "gravidade"] = "Com feridos"
    df.loc[df["mortos"] > 0, "gravidade"] = "Com mortos"
    return df


PLOTLY_CONFIG = {
    "responsive": True,
    "displayModeBar": False,
    "scrollZoom": False,
    "doubleClick": False,
    "showAxisDragHandles": False,
    "showAxisRangeEntryBoxes": False,
    "staticPlot": False,
}
PLOTLY_CONFIG_MAPA = {**PLOTLY_CONFIG, "scrollZoom": True, "displayModeBar": True}


def fig_html(fig, config=None) -> str:
    fig.update_layout(
        autosize=True,
        font=dict(size=11),
        title_font_size=14,
    )
    fig.update_xaxes(automargin=True)
    fig.update_yaxes(automargin=True)
    return to_html(fig, full_html=False, include_plotlyjs=False,
                   config=config or PLOTLY_CONFIG)


def grafico_serie_mensal(df: pd.DataFrame) -> str:
    g = df.groupby("mes").agg(
        acidentes=("id", "count"),
        mortos=("mortos", "sum"),
        feridos=("feridos", "sum"),
    ).reset_index()
    fig = go.Figure()
    fig.add_bar(x=g["mes"], y=g["acidentes"], name="Acidentes", marker_color="#3b82f6")
    fig.add_scatter(
        x=g["mes"], y=g["mortos"], name="Mortos", mode="lines+markers",
        yaxis="y2", line=dict(color="#ef4444", width=2),
    )
    fig.update_layout(
        title="Acidentes e mortos por mês",
        xaxis_title="Mês",
        yaxis=dict(title="Acidentes"),
        yaxis2=dict(title="Mortos", overlaying="y", side="right"),
        legend=dict(orientation="h", y=-0.2),
        height=420, margin=dict(t=60, b=60),
    )
    return fig_html(fig)


def grafico_heatmap_km(df: pd.DataFrame) -> str:
    df2 = df.dropna(subset=["km"]).copy()
    df2["km_bin"] = (df2["km"] // 10 * 10).astype(int)
    pivot = df2.pivot_table(
        index="mes", columns="km_bin", values="id", aggfunc="count"
    ).fillna(0)
    fig = go.Figure(
        go.Heatmap(
            z=pivot.values,
            x=pivot.columns,
            y=pivot.index,
            colorscale="OrRd",
            colorbar=dict(title="Acidentes"),
        )
    )
    fig.update_layout(
        title="Heatmap: km da rodovia × mês (faixas de 10 km)",
        xaxis_title="km (sentido BH ← → SP em MG; km baixo = SP)",
        yaxis_title="Mês",
        height=520, margin=dict(t=60, b=60),
    )
    return fig_html(fig)


def grafico_top_causas(df: pd.DataFrame) -> str:
    g = df["causa_acidente"].value_counts().head(15).iloc[::-1]
    fig = go.Figure(go.Bar(x=g.values, y=g.index, orientation="h", marker_color="#3b82f6"))
    fig.update_layout(
        title="Top 15 causas de acidente",
        xaxis_title="Ocorrências",
        height=520, margin=dict(t=60, b=60, l=300),
    )
    return fig_html(fig)


def grafico_tipo_acidente(df: pd.DataFrame) -> str:
    g = df["tipo_acidente"].value_counts().head(12).iloc[::-1]
    fig = go.Figure(go.Bar(x=g.values, y=g.index, orientation="h", marker_color="#10b981"))
    fig.update_layout(
        title="Tipos de acidente",
        xaxis_title="Ocorrências",
        height=460, margin=dict(t=60, b=60, l=240),
    )
    return fig_html(fig)


def grafico_hora_diasem(df: pd.DataFrame) -> str:
    dias = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]
    df2 = df.dropna(subset=["hora"]).copy()
    pivot = df2.pivot_table(
        index="dia_semana_ord", columns="hora", values="id", aggfunc="count"
    ).reindex(range(7)).fillna(0)
    fig = go.Figure(
        go.Heatmap(
            z=pivot.values, x=pivot.columns, y=[dias[i] for i in pivot.index],
            colorscale="YlOrRd", colorbar=dict(title="Acidentes"),
        )
    )
    fig.update_layout(
        title="Acidentes por dia da semana × hora do dia",
        xaxis_title="Hora", yaxis_title="Dia",
        height=380, margin=dict(t=60, b=60),
    )
    return fig_html(fig)


def grafico_gravidade_hora(df: pd.DataFrame) -> str:
    df2 = df.dropna(subset=["hora"]).copy()
    g = df2.groupby(["hora", "gravidade"]).size().reset_index(name="n")
    fig = px.bar(
        g, x="hora", y="n", color="gravidade", barmode="stack",
        color_discrete_map={
            "Sem vítimas": "#9ca3af", "Com feridos": "#f59e0b", "Com mortos": "#dc2626",
        },
    )
    fig.update_layout(
        title="Gravidade por hora do dia",
        xaxis_title="Hora", yaxis_title="Acidentes",
        height=380, margin=dict(t=60, b=60),
    )
    return fig_html(fig)


def grafico_meteorologia(df: pd.DataFrame) -> str:
    g = df["condicao_metereologica"].value_counts().head(10).iloc[::-1]
    fig = go.Figure(go.Bar(x=g.values, y=g.index, orientation="h", marker_color="#6366f1"))
    fig.update_layout(
        title="Condição meteorológica no momento do acidente",
        xaxis_title="Ocorrências",
        height=380, margin=dict(t=60, b=60, l=200),
    )
    return fig_html(fig)


def grafico_mapa(df: pd.DataFrame) -> str:
    df2 = df.dropna(subset=["latitude", "longitude"]).copy()
    df2 = df2[(df2["latitude"].between(-25, -19)) & (df2["longitude"].between(-48, -43))]
    df2 = df2[df2["gravidade"].isin(["Com feridos", "Com mortos"])]
    if len(df2) > 8000:
        df2 = df2.sample(8000, random_state=1)
    fig = px.scatter_map(
        df2, lat="latitude", lon="longitude", color="gravidade",
        color_discrete_map={"Com feridos": "#f59e0b", "Com mortos": "#dc2626"},
        hover_data={"data_inversa": True, "municipio": True, "km": True,
                    "causa_acidente": True, "latitude": False, "longitude": False},
        zoom=5.5, height=620, opacity=0.6,
        map_style="open-street-map",
    )
    fig.update_layout(
        title="Mapa geográfico — acidentes com vítimas",
        margin=dict(t=60, b=20, l=20, r=20),
        legend=dict(orientation="h", y=-0.05),
    )
    return fig_html(fig, config=PLOTLY_CONFIG_MAPA)


def grafico_top_trechos(df: pd.DataFrame) -> str:
    df2 = df.dropna(subset=["km"]).copy()
    df2["km_bin"] = (df2["km"] // 5 * 5).astype(int)
    g = df2.groupby(["km_bin", "uf"]).agg(
        acidentes=("id", "count"), mortos=("mortos", "sum"),
    ).reset_index()
    g = g.sort_values("acidentes", ascending=False).head(20).iloc[::-1]
    g["label"] = g.apply(lambda r: f"{r['uf']} km {r['km_bin']:.0f}–{r['km_bin']+5:.0f}", axis=1)
    fig = go.Figure()
    fig.add_bar(x=g["acidentes"], y=g["label"], orientation="h",
                name="Acidentes", marker_color="#3b82f6")
    fig.add_bar(x=g["mortos"], y=g["label"], orientation="h",
                name="Mortos", marker_color="#dc2626")
    fig.update_layout(
        title="20 trechos mais críticos (faixas de 5 km)",
        xaxis_title="Ocorrências", barmode="group",
        height=620, margin=dict(t=60, b=60, l=160),
        legend=dict(orientation="h", y=-0.1),
    )
    return fig_html(fig)


def grafico_comparativo_anual(df: pd.DataFrame) -> str:
    g = df.groupby("ano").agg(
        acidentes=("id", "count"), mortos=("mortos", "sum"),
        feridos=("feridos", "sum"),
    ).reset_index()
    fig = go.Figure()
    fig.add_bar(x=g["ano"], y=g["acidentes"], name="Acidentes", marker_color="#3b82f6")
    fig.add_bar(x=g["ano"], y=g["feridos"], name="Feridos", marker_color="#f59e0b")
    fig.add_bar(x=g["ano"], y=g["mortos"], name="Mortos", marker_color="#dc2626")
    fig.update_layout(
        title="Comparativo anual",
        xaxis_title="Ano (2026 só inclui Q1)", yaxis_title="Ocorrências",
        barmode="group", height=380, margin=dict(t=60, b=60),
        xaxis=dict(tickmode="linear"),
    )
    return fig_html(fig)


def grafico_pouso_alegre_sp(df: pd.DataFrame) -> str:
    """Recorte do trecho Pouso Alegre (km ~830 em MG) → São Paulo."""
    trecho = ((df["uf"] == "MG") & (df["km"] >= 830)) | (df["uf"] == "SP")
    sub = df[trecho].copy()
    g = sub.groupby("mes").agg(
        acidentes=("id", "count"), mortos=("mortos", "sum"),
    ).reset_index()
    fig = go.Figure()
    fig.add_bar(x=g["mes"], y=g["acidentes"], name="Acidentes", marker_color="#8b5cf6")
    fig.add_scatter(x=g["mes"], y=g["mortos"], name="Mortos", mode="lines+markers",
                    yaxis="y2", line=dict(color="#dc2626", width=2))
    fig.update_layout(
        title=f"Trecho Pouso Alegre → São Paulo (km ≥ 830 em MG + todo SP) — {len(sub):,} acidentes".replace(",", "."),
        xaxis_title="Mês",
        yaxis=dict(title="Acidentes"),
        yaxis2=dict(title="Mortos", overlaying="y", side="right"),
        legend=dict(orientation="h", y=-0.2),
        height=380, margin=dict(t=60, b=60),
    )
    return fig_html(fig)


def kpi_card(label: str, valor, sub: str = "") -> str:
    return f"""
    <div class="kpi">
      <div class="kpi-label">{label}</div>
      <div class="kpi-valor">{valor}</div>
      <div class="kpi-sub">{sub}</div>
    </div>
    """


def render(df: pd.DataFrame) -> str:
    total = len(df)
    mortos = int(df["mortos"].sum())
    feridos = int(df["feridos"].sum())
    dias_com_morte = int((df.groupby("data")["mortos"].sum() > 0).sum())
    periodo = f"{df['data'].min():%d/%m/%Y} a {df['data'].max():%d/%m/%Y}"

    g_ano = df.groupby("ano").size()
    var_25_24 = (g_ano.get(2025, 0) / g_ano.get(2024, 1) - 1) * 100 if 2024 in g_ano else 0

    kpis = "".join([
        kpi_card("Acidentes", f"{total:,}".replace(",", "."), periodo),
        kpi_card("Mortos", f"{mortos:,}".replace(",", "."),
                 f"~{mortos/((df['data'].max()-df['data'].min()).days/30):.1f}/mês"),
        kpi_card("Feridos", f"{feridos:,}".replace(",", "."),
                 f"~{feridos/total:.2f} por acidente"),
        kpi_card("Dias com morte", f"{dias_com_morte:,}".replace(",", "."),
                 f"{dias_com_morte/((df['data'].max()-df['data'].min()).days)*100:.0f}% dos dias"),
        kpi_card("2025 vs 2024", f"{var_25_24:+.1f}%",
                 "variação no nº de acidentes"),
    ])

    secoes = [
        ("Série temporal", grafico_serie_mensal(df)),
        ("Comparativo anual", grafico_comparativo_anual(df)),
        ("Trechos mais críticos", grafico_top_trechos(df)),
        ("Heatmap km × mês", grafico_heatmap_km(df)),
        ("Causas dos acidentes", grafico_top_causas(df)),
        ("Tipos de acidente", grafico_tipo_acidente(df)),
        ("Dia da semana × hora", grafico_hora_diasem(df)),
        ("Gravidade por hora do dia", grafico_gravidade_hora(df)),
        ("Condição meteorológica", grafico_meteorologia(df)),
        ("Mapa geográfico", grafico_mapa(df)),
        ("Recorte: Pouso Alegre → São Paulo", grafico_pouso_alegre_sp(df)),
    ]

    blocos = "\n".join(
        f'<section><h2>{titulo}</h2>{html}</section>'
        for titulo, html in secoes
    )

    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Relatório de Acidentes — Fernão Dias (BR-381)</title>
<script src="https://cdn.plot.ly/plotly-2.35.2.min.js"></script>
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
         max-width: 1180px; margin: 30px auto; padding: 0 24px; color: #111;
         background: #fafafa; }}
  h1 {{ font-size: 28px; margin: 0 0 4px; }}
  .sub {{ color: #555; margin-bottom: 24px; }}
  .kpis {{ display: grid; grid-template-columns: repeat(5, 1fr); gap: 14px;
           margin: 24px 0 32px; }}
  .kpi {{ background: white; padding: 16px; border-radius: 10px;
          box-shadow: 0 1px 3px rgba(0,0,0,0.06); }}
  .kpi-label {{ color: #6b7280; font-size: 12px; text-transform: uppercase;
                letter-spacing: 0.5px; }}
  .kpi-valor {{ font-size: 26px; font-weight: 600; margin: 4px 0; }}
  .kpi-sub {{ color: #6b7280; font-size: 12px; }}
  section {{ background: white; padding: 18px 22px; border-radius: 10px;
             box-shadow: 0 1px 3px rgba(0,0,0,0.06); margin-bottom: 22px;
             overflow: hidden; }}
  section h2 {{ font-size: 18px; margin: 0 0 12px; color: #1f2937; }}
  footer {{ color: #6b7280; font-size: 12px; margin: 30px 0 50px;
            text-align: center; }}
  /* No mobile/touch, libera scroll vertical da página: gestos verticais
     passam direto pro navegador em vez de virar pan/zoom no gráfico.
     O mapa mantém touch-action default pra preservar pan/zoom. */
  .js-plotly-plot, .plotly-graph-div {{ touch-action: pan-y; }}
  .js-plotly-plot .mapboxgl-map,
  .js-plotly-plot .maplibregl-map {{ touch-action: none; }}
  @media (max-width: 900px) {{
    body {{ margin: 10px auto; padding: 0 10px; }}
    .kpis {{ grid-template-columns: repeat(2, 1fr); }}
    section {{ padding: 12px 8px; }}
    h1 {{ font-size: 22px; }}
    .plotly-graph-div {{ min-height: 380px; }}
  }}
</style>
</head>
<body>
  <h1>Acidentes na Rodovia Fernão Dias (BR-381)</h1>
  <div class="sub">Fonte: Dados Abertos da PRF (datatran). Período: {periodo}.
       Filtro: SP + MG km ≥ 480.</div>
  <div class="kpis">{kpis}</div>
  {blocos}
  <footer>
    Gerado a partir de datatran2024.csv, datatran2025.csv, datatran2026.csv (PRF).<br>
    O recorte exclui o trecho leste de MG (Vale do Aço, km &lt; 480), que não pertence à concessão Fernão Dias.
  </footer>
</body>
</html>
"""


def main():
    df = carregar()
    print(f"Carregado: {len(df):,} ocorrências da Fernão Dias".replace(",", "."))
    html = render(df)
    SAIDA.write_text(html, encoding="utf-8")
    tamanho_mb = SAIDA.stat().st_size / 1024 / 1024
    print(f"Gerado: {SAIDA.name}  ({tamanho_mb:.1f} MB)")


if __name__ == "__main__":
    main()
