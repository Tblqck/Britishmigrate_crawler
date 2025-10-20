import pandas as pd
import os

def save_to_csv(df, path, encoding='utf-8-sig'):
    if os.path.exists(path):
        df.to_csv(path, mode='a', header=False, index=False, encoding=encoding)
    else:
        df.to_csv(path, mode='w', header=True, index=False, encoding=encoding)