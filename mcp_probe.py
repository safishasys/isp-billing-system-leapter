import urllib.request, json

url = 'https://lab.leapter.com/runtime/api/v1/80a07be1-f3bf-48b1-9571-bee2971d8f41/d1ab4c29-985f-4052-8c15-640bdc1b67c5/mcp'
key = 'lpt_cuDRXO741ZtJOxT0lbLb576MJ4NC1GTYix9vEag2QgY'

def call(method, id_, params=None):
    body = json.dumps({'jsonrpc':'2.0','id':id_,'method':method,'params':params or {}}).encode()
    req = urllib.request.Request(url, data=body, headers={'Content-Type':'application/json','X-API-Key':key}, method='POST')
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read())

# 1. initialize
init = call('initialize', 1, {
    'protocolVersion': '2024-11-05',
    'capabilities': {},
    'clientInfo': {'name': 'test-client', 'version': '1.0'}
})
print('=== SERVER INFO ===')
print(json.dumps(init.get('result', {}), indent=2))

# 2. tools/list
tools = call('tools/list', 2)
print('\n=== TOOLS LIST ===')
print(json.dumps(tools.get('result', tools.get('error', {})), indent=2))

# 3. resources/list
try:
    res = call('resources/list', 3)
    print('\n=== RESOURCES LIST ===')
    print(json.dumps(res.get('result', res.get('error', {})), indent=2))
except Exception as e:
    print(f'\n=== RESOURCES ERROR ===\n{e}')

# 4. prompts/list
try:
    prm = call('prompts/list', 4)
    print('\n=== PROMPTS LIST ===')
    print(json.dumps(prm.get('result', prm.get('error', {})), indent=2))
except Exception as e:
    print(f'\n=== PROMPTS ERROR ===\n{e}')
