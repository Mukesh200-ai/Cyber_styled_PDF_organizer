# ⚡ Cyberpunk PDF Suite

A modern, high-performance, cyberpunk-themed web application for managing, converting, editing, and securing PDF files. Built with Python, Flask, and PyMuPDF (`fitz`), this suite offers a neon-styled terminal dashboard and robust backend processing without relying on external cloud APIs.

---

## 🚀 Features

The Cyberpunk PDF Suite is organized into four main operational modules:

### 1. 🗂️ Organize & Manipulate
*   **Merge PDFs**: Combine multiple PDF files into a single document.
*   **Split PDF**: Split a PDF into individual pages or custom ranges (e.g., `1-3, 5, 8-10`).
*   **Remove Pages**: Delete specific pages from a document.
*   **Extract Pages**: Pull specific pages out into a new PDF or download them in a ZIP archive.
*   **Reorder Pages**: Arrange pages in any custom sequence.

### 2. 🔄 Conversion Engine
*   **To PDF**:
    *   Images (JPG, PNG, JPEG) with orientation and margin settings.
    *   Office Documents (DOCX, PPTX, XLSX) using native Windows COM Automation (fallback to ReportLab on other systems).
    *   Web Pages (HTML) from any public URL.
*   **From PDF**:
    *   Convert PDF pages to Word (DOCX), PowerPoint slides (PPTX), Excel sheets (XLSX), or Images (JPG).
    *   Standardize files to the long-term archive **PDF/A-1b** format.

### 3. ✍️ Edit & Annotate
*   **Text Search & Replace**: Redact and replace text patterns inline.
*   **Watermarks & Page Numbers**: Overlay custom watermarks with opacity/rotation control, and insert custom-formatted page numbers.
*   **Drawings & Shapes**: Add lines, rectangles, arrows, and freehand sketches.
*   **Annotations**: Highlight, underline, strikeout, or add sticky comment notes.
*   **Page Operations**: Crop boundaries and rotate pages by custom angles.
*   **Forms & Attachments**: Get form fields, fill interactive forms, configure bookmarks (TOC), and embed attachments.

### 4. 🔒 Security & Management
*   **Protect**: Encrypt PDFs using AES-256 and set owner/user passwords.
*   **Unlock**: Decrypt and remove passwords from restricted PDFs.
*   **Sign**: Place visual signatures (images or hand-drawn sketches) on any page.
*   **Redact**: Apply permanent black-out redactions over sensitive areas.
*   **Compare**: Run side-by-side text comparisons between two PDFs, rendering a neon-green HTML diff view.

---

## 🛠️ Project Structure

```text
cyber_pdf_app/
├── app.py              # Flask server, routing, cleanup daemon & API endpoints
├── pdf_engine.py       # Core PDF processing functions powered by PyMuPDF
├── requirements.txt    # Python package dependencies
├── test_engine.py      # Basic tests for verifying PDF processing
├── .gitignore          # Git exclusion rules
├── templates/          # HTML pages with cyberpunk aesthetics
│   ├── base.html       # Parent template layout
│   ├── dashboard.html  # Main application dashboard
│   ├── organize.html   # Splitting, merging, extraction, and reordering UI
│   ├── convert.html    # Format conversion UI
│   ├── edit.html       # Annotations, watermarks, cropping, and forms UI
│   ├── security.html   # Protection, comparison, signing, and redaction UI
│   └── scan.html       # Scanning and document capture integration UI
└── static/
    ├── css/
    │   └── style.css   # Cyberpunk terminal stylesheet (neon, scanlines, CRT effects)
    └── js/             # Interactive client-side scripts
```

---

## ⚡ Quick Start

### 📋 Prerequisites
*   **Python 3.8+**
*   **Windows OS** (recommended for full Microsoft Office COM Automation; other platforms will default to reportlab/openpyxl fallbacks).

### 🔧 Installation
1.  **Clone the repository**:
    ```bash
    git clone <your-repository-url>
    cd cyber_pdf_app
    ```

2.  **Create and activate a virtual environment**:
    ```bash
    # Windows
    python -m venv .venv
    .venv\Scripts\activate

    # macOS/Linux
    python3 -m venv .venv
    source .venv/bin/activate
    ```

3.  **Install dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

### 🏃 Running the Application
Run the Flask server:
```bash
python app.py
```
Open your browser and navigate to `http://127.0.0.1:5000` to access the Cyberpunk PDF Suite.

---

## 🧹 File Cleanup Daemon
To prevent disk bloat, `app.py` runs a background thread that scans the `uploads` and `outputs` directories every 5 minutes. Any uploaded or generated file older than 15 minutes is automatically deleted.

---

## 🛡️ License
This project is open-source and available under the [MIT License](LICENSE).
