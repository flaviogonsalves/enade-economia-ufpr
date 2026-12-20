import pandas as pd
def num(s):
    return pd.to_numeric(s.astype(str).str.strip().str.replace(',', '.'), errors='coerce')
