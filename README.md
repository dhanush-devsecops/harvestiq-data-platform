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

The platform aims to transform monthly auction, sales and payment records into structured, reliable and auditable business data.

The current focus is on reliable source-data processing, transaction traceability, payment-data quality and preparation for approved pack- and grade-wise analysis.

## 🎯 Business Objectives

| Objective | Phase 1 scope |
|---|---|
| Data Reliability | Account for every source row and maintain traceable validation results. |
| Payment Monitoring | Prepare reliable transaction and payment-date data for approved analysis. |
| Pack & Grade Analysis | Standardise quantities and prepare data for pack- and grade-wise analysis. |
| Auditability | Identify duplicate records, transaction conflicts and unresolved data issues. |
| Privacy | Protect farmer and trader personal information in analytical outputs. |

External market-price benchmarking is not included in the current Phase 1 implementation without further client confirmation and approval.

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

## ⚙️ Technology Stack (Current and Planned)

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

- Source-row accounting and data-quality reporting.
- Quantity standardisation into quintals.
- Duplicate and transaction-conflict investigation.
- Payment-date quality monitoring.
- Pack-wise and grade-wise analysis after business rules are approved.
- Trader payment monitoring after transaction roles and matching rules are confirmed.

External market-price comparison and interest-cost calculations remain outside the current Phase 1 implementation scope until the client confirms and approves the requirements.

## 📁 Project Structure

Current repository structure:

```text
harvestiq-data-platform/
├── config/
├── data/
│   ├── raw/                 # Protected source files (not committed)
│   ├── interim/             # Intermediate reports
│   ├── processed/
│   └── market/
├── docs/
│   ├── TECHNICAL_DESIGN.md
│   ├── TASK_2_IMPLEMENTATION_APPROACH.md
│   └── DECISION_LOG.md
├── src/
│   └── harvestiq/
│       ├── dates.py
│       ├── ingestion.py
│       ├── profiling.py
│       ├── validation.py
│       ├── quality.py
│       ├── duplicate_audit.py
│       ├── units.py
│       └── pipeline.py
├── tests/
├── logs/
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
| Phase 1 | Project environment and repository setup | Completed |
| Phase 2 | Source profiling, ingestion and initial validation | Implemented and tested |
| Phase 3 | Duplicate auditing and quantity standardisation | Implemented and tested |
| Phase 4 | Task 2 row classification and correction audit | Pending client approval and implementation |
| Phase 5 | Transaction matching and business-rule implementation | Pending confirmation |
| Phase 6 | Streamlit dashboard and role-based access | Planned |
| Phase 7 | Final testing, client review and release | Planned |

### Current implementation

- Source ingestion with source-file and source-record traceability.
- Source profiling and data-quality validation.
- Duplicate and transaction-conflict audit reports.
- Privacy-conscious audit report exports.
- Quantity standardisation into quintals.
- Pipeline integration.
- 49 automated tests passing in the latest full test run.

The Task 2 implementation approach is prepared for client review. Final classification, correction auditing and transaction matching are not yet implemented.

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

HarvestIQ has progressed beyond initial environment setup.

### Implemented and tested

- Source ingestion with source-file and source-record traceability.
- Source profiling and data-quality validation.
- Duplicate and transaction-conflict audit reports.
- Privacy-conscious audit report exports.
- Quantity standardisation into quintals:
  - Qtl remains unchanged.
  - Kg is converted to quintals.
  - Box conversion remains pending package mapping.
  - Original quantity and unit values are preserved.
- Processing pipeline integration.

**Automated tests:** 49 passed in the latest full test run.

### Pending work

- Client approval of the Task 2 implementation approach.
- Confirmation of transaction-type mapping to farmer and trader roles.
- Final row classification and correction auditing.
- Approved patti-to-trader-sale matching.
- Consistent anonymised farmer IDs after role and identity verification.
- Role-based dashboard access.
- Streamlit dashboard development and testing.

External market-price benchmarking is not included in the current Phase 1 implementation without further client approval.

Original client source files and confidential transaction data are excluded from Git tracking.

---

<p align="center">
  <strong>HarvestIQ — Turning Auction Data into Business Insights.</strong>
</p>
