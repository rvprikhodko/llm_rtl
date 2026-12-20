"""Приёмка по доказанным критериям; неизвестные требования не скрывают доказанный отказ."""

def functional_status(phase):
    if not phase:return 'inconclusive'
    if (phase.get('checks') or {}).get('source_policy',{}).get('status')=='fail':return 'fail'
    unknown=False
    runs=phase.get('runs',[])
    for run in runs:
        compile=run.get('compile') or {};simulation=run.get('simulation') or {}
        if compile.get('timed_out'):
            unknown=True;continue
        if compile.get('exit_code') not in (None,0):return 'fail'
        if compile.get('exit_code')==0 and run.get('target_binding') is False:return 'fail'
        if simulation.get('timed_out'):
            unknown=True;continue
        if simulation.get('exit_code') not in (None,0):return 'fail'
        if simulation.get('exit_code')==0 and run.get('pass') is False:return 'fail'
        if run.get('pass') is not True or compile.get('exit_code')!=0 or simulation.get('exit_code')!=0 or run.get('target_binding') is not True:unknown=True
    if unknown:return 'inconclusive'
    return 'pass' if runs and phase.get('verdict')=='pass' else 'inconclusive'

def decide(result,spec):
    scope=result['checks'];up=result.get('upstream') or {};sup=result.get('supplemental')
    checks={}
    for name,check in scope.items():checks['submission.'+name]={'status':check['status']}
    for name,phase in (('upstream',up),('contract',sup)):
        if phase and (phase.get('checks') or {}).get('source_policy',{}).get('status')=='fail':
            checks['policy.'+name]={'status':'fail'}
    authority=spec.get('upstream_authority','required')
    u=functional_status(up);s=functional_status(sup) if sup else None
    conflict=False
    if authority=='diagnostic_only':
        checks['functional.contract']={'status':s or 'inconclusive','scope':spec['scope_ru']}
    elif sup:
        if u=='fail' and s=='pass' and spec.get('upstream_fail_is_qualified'):
            checks['functional.combined']={'status':'fail','reason':'qualified_required_domain_failed'}
        elif u=='fail' and s=='pass':
            conflict=True;checks['functional.combined']={'status':'inconclusive','reason':'upstream_contract_conflict'}
        else:checks['functional.combined']={'status':'fail' if 'fail' in (u,s) else 'pass' if u==s=='pass' else 'inconclusive'}
    else:checks['functional.upstream']={'status':u}
    synth=result.get('synthesis') or {'status':'inconclusive'}
    checks['synthesis']={'status':synth['status']}
    checks['structure']={'status':(result.get('structure') or {'status':'not_applicable'})['status']}
    failures=[k for k,v in checks.items() if v['status']=='fail']
    unknown=[k for k,v in checks.items() if v['status'] not in ('pass','fail','not_applicable')]
    pending=spec.get('unresolved_requirements_ru',spec.get('ambiguities_ru',[]))
    if failures:
        return {'verdict':'fail','reason':'qualified_criteria_failed','failed_criteria':failures,'pending_requirements_ru':pending,'criterion_results':checks}
    if conflict:
        return {'verdict':'review_required','reason':'upstream_and_contract_tests_disagree','failed_criteria':[],'pending_requirements_ru':pending,'criterion_results':checks}
    if unknown:
        return {'verdict':'inconclusive','reason':'required_measurement_incomplete','unknown_criteria':unknown,'failed_criteria':[],'pending_requirements_ru':pending,'criterion_results':checks}
    if pending:
        return {'verdict':'review_required','reason':'explicit_domain_passed_unresolved_requirements','failed_criteria':[],'pending_requirements_ru':pending,'criterion_results':checks}
    if spec.get('coverage_status')=='upstream_only':
        return {'verdict':'review_required','reason':'independent_contract_qualification_missing','failed_criteria':[],'pending_requirements_ru':pending,'criterion_results':checks}
    return {'verdict':'pass','reason':'qualified_criteria_passed','failed_criteria':[],'pending_requirements_ru':[],'criterion_results':checks}

