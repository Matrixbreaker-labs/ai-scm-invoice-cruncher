import io
import os
from typing import List, Optional

import pandas as pd
import streamlit as st
from google import genai
from google.genai import types
from pydantic import BaseModel

st.set_page_config(
    page_title="AI SCM Invoice Cruncher",
    page_icon="📦",
    layout="wide",
)


class LineItem(BaseModel):
    description: str
    amount_usd: float


class SCMInvoiceSchema(BaseModel):
    invoice_number: str
    vendor_name: str
    invoice_date: str
    container_number: Optional[str]
    port_of_discharge: str
    total_amount_usd: float
    line_items: List[LineItem]


def analyze_invoice_pdf(pdf_bytes: bytes, api_key: str) -> SCMInvoiceSchema:
    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=[
            types.Part.from_bytes(
                data=pdf_bytes,
                mime_type="application/pdf",
            ),
            (
                "Extract SCM invoice data accurately. Convert non-USD amounts to "
                "numeric USD if needed or extract clean numeric values."
            ),
        ],
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=SCMInvoiceSchema,
            temperature=0.1,
        ),
    )
    return SCMInvoiceSchema.model_validate_json(response.text)


def to_excel_bytes(df_summary: pd.DataFrame, df_items: pd.DataFrame) -> bytes:
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df_summary.to_excel(writer, sheet_name="Master Summary", index=False)
        df_items.to_excel(writer, sheet_name="All Line Items", index=False)
    return output.getvalue()


def get_api_key() -> str:
    try:
        if "GEMINI_API_KEY" in st.secrets and st.secrets["GEMINI_API_KEY"]:
            return str(st.secrets["GEMINI_API_KEY"])
    except Exception:
        pass
    return os.environ.get("GEMINI_API_KEY", "")


st.title("📦 AI-Powered SCM Invoice Cruncher")
st.markdown(
    "Upload logistics PDF invoices to extract validated Supply Chain analytics "
    "and download a multi-sheet Excel report."
)

default_key = get_api_key()

with st.sidebar:
    st.header("⚙️ Configuration")
    api_key = st.text_input(
        "Enter Gemini API Key",
        type="password",
        value=default_key,
    )
    st.info("Supported format: PDF invoices (Maersk, MSC, DHL, Local C&F, etc.)")

uploaded_files = st.file_uploader(
    "Upload Logistics Invoices (PDF)",
    type=["pdf"],
    accept_multiple_files=True,
)

run_clicked = st.button(
    "🚀 Process Batch Invoices",
    type="primary",
    disabled=not uploaded_files,
)

if run_clicked:
    active_key = (api_key or "").strip()
    if not active_key:
        st.warning("⚠️ Please enter your Gemini API Key in the sidebar or Streamlit Secrets.")
    elif uploaded_files:
        summary_records = []
        item_records = []
        progress_bar = st.progress(0)
        status_text = st.empty()

        for idx, file in enumerate(uploaded_files):
            status_text.text(
                f"Processing ({idx + 1}/{len(uploaded_files)}): {file.name}..."
            )
            try:
                pdf_bytes = file.getvalue()
                data = analyze_invoice_pdf(pdf_bytes, active_key)

                summary_records.append({
                    "File Name": file.name,
                    "Invoice Number": data.invoice_number,
                    "Vendor Name": data.vendor_name,
                    "Invoice Date": data.invoice_date,
                    "Container ID": data.container_number or "N/A",
                    "Port of Discharge": data.port_of_discharge,
                    "Total Amount (USD)": float(data.total_amount_usd),
                })

                for item in data.line_items:
                    item_records.append({
                        "Invoice Number": data.invoice_number,
                        "Vendor Name": data.vendor_name,
                        "Charge Description": item.description,
                        "Amount (USD)": float(item.amount_usd),
                    })
            except Exception as e:
                st.error(f"Error processing {file.name}: {e}")

            progress_bar.progress((idx + 1) / len(uploaded_files))

        status_text.text("✅ Batch Processing Complete!")

        if summary_records:
            df_summary = pd.DataFrame(summary_records)
            df_items = pd.DataFrame(item_records)
            total_spend = float(df_summary["Total Amount (USD)"].sum())

            st.divider()
            col1, col2, col3 = st.columns(3)
            col1.metric("Total Invoices Processed", len(df_summary))
            col2.metric("Total Freight Spend (USD)", f"${total_spend:,.2f}")
            col3.metric("Unique Vendors", df_summary["Vendor Name"].nunique())

            st.subheader("📊 Spend by Vendor (USD)")
            vendor_spend = df_summary.groupby("Vendor Name")[
                "Total Amount (USD)"
            ].sum()
            st.bar_chart(vendor_spend)

            tab1, tab2 = st.tabs(["📋 Invoice Summary", "🧾 Line Items Breakdown"])
            with tab1:
                st.dataframe(df_summary, width="stretch")
            with tab2:
                st.dataframe(df_items, width="stretch")

            excel_data = to_excel_bytes(df_summary, df_items)
            st.download_button(
                label="📥 Download Master Excel Report (.xlsx)",
                data=excel_data,
                file_name="SCM_Master_Invoices.xlsx",
                mime=(
                    "application/vnd.openxmlformats-officedocument."
                    "spreadsheetml.sheet"
                ),
            )