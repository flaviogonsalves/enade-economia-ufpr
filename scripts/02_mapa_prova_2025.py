"""Extrai o Mapa da Prova 2025 (Ciências Econômicas) em formato tabular.
Saída: uma linha por (caderno, posição do item), com gabarito, competência,
habilidade e objetos de conhecimento, conforme classificação oficial do Inep."""
import re, sys, pdfplumber, pandas as pd
pdf, out = sys.argv[1], sys.argv[2]
rows = []
with pdfplumber.open(pdf) as p:
    for pg in p.pages:
        for tb in pg.extract_tables():
            for r in tb:
                r = [(c or '').replace('\n', ' ').strip() for c in r]
                if r[0].isdigit():
                    rows.append(r[:1] + r[3:8])
df = pd.DataFrame(rows, columns=['pos', 'gabarito', 'competencia', 'habilidade', 'oc1', 'oc2'])
df['pos'] = df.pos.astype(int)
cad = []; k = 0; prev = 99
for p_ in df.pos:
    if p_ < prev: k += 1
    cad.append(k); prev = p_
df['caderno_seq'] = cad
cod = lambda s: (re.match(r'((?:FG_)?[A-Z]{1,2}\d+)\.', s) or [None, None])[1]
for c in ['competencia', 'habilidade', 'oc1', 'oc2']:
    df[c + '_cod'] = df[c].map(lambda s: cod(s) if s and s != '***' else None)
df['oc1_nome'] = df.oc1.str.replace(r'^(?:FG_)?OC\d+\.\s*', '', regex=True)
df['oc2_nome'] = df.oc2.where(df.oc2 != '***').str.replace(r'^(?:FG_)?OC\d+\.\s*', '', regex=True)
df.to_csv(out, index=False)
print(df.groupby('caderno_seq').pos.agg(['count', 'min', 'max']))
