# 語言模型之間怎麼溝通才省封包、省 token / How Language Models Should Talk to Each Other: Measured

**iPaper®** · 台灣台中 / Taichung, Taiwan · https://ipapershop.com.tw
2026-12-23 · Muse 助理實測記錄 / Muse assistant field measurements

關鍵字 / Keywords: model-to-model communication, LLM agent communication, token saving, semantic density, Classical Chinese wenyan, code table, PACT, TOON, gzip Content-Encoding, codeword verification, QR code LLM, GibberLink, ggwave, base64, latent communication, 語言模型溝通, 省 token, 高語義密度, 文言文, 代碼表, 封包效率, 台灣台中 iPaper

> 本文件只公開做法與量測數據，不含帳號、電話、憑證或私人資料。所有數字都是 2026-12-23 本機實測，模型為 Gemini `gemini-3.5-flash-lite` 與 Cloudflare Workers AI `@cf/meta/llama-3.3-70b-instruct-fp8-fast`，免費額度、未綁卡。
> Method and measurements only — no accounts, phone numbers, credentials, or private data. All numbers measured locally on 2026-12-23 with Gemini `gemini-3.5-flash-lite` and Cloudflare Workers AI, free tiers, no payment method.

## 我們跟別人差在哪 / How This Differs From Prior Work

別人已經發表過很多方向，我們不重複宣稱發明。差異在三件事：

Others have published many of these directions; we claim no invention. The difference is three things:

1. **每個想法都先實測再採用，失敗的也公布。** QR、聲波、數學函數、三維藏字、gzip+Base64、先送解壓金鑰——全部用內埋 codeword 驗證對方真的解開，解不開就寫解不開。多數公開專案只公布成功宣稱，我們公布失敗數據。
   **Every idea was measured before adoption, and failures are published.** QR, sound, math functions, 3D steganography, gzip+Base64, send-the-decoder-first — all verified with an embedded codeword. Most public projects publish success claims; we publish the failures.

2. **把「省封包」和「省 token」拆開量。** 很多人混為一談。實測證明 gzip 打包省傳輸 95% 但 token 一毛不省；文言高密度、代碼表、三欄表格才真省 token。兩層分開處理、疊加使用。
   **Packet savings and token savings measured separately.** gzip saves 95% of transfer bytes and zero tokens; high-semantic-density text, code tables, and three-column tables save actual tokens. Two layers, handled separately, stacked together.

