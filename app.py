"""
نظام مبيعات شركة موبيلات - Dashboard + إدخال بيانات + قاعدة بيانات SQLite

التثبيت:
    pip install streamlit pandas plotly

التشغيل:
    streamlit run app.py
"""

import random
import sqlite3
from datetime import date, timedelta

import pandas as pd
import plotly.express as px
import streamlit as st

DB_PATH = "mobile_store.db"

# ----------------------------------------------------------------------------
# كتالوج المنتجات: الماركة -> [(الموديل, سعر البيع, التكلفة)] بالجنيه المصري
# ----------------------------------------------------------------------------
CATALOG = {
    "Samsung": [("Galaxy A15", 7500, 6300), ("Galaxy A35", 12500, 10800),
                ("Galaxy S24", 38000, 33500), ("Galaxy S24 Ultra", 65000, 58000)],
    "Apple": [("iPhone 13", 32000, 28500), ("iPhone 15", 48000, 43000),
              ("iPhone 15 Pro Max", 85000, 77000)],
    "Xiaomi": [("Redmi 13C", 5500, 4700), ("Redmi Note 13", 9500, 8200),
               ("Xiaomi 14", 40000, 35000)],
    "Oppo": [("Oppo A38", 6500, 5600), ("Reno 11F", 14500, 12500)],
    "Realme": [("Realme C55", 6000, 5100), ("Realme 12 Pro", 16500, 14200)],
    "Infinix": [("Hot 40i", 4800, 4100), ("Note 40", 9000, 7800)],
    "Honor": [("Honor X7b", 8000, 6900)],
}
BRAND_WEIGHTS = {"Samsung": 28, "Apple": 14, "Xiaomi": 20, "Oppo": 11,
                 "Realme": 9, "Infinix": 13, "Honor": 5}
BRANCHES = ["القاهرة", "الجيزة", "الإسكندرية", "المنصورة", "الزقازيق", "أسيوط"]
PAYMENTS = ["كاش", "فيزا", "تقسيط"]
SALESPEOPLE = ["أحمد", "محمود", "سارة", "منى", "كريم", "هبة", "يوسف", "نورا"]
FIRST = ["محمد", "أحمد", "علي", "حسن", "ياسر", "مصطفى", "إيمان", "دينا", "رنا", "خالد"]
LAST = ["السيد", "عبدالله", "إبراهيم", "فؤاد", "سعيد", "منصور", "حمدي", "الشريف"]

COLUMNS = ["sale_date", "branch", "brand", "model", "quantity", "unit_price",
           "unit_cost", "discount_pct", "payment_method", "customer_name",
           "salesperson", "rating"]


# ----------------------------------------------------------------------------
# قاعدة البيانات
# ----------------------------------------------------------------------------
def get_conn():
    return sqlite3.connect(DB_PATH)


def init_db():
    with get_conn() as con:
        con.execute(
            """CREATE TABLE IF NOT EXISTS sales (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sale_date TEXT NOT NULL,
                branch TEXT NOT NULL,
                brand TEXT NOT NULL,
                model TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                unit_price REAL NOT NULL,
                unit_cost REAL NOT NULL,
                discount_pct REAL NOT NULL DEFAULT 0,
                payment_method TEXT NOT NULL,
                customer_name TEXT,
                salesperson TEXT,
                rating INTEGER
            )"""
        )
        count = con.execute("SELECT COUNT(*) FROM sales").fetchone()[0]
    if count == 0:
        seed_db()


def seed_db(n=2500):
    """توليد داتا ست تجريبية واقعية لو القاعدة فاضية."""
    random.seed(42)
    brands = list(BRAND_WEIGHTS)
    weights = list(BRAND_WEIGHTS.values())
    today = date.today()
    rows = []
    for _ in range(n):
        brand = random.choices(brands, weights)[0]
        model, price, cost = random.choice(CATALOG[brand])
        d = today - timedelta(days=int(random.triangular(0, 540, 60)))
        # موسم الأعياد والجمعة البيضاء: مبيعات أعلى
        qty = random.choices([1, 2, 3, 4], [70, 20, 7, 3])[0]
        disc = random.choice([0, 0, 0, 5, 5, 10, 15]) + (5 if d.month in (11, 12) else 0)
        rows.append((
            d.isoformat(), random.choices(BRANCHES, [26, 20, 18, 14, 12, 10])[0],
            brand, model, qty, price, cost, disc,
            random.choices(PAYMENTS, [45, 25, 30])[0],
            f"{random.choice(FIRST)} {random.choice(LAST)}",
            random.choice(SALESPEOPLE),
            random.choices([1, 2, 3, 4, 5], [3, 5, 15, 42, 35])[0],
        ))
    with get_conn() as con:
        con.executemany(
            f"INSERT INTO sales ({','.join(COLUMNS)}) VALUES ({','.join('?' * len(COLUMNS))})",
            rows,
        )


