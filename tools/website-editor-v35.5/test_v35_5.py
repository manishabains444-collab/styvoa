import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent/'rules'))
import rules_preflight as pre
from rules_patch import RulesPatchError
from urllib.parse import quote

ROOT=pre.ROOT
expect = ROOT+'admins/editor_probe_owner'
assert pre._canonical_mock_path(expect)==expect
assert pre._canonical_mock_path(expect.replace('(default)','%28default%29'))==expect
assert pre._canonical_mock_path('projects/styvoa'+expect.replace('(default)','%28default%29'))=='projects/styvoa'+expect
assert pre._canonical_mock_path('/projects/styvoa'+expect.replace('(default)','%28default%29'))=='/projects/styvoa'+expect
for bad in [expect.replace('admins/', 'admins%2F'),expect.replace('admins/', 'admins%252F'),expect+'%00',expect.replace('/admins/','%2fadmins/'),expect+'%20',123,{'path':expect},None]:
    assert pre._canonical_mock_path(bad) is None, bad

calls=[]
def good_request(url,method='GET',body=None,auth=True):
    assert method=='POST' and url.endswith('projects/styvoa:test')
    suite=body['testSuite']['testCases']
    if body['source']==pre.CONTROL:
        return {'testResults':[{'state':'SUCCESS'} for _ in suite]}
    results=[]
    for case in suite:
        auth=case['request']['auth']
        functions=[]
        if auth:
            path='projects/styvoa'+ROOT+'admins/'+auth['uid']
            functions=[{'function':'exists','args':[path.replace('(default)','%28default%29')]}, {'function':'get','args':[path.replace('(default)','%28default%29')]}]
        results.append({'state':'SUCCESS','functionCalls':functions})
    return {'testResults':results}

out=pre.test_source(good_request,{'files':[{'name':'r','content':'safe'}]})
assert out['cases']==len(pre.cases()[0])
print('Rules simulator: path-normalization '+str(out['cases'])+' cases PASSED')

def bad_request(url,method='GET',body=None,auth=True):
    resp=good_request(url,method,body,auth)
    if body['source']!=pre.CONTROL:
        for result in resp['testResults']:
            if result.get('functionCalls'):
                result['functionCalls'][0]['args'][0]='/databases/%2Fdefault%2F/documents/admins/editor_probe_owner'
                break
    return resp
try:
    pre.test_source(bad_request,{'files':[{'name':'r','content':'safe'}]})
except RulesPatchError:
    print('Rules simulator: encoded path injection correctly rejected')
else:
    raise AssertionError('Unsafe encoded path was not rejected')