"""Run named queries from a .sql file against olist.db. Usage: python scripts/run_sql.py <repo_root> <sql_file> [--expect-zero]"""
import sys, re, json, sqlite3, os
import pandas as pd
root, sqlf = sys.argv[1], sys.argv[2]; expect0 = '--expect-zero' in sys.argv
con = sqlite3.connect(os.path.join(root, 'data/clean/olist.db'))
blocks = re.split(r'^-- name: (\w+)\s*$', open(os.path.join(root, sqlf)).read(), flags=re.M)
res, fails = {}, []
for name, body in zip(blocks[1::2], blocks[2::2]):
    df = pd.read_sql_query(body.strip(), con); res[name] = df
    if expect0:
        v = int(df.iloc[0, 0]); print(('PASS' if v == 0 else 'FAIL'), name, v); fails += [name] if v else []
    else:
        print(f'\n## {name}'); print(df.to_string(index=False))
if expect0: assert not fails, fails
else:
    os.makedirs(os.path.join(root, 'docs/kpi_results'), exist_ok=True)
    for n, d in res.items(): d.to_csv(os.path.join(root, f'docs/kpi_results/{n}.csv'), index=False)
