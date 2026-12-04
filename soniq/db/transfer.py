import argparse,json
from .tools import transfer
if __name__=='__main__':
    p=argparse.ArgumentParser(description='Verified SQLite online snapshot transfer (database only)')
    p.add_argument('--from',dest='source',required=True);p.add_argument('--to',dest='target',required=True);p.add_argument('--dry-run',action='store_true')
    a=p.parse_args();print(json.dumps(transfer(a.source,a.target,a.dry_run),ensure_ascii=False,indent=2))
