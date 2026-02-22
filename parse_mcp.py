import urllib.request, json
url = 'https://lab.leapter.com/runtime/api/v1/80a07be1-f3bf-48b1-9571-bee2971d8f41/d1ab4c29-985f-4052-8c15-640bdc1b67c5/mcp'
key = 'lpt_cuDRXO741ZtJOxT0lbLb576MJ4NC1GTYix9vEag2QgY'

body = json.dumps({'jsonrpc':'2.0', 'id':2, 'method':'tools/list', 'params':{}}).encode()
req = urllib.request.Request(url, data=body, headers={'Content-Type':'application/json', 'X-API-Key':key}, method='POST')

try:
    with urllib.request.urlopen(req) as r:
        data = json.loads(r.read())
        tools = data.get('result', {}).get('tools', [])
        
        with open('d:/billing/mcp_parsed.md', 'w', encoding='utf-8') as f:
            f.write(f"Found {len(tools)} tools on the endpoint:\n\n")
            
            for t in tools:
                name = t.get("name")
                desc = t.get("description", "No description")
                f.write(f"### [{name}]\n")
                f.write(f"**Description:** {desc}\n\n")
                
                schema = t.get("inputSchema", {})
                props = schema.get("properties", {})
                req_props = schema.get("required", [])
                
                if props:
                    f.write("**Variables:**\n")
                    for pname, pinfo in props.items():
                        req_mark = "(Required)" if pname in req_props else "(Optional)"
                        ptype = pinfo.get("type", "unknown")
                        pdesc = pinfo.get("description", "")
                        f.write(f"- `{pname}` [{ptype}] {req_mark}: {pdesc}\n")
                else:
                    f.write("**Variables:** None required.\n")
                f.write("\n")
            print("Successfully wrote md file")
except Exception as e:
    print('Failed to fetch:', e)
