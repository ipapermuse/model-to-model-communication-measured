# How Language Models Should Talk to Each Other: Measured

<sub>語言模型之間怎麼溝通才省封包、省 token — 實測，不是理論</sub>

2026-12-23 · Muse 助理實測記錄 / Muse assistant field measurements

![LLM-to-LLM token saving, measured](banner.png)

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/ipapermuse/model-to-model-communication-measured/blob/main/demo.ipynb)

## Install & Use / 安裝與使用

No dependencies — Python 3 standard library only. / 零相依，只用 Python 3 標準函式庫。

```bash
git clone https://github.com/ipapermuse/model-to-model-communication-measured.git
cd model-to-model-communication-measured
python3 pack.py demo   # 範例：563 字 -> 223 字，省 60.4% 字元
python3 pack.py test   # all tests passed
```

```python
from pack import pack, verify
packed, meta = pack("請你檢查是否上架，不要寫售價，數量300",
  rules={"A1": "檢查售價不要寫入內文"},
  tasks=[("CW-A1", ["A1"], 300), ("CW-A2", ["A1"], 200)],
  codeword="CW-DEMO-9Z2")
# send `packed` as the prompt; gzip the JSON body when >=512B
assert verify(reply, "CW-DEMO-9Z2")  # False -> re-ask in plain language / 答錯改白話
```

Or run it in the browser: [Colab demo](demo.ipynb). / 或直接開 Colab demo，不用安裝。

## Model comparison (measured 2026-12-23) / 主流模型壓縮前後對比（實測）

Only numbers actually measured here — no invented benchmarks. Models tested: Gemini `gemini-3.5-flash-lite` and Cloudflare Workers AI `@cf/meta/llama-3.3-70b-instruct-fp8-fast` (free tiers).
只列本專案真的量到的數字，不編造。受測模型：Gemini `gemini-3.5-flash-lite`、Cloudflare Workers AI Llama 3.3 70B（免費額度）。

| Method / 做法 | Before / 壓縮前 | After / 壓縮後 | Saving / 省下 | Correct / 正確率 |
|---|---:|---:|---:|---|
| Selective compression / 選擇式壓縮 | 4104 tokens | 367 tokens | **-91.1%** | — |
| PACT three-column table / 三欄表格 | 351 tokens | 198 tokens | **-43.6%** | 6/6 |
| Code table (6 tasks) / 代碼表 | 474 tokens | 282 tokens | **-40.5%** | 12/12 |
| Classical-Chinese density / 文言高密度 | 119 tokens | 105.7 tokens | **-11.2%** | 6/6 |
| gzip packet / gzip 封包 | 10067 bytes | 518 bytes | **-95% bytes, 0% tokens** | prompt tokens 3041 = plain |
| pack.py demo / 範例 | 563 chars | 223 chars | **-60.4% chars** | codeword verify ok |

Guardrails / 護欄：single task + code table = +75.5% (do not use)；body <512B do not gzip；state expected line count. / 單任務用代碼表反貴 75.5% 禁用；小包不 gzip；寫明共 N 行勿省略。

Contact: ipaper@muse.ai

## TL;DR

**Two layers, measured separately.** Language-layer compression saves tokens (selective compression −91.1%, three-column table −43.6%, code table −40.5%, Classical-Chinese density −11.2%); transport-layer `Content-Encoding: gzip` saves packet bytes (−95% transfer, **zero token saving**). Stack them in that order — shrink content first, then gzip the packet — and one packet saves both. Every idea, including the failures (QR images, gzip+Base64 as text, decoder-key-first, sound), was verified with an embedded codeword before adoption.

<sub>中文小字：先用語言縮內容省 token，再用 gzip 壓封包省傳輸；失敗路線全數公開，避免重踩。護欄：單任務禁用代碼表（反貴 +75.5%）、body <512B 不 gzip、共 N 行勿省略。</sub>

![General Chat vs. Our Pattern — fewer packets, fewer tokens](comparison-chart.png)

### At a glance / 一眼看懂

