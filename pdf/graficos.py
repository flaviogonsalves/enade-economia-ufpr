"""Redesenha os 9 gráficos do relatório em SVG (vetorial), com os mesmos dados dos gráficos do doc."""
import pandas as pd, matplotlib
matplotlib.use('svg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm

for f in fm.findSystemFonts():
    if 'Inter' in f: fm.fontManager.addfont(f)
plt.rcParams.update({'font.family': 'Inter', 'font.size': 7.6, 'svg.fonttype': 'path',
    'axes.spines.top': False, 'axes.spines.right': False, 'axes.spines.left': False,
    'axes.edgecolor': '#9aa3ae', 'xtick.color': '#5d6877', 'ytick.color': '#5d6877',
    'axes.labelcolor': '#5d6877', 'xtick.major.size': 0, 'ytick.major.size': 0,
    'axes.grid': True, 'grid.color': '#e4e8ee', 'grid.linewidth': .6, 'axes.axisbelow': True})
AZ, CZ, CZ2, TX, TX2 = '#2b6fc8', '#a9b0b9', '#cfd4da', '#1d2430', '#5d6877'
W = 6.6
R = 'resultados/'
def br(v, nd=1, sinal=False):
    s = f'{v:+.{nd}f}' if sinal else f'{v:.{nd}f}'
    return s.replace('.', ',').replace('-', '−')
def titulo(fig, t, s=None, s2=None):
    fig.text(0.0, 1.0, t, ha='left', va='top', fontsize=10, fontweight=600, color=TX)
    if s: fig.text(0.0, 0.955 if not s2 else 0.96, s, ha='left', va='top', fontsize=7.4, color=TX2)
def salvar(fig, nome):
    fig.savefig(f'pdf/svg/{nome}.svg', bbox_inches='tight', pad_inches=0.02); plt.close(fig)

def titulos(fig, ax, t, linhas):
    ax.set_title('')
    y = 1.0
    fig.text(0.0, y, t, ha='left', va='bottom', fontsize=10, fontweight=600, color=TX, transform=fig.transFigure)
    for i, (txt, cor) in enumerate(linhas):
        fig.text(0.0, y - 0.035 * (i + 1) * (fig.get_figheight() and 4.2 / fig.get_figheight()), txt,
                 ha='left', va='bottom', fontsize=7.4, color=cor, transform=fig.transFigure)

def cab(ax, t, linhas):
    """título e subtítulos acima do eixo, em coordenadas do eixo"""
    tr = ax.transAxes
    n = len(linhas)
    ax.text(-ax._lab, 1 + ax._gap * (n + 1.25), t, transform=tr, fontsize=10, fontweight=600, color=TX, ha='left', va='bottom')
    for i, (txt, cor) in enumerate(linhas):
        ax.text(-ax._lab, 1 + ax._gap * (n - i), txt, transform=tr, fontsize=7.3, color=cor, ha='left', va='bottom')

# ---------- lollipop horizontal genérico ----------
def lollipop(nome, rotulos, d, azul, t, linhas, xlim, ticks, valores=True, h_lin=0.19, lab=0.43):
    n = len(d)
    top_in, bot_in = 0.72, 0.28; axh = n * h_lin; H = axh + top_in + bot_in
    fig = plt.figure(figsize=(W, H))
    ax = fig.add_axes([lab, bot_in / H, 0.97 - lab, axh / H])
    ax._lab, ax._gap = lab / (0.97 - lab), 0.16 / axh
    ys = range(n)[::-1]
    for y, v, a, r in zip(ys, d, azul, rotulos):
        c = AZ if a else CZ
        ax.plot([0, v], [y, y], color=c, lw=1.3, solid_capstyle='butt')
        ax.plot(v, y, 'o', color=c, ms=4.2 if n < 30 else 3.4, mec='white', mew=.6)
        if valores:
            ax.text(v + (-.012 if v < 0 else .012) * (xlim[1] - xlim[0]), y, br(v, 1, True) if v else '0',
                    va='center', ha='right' if v < 0 else 'left', fontsize=6.6, color=TX2)
    ax.set_yticks(list(ys)); ax.set_yticklabels(rotulos)
    for tl, a in zip(ax.get_yticklabels(), azul): tl.set_color(TX if a else TX2); tl.set_fontweight(600 if a else 400)
    ax.axvline(0, color='#8c96a3', lw=.8); ax.grid(axis='y', visible=False)
    ax.set_xlim(*xlim); ax.set_ylim(-.7, n - .3); ax.set_xticks(ticks)
    ax.set_xticklabels([br(x, 0, x > 0) if x else '0' for x in ticks])
    ax.tick_params(axis='y', pad=4)
    cab(ax, t, linhas)
    salvar(fig, nome)

# 1. itens vs federais
it = pd.read_csv(R + 'itens_2025.csv'); ce = it[it.componente == 'CE'].sort_values('dif_fed')
lollipop('fed', [f'{a} · {c}' for a, c in zip(ce.oc1_nome, ce.codigo_item)], ce.dif_fed.round(1).tolist(),
         (ce.oc1 == 'OC03').tolist(), 'A UFPR acerta mais que as demais federais em 42 dos 50 itens específicos',
         [('Enade 2025: acerto da UFPR menos o das demais federais, por item, em p.p.', TX2), ('Em azul e negrito: itens de econometria', AZ)],
         (-15, 25), [-10, 0, 10, 20], valores=False, h_lin=0.118, lab=0.45)

# 6. áreas vs referência
A = [('Econometria',3,-10.9,1),('Contabilidade social',2,-8.5,0),('História do pensamento econômico',1,-5.3,0),('Economia internacional',4,-4.8,0),
     ('Estatística aplicada à economia',2,-1.6,1),('Microeconomia',9,-1.5,0),('Desenvolvimento socioeconômico',4,-0.7,0),('Economia brasileira contemporânea',5,-0.2,0),
     ('Economia política',1,-0.2,0),('Macroeconomia',7,-0.1,0),('Matemática aplicada à economia',2,0.8,1),('Economia monetária e financeira',3,3.8,0),
     ('História econômica geral',1,4.3,0),('Economia do setor público',3,4.4,0),('Formação econômica do Brasil',1,4.8,0),('Economia industrial, da tecnologia e inovação',2,6.4,0)]
lollipop('areas', [f'{a} ({n})' for a, n, _, _ in A], [x[2] for x in A], [x[3] for x in A],
         'Contra os cursos de referência, a UFPR fica mais atrás em econometria e contabilidade social',
         [('Acerto da UFPR menos acerto dos 12 cursos de referência, em p.p.; entre parênteses, nº de itens', TX2),
          ('Em azul e negrito: métodos quantitativos (estatística, matemática, econometria)', AZ)], (-14, 8.5), [-10, -5, 0, 5], lab=0.44)

# 9. questionário
Q = [('Oportunidades para superar dificuldades',-18.3,1),('Participação ativa nas aulas',-15.3,1),('Conhecimentos atualizados',-13.9,1),
     ('Avaliações periódicas do curso pelos estudantes',-12.7,1),('Articulação teoria e prática',-11.7,1),('Avaliações diversificadas',-10.3,1),
     ('Oportunidades de extensão',-9.1,1),('Coordenação disponível',-9.0,0),('Ambiente virtual (AVA) adequado',-7.9,0),
     ('Relação professor-aluno estimulou o estudo',-7.0,0),('Disciplinas contribuíram para a formação profissional',-5.9,0),('Salas de aula adequadas',-5.3,0),
     ('Metodologias desafiaram a posição crítica',-3.1,0),('Ambientes de aulas práticas adequados',-2.8,0),('TCC contribuiu para a formação',-2.6,0),
     ('Devolutivas das avaliações',-1.9,0),('Domínio dos conteúdos pelos professores',-0.7,0),('Avaliações compatíveis com os conteúdos',2.2,0),
     ('Planos de ensino apresentados e discutidos',3.2,0),('Bibliografia indicada contribuiu',3.5,0),('Acesso à bibliografia',6.6,0)]
lollipop('quest', [x[0] for x in Q], [x[1] for x in Q], [x[2] for x in Q],
         'Os concluintes da UFPR concordam menos que os dos cursos de referência em 17 de 21 itens',
         [('% que concorda (5 ou 6 numa escala de 1 a 6), UFPR menos cursos de referência, em p.p.', TX2),
          ('Em azul e negrito: diferença maior que dois erros-padrão', AZ)], (-23, 10), [-20, -15, -10, -5, 0, 5, 10], lab=0.47)

# ---------- linhas ----------
def linhas(nome, xs, series, t, sub, ylim, yticks, yfmt, rotfmt, h=2.9, extras=None, dxlab=0.08):
    fig, ax = plt.subplots(figsize=(W, h)); fig.subplots_adjust(left=0.07, right=0.72, top=0.78, bottom=0.1)
    ax._lab, ax._gap = 0.07 / 0.65, 0.16 / ((0.78 - 0.1) * h)
    xi = range(len(xs))
    for nomeS, vals, estilo in series:
        c = AZ if estilo.get('azul') else (CZ2 if estilo.get('claro') else CZ)
        ax.plot(xi, vals, color=c, lw=2.2 if estilo.get('azul') else 1.5, ls='--' if estilo.get('tracejado') else '-', zorder=3 if estilo.get('azul') else 2,
                marker='o', ms=4.6 if estilo.get('azul') else 3.6, mec='white', mew=.6)
        ax.annotate(rotfmt(nomeS, vals[-1]), (xi[-1], vals[-1]), xytext=(16, estilo.get('dy', 0)), textcoords='offset points',
                    va='center', fontsize=7.4, color=AZ if estilo.get('azul') else TX2, fontweight=600 if estilo.get('azul') else 400)
    if extras: extras(ax, xi)
    ax.set_xticks(list(xi)); ax.set_xticklabels(xs); ax.set_ylim(*ylim); ax.set_yticks(yticks)
    ax.set_yticklabels([yfmt(v) for v in yticks]); ax.grid(axis='x', visible=False)
    ax.spines['bottom'].set_visible(False); ax.set_xlim(-.15, len(xs) - .85)
    cab(ax, t, sub); salvar(fig, nome)

# 2. quantis
qs = ['p5','p10','p25','p50','p75','p90','p95']
uf = [52.4,57.2,64.1,71.9,77.8,84.8,86.6]; rf = [46.3,53.8,62.9,71.8,79.1,85.2,87.9]; bra = [37.7,43.2,52.2,62.0,70.7,78.1,82.1]
def ex_q(ax, xi):
    for i in xi:
        ax.text(i, max(uf[i], rf[i]) + 2.2, br(uf[i] - bra[i], 1, True), ha='center', fontsize=6.8, color=AZ, fontweight=600)
linhas('quantis', qs, [('Brasil', bra, {'dy': -6}), ('12 cursos de referência', rf, {'claro': 1, 'dy': 11}), ('UFPR', uf, {'azul': 1, 'dy': -1})],
       'A vantagem da UFPR sobre o Brasil é maior entre os estudantes de nota mais baixa',
       [('Nota Geral 2025 (0 a 100) por quantil da distribuição de estudantes', TX2), ('Rótulos em azul: UFPR menos Brasil, em pontos', AZ)],
       (32, 95), [40, 50, 60, 70, 80, 90], lambda v: f'{v}', lambda n, v: f'{n} {br(v)}', extras=ex_q)

# 3. TRI
anos = ['2015', '2018', '2022', '2025']
def ex_tri(ax, xi): ax.axhline(0, color='#8c96a3', lw=.8)
linhas('tri', anos, [('Demais federais', [0.019,0.064,0.184,0.224], {}), ('Cursos de referência', [0.550,0.646,0.591,0.666], {'claro': 1, 'dy': 4}),
                     ('UFPR', [0.357,-0.039,0.180,0.629], {'azul': 1, 'dy': -5})],
       'Em 2025, a proficiência da UFPR se aproximou da dos cursos de referência',
       [('Proficiência média (EAP, TRI 2PL), em desvios-padrão da média nacional de cada edição', TX2),
        ('Escalas calibradas por edição: compare posições, não níveis. 2015 e 2018: UFPR = dois códigos', TX2)],
       (-0.2, 0.8), [-0.2, 0, 0.2, 0.4, 0.6, 0.8], lambda v: br(v, 1) if v else '0', lambda n, v: f'{n} {br(v, 2)}', extras=ex_tri)

# 4. evolução
linhas('evol', anos, [('Estudante mediano da UFPR', [66.5,54.9,61.8,78.2], {'claro': 1}), ('Curso 12571 (pelo conceito)', [89.8,82.1,81.8,94.5], {'tracejado': 1, 'dy': 5}),
                      ('UFPR agregada (Nota Geral)', [81.3,67.9,81.3,94.1], {'azul': 1, 'dy': -6})],
       '2025 é a melhor posição relativa da UFPR nas quatro edições',
       [('Percentil entre os cursos de Economia (100 = topo); estudante mediano: percentil entre os estudantes do país', TX2)],
       (40, 100), [40, 50, 60, 70, 80, 90, 100], lambda v: f'{v}', lambda n, v: n)

# 7. blocos
B = {'História e pensamento': [-2.0,-1.1,-5.6,0.9], 'Aplicada e brasileira': [0.6,-11.4,-9.5,1.6], 'Teoria econômica': [-6.3,-14.5,-8.9,-1.5],
     'Econometria': [-3.4,-15.7,-12.3,-11.2], 'Quantitativos': [-6.2,-13.7,-7.6,-4.9]}
def ex_b(ax, xi): ax.axhline(0, color='#8c96a3', lw=.8)
linhas('blocos', anos, [('História e pensamento', B['História e pensamento'], {'dy': 0}), ('Aplicada e brasileira', B['Aplicada e brasileira'], {'dy': 8}),
                        ('Teoria econômica', B['Teoria econômica'], {'dy': 1}), ('Econometria', B['Econometria'], {'azul': 1, 'tracejado': 1}),
                        ('Quantitativos', B['Quantitativos'], {'azul': 1, 'dy': -2})],
       'Econometria fica abaixo dos cursos de referência nas quatro edições',
       [('Acerto da UFPR menos acerto dos cursos de referência, componente específico, em p.p.', TX2),
        ('Azul: métodos quantitativos; tracejado: econometria. 2015 a 2022: classificação própria; 2025: Mapa da Prova', TX2)],
       (-18, 4), [-15, -10, -5, 0], lambda v: br(v, 0) if v else '0', lambda n, v: f'{n} {br(v, 1, True)}', h=3.2, extras=ex_b)

# 5. turnos (barras empilhadas 100%)
T = [('2018', 76, 38), ('2022', 198, 72), ('2025', 102, 80)]
fig, ax = plt.subplots(figsize=(W, 1.75)); fig.subplots_adjust(left=0.07, right=0.9, top=0.62, bottom=0.04)
ax._lab, ax._gap = 0.07 / 0.83, 0.16 / (0.58 * 1.75)
for i, (a, nt, mt) in enumerate(T[::-1]):
    tot = nt + mt; p = nt / tot
    ax.barh(i, p, color='#b9d1f0', height=.62, edgecolor='white', lw=1.2)
    ax.barh(i, 1 - p, left=p, color='#e4e7eb', height=.62, edgecolor='white', lw=1.2)
    ax.text(.012, i, f'{round(100*p)}% ({nt})', va='center', fontsize=7.4, color=TX, fontweight=600)
    ax.text(.988, i, f'{round(100*(1-p))}% ({mt})', va='center', ha='right', fontsize=7.4, color=TX)
    ax.text(1.025, i, f'{tot}', va='center', fontsize=7.4, color=TX2)
ax.text(1.025, 2.55, 'Total', fontsize=7, color=TX2)
ax.set_yticks(range(3)); ax.set_yticklabels([t[0] for t in T[::-1]]); ax.set_xticks([]); ax.grid(False)
ax.spines['bottom'].set_visible(False); ax.set_xlim(0, 1); ax.set_ylim(-.5, 2.5)
cab(ax, 'A parcela do noturno entre os inscritos caiu de 73% para 56% entre 2022 e 2025',
    [('Concluintes inscritos no Enade, Ciências Econômicas da UFPR, por turno (arquivo 2 dos microdados)', TX2),
     ('Azul: noturno · cinza: matutino', AZ)])
salvar(fig, 'turnos')

# 8. dispersão
m = pd.read_csv(R + 'modelo_residuos_todos.csv', dtype={'CO_CURSO': str}); m = m[m.ano == 2025]
fig, ax = plt.subplots(figsize=(W, 4.6)); fig.subplots_adjust(left=0.08, right=0.98, top=0.88, bottom=0.09)
ax._lab, ax._gap = 0.08 / 0.9, 0.16 / (0.79 * 4.6)
o = m[m.CO_CURSO != '12571']; u = m[m.CO_CURSO == '12571'].iloc[0]
ax.plot([-2.6, 2.8], [-2.6, 2.8], ls='--', color='#8c96a3', lw=.8)
ax.scatter(o.pred, o.z_nt_ger, s=11, color=CZ, alpha=.75, lw=0)
ax.plot([u.pred, u.pred], [u.pred, u.z_nt_ger], color=AZ, lw=1.6)
ax.scatter([u.pred], [u.z_nt_ger], s=34, color=AZ, edgecolor='white', lw=.8, zorder=4)
ax.annotate(f'UFPR: {br(u.z_nt_ger - u.pred, 2, True)} acima do previsto', (u.pred, u.z_nt_ger), xytext=(0.5, 2.35), textcoords='data',
            ha='right', fontsize=7.6, fontweight=600, color=TX, arrowprops=dict(arrowstyle='-', color='#8c96a3', lw=.7))
ax.text(1.35, -0.25, 'observado = previsto', fontsize=7, color=TX2)
ax.set_xlim(-2.6, 2.8); ax.set_ylim(-2.6, 2.8); ax.set_xticks(range(-2, 3)); ax.set_yticks(range(-2, 3))
ax.set_xticklabels([br(v, 0) for v in range(-2, 3)]); ax.set_yticklabels([br(v, 0) for v in range(-2, 3)])
ax.set_xlabel('Previsto pelo perfil (z)'); ax.set_ylabel('Observado (z)')
cab(ax, 'A UFPR ficou 0,68 desvio-padrão acima do previsto pelo perfil dos seus alunos',
    [('Enade 2025: Nota Geral média do curso (z), observada e prevista pelo perfil discente; 208 cursos', TX2)])
salvar(fig, 'scatter')
print('ok', len(ce), len(m))
