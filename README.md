# Molina Enrollment Usecase POC Pipeline

This repository contains two distinct pipelines for molina enrollment usecase forms/PDFs:

1.  **Project Scope Analysis** (`project_scope_analysis/`): Analyzes PDFs to identify form types, assess file quality, and catalog extracted fields. Useful for initial scoping and understanding the dataset.
2.  **Page-Level Extraction** (`page_extraction/`): Performs detailed, page-by-page extraction of all data fields.

## 📂 Directory Structure

```graphql
molina-poc/
├── run_pipeline.py           # Master entry point to run detailed pipelines
├── requirements.txt          # Python dependencies
├── .env                      # API keys and configuration
├── sample/                   # Input PDF files
├── ground_truth/             # Validation data
│
├── project_scope_analysis/   # [Pipeline 1] Scope & Quality Analysis
│   ├── src/                  # Analysis logic (VisionClient, Prompts)
│   ├── main.py               # Entry point for analysis
│   ├── generate_reports.py   # Generates Excel reports
│   ├── output/               # JSON results of analysis
│   ├── reports/              # Excel reports (Overall & Filtered)
│   └── validation/           # Validation scripts
│
└── page_extraction/          # [Pipeline 2] Page-by-Page Extraction
    ├── src/                  # Extraction logic
    ├── main.py               # Entry point for extraction
    └── output/               # Extraction results
```

## 🚀 Setup

1.  **Environment Setup**:
    Ensure you have Python 3.10+ installed.
    ```bash
    # Create virtual environment (optional but recommended)
    python -m venv venv
    source venv/bin/activate
    
    # Install dependencies
    pip install -r requirements.txt
    ```

2.  **Configuration**:
    Create a `.env` file in the root directory with your Azure OpenAI credentials:
    ```ini
    AZURE_OPENAI_API_KEY=your_key
    AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
    DEPLOYMENT_NAME=gpt-4-vision
    AZURE_OPENAI_API_VERSION=2023-12-01-preview
    ```

## 🏃‍♂️ Usage

You can run pipelines easily using the master script:

### 1. Run Scope Analysis (Pipeline 1)
Identifies forms, quality, and fields for all PDFs in `sample/`.
```bash
python run_pipeline.py scope
```
*Outputs JSON analysis to `project_scope_analysis/output/`.*

### 2. Generate Analysis Reports
Creates Excel reports from the Scope Analysis JSONs.
```bash
python run_pipeline.py report
```
*Generates `overall_project_scope.xlsx` and `filtered_project_scope.xlsx` in `project_scope_analysis/reports/`.*

### 3. Run Page-Level Extraction (Pipeline 2)
Extracts detailed data from pages.
```bash
python run_pipeline.py page
```
*Outputs extraction results to `page_extraction/output/`.*
