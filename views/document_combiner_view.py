import streamlit as st
import io
import os
import re
import zipfile
import pandas as pd
from collections import Counter
from openpyxl.styles import PatternFill, Font, Alignment

# Google Drive API Imports
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload, MediaIoBaseUpload
from google.oauth2 import service_account

# PDFplumber & pypdf Imports
import pdfplumber
import fitz  # PyMuPDF
from pypdf import PdfWriter

from core.utils import add_log
from views.pdf_stamper_view import extract_files  

# =========================================================
# TOOL 2: DOCUMENT COMBINER
# =========================================================
def render_document_combiner_ui():
    if "up_key" not in st.session_state: st.session_state.up_key = 0
    if "combiner_res" not in st.session_state: st.session_state.combiner_res = None

    def authenticate_gdrive():
        try:
            creds_info = st.secrets["gcp_service_account"]
            creds = service_account.Credentials.from_service_account_info(creds_info)
            return build('drive', 'v3', credentials=creds)
        except Exception as e:
            return None
            
    def clear_files():
        st.session_state.up_key += 1
        st.session_state.combiner_res = None
        st.rerun()

    SKC_FOLDER_ID = "1G79u-7bMJIoaKJJ7Nytir6Gmw2JsA9hW"
    
    SKU_FOLDERS = {
        "Carelabels": "1yC8jPbMHbAG422yNQzaWS9SLPvpXd7_1",
        "Declaration of NWPM (CN)": "12z376dGIo6JQjykJ0Yg5LFQv3vReUyd3",
        "DMAM (JP)": "1RBKMBil1FDK0fvmb1G-zmm-sJLjO-nLi",
        "Org Criterion (IN)": "1KkwS3nwD09lzZeooTxbKJgV-wY0Za4gi",
        "Statement of Origin (CA)": "133YC0_osh0GMHCENaPj04-utodtlxzkF",
        "Cover Sheets": "1xKLBZ6BEET3ZD4_9qmu9dGWMjzN8MVav",
        "CERTIFICADO DE ORIGEN (CL)": "1gGgzOlMjR4zVCVC9iglOzhEDam-ysFAF"
    }

    # 💡 [Explicit Method] လူကြီးမင်း ပြောထားသည့်အတိုင်း (၂) မျိုးခွဲယူသည့် စနစ်
    def get_po_and_wh(file_bytes, filename):
        po_no = None
        wh_code = None
        
        if filename.startswith("Temp_"):
            # ၁။ 'Temp_' ဖြင့် စတင်ပါက PDF အတွင်းစာသား (Text) မှ ဆွဲထုတ်မည်
            try:
                doc = fitz.open(stream=file_bytes, filetype="pdf")
                text = "".join([page.get_text("text") for page in doc])
                
                po_match = re.search(r"(?:H&M|HM)\s*Order\s*No[^\d]*(\d{6})", text, re.IGNORECASE)
                if po_match: po_no = po_match.group(1)
                    
                wh_match = re.search(r"\b([A-Z]{2,3}\d{3})\b", text)
                if wh_match: wh_code = wh_match.group(1).upper()
                
                doc.close()
            except Exception:
                pass
        else:
            # ၂။ ပုံမှန်ဖိုင်ဆိုပါက ဖိုင်နာမည် (Filename) မှ ဆွဲထုတ်မည်
            po_match = re.search(r'(\d{6})', filename)
            if po_match: po_no = po_match.group(1)
            
            wh_match = re.search(r'\b([A-Z]{2,3}\d{3})\b', filename, re.IGNORECASE)
            if wh_match: wh_code = wh_match.group(1).upper()
            
            # (Fallback: ပုံမှန်ဖိုင်ဖြစ်သော်လည်း နာမည်၌ ရှာမရပါက အတွင်းသို့ဝင်ဖတ်ပေးမည်)
            if not po_no or not wh_code:
                try:
                    doc = fitz.open(stream=file_bytes, filetype="pdf")
                    text = "".join([page.get_text("text") for page in doc])
                    if not po_no:
                        pm = re.search(r"(?:H&M|HM)\s*Order\s*No[^\d]*(\d{6})", text, re.IGNORECASE)
                        if pm: po_no = pm.group(1)
                    if not wh_code:
                        wm = re.search(r"\b([A-Z]{2,3}\d{3})\b", text)
                        if wm: wh_code = wm.group(1).upper()
                    doc.close()
                except Exception:
                    pass
                    
        return po_no, wh_code

    u_i, u_p, u_e = None, None, None

    # 📦 Card Design Container
    with st.container(border=True):
        st.markdown("#### 🗂️ Document Combiner")
        st.caption("ℹ️ Merge Invoices, Packing Lists, and auto-fetch matching Sketch/Care Labels from Google Drive.")

        col1, col2 = st.columns(2)
        with col1:
            u_i = st.file_uploader("Upload INV (PDFs or ZIP)", type=["pdf", "zip"], accept_multiple_files=True, key=f"c_i_{st.session_state.up_key}")
        with col2:
            u_p = st.file_uploader("Upload PKL (PDFs or ZIP)", type=["pdf", "zip"], accept_multiple_files=True, key=f"c_p_{st.session_state.up_key}")
        
        u_e = st.file_uploader("📊 Upload Excel/CSV (PO List) for Checking (Optional)", type=["xlsx", "xls", "csv"], accept_multiple_files=True, key=f"c_e_{st.session_state.up_key}")
        
        # 🔘 ခလုတ် (၃) ခု တစ်တန်းတည်း အချိုးကျ ထားခြင်း
        cb_col1, cb_col2, cb_col3, _ = st.columns([2, 2.2, 1.2, 2])
        btn_merge = cb_col1.button("🔗 Merge Documents", use_container_width=True, key="m_all", type="primary")
        btn_check = cb_col2.button("🔍 Missing Sketch & Care Label", use_container_width=True, key="chk_missing")
        btn_clear = cb_col3.button("🗑️ Clear Files", key="clr_merge_all", use_container_width=True)

        if btn_clear:
            clear_files()

    # -------------------------------------------------------------------------
    # 🔍 SKC & Care Labels Checker Section
    # -------------------------------------------------------------------------
    if btn_check:
        if not u_i and not u_e:
            st.error("⚠️ လိုအပ်သော PO နံပါတ်များ သိရှိရန် INV ဖိုင်များ (သို့မဟုတ်) Excel ဖိုင်ကို အရင် Upload လုပ်ပေးပါ။")
        else:
            with st.spinner("Google Drive တွင် Sketch နှင့် Care Label များ စစ်ဆေးနေပါသည်..."):
                drive_service = authenticate_gdrive()
                if drive_service:
                    req_pos = set()
                    excel_care_label_pos = set()
                    target_skus = ["CN", "OB", "RU", "OR", "MX", "LD", "TW", "CO", "EC", "JP", "OJ"]
                    
                    if u_i:
                        u_i_copied = extract_files(u_i)
                        for inv in u_i_copied:
                            po_m = re.search(r"(\d{6})", inv.name)
                            if po_m: req_pos.add(po_m.group(1))
                    
                    if u_e:
                        target_sku_pattern = r"\b(" + "|".join(target_skus) + r")\b"
                        for excel_file in u_e:
                            try:
                                if excel_file.name.endswith('.csv'):
                                    df = pd.read_csv(excel_file, on_bad_lines='skip', header=None)
                                else:
                                    df = pd.read_excel(excel_file, header=None)
                                
                                for index, row in df.iterrows():
                                    row_str = " ".join([str(val) for val in row.values]).upper()
                                    po_matches = re.findall(r"\b(\d{6})\b", row_str)
                                    for po in po_matches:
                                        req_pos.add(po)
                                        if re.search(target_sku_pattern, row_str):
                                            excel_care_label_pos.add(po)
                            except Exception as e:
                                st.error(f"❌ '{excel_file.name}' ဖိုင်ဖတ်ရာတွင် အမှားအယွင်းရှိပါသည်: {e}")
                    
                    if not req_pos:
                        st.warning("⚠️ Upload လုပ်ထားသော ဖိုင်များထဲတွင် PO နံပါတ် (ဂဏန်း ၆ လုံး) ရှာမတွေ့ပါ။")
                    else:
                        missing_skcs = set()
                        missing_carelabels = set()
                        CARELABEL_FOLDER_ID = "1yC8jPbMHbAG422yNQzaWS9SLPvpXd7_1"
                        
                        for po in req_pos:
                            skc_query = f"name contains '{po}' and '{SKC_FOLDER_ID}' in parents and trashed=false"
                            try:
                                skc_items = drive_service.files().list(q=skc_query, fields="files(id, name)", supportsAllDrives=True, includeItemsFromAllDrives=True).execute().get('files', [])
                                if not skc_items: missing_skcs.add(po)
                            except: missing_skcs.add(po)
                                
                            has_care_label_sku = False
                            if u_i:
                                for inv in u_i_copied:
                                    if po in inv.name and any(sku in inv.name.upper() for sku in target_skus):
                                        has_care_label_sku = True
                                        break
                            if po in excel_care_label_pos:
                                has_care_label_sku = True
                                
                            if has_care_label_sku:
                                cl_query = f"name contains '{po}' and '{CARELABEL_FOLDER_ID}' in parents and trashed=false"
                                try:
                                    cl_items = drive_service.files().list(q=cl_query, fields="files(id, name)", supportsAllDrives=True, includeItemsFromAllDrives=True).execute().get('files', [])
                                    if not cl_items: missing_carelabels.add(po)
                                except: missing_carelabels.add(po)

                        tab_skc, tab_cl = st.tabs(["🖼️ Missing Sketch", "🏷️ Missing Care Labels"])
                        skc_list = sorted(list(missing_skcs))
                        df_skc = pd.DataFrame({
                            "Sr No.": range(1, len(skc_list) + 1),
                            "PO Number": skc_list,
                            "Document Type": ["SKC (Sketch)"] * len(skc_list),
                            "Status": ["Missing"] * len(skc_list),
                            "Remarks": [""] * len(skc_list)
                        }) if skc_list else pd.DataFrame(columns=["Sr No.", "PO Number", "Document Type", "Status", "Remarks"])

                        cl_list = sorted(list(missing_carelabels))
                        df_cl = pd.DataFrame({
                            "Sr No.": range(1, len(cl_list) + 1),
                            "PO Number": cl_list,
                            "Document Type": ["Care Label"] * len(cl_list),
                            "Status": ["Missing"] * len(cl_list),
                            "Remarks": [""] * len(cl_list)
                        }) if cl_list else pd.DataFrame(columns=["Sr No.", "PO Number", "Document Type", "Status", "Remarks"])
                        
                        with tab_skc:
                            if missing_skcs:
                                st.warning(f"⚠️ Drive တွင် မရှိသေးသော Sketch များ စစုပေါင်း: **{len(missing_skcs)}** ခု")
                                st.dataframe(df_skc, use_container_width=True, hide_index=True)
                            else:
                                st.success("✅ လိုအပ်သော Sketch ဖိုင်များအားလုံး Drive တွင် ရှိပြီးဖြစ်ပါသည်။")
                                
                        with tab_cl:
                            if missing_carelabels:
                                st.warning(f"⚠️ Drive တွင် မရှိသေးသော Care Labels များ စုစုပေါင်း: **{len(missing_carelabels)}** ခု")
                                st.dataframe(df_cl, use_container_width=True, hide_index=True)
                            else:
                                st.success("✅ လိုအပ်သော Care Label ဖိုင်များအားလုံး Drive တွင် ရှိပြီးဖြစ်ပါသည်။")
                        
                        if missing_skcs or missing_carelabels:
                            towrite = io.BytesIO()
                            with pd.ExcelWriter(towrite, engine='openpyxl') as writer:
                                if skc_list: df_skc.to_excel(writer, index=False, sheet_name='Missing_SKCs')
                                if cl_list: df_cl.to_excel(writer, index=False, sheet_name='Missing_CareLabels')
                                
                                for sheet_name in writer.sheets:
                                    worksheet = writer.sheets[sheet_name]
                                    worksheet.freeze_panes = 'A2'
                                    worksheet.auto_filter.ref = worksheet.dimensions
                                    header_fill = PatternFill(start_color="E6F0FA", end_color="E6F0FA", fill_type="solid")
                                    header_font = Font(bold=True)
                                    header_alignment = Alignment(horizontal="center", vertical="center")
                                    
                                    for cell in worksheet[1]:
                                        cell.font = header_font
                                        cell.fill = header_fill
                                        cell.alignment = header_alignment

                                    for col in worksheet.columns:
                                        max_length = 0
                                        column = col[0].column_letter
                                        for cell in col:
                                            try:
                                                if col[0].value != "Remarks" and cell.row > 1:
                                                    cell.alignment = Alignment(horizontal="center", vertical="center")
                                                if col[0].value == "PO Number" and cell.row > 1:
                                                    cell.number_format = '@'
                                                if len(str(cell.value)) > max_length:
                                                    max_length = len(str(cell.value))
                                            except: pass
                                        adjusted_width = (max_length + 3) if worksheet[column+'1'].value != "Remarks" else 30
                                        worksheet.column_dimensions[column].width = adjusted_width
                            
                            st.divider()
                            st.download_button(
                                label="📥 Download Missing Report (Excel)",
                                data=towrite.getvalue(),
                                file_name="Missing SKC & CareLabels_Report.xlsx",
                                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                                use_container_width=True
                            )
                            log_msg = f"Checked Missing: Found {len(missing_skcs)} SKCs, {len(missing_carelabels)} CareLabels"
                            add_log(st.session_state.get('current_user', 'Unknown'), log_msg)
                else:
                    st.error("❌ Google Drive သို့ ချိတ်ဆက်၍ မရပါ။ (Secrets.toml ရှိ gcp_service_account ကို စစ်ဆေးပါ)")

    # -------------------------------------------------------------------------
    # 🔗 Merge Documents Logic
    # -------------------------------------------------------------------------
    if btn_merge:
        if not u_i or not u_p: 
            st.error("⚠️ INV နှင့် PKL ဖိုင် နှစ်ခုလုံးကို အရင် Upload လုပ်ပေးပါ။")
        else:
            with st.spinner('Merging Documents & Checking SKU Folders...'):
                pkl_map = {}; ex_map = {}
                ext_u_p = extract_files(u_p)
                ext_u_i = extract_files(u_i)
                ext_u_o = []
                ext_u_s = []

                drive_service = authenticate_gdrive()
                
                # PKL များကို Map လုပ်ခြင်း (ပုံစံသစ် PO WH SKU နှင့် ပုံစံဟောင်း PO SKU WH နှစ်မျိုးလုံး ရသည်)
                for p in ext_u_p:
                    p_name = os.path.basename(getattr(p, "name", ""))
                    # 1. ပုံစံသစ်: PO WH SKU (e.g. "765630 PLW067 SW.pdf")
                    m_new = re.search(r"(\d{6})\s+([A-Z]{2,3}\d{3})\s+([A-Za-z]{2,3})\b", p_name, re.IGNORECASE)
                    # 2. ပုံစံဟောင်း: PO SKU WH (e.g. "765630 SW PLW067.pdf")
                    m_old = re.search(r"(\d{6})(?:\s+|-)?([A-Za-z]{2,3}).*?\b([A-Z]{2,3}\d{3})\b", p_name, re.IGNORECASE)

                    if m_new:
                        pkl_map[(m_new.group(1), m_new.group(3).upper(), m_new.group(2).upper())] = p
                    elif m_old:
                        pkl_map[(m_old.group(1), m_old.group(2).upper(), m_old.group(3).upper())] = p
                
                req_pos = set()
                inv_infos = [] 
                
                # Invoice ဖိုင်များမှ PO နှင့် WH ဆွဲထုတ်ခြင်း (Hybrid Method)
                for inv in ext_u_i:
                    inv.seek(0)
                    file_bytes = inv.read()
                    inv_name = os.path.basename(getattr(inv, "name", ""))
                    po, wh = get_po_and_wh(file_bytes, inv_name)
                    inv_infos.append((inv, po, wh, file_bytes))
                    if po: req_pos.add(po)

                if drive_service:
                    up_skcs = {}
                    for po in req_pos:
                        try:
                            query = f"name contains '{po}' and '{SKC_FOLDER_ID}' in parents and trashed=false"
                            res = drive_service.files().list(q=query, fields="files(id, name)").execute()
                            items = res.get('files', [])

                            if items:
                                request = drive_service.files().get_media(fileId=items[0]['id'])
                                fh = io.BytesIO()
                                downloader = MediaIoBaseDownload(fh, request)
                                done = False
                                while done is False: _, done = downloader.next_chunk()
                                fh.seek(0)
                                fh.name = items[0]['name'] 
                                ext_u_s.append(fh)
                        except: pass 

                ext_u_o_s = ext_u_o + ext_u_s
                skc_pos = set()
                for s in ext_u_s:
                    m = re.search(r"(\d{6})", s.name)
                    if m: skc_pos.add(m.group(1))
                
                for e in ext_u_o_s:
                    m = re.search(r"(\d{6})", e.name)
                    if m:
                        po_num = m.group(1)
                        if po_num not in ex_map: ex_map[po_num] = []
                        ex_map[po_num].append(e)
                
                zip_b = io.BytesIO(); count = 0
                error_logs = []; used_pkls = set()

                with zipfile.ZipFile(zip_b, "w", zipfile.ZIP_DEFLATED) as zf:
                    for inv, po, wh, file_bytes in inv_infos:
                        inv_name = os.path.basename(getattr(inv, "name", ""))
                        sku = ""
                        # 'Temp_' ဖြင့်မစပါက SKU ကို ဖိုင်နာမည်မှ အရင်ယူရန်ကြိုးစားမည်
                        if not inv_name.startswith("Temp_"):
                            m_inv_new = re.search(r"(\d{6})\s+([A-Z]{2,3}\d{3})\s+([A-Za-z]{2,3})\b", inv_name, re.IGNORECASE)
                            m_inv_old = re.search(r"(\d{6})[\s\-]+([A-Za-z]{2,3})[\s\-]+([A-Z]{2,3}\d{3})\b", inv_name, re.IGNORECASE)
                            if m_inv_new:
                                po = po or m_inv_new.group(1)
                                wh = wh or m_inv_new.group(2).upper()
                                sku = m_inv_new.group(3).upper()
                            elif m_inv_old:
                                po = po or m_inv_old.group(1)
                                sku = m_inv_old.group(2).upper()
                                wh = wh or m_inv_old.group(3).upper()
                            else:
                                sku_m = re.search(r"(\d{6})(?:\s+|-)?([A-Z]{2,})?", inv_name, re.IGNORECASE)
                                if sku_m and sku_m.group(2):
                                    sku = sku_m.group(2).upper()
                        
                        if po and wh:
                            matched_key = None
                            if sku and (po, sku, wh) in pkl_map:
                                matched_key = (po, sku, wh)
                            else:
                                matched_keys = [k for k in pkl_map.keys() if k[0] == po and k[2] == wh]
                                if matched_keys:
                                    matched_key = matched_keys[0]
                                    sku = matched_key[1]

                            if matched_key:
                                merger = PdfWriter()
                                inv_pdf = io.BytesIO(file_bytes)
                                merger.append(inv_pdf)
                                
                                pkl_file = pkl_map[matched_key]
                                pkl_file.seek(0)
                                merger.append(pkl_file) 
                                
                                for ex in ex_map.get(po, []): 
                                    ex.seek(0)
                                    merger.append(ex)
                                
                                if sku and drive_service:
                                    target_folders = set()
                                    if sku in ["GB", "OG", "ID", "ME", "OD", "IX", "PA"] or (sku == "OL" and wh == "IDW262"):
                                        target_folders.add(SKU_FOLDERS["Cover Sheets"])
                                    if sku in ["CN", "OB", "RU", "OR", "MX", "LD", "TW", "CO", "EC", "JP", "OJ"]:
                                        target_folders.add(SKU_FOLDERS["Carelabels"])
                                    if sku in ["CN", "OB"]:
                                        target_folders.add(SKU_FOLDERS["Declaration of NWPM (CN)"])
                                    if sku in ["JP", "OJ"]:
                                        target_folders.add(SKU_FOLDERS["DMAM (JP)"])
                                    if sku in ["IN", "OI"]:
                                        target_folders.add(SKU_FOLDERS["Org Criterion (IN)"])
                                    if sku in ["CA", "DR"]:
                                        target_folders.add(SKU_FOLDERS["Statement of Origin (CA)"])
                                    if sku == "CL":
                                        target_folders.add(SKU_FOLDERS["CERTIFICADO DE ORIGEN (CL)"])
                                        
                                    for folder_id in target_folders:
                                        sku_query = f"name contains '{po}' and '{folder_id}' in parents and trashed=false"
                                        try:
                                            sku_res = drive_service.files().list(q=sku_query, fields="files(id, name)", supportsAllDrives=True, includeItemsFromAllDrives=True).execute()
                                            sku_items = sku_res.get('files', [])
                                            
                                            if sku_items:
                                                sku_request = drive_service.files().get_media(fileId=sku_items[0]['id'])
                                                sku_fh = io.BytesIO()
                                                sku_downloader = MediaIoBaseDownload(sku_fh, sku_request)
                                                sku_done = False
                                                while sku_done is False: _, sku_done = sku_downloader.next_chunk()
                                                sku_fh.seek(0)
                                                
                                                if folder_id == SKU_FOLDERS["Cover Sheets"]:
                                                    merger.merge(0, sku_fh)
                                                else:
                                                    merger.append(sku_fh)
                                        except: pass

                                out = io.BytesIO(); merger.write(out); doc_bytes = out.getvalue()
                                final_filename = f"{po} {sku}-{wh}.pdf" if sku else f"{po}-{wh}.pdf"
                                zf.writestr(final_filename, doc_bytes)
                                count += 1; used_pkls.add(matched_key) 
                                
                                if po not in skc_pos:
                                    error_logs.append({"Type": "Sketch", "File Name": f"PO: {po}", "Status": "Warning", "Reason": "Missing Sketch file in Drive"})
                            else:
                                error_logs.append({"File Name": inv.name, "Status": "Failed", "Reason": f"Matching PKL not found for PO:{po}, WH:{wh}", "Type": "Invoice"})
                        else:
                            if not po:
                                reason = "PO Number missing in both name and content"
                            else:
                                reason = "Warehouse ID not found in Invoice content"
                            error_logs.append({"File Name": inv.name, "Status": "Skipped", "Reason": reason, "Type": "Invoice"})
                    
                    for (p_po, p_sku, p_wh), p_file in pkl_map.items(): 
                        if (p_po, p_sku, p_wh) not in used_pkls:
                            error_logs.append({"File Name": p_file.name, "Status": "Failed", "Reason": f"Matching Invoice not found for PO:{p_po}, WH:{p_wh}", "Type": "Packing List"})
                                
                if count > 0:
                    add_log(st.session_state.get('current_user', 'Unknown'), f"Merged {count} docs")
                st.session_state.combiner_res = {"count": count, "zip_data": zip_b.getvalue() if count > 0 else None, "error_logs": error_logs}
                st.rerun()

    # ရလဒ်များအား ခလုတ်အပြင်ဘက်တွင် သန့်ရှင်းစွာ ပြသခြင်း
    if st.session_state.get('combiner_res'):
        res = st.session_state.combiner_res
        if res["count"] > 0:
            st.success(f"🎉 Merged {res['count']} files successfully!")
            st.download_button("📥 Download Merged ZIP", res["zip_data"], "merged_documents.zip", use_container_width=True)
        else: 
            st.warning("⚠️ No matching INV and PKL found to merge.")
            
        if res["error_logs"]:
            st.markdown("---")
            st.subheader("⚠️ Missing Documents Report")
            df_errors = pd.DataFrame(res["error_logs"])
            df_errors.insert(0, 'Sr No', [str(i) for i in range(1, 1 + len(df_errors))])
            df_errors = df_errors[["Sr No", "Type", "File Name", "Status", "Reason"]]
            
            def highlight_alt_rows(x): return ['background-color: rgba(59, 130, 246, 0.05)' if i % 2 == 0 else '' for i in range(len(x))]
            st.dataframe(df_errors.style.apply(highlight_alt_rows, axis=0), use_container_width=True, hide_index=True)
            
            csv_data = df_errors.to_csv(index=False).encode('utf-8')
            st.download_button(label="📥 Download Error Report (CSV)", data=csv_data, file_name=f"Missing_Docs_Report.csv", mime="text/csv", use_container_width=True)
