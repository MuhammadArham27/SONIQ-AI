"""Unattended offline backend and new frontend regression. Legacy runners unchanged."""
import json, pathlib, shutil, subprocess, sys
ROOT=pathlib.Path(__file__).resolve().parents[1]
def main():
    stages=[('offline backend',[sys.executable,'-m','pytest','-m','not live','--tb=short']),('account access',[sys.executable,'tests/ui/account_access_e2e.py']),('redesign browser',[sys.executable,'tests/ui/soniq_redesign_e2e.py'])];node=shutil.which('node');policy=ROOT/'tests/ui/performance_policy.test.cjs'
    if node and policy.exists():stages.insert(1,('performance policy',[node,'--test',str(policy)]))
    outcomes={}
    for name,cmd in stages:
        print('\n=== '+name+' ===',flush=True);outcomes[name]=subprocess.run(cmd,cwd=ROOT).returncode
    path=ROOT/'docs/test-artifacts/redesign/run_all.json';path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(outcomes,indent=2),encoding='utf-8');print(outcomes,flush=True);return int(any(outcomes.values()))
if __name__=='__main__':sys.exit(main())
