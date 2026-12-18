# Batch 16 Python Task 4 — Parsing JSON and XML Feeds

## Project Overview

This project implements semi-structured data ingestion for pharmaceutical cold-chain logistics and supplier shipment management using Python and PostgreSQL.

## Business Scenario

IoT devices generate nested JSON temperature telemetry, while pharmaceutical suppliers provide hierarchical XML Advance Shipping Notices. These feeds are parsed, flattened, validated and loaded into relational staging tables.

## Part 1 — JSON Cold-Chain Telemetry Parser

- Read nested JSON data using json.load().
- Handle malformed payloads using JSONDecodeError.
- Extract shipment metadata and nested sensor readings.
- Flatten hierarchical records into a Pandas DataFrame.
- Apply cold-chain temperature compliance rules.
- Load validated records into PostgreSQL.

## Part 2 — XML Supplier ASN Parser

- Parse XML documents using ElementTree.
- Handle malformed XML using ParseError.
- Extract root attributes and shipment header details.
- Traverse nested shipment line items.
- Calculate individual and total shipment valuation.
- Load flattened records into PostgreSQL.

## Technologies Used

Python, Pandas, JSON, XML ElementTree, SQLAlchemy, PostgreSQL, ConfigParser, Pathlib, Logging and GitHub.

## Project Structure

- config/ — External configuration and example settings.
- data/incoming/ — Sample JSON and XML feeds.
- sql/ — PostgreSQL staging table definitions.
- src/ — JSON and XML parsing scripts.
- logs/ — Runtime execution logs.

## Setup Instructions

1. Create or activate a Python virtual environment.
2. Install dependencies using `python -m pip install -r requirements.txt`.
3. Copy config/settings.example.ini to config/settings.ini.
4. Update local PostgreSQL credentials.
5. Ensure the pharma_ops_db database exists.

## Execution

JSON parser:

`python src/parse_json_telemetry.py`

XML parser:

`python src/parse_xml_asn.py`

## Business Rules

Temperatures between 2.0°C and 8.0°C, inclusive, are classified as SAFE. Temperatures outside this range are classified as EXCURSION_BREACH.

Shipment line valuation is calculated by multiplying shipped vial quantity by unit cost.

## Target Database Tables

- stg_json_cold_chain
- stg_xml_supplier_asn

## Expected Verification Results

| Metric | Expected result |
|---|---:|
| JSON shipments | 2 |
| Flattened JSON records | 4 |
| Safe temperature readings | 2 |
| Temperature excursion breaches | 2 |
| XML line items | 3 |
| Total shipped vials | 230 |
| Total ASN valuation | USD 162,600.00 |

## Logging

The application generates a combined execution log and individual timestamped log files. Each log contains the project folder name, timestamp, logging level and numbered execution steps.

## Transactional Persistence

Each parser truncates and reloads its respective staging table within a single atomic database transaction. Failed transactions are rolled back.

## Idempotency

Repeated executions do not generate duplicate business records.

## Error Handling

Malformed JSON and XML payloads are handled using JSONDecodeError and ElementTree ParseError respectively. Mandatory metadata and numeric values are validated before database loading.

## Security

Local configuration credentials and generated runtime logs are excluded from Git version control.

## Author

Aakarshana R — Batch 16, Agilisium Bootcamp.

## Mentor

MadhanPrasad Mathivanan.