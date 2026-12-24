import io
import re
import zipfile
import pandas as pd
import pypdf
from pypdf.generic import DecodedStreamObject, NameObject
import streamlit as st
from num2words import num2words


def amount_to_invoice_text(amount: float) -> str:
    """Amount ကို 'USD ... ONLY' ပုံစံသို့ ပြောင်းပေးသည်"""
    dollars = int(amount)
    cents = int(round((amount - dollars) * 100))

    d_words = (
        num2words(dollars, lang="en")
        .upper()
        .replace("-", "")
        .replace(" ", "")
        .replace(",", "")
        .replace("AND", "")
    )
    if cents == 0:
        return f"USD {d_words} ONLY"

    c_words = (
        num2words(cents, lang="en")
        .upper()
        .replace("-", "")
        .replace(" ", "")
        .replace(",", "")
    )
    return f"USD {d_words}AND{c_words} CENTS ONLY"


def _get_page_raw_data(page) -> str:
    contents = page.get_contents()
    if contents is None:
        return ""
    return contents.get_data().decode("latin1", errors="replace")


def extract_invoice_info(pdf_bytes: bytes) -> dict:
    """PDF ထဲမှ Composition, H&M Order No, Description, Qty, Old Price, Old Amount နှင့် Amount Text ကို ဖတ်ယူသည်"""
    reader = pypdf.PdfReader(io.BytesIO(pdf_bytes))
    page = reader.pages[0]
    text = page.extract_text() or ""

    # 1. Composition ရှာဖွေခြင်း (ဥပမာ- 100% COTTON, 100% ACRYLIC)
    comp_match = re.search(r"(\d+%\s*[A-Za-z]+)", text)
    composition = comp_match.group(1).strip().upper() if comp_match else "UNKNOWN"

    # 2. H&M Order No ရှာဖွေခြင်း (ဥပမာ- 768363-1626)
    order_match = re.search(r"H&M Order No\s*:\s*([\w\-]+)", text, re.IGNORECASE)
    order_no = order_match.group(1).strip() if order_match else "UNKNOWN"

    # 3. Description name ရှာဖွေခြင်း (ဥပမာ- Top Women Knitted, Polo shirt Infants Knitted)
    desc_match = re.search(
        r"\b((?:Top|Polo shirt|Cardigan|Jumper|Shirt|Sweater|T-shirt|Trousers|Shorts|Dress|Skirt|Jacket|Coat)\s+[A-Za-z\s]+?Knitted)\b",
        text,
        re.IGNORECASE,
    )
    if desc_match:
        description = re.sub(r"\s+", " ", desc_match.group(1)).strip()
    else:
        # Fallback: Cartons နောက်နားက စာသား
        fallback_desc = re.search(
            r"Cartons?\s*\n?\s*([A-Za-z][A-Za-z\s\-]+?)(?=\d+%|Pieces|HS Code|\n)",
            text,
            re.IGNORECASE,
        )
        description = (
            re.sub(r"\s+", " ", fallback_desc.group(1)).strip()
            if fallback_desc
            else "UNKNOWN"
        )

    # 4. Qty, Old Price, Old Amount ရှာဖွေခြင်း (ဥပမာ- 10 3.83 38.30 သို့မဟုတ် 232 4.35 1009.20)
    qty = None
    old_price = None
    old_amount = None

    row_match = re.search(r"\b(\d+)\s+(\d+\.\d{2})\s+(\d+\.\d{2})\b", text)
    if row_match:
        qty = int(row_match.group(1))
        old_price = row_match.group(2)
        old_amount = row_match.group(3)

    # 5. Raw stream ထဲမှ မူရင်း Amount Text ကို ရှာဖွေခြင်း
    raw_data = _get_page_raw_data(page)
    amt_text_match = re.search(
        r"\((USD\s+[A-Z\s]+(?:CENTS\s+)?ONLY)\)\s*T[jJ]", raw_data
    )
    old_amt_text = amt_text_match.group(1) if amt_text_match else None

    return {
        "composition": composition,
        "order_no": order_no,
        "description": description,
        "qty": qty,
        "old_price": old_price,
        "old_amount": old_amount,
        "old_amt_text": old_amt_text,
    }


