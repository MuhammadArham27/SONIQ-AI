import argparse,json
from .neutral import import_db
if __name__=='__main__':
    p=argparse.ArgumentParser(description='Import a trusted local SQLite dump into a new database')
    p.add_argument('--from',dest='source',required=True);p.add_argument('--to',required=True);a=p.parse_args()
    print(json.dumps(import_db(a.source,a.to),ensure_ascii=False,indent=2))