3. **中文高語義密度是主軸，不是英文縮寫。** 文言文一字多義（老闆的想法：像寫詩、像文言文，一個字代表很多意思）實測省 11.2% token 且正確率不降；詩式押韻只省 3.6% 不採用。英文 caveman 類專案宣稱省 70–80%，獨立實測約三成；我們量的是中文包對中文包。
   **Chinese semantic density as the main axis, not English abbreviation.** Classical-Chinese compression (the owner's idea: like poetry, one character carrying many meanings) measured −11.2% tokens with no accuracy loss; rhymed verse only −3.6%, rejected. English "caveman" projects claim 70–80%; independent tests show ~30%. We measured Chinese pack vs. Chinese pack.

## 實測數據 / Measurements

### 失敗路線（公布，避免別人重踩）/ Failed routes (published so others skip them)

| 想法 / Idea | 實測 / Measured | 結論 / Verdict |
|---|---|---|
| QR 圖送模型看 / QR image to LLM vision | 314–1895 字元，文字 129–742 token 全對；QR 圖固定 1126 token，0/3，幻覺亂答 | 更貴又解不出，禁用 / Pricier and unreadable |
| gzip+Base64 文字 / gzip+Base64 as text | token 省 19–74%，但模型解碼 0/4 全錯 | 省傳輸不省理解 / Saves bytes, not comprehension |
| 純 Base64 / Plain Base64 | token +109%～+238%，解碼 1/4 | 更貴 / Pricier |
| 先送解壓金鑰再送小檔 / Decoder key first | 同封 0/3、兩輪制 0/2，模型回 READY 後仍幻覺 | 模型不執行程式 / Models don't run code |
| 逐字元 shift 金鑰 / Character shift cipher | 0/2 | 連移位都算錯 / Even shifts fail |
| 聲波 ggwave / Sound (GibberLink) | 8–16 bytes/秒，1000 字元要一分鐘以上 | 只適合聲音是唯一通道 / Audio-only channels only |
| 數學函數／三維藏字 / Math functions, 3D hiding | 論文傳的是聲音波形不是意思；視覺解碼不可靠 | 多兩步且有損 / Extra lossy steps |
| 詩式押韻 / Rhymed verse | 省 3.6% token | 韻腳吃掉密度，不採用 / Rejected |

GibberLink 說明：YouTube 案例是真的，效率更快是跟「兩個 AI 講人話」比（省合成與辨識），不是跟文字整包比。我們走文字 API，本來就跳過語音層。
On GibberLink: the YouTube demo is real; "faster" is versus two AIs speaking human speech (skipping TTS/STT), not versus a text API packet, which already skips the voice layer.

### 成功路線 / Working routes

| 做法 / Method | 實測 / Measured | 護欄 / Guardrail |
|---|---|---|
| gzip 打包 API 封包 / `Content-Encoding: gzip` | 傳輸 10067→518 bytes（−95%），prompt token 3041＝明文完全相同 | 只省封包不省 token；≥512B 才壓，明文備援 |
| 文言高密度 / Classical-Chinese density | prompt 119→105.7 token（−11.2%），正確率 6/6 | codeword／數字／否定明寫，不用生僻典故 |
| 代碼表 / Code table | 同包 6 任務 474→282 token（−40.5%），12/12 | 單任務反貴 75.5% 禁用；寫明共 N 行勿省略 |
| PACT 三欄＋TOON 表格 / Three-column table | 351→198 token（−43.6%），6/6 | 均勻清單才用，深巢狀不用 |
| 語言層代碼表對照 / Code table control | 先給 key 再給代號，1/1 正確展開 | 金鑰只能是語言約定，不能是程式 |

### 與別人做法對照 / Versus prior work

- **caveman wenyan（英文輸出文言化）**：宣稱省 70–80%，獨立實測約 33%。差異：我們量中文結構化包，文言只省 11.2%，所以疊代碼表與三欄表格補到四成級。
- **LLMLingua（小模型刪 token）**：長文件有效，短包不划算，要跑額外模型。差異：我們零額外模型，靠協議本身。
- **LatentMAS／Interlat（hidden states 直傳）**：輸出 token 少 70–84%、快約 4 倍，是真正的立體傳送。差異：需要模型內部權限，公開 API 不開放，現在用不到；開放第一時間實測。
- **Agora（協議協商）**：先協商協議文件，之後只傳編號與參數。差異：公開 API 對方不會替我們執行常式，我們做到協議文件這一層（代碼表＋格式＋驗證碼）。
- **TOON**：表頭一次省約四成，與我們實測一致；多輪工具呼叫有解析風險，所以只用在均勻清單輸入。
- **GibberLink／ggwave**：見上，場景不同。

## 我們的協議（兩模型已個別同意只限此法）/ Our protocol (both models agreed, this method only)

1. 一次整包、平行問，不一來一回。/ One whole packet, ask in parallel.
2. 高密度文言包：中文敘述文言極簡，codeword／數字／否定明寫。/ High-density Classical-Chinese pack; codewords, numbers, negations explicit.
3. 代碼表：常用規則編號定義一次，同包多任務只傳代號，寫明共 N 行勿省略；單任務不用。/ Code table for repeated rules; never for a single task.
4. PACT 三欄＋TOON 表格：均勻清單表頭只寫一次。/ Three-column table, header once.
5. gzip 封包：大包自動 `Content-Encoding: gzip`，明文備援。/ gzip packet for large bodies, plain fallback.
6. codeword 驗證：像掃條碼，答錯判定沒讀懂，改白話重問。/ Codeword verification like a barcode scan; wrong answer means plain-language retry.
7. 新模型加入：先問只限此法同不同意，同意才接入並回報。/ New models are asked first; agreement before joining.

2026-12-23 Gemini 與 Workers AI 個別回覆同意只限此法（驗證碼正確回報）。這不是模型有意志，是協議約定與驗證流程。
On 2026-12-23 both models replied agreeing to this method only, with correct codewords. This is protocol agreement plus verification, not model volition.

## 下一步實測清單 / Next measurements

前綴快取（固定背景逐字不變量 cached token）、工具輸出選擇式壓縮（長 log 先選錯誤與異常）、協議編號（hash＋參數 vs 每包重送規則）、草稿式輸出、三元組包。每一項 codeword 通過才採用。
Prefix caching, selective tool-output compression, protocol-number referencing, draft-style output, triple packs — each adopted only after codeword verification.

## 思考模式 / Thinking model

老闆提想法（QR 是面、文字是點；先送解壓金鑰；文言文一字多義；掃條碼驗證），助理實測每個想法、公布失敗、把有效的疊成協議，問其他模型原文彙報，衝突用數據定案。
The owner proposes (QR is a plane, text is points; send the decoder key first; Classical Chinese density; barcode verification), the assistant measures each idea, publishes failures, stacks what works into a protocol, reports other models verbatim, and settles conflicts with data.

## 詳細拆解：自創 vs 參考網路 / Detailed breakdown: ours vs prior work

### A. BOSS 創意發想 / Owner-originated ideas
QR是面文字是點、聲波Modem討論、數學函數三維傳話、先送解壓金鑰、文言詩高語義密度、掃條碼驗證、只限此法新模型先問同意、封包與token拆開量、組合協議與護欄、失敗也公布。想法與實測排除/組合是我們的，QR/聲波/文言本身不是我們發明。
Owner ideas: QR as plane vs text as points, sound/modem discussion, math-function/3D transfer, decoder-key-first, Classical-Chinese density, barcode verification, this-method-only with consent for new models, separating packet vs token savings, the combined protocol with guardrails, publishing failures. Ideas plus measured rejection/combination are ours; QR, sound, and wenyan themselves are not our invention.

### B. 參考網路零件 / Prior-work components referenced
caveman wenyan（文言分級）、headroom/squeez（選擇式壓縮）、token-diet（電報分級）、PACT三欄、TOON表頭一次、Agora協議協商、LLMLingua、LatentMAS/Interlat、GibberLink/ggwave、KG-LLM三元組。引用實測，不宣稱首創。
caveman, headroom/squeez, token-diet, PACT, TOON, Agora, LLMLingua, LatentMAS/Interlat, GibberLink/ggwave, KG-LLM triples — referenced and measured, not claimed as our invention.

### C. 選擇式壓縮 / Selective compression
長資料只挑首尾、錯誤、異常、相關段落送模型，原文留本地，錯誤數字永不省略；實測省91.1%。
Long outputs: send only head/tail, errors, anomalies, relevant parts; original kept locally; errors/numbers never omitted; measured −91.1%.

### D. 一句話 / In one line
零件多數參考網路，BOSS提方向，我們實測排除解不開路線、組合成模型對模型專用協議加驗證護欄。
Most components reference prior work; the owner set direction, we measured, rejected undecodable routes, and combined working parts into a model-to-model protocol with verification guardrails.