def _replace_in_stream(data_str: str, old_val: str, new_val: str) -> str:
    """PDF content stream ထဲက (old_val)Tj သို့မဟုတ် (old_val) TJ ပုံစံအားလုံးကို အစားထိုးသည်"""
    if not old_val:
        return data_str
    escaped_old = re.escape(old_val)
    pattern = rf"\({escaped_old}\)(\s*(?:\]\s*)?T[jJ])"
    return re.sub(pattern, rf"({new_val})\1", data_str)


def update_invoice_pdf(pdf_bytes: bytes, new_price: float, info: dict) -> bytes:
    """မူရင်း PDF လိုင်းများ၊ ဘောင်များနှင့် Font မပျက်စေဘဲ ဈေးနှုန်းနှင့် Amount ပြောင်းလဲသည်"""
    reader = pypdf.PdfReader(io.BytesIO(pdf_bytes))
    writer = pypdf.PdfWriter()
    page = reader.pages[0]

    data_str = _get_page_raw_data(page)

    old_price = info["old_price"]
    old_amount = info["old_amount"]
    old_amt_text = info["old_amt_text"]
    qty = info["qty"]

    if qty is not None and old_price and old_amount:
        new_price_str = f"{new_price:.2f}"
        new_amount_val = round(qty * new_price, 2)
        new_amount_str = f"{new_amount_val:.2f}"
        new_amt_text = amount_to_invoice_text(new_amount_val)

        # Price နှင့် Amount အားလုံးကို အစားထိုးခြင်း
        data_str = _replace_in_stream(data_str, old_price, new_price_str)
        data_str = _replace_in_stream(data_str, old_amount, new_amount_str)

        # Amount in Text အစားထိုးခြင်း
        if old_amt_text:
            data_str = _replace_in_stream(data_str, old_amt_text, new_amt_text)

    new_stream = DecodedStreamObject()
    new_stream.set_data(data_str.encode("latin1", errors="replace"))
    page[NameObject("/Contents")] = writer._add_object(new_stream)
    writer.add_page(page)

    out_buf = io.BytesIO()
    writer.write(out_buf)
    return out_buf.getvalue()


