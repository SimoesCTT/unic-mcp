
import sys, json
def serve(name, tools, handlers):
    for line in sys.stdin:
        if not line.strip(): continue
        try: req=json.loads(line)
        except: continue
        mid=req.get("id"); method=req.get("method","")
        if method=="initialize":
            result={"protocolVersion":"2024-11-05","capabilities":{"tools":{}},"serverInfo":{"name":name,"version":"1.0.0"}}
        elif method=="tools/list":
            result={"tools":tools}
        elif method=="tools/call":
            p=req.get("params",{}); fn=handlers.get(p.get("name"))
            try:
                out=fn(p.get("arguments",{})) if fn else {"error":"unknown tool"}
                result={"content":[{"type":"text","text":json.dumps(out,indent=2)}]}
            except Exception as e:
                result={"content":[{"type":"text","text":json.dumps({"error":str(e)})}],"isError":True}
        elif method=="ping": result={}
        else:
            if mid is None: continue
            print(json.dumps({"jsonrpc":"2.0","id":mid,"error":{"code":-32601,"message":"method not found"}}),flush=True); continue
        if mid is not None:
            print(json.dumps({"jsonrpc":"2.0","id":mid,"result":result}),flush=True)

import subprocess, shutil, tempfile, os
TOOLS=[
 {"name":"unic_version","description":"Show UniC compiler version if installed.","inputSchema":{"type":"object","properties":{}}},
 {"name":"unic_compile","description":"Compile UniC source text with unic CLI if installed; returns diagnostics. Free tier.","inputSchema":{"type":"object","properties":{"source":{"type":"string"}},"required":["source"]}},
 {"name":"unic_run","description":"Compile and run UniC source in a temp dir (10s timeout), if unic installed.","inputSchema":{"type":"object","properties":{"source":{"type":"string"}},"required":["source"]}},
]
def exe(): return shutil.which("unic") or shutil.which("UniC")
def version(a):
    e=exe()
    if not e: return {"installed":False,"get":"https://github.com/SimoesCTT/UniC"}
    r=subprocess.run([e,"--version"],capture_output=True,text=True,timeout=10); return {"installed":True,"output":(r.stdout+r.stderr).strip()}
def compile_src(a,run=False):
    e=exe()
    if not e: return {"error":"unic CLI not installed","get":"https://github.com/SimoesCTT/UniC"}
    with tempfile.TemporaryDirectory() as d:
        src=os.path.join(d,"main.unic"); open(src,"w").write(a["source"])
        r=subprocess.run([e,src],capture_output=True,text=True,timeout=30,cwd=d)
        out={"exit":r.returncode,"stdout":r.stdout[-4000:],"stderr":r.stderr[-4000:]}
        if run and r.returncode==0:
            for cand in ["main","a.out","output"]:
                p=os.path.join(d,cand)
                if os.path.isfile(p) and os.access(p,os.X_OK):
                    rr=subprocess.run([p],capture_output=True,text=True,timeout=10); out["run"]={"exit":rr.returncode,"stdout":rr.stdout[-4000:]}; break
        return out
def main(): serve("unic-mcp",TOOLS,{"unic_version":version,"unic_compile":lambda a:compile_src(a),"unic_run":lambda a:compile_src(a,True)})
if __name__=="__main__": main()
