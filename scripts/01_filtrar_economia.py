"""Filtra os microdados do Enade para a área de Ciências Econômicas (CO_GRUPO = 13).

Uso: python 01_filtrar_economia.py <pasta_DADOS> <ano> <pasta_saida>

Desde a adequação à LGPD, cada arquivo arqN é publicado de forma independente
(ordem de linhas diferente), de modo que NÃO se faz junção entre arquivos no
nível do estudante. O vínculo possível é o código de curso (CO_CURSO).
O script identifica os cursos da área em arq1 e filtra todos os demais arquivos
por esses códigos, preservando todas as colunas originais como texto.
"""
import sys, glob, os, re
import pandas as pd

GRUPO_ECONOMIA = "13"


def ler(path, **kw):
    return pd.read_csv(path, sep=";", dtype=str, encoding="latin1",
                       quotechar='"', keep_default_na=False, **kw)


def main(pasta, ano, saida):
    os.makedirs(saida, exist_ok=True)
    arq1 = os.path.join(pasta, f"microdados{ano}_arq1.txt")
    a1 = ler(arq1)
    a1.columns = [c.strip().strip('"') for c in a1.columns]
    cursos = set(a1.loc[a1["CO_GRUPO"].str.strip() == GRUPO_ECONOMIA, "CO_CURSO"].str.strip())
    print(f"{ano}: {len(cursos)} cursos de Economia em arq1")
    arquivos = sorted(glob.glob(os.path.join(pasta, f"microdados{ano}_arq*.txt")),
                      key=lambda p: int(re.search(r"arq(\d+)", p).group(1)))
    for p in arquivos:
        n = re.search(r"(arq\d+)", p).group(1)
        out = os.path.join(saida, f"eco{ano}_{n}.csv")
        partes = []
        for ch in ler(p, chunksize=400_000):
            ch.columns = [c.strip().strip('"') for c in ch.columns]
            partes.append(ch[ch["CO_CURSO"].str.strip().isin(cursos)])
        df = pd.concat(partes)
        df.to_csv(out, index=False)
        print(f"  {n}: {len(df)} linhas -> {os.path.basename(out)}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
