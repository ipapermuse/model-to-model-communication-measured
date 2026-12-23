from pack import wenyan, pack, verify, pact
def test_all():
    assert "CW-X1" in wenyan("請檢查 CW-X1 數量300 不要刪")
    assert "勿" in wenyan("不要刪")
    p,m=pack("請檢查"*200,codeword="CW-T1"); assert m["sent_bytes"]<m["plain_bytes"]
    assert verify("CW-T1 ok","CW-T1") and not verify("bad","CW-T1")
if __name__=="__main__": test_all(); print("ok")
