# 🌾 HarvestIQ
### Data Foundation & Market Analytics Platform

<p align="center">
  <strong>Building a reliable data foundation for transparent jaggery auctions and smarter market decisions.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11%2B-blue?logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/DuckDB-Analytics-yellow?logo=duckdb&logoColor=black" />
  <img src="https://img.shields.io/badge/Polars-Data%20Processing-CD792C" />
  <img src="https://img.shields.io/badge/Pandera-Data%20Validation-green" />
  <img src="https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B?logo=streamlit&logoColor=white" />
  <img src="https://img.shields.io/badge/Status-In%20Development-orange" />
</p>

---

## 📌 About the Project

**HarvestIQ** is a data foundation and market analytics project being developed for **Panchganga Gul Adat, Kolhapur, Maharashtra**.

The platform aims to transform monthly auction, sales, payment and public market-price records into structured, reliable and actionable business insights.

The primary goal is to help the client understand auction-price fairness, monitor delayed trader payments and identify the performance of different jaggery packs and grades.

## 🎯 Business Objectives

| Objective | What HarvestIQ aims to achieve |
|---|---|
| Auction Fairness | Compare auction prices with same-day Kolhapur market prices for the same colour grade. |
| Payment Monitoring | Understand payment delays between farmer payouts and trader receipts. |
| Money at Risk | Measure funds blocked due to delayed trader settlements and calculate the associated interest cost. |
| Pack & Grade Analysis | Identify which packs and grades generate better business performance. |
| Data Reliability | Account for every source row and maintain documented validation results. |

## 🏗️ Proposed System Architecture

```text
       MONTHLY SOURCE FILES
                 |
                 v
        DATA INGESTION
                 |
                 v
       DATA VALIDATION
          (Pandera)
                 |
                 v
       SOURCE ROW AUDIT
                 |
                 v
       PARQUET STORAGE
                 |
                 v
       DUCKDB ANALYTICS
                 |
                 v
       BUSINESS METRICS
                 |
                 v
       STREAMLIT DASHBOARD
                 |
                 v
       REPORTS & INSIGHTS

   PUBLIC MARKET DATA
   (Agmarknet / data.gov.in)
           |
           v
     MARKET DATA INTEGRATION
           |
           v
       DUCKDB ANALYTICS
```

*Architecture shown above is the proposed Phase 1 design and is subject to client approval.*

## ⚙️ Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.11+ | Core programming language |
| Polars / pandas | Data processing and transformation |
| DuckDB | Analytical database |
| Parquet | Efficient structured data storage |
| Pandera | Data validation and quality checks |
| Streamlit | Interactive analytics dashboard |
| Git & GitHub | Version control and collaboration |
| Docker | Reproducible deployment |
| GitHub Actions | Automated checks |

## 📊 Key Analytics Planned

- Auction price vs. market price comparison.
- Price differences by date and colour grade.
- Trader payment delays.
- Money stuck and associated interest cost.
- Pack-wise and grade-wise performance.
- Data quality and source-row reconciliation.

All business calculations will follow the confirmed client requirements and approved assumptions.

## 📁 Project Structure

The following is the planned repository structure. Directories will be added as the design is finalized.

```text
harvestiq-data-platform/
│
├── config/                 # Project configuration
├── data/
│   ├── raw/                # Protected source data (not committed)
│   ├── interim/            # Intermediate processing data
│   ├── processed/          # Validated analytical data
│   └── market/             # Public market data
│
├── src/
│   ├── ingestion/          # Source file loading
│   ├── validation/         # Data quality checks
│   ├── transformation/     # Data cleaning and transformation
│   ├── market_data/        # Market data integration
│   └── analytics/          # Business metrics
│
├── sql/                    # Analytical SQL queries
├── dashboard/              # Streamlit application
├── tests/                  # Automated tests
├── reports/                # Findings and quality reports
├── logs/                   # Processing logs
│
├── requirements.txt
├── README.md
└── .gitignore
```

## 🚀 Getting Started

### Prerequisites

- Python 3.11 or higher
- Git
- uv (recommended)

### 1. Clone the repository

```bash
git clone https://github.com/dhanush-devsecops/harvestiq-data-platform.git

cd harvestiq-data-platform
```

### 2. Create a virtual environment

```bash
uv venv --python 3.11 .venv
```

### 3. Activate the environment

```bash
source .venv/bin/activate
```

### 4. Install dependencies

```bash
uv pip install -r requirements.txt
```

### 5. Verify the environment

```bash
python -c "import duckdb, polars, pandera; print('HarvestIQ environment ready!')"
```

## 🔄 Development Roadmap

| Phase | Work | Status |
|---|---|---|
| Phase 1 | Project environment and Git setup | Completed |
| Phase 2 | Source data inspection and design approval | In Progress |
| Phase 3 | Data ingestion and validation | Planned |
| Phase 4 | Market data integration | Planned |
| Phase 5 | Analytical tables and business metrics | Planned |
| Phase 6 | Dashboard and reports | Planned |
| Phase 7 | Testing and release | Planned |

## 🔐 Data Privacy & Security

- Farmer identities must be represented using codes in analytical outputs.
- Original client files must remain protected.
- Confidential farmer, trader and payment records must not be committed to this repository.
- Public market data sources and download dates must be documented.
- Processing decisions and data corrections must be auditable.

## 👥 Project Information

| Detail | Information |
|---|---|
| Project | HarvestIQ |
| Release | Phase 1 – Data Foundation and Market Analytics |
| Client | Panchganga Gul Adat |
| Location | Kolhapur, Maharashtra |
| Repository | [harvestiq-data-platform](https://github.com/dhanush-devsecops/harvestiq-data-platform) |
| Version | 1.0.0 |

## 📌 Current Status

HarvestIQ is currently in its initial development and design stage.

The Python environment, core data-processing dependencies and GitHub repository have been initialized. Source-data inspection, technical design approval and subsequent implementation are part of the ongoing project work.

---

<p align="center">
  <strong>HarvestIQ — Turning Auction Data into Business Insights.</strong>
</p>
