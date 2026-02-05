# pdfflow (MVP + Regions/Templates Upgrade)

Streamlit-like, code-first API for generating PDFs using ReportLab.

## Key capabilities
- Flow-style API (`h1`, `text`, `table`, `image`, `markdown`)
- Explicit page breaks
- **Minute layout control via page templates + named regions**
- Section/card boxes (`box(...)` / `section(...)`)
- Custom header/footer with `{page}` and `{pages}`

## Install (editable)
```bash
pip install -e .
```

## Demo
```bash
python demo.py
```

Outputs `demo_output.pdf`.
