import argparse,json
from .neutral import export_db
if __name__=='__main__':
    p=argparse.ArgumentParser(description='Export trusted local SQLite database; sensitive data included')
    p.add_argument('--from',dest='source',required=True);p.add_argument('--out',required=True);a=p.parse_args()
    print(json.dumps(export_db(a.source,a.out),ensure_ascii=False,indent=2))
