"""Offline-only test entry point; process-local temporary directory, no runtime."""
import importlib.abc
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'tests')]
class NoRuntime(importlib.abc.MetaPathFinder):
    def find_spec(self,fullname,path=None,target=None):
        if fullname.split('.')[0] in {'carla','torch','rclpy','rfdetr'}:
            raise RuntimeError('OFFLINE_ONLY '+fullname)
sys.meta_path.insert(0,NoRuntime())

if __name__=='__main__':
    run=sys.argv[1];modules=sys.argv[2:]
    tmp=HERE/'tmp'/run;tmp.mkdir(parents=True,exist_ok=False)
    os.environ['TEMP']=os.environ['TMP']=str(tmp)
    tempfile.tempdir=str(tmp)
    os.environ['M3_SESSION_TEST_OUTPUT']=str(tmp/'session-fixtures')
    suite=unittest.defaultTestLoader.loadTestsFromNames(modules)
    with (HERE/(run+'.log')).open('x',encoding='utf-8') as f:
        result=unittest.TextTestRunner(stream=f,verbosity=2).run(suite)
    summary=dict(tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),
                 skipped=len(result.skipped),successful=result.wasSuccessful(),modules=modules,
                 runtime_imports=[n for n in ['carla','torch','rfdetr','rclpy'] if n in sys.modules])
    with (HERE/(run+'.json')).open('x',encoding='utf-8') as f:json.dump(summary,f,indent=2)
    print(json.dumps(summary));sys.exit(0 if result.wasSuccessful() else 1)