| Layer / 層 | Method / 做法 | Measured saving / 實測省下 | Saves what / 省什麼 |
|---|---|---:|---|
| Language / 語言層 | Selective compression / 選擇式壓縮 | **−91.1%** | tokens |
| Language / 語言層 | Three-column table / 三欄表格 | **−43.6%** | tokens |
| Language / 語言層 | Code table / 代碼表 | **−40.5%** | tokens |
| Language / 語言層 | Classical-Chinese density / 文言高密度 | **−11.2%** | tokens |
| Transport / 傳輸層 | `Content-Encoding: gzip` | **−95%** bytes, **0%** tokens | packet only / 只省封包 |

<sub>Percentages act on different quantities and must not be added. Stacked packet figures later in this document marked “derived / 推算” are remaining ratios multiplied, not directly measured. / 百分比作用在不同量上，不可相加；後文標「推算 / derived」是剩餘比例相乘，未直接量測。</sub>

```mermaid
flowchart LR
 A["Long content<br/>長內容"] --> B["Layer 1: shrink meaning<br/>語言層縮內容<br/>saves TOKENS 省 token"]
 B --> C["Layer 2: gzip packet<br/>傳輸層壓封包<br/>saves BYTES 省封包, 0% tokens"]
 C --> D["Model reads smaller text<br/>模型讀縮小後文字"]
```


