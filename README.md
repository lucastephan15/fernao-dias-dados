# Acidentes na Rodovia Fernão Dias (BR-381)

Relatório aberto de acidentes na BR-381 (Fernão Dias), entre São Paulo e Belo Horizonte, a partir dos dados públicos da Polícia Rodoviária Federal.

**Relatório online:** https://lucastephan15.github.io/fernao-dias-dados/

## Sobre

A rodovia Fernão Dias liga as regiões metropolitanas de São Paulo e Belo Horizonte. Até abril de 2026 a concessão era operada pela Arteris, que mantinha um perfil ativo no X reportando acidentes em tempo real. Com a transferência para a Motiva Minas_SP, esse canal foi desativado. Este projeto consolida os dados oficiais da PRF em um relatório com indicadores e mapas.

## Fonte dos dados

[PRF — Dados Abertos de Acidentes](https://portal.prf.gov.br/dados-abertos-acidentes) — base `datatran` (uma linha por ocorrência).

## Filtro Fernão Dias

A BR-381 cobre dois trechos diferentes em MG: a Fernão Dias (BH ↔ divisa SP em Extrema) e o Vale do Aço/leste (BH ↔ Vitória). Como a quilometragem cresce de BH (~480) até Extrema (~950) no trecho Fernão Dias, e o Vale do Aço fica em km < 480, o recorte aplicado é:

```
UF == SP, OU
UF == MG E km >= 480
```

## Reprodutibilidade

```bash
# 1. Baixe os CSVs anuais da PRF e coloque na pasta:
#    datatran2024.csv, datatran2025.csv, datatran2026.csv

# 2. Instale dependências:
pip install pandas plotly

# 3. Gere o relatório:
python3 gerar_relatorio.py
```

## Licença

Os dados são públicos (PRF, Lei 12.527/2011). O código deste repositório está sob MIT.
