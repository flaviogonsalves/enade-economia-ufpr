import json, subprocess, re
sec=json.load(open('secoes.json'))
n=int(re.search(r'Pages:\s+(\d+)',subprocess.run(['pdfinfo','relatorio.pdf'],capture_output=True,text=True).stdout).group(1))
pages=[subprocess.run(['pdftotext','-f',str(i),'-l',str(i),'-layout','relatorio.pdf','-'],capture_output=True,text=True).stdout for i in range(1,n+1)]
out={}
for sid,num,t in sec:
    pat=re.compile(r'^\s*'+(re.escape(num)+r'\s+' if num else '')+re.escape(t[:25]),re.M)
    for i,p in enumerate(pages[2:],start=3):
        if pat.search(p): out[sid]=i; break
print(out); json.dump(out,open('paginas.json','w'))
