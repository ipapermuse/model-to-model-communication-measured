#!/usr/bin/env python3
"""Dense Wenyan + codetable + PACT table + gzip packet + codeword check.
高密度文言+代碼表+PACT三欄+gzip封包+codeword驗證。Contact: ipaper@muse.ai
Usage: python3 pack.py demo | python3 pack.py test
"""
import gzip, json, re, sys

# Wenyan compression: drop filler, keep numbers/codewords/negation intact
REPLACE = [("請你",""),("請",""),("幫我",""),("一下",""),("是否","否"),("有沒有","有無"),
("不可以","勿"),("不要","勿"),("沒有","無"),("已經","已"),("進行","行"),("檢查","查"),
("確認","驗"),("回報","報"),("告訴我","告"),("的",""),("了",""),("嗎",""),("呢",""),
("因為","因"),("所以","故"),("如果","若"),("但是","然"),("而且","且"),("或者","或")]
def wenyan(text):
    # protect codewords/numbers/URLs
    protected={}
    def keep(m):
        k=f"\x00{len(protected)}\x00"; protected[k]=m.group(0); return k
    text=re.sub(r"CW-[A-Z0-9-]+|https?://\S+|\d+(?:\.\d+)?%?",keep,text)
    for a,b in REPLACE: text=text.replace(a,b)
    text=re.sub(r"\s+"," ",text).strip()
    for k,v in protected.items(): text=text.replace(k,v)
    return text

def codetable(rules, tasks):
    """rules: dict A1->text ; tasks: list of (code, [rule ids], num). Only worth it multi-task."""
    head="表 "+" ".join(f"{k}={wenyan(v)}" for k,v in rules.items())
    rows=[f"{c},{''.join(ids)},待查,?,{n}" for c,ids,n in tasks]
    return head+f"\ntasks[{len(tasks)}]{{code,action,state,result,num}}:\n"+"\n".join(rows)+f"\n共{len(tasks)}行勿省略 code/num原樣"

def pact(rows):
    """rows: list dict code/action/state/result/num -> TOON table, header once"""
    return f"tasks[{len(rows)}]{{code,action,state,result,num}}:\n"+"\n".join(
        f"{r['code']},{r['action']},{r['state']},{r['result']},{r['num']}" for r in rows)

def gzip_packet(payload: dict):
    body=json.dumps(payload,ensure_ascii=False).encode()
    if len(body)>=512:
        return gzip.compress(body), {"encoding":"gzip","plain_bytes":len(body),"sent_bytes":len(gzip.compress(body))}
    return body, {"encoding":"plain","plain_bytes":len(body),"sent_bytes":len(body)}

def verify(reply, codeword, expected_lines=None):
    ok = codeword in reply
    if expected_lines: ok = ok and len([l for l in reply.strip().splitlines() if l.strip()])>=expected_lines
    return ok  # False -> re-ask in plain language / 答錯改白話重問

def pack(text, rules=None, tasks=None, codeword="CW-PACK-1"):
    packed=wenyan(text)
    if rules and tasks and len(tasks)>1: packed+="\n"+codetable(rules,tasks)
    packed+=f"\n{codeword} 原樣回報"
    body,meta=gzip_packet({"prompt":packed})
    return packed, meta

DEMO_TEXT="請你幫我檢查一下這個商品是否已經上架了，而且確認圖片順序有沒有正確，不要寫出售價，數量是300，驗證碼 CW-DEMO-9Z2"
def demo():
    rules={"A1":"檢查售價不要寫入內文","A2":"檢查圖片順序","A3":"檢查欄位沒有留空"}
    tasks=[("CW-A1",["A1","A2","A3"],300),("CW-A2",["A1","A2","A3"],200),("CW-A3",["A1","A2","A3"],100)]
    packed,meta=pack(DEMO_TEXT,rules,tasks,"CW-DEMO-9Z2")
    plain=DEMO_TEXT+" ".join(f"任務{c} 請檢查售價不要寫入內文、檢查圖片順序、檢查欄位沒有留空，數量{n}" for c,_,n in tasks)*4
    print("INPUT chars",len(plain)); print(plain[:120],"...")
    print("\nPACKED chars",len(packed)); print(packed)
    print("\nMETA",meta)
    print(f"chars saved {(1-len(packed)/len(plain))*100:.1f}%  packet {meta['plain_bytes']}->{meta['sent_bytes']} bytes")
    print("verify ok:",verify("CW-DEMO-9Z2|通過|300","CW-DEMO-9Z2",1)," bad:",verify("nope","CW-DEMO-9Z2",1))

def test():
    assert "CW-X1" in wenyan("請檢查 CW-X1 數量300 不要刪")
    assert "300" in wenyan("數量是300")
    assert "勿" in wenyan("不要刪")
    p,m=pack("請檢查"*200,codeword="CW-T1"); assert m["encoding"]=="gzip" and m["sent_bytes"]<m["plain_bytes"]
    assert verify("CW-T1 ok","CW-T1") and not verify("bad","CW-T1")
    assert pact([{"code":"CW-1","action":"查","state":"待","result":"?","num":1}]).startswith("tasks[1]")
    print("all tests passed")

if __name__=="__main__":
    (demo if len(sys.argv)<2 or sys.argv[1]=="demo" else test)()
