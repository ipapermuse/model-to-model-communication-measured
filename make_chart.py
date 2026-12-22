from PIL import Image, ImageDraw, ImageFont
# Design spec by Gemini gemini-3.5-flash-lite 2026-12-23 (CW-CHART-6M2):
# horizontal grouped bars, heavy grey general 100% vs gradient teal-blue ours,
# 100% dashed baseline, big bold data labels, strong contrast.
W,H=2000,1560
img=Image.new("RGB",(W,H),(250,251,252)); d=ImageDraw.Draw(img)
FB="/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
FR="/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
import os
if not os.path.exists(FB): FB="/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"
def fb(s): return ImageFont.truetype(FB,s)
def fr(s): return ImageFont.truetype(FR,s)
INK=(18,24,32); GREY=(127,140,141); TRACK=(226,230,233); TEAL=(0,206,201); BLUE=(9,132,227); ORANGE=(230,90,0)
d.text((70,45),"General Chat vs. Our Pattern",font=fb(68),fill=INK)
d.text((70,130),"Fewer packets, fewer tokens — before = 100%, how much remains?",font=fb(38),fill=ORANGE)
d.text((70,188),"Measured 2026-12-23 · Gemini + Workers AI · codeword-verified",font=fr(29),fill=(95,105,115))
d.text((70,222),"一般溝通 vs 我們的模式 · 省封包、省 token",font=fr(22),fill=(140,150,160))
# legend
d.rounded_rectangle([70,262,150,294],8,fill=GREY); d.text((165,262),"General = 100% 一般",font=fb(30),fill=INK)
d.rounded_rectangle([520,262,600,294],8,fill=TEAL); d.text((615,262),"Our pattern = remaining 剩多少",font=fb(30),fill=INK)
d.text((1080,262),"Big badge = saved 省多少",font=fb(30),fill=ORANGE)
X0,X1=70,1430  # bar track, 100% width
def grad_bar(x,y,w,h):
    for i in range(max(1,w)):
        t=i/max(1,w); c=tuple(int(TEAL[k]+(BLUE[k]-TEAL[k])*t) for k in range(3))
        d.line([(x+i,y),(x+i,y+h)],fill=c)
rows=[
 ("TOKEN","Selective compression (long logs)",8.9,91.1,"長 log 選擇式壓縮 · 4,104 → 367 tokens"),
 ("TOKEN","Three-column table (uniform lists)",56.4,43.6,"均勻清單三欄表格 · 351 → 198 tokens"),
 ("TOKEN","Code table (multi-task packet)",59.5,40.5,"同包多任務代碼表 · 474 → 282 tokens"),
 ("TOKEN","Classical-Chinese density (prose)",88.8,11.2,"中文敘述文言高密度 · 119 → 105.7 tokens avg"),
 ("PACKET","gzip packet (large JSON)",5.0,95.0,"大包 gzip 打包 · 10,067 → 518 bytes · tokens unchanged"),
 ("PACKET","Table + gzip stacked (derived)",1.9,98.1,"疊加推算 · packet derived · tokens -43.6% at the same time"),
]
y=310
for tag,label,remain,save,note in rows:
    d.rounded_rectangle([70,y,190,y+42],10,fill=INK)
    tw=d.textlength(tag,font=fb(26)); d.text((130-tw/2,y+5),tag,font=fb(26),fill=(255,255,255))
    d.text((210,y-2),label,font=fb(38),fill=INK)
    d.text((210,y+46),note,font=fr(27),fill=(95,105,115))
    by=y+92
    d.rounded_rectangle([X0,by,X1,by+52],14,fill=TRACK)
    d.rounded_rectangle([X0,by,X1,by+52],14,outline=GREY,width=2)
    w=max(26,int((X1-X0)*remain/100))
    # gradient clipped approx with rounded left
    grad_bar(X0+4,by+4,w-4,44)
    d.rounded_rectangle([X0,by,X0+28,by+52],14,fill=TEAL)
    d.text((X1-150,by+8),"100%",font=fb(30),fill=GREY)
    if remain>18:
        d.text((X0+16,by+6),f"{remain}% left",font=fb(32),fill=(255,255,255))
    else:
        d.text((X0+w+18,by+6),f"{remain}% left",font=fb(34),fill=BLUE)
    # big save badge
    d.rounded_rectangle([1480,by-18,1930,by+72],16,fill=(255,243,230),outline=ORANGE,width=3)
    s=f"Save {save}%"; sw=d.textlength(s,font=fb(52))
    d.text((1705-sw/2,by-8),s,font=fb(52),fill=ORANGE)
    y+=178
# scale
for p in (0,25,50,75,100):
    x=X0+(X1-X0)*p/100
    for yy in range(300,y-60,18): d.line([(x,yy),(x,yy+9)],fill=(190,198,205),width=2)
    t=f"{p}%"; d.text((x-d.textlength(t,font=fr(24))/2,y-48),t,font=fr(24),fill=(120,130,140))
d.text((70,y+8),"Shrink content with language first (tokens), then gzip the packet — both saved in one packet.",font=fb(32),fill=INK)
d.text((70,y+60),"Measured: Gemini gemini-3.5-flash-lite + Workers AI llama-3.3-70b, free tiers, no payment method · iPaper® Taichung, Taiwan · ipapershop.com.tw",font=fr(27),fill=(95,105,115))
d.text((70,y+102),"先用語言縮內容省 token，再用 gzip 壓封包，同一包兩個同時省，百分比不可相加。· iPaper® 台灣台中",font=fr(22),fill=(140,150,160))
img.save("/home/hatch/workspace/github-publish-20261223/model-communication/comparison-chart.png")
print("saved",img.size)
