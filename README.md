# Auction Data Platform

## Overview
A Python-based data platform environment prepared for auction data processing and analysis.

## Technology Stack
- Python 3.11+
- DuckDB
- Polars
- Pandera

## Project Setup

### 1. Clone the repository
git clone <repository-url>
cd auction-data-platform

### 2. Create virtual environment
uv venv --python 3.11 .venv

### 3. Activate environment
source .venv/bin/activate

### 4. Install dependencies
uv pip install -r requirements.txt

## Verify Installation

python -c 'import duckdb, polars, pandera; print("All libraries imported successfully")'