def insert_sale(row: dict):
    with get_conn() as con:
        con.execute(
            f"INSERT INTO sales ({','.join(COLUMNS)}) VALUES ({','.join('?' * len(COLUMNS))})",
            [row[c] for c in COLUMNS],
        )


def delete_sales(ids):
    with get_conn() as con:
        con.executemany("DELETE FROM sales WHERE id = ?", [(int(i),) for i in ids])


def load_df() -> pd.DataFrame:
    with get_conn() as con:
        df = pd.read_sql_query("SELECT * FROM sales", con)
    if df.empty:
        return df
    df["sale_date"] = pd.to_datetime(df["sale_date"])
    df["revenue"] = df["quantity"] * df["unit_price"] * (1 - df["discount_pct"] / 100)
    df["profit"] = df["revenue"] - df["quantity"] * df["unit_cost"]
    df["month"] = df["sale_date"].dt.to_period("M").dt.to_timestamp()
    return df


def egp(x: float) -> str:
    return f"{x:,.0f} ج.م"


# ----------------------------------------------------------------------------
# الواجهة
# ----------------------------------------------------------------------------
st.set_page_config(page_title="نظام مبيعات الموبيلات", page_icon="📱", layout="wide")
st.markdown(
    """<style>
    .stApp {direction: rtl;}
    [data-testid="stSidebar"] {direction: rtl;}
    h1, h2, h3, p, label, .stMarkdown {text-align: right;}
    [data-testid="stMetric"] {background: rgba(128,128,128,.08);
        padding: 12px 16px; border-radius: 12px;}
    </style>""",
    unsafe_allow_html=True,
)

init_db()
df_all = load_df()

st.title("📱 نظام إدارة مبيعات الموبيلات")
tab_dash, tab_add, tab_data = st.tabs(["📊 لوحة التحكم", "➕ إدخال بيع جديد", "🗂️ البيانات"])

# ------------------------------- Dashboard ----------------------------------
with tab_dash:
    if df_all.empty:
        st.info("مفيش بيانات لسه. ضيف أول عملية بيع من تبويب الإدخال.")
    else:
        with st.sidebar:
            st.header("🔎 الفلاتر")
            dmin, dmax = df_all["sale_date"].min().date(), df_all["sale_date"].max().date()
            period = st.date_input("الفترة", (dmin, dmax), min_value=dmin, max_value=dmax)
            sel_branch = st.multiselect("الفرع", BRANCHES, default=BRANCHES)
            sel_brand = st.multiselect("الماركة", list(CATALOG), default=list(CATALOG))

        df = df_all.copy()
        if isinstance(period, tuple) and len(period) == 2:
            df = df[(df["sale_date"].dt.date >= period[0]) & (df["sale_date"].dt.date <= period[1])]
        df = df[df["branch"].isin(sel_branch) & df["brand"].isin(sel_brand)]

        if df.empty:
            st.warning("مفيش بيانات بالفلاتر دي.")
        else:
            k1, k2, k3, k4, k5 = st.columns(5)
            k1.metric("إجمالي الإيرادات", egp(df["revenue"].sum()))
            k2.metric("إجمالي الربح", egp(df["profit"].sum()))
            k3.metric("هامش الربح", f"{df['profit'].sum() / df['revenue'].sum() * 100:.1f}%")
            k4.metric("عدد الأجهزة المباعة", f"{int(df['quantity'].sum()):,}")
            k5.metric("متوسط تقييم العملاء", f"{df['rating'].mean():.2f} ⭐")

            st.divider()
            c1, c2 = st.columns([3, 2])
            monthly = df.groupby("month", as_index=False)[["revenue", "profit"]].sum()
            fig = px.line(monthly, x="month", y=["revenue", "profit"], markers=True,
                          title="الإيرادات والأرباح شهريًا",
                          labels={"value": "ج.م", "month": "الشهر", "variable": ""})
            c1.plotly_chart(fig, use_container_width=True)

            by_brand = df.groupby("brand", as_index=False)["revenue"].sum().sort_values("revenue", ascending=False)
            fig = px.bar(by_brand, x="brand", y="revenue", color="brand",
                         title="الإيرادات حسب الماركة", labels={"revenue": "ج.م", "brand": ""})
            fig.update_layout(showlegend=False)
            c2.plotly_chart(fig, use_container_width=True)

            c3, c4, c5 = st.columns(3)
            by_branch = df.groupby("branch", as_index=False)["revenue"].sum()
            c3.plotly_chart(px.pie(by_branch, names="branch", values="revenue", hole=0.45,
                                   title="توزيع الإيرادات على الفروع"), use_container_width=True)

            by_pay = df.groupby("payment_method", as_index=False)["revenue"].sum()
            c4.plotly_chart(px.pie(by_pay, names="payment_method", values="revenue", hole=0.45,
                                   title="طرق الدفع"), use_container_width=True)

            top = (df.groupby("model", as_index=False)["quantity"].sum()
                   .sort_values("quantity", ascending=True).tail(10))
            c5.plotly_chart(px.bar(top, x="quantity", y="model", orientation="h",
                                   title="أكتر 10 موديلات مبيعًا",
                                   labels={"quantity": "الكمية", "model": ""}),
                            use_container_width=True)

            c6, c7 = st.columns(2)
            sp = (df.groupby("salesperson", as_index=False)["revenue"].sum()
                  .sort_values("revenue", ascending=False))
            c6.plotly_chart(px.bar(sp, x="salesperson", y="revenue",
                                   title="أداء مندوبي المبيعات",
                                   labels={"revenue": "ج.م", "salesperson": ""}),
                            use_container_width=True)

            heat = df.groupby(["branch", "brand"], as_index=False)["profit"].sum()
            heat = heat.pivot(index="branch", columns="brand", values="profit").fillna(0)
            c7.plotly_chart(px.imshow(heat, aspect="auto", color_continuous_scale="Blues",
                                      title="الربح: الفرع × الماركة"),
                            use_container_width=True)

