"""Run the service checks and Java proxy, preserving their actual exit codes."""
from pathlib import Path
import os
import subprocess
import sys
import json
from build_java import find_jdk

ROOT=Path(__file__).resolve().parents[1]
DOCS=ROOT/'docs'
java=find_jdk().with_name('java.exe' if os.name=='nt' else 'java')
commands=[
    ('tests-http.txt',[sys.executable,'-X','utf8',str(ROOT/'tests'/'test_integration.py')]),
    ('test-proxy-java.txt',[str(java),'-Dfile.encoding=UTF-8','-cp',str(ROOT/'soap-service'/'target'/'calculatrice-soap.jar'),'fr.calceo.ws.CalculatorClient'])
]
failures=[]
for name,command in commands:
    result=subprocess.run(command,capture_output=True,text=True,encoding='utf-8')
    output=result.stdout+result.stderr
    (DOCS/name).write_text(output,encoding='utf-8')
    print(output)
    if result.returncode:failures.append(name)
report=ROOT/'tests'/'artifacts'/'browser-report.json'
if report.exists():
    (DOCS/'verification-navigateur.json').write_text(report.read_text(encoding='utf-8'),encoding='utf-8')
if failures:
    raise SystemExit('Échecs : '+', '.join(failures))
print('HTTP integration and Java proxy checks passed.')
