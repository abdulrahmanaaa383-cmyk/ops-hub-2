import hashlib

import numpy as np
import pandas as pd
import streamlit as st
from core import ui, violations as V


def _b(en, ar):
    return f"{en} / {ar}"


C = dict(id=_b("Courier ID", "رقم المندوب"), name=_b("Courier", "المندوب"), city=_b("City", "المدينة"), total=_b("Violations", "المخالفات"),
         est=_b("Established", "مثبتة"), void=_b("Voided", "ملغاة"), filed=_b("Appeals filed", "اعتراضات مقدمة"), appr=_b("Approved", "مقبول"),
         rej=_b("Rejected", "مرفوض"), proc=_b("Processing", "قيد المراجعة"), none=_b("No appeal", "بدون اعتراض"), beh=_b("Appeals behaviour", "سلوك الاعتراض"))
RULES = {C["est"]: (0, 0, False), C["rej"]: (0, 0, False)}


def _counts(g):
    k = g["kind"]
    return {C["total"]: len(g), C["est"]: int((g["status"].str.lower() == "established").sum()), C["void"]: int((g["status"].str.lower() == "voided").sum()),
            C["filed"]: int((k != "none").sum()), C["appr"]: int((k == "approved").sum()), C["rej"]: int((k == "rejected").sum()),
            C["proc"]: int((k == "processing").sum()), C["none"]: int((k == "none").sum())}


