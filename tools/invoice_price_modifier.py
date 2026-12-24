import io
import re
import zipfile
import pypdf
from pypdf.generic import DecodedStreamObject, NameObject
import streamlit as st
from num2words import num2words


def amount_to_invoice_text(amount: float) -> str:
    """Amount ကို 'USD ONETHOUSAND...ANDFIFTY CENTS ONLY' ပုံစံသို့ ပြောင်းပေးသည်"""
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
    c_words = (
        num2words(cents, lang="en")
        .upper()
        .replace("-", "")
        .replace(" ", "")
        .replace(",", "")
    )

    return f"USD {d_words}AND{c_words} CENTS ONLY"


def extract_invoice_info(pdf_bytes: bytes) -> dict:
    """PDF ထဲမှ Composition, Qty, Old Price, Old Amount နှင့် Amount Text ကို ဖတ်ယူသည်"""
    reader = pypdf.PdfReader(io.BytesIO(pdf_bytes))
    text = reader.pages[0].extract_text() or ""

    # Composition ရှာဖွေခြင်း (ဥပမာ- 100% ACRYLIC)
    comp_match = re.search(r"(\d+%\s*[A-Za-z]+)", text)
    composition = comp_match.group(1).strip().upper() if comp_match else "UNKNOWN"

    # Quantity ရှာဖွေခြင်း
    qty_match = re.search(r"Pieces\s*\n\s*(\d+)", text)
    qty = int(qty_match.group(1)) if qty_match else None

    # Raw stream ထဲမှ မူရင်းဂဏန်းနှင့် စာသားများကို ရှာဖွေခြင်း
    raw_data = (
        reader.pages[0].get_contents().get_data().decode("latin1", errors="replace")
    )
    amt_text_match = re.search(r"\((USD\s+[A-Z]+CENTS\s+ONLY)\)Tj", raw_data)
    old_amt_text = amt_text_match.group(1) if amt_text_match else None

    price_amt_matches = re.findall(r"\((\d+\.\d{2})\)Tj", raw_data)
    old_price = price_amt_matches[0] if len(price_amt_matches) >= 1 else None
    old_amount = price_amt_matches[1] if len(price_amt_matches) >= 2 else None

    return {
        "composition": composition,
        "qty": qty,
        "old_price": old_price,
        "old_amount": old_amount,
        "old_amt_text": old_amt_text,
    }


def update_invoice_pdf(pdf_bytes: bytes, new_price: float, info: dict) -> bytes:
    """မူရင်း PDF လိုင်းများ၊ ဘောင်များနှင့် Font မပျက်စေဘဲ ဈေးနှုန်းနှင့် Amount ပြောင်းလဲသည်"""
    reader = pypdf.PdfReader(io.BytesIO(pdf_bytes))
    writer = pypdf.PdfWriter()
    page = reader.pages[0]

    data = page.get_contents().get_data()

    old_price = info["old_price"]
    old_amount = info["old_amount"]
    old_amt_text = info["old_amt_text"]
    qty = info["qty"]

    if qty is not None and old_price and old_amount:
        new_price_str = f"{new_price:.2f}"
        new_amount_val = round(qty * new_price, 2)
        new_amount_str = f"{new_amount_val:.2f}"
        new_amt_text = amount_to_invoice_text(new_amount_val)

        data = data.replace(
            f"({old_price})Tj".encode("latin1"),
            f"({new_price_str})Tj".encode("latin1"),
        )
        data = data.replace(
            f"({old_amount})Tj".encode("latin1"),
            f"({new_amount_str})Tj".encode("latin1"),
        )
        if old_amt_text:
            data = data.replace(
                f"({old_amt_text})Tj".encode("latin1"),
                f"({new_amt_text})Tj".encode("latin1"),
            )

    new_stream = DecodedStreamObject()
    new_stream.set_data(data)
    page[NameObject("/Contents")] = writer._add_object(new_stream)
    writer.add_page(page)

    out_buf = io.BytesIO()
    writer.write(out_buf)
    return out_buf.getvalue()


def render_invoice_price_modifier():
    st.subheader("💲 Invoice Price Modifier")
    st.info(
        "Invoice PDF များကို Upload တင်ပြီး လိုင်းနှင့် Font မပျက်စေဘဲ USD Price နှင့် "
        "ဆက်စပ်သော Amount များကို မူရင်းဖိုင်အမည်အတိုင်း ပြောင်းလဲထုတ်ယူနိုင်ပါသည်။"
    )

    uploaded_files = st.file_uploader(
        "Upload Invoice PDFs",
        type=["pdf"],
        accept_multiple_files=True,
        key="price_mod_uploader",
    )

    if not uploaded_files:
        return

    # ဖိုင်အားလုံး၏ အချက်အလက်ကို ကြိုတင်ဖတ်ယူခြင်း
    file_infos = {}
    compositions = set()
    for f in uploaded_files:
        f_bytes = f.getvalue()
        info = extract_invoice_info(f_bytes)
        file_infos[f.name] = (f_bytes, info)
        compositions.add(info["composition"])

    st.markdown("---")
    mode = st.radio(
        "ဈေးနှုန်းပြောင်းလဲမည့် ပုံစံ ရွေးချယ်ပါ:",
        ["Apply Same Price to All", "By Composition"],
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
        for comp in compositions:
            price_map[comp] = common_price
    else:
        st.write("Composition အလိုက် ပြောင်းလဲမည့် USD Price သတ်မှတ်ပါ:")
        for comp in sorted(compositions):
            price_map[comp] = st.number_input(
                f"Price for **{comp}**",
                min_value=0.01,
                value=2.50,
                step=0.01,
                format="%.2f",
                key=f"price_{comp}",
            )

    if st.button("⚡ Generate Updated PDFs", type="primary"):
        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
            for fname, (f_bytes, info) in file_infos.items():
                new_p = price_map.get(info["composition"], 2.50)
                updated_bytes = update_invoice_pdf(f_bytes, new_p, info)
                # မူရင်း file name အတိုင်းပဲ ZIP ထဲသို့ ထည့်သွင်းသည်
                zf.writestr(fname, updated_bytes)

        st.success(f"ဖိုင် ({len(file_infos)}) စောင်လုံးကို မူရင်းဖိုင်အမည်အတိုင်း ပြင်ဆင်ပြီးပါပြီ။")
        st.download_button(
            label="⬇️ Download Updated PDFs (ZIP)",
            data=zip_buffer.getvalue(),
            file_name="updated_invoices.zip",
            mime="application/zip",
        )