def render_invoice_price_modifier():
    st.subheader("💲 Invoice Price Modifier")
    st.markdown(
        """
        <div style="
            background-color: #EFF6FF;
            color: #1E3A8A;
            padding: 12px 16px;
            border-radius: 8px;
            display: flex;
            align-items: center;
            justify-content: center;
            text-align: center;
            font-size: 0.95rem;
            margin-bottom: 16px;
            white-space: nowrap;
        ">
            Invoice PDF များ၏ မူရင်းလိုင်းနှင့် Font မပျက်စေဘဲ USD Price နှင့် Amount များကို ပြောင်းလဲထုတ်ယူနိုင်ပါသည်။
        </div>
        """,
        unsafe_allow_html=True,
    )

    if "price_mod_up_key" not in st.session_state:
        st.session_state.price_mod_up_key = 0

    def clear_uploaded_files():
        st.session_state.price_mod_up_key += 1

    uploaded_files = st.file_uploader(
        "Upload Invoice PDFs",
        type=["pdf"],
        accept_multiple_files=True,
        key=f"price_mod_uploader_{st.session_state.price_mod_up_key}",
    )

    if not uploaded_files:
        return

    # ဖိုင်အားလုံး၏ အချက်အလက်ကို ကြိုတင်ဖတ်ယူခြင်း
    file_infos = {}
    for f in uploaded_files:
        f_bytes = f.getvalue()
        info = extract_invoice_info(f_bytes)
        file_infos[f.name] = (f_bytes, info)

    st.markdown("---")
    mode = st.radio(
        "ဈေးနှုန်းပြောင်းလဲမည့် ပုံစံ ရွေးချယ်ပါ:",
        [
            "Apply Same Price to All",
            "By Composition",
            "By H&M Order No",
            "By Description",
        ],
        horizontal=True,
    )

    price_map = {}
    if mode == "Apply Same Price to All":
        common_price = st.number_input(
            "New USD Unit Price (All Files)",
            min_value=0.01,
            value=2.50,
            step=0.01,
            format="%.2f",
        )
        for fname in file_infos:
            price_map[fname] = common_price
    else:
        field_key_map = {
            "By Composition": ("composition", "Composition"),
            "By H&M Order No": ("order_no", "H&M Order No"),
            "By Description": ("description", "Description"),
        }
        info_field, col_label = field_key_map[mode]

        group_counts = {}
        group_old_prices = {}
        for _, (_, info) in file_infos.items():
            g_val = info[info_field]
            group_counts[g_val] = group_counts.get(g_val, 0) + 1
            if g_val not in group_old_prices:
                group_old_prices[g_val] = set()
            if info["old_price"]:
                group_old_prices[g_val].add(info["old_price"])

        st.markdown(
            f"<div style='margin-top: 8px; margin-bottom: 12px; font-weight: 600;'>"
            f"{col_label} အလိုက် ပြောင်းလဲမည့် USD Price ကို ဇယားတွင် ရိုက်ထည့်ပါ:"
            f"</div>",
            unsafe_allow_html=True,
        )
        df_group = pd.DataFrame(
            [
                {
                    col_label: g_val,
                    "Files": group_counts[g_val],
                    "Old Price(s)": ", ".join(sorted(group_old_prices[g_val])) or "-",
                    "New USD Price": 2.50,
                }
                for g_val in sorted(group_counts.keys())
            ]
        )

        edited_df = st.data_editor(
            df_group,
            column_config={
                col_label: st.column_config.TextColumn(col_label, disabled=True),
                "Files": st.column_config.NumberColumn("Files", disabled=True, format="%d"),
                "Old Price(s)": st.column_config.TextColumn("Old Price(s)", disabled=True),
                "New USD Price": st.column_config.NumberColumn(
                    "New USD Price",
                    min_value=0.01,
                    step=0.01,
                    format="%.2f",
                    required=True,
                ),
            },
            hide_index=True,
            use_container_width=True,
            key=f"price_editor_{info_field}_{st.session_state.price_mod_up_key}",
        )

        group_price_map = {
            row[col_label]: float(row["New USD Price"])
            for _, row in edited_df.iterrows()
        }
        for fname, (_, info) in file_infos.items():
            price_map[fname] = group_price_map.get(info[info_field], 2.50)

    # Generate နှင့် Clear ခလုတ်များကို တစ်တန်းတည်း ထားခြင်း
    c1, c2, _ = st.columns([2, 1, 3])
    generate_clicked = c1.button(
        "⚡ Generate Updated PDFs",
        type="primary",
        use_container_width=True,
        key="btn_gen_price_mod",
    )
    if c2.button(
        "🗑️ Clear Files",
        use_container_width=True,
        key="btn_clr_price_mod",
    ):
        clear_uploaded_files()
        st.rerun()

    if generate_clicked:
        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
            for fname, (f_bytes, info) in file_infos.items():
                new_p = price_map.get(fname, 2.50)
                updated_bytes = update_invoice_pdf(f_bytes, new_p, info)
                # မူရင်း file name အတိုင်းပဲ ZIP ထဲသို့ ထည့်သွင်းသည်
                zf.writestr(fname, updated_bytes)

        st.success(f"ဖိုင် ({len(file_infos)}) စောင်လုံးကို မူရင်းဖိုင်အမည်အတိုင်း ပြင်ဆင်ပြီးပါပြီ။")
        st.download_button(
            label="⬇️ Download Updated PDFs (ZIP)",
            data=zip_buffer.getvalue(),
            file_name="updated_invoices.zip",
            mime="application/zip",
            use_container_width=True,
        )
