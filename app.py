import hashlib
import json
from pathlib import Path

import pandas as pd
import streamlit as st

from pdf_builder import build_html, calc_counts, html_to_pdf_bytes

DATA_DIR = Path(__file__).parent / "data"
MARKS = ["√", "?", "×", ""]

st.set_page_config(page_title="રચનાત્મક પત્રક-A મેકર", layout="wide")

st.markdown(
    """
    <style>
      .hero {
        background: linear-gradient(135deg, #1E3A8A 0%, #0F766E 100%);
        color: #FFFFFF;
        padding: 16px 20px;
        border-radius: 12px;
        margin-bottom: 14px;
      }
      .hero h2 { margin: 0; font-size: 1.45rem; color: #FFFFFF; }
      .hero p { margin: 4px 0 0; font-size: 0.92rem; opacity: 0.9; }
      .stDownloadButton > button {
        background-color: #0F766E;
        color: #FFFFFF;
        border: none;
        border-radius: 8px;
        font-weight: 600;
      }
      .stDownloadButton > button:hover {
        background-color: #115E59;
        color: #FFFFFF;
      }
    </style>
    <div class="hero">
      <h2>પરિશિષ્ટ - A : રચનાત્મક મૂલ્યાંકન</h2>
      <p>દ્વિતીય સત્ર • ધોરણ 3 થી 5 • ઓટો ગણતરી અને A4 પ્રિન્ટ તૈયાર</p>
    </div>
    """,
    unsafe_allow_html=True,
)


def load_catalog():
    catalog = {}
    if not DATA_DIR.exists():
        return catalog
    for std_dir in sorted(DATA_DIR.glob("std_*")):
        if not std_dir.is_dir():
            continue
        std_num = std_dir.name.replace("std_", "")
        subjects = {}
        for jf in sorted(std_dir.glob("*.json")):
            content = json.loads(jf.read_text(encoding="utf-8"))
            subjects[content["subject"]] = content
        if subjects:
            catalog[std_num] = subjects
    return catalog


def read_uploaded_names(uploaded):
    if uploaded.name.lower().endswith(".csv"):
        df_up = pd.read_csv(uploaded)
    else:
        df_up = pd.read_excel(uploaded)

    df_up = df_up.dropna(how="all")
    if df_up.empty:
        return []

    name_col = None
    for col in df_up.columns:
        low = str(col).strip().lower()
        if "નામ" in str(col) or "name" in low:
            name_col = col
            break

    if name_col is None:
        non_num = [
            c for c in df_up.columns if not pd.api.types.is_numeric_dtype(df_up[c])
        ]
        name_col = non_num[0] if non_num else df_up.columns[0]

    return [str(v).strip() for v in df_up[name_col].dropna() if str(v).strip()]


catalog = load_catalog()
if not catalog:
    st.error("data/std_3/ ફોલ્ડરમાં JSON ફાઇલ મળી નથી.")
    st.stop()

with st.sidebar:
    st.header("પત્રકની વિગત")
    school = st.text_input("શાળાનું નામ (વૈકલ્પિક)", "")
    std = st.selectbox("ધોરણ", list(catalog.keys()))
    subject = st.selectbox("વિષય", list(catalog[std].keys()))
    div = st.text_input("વર્ગ", "અ")
    year = st.text_input("વર્ષ", "2026-'27")

    st.divider()
    st.subheader("ગુણ ગણતરી (40 માંથી)")
    w_ok = st.number_input("√ ના ગુણ", value=2.0, step=0.5)
    w_q = st.number_input("? ના ગુણ", value=1.0, step=0.5)
    w_x = st.number_input("× ના ગુણ", value=0.0, step=0.5)

data = catalog[std][subject]
items = [it for g in data["groups"] for it in g["items"]]
cols = [str(i) for i in range(1, len(items) + 1)]

with st.expander("20 હેતુઓની યાદી જુઓ"):
    idx = 1
    for g in data["groups"]:
        st.markdown(f"**{g['unit']}**")
        for it in g["items"]:
            st.write(f"{idx}. {it}")
            idx += 1

st.subheader("વિદ્યાર્થીઓની યાદી")
sample_csv = (
    "ક્રમ,વિદ્યાર્થીનું નામ\n1,પટેલ આરવ\n2,ઠાકોર કાવ્યા\n3,પરમાર દેવ\n"
).encode("utf-8-sig")

up_c1, up_c2 = st.columns([2, 1])
with up_c1:
    uploaded = st.file_uploader(
        "Excel (.xlsx) અથવા CSV અપલોડ કરો", type=["xlsx", "xls", "csv"]
    )
with up_c2:
    st.download_button(
        "નમૂના CSV ડાઉનલોડ કરો",
        data=sample_csv,
        file_name="students_sample.csv",
        mime="text/csv",
    )

