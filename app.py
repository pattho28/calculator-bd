#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
💰 স্মার্ট আর্থিক ক্যালকুলেটর — Bangladesh Govt Employees
৯ম বেতন স্কেল ২০২৬/২৭/২৮ | অটো-ইনক্রিমেন্ট | পারিবারিক পেনশন | AI
"""
import os, io, json, re
from datetime import datetime, date
from pathlib import Path
import streamlit as st

# ════════════════════════════════════════════════════════════════
#  DATA
# ════════════════════════════════════════════════════════════════
PAY_SCALE = {  # গ্রেড: (৮ম বর্তমান, ৯ম প্রস্তাবিত পূর্ণ)
    1:(78000,160000), 2:(66000,132000), 3:(55500,113000), 4:(50000,100000),
    5:(43000,86000), 6:(35500,71000), 7:(29000,58000), 8:(23000,47200),
    9:(22000,45100), 10:(16000,32000), 11:(12500,25000), 12:(11000,24300),
    13:(10200,24000), 14:(9700,23500), 15:(9300,22800), 16:(9000,21900),
    17:(8800,21100), 18:(8500,21000), 19:(8250,20500), 20:(8250,20000),
}

SONALI_DPS = {
    "সোনালী মিলিয়নেয়ার (১০% চক্রবৃদ্ধি)": (10.0, True, [3,4,5,6,7,8,9,10,12,15,20]),
    "আনন্যা সোনালী ৩ বছর (৯.২৫%)": (9.25, True, [3]),
    "আনন্যা সোনালী ৫ বছর (৯.৫০%)": (9.50, True, [5]),
    "রিটায়ারমেন্ট সেভিংস (১০% সাধারণ)": (10.0, False, [5,10,15,20]),
    "স্ট্যান্ডার্ড সোনালী (৬.৫%)": (6.5, True, [2,3,5,10,15]),
    "কাস্টম রেট": (10.0, True, list(range(1,21))),
}
SONALI_FDR = {"৩ মাস":9.0,"৬ মাস":9.5,"১ বছর":10.0,"২ বছর":10.25,"৩ বছর":10.5}

# ════════════════════════════════════════════════════════════════
#  সংখ্যা → বাংলা কথায়
# ════════════════════════════════════════════════════════════════
_BN = ["শূন্য","এক","দুই","তিন","চার","পাঁচ","ছয়","সাত","আট","নয়","দশ",
"এগারো","বারো","তেরো","চৌদ্দ","পনেরো","ষোলো","সতেরো","আঠারো","ঊনিশ","বিশ",
"একুশ","বাইশ","তেইশ","চব্বিশ","পঁচিশ","ছাব্বিশ","সাতাশ","আটাশ","ঊনত্রিশ","ত্রিশ",
"একত্রিশ","বত্রিশ","তেত্রিশ","চৌত্রিশ","পঁয়ত্রিশ","ছত্রিশ","সাঁইত্রিশ","আটত্রিশ","ঊনচল্লিশ","চল্লিশ",
"একচল্লিশ","বিয়াল্লিশ","তেতাল্লিশ","চুয়াল্লিশ","পঁয়তাল্লিশ","ছেচল্লিশ","সাতচল্লিশ","আটচল্লিশ","ঊনপঞ্চাশ","পঞ্চাশ",
"একান্ন","বাহান্ন","তিপ্পান্ন","চুয়ান্ন","পঞ্চান্ন","ছাপ্পান্ন","সাতান্ন","আটান্ন","ঊনষাট","ষাট",
"একষট্টি","বাষট্টি","তেষট্টি","চৌষট্টি","পঁয়ষট্টি","ছেষট্টি","সাতষট্টি","আটষট্টি","ঊনসত্তর","সত্তর",
"একাত্তর","বাহাত্তর","তিয়াত্তর","চুয়াত্তর","পঁচাত্তর","ছিয়াত্তর","সাতাত্তর","আটাত্তর","ঊনআশি","আশি",
"একাশি","বিরাশি","তিরাশি","চুরাশি","পঁচাশি","ছিয়াশি","সাতাশি","আটাশি","ঊননব্বই","নব্বই",
"একানব্বই","বিরানব্বই","তিরানব্বই","চুরানব্বই","পঁচানব্বই","ছিয়ানব্বই","সাতানব্বই","আটানব্বই","নিরানব্বই"]

def words(n):
    """সংখ্যা → বাংলা কথায় (টাকা)"""
    n = int(round(n))
    if n == 0: return "শূন্য টাকা"
    if n < 0: return "ঋণাত্মক " + words(-n)
    out = []
    crore = n//10000000; n%=10000000
    lakh = n//100000; n%=100000
    thou = n//1000; n%=1000
    hund = n//100; n%=100
    if crore: out.append((_BN[crore] if crore<100 else str(crore)) + " কোটি")
    if lakh:  out.append(_BN[lakh] + " লক্ষ")
    if thou:  out.append(_BN[thou] + " হাজার")
    if hund:  out.append(_BN[hund] + " শত")
    if n:     out.append(_BN[n])
    return " ".join(out) + " টাকা"

def tk(n): return f"৳{n:,.2f}"
def tkw(n):
    """টাকা + কথায় একসাথে HTML"""
    return f"{tk(n)} <span style='color:#7a8a9a;font-size:.78rem'>({words(n)} মাত্র)</span>"

# ════════════════════════════════════════════════════════════════
#  বেসিক নির্ধারণ — reusable widget
# ════════════════════════════════════════════════════════════════
def calc_increment(start_basic, years, inc_pct=5):
    """প্রতি বছর ৫% ইনক্রিমেন্ট (চক্রবৃদ্ধি, নিকটতম টাকায়)"""
    b = float(start_basic)
    for _ in range(int(years)):
        b = round(b * (1 + inc_pct/100))
    return b

def scale_basic(grade, scale_key):
    """গ্রেড + স্কেল → শুরুর বেসিক"""
    cur, prop = PAY_SCALE[grade]
    if scale_key == "৮ম (বর্তমান)":      return cur
    if scale_key == "৯ম ২০২৬ (৫০% বৃদ্ধি)": return round(cur * 1.5)
    if scale_key == "৯ম ২০২৭ (পূর্ণ ১০০%)": return prop
    return cur

def basic_input(key, default=16000):
    """ম্যানুয়াল বেসিক অথবা গ্রেড+বছর অটো-ইনক্রিমেন্ট। কার্যকর বেসিক return করে।"""
    mode = st.radio("বেসিক কীভাবে দেবেন?",
        ["সরাসরি বেসিক লিখুন","গ্রেড + বছর (অটো ইনক্রিমেন্ট)"],
        key=f"{key}_mode", horizontal=True)

    if mode == "সরাসরি বেসিক লিখুন":
        basic = st.number_input("মূল বেতন (Basic) ৳", value=default,
            step=100, min_value=0, key=f"{key}_manual")
        return float(basic), "ম্যানুয়াল", None
    else:
        c1, c2, c3 = st.columns(3)
        with c1:
            grade = st.selectbox("প্রবেশ গ্রেড", list(range(1,21)),
                index=9, key=f"{key}_grade")
        with c2:
            yrs = st.number_input("চাকরির বছর", value=5, min_value=0,
                max_value=35, key=f"{key}_yrs")
        with c3:
            scale = st.selectbox("স্কেল",
                ["৮ম (বর্তমান)","৯ম ২০২৬ (৫০% বৃদ্ধি)","৯ম ২০২৭ (পূর্ণ ১০০%)"],
                key=f"{key}_scale")
        inc_pct = st.number_input("বার্ষিক ইনক্রিমেন্ট (%)", value=5.0,
            step=0.5, min_value=0.0, key=f"{key}_incpct")
        start = scale_basic(grade, scale)
        basic = calc_increment(start, yrs, inc_pct)
        st.info(f"📌 গ্রেড {grade} শুরুর বেসিক ৳{start:,} + {yrs} বছর × {inc_pct}% ইনক্রিমেন্ট = **৳{basic:,.0f}**")
        return float(basic), f"গ্রেড {grade}, {yrs} বছর, {scale}", grade

def house_rent_pct(location):
    return 45 if "সিটি" in location else 40

def house_rent(basic, location):
    """বাসা ভাড়া: সিটি কর্পোরেশন ৪৫%, গ্রাম/অন্যান্য ৪০%"""
    pct = house_rent_pct(location)
    return basic * pct/100, pct

# ── আয়কর (বাংলাদেশ ২০২৪-২৫ স্ল্যাব) ──
def income_tax(annual_income, category="সাধারণ", investment=0, city="ঢাকা/চট্টগ্রাম সিটি"):
    exempt = {"সাধারণ":350000, "নারী/প্রবীণ (৬৫+)":400000,
              "প্রতিবন্ধী":475000, "মুক্তিযোদ্ধা":500000}.get(category,350000)
    slabs = [(exempt,0),(100000,5),(400000,10),(500000,15),(500000,20)]
    remaining = annual_income; tax = 0; breakdown=[]
    for width,rate in slabs:
        if remaining<=0: break
        amt = min(remaining,width)
        t = amt*rate/100
        if rate>0 and amt>0: breakdown.append((amt,rate,t))
        tax += t; remaining -= amt
    if remaining>0:
        t=remaining*25/100; tax+=t; breakdown.append((remaining,25,t))
    gross_tax = tax
    allow_inv = min(investment, annual_income*0.25, 10000000)
    rebate = allow_inv*0.15
    net_tax = max(0, gross_tax - rebate)
    min_tax = {"ঢাকা/চট্টগ্রাম সিটি":5000,"অন্য সিটি":4000,"জেলা/উপজেলা":3000}.get(city,5000)
    if annual_income>exempt and net_tax<min_tax and net_tax>0: net_tax=min_tax
    return {"gross_tax":gross_tax,"rebate":rebate,"net_tax":net_tax,
            "exempt":exempt,"breakdown":breakdown,"min_tax":min_tax,"allow_inv":allow_inv}

def gpf_maturity(monthly, years, rate=13.0):
    mr = rate/12/100; n=int(years*12)
    fv = monthly*((1+mr)**n-1)/mr if mr>0 else monthly*n
    deposit = monthly*n
    return {"fv":fv,"deposit":deposit,"interest":fv-deposit}

def nearest_step(tentative, new_min, inc_pct=5.0):
    """নতুন স্কেলে tentative বেসিকের নিকটতম উচ্চতর ধাপ।
    অফিসিয়াল ধাপ তালিকা প্রকাশ না হওয়ায় ৫% ইনক্রিমেন্টে আনুমানিক।"""
    step = float(new_min)
    if step >= tentative: return int(round(step))
    if inc_pct <= 0: return int(round(tentative))   # নিরাপত্তা: ০% হলে হ্যাং নয়
    _guard=0
    while step < tentative and _guard < 500:
        nxt = round(step * (1 + inc_pct/100) / 10) * 10
        if nxt <= step: nxt = step + 10              # অগ্রগতি নিশ্চিত
        step = nxt; _guard += 1
    return int(step)

def pay_fixation(old_basic, grade, inc_pct=5.0, fixed_step=None):
    """সরকারি অফিসিয়াল বেতন ফিক্সেশন পদ্ধতি (যোগফল ভিত্তিক)।
    ধাপ: পার্থক্য = বর্তমান বেসিক − পুরাতন মিন; মোট = নতুন মিন + পার্থক্য;
    নিকটতম উচ্চ ধাপ; বর্ধিত = ধাপ − বর্তমান; ২০২৬ = বর্তমান + ৫০%বর্ধিত + ইনক্রিমেন্ট।"""
    old_min, new_min = PAY_SCALE[grade]
    diff = old_basic - old_min                       # অর্জিত ইনক্রিমেন্ট অংশ
    tentative = new_min + diff                       # মোট (ধাপে পড়েনি)
    step = fixed_step if fixed_step else nearest_step(tentative, new_min, inc_pct)
    increase = step - old_basic                      # বর্ধিত মূল বেতন
    annual = round(step * inc_pct/100)               # বার্ষিক ইনক্রিমেন্ট
    july_2026 = old_basic + increase*0.5             # জুলাই '২৬ প্রাপ্য (ইনক্রিমেন্ট ছাড়া)
    basic_2026 = round(july_2026 + annual)           # জুলাই '২৬ ধার্যকৃত
    basic_2027 = step                                # পূর্ণ ১০০% = রূপান্তরিত ধাপ (পরিষ্কার)
    return {
        "old_min": old_min, "new_min": new_min, "diff": diff,
        "tentative": tentative, "step": step, "increase": increase,
        "annual": annual, "july_2026": july_2026,
        "basic_2026": basic_2026, "basic_2027": basic_2027,
    }

# ════════════════════════════════════════════════════════════════
#  API + LLM
# ════════════════════════════════════════════════════════════════
def _gkeys():
    ks=[]
    for k in ["GEMINI_API_KEY","GEMINI_API_KEY_1","GEMINI_API_KEY_2","GEMINI_API_KEY_3"]:
        v=os.environ.get(k,"").strip()
        if v and v not in ks: ks.append(v)
    for v in st.session_state.get("gk",[]):
        if v and v not in ks: ks.append(v)
    return ks

def _rkeys():
    ks=[]
    for k in ["GROQ_API_KEY","GROQ_API_KEY_2"]:
        v=os.environ.get(k,"").strip()
        if v and v not in ks: ks.append(v)
    for v in st.session_state.get("rk",[]):
        if v and v not in ks: ks.append(v)
    return ks

def llm(prompt, system=None, images=None, model=None):
    for key in _gkeys():
        try:
            import google.genai as genai
            client=genai.Client(api_key=key)
            cfg={}
            if system: cfg["system_instruction"]=system
            if images:
                parts=[]
                for b in images:
                    try: parts.append(genai.types.Part(inline_data=genai.types.Blob(data=b,mime_type="image/jpeg")))
                    except: parts.append(genai.types.Part.from_bytes(data=b,mime_type="image/jpeg"))
                try: parts.append(genai.types.Part(text=prompt))
                except: parts.append(genai.types.Part.from_text(prompt))
                contents=[genai.types.Content(parts=parts,role="user")]
            else: contents=prompt
            r=client.models.generate_content(
                model=model or os.environ.get("GEMINI_MODEL","gemini-2.5-flash"),
                contents=contents,
                config=genai.types.GenerateContentConfig(**cfg) if cfg else None)
            return r.text
        except Exception as e:
            if any(x in str(e) for x in ["429","quota","RESOURCE_EXHAUSTED","API_KEY_INVALID"]): continue
            return f"❌ {str(e)[:200]}"
    if not images:
        for key in _rkeys():
            try:
                from groq import Groq
                msgs=[]
                if system: msgs.append({"role":"system","content":system})
                msgs.append({"role":"user","content":prompt})
                r=Groq(api_key=key).chat.completions.create(model="llama-3.3-70b-versatile",messages=msgs)
                return r.choices[0].message.content
            except Exception as e:
                if "rate_limit" in str(e).lower(): continue
    return "❌ API key নেই বা সীমা শেষ। Sidebar থেকে key দিন।"

def process_file(f):
    name,ext=f.name,Path(f.name).suffix.lower()
    raw=f.read(); text,imgs="",[]
    if ext in [".png",".jpg",".jpeg",".webp"]:
        try:
            from PIL import Image
            img=Image.open(io.BytesIO(raw))
            if max(img.size)>2000: img.thumbnail((2000,2000))
            buf=io.BytesIO(); img.convert("RGB").save(buf,format="JPEG",quality=90)
            imgs=[buf.getvalue()]
        except: imgs=[raw]
        text=llm("এই স্টেটমেন্ট/ডকুমেন্ট থেকে সব তথ্য হুবহু extract করো। হিসাব, তারিখ, নাম, ব্যালেন্স সব।",images=imgs)
    elif ext==".pdf":
        try:
            import fitz
            doc=fitz.open(stream=raw,filetype="pdf"); pages=[]
            for i,page in enumerate(doc):
                pages.append(f"--- পৃষ্ঠা {i+1} ---\n{page.get_text()}")
                if i<5: imgs.append(page.get_pixmap(matrix=fitz.Matrix(1.5,1.5)).tobytes("jpeg"))
            text="\n".join(pages)
        except: text=raw.decode("utf-8","replace")
    elif ext==".txt": text=raw.decode("utf-8","replace")
    return {"name":name,"text":text,"imgs":imgs}

def _ctx():
    if not st.session_state.get("files"): return ""
    p=[f"আপলোড করা ফাইল ({len(st.session_state.files)}টি):\n"]
    for n,d in st.session_state.files.items():
        p.append(f"\n--- {n} ---\n{d.get('text','')[:3000]}\n")
    if st.session_state.get("chat"):
        pr="\nআগের কথা:\n"
        for m in st.session_state.chat[-4:]:
            pr+=f"{'প্রশ্ন' if m['role']=='user' else 'উত্তর'}: {m['content'][:200]}\n"
        p.append(pr)
    return "\n".join(p)

# ════════════════════════════════════════════════════════════════
#  STATE + PAGE
# ════════════════════════════════════════════════════════════════
for k,v in {"gk":[],"rk":[],"files":{},"chat":[],"gchat":[],"updates":""}.items():
    if k not in st.session_state: st.session_state[k]=v

st.set_page_config(page_title="💰 স্মার্ট ক্যালকুলেটর",page_icon="💰",
    layout="wide",initial_sidebar_state="expanded")

st.markdown("""<style>
.stApp{background:#0a1628;color:#fff}
.main .block-container{padding:.8rem 1.2rem}
[data-testid="stSidebar"]{background:#1a2945;border-right:2px solid #2a3f5f}
.card{background:#1a2945;border:2px solid #2a3f5f;border-radius:12px;padding:1rem;margin:.5rem 0}
.card-title{color:#f0a500;font-weight:700;font-size:.95rem;margin-bottom:.5rem}
.result-box{background:#0a1628;border:2px solid #f0a500;border-radius:8px;padding:1rem;margin:.5rem 0}
.big-num{font-size:1.7rem;font-weight:700;color:#f0a500;font-family:monospace}
.words{color:#7a8a9a;font-size:.8rem;font-style:italic}
.row{display:flex;justify-content:space-between;padding:.4rem 0;border-bottom:1px solid #2a3f5f;font-size:.88rem;gap:1rem}
.label{color:#b0b0b0}
.val{font-family:monospace;font-weight:600;text-align:right}
.green{color:#4CAF50}.red{color:#f44336}.yellow{color:#f0a500}
.msg-user{background:#21324d;border-radius:10px 10px 0 10px;padding:.6rem .9rem;margin:.3rem 0;border-left:3px solid #388bfd;max-width:85%;margin-left:auto}
.msg-ai{background:#1a2945;border-radius:10px 10px 10px 0;padding:.6rem .9rem;margin:.3rem 0;border-left:3px solid #f0a500;max-width:90%}
.stButton>button{background:#1a2945;border:2px solid #2a3f5f;color:#fff;border-radius:8px;font-weight:600}
.stButton>button:hover{border-color:#f0a500;color:#f0a500}
.stTextArea textarea,.stTextInput input,.stNumberInput input,.stSelectbox>div>div{background:#0a1628!important;border:2px solid #2a3f5f!important;color:#fff!important;border-radius:8px!important}
[data-testid="stTabs"] button{color:#b0b0b0;font-weight:600}
[data-testid="stTabs"] button[aria-selected="true"]{color:#f0a500;border-bottom:2px solid #f0a500}
@media print{[data-testid="stSidebar"],[data-testid="stTabs"]>div:first-child{display:none}}
@media (max-width:768px){
 [data-testid="column"]{min-width:100%!important;flex:1 1 100%!important}
 .big-num{font-size:1.4rem}
 .main .block-container{padding:.5rem .6rem}
 [data-testid="stTabs"] button{font-size:.8rem;padding:.3rem .5rem}
 .card{padding:.6rem .7rem}
 .row{font-size:.82rem}
 table{font-size:.75rem!important}
}
</style>""",unsafe_allow_html=True)

# ════════════════════════════════════════════════════════════════
#  SIDEBAR
# ════════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("""<div style='text-align:center;padding:.5rem 0'>
    <div style='font-size:2rem'>💰</div>
    <div style='color:#f0a500;font-weight:700;font-size:1.05rem'>পাঠ্য'র বারান্দার হিসাব</div>
    <div style='color:#b0b0b0;font-size:.7rem'>৯ম বেতন স্কেল ২০২৬·২৭·২৮ · সোনালী · AI</div>
    </div>""",unsafe_allow_html=True)
    st.divider()

    gk=_gkeys(); rk=_rkeys()
    c1,c2=st.columns(2)
    with c1:
        if gk: st.success(f"Gemini ✅{len(gk)}")
        else: st.warning("Gemini —")
    with c2:
        if rk: st.success(f"Groq ✅{len(rk)}")
        else: st.warning("Groq —")

    with st.expander("🔑 API Key যোগ"):
        g=st.text_input("Gemini",type="password",key="g_in")
        if st.button("➕ Gemini",use_container_width=True):
            if g: st.session_state.gk.append(g); st.success("✅")
        r=st.text_input("Groq",type="password",key="r_in")
        if st.button("➕ Groq",use_container_width=True):
            if r: st.session_state.rk.append(r); st.success("✅")

    st.divider()
    # ── সর্বশেষ আপডেট ──
    st.markdown("**🔄 নিয়ম আপডেট**")
    st.caption("পে স্কেল, ইনক্রিমেন্ট, পারিবারিক পেনশন, বিশেষ ভাতা/ইনসেন্টিভ")
    if st.button("🌐 সর্বশেষ তথ্য আনো",use_container_width=True):
        if _gkeys():
            with st.spinner("সরকারি সর্বশেষ নিয়ম খোঁজা হচ্ছে..."):
                st.session_state.updates=llm("""বাংলাদেশ সরকারি চাকরিজীবীদের সর্বশেষ (২০২৬) নিয়ম বলো সংক্ষেপে:
১. ৯ম জাতীয় বেতন স্কেল — কার্যকরের সময়সূচি (২০২৬ ৫০%, ২০২৭ পূর্ণ, ২০২৮ ভাতা)
২. বার্ষিক ইনক্রিমেন্টের হার
৩. পারিবারিক পেনশনের সর্বশেষ নিয়ম (কে কতদিন পায়)
৪. বিশেষ ভাতা ও ইনসেন্টিভ (টিফিন, বৈশাখী, চিকিৎসা ইত্যাদি)
৫. বাসা ভাড়ার হার (সিটি কর্পোরেশন বনাম গ্রাম)
তালিকা আকারে বাংলায় দাও।""",
                system="তুমি বাংলাদেশের সরকারি বেতন-ভাতা বিশেষজ্ঞ। সর্বশেষ সঠিক তথ্য দাও।")
        else: st.warning("Gemini key দিন")
    if st.session_state.updates:
        with st.expander("📋 সর্বশেষ নিয়ম দেখুন",expanded=False):
            st.markdown(st.session_state.updates)
            st.download_button("⬇️ আপডেট সেইভ",
                data=st.session_state.updates.encode("utf-8"),
                file_name=f"rules_update_{datetime.now().strftime('%Y%m%d')}.txt")

    st.divider()
    if st.session_state.files:
        st.markdown(f"**📁 ফাইল ({len(st.session_state.files)})**")
        for fn in list(st.session_state.files.keys()):
            cc1,cc2=st.columns([5,1])
            with cc1: st.caption(f"📄 {fn[:20]}")
            with cc2:
                if st.button("✕",key=f"rm_{fn}"): del st.session_state.files[fn]; st.rerun()
    if st.button("🗑️ সব মুছুন",use_container_width=True):
        st.session_state.files={}; st.session_state.chat=[]; st.rerun()

    st.divider()
    # ── প্রোফাইল সেইভ ──
    st.markdown("**💾 আমার প্রোফাইল**")
    with st.expander("প্রোফাইল সেট/দেখুন"):
        if "profile" not in st.session_state: st.session_state.profile={}
        pr=st.session_state.profile
        pr_name=st.text_input("নাম",value=pr.get("name",""),key="pf_name")
        pr_grade=st.selectbox("গ্রেড",list(range(1,21)),
            index=(pr.get("grade",10)-1),key="pf_grade")
        pr_basic=st.number_input("বর্তমান বেসিক ৳",value=pr.get("basic",35040),step=500,key="pf_basic")
        pr_loc=st.selectbox("কর্মস্থল",["সিটি কর্পোরেশন","জেলা/উপজেলা"],
            index=(0 if pr.get("loc","সিটি কর্পোরেশন")=="সিটি কর্পোরেশন" else 1),key="pf_loc")
        if st.button("💾 সেইভ ও সব ট্যাবে বসাও",use_container_width=True,type="primary"):
            st.session_state.profile={"name":pr_name,"grade":pr_grade,
                "basic":pr_basic,"loc":pr_loc}
            # সব ট্যাবের বেসিক ফিল্ডে অটো বসাও
            for _k in ["sal_manual","pj_basic","pen_basic","fp_basic","n8_basic","t_basic","y_basic"]:
                st.session_state[_k]=pr_basic
            st.session_state["sal_mode"]="সরাসরি বেসিক লিখুন"
            # ম্যানুয়াল মোডে salary প্রজেকশন গ্রেড = sal_pgrade; নতুন স্কেল ট্যাব = n8_grade
            for _k in ["sal_pgrade","n8_grade"]:
                st.session_state[_k]=pr_grade
            st.rerun()
        if st.session_state.profile.get("name"):
            p=st.session_state.profile
            st.markdown(f"""<div class='card' style='padding:.5rem'>
            <small>👤 <b>{p['name']}</b><br>গ্রেড {p['grade']} · বেসিক ৳{p['basic']:,}<br>{p['loc']}</small>
            </div>""",unsafe_allow_html=True)
            prof_txt=f"নাম: {p['name']} | গ্রেড: {p['grade']} | বেসিক: {p['basic']} | কর্মস্থল: {p['loc']}"
            st.download_button("⬇️ প্রোফাইল",data=prof_txt.encode("utf-8"),
                file_name="profile.txt",use_container_width=True)

# ════════════════════════════════════════════════════════════════
#  HEADER
# ════════════════════════════════════════════════════════════════
st.markdown("""<div style='background:linear-gradient(135deg,#1a2945,#0a1628);
border:2px solid #f0a50033;border-radius:12px;padding:.8rem 1.4rem;margin-bottom:.6rem'>
<h2 style='color:#f0a500;margin:0;font-size:1.35rem'>💰 পাঠ্য'র বারান্দার হিসাব</h2>
<p style='color:#b0b0b0;margin:.1rem 0 0;font-size:.78rem'>
৯ম বেতন স্কেল ২০২৬·২৭·২৮ · অটো-ইনক্রিমেন্ট · পারিবারিক পেনশন · সোনালী ব্যাংক · AI বিশ্লেষণ</p>
</div>""",unsafe_allow_html=True)

t0,t1,t8,t9,t2,t3,t4,t7,t10,t5,t6=st.tabs([
    "🏠 হোম","💼 বর্তমান বেতন (৮ম)","🆕 নতুন পে স্কেল","💵 বার্ষিক আয় ও কর","🏦 লোন","💵 DPS/FDR","🎯 পেনশন",
    "👨‍👩‍👧 পারিবারিক পেনশন","🧮 আর্থিক টুলস","📄 স্টেটমেন্ট AI","💬 AI সহায়ক"])

# ════════════════════════════════════════════════════════════════
#  TAB 0 — হোম / গাইড
# ════════════════════════════════════════════════════════════════
with t0:
    _p = st.session_state.get("profile", {})
    if _p.get("name"):
        st.markdown(f"""<div style='background:linear-gradient(135deg,#1a3d1a,#0a1628);
        border:2px solid #4CAF50;border-radius:12px;padding:1rem 1.4rem;margin-bottom:1rem'>
        <h3 style='color:#4CAF50;margin:0'>স্বাগতম, {_p['name']}! 👋</h3>
        <p style='color:#b0b0b0;margin:.2rem 0 0;font-size:.85rem'>
        গ্রেড {_p['grade']} · বেসিক ৳{_p['basic']:,} · {_p['loc']}</p></div>""", unsafe_allow_html=True)
    else:
        st.markdown("""<div style='background:linear-gradient(135deg,#1a2945,#0a1628);
        border:2px solid #f0a500;border-radius:12px;padding:1rem 1.4rem;margin-bottom:1rem'>
        <h3 style='color:#f0a500;margin:0'>স্বাগতম! 👋</h3>
        <p style='color:#b0b0b0;margin:.2rem 0 0;font-size:.85rem'>
        বাঁ পাশের sidebar-এ <b>💾 আমার প্রোফাইল</b> থেকে একবার তথ্য দিলে সব ট্যাবে অটো বসবে।</p></div>""", unsafe_allow_html=True)

    st.markdown("### 📖 কোথায় কী আছে — সম্পূর্ণ গাইড")

    guide = [
        ("💼 বর্তমান বেতন (৮ম)", "এখনকার বেতন হিসাব + ফিক্সেশন হাতে-কলমে + ২০২৬/২৭/২৮ প্রজেকশন একসাথে"),
        ("🆕 নতুন পে স্কেল", "৯ম স্কেলের পূর্ণ হিসাব (২০২৮ থেকে কার্যকর) — গ্রেড+নতুন বেসিক বসান"),
        ("💵 বার্ষিক আয় ও কর", "ভেতরে ৩টি: 📅 বার্ষিক আয়+উৎসব ভাতা · 📑 আয়কর · 💰 GPF/CPF"),
        ("🏦 লোন", "সোনালী লোন EMI, কিস্তি সূচী, বকেয়া"),
        ("💵 DPS/FDR", "সব DPS স্কিম + FDR নবায়ন হিসাব"),
        ("🎯 পেনশন", "অবসর/মৃত্যু পেনশন — ৫-২৫ বছর, ২৩০ ফ্যাক্টর"),
        ("👨‍👩‍👧 পারিবারিক পেনশন", "মৃত্যুকাল সিলেক্ট + স্ত্রী/সন্তান ইনক্রিমেন্ট projection"),
        ("🧮 আর্থিক টুলস", "ড্রপডাউনে ৮টি: অবসর প্ল্যানার · ছুটি নগদায়ন · লোন প্রি-পেমেন্ট · একাধিক লোন · EMI vs সঞ্চয় · সঞ্চয় লক্ষ্য · বাজেট · ১০ বছর প্রজেকশন"),
        ("📄 স্টেটমেন্ট AI", "ব্যাংক স্টেটমেন্ট আপলোড → AI পড়ে প্রশ্নের উত্তর"),
        ("💬 AI সহায়ক", "যেকোনো আর্থিক প্রশ্ন AI কে জিজ্ঞেস করুন"),
    ]
    gc1, gc2 = st.columns(2)
    for i, (title, desc) in enumerate(guide):
        with (gc1 if i % 2 == 0 else gc2):
            st.markdown(f"""<div class='card' style='padding:.7rem .9rem'>
            <div style='color:#f0a500;font-weight:700;font-size:.9rem'>{title}</div>
            <div style='color:#b0b0b0;font-size:.8rem;margin-top:.2rem'>{desc}</div></div>""", unsafe_allow_html=True)

    st.divider()
    st.markdown("### ⚡ দ্রুত শুরু")
    st.markdown("""<div class='card'>
    <div style='line-height:2;font-size:.9rem'>
    <b>১.</b> বাঁ পাশের sidebar-এ <b>API Key</b> দিন (AI ফিচারের জন্য — Gemini ফ্রি)<br>
    <b>২.</b> sidebar-এ <b>💾 আমার প্রোফাইল</b> সেট করুন — গ্রেড ও বেসিক<br>
    <b>৩.</b> উপরের ট্যাবে ক্লিক করে যেকোনো হিসাব করুন<br>
    <b>৪.</b> প্রতিটি হিসাব <b>সংখ্যা + কথায়</b> দেখাবে, সেইভ/প্রিন্ট করা যাবে
    </div></div>""", unsafe_allow_html=True)

    st.markdown("""<div style='background:#3d2a1a;border-left:4px solid #f0a500;padding:.6rem 1rem;border-radius:6px;margin-top:1rem;font-size:.82rem'>
    ℹ️ <b>পাঠ্য'র বারান্দার হিসাব</b> — বাংলাদেশ সরকারি/রাষ্ট্রায়ত্ত ব্যাংক কর্মচারীদের জন্য।
    ৯ম বেতন স্কেল ২০২৬·২৭·২৮ অনুযায়ী। হিসাব আনুমানিক — অফিসিয়াল গেজেট/HR থেকে নিশ্চিত করুন।</div>""", unsafe_allow_html=True)


# ════════════════════════════════════════════════════════════════
#  TAB 1 — SALARY
# ════════════════════════════════════════════════════════════════
with t1:
    st.markdown("### 💼 বেতন হিসাব")
    c1,c2=st.columns(2)
    with c1:
        st.markdown("#### বেসিক নির্ধারণ")
        basic,basic_src,_bi_grade=basic_input("sal",20460)
        if _bi_grade is not None:
            # গ্রেড-মোডে: প্রজেকশন একই গ্রেডেই হবে — অটো সিঙ্ক, আলাদা বক্স লাগে না
            sal_grade=_bi_grade
            st.success(f"✅ প্রজেকশন গ্রেড **{sal_grade}** (বেসিক নির্ধারণ থেকে অটো) — ৮ম মিন ৳{PAY_SCALE[sal_grade][0]:,} → ৯ম মিন ৳{PAY_SCALE[sal_grade][1]:,}")
        else:
            sal_grade=st.selectbox("আপনার গ্রেড (নতুন স্কেল প্রজেকশনের জন্য)",
                list(range(1,21)),index=9,key="sal_pgrade")

        st.markdown("#### ভাতা")
        location=st.selectbox("কর্মস্থল",["সিটি কর্পোরেশন (শহর) — ৪৫%","জেলা/উপজেলা (গ্রাম) — ৪০%"],key="sal_loc")
        hr_tk,hr_pct=house_rent(basic,location)
        medical=st.number_input("চিকিৎসা ভাতা ৳",value=1500,step=100,key="sal_med")
        special=st.number_input("বিশেষ সুবিধা (%)",value=10,key="sal_sp")
        tiffin=st.number_input("টিফিন ভাতা ৳",value=1000,step=100,key="sal_tif")
        other=st.number_input("অন্যান্য ভাতা ৳",value=0,step=100,key="sal_oth")

        st.markdown("#### কর্তন")
        pf_pct=st.number_input("PF (%)",value=10,key="sal_pf")
        loan1=st.number_input("ব্যক্তিগত লোন কিস্তি ৳",value=0,step=100,key="sal_l1")
        comp=st.number_input("কম্পিউটার লোন ৳",value=0,step=100,key="sal_comp")
        house_loan=st.number_input("হাউজ বিল্ডিং লোন ৳",value=0,step=100,key="sal_hl")
        motor=st.number_input("মোটরসাইকেল লোন ৳",value=0,step=100,key="sal_mc")
        loan2=st.number_input("অন্যান্য লোন ৳",value=0,step=100,key="sal_l2")
        benev=st.number_input("বেনেভোলেন্ট ফান্ড ৳",value=300,step=50,key="sal_bn")
        tax=st.number_input("আয়কর ৳",value=0,step=100,key="sal_tax")

    with c2:
        st.markdown("#### ফলাফল")
        sp_tk=basic*special/100
        pf_tk=basic*pf_pct/100
        gross=basic+hr_tk+sp_tk+medical+tiffin+other
        ded=pf_tk+loan1+comp+house_loan+motor+loan2+benev+tax
        net=gross-ded

        st.markdown(f"""<div class='result-box' style='text-align:center'>
        <div class='label'>হাতে পাবেন (Net Pay)</div>
        <div class='big-num'>{tk(net)}</div>
        <div class='words'>{words(net)} মাত্র</div></div>""",unsafe_allow_html=True)

        st.markdown(f"""<div class='card'><div class='card-title'>আয়</div>
        <div class='row'><span class='label'>মূল বেতন</span><span class='val'>{tk(basic)}</span></div>
        <div class='row'><span class='label'>বাসা ভাড়া ({hr_pct}%)</span><span class='val'>{tk(hr_tk)}</span></div>
        <div class='row'><span class='label'>বিশেষ সুবিধা ({special}%)</span><span class='val'>{tk(sp_tk)}</span></div>
        <div class='row'><span class='label'>চিকিৎসা</span><span class='val'>{tk(medical)}</span></div>
        <div class='row'><span class='label'>টিফিন</span><span class='val'>{tk(tiffin)}</span></div>
        <div class='row'><span class='label'>অন্যান্য</span><span class='val'>{tk(other)}</span></div>
        <div class='row' style='border-top:2px solid #f0a500'><span class='label' style='font-weight:700'>মোট আয়</span><span class='val yellow'>{tk(gross)}</span></div>
        </div>""",unsafe_allow_html=True)

        st.markdown(f"""<div class='card'><div class='card-title'>কর্তন</div>
        <div class='row'><span class='label'>PF ({pf_pct}%)</span><span class='val red'>{tk(pf_tk)}</span></div>
        <div class='row'><span class='label'>ব্যক্তিগত লোন</span><span class='val red'>{tk(loan1)}</span></div>
        <div class='row'><span class='label'>কম্পিউটার লোন</span><span class='val red'>{tk(comp)}</span></div>
        <div class='row'><span class='label'>হাউজ বিল্ডিং লোন</span><span class='val red'>{tk(house_loan)}</span></div>
        <div class='row'><span class='label'>মোটরসাইকেল লোন</span><span class='val red'>{tk(motor)}</span></div>
        <div class='row'><span class='label'>অন্যান্য লোন</span><span class='val red'>{tk(loan2)}</span></div>
        <div class='row'><span class='label'>বেনেভোলেন্ট</span><span class='val red'>{tk(benev)}</span></div>
        <div class='row'><span class='label'>আয়কর</span><span class='val red'>{tk(tax)}</span></div>
        <div class='row' style='border-top:2px solid #f44336'><span class='label' style='font-weight:700'>মোট কর্তন</span><span class='val red'>{tk(ded)}</span></div>
        </div>""",unsafe_allow_html=True)

        rep=f"""বেতন হিসাব — {datetime.now().strftime('%d/%m/%Y')}
{'='*45}
বেসিক উৎস: {basic_src}
মূল বেতন: {tk(basic)} ({words(basic)})
মোট আয়: {tk(gross)} ({words(gross)})
মোট কর্তন: {tk(ded)} ({words(ded)})
{'─'*45}
হাতে পাবেন: {tk(net)}
কথায়: {words(net)} মাত্র
"""
        st.download_button("⬇️ হিসাব সেইভ/প্রিন্ট",data=rep.encode("utf-8"),
            file_name=f"salary_{datetime.now().strftime('%Y%m%d')}.txt",use_container_width=True)

    # ── ফলাফলের নিচে: নতুন পে স্কেলে ১ম/২য়/৩য় বছর অটো ──
    st.divider()
    st.markdown("#### 🆕 নতুন পে স্কেলে এই বেতন কত হবে (অটো)")
    st.caption("নতুন স্কেলে বিশেষ ভাতা (১০%) বেসিকে মিশে যায় — তাই আলাদা থাকে না। বাসা ভাড়া ২০২৬-২৭ এ ৮ম স্কেলে, ২০২৮ এ নতুন বেসিকে।")

    _fx = pay_fixation(basic, sal_grade, 5.0)
    _b2028 = round(_fx["basic_2027"]*1.05)   # ২০২৮ জুলাই: ১০০% বেসিকের উপর ৫% ইনক্রিমেন্ট + নতুন বাসা ভাড়া
    _flat = medical + tiffin + other   # বিশেষ ভাতা ছাড়া ফ্ল্যাট ভাতা
    _ded_new = loan1+comp+house_loan+motor+loan2+benev+tax  # PF নতুন বেসিকে আলাদা

    def _newpack(nb, hr_base):
        hr = hr_base*hr_pct/100
        pf_n = nb*pf_pct/100
        g = nb + hr + _flat
        d = pf_n + _ded_new
        return g, d, g-d, hr

    # বর্তমান নিট (তুলনার জন্য)
    _cur_net = net
    _phases = [
        ("বর্তমান (৮ম স্কেল)", basic, basic, "#b0b0b0", True),
        ("১ম বছর — ২০২৬ (৫০%)", _fx["basic_2026"], basic, "#f0a500", False),
        ("২য় বছর — ২০২৭ (১০০%)", _fx["basic_2027"], basic, "#79c0ff", False),
        ("৩য় বছর — ২০২৮ (পূর্ণ+ভাতা)", _b2028, _b2028, "#4CAF50", False),
    ]

    _cols = st.columns(4)
    for _co,(_lbl,_nb,_hrb,_clr,_iscur) in zip(_cols,_phases):
        if _iscur:
            _g,_d,_n = gross,ded,net  # বর্তমান পূর্ণ (বিশেষ ভাতাসহ)
            _hr = hr_tk
        else:
            _g,_d,_n,_hr = _newpack(_nb,_hrb)
        _diff = _n - _cur_net
        _difftxt = "" if _iscur else f"<div class='row' style='border-top:1px solid {_clr}'><span class='label'>বৃদ্ধি</span><span class='val green'>+{tk(_diff)}</span></div>"
        with _co:
            st.markdown(f"""<div class='card' style='border-color:{_clr};padding:.6rem'>
            <div class='card-title' style='color:{_clr};font-size:.78rem'>{_lbl}</div>
            <div class='row' style='font-size:.78rem'><span class='label'>বেসিক</span><span class='val'>{tk(_nb)}</span></div>
            <div class='row' style='font-size:.78rem'><span class='label'>বাসা ভাড়া</span><span class='val'>{tk(_hr)}</span></div>
            <div class='row' style='font-size:.78rem'><span class='label'>মোট আয়</span><span class='val yellow'>{tk(_g)}</span></div>
            <div class='row' style='font-size:.78rem'><span class='label'>কর্তন</span><span class='val red'>{tk(_d)}</span></div>
            <div class='row' style='border-top:1px solid {_clr};font-size:.82rem'><span class='label' style='font-weight:700'>হাতে</span><span class='val' style='color:{_clr}'>{tk(_n)}</span></div>
            {_difftxt}
            </div>""", unsafe_allow_html=True)

    # বছরভেদে বৃদ্ধি সারসংক্ষেপ
    _,_,_n26,_=_newpack(_fx["basic_2026"],basic)
    _,_,_n27,_=_newpack(_fx["basic_2027"],basic)
    _,_,_n28,_=_newpack(_b2028,_b2028)
    _total_rise=_n28-_cur_net   # পূর্ণ বাস্তবায়নে মোট বৃদ্ধি
    st.markdown(f"""<div class='result-box'>
    <div class='card-title'>📈 বর্তমানের তুলনায় বছরভেদে কত বাড়লো</div>
    <div class='row'><span class='label'>২০২৬ (১ম বছর)</span><span class='val green'>+{tk(_n26-_cur_net)}</span></div>
    <div class='row'><span class='label'>২০২৭ (২য় বছর)</span><span class='val green'>+{tk(_n27-_cur_net)}</span></div>
    <div class='row'><span class='label'>২০২৮ (৩য় বছর, পূর্ণ)</span><span class='val green'>+{tk(_n28-_cur_net)}</span></div>
    <div class='row' style='border-top:2px solid #4CAF50'><span class='label' style='font-weight:700;font-size:1rem'>মোট বৃদ্ধি (পূর্ণ বাস্তবায়নে)</span><span class='val green' style='font-size:1.1rem'>+{tk(_total_rise)}</span></div>
    <div class='words' style='text-align:right'>{words(abs(_total_rise))} বেশি মাত্র</div>
    </div>""", unsafe_allow_html=True)

    # ── ফিক্সেশন হাতে-কলমে (BDJ ছবির মতো) ──
    st.divider()
    st.markdown("#### 🧮 ফিক্সেশন কিভাবে হলো — হাতে কলমে (আপনার ইনপুট অনুযায়ী)")
    _omin=_fx["old_min"]; _nmin=_fx["new_min"]; _diff=_fx["diff"]
    _tent=_fx["tentative"]; _step=_fx["step"]; _incr=_fx["increase"]
    _half=_incr*0.5; _july=_fx["july_2026"]; _ann=_fx["annual"]
    _b26=_fx["basic_2026"]; _sptk=basic*special/100
    _net_inc=_b26-basic-_sptk
    st.markdown(f"""<div class='card' style='border-color:#f0a500'>
    <div style='line-height:2.1;font-size:.9rem'>
    <b>❖ বর্তমান স্কেল গ্রেড {sal_grade}:</b> ৳{_omin:,}<br>
    <b>❖ বর্তমান গ্রেড অনুযায়ী বর্তমান মূল বেতন:</b> ৳{basic:,.0f}<br>
    <b>❖ দুইয়ের পার্থক্য:</b> (৳{basic:,.0f} − ৳{_omin:,}) = <span class='yellow'>৳{_diff:,.0f}</span><br>
    <b>❖ প্রস্তাবিত নতুন বেতন গ্রেড {sal_grade}:</b> ৳{_nmin:,}<br>
    <b>❖ নতুন স্কেলে মোট মূল বেতন:</b> (৳{_nmin:,} + ৳{_diff:,.0f}) = <span class='yellow'>৳{_tent:,.0f}</span> <span style='color:#7a8a9a'>(এটি ধাপে পড়েনি)</span><br>
    <b>❖ নতুন স্কেলে পরবর্তী ধাপ:</b> <span class='yellow'>৳{_step:,}</span><br>
    <b>❖ বর্ধিত মূল বেতন:</b> (৳{_step:,} − ৳{basic:,.0f}) = <span class='green'>৳{_incr:,.0f}</span><br>
    <b>❖ ৫০% হিসাব:</b> ৳{_incr:,.0f} × ৫০% = <span class='green'>৳{_half:,.0f}</span><br>
    <b>❖ জুলাই মাসে প্রাপ্য মূল বেতন:</b> (৳{basic:,.0f} + ৳{_half:,.0f}) = ৳{_july:,.0f}<br>
    <b>❖ বার্ষিক ইনক্রিমেন্ট:</b> (৳{_step:,} × ৫ ÷ ১০০) = ৳{_ann:,.0f}<br>
    <b>❖ জুলাই ২০২৬ প্রকৃত ধার্যকৃত মূল বেতন:</b> (৳{_july:,.0f} + ৳{_ann:,.0f}) = <span class='yellow' style='font-size:1.05rem'>৳{_b26:,.0f}</span><br>
    <b>❖ প্রকৃত বেতন বৃদ্ধি পাবে:</b> (৳{_b26:,.0f} − ৳{basic:,.0f} − ৳{_sptk:,.0f} বিশেষ ভাতা) = <span class='green' style='font-size:1.1rem'>৳{_net_inc:,.0f}</span>
    </div></div>""", unsafe_allow_html=True)
    st.caption(f"💡 অর্থাৎ জুলাই ২০২৬-এ আপনার মূল বেতন বিশেষ ভাতা বাদে প্রকৃতপক্ষে ৳{_net_inc:,.0f} ({words(abs(_net_inc))}) বাড়বে।")
    st.caption("⚠️ ৯ম স্কেলের অফিসিয়াল ধাপ গেজেট হয়নি — ধাপ আনুমানিক। '🆕 নতুন পে স্কেল' ট্যাবে অফিসিয়াল ধাপ বসিয়ে নিখুঁত করা যাবে।")

# ════════════════════════════════════════════════════════════════
#  TAB 8 — SCALE PROJECTION (নতুন স্কেলে রূপান্তর + বছরভিত্তিক)
# ════════════════════════════════════════════════════════════════
with t8:
    st.markdown("### 🆕 নতুন পে স্কেল (৯ম) — সম্পূর্ণ হিসাব")
    st.markdown("""<div style='background:#1a3d1a;border-left:4px solid #4CAF50;padding:.6rem 1rem;border-radius:6px;margin-bottom:1rem;font-size:.86rem'>
    📅 <b>এই হিসাব ২০২৮ সাল (জুলাই) থেকে কার্যকর হবে।</b> তখন বেসিক পূর্ণ ১০০% নতুন স্কেলে,
    বাসা ভাড়াসহ সব ভাতা নতুন বেসিকে। ৮ম স্কেলের মতোই হিসাব — শুধু <b>বিশেষ ভাতা থাকবে না</b>
    (বেসিকে মিশে গেছে)। গ্রেড ও নতুন বেসিক বসান, বাকি অটো।</div>""", unsafe_allow_html=True)

    nc1, nc2 = st.columns(2)
    with nc1:
        st.markdown("#### বেসিক ও গ্রেড")
        n_grade = st.selectbox("গ্রেড", list(range(1,21)), index=9, key="n8_grade")
        nc_min, nn_min = PAY_SCALE[n_grade]
        st.caption(f"গ্রেড {n_grade}: ৯ম স্কেল মিনিমাম ৳{nn_min:,}")
        n_basic = st.number_input("নতুন মূল বেতন (Basic) ৳", value=nn_min, step=100, key="n8_basic",
            help="৯ম স্কেলে আপনার ধার্যকৃত বেসিক")

        st.markdown("#### ভাতা (বিশেষ ভাতা নেই)")
        n_loc = st.selectbox("কর্মস্থল", ["সিটি কর্পোরেশন (শহর) — ৪৫%","জেলা/উপজেলা (গ্রাম) — ৪০%"], key="n8_loc")
        n_hr_tk, n_hr_pct = house_rent(n_basic, n_loc)
        n_med = st.number_input("চিকিৎসা ভাতা ৳", value=1500, step=100, key="n8_med")
        n_tif = st.number_input("টিফিন ভাতা ৳", value=1000, step=100, key="n8_tif")
        n_oth = st.number_input("অন্যান্য ভাতা ৳", value=0, step=100, key="n8_oth")

        st.markdown("#### কর্তন")
        n_pf = st.number_input("PF (%)", value=10, key="n8_pf")
        n_l1 = st.number_input("ব্যক্তিগত লোন ৳", value=0, step=100, key="n8_l1")
        n_comp = st.number_input("কম্পিউটার লোন ৳", value=0, step=100, key="n8_comp")
        n_house = st.number_input("হাউজ বিল্ডিং লোন ৳", value=0, step=100, key="n8_hl")
        n_motor = st.number_input("মোটরসাইকেল লোন ৳", value=0, step=100, key="n8_mc")
        n_l2 = st.number_input("অন্যান্য লোন ৳", value=0, step=100, key="n8_l2")
        n_benev = st.number_input("বেনেভোলেন্ট ফান্ড ৳", value=300, step=50, key="n8_bn")
        n_tax = st.number_input("আয়কর ৳", value=0, step=100, key="n8_tax")

    with nc2:
        st.markdown("#### ফলাফল (২০২৮ থেকে কার্যকর)")
        n_pf_tk = n_basic * n_pf/100
        n_gross = n_basic + n_hr_tk + n_med + n_tif + n_oth
        n_ded = n_pf_tk + n_l1 + n_comp + n_house + n_motor + n_l2 + n_benev + n_tax
        n_net = n_gross - n_ded

        st.markdown(f"""<div class='result-box' style='text-align:center;border-color:#4CAF50'>
        <div class='label'>হাতে পাবেন (Net Pay)</div>
        <div class='big-num' style='color:#4CAF50'>{tk(n_net)}</div>
        <div class='words'>{words(n_net)} মাত্র</div></div>""", unsafe_allow_html=True)

        st.markdown(f"""<div class='card'><div class='card-title'>আয়</div>
        <div class='row'><span class='label'>মূল বেতন</span><span class='val'>{tk(n_basic)}</span></div>
        <div class='row'><span class='label'>বাসা ভাড়া ({n_hr_pct}%)</span><span class='val'>{tk(n_hr_tk)}</span></div>
        <div class='row'><span class='label'>চিকিৎসা</span><span class='val'>{tk(n_med)}</span></div>
        <div class='row'><span class='label'>টিফিন</span><span class='val'>{tk(n_tif)}</span></div>
        <div class='row'><span class='label'>অন্যান্য</span><span class='val'>{tk(n_oth)}</span></div>
        <div class='row' style='border-top:2px solid #4CAF50'><span class='label' style='font-weight:700'>মোট আয়</span><span class='val green'>{tk(n_gross)}</span></div>
        </div>""", unsafe_allow_html=True)

        st.markdown(f"""<div class='card'><div class='card-title'>কর্তন</div>
        <div class='row'><span class='label'>PF ({n_pf}%)</span><span class='val red'>{tk(n_pf_tk)}</span></div>
        <div class='row'><span class='label'>ব্যক্তিগত লোন</span><span class='val red'>{tk(n_l1)}</span></div>
        <div class='row'><span class='label'>কম্পিউটার লোন</span><span class='val red'>{tk(n_comp)}</span></div>
        <div class='row'><span class='label'>হাউজ বিল্ডিং লোন</span><span class='val red'>{tk(n_house)}</span></div>
        <div class='row'><span class='label'>মোটরসাইকেল লোন</span><span class='val red'>{tk(n_motor)}</span></div>
        <div class='row'><span class='label'>অন্যান্য লোন</span><span class='val red'>{tk(n_l2)}</span></div>
        <div class='row'><span class='label'>বেনেভোলেন্ট</span><span class='val red'>{tk(n_benev)}</span></div>
        <div class='row'><span class='label'>আয়কর</span><span class='val red'>{tk(n_tax)}</span></div>
        <div class='row' style='border-top:2px solid #f44336'><span class='label' style='font-weight:700'>মোট কর্তন</span><span class='val red'>{tk(n_ded)}</span></div>
        </div>""", unsafe_allow_html=True)

        nrep = f"""নতুন পে স্কেল (৯ম) বেতন হিসাব — ২০২৮ থেকে কার্যকর
{'='*48}
তারিখ: {datetime.now().strftime('%d/%m/%Y')}
গ্রেড: {n_grade}
মূল বেতন: {tk(n_basic)} ({words(n_basic)})
বাসা ভাড়া ({n_hr_pct}%): {tk(n_hr_tk)}
মোট আয়: {tk(n_gross)} ({words(n_gross)})
মোট কর্তন: {tk(n_ded)} ({words(n_ded)})
{'─'*48}
হাতে পাবেন: {tk(n_net)}
কথায়: {words(n_net)} মাত্র
"""
        st.download_button("⬇️ হিসাব সেইভ/প্রিন্ট", data=nrep.encode("utf-8"),
            file_name=f"new_payscale_{datetime.now().strftime('%Y%m%d')}.txt", use_container_width=True)

    st.divider()
    with st.expander("📋 ৯ম বেতন স্কেল তালিকা (গ্রেড ১-২০)"):
        tbl="<table style='width:100%;border-collapse:collapse;font-size:.84rem'><thead><tr style='background:#0a1628;color:#f0a500'><th style='padding:6px'>গ্রেড</th><th style='padding:6px;text-align:right'>৮ম মিন</th><th style='padding:6px;text-align:right'>৯ম মিন</th></tr></thead><tbody>"
        for g in range(1,21):
            c,p=PAY_SCALE[g]
            tbl+=f"<tr><td style='padding:6px;text-align:center'>{g}</td><td style='padding:6px;text-align:right;font-family:monospace'>৳{c:,}</td><td style='padding:6px;text-align:right;font-family:monospace;color:#4CAF50'>৳{p:,}</td></tr>"
        st.markdown(tbl+"</tbody></table>", unsafe_allow_html=True)

# ════════════════════════════════════════════════════════════════
#  TAB 2 — LOAN
# ════════════════════════════════════════════════════════════════
with t2:
    st.markdown("### 🏦 সোনালী ব্যাংক লোন")
    c1,c2=st.columns(2)
    with c1:
        ltype=st.selectbox("লোনের ধরন",["পার্সোনাল লোন (সরকারি)","স্টাফ লোন",
            "কম্পিউটার লোন","মোটরসাইকেল লোন","হাউজ বিল্ডিং","কাস্টম"],key="ln_t")
        defs={"পার্সোনাল লোন (সরকারি)":(12.0,96),"স্টাফ লোন":(5.0,60),
            "কম্পিউটার লোন":(10.0,36),"মোটরসাইকেল লোন":(10.0,48),
            "হাউজ বিল্ডিং":(8.0,240),"কাস্টম":(12.0,60)}
        dr,dt=defs[ltype]
        principal=st.number_input("লোনের পরিমাণ ৳",value=500000,step=10000,min_value=1000,key="ln_p")
        rate=st.number_input("সুদের হার (%)",value=dr,step=0.25,min_value=0.1,key="ln_r")
        tm=st.radio("মেয়াদ",["বছর","মাস"],horizontal=True,key="ln_tm")
        if tm=="বছর":
            yopts=[1,2,3,4,5,6,7,8,10,12,15,20]
            yr=st.selectbox("মেয়াদ (বছর)",yopts,index=yopts.index(min(8,dt//12)) if dt//12 in yopts else 4,key="ln_y")
            tenure=yr*12
        else:
            tenure=st.number_input("মেয়াদ (মাস)",value=dt,min_value=1,max_value=360,key="ln_mo")
        paid=st.number_input("পরিশোধিত কিস্তি (মাস)",value=0,min_value=0,key="ln_pd")
    with c2:
        if rate>0 and tenure>0 and principal>0:
            mr=rate/12/100
            emi=principal*(mr*(1+mr)**tenure)/((1+mr)**tenure-1)
            total=emi*tenure; interest=total-principal
            paid_amt=emi*paid; remaining=total-paid_amt
            out=principal*(1+mr)**paid-emi*((1+mr)**paid-1)/mr if mr>0 else principal
            st.markdown(f"""<div class='result-box' style='text-align:center'>
            <div class='label'>মাসিক কিস্তি (EMI)</div><div class='big-num'>{tk(emi)}</div>
            <div class='words'>{words(emi)} মাত্র</div></div>""",unsafe_allow_html=True)
            st.markdown(f"""<div class='card'><div class='card-title'>বিস্তারিত</div>
            <div class='row'><span class='label'>লোন</span><span class='val'>{tk(principal)}</span></div>
            <div class='row'><span class='label'>সুদের হার</span><span class='val'>{rate}%</span></div>
            <div class='row'><span class='label'>মেয়াদ</span><span class='val'>{tenure} মাস</span></div>
            <div class='row'><span class='label'>মোট সুদ</span><span class='val red'>{tk(interest)}</span></div>
            <div class='row'><span class='label'>মোট পরিশোধযোগ্য</span><span class='val'>{tk(total)}</span></div>
            </div>""",unsafe_allow_html=True)
            if paid>0:
                st.markdown(f"""<div class='card'><div class='card-title'>অগ্রগতি</div>
                <div class='row'><span class='label'>পরিশোধিত</span><span class='val green'>{tk(paid_amt)}</span></div>
                <div class='row'><span class='label'>বকেয়া</span><span class='val yellow'>{tk(max(0,out))}</span></div>
                <div class='row'><span class='label'>বাকি মাস</span><span class='val'>{tenure-paid}</span></div></div>""",unsafe_allow_html=True)
                st.progress(min(paid/tenure,1.0),text=f"{paid/tenure*100:.1f}% পরিশোধ")
            rows=["মাস,কিস্তি,আসল,সুদ,বকেয়া"]; bal=principal
            for m in range(1,tenure+1):
                i=bal*mr; p=emi-i; bal-=p
                rows.append(f"{m},{emi:.2f},{p:.2f},{i:.2f},{max(0,bal):.2f}")
            st.download_button("⬇️ কিস্তি সূচী CSV",data="\n".join(rows).encode("utf-8"),
                file_name=f"loan_{datetime.now().strftime('%Y%m%d')}.csv",mime="text/csv",use_container_width=True)

# ════════════════════════════════════════════════════════════════
#  TAB 3 — DPS/FDR
# ════════════════════════════════════════════════════════════════
with t3:
    st.markdown("### 💵 DPS ও FDR")
    dt_,ft_=st.tabs(["💰 DPS","📈 FDR"])
    with dt_:
        c1,c2=st.columns(2)
        with c1:
            sch=st.selectbox("স্কিম",list(SONALI_DPS.keys()),key="dps_s")
            drate,dcomp,dten=SONALI_DPS[sch]
            if sch=="কাস্টম রেট":
                drate=st.number_input("সুদের হার (%)",value=10.0,step=0.25,key="dps_r")
                dcomp=st.checkbox("চক্রবৃদ্ধি",value=True,key="dps_c")
            else: st.info(f"হার: {drate}% | {'চক্রবৃদ্ধি' if dcomp else 'সাধারণ'}")
            dtenure=st.selectbox("মেয়াদ (বছর)",dten,key="dps_t")
            monthly=st.number_input("মাসিক জমা ৳",value=5000,step=500,min_value=100,key="dps_m")
            paidm=st.number_input("জমা দিয়েছেন (মাস)",value=0,min_value=0,key="dps_pd")
        with c2:
            tot_m=dtenure*12; mr=drate/12/100
            if dcomp: fv=monthly*((1+mr)**tot_m-1)/mr*(1+mr)
            else:
                td=monthly*tot_m; fv=td+td*drate/100*dtenure/2
            tdep=monthly*tot_m; tint=fv-tdep
            st.markdown(f"""<div class='result-box' style='text-align:center'>
            <div class='label'>মেয়াদান্তে প্রাপ্তি</div><div class='big-num'>{tk(fv)}</div>
            <div class='words'>{words(fv)} মাত্র</div></div>""",unsafe_allow_html=True)
            st.markdown(f"""<div class='card'><div class='card-title'>বিস্তারিত</div>
            <div class='row'><span class='label'>মাসিক জমা</span><span class='val'>{tk(monthly)}</span></div>
            <div class='row'><span class='label'>মেয়াদ</span><span class='val'>{dtenure} বছর</span></div>
            <div class='row'><span class='label'>মোট জমা</span><span class='val'>{tk(tdep)}</span></div>
            <div class='row'><span class='label'>মোট সুদ</span><span class='val green'>{tk(tint)}</span></div>
            </div>""",unsafe_allow_html=True)
            if paidm>0: st.progress(min(paidm/tot_m,1.0),text=f"{paidm/tot_m*100:.1f}% সম্পন্ন")
    with ft_:
        c1,c2=st.columns(2)
        with c1:
            ften=st.selectbox("FDR মেয়াদ",list(SONALI_FDR.keys()),key="fdr_t")
            frate=st.number_input("সুদের হার (%)",value=SONALI_FDR[ften],step=0.25,key="fdr_r")
            famt=st.number_input("জমার পরিমাণ ৳",value=100000,step=10000,key="fdr_a")
            renew=st.number_input("নবায়ন সংখ্যা",value=0,min_value=0,key="fdr_rn")
        with c2:
            tmo={"৩ মাস":3,"৬ মাস":6,"১ বছর":12,"২ বছর":24,"৩ বছর":36}[ften]
            i1=famt*frate/100*tmo/12; t1v=famt+i1
            st.markdown(f"""<div class='result-box' style='text-align:center'>
            <div class='label'>মেয়াদান্তে (১ম)</div><div class='big-num'>{tk(t1v)}</div>
            <div class='words'>{words(t1v)} মাত্র</div></div>""",unsafe_allow_html=True)
            st.markdown(f"""<div class='card'><div class='card-title'>বিস্তারিত</div>
            <div class='row'><span class='label'>জমা</span><span class='val'>{tk(famt)}</span></div>
            <div class='row'><span class='label'>সুদ</span><span class='val green'>{tk(i1)}</span></div></div>""",unsafe_allow_html=True)
            if renew>0:
                cur=t1v; ln=""
                for i in range(1,renew+1):
                    cur+=cur*frate/100*tmo/12
                    ln+=f"<div class='row'><span class='label'>নবায়ন {i}</span><span class='val green'>{tk(cur)}</span></div>"
                st.markdown(f"""<div class='card'><div class='card-title'>নবায়ন</div>{ln}
                <div class='row' style='border-top:2px solid #f0a500'><span class='label' style='font-weight:700'>সর্বমোট</span><span class='val yellow'>{tk(cur)}</span></div></div>""",unsafe_allow_html=True)

# ════════════════════════════════════════════════════════════════
#  TAB 4 — PENSION (নিজের অবসর)
# ════════════════════════════════════════════════════════════════
with t4:
    st.markdown("### 🎯 অবসর/মৃত্যু পেনশন — ৫ থেকে ২৫ বছর সম্পূর্ণ হিসাব")
    st.markdown("""<div style='background:#1a2945;border-left:4px solid #f0a500;padding:.6rem 1rem;border-radius:6px;margin-bottom:1rem;font-size:.84rem'>
    ℹ️ পেনশন হার = (চাকরির বছর ÷ ২৫) × ৯০%। ২৫ বছরে পূর্ণ পেনশন (৯০%)।
    শেষ বেসিক বসান — ৫ থেকে ২৫ বছরের প্রতিটি বছরে মোট কত পাবেন সব দেখাবে।</div>""", unsafe_allow_html=True)

    c1,c2=st.columns(2)
    with c1:
        st.markdown("#### শেষ বেসিক (ম্যানুয়াল)")
        p_basic=st.number_input("শেষ মূল বেতন (Basic) ৳",value=80000,step=500,key="pen_basic")
        p_years=st.slider("চাকরির মেয়াদ (বছর) — বিস্তারিত দেখতে",5,25,25,key="pen_yr")
        p_inc=st.checkbox("পেনশন ইনক্রিমেন্ট (বার্ষিক ৫%)",value=True,key="pen_inc")
        p_life=st.number_input("পেনশন কত বছর ভোগ করবেন (আয়ুষ্কাল)",value=25,min_value=1,max_value=40,key="pen_life")
        p_cf=st.number_input("কমিউটেশন ফ্যাক্টর (সরকারি বর্তমানে ২৩০)",value=230,step=5,key="pen_cf")
        p_comm_pct=st.number_input("কত % পেনশন একলপ্ত নেবেন (সর্বোচ্চ ৫০%)",value=50,min_value=0,max_value=50,key="pen_cpct")
    with c2:
        rate=min(p_years/25,1.0)*90
        gross=p_basic*rate/100               # মাসিক gross পেনশন
        comm_monthly=gross*p_comm_pct/100    # যত অংশ একলপ্ত নেবেন
        monthly=gross-comm_monthly           # বাকি মাসিক নগদ পেনশন
        commuted=comm_monthly*p_cf           # একলপ্ত আনুতোষিক = অংশ × ফ্যাক্টর
        life_total=sum(monthly*(1.05**y)*12 for y in range(p_life)) if p_inc else monthly*12*p_life
        st.markdown(f"""<div class='result-box' style='text-align:center'>
        <div class='label'>মাসিক পেনশন ({p_years} বছর, {rate:.0f}%)</div>
        <div class='big-num'>{tk(monthly)}</div>
        <div class='words'>{words(monthly)} মাত্র</div></div>""",unsafe_allow_html=True)
        st.markdown(f"""<div class='card'><div class='card-title'>বিস্তারিত</div>
        <div class='row'><span class='label'>শেষ বেসিক</span><span class='val'>{tk(p_basic)}</span></div>
        <div class='row'><span class='label'>মোট পেনশন</span><span class='val yellow'>{tk(gross)}</span></div>
        <div class='row'><span class='label'>মাসিক পেনশন ({100-p_comm_pct}%)</span><span class='val green'>{tk(monthly)}</span></div>
        <div class='row'><span class='label'>একলপ্ত আনুতোষিক ({p_comm_pct}% × {p_cf})</span><span class='val green'>{tk(commuted)}</span></div>
        <div class='row' style='border-top:2px solid #f0a500'><span class='label' style='font-weight:700'>{p_life} বছরে মোট ({'৫% বৃদ্ধি' if p_inc else 'বৃদ্ধি ছাড়া'})</span><span class='val green'>{tk(life_total)}</span></div>
        <div class='row'><span class='label' style='font-weight:700'>সর্বমোট (পেনশন+একলপ্ত)</span><span class='val yellow'>{tk(life_total+commuted)}</span></div>
        </div>""",unsafe_allow_html=True)

    # ── ৫-২৫ বছর সম্পূর্ণ টেবিল ──
    st.divider()
    st.markdown(f"#### 📊 ৫ থেকে ২৫ বছর — প্রতিটি বছরে মোট প্রাপ্তি (শেষ বেসিক ৳{p_basic:,.0f})")
    rows=""
    for yr in range(5,26):
        rt=min(yr/25,1.0)*90
        gr=p_basic*rt/100
        cm=gr*p_comm_pct/100
        mo=gr-cm
        com=cm*p_cf
        lt=sum(mo*(1.05**y)*12 for y in range(p_life)) if p_inc else mo*12*p_life
        total=lt+com
        hl=" style='background:#1a3d1a'" if yr==25 else (" style='background:#1a2a3d'" if yr==p_years else "")
        rows+=f"""<tr{hl}>
        <td style='padding:5px;text-align:center'>{yr} বছর{' (পূর্ণ)' if yr==25 else ''}</td>
        <td style='padding:5px;text-align:center'>{rt:.0f}%</td>
        <td style='padding:5px;text-align:right;font-family:monospace'>{tk(mo)}</td>
        <td style='padding:5px;text-align:right;font-family:monospace'>{tk(com)}</td>
        <td style='padding:5px;text-align:right;font-family:monospace;color:#4CAF50'>{tk(total)}</td></tr>"""
    st.markdown(f"""<div class='card'>
    <table style='width:100%;border-collapse:collapse;font-size:.82rem'>
    <thead><tr style='background:#0a1628;color:#f0a500'>
    <th style='padding:7px'>চাকরিকাল</th><th style='padding:7px'>হার</th>
    <th style='padding:7px;text-align:right'>মাসিক পেনশন</th>
    <th style='padding:7px;text-align:right'>একলপ্ত আনুতোষিক</th>
    <th style='padding:7px;text-align:right'>সর্বমোট ({p_life}বছর)</th></tr></thead>
    <tbody>{rows}</tbody></table>
    <small style='color:#b0b0b0'>সর্বমোট = {p_life} বছরের পেনশন (৫% বৃদ্ধিসহ) + একলপ্ত আনুতোষিক</small>
    </div>""",unsafe_allow_html=True)

    # রিপোর্ট
    rep=f"""অবসর/মৃত্যু পেনশন — {datetime.now().strftime('%d/%m/%Y')}
{'='*50}
শেষ বেসিক: {tk(p_basic)} ({words(p_basic)})
{'─'*50}
চাকরিকাল অনুযায়ী মাসিক পেনশন ও সর্বমোট:"""
    for yr in [5,10,15,20,25]:
        rt=min(yr/25,1.0)*90; gr=p_basic*rt/100; mo=gr*0.5
        com=gr*0.5*12*15
        lt=sum(mo*(1.05**y)*12 for y in range(p_life)) if p_inc else mo*12*p_life
        rep+=f"\n  {yr} বছর ({rt:.0f}%): মাসিক {tk(mo)} | সর্বমোট {tk(lt+com)}"
    rep+=f"\n\nকথায় (২৫ বছর পূর্ণ মাসিক): {words(p_basic*0.9*0.5)} মাত্র\n"
    st.download_button("⬇️ সেইভ/প্রিন্ট",data=rep.encode("utf-8"),
        file_name=f"pension_{datetime.now().strftime('%Y%m%d')}.txt",use_container_width=True)

# ════════════════════════════════════════════════════════════════
#  TAB 7 — FAMILY PENSION
# ════════════════════════════════════════════════════════════════
with t7:
    st.markdown("### 👨‍👩‍👧 পারিবারিক পেনশন — মৃত্যুকাল ও ইনক্রিমেন্ট সহ")
    st.markdown("""<div style='background:#1a2945;border-left:4px solid #f0a500;padding:.6rem 1rem;border-radius:6px;margin-bottom:1rem;font-size:.84rem'>
    ℹ️ পেনশন হার = (চাকরির বছর ÷ ২৫) × ৯০%। স্ত্রী/স্বামী ৫০% আজীবন, বাকি ৫০% সন্তানদের মধ্যে।
    পুত্র ২৫ বছর পর্যন্ত, কন্যা বিবাহ পর্যন্ত। প্রতি বছর পেনশন ৫% বাড়ে।</div>""", unsafe_allow_html=True)

    fc1,fc2=st.columns(2)
    with fc1:
        st.markdown("#### কর্মচারীর শেষ বেসিক (ম্যানুয়াল)")
        fp_basic=st.number_input("শেষ মূল বেতন (Basic) ৳",value=80000,step=500,key="fp_basic")
        fp_death=st.select_slider("মৃত্যুকাল — কত বছর চাকরি করে মারা গেলেন",
            options=list(range(5,26)),value=10,key="fp_death")
        fp_incpct=st.number_input("বার্ষিক পেনশন ইনক্রিমেন্ট (%)",value=5.0,step=0.5,key="fp_incpct")
        st.markdown("#### উত্তরসূরী")
        fp_sp=st.selectbox("স্ত্রী/স্বামী জীবিত?",["হ্যাঁ","না"],key="fp_sp")
        fp_sp_age=st.number_input("স্ত্রী/স্বামীর বয়স",value=45,min_value=18,max_value=100,key="fp_spa") if fp_sp=="হ্যাঁ" else 0
        fp_sons=st.number_input("পুত্র সংখ্যা",value=1,min_value=0,max_value=10,key="fp_son")
        fp_sage=st.text_input("পুত্রদের বয়স (কমা)",value="10",key="fp_sga",placeholder="10,15") if fp_sons>0 else ""
        fp_dau=st.number_input("অবিবাহিত কন্যা সংখ্যা",value=1,min_value=0,max_value=10,key="fp_dau")

    # সন্তান যোগ্যতা
    elig_sons=0; son_det=[]
    if fp_sons>0 and fp_sage:
        try:
            for a in [int(x.strip()) for x in fp_sage.split(",") if x.strip()]:
                if a<25: elig_sons+=1; son_det.append((a,25-a))
        except: elig_sons=fp_sons
    elif fp_sons>0: elig_sons=fp_sons
    elig_children=elig_sons+fp_dau

    # নির্বাচিত মৃত্যুকালের হিসাব
    rate=min(fp_death/25,1.0)*90
    monthly=fp_basic*rate/100
    spouse=monthly*0.5 if fp_sp=="হ্যাঁ" else 0
    ch_total=monthly*0.5 if fp_sp=="হ্যাঁ" else monthly
    per_ch=ch_total/elig_children if elig_children>0 else 0

    with fc2:
        st.markdown(f"#### {fp_death} বছরে মৃত্যু — মাসিক পেনশন")
        st.markdown(f"""<div class='result-box' style='text-align:center'>
        <div class='label'>মোট মাসিক পারিবারিক পেনশন ({rate:.0f}%)</div>
        <div class='big-num'>{tk(monthly)}</div>
        <div class='words'>{words(monthly)} মাত্র</div></div>""",unsafe_allow_html=True)
        dist=f"<div class='card'><div class='card-title'>বণ্টন</div>"
        if fp_sp=="হ্যাঁ":
            dist+=f"<div class='row'><span class='label'>স্ত্রী/স্বামী (৫০%) আজীবন</span><span class='val yellow'>{tk(spouse)}</span></div>"
        if elig_children>0:
            dist+=f"<div class='row'><span class='label'>প্রতি সন্তান ({elig_children} জন)</span><span class='val'>{tk(per_ch)}</span></div>"
        dist+="</div>"
        st.markdown(dist,unsafe_allow_html=True)

    # ── বছরভিত্তিক ইনক্রিমেন্ট projection (নির্বাচিত মৃত্যুকাল) ──
    st.divider()
    st.markdown(f"#### 📈 {fp_death} বছরে মৃত্যুর পর — বছরে বছরে পেনশন কত বাড়বে ({fp_incpct}%/বছর)")
    rows=""
    cum_spouse=0
    for yr in [1,2,3,5,8,10,15,20,25]:
        fut_mo=monthly*((1+fp_incpct/100)**(yr-1))
        fut_sp=fut_mo*0.5 if fp_sp=="হ্যাঁ" else 0
        fut_ch=(fut_mo*0.5 if fp_sp=="হ্যাঁ" else fut_mo)/elig_children if elig_children>0 else 0
        rows+=f"""<tr>
        <td style='padding:5px;text-align:center'>{yr} বছর পর</td>
        <td style='padding:5px;text-align:right;font-family:monospace'>{tk(fut_mo)}</td>
        <td style='padding:5px;text-align:right;font-family:monospace;color:#f0a500'>{tk(fut_sp)}</td>
        <td style='padding:5px;text-align:right;font-family:monospace'>{tk(fut_ch)}</td></tr>"""
    st.markdown(f"""<div class='card'>
    <table style='width:100%;border-collapse:collapse;font-size:.82rem'>
    <thead><tr style='background:#0a1628;color:#f0a500'>
    <th style='padding:7px'>সময়</th><th style='padding:7px;text-align:right'>মোট মাসিক</th>
    <th style='padding:7px;text-align:right'>স্ত্রী/স্বামী</th>
    <th style='padding:7px;text-align:right'>প্রতি সন্তান</th></tr></thead>
    <tbody>{rows}</tbody></table>
    <small style='color:#b0b0b0'>প্রতি বছর জুলাই-এ পেনশন {fp_incpct}% বাড়ে — সন্তান/স্ত্রী সবার অংশই বাড়ে</small>
    </div>""",unsafe_allow_html=True)

    # কে কতদিন পাবেন
    dur="<div class='card'><div class='card-title'>কে কতদিন পাবেন</div>"
    if fp_sp=="হ্যাঁ":
        dur+=f"<div class='row'><span class='label'>স্ত্রী/স্বামী</span><span class='val green'>আজীবন (~{max(0,80-fp_sp_age)} বছর, ইনক্রিমেন্ট সহ)</span></div>"
    for i,(a,rem) in enumerate(son_det):
        dur+=f"<div class='row'><span class='label'>পুত্র {i+1} (বয়স {a})</span><span class='val'>আর {rem} বছর (২৫ পর্যন্ত)</span></div>"
    if fp_dau>0:
        dur+=f"<div class='row'><span class='label'>অবিবাহিত কন্যা ({fp_dau})</span><span class='val'>বিবাহ পর্যন্ত</span></div>"
    dur+="</div>"
    st.markdown(dur,unsafe_allow_html=True)

    # ── ৫-২৫ সব বছর তুলনা ──
    st.divider()
    st.markdown(f"#### 📊 ৫ থেকে ২৫ বছর — কোন বছরে মারা গেলে শুরুতে কত (শেষ বেসিক ৳{fp_basic:,.0f})")
    rows2=""
    for yr in range(5,26):
        rt=min(yr/25,1.0)*90
        mo=fp_basic*rt/100
        sp=mo*0.5 if fp_sp=="হ্যাঁ" else 0
        pc=(mo*0.5 if fp_sp=="হ্যাঁ" else mo)/elig_children if elig_children>0 else 0
        hl=" style='background:#1a2a3d'" if yr==fp_death else (" style='background:#1a3d1a'" if yr==25 else "")
        rows2+=f"""<tr{hl}>
        <td style='padding:5px;text-align:center'>{yr} বছর{' (পূর্ণ)' if yr==25 else ''}</td>
        <td style='padding:5px;text-align:center'>{rt:.0f}%</td>
        <td style='padding:5px;text-align:right;font-family:monospace'>{tk(mo)}</td>
        <td style='padding:5px;text-align:right;font-family:monospace;color:#f0a500'>{tk(sp)}</td>
        <td style='padding:5px;text-align:right;font-family:monospace'>{tk(pc)}</td></tr>"""
    st.markdown(f"""<div class='card'>
    <table style='width:100%;border-collapse:collapse;font-size:.82rem'>
    <thead><tr style='background:#0a1628;color:#f0a500'>
    <th style='padding:7px'>মৃত্যুকাল</th><th style='padding:7px'>হার</th>
    <th style='padding:7px;text-align:right'>মোট মাসিক</th>
    <th style='padding:7px;text-align:right'>স্ত্রী/স্বামী</th>
    <th style='padding:7px;text-align:right'>প্রতি সন্তান</th></tr></thead>
    <tbody>{rows2}</tbody></table></div>""",unsafe_allow_html=True)

    # এককালীন (নির্বাচিত মৃত্যুকাল)
    # আনুতোষিক = ৫০% পেনশন × ২৩০ (সরকারি কমিউটেশন ফ্যাক্টর)
    _fp_gross=fp_basic*rate/100
    gratuity=_fp_gross*0.5*230
    gpf=fp_basic*0.1*fp_death*12*1.5
    grant=800000; m18=fp_basic*18
    lump=gratuity+gpf+grant+m18
    st.markdown(f"""<div class='card'><div class='card-title'>এককালীন প্রাপ্তি ({fp_death} বছরে মৃত্যু)</div>
    <div class='row'><span class='label'>আনুতোষিক</span><span class='val green'>{tk(gratuity)}</span></div>
    <div class='row'><span class='label'>জিপিএফ (+সুদ)</span><span class='val green'>{tk(gpf)}</span></div>
    <div class='row'><span class='label'>জনপ্রশাসন অনুদান</span><span class='val green'>{tk(grant)}</span></div>
    <div class='row'><span class='label'>১৮ মাসের বেতন</span><span class='val green'>{tk(m18)}</span></div>
    <div class='row' style='border-top:2px solid #f0a500'><span class='label' style='font-weight:700'>মোট এককালীন</span><span class='val yellow'>{tk(lump)}</span></div>
    <div class='words' style='text-align:right'>{words(lump)} মাত্র</div></div>""",unsafe_allow_html=True)

    # রিপোর্ট
    rep=f"""পারিবারিক পেনশন রিপোর্ট — {datetime.now().strftime('%d/%m/%Y')}
{'='*50}
শেষ বেসিক: {tk(fp_basic)} ({words(fp_basic)})
মৃত্যুকাল: {fp_death} বছর | হার: {rate:.0f}%
মোট মাসিক পেনশন: {tk(monthly)} ({words(monthly)})
  স্ত্রী/স্বামী: {tk(spouse)}
  প্রতি সন্তান: {tk(per_ch)} ({elig_children} জন)
{'─'*50}
ইনক্রিমেন্ট projection ({fp_incpct}%/বছর):"""
    for yr in [1,5,10,20]:
        fm=monthly*((1+fp_incpct/100)**(yr-1))
        rep+=f"\n  {yr} বছর পর: {tk(fm)}"
    rep+=f"""
{'─'*50}
এককালীন: আনুতোষিক {tk(gratuity)} + জিপিএফ {tk(gpf)} + অনুদান {tk(grant)} + ১৮মাস {tk(m18)}
মোট এককালীন: {tk(lump)} ({words(lump)})
"""
    st.download_button("⬇️ সম্পূর্ণ রিপোর্ট সেইভ/প্রিন্ট",data=rep.encode("utf-8"),
        file_name=f"family_pension_{datetime.now().strftime('%Y%m%d')}.txt",use_container_width=True)

    st.markdown("""<div style='background:#3d1a1a;border-left:4px solid #f44336;padding:.6rem 1rem;border-radius:6px;margin-top:1rem;font-size:.82rem'>
    ⚠️ ব্যাংকভেদে নিয়ম ভিন্ন (CPF বনাম GPF+পেনশন)। সঠিক পরিমাণ ব্যাংকের HR থেকে নিশ্চিত করুন।</div>""",unsafe_allow_html=True)

# ════════════════════════════════════════════════════════════════
#  TAB 5 — STATEMENT AI
# ════════════════════════════════════════════════════════════════
with t5:
    st.markdown("### 📄 ব্যাংক স্টেটমেন্ট AI বিশ্লেষণ")
    c1,c2=st.columns([1,2])
    with c1:
        up=st.file_uploader("স্টেটমেন্ট আপলোড",type=["pdf","png","jpg","jpeg","txt"],
            accept_multiple_files=True,key="su",label_visibility="collapsed")
        if up:
            new=[f for f in up if f.name not in st.session_state.files]
            if new:
                with st.spinner(f"{len(new)}টি ফাইল পড়া হচ্ছে..."):
                    for uf in new: st.session_state.files[uf.name]=process_file(uf)
                st.success(f"✅ {len(new)}টি লোড!"); st.rerun()
        if st.session_state.files:
            for n,d in st.session_state.files.items():
                st.caption(f"📄 {n[:24]} — {len(d.get('text',''))} অক্ষর")
            st.markdown("**⚡ দ্রুত প্রশ্ন:**")
            for q in ["মোট ব্যালেন্স কত?","সব লেনদেনের সারসংক্ষেপ","সুদ কত পেয়েছি?","সবচেয়ে বড় লেনদেন"]:
                if st.button(q,key=f"sq_{q[:8]}",use_container_width=True):
                    st.session_state.chat.append({"role":"user","content":q})
                    with st.spinner("..."):
                        a=llm(f"{_ctx()}\n\n{q}",system="বাংলাদেশের ব্যাংকিং বিশেষজ্ঞ। স্টেটমেন্ট থেকে বাংলায় উত্তর দাও।")
                    st.session_state.chat.append({"role":"assistant","content":a}); st.rerun()
    with c2:
        box=st.container(height=400)
        with box:
            if not st.session_state.chat:
                st.caption("ফাইল আপলোড করে প্রশ্ন করুন")
            for m in st.session_state.chat:
                cls="msg-user" if m["role"]=="user" else "msg-ai"
                lbl="আপনি" if m["role"]=="user" else "💰 AI"
                col="#b0b0b0" if m["role"]=="user" else "#f0a500"
                st.markdown(f"<div class='{cls}'><small style='color:{col}'>{lbl}</small><br><div style='white-space:pre-wrap'>{m['content']}</div></div>",unsafe_allow_html=True)
        with st.form("sf",clear_on_submit=True):
            q=st.text_area("প্রশ্ন",height=70,key="sq_in",placeholder="যেমন: গত মাসে কত জমা হয়েছে?")
            cc1,cc2=st.columns(2)
            with cc1: snd=st.form_submit_button("📨 পাঠান",type="primary",use_container_width=True)
            with cc2: clr=st.form_submit_button("🗑️ মুছুন",use_container_width=True)
        if snd and q.strip():
            st.session_state.chat.append({"role":"user","content":q})
            with st.spinner("..."):
                a=llm(f"{_ctx()}\n\n{q}",system="বাংলাদেশের ব্যাংকিং বিশেষজ্ঞ। বাংলায় উত্তর দাও।")
            st.session_state.chat.append({"role":"assistant","content":a}); st.rerun()
        if clr: st.session_state.chat=[]; st.rerun()
        if len(st.session_state.chat)>1:
            txt="\n\n".join(f"{'প্রশ্ন' if m['role']=='user' else 'উত্তর'}: {m['content']}" for m in st.session_state.chat)
            st.download_button("⬇️ চ্যাট সেইভ",data=txt.encode("utf-8"),file_name=f"chat_{datetime.now().strftime('%Y%m%d')}.txt")

# ════════════════════════════════════════════════════════════════
#  TAB 6 — CHATBOT
# ════════════════════════════════════════════════════════════════
with t6:
    st.markdown("### 💬 AI আর্থিক সহায়ক")
    SYS="তুমি বাংলাদেশের আর্থিক বিশেষজ্ঞ। ৯ম বেতন স্কেল, সোনালী ব্যাংক, DPS, FDR, পেনশন, পারিবারিক পেনশন, লোন বিশেষজ্ঞ। বাংলায় উত্তর দাও, হিসাব করে দাও।"
    box=st.container(height=400)
    with box:
        if not st.session_state.gchat: st.caption("যেকোনো আর্থিক প্রশ্ন করুন")
        for m in st.session_state.gchat:
            cls="msg-user" if m["role"]=="user" else "msg-ai"
            lbl="আপনি" if m["role"]=="user" else "💰 AI"
            col="#b0b0b0" if m["role"]=="user" else "#f0a500"
            st.markdown(f"<div class='{cls}'><small style='color:{col}'>{lbl}</small><br><div style='white-space:pre-wrap'>{m['content']}</div></div>",unsafe_allow_html=True)
    st.markdown("**⚡ দ্রুত প্রশ্ন:**")
    gqs=["৯ম স্কেলে গ্রেড ১০-এর বেতন কত?","৫ লাখ লোনে মাসিক কিস্তি কত?",
        "১০ বছরের DPS-এ কত লাভ?","পারিবারিক পেনশনে স্ত্রী কতদিন পাবেন?"]
    gc=st.columns(2)
    for i,q in enumerate(gqs):
        with gc[i%2]:
            if st.button(q[:35]+"...",key=f"gq{i}",use_container_width=True):
                st.session_state.gchat.append({"role":"user","content":q})
                with st.spinner("..."): a=llm(q,system=SYS)
                st.session_state.gchat.append({"role":"assistant","content":a}); st.rerun()
    with st.form("gf",clear_on_submit=True):
        q=st.text_area("প্রশ্ন",height=70,key="gq_in",placeholder="যেমন: ৫ লাখ ৩ বছর FDR-এ কত পাব?")
        cc1,cc2=st.columns(2)
        with cc1: gs=st.form_submit_button("📨 পাঠান",type="primary",use_container_width=True)
        with cc2: gc2_=st.form_submit_button("🗑️ মুছুন",use_container_width=True)
    if gs and q.strip():
        st.session_state.gchat.append({"role":"user","content":q})
        with st.spinner("..."): a=llm(q,system=SYS)
        st.session_state.gchat.append({"role":"assistant","content":a}); st.rerun()
    if gc2_: st.session_state.gchat=[]; st.rerun()

# ════════════════════════════════════════════════════════════════
#  TAB 9 — বার্ষিক আয় ও কর
# ════════════════════════════════════════════════════════════════
with t9:
    st.markdown("### 💵 বার্ষিক আয়, উৎসব ভাতা, GPF ও আয়কর")

    sub_inc, sub_tax, sub_gpf = st.tabs(["📅 বার্ষিক আয়","📑 আয়কর","💰 GPF/CPF"])

    # ── বার্ষিক আয় সারসংক্ষেপ ──
    with sub_inc:
        ic1,ic2=st.columns(2)
        with ic1:
            st.markdown("#### ইনপুট")
            y_basic=st.number_input("মূল বেতন (Basic) ৳",value=35040,step=500,key="y_basic")
            y_net_monthly=st.number_input("মাসিক হাতে বেতন (Net) ৳",value=49000,step=500,key="y_net",
                help="বেতন ট্যাব থেকে নিন")
            y_festival=st.number_input("উৎসব বোনাস সংখ্যা/বছর",value=2,min_value=0,max_value=4,key="y_fest")
            y_baishakhi=st.number_input("বৈশাখী ভাতা (% of basic)",value=20,key="y_bai")
        with ic2:
            st.markdown("#### বার্ষিক হিসাব")
            annual_salary=y_net_monthly*12
            festival_total=y_basic*y_festival
            baishakhi=y_basic*y_baishakhi/100
            year_total=annual_salary+festival_total+baishakhi
            st.markdown(f"""<div class='result-box' style='text-align:center'>
            <div class='label'>বছরে মোট হাতে</div><div class='big-num'>{tk(year_total)}</div>
            <div class='words'>{words(year_total)} মাত্র</div></div>""",unsafe_allow_html=True)
            st.markdown(f"""<div class='card'><div class='card-title'>বিস্তারিত</div>
            <div class='row'><span class='label'>১২ মাস বেতন</span><span class='val'>{tk(annual_salary)}</span></div>
            <div class='row'><span class='label'>উৎসব বোনাস ({y_festival}টা)</span><span class='val green'>{tk(festival_total)}</span></div>
            <div class='row'><span class='label'>বৈশাখী ভাতা ({y_baishakhi}%)</span><span class='val green'>{tk(baishakhi)}</span></div>
            <div class='row' style='border-top:2px solid #f0a500'><span class='label' style='font-weight:700'>বছরে সর্বমোট</span><span class='val yellow'>{tk(year_total)}</span></div>
            <div class='row'><span class='label'>মাসিক গড়</span><span class='val'>{tk(year_total/12)}</span></div>
            </div>""",unsafe_allow_html=True)

    # ── আয়কর ──
    with sub_tax:
        tc1,tc2=st.columns(2)
        with tc1:
            st.markdown("#### করযোগ্য আয়")
            t_basic=st.number_input("মূল বেতন (Basic) মাসিক ৳",value=35040,step=500,key="t_basic")
            t_annual_basic=t_basic*12
            st.caption(f"বার্ষিক মূল বেতন: ৳{t_annual_basic:,} (করযোগ্য আয়ের ভিত্তি)")
            t_other=st.number_input("অন্যান্য করযোগ্য আয় (বার্ষিক) ৳",value=0,step=1000,key="t_other",
                help="বাড়ি ভাড়া, ব্যবসা ইত্যাদি (যদি থাকে)")
            t_cat=st.selectbox("করদাতার ধরন",
                ["সাধারণ","নারী/প্রবীণ (৬৫+)","প্রতিবন্ধী","মুক্তিযোদ্ধা"],key="t_cat")
            t_city=st.selectbox("এলাকা",["ঢাকা/চট্টগ্রাম সিটি","অন্য সিটি","জেলা/উপজেলা"],key="t_city")
            t_inv=st.number_input("বার্ষিক বিনিয়োগ (DPS/সঞ্চয়পত্র/বীমা) ৳",value=60000,step=5000,key="t_inv",
                help="রেয়াত পাবেন ১৫%")
        with tc2:
            taxable=t_annual_basic+t_other
            r=income_tax(taxable,t_cat,t_inv,t_city)
            st.markdown(f"""<div class='result-box' style='text-align:center'>
            <div class='label'>প্রদেয় আয়কর (বার্ষিক)</div><div class='big-num'>{tk(r['net_tax'])}</div>
            <div class='words'>{words(r['net_tax'])} মাত্র</div></div>""",unsafe_allow_html=True)
            slab_html=""
            for amt,rt,t in r['breakdown']:
                slab_html+=f"<div class='row'><span class='label'>৳{amt:,.0f} এর {rt}%</span><span class='val'>{tk(t)}</span></div>"
            st.markdown(f"""<div class='card'><div class='card-title'>স্ল্যাব ভিত্তিক কর</div>
            <div class='row'><span class='label'>করযোগ্য আয়</span><span class='val'>{tk(taxable)}</span></div>
            <div class='row'><span class='label'>করমুক্ত সীমা</span><span class='val green'>{tk(r['exempt'])}</span></div>
            {slab_html}
            <div class='row'><span class='label'>মোট কর (রেয়াতের আগে)</span><span class='val'>{tk(r['gross_tax'])}</span></div>
            <div class='row'><span class='label'>বিনিয়োগ রেয়াত (১৫%)</span><span class='val green'>−{tk(r['rebate'])}</span></div>
            <div class='row' style='border-top:2px solid #f0a500'><span class='label' style='font-weight:700'>প্রদেয় কর</span><span class='val yellow'>{tk(r['net_tax'])}</span></div>
            <div class='row'><span class='label'>মাসিক উৎসে কর্তন (আনুমানিক)</span><span class='val red'>{tk(r['net_tax']/12)}</span></div>
            </div>""",unsafe_allow_html=True)
            st.caption(f"ℹ️ ন্যূনতম কর ৳{r['min_tax']:,} (আয় করমুক্ত সীমার বেশি হলে প্রযোজ্য)")

    # ── GPF/CPF ──
    with sub_gpf:
        gc1,gc2=st.columns(2)
        with gc1:
            st.markdown("#### GPF/CPF জমা")
            g_monthly=st.number_input("মাসিক জমা (Basic এর %) — সরাসরি টাকা",value=3504,step=100,key="g_monthly",
                help="সাধারণত বেসিকের ১০%")
            g_years=st.number_input("আর কত বছর জমা দেবেন",value=20,min_value=1,max_value=40,key="g_years")
            g_rate=st.number_input("GPF সুদের হার (%)",value=13.0,step=0.5,key="g_rate")
            g_existing=st.number_input("বর্তমান জমা ব্যালেন্স ৳",value=0,step=10000,key="g_exist")
        with gc2:
            gm=gpf_maturity(g_monthly,g_years,g_rate)
            existing_grown=g_existing*((1+g_rate/100)**g_years)
            total_fv=gm['fv']+existing_grown
            st.markdown(f"""<div class='result-box' style='text-align:center'>
            <div class='label'>মেয়াদান্তে মোট GPF</div><div class='big-num'>{tk(total_fv)}</div>
            <div class='words'>{words(total_fv)} মাত্র</div></div>""",unsafe_allow_html=True)
            st.markdown(f"""<div class='card'><div class='card-title'>বিস্তারিত</div>
            <div class='row'><span class='label'>মাসিক জমা</span><span class='val'>{tk(g_monthly)}</span></div>
            <div class='row'><span class='label'>মোট জমা ({g_years} বছর)</span><span class='val'>{tk(gm['deposit'])}</span></div>
            <div class='row'><span class='label'>নতুন জমার সুদ</span><span class='val green'>{tk(gm['interest'])}</span></div>
            <div class='row'><span class='label'>বর্তমান ব্যালেন্স + সুদ</span><span class='val green'>{tk(existing_grown)}</span></div>
            <div class='row' style='border-top:2px solid #f0a500'><span class='label' style='font-weight:700'>মেয়াদান্তে মোট</span><span class='val yellow'>{tk(total_fv)}</span></div>
            </div>""",unsafe_allow_html=True)


# ════════════════════════════════════════════════════════════════
#  TAB 10 — আর্থিক টুলস
# ════════════════════════════════════════════════════════════════
with t10:
    st.markdown("### 🧮 আর্থিক টুলস")
    tool=st.selectbox("টুল বেছে নিন",
        ["🏆 অবসর প্ল্যানার","🏖️ ছুটি নগদায়ন","🏠 লোন প্রি-পেমেন্ট","💳 একাধিক লোন একসাথে","🧾 EMI vs সঞ্চয়","🎯 সঞ্চয় লক্ষ্য","📊 মাসিক বাজেট","📈 ১০ বছরের প্রজেকশন"],
        key="tool_sel")

    # ── ছুটি নগদায়ন ──
    if tool=="🏖️ ছুটি নগদায়ন":
        lc1,lc2=st.columns(2)
        with lc1:
            le_basic=st.number_input("শেষ মূল বেতন (Basic) ৳",value=35040,step=500,key="le_basic")
            le_months=st.number_input("অর্জিত ছুটি (মাস, সর্বোচ্চ ১৮)",value=18,min_value=0,max_value=18,key="le_mo")
        with lc2:
            # ছুটি নগদায়ন = (বেসিক + মহার্ঘ ভাতা) × মাস; এখানে বেসিক ভিত্তিক
            le_amount=le_basic*le_months
            st.markdown(f"""<div class='result-box' style='text-align:center'>
            <div class='label'>ছুটি নগদায়ন (এককালীন)</div><div class='big-num'>{tk(le_amount)}</div>
            <div class='words'>{words(le_amount)} মাত্র</div></div>""",unsafe_allow_html=True)
            st.markdown(f"""<div class='card'>
            <div class='row'><span class='label'>শেষ বেসিক</span><span class='val'>{tk(le_basic)}</span></div>
            <div class='row'><span class='label'>অর্জিত ছুটি</span><span class='val'>{le_months} মাস</span></div>
            <div class='row' style='border-top:2px solid #f0a500'><span class='label' style='font-weight:700'>মোট</span><span class='val yellow'>{tk(le_amount)}</span></div>
            </div>""",unsafe_allow_html=True)
            st.caption("ℹ️ অবসরে সর্বোচ্চ ১৮ মাসের ছুটি নগদায়ন করা যায় (মূল বেতন ভিত্তিক)।")

    # ── লোন প্রি-পেমেন্ট ──
    elif tool=="🏠 লোন প্রি-পেমেন্ট":
        pp1,pp2=st.columns(2)
        with pp1:
            pp_principal=st.number_input("লোনের পরিমাণ ৳",value=500000,step=10000,key="pp_p")
            pp_rate=st.number_input("সুদের হার (%)",value=9.0,step=0.25,key="pp_r")
            pp_tenure=st.number_input("মূল মেয়াদ (মাস)",value=60,min_value=1,key="pp_t")
            pp_extra=st.number_input("মাসে অতিরিক্ত পরিশোধ ৳",value=5000,step=1000,key="pp_e")
        with pp2:
            mr=pp_rate/12/100
            emi=pp_principal*(mr*(1+mr)**pp_tenure)/((1+mr)**pp_tenure-1) if mr>0 else pp_principal/pp_tenure
            # স্বাভাবিক
            normal_total=emi*pp_tenure
            normal_interest=normal_total-pp_principal
            # অতিরিক্ত সহ
            bal=pp_principal; months=0; paid_int=0
            while bal>0 and months<600:
                i=bal*mr; pay=emi+pp_extra
                principal_pay=pay-i
                if principal_pay>=bal: paid_int+=i; months+=1; break
                bal-=principal_pay; paid_int+=i; months+=1
            new_interest=paid_int
            saved=normal_interest-new_interest
            saved_months=pp_tenure-months
            st.markdown(f"""<div class='result-box' style='text-align:center'>
            <div class='label'>সুদ সাশ্রয়</div><div class='big-num green'>{tk(saved)}</div>
            <div class='words'>{words(abs(saved))} সাশ্রয়</div></div>""",unsafe_allow_html=True)
            st.markdown(f"""<div class='card'>
            <div class='row'><span class='label'>মূল EMI</span><span class='val'>{tk(emi)}</span></div>
            <div class='row'><span class='label'>স্বাভাবিক মোট সুদ</span><span class='val red'>{tk(normal_interest)}</span></div>
            <div class='row'><span class='label'>অতিরিক্ত পরিশোধে মোট সুদ</span><span class='val'>{tk(new_interest)}</span></div>
            <div class='row'><span class='label'>সুদ সাশ্রয়</span><span class='val green'>{tk(saved)}</span></div>
            <div class='row'><span class='label'>মেয়াদ কমলো</span><span class='val green'>{saved_months} মাস ({saved_months//12} বছর {saved_months%12} মাস)</span></div>
            <div class='row' style='border-top:2px solid #4CAF50'><span class='label' style='font-weight:700'>নতুন মেয়াদ</span><span class='val'>{months} মাস</span></div>
            </div>""",unsafe_allow_html=True)

    # ── সঞ্চয় লক্ষ্য ──
    elif tool=="🎯 সঞ্চয় লক্ষ্য":
        sg1,sg2=st.columns(2)
        with sg1:
            sg_target=st.number_input("লক্ষ্য পরিমাণ ৳",value=1000000,step=50000,key="sg_t")
            sg_years=st.number_input("কত বছরে চান",value=5,min_value=1,max_value=40,key="sg_y")
            sg_rate=st.number_input("সুদের হার (%)",value=10.0,step=0.5,key="sg_r")
            sg_existing=st.number_input("বর্তমান সঞ্চয় ৳",value=0,step=10000,key="sg_e")
        with sg2:
            n=sg_years*12; mr=sg_rate/12/100
            fv_existing=sg_existing*((1+mr)**n)
            need_fv=max(0,sg_target-fv_existing)
            monthly_need=need_fv*mr/((1+mr)**n-1) if mr>0 else need_fv/n
            st.markdown(f"""<div class='result-box' style='text-align:center'>
            <div class='label'>মাসে রাখতে হবে</div><div class='big-num'>{tk(monthly_need)}</div>
            <div class='words'>{words(monthly_need)} মাত্র</div></div>""",unsafe_allow_html=True)
            st.markdown(f"""<div class='card'>
            <div class='row'><span class='label'>লক্ষ্য</span><span class='val'>{tk(sg_target)}</span></div>
            <div class='row'><span class='label'>সময়</span><span class='val'>{sg_years} বছর</span></div>
            <div class='row'><span class='label'>বর্তমান সঞ্চয় বাড়বে</span><span class='val green'>{tk(fv_existing)}</span></div>
            <div class='row'><span class='label'>আরও দরকার</span><span class='val'>{tk(need_fv)}</span></div>
            <div class='row' style='border-top:2px solid #f0a500'><span class='label' style='font-weight:700'>মাসিক জমা</span><span class='val yellow'>{tk(monthly_need)}</span></div>
            </div>""",unsafe_allow_html=True)

    # ── মাসিক বাজেট ──
    elif tool=="📊 মাসিক বাজেট":
        bg1,bg2=st.columns(2)
        with bg1:
            st.markdown("#### আয়")
            bg_salary=st.number_input("মাসিক হাতে বেতন ৳",value=49000,step=500,key="bg_sal")
            bg_other=st.number_input("অন্যান্য আয় ৳",value=0,step=500,key="bg_oth")
            st.markdown("#### খরচ")
            bg_house=st.number_input("বাসা ভাড়া ৳",value=12000,step=500,key="bg_house")
            bg_food=st.number_input("খাবার/বাজার ৳",value=15000,step=500,key="bg_food")
            bg_edu=st.number_input("সন্তানের শিক্ষা ৳",value=5000,step=500,key="bg_edu")
            bg_util=st.number_input("বিদ্যুৎ/গ্যাস/পানি/ইন্টারনেট ৳",value=4000,step=500,key="bg_util")
            bg_transport=st.number_input("যাতায়াত ৳",value=3000,step=500,key="bg_tr")
            bg_misc=st.number_input("অন্যান্য খরচ ৳",value=5000,step=500,key="bg_misc")
            bg_savings=st.number_input("DPS/সঞ্চয় ৳",value=5000,step=500,key="bg_sav")
        with bg2:
            income=bg_salary+bg_other
            expense=bg_house+bg_food+bg_edu+bg_util+bg_transport+bg_misc+bg_savings
            balance=income-expense
            color="#4CAF50" if balance>=0 else "#f44336"
            st.markdown(f"""<div class='result-box' style='text-align:center;border-color:{color}'>
            <div class='label'>মাস শেষে {'উদ্বৃত্ত' if balance>=0 else 'ঘাটতি'}</div>
            <div class='big-num' style='color:{color}'>{tk(abs(balance))}</div>
            <div class='words'>{words(abs(balance))} মাত্র</div></div>""",unsafe_allow_html=True)
            st.markdown(f"""<div class='card'>
            <div class='row'><span class='label'>মোট আয়</span><span class='val green'>{tk(income)}</span></div>
            <div class='row'><span class='label'>মোট খরচ</span><span class='val red'>{tk(expense)}</span></div>
            <div class='row'><span class='label'>সঞ্চয় (অন্তর্ভুক্ত)</span><span class='val'>{tk(bg_savings)}</span></div>
            <div class='row' style='border-top:2px solid {color}'><span class='label' style='font-weight:700'>{'উদ্বৃত্ত' if balance>=0 else 'ঘাটতি'}</span><span class='val' style='color:{color}'>{tk(balance)}</span></div>
            <div class='row'><span class='label'>সঞ্চয় হার</span><span class='val'>{(bg_savings/income*100 if income>0 else 0):.1f}%</span></div>
            </div>""",unsafe_allow_html=True)
            st.markdown("**📊 খরচের বিশ্লেষণ**")
            st.bar_chart({"বাসা ভাড়া":bg_house,"খাবার":bg_food,"শিক্ষা":bg_edu,
                "ইউটিলিটি":bg_util,"যাতায়াত":bg_transport,"অন্যান্য":bg_misc,"সঞ্চয়":bg_savings},
                color="#f44336",height=240)

    # ── ১০ বছরের প্রজেকশন ──
    elif tool=="📈 ১০ বছরের প্রজেকশন":
        prj1,prj2=st.columns([1,2])
        with prj1:
            pr_basic=st.number_input("বর্তমান বেসিক ৳",value=35040,step=500,key="pr_basic")
            pr_inc=st.number_input("বার্ষিক ইনক্রিমেন্ট (%)",value=5.0,step=0.5,key="pr_inc")
            pr_hr=st.number_input("বাসা ভাড়া (%)",value=45,key="pr_hr")
            pr_promo_yr=st.number_input("কত বছর পর প্রমোশন (০=নেই)",value=5,min_value=0,max_value=10,key="pr_pr")
            pr_promo_pct=st.number_input("প্রমোশনে বেসিক বৃদ্ধি (%)",value=15,key="pr_pp")
        with prj2:
            rows=""
            basic=pr_basic
            chart_data={}
            for yr in range(1,11):
                if pr_promo_yr>0 and yr==pr_promo_yr:
                    basic=round(basic*(1+pr_promo_pct/100))
                    promo_mark=" 🎖️"
                else:
                    basic=round(basic*(1+pr_inc/100)) if yr>1 else basic
                    promo_mark=""
                hr=basic*pr_hr/100
                gross=basic+hr+1500+1000  # +চিকিৎসা+টিফিন
                chart_data[f"বছর {yr}"]=gross
                rows+=f"""<tr>
                <td style='padding:5px;text-align:center'>বছর {yr}{promo_mark}</td>
                <td style='padding:5px;text-align:right;font-family:monospace'>{tk(basic)}</td>
                <td style='padding:5px;text-align:right;font-family:monospace'>{tk(hr)}</td>
                <td style='padding:5px;text-align:right;font-family:monospace;color:#4CAF50'>{tk(gross)}</td></tr>"""
            st.markdown(f"""<div class='card'>
            <table style='width:100%;border-collapse:collapse;font-size:.84rem'>
            <thead><tr style='background:#0a1628;color:#f0a500'>
            <th style='padding:7px'>সময়</th><th style='padding:7px;text-align:right'>বেসিক</th>
            <th style='padding:7px;text-align:right'>বাসা ভাড়া</th>
            <th style='padding:7px;text-align:right'>মোট আয়</th></tr></thead>
            <tbody>{rows}</tbody></table>
            <small style='color:#b0b0b0'>🎖️ = প্রমোশন বছর · ইনক্রিমেন্ট {pr_inc}%/বছর</small>
            </div>""",unsafe_allow_html=True)
            st.markdown("**📈 মোট আয় বৃদ্ধির গ্রাফ**")
            st.bar_chart(chart_data,color="#f0a500",height=240)

    # ── অবসর প্ল্যানার ──
    elif tool=="🏆 অবসর প্ল্যানার":
        rp1,rp2=st.columns(2)
        with rp1:
            st.markdown("#### অবসরের তথ্য")
            rp_basic=st.number_input("অবসরকালীন শেষ বেসিক ৳",value=80000,step=500,key="rp_basic")
            rp_years=st.number_input("মোট চাকরিকাল (বছর)",value=25,min_value=5,max_value=40,key="rp_years")
            rp_gpf_bal=st.number_input("GPF জমা ব্যালেন্স ৳",value=2000000,step=50000,key="rp_gpf")
            rp_leave=st.number_input("অর্জিত ছুটি (মাস, সর্বোচ্চ ১৮)",value=18,min_value=0,max_value=18,key="rp_leave")
            rp_cf=st.number_input("কমিউটেশন ফ্যাক্টর",value=230,step=5,key="rp_cf")
        with rp2:
            st.markdown("#### অবসরে মোট প্রাপ্তি")
            rate=min(rp_years/25,1.0)*90
            gross_p=rp_basic*rate/100
            monthly_p=gross_p*0.5
            commuted=gross_p*0.5*rp_cf       # আনুতোষিক
            leave_cash=rp_basic*rp_leave     # ছুটি নগদায়ন
            lump_total=commuted+rp_gpf_bal+leave_cash  # এককালীন মোট
            st.markdown(f"""<div class='result-box' style='text-align:center'>
            <div class='label'>অবসরে এককালীন মোট</div><div class='big-num'>{tk(lump_total)}</div>
            <div class='words'>{words(lump_total)} মাত্র</div></div>""",unsafe_allow_html=True)
            st.markdown(f"""<div class='card'><div class='card-title'>এককালীন বিবরণ</div>
            <div class='row'><span class='label'>আনুতোষিক ({rp_cf}×)</span><span class='val green'>{tk(commuted)}</span></div>
            <div class='row'><span class='label'>GPF ব্যালেন্স</span><span class='val green'>{tk(rp_gpf_bal)}</span></div>
            <div class='row'><span class='label'>ছুটি নগদায়ন ({rp_leave} মাস)</span><span class='val green'>{tk(leave_cash)}</span></div>
            <div class='row' style='border-top:2px solid #f0a500'><span class='label' style='font-weight:700'>এককালীন মোট</span><span class='val yellow'>{tk(lump_total)}</span></div>
            </div>""",unsafe_allow_html=True)
            st.markdown(f"""<div class='card'><div class='card-title'>আজীবন মাসিক পেনশন</div>
            <div class='row'><span class='label'>মাসিক পেনশন (৫০%)</span><span class='val green'>{tk(monthly_p)}</span></div>
            <div class='row'><span class='label'>বছরে পেনশন</span><span class='val'>{tk(monthly_p*12)}</span></div>
            <div class='row'><span class='label'>২৫ বছরে পেনশন (৫% বৃদ্ধিসহ)</span><span class='val green'>{tk(sum(monthly_p*(1.05**y)*12 for y in range(25)))}</span></div>
            </div>""",unsafe_allow_html=True)
            grand=lump_total+sum(monthly_p*(1.05**y)*12 for y in range(25))
            st.markdown(f"""<div class='result-box'>
            <div class='row'><span class='label' style='font-weight:700;font-size:1rem'>সর্বমোট জীবদ্দশায় (এককালীন+২৫বছর পেনশন)</span>
            <span class='val yellow' style='font-size:1.1rem'>{tk(grand)}</span></div>
            <div class='words' style='text-align:right'>{words(grand)} মাত্র</div></div>""",unsafe_allow_html=True)
            rep=f"""অবসর প্ল্যান — {datetime.now().strftime('%d/%m/%Y')}
{'='*48}
শেষ বেসিক: {tk(rp_basic)} | চাকরি: {rp_years} বছর
মাসিক পেনশন: {tk(monthly_p)}
আনুতোষিক: {tk(commuted)}
GPF: {tk(rp_gpf_bal)}
ছুটি নগদায়ন: {tk(leave_cash)}
এককালীন মোট: {tk(lump_total)} ({words(lump_total)})
সর্বমোট জীবদ্দশায়: {tk(grand)}
"""
            st.download_button("⬇️ অবসর প্ল্যান সেইভ",data=rep.encode("utf-8"),
                file_name=f"retirement_{datetime.now().strftime('%Y%m%d')}.txt",use_container_width=True)

    # ── একাধিক লোন একসাথে ──
    elif tool=="💳 একাধিক লোন একসাথে":
        st.markdown("#### সব লোন একসাথে — মোট কিস্তি ও কবে শেষ")
        loans=[]
        ml_cols=st.columns(2)
        loan_defs=[("ব্যক্তিগত লোন",300000,9.0,60),("হাউজ বিল্ডিং",1000000,8.0,180),
                   ("কম্পিউটার লোন",50000,10.0,36),("মোটরসাইকেল",80000,10.0,48)]
        for idx,(nm,dp,dr,dt) in enumerate(loan_defs):
            with ml_cols[idx%2]:
                use=st.checkbox(f"{nm}",value=(idx==0),key=f"ml_use{idx}")
                if use:
                    amt=st.number_input(f"{nm} পরিমাণ ৳",value=dp,step=10000,key=f"ml_a{idx}")
                    rt=st.number_input(f"{nm} সুদ %",value=dr,step=0.25,key=f"ml_r{idx}")
                    tn=st.number_input(f"{nm} মেয়াদ (মাস)",value=dt,key=f"ml_t{idx}")
                    mr=rt/12/100
                    emi=amt*(mr*(1+mr)**tn)/((1+mr)**tn-1) if mr>0 else amt/tn
                    loans.append((nm,amt,emi,tn))
        if loans:
            total_emi=sum(l[2] for l in loans)
            max_tn=max(l[3] for l in loans)
            rows=""
            for nm,amt,emi,tn in loans:
                rows+=f"<div class='row'><span class='label'>{nm} ({tn} মাস)</span><span class='val red'>{tk(emi)}/মাস</span></div>"
            st.markdown(f"""<div class='result-box' style='text-align:center'>
            <div class='label'>মোট মাসিক কিস্তি (সব লোন)</div><div class='big-num red'>{tk(total_emi)}</div>
            <div class='words'>{words(total_emi)} মাত্র</div></div>""",unsafe_allow_html=True)
            st.markdown(f"""<div class='card'><div class='card-title'>প্রতিটি লোন</div>{rows}
            <div class='row' style='border-top:2px solid #f44336'><span class='label' style='font-weight:700'>মোট মাসিক</span><span class='val red'>{tk(total_emi)}</span></div>
            <div class='row'><span class='label'>সবচেয়ে দীর্ঘ মেয়াদ</span><span class='val'>{max_tn} মাস ({max_tn//12} বছর)</span></div>
            </div>""",unsafe_allow_html=True)

    # ── EMI vs সঞ্চয় ──
    elif tool=="🧾 EMI vs সঞ্চয়":
        ev1,ev2=st.columns(2)
        with ev1:
            ev_amount=st.number_input("জিনিসের দাম ৳",value=500000,step=10000,key="ev_amt")
            ev_loan_rate=st.number_input("লোনের সুদ (%)",value=9.0,step=0.25,key="ev_lr")
            ev_save_rate=st.number_input("সঞ্চয়ের সুদ (%)",value=10.0,step=0.5,key="ev_sr")
            ev_months=st.number_input("মেয়াদ (মাস)",value=36,key="ev_mo")
        with ev2:
            mr=ev_loan_rate/12/100
            emi=ev_amount*(mr*(1+mr)**ev_months)/((1+mr)**ev_months-1) if mr>0 else ev_amount/ev_months
            loan_cost=emi*ev_months  # লোনে মোট খরচ
            # সঞ্চয়: একই EMI পরিমাণ সঞ্চয় করলে
            sr=ev_save_rate/12/100
            save_fv=emi*((1+sr)**ev_months-1)/sr if sr>0 else emi*ev_months
            diff=save_fv-ev_amount
            st.markdown(f"""<div class='card'><div class='card-title'>🏦 লোনে কিনলে</div>
            <div class='row'><span class='label'>মাসিক EMI</span><span class='val'>{tk(emi)}</span></div>
            <div class='row'><span class='label'>মোট পরিশোধ</span><span class='val red'>{tk(loan_cost)}</span></div>
            <div class='row'><span class='label'>অতিরিক্ত সুদ</span><span class='val red'>{tk(loan_cost-ev_amount)}</span></div>
            </div>""",unsafe_allow_html=True)
            st.markdown(f"""<div class='card' style='border-color:#4CAF50'><div class='card-title' style='color:#4CAF50'>💰 সঞ্চয় করে পরে কিনলে</div>
            <div class='row'><span class='label'>মাসে একই {tk(emi)} সঞ্চয়</span><span class='val'>{ev_months} মাস</span></div>
            <div class='row'><span class='label'>জমা হবে (সুদসহ)</span><span class='val green'>{tk(save_fv)}</span></div>
            <div class='row'><span class='label'>দাম দিয়ে বাকি থাকবে</span><span class='val green'>{tk(diff)}</span></div>
            </div>""",unsafe_allow_html=True)
            st.success(f"💡 সঞ্চয় করে কিনলে ৳{(loan_cost-ev_amount)+diff:,.0f} বেশি লাভ (সুদ বাঁচে + সঞ্চয়ে সুদ পান)")

