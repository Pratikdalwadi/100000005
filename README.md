# Spreadsheet LLM Encoder (Colab Fix + Lightweight Web App)

This repository documents a corrected Colab flow that avoids the
`ModuleNotFoundError: No module named 'spreadsheet_llm_encoder'` issue by
explicitly locating the package directory and adding it to `sys.path`.

It also includes a production-ready lightweight web app (`app.py`) that uses
Python's standard library. This avoids extra runtime dependencies while still
providing a browser-based workflow for uploads and downloads.

## ✅ Corrected Colab Workflow

```python
# =====================================================
# STEP 1: Clone the Repository
# =====================================================
!git clone https://github.com/kingkillery/Spreadsheet_LLM_Encoder.git
%cd Spreadsheet_LLM_Encoder

# =====================================================
# STEP 2: Install Dependencies
# =====================================================
!pip install pandas numpy openpyxl tqdm scikit-learn

# =====================================================
# STEP 3: Add Repo to Python Path (robust)
# =====================================================
import sys
from pathlib import Path

repo_root = Path("/content/Spreadsheet_LLM_Encoder")
# Find the folder that contains spreadsheet_llm_encoder/__init__.py
package_init = next(repo_root.rglob("spreadsheet_llm_encoder/__init__.py"))
sys.path.insert(0, str(package_init.parent.parent))

# =====================================================
# STEP 4: File Picker (Colab-safe "Tkinter-like")
# =====================================================
from google.colab import files
import io
import pandas as pd

print("📂 Upload your spreadsheet (CSV / XLSX)")
uploaded = files.upload()

file_name = list(uploaded.keys())[0]
print("✅ Selected file:", file_name)

if file_name.endswith(".csv"):
    df = pd.read_csv(io.BytesIO(uploaded[file_name]))
elif file_name.endswith((".xls", ".xlsx")):
    df = pd.read_excel(io.BytesIO(uploaded[file_name]))
else:
    raise ValueError("Unsupported file type")

display(df.head())

# =====================================================
# STEP 5: Encode with Progress Bar + k = 10
# =====================================================
from spreadsheet_llm_encoder.encoder import SpreadsheetLLMEncoder
from tqdm import tqdm

encoder = SpreadsheetLLMEncoder(
    dataframe=df,
    neighborhood_distance=10   # ✅ k = 10
)

encoded_rows = []

print("\n⚙️ Encoding in progress...\n")

for chunk in tqdm(encoder.encode_iter(), total=len(df)):
    encoded_rows.append(chunk)

encoded_output = "\n".join(encoded_rows)

# =====================================================
# STEP 6: Save Encoded Output to File
# =====================================================
output_file = "encoded_spreadsheet.txt"

with open(output_file, "w", encoding="utf-8") as f:
    f.write(encoded_output)

print(f"\n✅ Encoding complete. File saved as {output_file}")

# =====================================================
# STEP 7: Auto-Download Encoded File
# =====================================================
files.download(output_file)
```

## 🚀 Lightweight Web App (No Streamlit Required)

### 1) Install dependencies (optional)

The app can run with standard library only for CSVs. For XLSX support, install
pandas + openpyxl:

```bash
pip install -r requirements.txt
```

### 2) Run the app

```bash
python app.py
```

Then open [http://localhost:8501](http://localhost:8501).

### 3) Ensure the encoder package is installed

The web app expects the `spreadsheet_llm_encoder` package to be
available in the environment. You can install it directly from GitHub:

```bash
pip install git+https://github.com/kingkillery/Spreadsheet_LLM_Encoder.git
```

## Why this fixes the import error

The error occurs when the `spreadsheet_llm_encoder` package directory is not
on `sys.path`. The snippet above searches for the package by finding
`spreadsheet_llm_encoder/__init__.py`, then inserts its parent into the import
path so the module can be resolved correctly.
