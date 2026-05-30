# SK-01 Guided Lab

Customer data engineering pipeline that ingests raw customer exports, standardizes and deduplicates records, validates quality, and exports a golden customer dataset.

## What Changed

The codebase now follows a src-package layout so pipeline logic is grouped by responsibility.

## Project Layout

```
src/shopstream_pipeline/
	config.py
	__main__.py
	pipeline.py
	ingestion/
		ingest.py
		readers.py
	transforms/
		clean.py
	quality/
		validate.py
	reporting/
		visualize.py
	ai/
		ai_inference.py
scripts/
	generate_synthetic_data.py
	run_pipeline.py
```

## Run The Pipeline

1. Generate synthetic input data:

```bash
python scripts/generate_synthetic_data.py
```

2. Run pipeline:

```bash
python scripts/run_pipeline.py
```

Alternative module entrypoint:

```bash
python -m shopstream_pipeline
```

## Outputs

Generated under `data/processed`:

- `golden_customers.parquet`
- `golden_customers.csv`
- `quality_report.csv`
- `customer_quality_report.png`

## Notes

- Configuration is in `src/shopstream_pipeline/config.py`.
- Synthetic data generation is no longer triggered when importing config.
- Optional LLM region inference is available in `src/shopstream_pipeline/ai/ai_inference.py`.
- If you use `python -m shopstream_pipeline`, ensure `src` is on `PYTHONPATH` or install the package in editable mode.
