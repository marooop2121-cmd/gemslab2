
import streamlit as st
import sqlite3, os, uuid
from datetime import datetime
from PIL import Image
import pandas as pd

DB_PATH = "gems.db"
IMAGES_DIR = "images"
COUNTRIES_CSV = "countries.csv"

def init_db():
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS gems (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            ri_min REAL,
            ri_max REAL,
            sg REAL,
            weight REAL,
            origin TEXT,
            dr_type TEXT,
            color TEXT,
            shape TEXT,
            image_path TEXT,
            created_at TEXT
        )
    """)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_gems_name ON gems(name)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_gems_ri ON gems(ri_min, ri_max)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_gems_sg ON gems(sg)")
    con.commit()
    con.close()

def load_countries():
    try:
        df = pd.read_csv(COUNTRIES_CSV)
        cols = [c for c in df.columns if c.lower() in ("name","name_en","name_ar")]
        opts = []
        for c in cols:
            opts += [str(x) for x in df[c].dropna().tolist()]
        if not opts:
            opts = ["Kuwait","Saudi Arabia","United Arab Emirates","Qatar","Bahrain","Oman","Iraq","Jordan","Lebanon","Egypt","Sri Lanka","India","Pakistan","USA","United Kingdom","France","Germany","Italy","Spain","China","Japan","Thailand","Myanmar","Brazil","Colombia","Tanzania","Madagascar","Mozambique"]
        seen=set(); out=[]
        for x in opts:
            if x not in seen and x.strip():
                out.append(x); seen.add(x)
        return out
    except Exception:
        return ["Kuwait","Saudi Arabia","United Arab Emirates","Qatar","Bahrain","Oman","Iraq","Jordan","Lebanon","Egypt","Sri Lanka","India","Pakistan","USA","United Kingdom","France","Germany","Italy","Spain","China","Japan","Thailand","Myanmar","Brazil","Colombia","Tanzania","Madagascar","Mozambique"]

def save_image(uploaded_file):
    if uploaded_file is None: return None
    os.makedirs(IMAGES_DIR, exist_ok=True)
    fname = f"{uuid.uuid4().hex}.jpg"
    path = os.path.join(IMAGES_DIR, fname)
    image = Image.open(uploaded_file)
    image.save(path, format="JPEG")
    return path

def add_gem(rec):
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute("""
        INSERT INTO gems (name, ri_min, ri_max, sg, weight, origin, dr_type, color, shape, image_path, created_at)
        VALUES (?,?,?,?,?,?,?,?,?,?,?)
    """, (rec["name"], rec["ri_min"], rec["ri_max"], rec["sg"], rec["weight"], rec["origin"], rec["dr_type"], rec["color"], rec["shape"], rec["image_path"], rec["created_at"]))
    con.commit(); con.close()

def search_gems(filters):
    import pandas as pd
    where=[]; params=[]
    if filters.get("name"):
        where.append("LOWER(name) LIKE ?"); params.append(f"%{filters['name'].lower()}%")
    q_ri_min = filters.get("ri_min"); q_ri_max = filters.get("ri_max")
    if q_ri_min is not None and q_ri_max is not None:
        where.append("ri_min IS NOT NULL AND ri_max IS NOT NULL AND NOT (ri_max < ? OR ri_min > ?)")
        params += [q_ri_min, q_ri_max]
    elif q_ri_min is not None:
        where.append("ri_max IS NOT NULL AND ri_max >= ?"); params += [q_ri_min]
    elif q_ri_max is not None:
        where.append("ri_min IS NOT NULL AND ri_min <= ?"); params += [q_ri_max]
    if filters.get("sg") is not None:
        where.append("sg IS NOT NULL AND ABS(sg - ?) <= ?")
        params += [filters["sg"], max(0.02, filters["sg"]*0.02)]
    if filters.get("weight") is not None:
        where.append("weight IS NOT NULL AND weight >= ?"); params += [filters["weight"]]
    if filters.get("origin"):
        where.append("LOWER(origin) LIKE ?"); params.append(f"%{filters['origin'].lower()}%")
    if filters.get("dr_type") and filters["dr_type"] != "any":
        where.append("dr_type = ?"); params.append(filters["dr_type"])
    if filters.get("color"):
        where.append("LOWER(color) LIKE ?"); params.append(f"%{filters['color'].lower()}%")
    if filters.get("shape"):
        where.append("LOWER(shape) LIKE ?"); params.append(f"%{filters['shape'].lower()}%")
    sql = "SELECT id, name, ri_min, ri_max, sg, weight, origin, dr_type, color, shape, image_path, created_at FROM gems"
    if where: sql += " WHERE " + " AND ".join(where)
    sql += " ORDER BY created_at DESC"
    con = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query(sql, con, params=params); con.close()
    return df

st.set_page_config(page_title="Gem Lab Pro — Web", layout="wide", page_icon="💎")
st.markdown("""
<style>
.block-container{padding-top:1rem; padding-bottom:1rem; max-width: 1200px;}
h1,h2,h3{margin:0.3rem 0;}
.stTextInput input, .stNumberInput input{font-size:0.95rem;}
</style>
""", unsafe_allow_html=True)

from datetime import datetime

init_db()
countries = load_countries()

st.title("Gem Lab Pro")
st.caption("نسخة الويب — البحث بالأعلى والإضافة بالأسفل. القاعدة gems.db في نفس المجلد.")

# Search
st.subheader("🔎 البحث")
c1,c2,c3,c4,c5,c6 = st.columns(6)
with c1:
    s_name = st.text_input("اسم الحجر", placeholder="Sapphire")
with c2:
    s_ri_min = st.number_input("RI الأدنى", min_value=0.0, step=0.001, format="%.3f")
with c3:
    s_ri_max = st.number_input("RI الأعلى", min_value=0.0, step=0.001, format="%.3f")
with c4:
    s_sg = st.number_input("SG (تقريبي)", min_value=0.0, step=0.01, format="%.2f")
with c5:
    s_weight = st.number_input("الوزن من (قيراط)", min_value=0.0, step=0.01, format="%.2f")
with c6:
    s_origin = st.selectbox("بلد المنشأ", options=[""] + countries, index=0, placeholder="اختر/ابحث")

c7,c8,c9 = st.columns(3)
with c7:
    s_dr_type = st.selectbox("الانكسار", options=["any","DR (مزدوج)","SR (مفرد)","None","Anomalous"], index=0)
with c8:
    s_color = st.text_input("اللون")
with c9:
    s_shape = st.text_input("الشكل")

if st.button("عرض النتائج", type="primary"):
    filters = {
        "name": s_name.strip() or None,
        "ri_min": s_ri_min if s_ri_min>0 else None,
        "ri_max": s_ri_max if s_ri_max>0 else None,
        "sg": s_sg if s_sg>0 else None,
        "weight": s_weight if s_weight>0 else None,
        "origin": s_origin.strip() or None,
        "dr_type": s_dr_type,
        "color": s_color.strip() or None,
        "shape": s_shape.strip() or None
    }
    df = search_gems(filters)
    st.write(f"عدد النتائج: **{len(df)}**")
    if not df.empty:
        def _thumb(path):
            return f"![img]({path})" if isinstance(path, str) and path else ""
        show = df.copy()
        show["الصورة"] = show["image_path"].apply(_thumb)
        show = show[["id","name","ri_min","ri_max","sg","weight","origin","dr_type","color","shape","الصورة","created_at"]]
        show = show.rename(columns={"id":"ID","name":"الاسم","ri_min":"RI أدنى","ri_max":"RI أعلى","sg":"SG","weight":"الوزن","origin":"المنشأ","dr_type":"انكسار","color":"اللون","shape":"الشكل","created_at":"التاريخ"})
        st.dataframe(show, use_container_width=True, hide_index=True)
        st.download_button("تنزيل CSV", data=df.to_csv(index=False).encode("utf-8"), file_name="results.csv", mime="text/csv")
    else:
        st.info("لا توجد نتائج.")

st.markdown("---")

# Add
st.subheader("➕ إضافة حجر جديد")
colA,colB,colC,colD = st.columns(4)
with colA: name = st.text_input("اسم الحجر", placeholder="Stone 1 ...")
with colB: ri_min = st.number_input("RI الأدنى", min_value=0.0, step=0.001, format="%.3f", key="add_rimin")
with colC: ri_max = st.number_input("RI الأعلى", min_value=0.0, step=0.001, format="%.3f", key="add_rimax")
with colD: sg = st.number_input("SG (قيمة واحدة)", min_value=0.0, step=0.01, format="%.2f", key="add_sg")

colE,colF,colG,colH = st.columns(4)
with colE: weight = st.number_input("الوزن (قيراط)", min_value=0.0, step=0.01, format="%.2f")
with colF: origin = st.selectbox("المنشأ", options=countries, index=0, key="add_origin")
with colG: dr_type = st.selectbox("الانكسار", options=["DR (مزدوج)","SR (مفرد)","None","Anomalous"], index=0, key="add_dr")
with colH: color = st.text_input("اللون", key="add_color")

colI,colJ = st.columns(2)
with colI: shape = st.text_input("الشكل", key="add_shape")
with colJ:
    open_cam = st.checkbox("فتح الكاميرا")
    uploaded_image = st.camera_input("التقاط صورة", help="التقط صورة للحجر", key="cam") if open_cam else None

if st.button("حفظ", type="primary"):
    # auto name
    _name = name.strip()
    if _name == "":
        con = sqlite3.connect(DB_PATH); cur = con.cursor()
        cur.execute("SELECT COUNT(*) FROM gems"); n = cur.fetchone()[0] + 1
        con.close(); _name = f"Stone {n}"
    if ri_min and ri_max and ri_min>ri_max:
        st.error("RI الأدنى يجب أن يكون أصغر من RI الأعلى.")
    else:
        image_path = None
        if uploaded_image is not None:
            os.makedirs("images", exist_ok=True)
            filename = f"{uuid.uuid4().hex}.jpg"
            path = os.path.join("images", filename)
            from PIL import Image
            Image.open(uploaded_image).save(path, format="JPEG")
            image_path = path
        rec = {
            "name": _name,
            "ri_min": float(ri_min) if ri_min>0 else None,
            "ri_max": float(ri_max) if ri_max>0 else None,
            "sg": float(sg) if sg>0 else None,
            "weight": float(weight) if weight>0 else None,
            "origin": origin,
            "dr_type": dr_type,
            "color": color.strip() or None,
            "shape": shape.strip() or None,
            "image_path": image_path,
            "created_at": datetime.utcnow().isoformat()
        }
        add_gem(rec)
        st.success(f"تم حفظ **{_name}** ✅")
        if image_path: st.image(image_path, caption="الصورة المحفوظة", use_container_width=True)

st.caption("💾 قاعدة البيانات: gems.db — مجلد التطبيق نفسه")
