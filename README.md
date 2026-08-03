# Synthetic Data Generator

A local-first Streamlit application that learns the columns and patterns in an uploaded CSV or Excel workbook, then creates a schema-preserving synthetic dataset.

## Features

- CSV, XLSX, and XLS uploads with validation and a 100 MB file-size protection
- Source profiling: schema, preview, missing values, duplicates, and distributions
- Semantic detection for names, emails, phones, addresses, locations, IDs, UUIDs, booleans, dates, numeric and categorical fields
- Adjustable data quality: source-pattern records plus controlled realistic variation
- Optional random seed for reproducible results
- Search, column selection, stable sorting, and pagination
- CSV, Excel, and generation-log downloads that contain all generated rows
- In-session generation history and responsive custom styling

## Installation and local run

Use Python 3.12 or newer.

```bash
git clone <your-repository-url>
cd Synthetic-Data-Generator
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

On macOS/Linux, activate with `source .venv/bin/activate`.

## How it works

Upload a representative source dataset in the sidebar, select a record count and quality percentage, then choose **Generate Synthetic Data**. At 100%, values closely follow source distributions. Lower quality adds controlled variation such as formatting changes, outliers, new Faker values, and nulls.

This tool is intended for development, testing, and demos. Assess privacy risk before sharing output: source-sampled values may retain characteristics of the original dataset.

## Project layout

```text
Synthetic-Data-Generator/
├── app.py
├── requirements.txt
├── .gitignore
├── utils/
│   ├── generator.py
│   ├── helpers.py
│   ├── pagination.py
│   └── download.py
├── sample_data/
└── screenshots/
```

## Screenshots

Add screenshots after running locally:

- `screenshots/upload-and-profile.png`
- `screenshots/generated-results.png`

## Future enhancements

- Configurable PII masking rules and Faker locales
- Batch-streaming exports for multi-million-row datasets
- Database connectors and saved generation configurations

## License

MIT. Add a `LICENSE` file before publishing to apply it formally.