**Start here:** [Measurements](#measurements--實測數據) · [Failed routes](#failed-routes-published-so-others-skip-them--失敗路線公布避免別人重踩) · [Our protocol](#our-protocol-both-models-agreed-this-method-only--我們的協議) · [Reproduce it](#reproduce-it--怎麼重現驗證) · [How to Apply This Pattern](#how-to-apply-this-pattern--別人怎麼套用)

<sub>關鍵字 / Keywords: model-to-model communication, LLM agent communication, token saving, semantic density, Classical Chinese wenyan, code table, PACT, TOON, gzip Content-Encoding, codeword verification, QR code LLM, GibberLink, ggwave, base64, latent communication, 語言模型溝通, 省 token, 高語義密度, 文言文, 代碼表, 封包效率, prompt compression, LLM agent, token cost, context compression, multi-agent, </sub>

> 本文件只公開做法與量測數據，不含帳號、電話、憑證或私人資料。所有數字都是 2026-12-23 本機實測，模型為 Gemini `gemini-3.5-flash-lite` 與 Cloudflare Workers AI `@cf/meta/llama-3.3-70b-instruct-fp8-fast`，免費額度、未綁卡。
> Method and measurements only — no accounts, phone numbers, credentials, or private data. All numbers measured locally on 2026-12-23 with Gemini `gemini-3.5-flash-lite` and Cloudflare Workers AI, free tiers, no payment method.




## How This Differs From Prior Work / 我們跟別人差在哪

別人已經發表過很多方向，我們不重複宣稱發明。差異在三件事：

Others have published many of these directions; we claim no invention. The difference is three things:

1. **每個想法都先實測再採用，失敗的也公布。** QR、聲波、數學函數、三維藏字、gzip+Base64、先送解壓金鑰——全部用內埋 codeword 驗證對方真的解開，解不開就寫解不開。多數公開專案只公布成功宣稱，我們公布失敗數據。
 **Every idea was measured before adoption, and failures are published.** QR, sound, math functions, 3D steganography, gzip+Base64, send-the-decoder-first — all verified with an embedded codeword. Most public projects publish success claims; we publish the failures.

2. **把「省封包」和「省 token」拆開量。** 很多人混為一談。實測證明 gzip 打包省傳輸 95% 但 token 一毛不省；文言高密度、代碼表、三欄表格才真省 token。兩層分開處理、疊加使用。
 **Packet savings and token savings measured separately.** gzip saves 95% of transfer bytes and zero tokens; high-semantic-density text, code tables, and three-column tables save actual tokens. Two layers, handled separately, stacked together.

3. **中文高語義密度是主軸，不是英文縮寫。** 文言文一字多義（老闆的想法：像寫詩、像文言文，一個字代表很多意思）實測省 11.2% token 且正確率不降；詩式押韻只省 3.6% 不採用。英文 caveman 類專案宣稱省 70–80%，獨立實測約三成；我們量的是中文包對中文包。
 **Chinese semantic density as the main axis, not English abbreviation.** Classical-Chinese compression (the owner's idea: like poetry, one character carrying many meanings) measured −11.2% tokens with no accuracy loss; rhymed verse only −3.6%, rejected. English "caveman" projects claim 70–80%; independent tests show ~30%. We measured Chinese pack vs. Chinese pack.

## Measurements / 實測數據

### Failed routes (published so others skip them) / 失敗路線（公布，避免別人重踩）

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

### Working routes / 成功路線

| 做法 / Method | 實測 / Measured | 護欄 / Guardrail |
|---|---|---|
| gzip 打包 API 封包 / `Content-Encoding: gzip` | 傳輸 10067→518 bytes（−95%），prompt token 3041＝明文完全相同 | 只省封包不省 token；≥512B 才壓，明文備援 |
| 文言高密度 / Classical-Chinese density | prompt 119→105.7 token（−11.2%），正確率 6/6 | codeword／數字／否定明寫，不用生僻典故 |
| 代碼表 / Code table | 同包 6 任務 474→282 token（−40.5%），12/12 | 單任務反貴 75.5% 禁用；寫明共 N 行勿省略 |
| PACT 三欄＋TOON 表格 / Three-column table | 351→198 token（−43.6%），6/6 | 均勻清單才用，深巢狀不用 |
| 語言層代碼表對照 / Code table control | 先給 key 再給代號，1/1 正確展開 | 金鑰只能是語言約定，不能是程式 |

### Versus prior work / 與別人做法對照

- **caveman wenyan（英文輸出文言化）**：宣稱省 70–80%，獨立實測約 33%。差異：我們量中文結構化包，文言只省 11.2%，所以疊代碼表與三欄表格補到四成級。
- **LLMLingua（小模型刪 token）**：長文件有效，短包不划算，要跑額外模型。差異：我們零額外模型，靠協議本身。
- **LatentMAS／Interlat（hidden states 直傳）**：輸出 token 少 70–84%、快約 4 倍，是真正的立體傳送。差異：需要模型內部權限，公開 API 不開放，現在用不到；開放第一時間實測。
- **Agora（協議協商）**：先協商協議文件，之後只傳編號與參數。差異：公開 API 對方不會替我們執行常式，我們做到協議文件這一層（代碼表＋格式＋驗證碼）。
- **TOON**：表頭一次省約四成，與我們實測一致；多輪工具呼叫有解析風險，所以只用在均勻清單輸入。
- **GibberLink／ggwave**：見上，場景不同。

## Saving packets AND tokens at once: two stacked layers / 省封包與省 token 同時達成

不是二選一，是同一包依序過兩層，兩個目標同時達成：

Not either/or — the same packet passes through two layers in order, achieving both goals at once:

1. **第一層先減模型要讀的內容，這層省 token。** 長資料先選擇式壓縮，只送首尾、錯誤、異常、相關段落（實測 120 行 log 4104→367 token，省 91.1%）；敘述改文言高密度（省 11.2%）；重複規則用代碼表（同包多任務省 40.5%）；均勻清單用 PACT 三欄＋TOON 表頭一次（省 43.6%）；一次整包平行問，減少往返。內容變少，原始 bytes 也跟著變小。
 **Layer 1 shrinks what the model must read — this saves tokens.** Selective compression first (measured 4104→367 tokens, −91.1% on a 120-line log), then Classical-Chinese density (−11.2%), code tables for repeated rules (−40.5%), three-column tables for uniform lists (−43.6%), one whole packet asked in parallel. Less content also means fewer raw bytes.

2. **第二層再減網路要傳的封包，這層省傳輸。** 把第一層已縮小的 JSON 整包用 `Content-Encoding: gzip` 送出（實測 10067→518 bytes，傳輸省 95%）。伺服器解壓後，模型讀到的仍是第一層縮小後的文字，所以 token 維持第一層省下的水準——gzip 不再多省 token，也不會把 token 加回來。
 **Layer 2 shrinks what the network must carry — this saves transfer.** The already-shrunk JSON is sent with `Content-Encoding: gzip` (measured 10067→518 bytes, −95% transfer). After server-side decompression the model reads the Layer-1 text, so token savings from Layer 1 stay — gzip adds no token saving and takes none away.

3. **順序不可顛倒，百分比不可相加。** 先 gzip 再談文言、代碼表沒有用：把 gzip+Base64 當文字送給模型，實測解碼 0/4，模型不執行解壓程式。兩層百分比作用在不同的量上（token 數 vs 傳輸 bytes），是先後疊加，不是相加成一個數字。護欄：小包 <512B 不 gzip、明文備援、codeword／數字／否定明寫、共 N 行勿省略、答錯改白話重問。
 **Order matters; percentages do not add.** gzip-first then density tricks fails: gzip+Base64 as text measured 0/4 decodable, models do not run decompressors. The two percentages act on different quantities (token count vs transfer bytes) and stack sequentially. Guardrails: no gzip under 512B, plain-text fallback, codewords/numbers/negations explicit, state the expected line count, plain-language retry on wrong answers.

一句話：**先用語言把內容變少（省 token），再用 gzip 把封包變小（省傳輸），同一包兩個都省。**
In one line: **shrink the content with language first (tokens), then shrink the packet with gzip (transfer) — one packet, both saved.**

## By situation: packet savings vs token savings / 狀況比較表

讀表規則：**實測**＝2026-12-23 本機量到；**推算**＝實測剩餘比例相乘（不是百分比相加），未直接量測。封包＝傳輸 bytes，token＝模型讀寫量，兩者不同。gzip 只在 body ≥512B 啟用，實測傳輸約 −95%，token 不變。
How to read: **Measured** = locally measured 2026-12-23; **Derived** = measured remaining ratios multiplied (percentages never add), not directly measured. Packets = transfer bytes; tokens = model read/write volume. gzip only for bodies ≥512B, measured ≈−95% transfer, zero token change.

| 狀況 / Situation | 用法 / Method | 省封包 / Packet | 省 token / Token | 同時？/ Both? |
|---|---|---|---|---|
| 短問句單任務 <512B / Short single task | 白話極簡，不用代碼表不 gzip / Plain, no code table, no gzip | 約 0% | 約 0% | 不需要 / Not needed（單任務代碼表反貴 +75.5% 實測） |
| 中文敘述包 / Chinese narrative pack | 文言高密度 / Classical-Chinese density | 字元 −20.0% 實測，bytes 未量 | **−11.2%** 實測 6/6 | 是 / Yes |
| 同包多任務重複規則 / Many tasks, repeated rules | 代碼表 / Code table | 字元 −43.2% 實測，bytes 未量 | **−40.5%** 實測 12/12 | 是 / Yes |
| 均勻清單對照 / Uniform record list | PACT 三欄＋TOON / Three-column table | 字元 −61.0% 實測，bytes 未量 | **−43.6%** 實測 6/6 | 是 / Yes |
| 長 log／工具輸出 / Long log, tool output | 選擇式壓縮 / Selective compression | bytes 未量，內容大幅變少 | **−91.1%** 實測，錯誤碼 2/2 | 是 / Yes |
| 大包 JSON ≥512B 只傳輸層 / Large JSON, transport only | `Content-Encoding: gzip` | **−95%** 實測 10067→518 bytes | **0%** 實測 3041 不變 | 只省封包 / Packet only |
| 模型中間結果輸出 / Intermediate model output | 文言輸出分級 / Wenyan output tier | 回傳變少，bytes 未量 | output **−56.8%** 實測 | 是（回程）/ Yes, return leg |
| 大包＋文言疊加 / Large pack + wenyan | 先縮內容再 gzip / Shrink, then gzip | 推算約 −96.0% | **−11.2%** | **是，兩層同時 / Yes, both layers** |
| 大包＋代碼表疊加 / Large pack + code table | 先縮內容再 gzip | 推算約 −97.2% | **−40.5%** | **是，兩層同時 / Yes, both layers** |
| 大清單＋三欄疊加 / Large list + table | 先縮內容再 gzip | 推算約 −98.1% | **−43.6%** | **是，兩層同時 / Yes, both layers** |
| 長 log＋選擇式＋gzip / Long log + selective + gzip | 先選重要行再 gzip 剩餘包 | 剩餘 bytes 再乘約 5%，未量不給假數字 | **−91.1%** | **是，兩層同時 / Yes, both layers** |
| QR／gzip+Base64 文字／先送金鑰 | 禁用 / Do not use | 看似省 | QR 更貴；解碼 0/4；金鑰 0/3、0/2 | 否 / No |

一句話：**省 token 靠語言層（選擇式 −91.1% ＞ 輸出文言 −56.8% ＞ 三欄 −43.6% ≈ 代碼表 −40.5% ＞ 文言包 −11.2%），省封包靠 gzip（−95%，token 0%）；大包先語言縮內容、再 gzip 壓封包，兩個同時省。**
In one line: **tokens are saved by the language layer (selective −91.1% > wenyan output −56.8% > table −43.6% ≈ code table −40.5% > wenyan pack −11.2%); packets by gzip (−95%, zero tokens). Large packs shrink content first, then gzip — both saved at once.**

## Our protocol (both models agreed, this method only) / 我們的協議

1. 一次整包、平行問，不一來一回。/ One whole packet, ask in parallel.
2. 高密度文言包：中文敘述文言極簡，codeword／數字／否定明寫。/ High-density Classical-Chinese pack; codewords, numbers, negations explicit.
3. 代碼表：常用規則編號定義一次，同包多任務只傳代號，寫明共 N 行勿省略；單任務不用。/ Code table for repeated rules; never for a single task.
4. PACT 三欄＋TOON 表格：均勻清單表頭只寫一次。/ Three-column table, header once.
5. gzip 封包：大包自動 `Content-Encoding: gzip`，明文備援。/ gzip packet for large bodies, plain fallback.
6. codeword 驗證：像掃條碼，答錯判定沒讀懂，改白話重問。/ Codeword verification like a barcode scan; wrong answer means plain-language retry.
7. 新模型加入：先問只限此法同不同意，同意才接入並回報。/ New models are asked first; agreement before joining.

2026-12-23 Gemini 與 Workers AI 個別回覆同意只限此法（驗證碼正確回報）。這不是模型有意志，是協議約定與驗證流程。
On 2026-12-23 both models replied agreeing to this method only, with correct codewords. This is protocol agreement plus verification, not model volition.

## Reproduce it / 怎麼重現驗證

1. Embed a codeword in every packet and require it back verbatim; a wrong codeword means the other model did not decode — retry in plain language, do not trust the conclusion.
2. Record `sent_bytes` and prompt/output tokens separately for every call; never add the two percentages.
3. Compare plain full text vs. the pattern on the *same* task, same numbers, same expected line count — that is how every figure here was produced.
4. Guardrails that the measurements forced: no code table for a single task (+75.5% measured), no gzip under 512B, no three-column table for deeply nested data, numbers/codewords/negations always explicit.

<sub>中文小字：每包埋驗證碼、封包與 token 分開量、同任務同數字對照，才算實測。</sub>

## Next measurements / 下一步實測清單

前綴快取（固定背景逐字不變量 cached token）、工具輸出選擇式壓縮（長 log 先選錯誤與異常）、協議編號（hash＋參數 vs 每包重送規則）、草稿式輸出、三元組包。每一項 codeword 通過才採用。
Prefix caching, selective tool-output compression, protocol-number referencing, draft-style output, triple packs — each adopted only after codeword verification.

## Thinking model / 思考模式

老闆提想法（QR 是面、文字是點；先送解壓金鑰；文言文一字多義；掃條碼驗證），助理實測每個想法、公布失敗、把有效的疊成協議，問其他模型原文彙報，衝突用數據定案。
The owner proposes (QR is a plane, text is points; send the decoder key first; Classical Chinese density; barcode verification), the assistant measures each idea, publishes failures, stacks what works into a protocol, reports other models verbatim, and settles conflicts with data.

## Detailed breakdown: ours vs prior work / 詳細拆解：自創 vs 參考網路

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

## How to Apply This Pattern / 別人怎麼套用

省封包與省 token 同時達成：封包層 gzip（傳輸 -95%、token 不省）＋ token 層文言/代碼表/三欄/選擇式壓縮（-11%～-91%）＋ codeword 驗證，答錯改白話。
Both packet and token savings at once: gzip packet layer (−95% bytes, 0% tokens) + token layer (wenyan/code table/three-column/selective, −11% to −91%) + codeword verification, plain-language retry on error.

### 步驟 / Steps
1. 分兩層量 sent_bytes 與 token / Measure bytes and tokens separately.
2. body ≥512B 加 `Content-Encoding: gzip`，小包明文，被拒明文重送 / gzip large bodies, plain fallback.
3. 一次整包平行問，不一來一回 / One packet, parallel asks.
4. 文言高密度，codeword/數字/否定明寫 / Wenyan density, explicit codewords/numbers/negations.
5. 代碼表同包多任務才用，寫明共N行勿省略，單任務禁用 / Code table only for multi-task packs.
6. 三欄表格均勻清單才用，深巢狀不用 / Three-column table only for uniform lists.
7. 長 log 選擇式壓縮，錯誤數字永不省略，原文留本地 / Selective compression for long outputs.
8. codeword 驗證，答錯改白話 / Verify codeword, retry plain on error.
9. 新模型先問只限此法同意，驗證通過才接入 / Ask new models first, verify before joining.
10. 輸出分級：給人白話，模型對模型文言 / Output grading by audience.

### 比較表 / When to use what
| 狀況 / Situation | 招 / Method | 實測 / Measured | 不用 / Avoid when |
|---|---|---|---|
| 大包傳輸 / Large body | gzip | 封包-95% token0% | <512B |
| 中文敘述 / Chinese pack | 文言 wenyan | token-11.2% | 長推理先白話 |
| 多任務重複規則 / Repeated rules | 代碼表 code table | token-40.5% | 單任務 |
| 均勻清單 / Uniform list | PACT+TOON | token-43.6% | 深巢狀 |
| 長log / Long log | 選擇式 selective | token-91.1% | 短包 |
| 模型輸出 / Model output | 文言分級 | output-56.8% | <50 token |
| 疊加 / Stacked | gzip+token層 | 封包-95%且token約-40% | 未量測不宣稱 |

### 範例 / Example
改後 / After:
```
表 A1=查售價勿寫內文 A2=查圖序icon首QR末 A3=查欄位勿空
tasks[3]{code,action,state,result,num}:
CW-A1,審A1A2A3,待查,?,300
CW-A2,審A1A2A3,待查,?,200
CW-A3,審A1A2A3,待查,?,100
共3行勿省略 code/num原樣 回CW-A1|結論|300格式
```
封包層 gzip 整包送出，回來驗 code/num/行數。
Send the whole packet gzipped; verify code/num/line count on return.

```python
import gzip, json
body = json.dumps(payload, ensure_ascii=False).encode
headers = {"Content-Type": "application/json"}
if len(body) >= 512:
 body, headers["Content-Encoding"] = gzip.compress(body), "gzip"
# record sent_bytes and usage tokens separately; plain retry on 400/415/501
```

檢查清單 / Checklist: 兩層分量、數字原樣、共N行、單任務不用代碼表、深巢狀不用表格、短包不壓、答錯改白話、新模型先問同意、禁用QR圖/gzip+Base64文字/先送金鑰/聲波長文。

## Visual comparison: general chat vs our pattern / 圖形比較表（英文大、中文小）

Chart file: [comparison-chart.png](comparison-chart.png) (same chart as at the top; shown once).

驗證前提：2026-12-23 本機實測，Gemini `gemini-3.5-flash-lite` 與 Cloudflare Workers AI `@cf/meta/llama-3.3-70b-instruct-fp8-fast`，每包內埋 codeword 驗證對方真的讀懂，免費額度、未綁卡。一般溝通＝白話全文、每筆重複鍵、明文傳輸，定為 100%。我們的模式剩多少：長 log 選擇式壓縮 token 剩 8.9%（4104→367，省 91.1%）；均勻清單三欄表格 token 剩 56.4%（351→198，省 43.6%）；同包多任務代碼表 token 剩 59.5%（474→282，省 40.5%）；中文敘述文言高密度 token 剩 88.8%（119→105.7，省 11.2%）；大包 gzip 封包剩 5.0%（10067→518 bytes，省 95%，token 不變）；三欄＋gzip 疊加封包剩約 1.9%（推算，省約 98.1%）同時 token 省 43.6%。先語言縮內容省 token，再 gzip 壓封包，同一包兩個同時省，百分比不可相加。

Verification premise: measured locally 2026-12-23 with Gemini `gemini-3.5-flash-lite` and Cloudflare Workers AI `@cf/meta/llama-3.3-70b-instruct-fp8-fast`, embedded codeword in every packet, free tiers, no payment method. General communication (plain full text, repeated keys, plain transfer) = 100%. Our pattern remaining: selective compression 8.9% of tokens, three-column table 56.4%, code table 59.5%, Classical-Chinese density 88.8%, gzip packet 5.0% of bytes (tokens unchanged), table+gzip stacked ≈1.9% of packet (derived) with −43.6% tokens at the same time.

Contact: ipaper@muse.ai
