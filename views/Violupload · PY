import pandas as pd
import streamlit as st
from core import ui, violations as V


def render():
    st.markdown('<div class="topbar"><div class="t1">ADD VIOLATIONS · إضافة المخالفات</div>'
                '<div class="t2">Upload the Violation Centre export every day · ارفع ملف مركز المخالفات كل يوم</div></div>', unsafe_allow_html=True)
    stored = V.load()
    k = st.columns(3)
    ui.card(k[0], "Violations stored · المخالفات المحفوظة", f"{len(stored):,}")
    ui.card(k[1], "Couriers · المناديب", f"{stored['courier_id'].nunique():,}" if len(stored) else "0")
    ui.card(k[2], "Covers · الفترة", f"{stored['date'].min():%d %b} → {stored['date'].max():%d %b %Y}" if len(stored) else "–")

    files = st.file_uploader("Violation Centre export (.xlsx) · ملف المخالفات", type=["xlsx"], accept_multiple_files=True, key="vu_files")
    if files:
        items = []
        for f in files:
            try:
                items.append((f.name, V.parse_file(f, f.name)))
            except Exception as e:
                st.error(f"**{f.name}**: {e}")
        if items:
            d = V.directory()
            known = set(d["courier_id"])
            rows = []
            for name, p in items:
                df = p["df"]
                rows.append({"File · الملف": name, "From · من": f"{p['from']:%Y-%m-%d}", "To · إلى": f"{p['to']:%Y-%m-%d}", "Violations in file · في الملف": len(df),
                             "Shown on the portal page · ظاهر في البوابة": p["shown"] if p["shown"] is not None else "–",
                             "New · جديد": int((~df["violation_id"].isin(set(stored["violation_id"]) if len(stored) else set())).sum()),
                             "Couriers · مناديب": df["courier_id"].nunique(), "IDs not in courier files · أرقام غير موجودة": int((~df["courier_id"].isin(known)).sum())})
            ui.table(pd.DataFrame(rows), "violation_upload_preview", "vu_prev", export=False, height=38 + 35 * (len(rows) + 1))
            for name, p in items:
                if p["shown"] and p["exported"] < p["shown"]:
                    st.warning(f"**{name}**: the file has {p['exported']} violations but the portal showed {p['shown']}. The export may be incomplete · "
                               f"الملف فيه {p['exported']} مخالفة والبوابة كانت بتعرض {p['shown']}، فالتصدير ممكن يكون ناقص.")
            if st.button(f"Save {len(items)} file(s) · حفظ", type="primary", key="vu_save"):
                add = upd = 0
                for _, p in items:
                    a, u = V.add(p["df"])
                    add, upd = add + a, upd + u
                st.session_state["_vu_msg"] = f"Added {add} new violations, updated {upd} · أُضيف {add} مخالفة جديدة وتم تحديث {upd}"
                st.rerun()
    if st.session_state.get("_vu_msg"):
        st.success(st.session_state.pop("_vu_msg"))

    if len(stored):
        with st.expander("Arabic names of the violation types · أسماء المخالفات بالعربي"):
            types = sorted(stored["vtype"].unique())
            ed = st.data_editor(pd.DataFrame({"Violation type": types, "Arabic · عربي": [V.type_ar(t) for t in types]}), hide_index=True, width="stretch",
                                disabled=["Violation type"], key="vu_ar")
            if st.button("Save Arabic names · حفظ", key="vu_ar_save"):
                V.save_ar({r["Violation type"]: str(r["Arabic · عربي"]).strip() for _, r in ed.iterrows() if str(r["Arabic · عربي"]).strip()})
                st.cache_data.clear()
                st.success("Saved · تم الحفظ")
        with st.expander("Delete all violations · حذف كل المخالفات"):
            if st.checkbox("I am sure · متأكد", key="vu_sure") and st.button("Delete everything · احذف", key="vu_del"):
                V.delete_all()
                st.rerun()
