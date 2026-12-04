# 📦 AI-Powered SCM Invoice Cruncher

Batch-process unstructured logistics and supply chain PDF invoices into validated structured data, interactive analytics, and multi-sheet Excel reports using **Google Gemini** (`gemini-3.5-flash-lite`), **Pydantic**, **Pandas**, and **Streamlit**.

## Key Features
- **Batch PDF Processing:** Upload single or multiple logistics PDF invoices at once.
- **Schema-Validated Extraction:** Uses Pydantic models to enforce structured output for invoice metadata and line items.
- **Interactive Dashboard:** Displays KPI metrics (total invoices, total spend in USD, unique vendors) and a vendor spend bar chart.
- **Multi-Sheet Excel Export:** Downloads a formatted `.xlsx` workbook containing `Master Summary` and `All Line Items` sheets.

## Project Structure
```text
├── app.py              # Main Streamlit web application
├── requirements.txt    # Python dependencies
└── README.md           # Project documentation