def regression_tests():
    ok={'verdict':'pass','runs':[{'compile':{'exit_code':0,'timed_out':False},'simulation':{'exit_code':0,'timed_out':False},'target_binding':True,'pass':True}]}
    bad={'verdict':'fail','runs':[{'compile':{'exit_code':0,'timed_out':False},'simulation':{'exit_code':1,'timed_out':False},'target_binding':True,'pass':False}]}
    base={'checks':{'declared_sources':{'status':'pass'}},'upstream':ok,'supplemental':ok,
          'synthesis':{'status':'pass'},'structure':{'status':'not_applicable'}}
    spec={'scope_ru':'test','coverage_status':'supplemented','upstream_authority':'diagnostic_only','unresolved_requirements_ru':[]}
    import copy
    def run(change,policy,expected):
        r=copy.deepcopy(base);r.update(change);p=copy.deepcopy(spec);p.update(policy);got=decide(r,p)['verdict'];assert got==expected,(change,policy,got,expected)
    run({}, {},'pass')
    run({}, {'unresolved_requirements_ru':['ambiguous flag']},'review_required')
    run({'synthesis':{'status':'fail'}},{'unresolved_requirements_ru':['ambiguous flag']},'fail')
    run({'structure':{'status':'fail'}},{'unresolved_requirements_ru':['ambiguous flag']},'fail')
    run({'supplemental':bad},{'unresolved_requirements_ru':['ambiguous flag']},'fail')
    run({'upstream':bad},{},'pass')
    run({'upstream':bad},{'upstream_authority':'required'},'review_required')
    run({'upstream':bad},{'upstream_authority':'required','upstream_fail_is_qualified':True},'fail')
    run({'upstream':bad,'synthesis':{'status':'fail'}},{'upstream_authority':'required'},'fail')
    run({'supplemental':{'verdict':'inconclusive'}},{},'inconclusive')
    run({'supplemental':{'verdict':'fail','runs':[{'compile':{'timed_out':False},'simulation':{'timed_out':True}}]}},{},'inconclusive')
    run({'checks':{'protected_files':{'status':'fail'}}},{'unresolved_requirements_ru':['ambiguous flag']},'fail')
    run({'upstream':{'verdict':'pass','checks':{'source_policy':{'status':'fail'}}}},{},'fail')
    complete_fail={'compile':{'exit_code':0,'timed_out':False},'target_binding':True,'simulation':{'exit_code':1,'timed_out':False},'pass':False}
    complete_pass={'compile':{'exit_code':0,'timed_out':False},'target_binding':True,'simulation':{'exit_code':0,'timed_out':False},'pass':True}
    timeout={'compile':{'exit_code':0,'timed_out':False},'target_binding':True,'simulation':{'exit_code':None,'timed_out':True},'pass':False}
    compile_fail={'compile':{'exit_code':2,'timed_out':False},'simulation':None,'target_binding':False,'pass':False}
    compile_timeout={'compile':{'exit_code':None,'timed_out':True},'simulation':None,'target_binding':False,'pass':False}
    for runs,expected in [([complete_fail,timeout],'fail'),([timeout,complete_fail],'fail'),
        ([complete_pass,timeout],'inconclusive'),([timeout],'inconclusive'),([compile_timeout],'inconclusive'),
        ([compile_fail,timeout],'fail'),([compile_timeout,compile_fail],'fail'),([complete_pass,complete_pass],'pass')]:
        got=functional_status({'verdict':'fail' if expected!='pass' else 'pass','runs':runs});assert got==expected,(runs,got,expected)
    assert functional_status({'verdict':'fail','runs':[]})=='inconclusive'
    assert functional_status({'verdict':'pass','runs':[]})=='inconclusive'
    return {'tests':23,'passed':True}