names = []
if uploaded is not None:
    try:
        names = read_uploaded_names(uploaded)
        st.success(f"ફાઇલમાંથી {len(names)} વિદ્યાર્થીઓ મળ્યા.")
    except Exception as exc:
        st.error(f"ફાઇલ વંચાઈ નથી: {exc}")

if not names:
    names_raw = st.text_area(
        "અથવા અહીં નામ લખો / પેસ્ટ કરો (દર લાઇને એક નામ)",
        value="પટેલ આરવ\nઠાકોર કાવ્યા\nપરમાર દેવ",
        height=120,
    )
    names = [n.strip() for n in names_raw.splitlines() if n.strip()]

if not names:
    st.warning("ઓછામાં ઓછું એક વિદ્યાર્થીનું નામ લખો અથવા ફાઇલ અપલોડ કરો.")
    st.stop()

default_mark = st.selectbox("બધા ખાનામાં એકસાથે નિશાની મૂકો", MARKS, index=0)

names_sig = hashlib.md5("\n".join(names).encode("utf-8")).hexdigest()[:8]
state_key = f"grid_{std}_{subject}_{names_sig}_{default_mark}"
if state_key not in st.session_state:
    df_init = pd.DataFrame({"વિદ્યાર્થીનું નામ": names})
    for c in cols:
        df_init[c] = default_mark
    st.session_state[state_key] = df_init

entry_mode = st.radio(
    "ભરવાની રીત",
    ["ટેબલ મોડ", "મોબાઇલ મોડ"],
    horizontal=True,
)

if entry_mode == "ટેબલ મોડ":
    col_cfg = {
        "વિદ્યાર્થીનું નામ": st.column_config.TextColumn(
            "વિદ્યાર્થીનું નામ", width="medium", pinned=True
        )
    }
    for c in cols:
        col_cfg[c] = st.column_config.SelectboxColumn(c, options=MARKS, width="small")

    edited = st.data_editor(
        st.session_state[state_key],
        column_config=col_cfg,
        hide_index=True,
        use_container_width=True,
    )
    st.session_state[state_key] = edited
else:
    df_cur = st.session_state[state_key].copy()
    pick_options = [
        f"{i + 1}. {df_cur.at[i, 'વિદ્યાર્થીનું નામ']}" for i in range(len(df_cur))
    ]
    picked = st.selectbox("વિદ્યાર્થી પસંદ કરો", pick_options)
    r_idx = pick_options.index(picked)

    for i, item_txt in enumerate(items, start=1):
        c = str(i)
        cur_val = str(df_cur.at[r_idx, c] or "")
        choice_idx = MARKS.index(cur_val) if cur_val in MARKS else 0
        new_val = st.radio(
            f"{i}. {item_txt}",
            MARKS,
            index=choice_idx,
            horizontal=True,
            format_func=lambda v: v if v else "ખાલી",
            key=f"mob_{state_key}_{r_idx}_{c}",
        )
        df_cur.at[r_idx, c] = new_val

    st.session_state[state_key] = df_cur
    edited = df_cur

rows = []
preview_rows = []
for idx, row in edited.iterrows():
    marks = [str(row[c] or "") for c in cols]
    c_ok, c_q, c_x, score_str = calc_counts(marks, w_ok, w_q, w_x)
    rows.append(
        {"sr": idx + 1, "name": str(row["વિદ્યાર્થીનું નામ"]), "marks": marks}
    )
    preview_rows.append(
        {
            "ક્રમ": idx + 1,
            "વિદ્યાર્થીનું નામ": row["વિદ્યાર્થીનું નામ"],
            "√": c_ok,
            "?": c_q,
            "×": c_x,
            "40 માંથી ગુણ": score_str,
        }
    )

st.subheader("સત્રાંત સારાંશ")
st.dataframe(pd.DataFrame(preview_rows), hide_index=True, use_container_width=True)

meta = {
    "school": school.strip(),
    "std_div": f"{std} - {div}".strip(" -"),
    "subject": subject,
    "satra": data["satra"],
    "year": year,
}
html_doc = build_html(meta, data, rows, weights=(w_ok, w_q, w_x))

c1, c2 = st.columns(2)
with c1:
    st.download_button(
        "HTML ડાઉનલોડ કરો (Ctrl+P થી PDF)",
        data=html_doc.encode("utf-8"),
        file_name=f"patrak_a_std{std}_{subject}.html",
        mime="text/html",
    )

with c2:
    try:
        pdf_bytes = html_to_pdf_bytes(html_doc)
        st.download_button(
            "PDF ડાઉનલોડ કરો",
            data=pdf_bytes,
            file_name=f"patrak_a_std{std}_{subject}.pdf",
            mime="application/pdf",
        )
    except Exception:
        st.info(
            "Windows પર PDF બટન ન ચાલે તો HTML ડાઉનલોડ કરી Ctrl+P કરો; Streamlit Cloud પર PDF સીધું ચાલશે."
        )
