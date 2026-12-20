# Enade Ciências Econômicas: UFPR, 2015 a 2025

Pipeline em Python que reproduz, a partir dos microdados públicos do Inep, as análises do relatório técnico
**"Enade 2025: Ciências Econômicas da UFPR"** (Departamento de Economia da UFPR, dezembro de 2026).
O relatório em PDF está em [`docs/`](docs/).

Autor: Flávio de Oliveira Gonçalves.

## O que o pipeline faz

- Reproduz o Conceito Enade de todos os cursos de Ciências Econômicas em 2015, 2018, 2022 e 2025.
- Compara a UFPR com as demais federais, com 12 cursos de referência e com o Brasil (benchmarking, quantis, série histórica).
- Faz o diagnóstico por item, área de conhecimento e competência (Mapa da Prova de 2025 e classificação própria das questões de 2015 a 2022).
- Estima a proficiência por TRI de dois parâmetros e os resíduos por área.
- Estima modelos ecológicos de desempenho ajustado pelo perfil discente, com decomposição 2022-2025 e sensibilidade à não participação.
- Analisa a avaliação do curso pelos concluintes (Questionário do Estudante 2025).
- Liga os enunciados dos cadernos de 2025 aos códigos dos itens e calcula a distribuição das alternativas marcadas.

## Dados de entrada (não incluídos)

Os microdados não estão no repositório. Baixe do portal do Inep:

| Arquivo | Onde |
| --- | --- |
| Microdados Enade 2015, 2018 e 2022 (LGPD) e Bacharelado/CST 2025 | [Microdados do Enade](https://www.gov.br/inep/pt-br/acesso-a-informacao/dados-abertos/microdados/enade) |
| Planilha de divulgação do Conceito Enade 2025 e Nota Técnica nº 11/2026 | [Resultados do Enade 2025](https://www.gov.br/inep/pt-br/areas-de-atuacao/avaliacao-e-exames-educacionais/enade/resultados/2025) |
| Mapa da Prova 2025 de Ciências Econômicas, mapa de rotação dos itens e cadernos de prova (PV_1 a PV_5) | Página de provas e gabaritos do Enade 2025 no Inep |

Já estão no repositório os recortes derivados de arquivos oficiais: `mapa_prova_2025.csv` (Mapa da Prova extraído)
e `econ2025_oficial.csv` (linhas de Ciências Econômicas da planilha do Conceito Enade 2025).

## Como executar

Requisitos: Python 3.10+ e os pacotes de `requirements.txt` (`pip install -r requirements.txt`). Para o script 13,
`pdftotext` (poppler). Para gerar o PDF, Google Chrome ou Chromium.

Execute a partir da raiz do repositório:

```bash
# 1. filtrar Ciências Econômicas (CO_GRUPO = 13) em cada edição
python scripts/01_filtrar_economia.py <pasta DADOS do ano> <ano> dados/<ano>
# 2. Mapa da Prova (opcional: o CSV já está no repositório)
python scripts/02_mapa_prova_2025.py <PDF do Mapa da Prova> mapa_prova_2025.csv
# 3 a 7. painel, benchmarking, itens, modelos e figuras
python scripts/03_painel_cursos.py
python scripts/04_benchmark_distribuicao.py
python scripts/05_itens_2025.py <mapa de rotação 2025 .xlsx>
python scripts/06_modelos.py
python scripts/07_figuras.py
# 8 a 12. séries por área, questionário, comparação com as federais e TRI
python scripts/08_itens_historico.py
python scripts/09_areas_historico.py
python scripts/10_avaliacao_curso_2025.py
python scripts/11_federais_painel_decomposicao.py
python scripts/12_tri_areas.py
# 13. enunciados 2025: antes, extraia o texto dos cadernos como r1.txt ... r5.txt
for i in 1 2 3 4 5; do pdftotext 2025_ciencias_economicas_PV_$i.pdf provas25/r$i.txt; done
python scripts/13_enunciados_2025.py <mapa de rotação 2025 .xlsx> provas25
```

As tabelas de saída já geradas estão em `resultados/`.

### Relatório em PDF

```bash
python pdf/graficos.py                 # gráficos em SVG (lê resultados/)
cd pdf && python build.py && google-chrome --headless --print-to-pdf=relatorio.pdf relatorio.html
python paginas.py && python build.py final && google-chrome --headless --print-to-pdf=relatorio.pdf relatorio.html
```

A segunda passagem preenche as páginas do sumário. O texto vem de `pdf/relatorio.md`.

## Estrutura

| Caminho | Conteúdo |
| --- | --- |
| `scripts/` | Pipeline (01 a 13) e funções auxiliares (`util.py`) |
| `resultados/` | Tabelas geradas (CSV) e enunciados de 2025 (`enunciados_2025.json`) |
| `resultados/classificacao_itens_historico.csv` | Classificação própria das 81 questões objetivas de 2015 a 2022 nas 16 áreas do Mapa de 2025 |
| `pdf/` | Texto, estilo e gráficos do relatório diagramado |
| `docs/` | Relatório técnico em PDF |

## Validação

- 2025: os 236 conceitos contínuos reproduzidos coincidem com a planilha oficial (diferença máxima de 0,0005) e os números de participantes coincidem.
- 2015, 2018 e 2022: os conceitos da UFPR reproduzem os publicados (código 12571: 3,584, 2,863 e 2,945; código 49468: 2,821 e 2,061).
- Vetor de acertos de 2025 (75 posições: 25 de formação geral e 50 do componente específico, na ordem do mapa de rotação): verificado em 377 mil respostas, sem divergência.

## Cautelas

- O estudo usa apenas microdados públicos, sem bases identificadas. Os arquivos LGPD não permitem ligar nota e questionário por estudante, por isso as análises de perfil são ecológicas (no nível do curso).
- O IDD e o CPC de 2025 não estavam disponíveis quando o estudo foi feito.
- Cada edição tem prova, escala e regra de cálculo próprias: compare edições apenas por medidas relativas.
- A classificação das questões de 2015 a 2022 é própria, não do Inep.