def render():
    st.markdown('<div class="topbar"><div class="t1">VIOLATIONS · المخالفات</div>'
                '<div class="t2">Who got a violation, who appealed and who did not · من أخذ مخالفة ومن اعترض ومن لم يعترض</div></div>', unsafe_allow_html=True)
    v = V.enriched()
    if v.empty:
        st.info("No violations uploaded yet · لا توجد مخالفات بعد. (Admin: Add violations / إضافة المخالفات)")
        return
    allowed = ui.allowed_cities() if hasattr(ui, "allowed_cities") else None
    if allowed:
        v = v[v["city"].str.lower().isin(allowed)]
        if v.empty:
            st.info("No violations for your cities · لا توجد مخالفات لمدنك.")
            return

    dmin, dmax = v["date"].min().date(), v["date"].max().date()
    cities = sorted(v["city"].unique())
    a, b = st.columns([3, 4])
    with a:
        preset = ui._seg("Period · الفترة", ["Yesterday", "Month to date", "Last month", "All", "Custom"], "All", "vi_period")
        if preset == "Custom":
            d1, d2 = ui._dates(st.date_input("From → to · من → إلى", value=(dmin, dmax), min_value=dmin, max_value=dmax, key="vi_dates"))
        else:
            d1, d2 = ui._range(preset, dmin, dmax)
    with b:
        sel = ui._multi("Cities · المدن", cities, "vi_cities_" + hashlib.md5("|".join(cities).encode()).hexdigest()[:8]) or cities
    types = sorted(v["vtype"].unique())
    with st.expander("More filters · فلاتر أخرى"):
        t_sel = st.multiselect("Violation type · نوع المخالفة", types, format_func=V.type_label, key="vi_types")
        s_sel = st.multiselect("Status · الحالة", sorted(v["status"].unique()), format_func=V.status_label, key="vi_status")
    f = v[(v["date"] >= pd.Timestamp(d1)) & (v["date"] <= pd.Timestamp(d2)) & v["city"].isin(sel)]
    if t_sel:
        f = f[f["vtype"].isin(t_sel)]
    if s_sel:
        f = f[f["status"].isin(s_sel)]
    st.caption(f"{d1:%d %b %Y} → {d2:%d %b %Y}  ·  {len(f):,} violations · مخالفة  ·  "
               "No appeal = not filed or cannot be appealed · بدون اعتراض = لم يُقدَّم أو لا يمكن الاعتراض")
    if f.empty:
        st.info("No violations in this selection · لا توجد مخالفات في هذا الاختيار.")
        return
    base = f"violations_{d1:%Y%m%d}_{d2:%Y%m%d}"
    n = _counts(f)
    unknown = int((f["city"] == V.UNKNOWN).sum())

    ui.section("Numbers · الأرقام")
    k = st.columns(5)
    ui.card(k[0], _b("Total violations", "إجمالي المخالفات"), f"{n[C['total']]:,}", f"{f['courier_id'].nunique():,} couriers · مندوب")
    ui.card(k[1], _b("Established", "مثبتة"), f"{n[C['est']]:,}", "", "bad" if n[C["est"]] else "good")
    ui.card(k[2], _b("Voided", "ملغاة"), f"{n[C['void']]:,}", "", "good" if n[C["void"]] else "neutral")
    ui.card(k[3], _b("Appeals filed", "اعتراضات مقدمة"), f"{n[C['filed']]:,}", f"of {n[C['total']]:,} · من {n[C['total']]:,}")
    ui.card(k[4], _b("No appeal", "بدون اعتراض"), f"{n[C['none']]:,}", "", "warn" if n[C["none"]] else "good")
    k2 = st.columns(5)
    ui.card(k2[0], _b("Appeal approved", "اعتراض مقبول"), f"{n[C['appr']]:,}", "", "good" if n[C["appr"]] else "neutral")
    ui.card(k2[1], _b("Appeal rejected", "اعتراض مرفوض"), f"{n[C['rej']]:,}", "", "bad" if n[C["rej"]] else "good")
    ui.card(k2[2], _b("Appeal processing", "قيد المراجعة"), f"{n[C['proc']]:,}", "", "warn" if n[C["proc"]] else "good")
    rate = n[C["rej"]] / n[C["filed"]] * 100 if n[C["filed"]] else float("nan")
    ui.card(k2[3], _b("Rejection rate", "نسبة الرفض"), f"{rate:.0f}%" if pd.notna(rate) else "–", "of appeals filed · من الاعتراضات")
    if unknown:
        ui.card(k2[4], _b("ID not in courier files", "رقم غير موجود في ملفات المناديب"), f"{unknown:,}", "city shown as Unknown · المدينة غير معروفة", "warn")

    ui.section("Courier by courier · مندوب بمندوب")
    rows = []
    for cid, g in f.groupby("courier_id"):
        c = _counts(g)
        beh = V.BEHAVIOUR["all"] if c[C["filed"]] == c[C["total"]] else (V.BEHAVIOUR["some"] if c[C["filed"]] else V.BEHAVIOUR["never"])
        rows.append({C["id"]: cid, C["name"]: g["full_name"].iloc[0], C["city"]: g["city"].iloc[0], **c, C["beh"]: beh})
    t = pd.DataFrame(rows).sort_values([C["total"], C["none"]], ascending=False)
    pick = st.radio("Show · عرض", ["All couriers · الكل", "Appealed · اعترض", "Never appealed · ما اعترضش"], horizontal=True, key="vi_pick")
    if pick.startswith("Appealed"):
        t = t[t[C["filed"]] > 0]
    elif pick.startswith("Never"):
        t = t[t[C["filed"]] == 0]
    ui.table(ui.search(t, "vi_q", cols=(C["id"], C["name"])), f"{base}_couriers", "vi_t", height=480, rules=RULES, text_cols=[C["beh"]])

    ui.section("By violation type · حسب نوع المخالفة")
    ty = []
    for vt, g in f.groupby("vtype"):
        ty.append({_b("Violation type", "نوع المخالفة"): V.type_label(vt), C["id"].replace("Courier ID", "Couriers").replace("رقم المندوب", "مناديب"): g["courier_id"].nunique(), **_counts(g)})
    ty = pd.DataFrame(ty).sort_values(C["total"], ascending=False)
    ui.table(ty, f"{base}_types", "vi_ty", rules=RULES, height=min(420, 38 + 35 * (len(ty) + 1)))

    ui.section("By city · حسب المدينة")
    cr = [{C["city"]: _b("ALL CITIES", "كل المدن"), _b("Couriers", "مناديب"): f["courier_id"].nunique(), **_counts(f)}]
    cr += [{C["city"]: c, _b("Couriers", "مناديب"): g["courier_id"].nunique(), **_counts(g)} for c, g in f.groupby("city")]
    ui.table(pd.DataFrame(cr), f"{base}_cities", "vi_city", first_row=True, rules=RULES, height=38 + 35 * (len(cr) + 1))

    ui.section("Day by day · يوم بيوم")
    dr = [{_b("Date", "التاريخ"): d.strftime("%Y-%m-%d"), _b("Day", "اليوم"): d.strftime("%a"), _b("Couriers", "مناديب"): g["courier_id"].nunique(), **_counts(g)}
          for d, g in f.groupby("date")]
    ddf = pd.DataFrame(dr).sort_values(_b("Date", "التاريخ"), ascending=False)
    ui.table(ddf, f"{base}_days", "vi_day", rules=RULES, height=min(420, 38 + 35 * (len(ddf) + 1)))

    ui.section("All violations · كل المخالفات")
    det = pd.DataFrame({_b("Date", "التاريخ"): f["date"].dt.strftime("%Y-%m-%d"), _b("Time", "الوقت"): f["time"], C["id"]: f["courier_id"], C["name"]: f["full_name"],
                        C["city"]: f["city"], _b("Violation type", "نوع المخالفة"): f["vtype"].map(V.type_label),
                        _b("Violation status", "حالة المخالفة"): f["status"].map(V.status_label), _b("Appeal status", "حالة الاعتراض"): f["appeal"].map(V.appeal_label),
                        _b("Vehicle", "المركبة"): f["vehicle"], _b("Settlement", "نمط التسوية"): f["settlement"],
                        _b("Violation ID", "رقم المخالفة"): f["violation_id"], _b("Task ID", "رقم الطلب"): f["task_id"]}).reset_index(drop=True)
    ui.table(ui.search(det, "vi_q2", cols=(C["id"], C["name"])), f"{base}_all", "vi_all", height=520,
             text_cols=[_b("Violation status", "حالة المخالفة"), _b("Appeal status", "حالة الاعتراض")])
