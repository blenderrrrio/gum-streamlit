# Красивая HTML-таблица с миниатюрами, ссылками и стилизацией
def show_pretty_table(df):
    # Убираем столбцы, где все значения nan или пустые
    df = df.dropna(axis=1, how='all')
    df = df.loc[:, ~(df == "").all()]
    show_cols = [c for c in df.columns if c != "url"]
    style = '''
    <style>
    .modern-table {
        border-collapse: separate;
        border-spacing: 0;
        width: 100%;
        background: #181c20;
        border-radius: 16px;
        box-shadow: 0 4px 24px 0 rgba(0,0,0,0.10);
        overflow: hidden;
        font-family: inherit;
        margin-bottom: 24px;
    }
    .modern-table th {
        background: #23272b;
        color: #fff;
        font-weight: 700;
        padding: 10px 8px;
        border-bottom: 2px solid #2c3136;
        text-align: left;
        font-size: 15px;
    }
    .modern-table td {
        background: transparent;
        color: #eaeaea;
        padding: 7px 8px;
        border-bottom: 1px solid #23272b;
        vertical-align: middle;
        font-size: 14px;
        font-family: inherit;
        max-width: 140px;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }
    .modern-table tr:nth-child(even) td {
        background: #20242a;
    }
    .modern-table img {
        max-height: 60px;
        max-width: 90px;
        border-radius: 8px;
        box-shadow: 0 2px 8px 0 rgba(0,0,0,0.10);
        margin: 0 2px;
    }
    .modern-table a { color: #fff; text-decoration: underline; font-weight: 600; }
    </style>
    '''
    html = style
    html += '<table class="modern-table">'
    # Заголовки
    html += '<tr>'
    for col in show_cols:
        html += f'<th>{col}</th>'
    html += '</tr>'
    # Строки
    for _, row in df.iterrows():
        html += '<tr>'
        for col in show_cols:
            val = row[col]
            if pd.isna(val) or val == "nan":
                val = ""
            if col == "photo_url" and pd.notna(val) and val:
                html += f'<td style="text-align:center;vertical-align:middle;"><img src="{val}"/></td>'
            elif col == "title":
                url = row["url"] if "url" in row else "#"
                short_title = (val[:40] + '…') if len(str(val)) > 40 else val
                html += f'<td><a href="{url}" target="_blank">{short_title}</a></td>'
            else:
                html += f'<td>{val}</td>'
        html += '</tr>'
    html += '</table>'
    return html

import streamlit as st
import pandas as pd
import dateparser
from datetime import datetime, timedelta


# --- Выбор периода через radio ---
st.markdown("**Выберите топ товаров по просмотрам за период:**")
top_days = st.radio(
    "Период для топа:",
    options=[1, 2, 3],
    format_func=lambda x: f"Топ за {x} день" if x == 1 else f"Топ за {x} дня",
    horizontal=True
)

# --- Определяем текущую дату (по максимальной дате в таблице) ---
now = datetime.now()
if 'publish_time' in pd.read_csv('items_async.csv').columns:
    pub_dates = pd.read_csv('items_async.csv')["publish_time"].dropna().astype(str).tolist()
    parsed_dates = [dateparser.parse(d, languages=["de", "ru", "en"]) for d in pub_dates]
    max_date = max([d for d in parsed_dates if d is not None], default=now)
    now = max_date

# --- Фильтрация по дате публикации ---
def filter_by_days(df, days, now):
    filtered = []
    for _, row in df.iterrows():
        pub_time = dateparser.parse(str(row["publish_time"]), languages=["de", "ru", "en"])
        if pub_time is not None:
            delta = (now.date() - pub_time.date()).days
            if 0 <= delta < days:
                filtered.append(row)
        else:
            filtered.append(row)
    return pd.DataFrame(filtered)

csv_file = "items_async.csv"
df = pd.read_csv(csv_file)
filtered_df = filter_by_days(df, top_days, now)

# --- Сортировка по просмотрам ---
if "view_count" in filtered_df.columns:
    filtered_df["view_count"] = pd.to_numeric(filtered_df["view_count"], errors="coerce").fillna(0).astype(int)
    filtered_df = filtered_df.sort_values("view_count", ascending=False)

import streamlit as st
import pandas as pd

# Таблица с миниатюрами и кнопками увеличения через Streamlit widgets



def show_table_compact(df):
    # Убираем столбцы, где все значения nan или пустые
    df = df.dropna(axis=1, how='all')
    df = df.loc[:, ~(df == "").all()]
    show_cols = [c for c in df.columns if c != "url"]
    st.markdown('''<style>
    .modern-table th, .modern-table td {padding: 2px 6px; max-width: 110px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; font-size: 14px;}
    .modern-table td.title-col {max-width: 140px;}
    </style>''', unsafe_allow_html=True)
    st.write(f"**Таблица с фото (топ за {top_days} дн.)**")
    for idx, row in df.iterrows():
        cols = st.columns(len(show_cols))
        for i, col in enumerate(show_cols):
            val = row[col]
            if pd.isna(val) or val == "nan":
                val = ""
            if col == "photo_url" and pd.notna(val) and val:
                with cols[i]:
                    st.image(val, width=60)
            elif col == "title":
                url = row["url"] if "url" in row else "#"
                short_title = (val[:40] + '…') if len(str(val)) > 40 else val
                with cols[i]:
                    st.markdown(f'<a href="{url}" target="_blank" class="title-col" style="color:#fff;text-decoration:underline;font-weight:600;">{short_title}</a>', unsafe_allow_html=True)
            else:
                with cols[i]:
                    st.markdown(f'<div style="max-width:90px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">{val}</div>', unsafe_allow_html=True)

if 'enlarge_idx' not in st.session_state:
    st.session_state['enlarge_idx'] = None


st.markdown(show_pretty_table(filtered_df), unsafe_allow_html=True)

