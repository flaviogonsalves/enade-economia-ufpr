"""Figuras estáticas (PNG) para o relatório."""
import pandas as pd, numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
R, F = 'resultados', 'figuras'
import os; os.makedirs(F, exist_ok=True)
BLUE, ORANGE, AQUA, GRAY, TXT, TXT2 = '#257de0', '#f47230', '#00b894', '#9a9a9a', '#191919', '#666666'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10, 'axes.edgecolor': '#cccccc',
                     'axes.labelcolor': TXT2, 'xtick.color': TXT2, 'ytick.color': TXT2,
                     'axes.spines.top': False, 'axes.spines.right': False, 'axes.grid': True,
                     'grid.color': '#eeeeee', 'grid.linewidth': 0.8, 'axes.axisbelow': True})

# 1. Série histórica: posição percentil do curso
h = pd.read_csv(f'{R}/ufpr_historico.csv')
c = pd.read_csv(f'{R}/painel_cursos.csv', dtype={'CO_CURSO': str})
fig, ax = plt.subplots(figsize=(7.5, 3.8))
anos = h.ano.astype(str)
p12571 = c[c.CO_CURSO == '12571'].sort_values('ano').percentil.values
ax.plot(anos, p12571, color=BLUE, lw=2, marker='o', ms=8, label='Curso 12571 (Conceito Enade oficial)')
ax.plot(anos, h.percentil_estudante_mediano, color=ORANGE, lw=2, marker='o', ms=8, label='Estudante mediano da UFPR (percentil entre estudantes)')
for x, y, r, n in zip(anos, p12571, h.posicao_12571, h.n_cursos):
    ax.annotate(f'{int(r)}º de {n}', (x, y), textcoords='offset points', xytext=(0, 9), ha='center', fontsize=9, color=TXT)
ax.set_ylim(40, 102); ax.set_ylabel('Percentil (100 = topo)')
ax.set_title('UFPR, Ciências Econômicas: posição relativa por edição do Enade', loc='left', fontsize=11, color=TXT)
ax.legend(frameon=False, loc='lower right', fontsize=9)
fig.tight_layout(); fig.savefig(f'{F}/fig1_serie_historica.png', dpi=200); plt.close()

# 2. Benchmark 2025
b = pd.read_csv(f'{R}/benchmark_2025.csv', index_col=0)
b = b[b.cc.notna()].sort_values('cc')
fig, ax = plt.subplots(figsize=(7.5, 4.6))
cols = [BLUE if 'UFPR' in s else GRAY for s in b.curso]
ax.barh(b.curso, b.cc, color=cols, height=0.6)
for i, (v, p_) in enumerate(zip(b.cc, b.posicao)):
    ax.text(v + 0.04, i, f'{v:.2f}  ({int(p_)}º)', va='center', fontsize=9, color=TXT)
ax.axvline(3.945, color='#bbbbbb', lw=1, ls='--'); ax.text(3.95, -0.9, 'limiar conceito 5', fontsize=8, color=TXT2)
ax.set_xlim(0, 5.6); ax.set_xlabel('Conceito Enade contínuo 2025'); ax.grid(axis='y', visible=False)
ax.set_title('Cursos de referência: Conceito Enade 2025 (posição entre 236 cursos)', loc='left', fontsize=11, color=TXT)
fig.tight_layout(); fig.savefig(f'{F}/fig2_benchmark_2025.png', dpi=200); plt.close()

# 3. Quantis
q = pd.read_csv(f'{R}/quantis_2025.csv', index_col=0)
fig, ax = plt.subplots(figsize=(7.5, 3.8))
x = q.index
ax.plot(x, q.Brasil, color=GRAY, lw=2, marker='o', ms=7, label='Brasil')
ax.plot(x, q['Referência (11 cursos)'], color=ORANGE, lw=2, marker='o', ms=7, label='11 cursos de referência')
ax.plot(x, q.UFPR, color=BLUE, lw=2, marker='o', ms=8, label='UFPR')
for xi, d in zip(x, q['UFPR - Brasil']):
    ax.annotate(f'+{d:.1f}', (xi, q.loc[xi, 'UFPR']), textcoords='offset points', xytext=(0, 8), ha='center', fontsize=8, color=BLUE)
ax.set_ylabel('Nota Geral (0-100)'); ax.set_xlabel('Quantil da distribuição de estudantes')
ax.set_title('Distribuição das notas em 2025: a vantagem da UFPR é maior na cauda inferior', loc='left', fontsize=11, color=TXT)
ax.legend(frameon=False, fontsize=9)
fig.tight_layout(); fig.savefig(f'{F}/fig3_quantis_2025.png', dpi=200); plt.close()

# 4. Áreas de conhecimento
oc = pd.read_csv(f'{R}/areas_oc1_2025.csv').sort_values('dif_vs_referencia_pp')
fig, axs = plt.subplots(1, 2, figsize=(9, 5.4), sharey=True)
y = np.arange(len(oc)); lab = [f'{n} ({k})' for n, k in zip(oc.nome, oc.n_itens)]
ax = axs[0]
ax.errorbar(oc.dif_media_item_pp, y, xerr=[oc.dif_media_item_pp - oc.ic95_inf, oc.ic95_sup - oc.dif_media_item_pp],
            fmt='o', color=BLUE, ms=7, elinewidth=1.5, capsize=0)
ax.axvline(0, color='#999999', lw=1); ax.set_yticks(y); ax.set_yticklabels(lab, fontsize=9)
ax.set_xlabel('p.p.: UFPR - Brasil'); ax.set_title('vs. Brasil (IC 95%)', fontsize=10, color=TXT, loc='left')
ax = axs[1]
cl = [ORANGE if v < 0 else BLUE for v in oc.dif_vs_referencia_pp]
ax.scatter(oc.dif_vs_referencia_pp, y, color=cl, s=50, zorder=3)
ax.hlines(y, 0, oc.dif_vs_referencia_pp, color=cl, lw=2)
ax.axvline(0, color='#999999', lw=1); ax.set_xlabel('p.p.: UFPR - referência')
ax.set_title('vs. cursos de referência', fontsize=10, color=TXT, loc='left')
fig.suptitle('Acerto por objeto de conhecimento, componente específico 2025 (nº de itens)', x=0.01, ha='left', fontsize=11, color=TXT)
fig.tight_layout(); fig.savefig(f'{F}/fig4_areas_2025.png', dpi=200); plt.close()
print('ok')
