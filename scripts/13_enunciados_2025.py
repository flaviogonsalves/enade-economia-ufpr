"""Enunciados dos itens de 2025 e distribuição das alternativas marcadas.

Usa os cinco cadernos publicados pelo Inep (2025_ciencias_economicas_PV_1..5.pdf),
o mapa de rotação (planilha '20': posição de cada CODIGO_ITEM em cada caderno) e
o vetor de alternativas marcadas (DS_VT_ESC_OBJ, 45 posições na ordem do caderno).
Uso: python 13_enunciados_2025.py <mapa_rotacao.xlsx> <pasta com PV_1..5 em texto>
"""
import re, sys, json, numpy as np, pandas as pd
ROT, TXT = sys.argv[1], sys.argv[2]
rot = pd.read_excel(ROT, sheet_name='20', dtype=str)
mp = pd.read_csv('mapa_prova_2025.csv')
out = {}
for k in range(1, 6):
    t = open(f'{TXT}/r{k}.txt').read()
    ms = [(m.start(), int(m.group(1))) for m in re.finditer(r'QUESTÃO (\d\d)\b', t)][:45]
    for j, (s, q) in enumerate(ms):
        e = ms[j + 1][0] if j + 1 < len(ms) else len(t)
        txt = re.sub(r'(EN|NA|EM)?A?D?E?2025\S*|R200\d2025.*?\d\d:\d\d:\d\d|Área livre', ' ', t[s:e])
        row = rot[rot[f'0{k}'] == str(q)]
        if len(row):
            c = int(row.CODIGO_ITEM.iloc[0])
            out.setdefault(c, {'caderno': k, 'pos': q, 'texto': re.sub(r'\s+', ' ', txt).strip()})
json.dump(out, open('resultados/enunciados_2025.json', 'w'), ensure_ascii=False, indent=1)

# distribuição das alternativas
a = pd.read_csv('dados/2025/eco2025_arq3.csv', dtype=str, keep_default_na=False)
a = a[a.TP_PRES.str.strip() == '555'].copy(); a['CO_CURSO'] = a.CO_CURSO.str.strip()
c = pd.read_csv('resultados/painel_cursos.csv', dtype={'CO_CURSO': str}); c25 = c[c.ano == 2025]
fed = set(c25[c25.federal & c25.presencial].CO_CURSO) - {'12571'}
ref = set(c25.dropna(subset=['rotulo']).CO_CURSO) - {'12571'}
a['grupo'] = np.where(a.CO_CURSO == '12571', 'UFPR', np.where(a.CO_CURSO.isin(ref), 'Referência', np.where(a.CO_CURSO.isin(fed), 'Demais federais', 'Outros')))
linhas = []
for cod, info in out.items():
    for k in range(1, 6):
        p = rot.loc[rot.CODIGO_ITEM == str(cod), f'0{k}'].iloc[0]
        if p == '-':
            continue
        p = int(p)
        sub = a[a.CO_CADERNO.str.strip() == f'200{k}']
        gab = mp[(mp.caderno_seq == k) & (mp.pos == p)].gabarito.iloc[0]
        for _, r in sub.iterrows():
            esc = r.DS_VT_ESC_OBJ[p - 1] if len(r.DS_VT_ESC_OBJ) >= p else ''
            linhas.append((cod, k, p, gab, r.grupo, esc))
d = pd.DataFrame(linhas, columns=['codigo_item', 'caderno', 'pos', 'gabarito', 'grupo', 'marcada'])
d['marcada'] = d.marcada.replace({'.': 'Branco', '*': 'Rasura', '': 'Branco', ' ': 'Branco'})
tab = d.groupby(['codigo_item', 'gabarito', 'grupo', 'marcada']).size().unstack('marcada', fill_value=0)
tab = tab.div(tab.sum(axis=1), axis=0).mul(100).round(1)
tab['n'] = d.groupby(['codigo_item', 'gabarito', 'grupo']).size()
tab.to_csv('resultados/alternativas_2025.csv')