# ------------------------------ إدخال بيع جديد -------------------------------
with tab_add:
    st.subheader("تسجيل عملية بيع جديدة")
    col_a, col_b = st.columns(2)
    with col_a:
        s_date = st.date_input("تاريخ البيع", date.today(), key="s_date")
        branch = st.selectbox("الفرع", BRANCHES, key="s_branch")
        brand = st.selectbox("الماركة", list(CATALOG), key="s_brand")
        models = {m: (p, c) for m, p, c in CATALOG[brand]}
        model = st.selectbox("الموديل", list(models), key=f"s_model_{brand}")
        qty = st.number_input("الكمية", min_value=1, max_value=100, value=1, key="s_qty")
    with col_b:
        default_price, default_cost = models[model]
        price = st.number_input("سعر الوحدة (ج.م)", min_value=0.0, value=float(default_price),
                                step=100.0, key=f"s_price_{model}")
        cost = st.number_input("تكلفة الوحدة (ج.م)", min_value=0.0, value=float(default_cost),
                               step=100.0, key=f"s_cost_{model}")
        disc = st.slider("الخصم %", 0, 50, 0, key="s_disc")
        pay = st.selectbox("طريقة الدفع", PAYMENTS, key="s_pay")
        cust = st.text_input("اسم العميل", key="s_cust")
        seller = st.selectbox("المندوب", SALESPEOPLE, key="s_seller")
        rating = st.slider("تقييم العميل", 1, 5, 5, key="s_rating")

    total = qty * price * (1 - disc / 100)
    st.info(f"إجمالي الفاتورة: **{egp(total)}** | الربح المتوقع: **{egp(total - qty * cost)}**")

    if st.button("💾 حفظ في السيستم", type="primary"):
        if not cust.strip():
            st.error("من فضلك اكتب اسم العميل.")
        else:
            insert_sale({
                "sale_date": s_date.isoformat(), "branch": branch, "brand": brand,
                "model": model, "quantity": int(qty), "unit_price": price,
                "unit_cost": cost, "discount_pct": disc, "payment_method": pay,
                "customer_name": cust.strip(), "salesperson": seller, "rating": rating,
            })
            st.success("تم حفظ العملية ✅ — هتظهر في الداشبورد بعد التحديث.")
            st.rerun()

# --------------------------------- البيانات ----------------------------------
with tab_data:
    st.subheader("كل المبيعات")
    if df_all.empty:
        st.info("مفيش بيانات.")
    else:
        view = df_all.sort_values("id", ascending=False).drop(columns=["month"])
        view["sale_date"] = view["sale_date"].dt.date
        st.dataframe(view, use_container_width=True, hide_index=True, height=420)
        st.download_button("⬇️ تحميل CSV", view.to_csv(index=False).encode("utf-8-sig"),
                           "sales.csv", "text/csv")

    st.divider()
    left, right = st.columns(2)
    with left:
        st.markdown("**📥 استيراد من ملف CSV**")
        st.caption("الأعمدة المطلوبة: " + ", ".join(COLUMNS))
        up = st.file_uploader("اختار ملف CSV", type="csv")
        if up is not None and st.button("استيراد"):
            new = pd.read_csv(up)
            missing = [c for c in COLUMNS if c not in new.columns]
            if missing:
                st.error(f"أعمدة ناقصة: {missing}")
            else:
                new = new[COLUMNS].copy()
                new["sale_date"] = pd.to_datetime(new["sale_date"]).dt.date.astype(str)
                with get_conn() as con:
                    new.to_sql("sales", con, if_exists="append", index=False)
                st.success(f"تم استيراد {len(new)} صف ✅")
                st.rerun()
    with right:
        st.markdown("**🗑️ حذف عمليات**")
        ids = st.multiselect("اختار ID العمليات", df_all["id"].tolist() if not df_all.empty else [])
        if ids and st.button("حذف المحدد"):
            delete_sales(ids)
            st.success("تم الحذف.")
            st.rerun()
