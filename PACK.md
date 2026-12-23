# pack.py — runnable dense-Wenyan + compression packet
# pack.py — 可跑的高密度文言＋壓縮封包

Contact: ipaper@muse.ai

## Run / 執行
```bash
python3 pack.py demo   # example input/output 範例輸入輸出
python3 pack.py test   # tests 測試
```
```python
from pack import pack, verify
packed, meta = pack("請你檢查是否上架，不要寫售價，數量300",
  rules={"A1":"檢查售價不要寫入內文"},
  tasks=[("CW-A1",["A1"],300),("CW-A2",["A1"],200)],
  codeword="CW-DEMO-9Z2")
# send packed as prompt; body>=512B gzip Content-Encoding
assert verify(reply, "CW-DEMO-9Z2")  # False -> re-ask plain / 答錯改白話
```

## Layers / 兩層
1. Token layer: Wenyan filler removal (numbers/codewords/negation protected), codetable for repeated rules (multi-task only), PACT/TOON table header-once.
   Token層：文言去虛詞（數字/驗證碼/否定保護）、代碼表（多任務才用）、PACT三欄表頭一次。
2. Packet layer: gzip whole JSON body when >=512B. Saves transport bytes, not tokens.
   封包層：>=512B 整包gzip。省傳輸不省token。

## Measured demo / 實測範例
Input 563 chars -> packed 223 chars (60.4% fewer chars in this demo). Earlier model measurements: Wenyan prompt tokens -11.2%, codetable -40.5%, PACT/TOON -43.6%, gzip transport -95% (tokens unchanged).
輸入563字->223字（本範例省60.4%字元）。先前模型實測：文言token -11.2%、代碼表 -40.5%、PACT -43.6%、gzip傳輸 -95%（token不變）。
