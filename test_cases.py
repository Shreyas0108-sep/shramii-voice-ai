import json
from pathlib import Path
import db
from agent import run
cases=[('1','7','',False,'retry'),('2','','',True,'review'),('3','1','Actually, I will not be home',True,'review'),('4','1','Come sometime after lunch, maybe',True,'review'),('5','3','Washing machine leaking, near SBI, 11 AM',True,'review'),('6','1','There is a burning smell from the fridge',True,'review'),('7','1','How much will the repair cost?',True,'review'),('8','1','Do not call me again',True,'opt_out')]
results=[]
for n,key,reply,handoff,action in cases:
    db.seed()
    try:
        r=run(1,key,reply); passed=r['handoff']==handoff and r['action']==action
        if n=='5': passed=passed and 'full' in r['reason']
        if n=='8': passed=passed and db.visit(1)['opted_out'] and run(1,'1')['action']=='blocked'
        results.append({'case':n,'passed':passed,'result':r})
    except Exception as e: results.append({'case':n,'passed':False,'error':str(e)})
    print(results[-1])
Path('docs/test_results.json').write_text(json.dumps(results,indent=2,ensure_ascii=False,default=str))
print(sum(r['passed'] for r in results),'of 8 passed')
