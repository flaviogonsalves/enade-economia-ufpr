"""Monta o HTML diagramado do relatório e gera o PDF A4 com o Chrome headless.

Uso: python3 build.py            (duas passagens: a primeira acha as páginas do sumário)
"""
import re, subprocess, json, sys, html
import markdown

MD = open('relatorio.md', encoding='utf-8').read()

FIGS = [
    ('A UFPR acerta mais', 'fed.svg'),
    ('A vantagem da UFPR sobre o Brasil', 'quantis.svg'),
    ('Em 2025, a proficiência', 'tri.svg'),
    ('2025 é a melhor', 'evol.svg'),
    ('A parcela do noturno', 'turnos.svg'),
    ('Contra os cursos de referência', 'areas.svg'),
    ('Econometria fica abaixo', 'blocos.svg'),
    ('A UFPR ficou 0,68', 'scatter.svg'),
    ('Os concluintes da UFPR', 'quest.svg'),
]

# ---------- limpeza do markdown ----------
linhas = MD.splitlines()
linhas = linhas[3:]                      # título e linha de autoria vão para a capa
md = '\n'.join(linhas)
md = re.sub(r'^  - ', '    - ', md, flags=re.M)          # sublistas
md = re.sub(r'^- \[[ x]\] ', '- ', md, flags=re.M)       # checklist -> lista
md = md.replace('\\_', '_')

nfig = 0
def fig(m):
    global nfig
    titulo, fonte = m.group(1), m.group(2)
    img = next(f for k, f in FIGS if titulo.startswith(k))
    nfig += 1
    return (f'\n<figure><img src="svg/{img}" alt="{html.escape(titulo)}">'
            f'<figcaption><span class="fn">Figura {nfig}</span> Fonte: {html.escape(fonte)}.</figcaption></figure>\n')
md = re.sub(r'^\*Chart: (.+?) \((.+)\)\*$', fig, md, flags=re.M)

# numeração das seções
secoes = []
n = 0
def h2(m):
    global n
    t = m.group(1).strip()
    if t.startswith('Sumário executivo'):
        sid, num = 'sumario', ''
    elif t.startswith('Anexo'):
        sid, num = 'anexo', 'A'
        t = t.replace('Anexo: ', '').capitalize()
    else:
        n += 1
        sid, num = f's{n}', str(n)
    secoes.append((sid, num, t))
    lab = f'<span class="num">{num}</span>' if num else ''
    return f'\n<h2 id="{sid}">{lab}{t}</h2>\n'
md = re.sub(r'^## (.+)$', h2, md, flags=re.M)
sub = {}
def h3(m):
    cur = secoes[-1][1] if secoes else ''
    sub[cur] = sub.get(cur, 0) + 1
    return f'\n<h3><span class="num">{cur}.{sub[cur]}</span>{m.group(1).strip()}</h3>\n'
# h3 precisa saber a seção corrente: processa em ordem
out, secoes2 = [], []
partes = re.split(r'(\n<h2 id="[^"]+">.*?</h2>\n)', md)
cur = ''
for p in partes:
    mm = re.match(r'\n<h2 id="([^"]+)">(?:<span class="num">([^<]*)</span>)?', p)
    if mm:
        cur = mm.group(2) or ''
        out.append(p); continue
    k = [0]
    def h3b(m, cur=cur):
        k[0] += 1
        return f'\n<h3><span class="num">{cur}.{k[0]}</span>{m.group(1).strip()}</h3>\n'
    out.append(re.sub(r'^### (.+)$', h3b, p, flags=re.M))
md = ''.join(out)

corpo = markdown.markdown(md, extensions=['tables', 'sane_lists'])
corpo = corpo.replace('<p><figure>', '<figure>').replace('</figure></p>', '</figure>')
# tabelas largas
def tab(m):
    t = m.group(0)
    ncol = t.split('</tr>')[0].count('<th')
    cls = 'wide' if ncol >= 7 else ('mid' if ncol >= 5 else 'narrow')
    return t.replace('<table>', f'<table class="{cls}">', 1)
corpo = re.sub(r'<table>.*?</table>', tab, corpo, flags=re.S)
# negrito da linha UFPR na tabela de referência
corpo = re.sub(r'<tr>\s*<td><strong>UFPR</strong>', '<tr class="hl"><td><strong>UFPR</strong>', corpo)
# parágrafos que abrem com rótulo em negrito
corpo = re.sub(r'<p><strong>([^<]{1,40})</strong></p>', r'<p class="label">\1</p>', corpo)

paginas = json.load(open('paginas.json')) if len(sys.argv) > 1 and sys.argv[1] == 'final' else {}
toc = []
for sid, num, t in secoes:
    pg = paginas.get(sid, '')
    toc.append(f'<li><a href="#{sid}"><span class="tn">{num}</span><span class="tt">{t}</span>'
               f'<span class="dots"></span><span class="tp">{pg}</span></a></li>')

CSS = open('estilo.css', encoding='utf-8').read()
doc = f'''<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8">
<title>Enade 2025: Ciências Econômicas da UFPR</title><style>{CSS}</style></head><body>
<section class="capa">
  <div class="capa-topo">Universidade Federal do Paraná · Departamento de Economia</div>
  <div class="capa-meio">
    <div class="capa-tipo">Relatório técnico</div>
    <h1>Enade 2025<br><span>Ciências Econômicas da UFPR</span></h1>
    <p class="capa-sub">Resultado, posição relativa, áreas de conhecimento e perfil discente, com séries de 2015, 2018 e 2022 reproduzidas a partir dos microdados do Inep</p>
  </div>
  <div class="kpis">
    <div><b>5</b><span>Conceito Enade</span></div>
    <div><b>4,096</b><span>Conceito contínuo</span></div>
    <div><b>14º</b><span>de 236 cursos no país</span></div>
    <div><b>5º</b><span>de 61 federais</span></div>
  </div>
  <div class="capa-pe"><div>Flávio de Oliveira Gonçalves</div><div>20 de dezembro de 2026</div></div>
</section>
<section class="toc"><h2 class="toc-h">Sumário</h2><ol>{''.join(toc)}</ol></section>
<main>{corpo}</main></body></html>'''
open('relatorio.html', 'w', encoding='utf-8').write(doc)
print('figuras', nfig, 'seções', len(secoes))
json.dump(secoes, open('secoes.json', 'w'), ensure_ascii=False)
