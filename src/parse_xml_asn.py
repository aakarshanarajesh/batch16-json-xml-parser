# ============================================================
# Script Name   : parse_xml_asn.py
# Objective     : Parse hierarchical XML supplier ASN,
#                 flatten shipment line items, calculate
#                 valuation and load records into PostgreSQL.
# Created By    : Aakarshana R
# Created Date  : 18-12-2026
# Modified By   : Aakarshana R
# Modified Date : 18-12-2026
# Comments      : Batch 16 Python Task 4
# ============================================================


# ============================================================
# PSEUDOCODE
# ============================================================
# 1. Import required libraries.
# 2. Read external configuration.
# 3. Initialize project-based timestamped logging.
# 4. Establish PostgreSQL connection.
# 5. Initialize database staging tables.
# 6. Parse XML document with exception handling.
# 7. Extract root attributes and shipment header.
# 8. Extract and flatten nested line items.
# 9. Calculate individual line-item valuation.
# 10. Truncate and reload the XML staging table.
# 11. Verify persisted records and shipment valuation.
# 12. Log execution summary and release resources.
# ============================================================


# ============================================================
# PART 2: XML SUPPLIER ASN PARSER
# ============================================================


# ------------------------------------------------------------
# Import required libraries
# ------------------------------------------------------------

# Built-in module for program execution.
import sys

# Built-in module for mathematical validation.
import math

# Built-in module for execution logging.
import logging

# Built-in module for reading INI files.
import configparser

# External library for tabular data processing.
import pandas as pd


# NEW MODULE: ElementTree
# Built-in Python module for parsing and traversing XML.
# ET is an alias used to access the module.

import xml.etree.ElementTree as ET


# Class used for filesystem path management.
from pathlib import Path

# Class used for date and timestamp handling.
from datetime import datetime

# SQLAlchemy function for database connectivity.
from sqlalchemy import create_engine

# SQLAlchemy class for constructing connection URLs.
from sqlalchemy.engine import URL


# ------------------------------------------------------------
# Configuration and logging setup
# ------------------------------------------------------------

# base_dir is a user-defined variable.
# __file__ represents the current script.
# parent.parent moves from src to the project root.

base_dir = Path(__file__).resolve().parent.parent


# name is a Path property that returns the folder name.

project_folder_name = base_dir.name


# Construct the configuration file path.

config_path = base_dir / "config" / "settings.ini"


# ConfigParser() creates a configuration reader object.
# interpolation=None allows literal % characters.

config = configparser.ConfigParser(interpolation=None)


# read() reads the external INI configuration file.

if not config.read(config_path, encoding="utf-8"):

    raise FileNotFoundError(
        f"Configuration file not found: {config_path}"
    )


# Extract configured file paths.
# All variables below are user-defined.

xml_input_file = (
    base_dir / config["paths"]["xml_input_file"]
)

sql_init_file = (
    base_dir / config["paths"]["sql_init_file"]
)

log_file = (
    base_dir / config["paths"]["log_file"]
)


# Create the log directory if it does not exist.

log_file.parent.mkdir(
    parents=True,
    exist_ok=True
)


# now() returns the current date and time.
# strftime() formats the datetime as a string.
# Microseconds distinguish separate executions.

timestamp = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)


# Construct the project-based timestamped log filename.

timestamped_log = log_file.parent / (
    f"{project_folder_name}_{timestamp}.log"
)


# Configure combined file, timestamped file
# and console logging.

logging.basicConfig(
    level=logging.INFO,
    format=(
        f"{project_folder_name} | "
        "%(asctime)s | %(levelname)s | %(message)s"
    ),
    handlers=[
        logging.FileHandler(
            log_file,
            encoding="utf-8"
        ),
        logging.FileHandler(
            timestamped_log,
            encoding="utf-8"
        ),
        logging.StreamHandler(sys.stdout)
    ]
)


logging.info("=" * 70)
logging.info("XML SUPPLIER ASN PIPELINE STARTED")
logging.info("=" * 70)

logging.info("STEP 1: CONFIGURATION AND LOGGING SETUP")


# Extract database credentials from configuration.
# These are user-defined variables.

host = config["database"]["host"]
port = config["database"]["port"]
dbname = config["database"]["dbname"]
user = config["database"]["user"]
password = config["database"]["password"]


logging.info(
    "Configuration loaded successfully"
)

logging.info(
    "Project folder: %s",
    project_folder_name
)

logging.info(
    "Timestamped log file: %s",
    timestamped_log.name
)


# ------------------------------------------------------------
# Database connection and schema initialization
# ------------------------------------------------------------

logging.info("STEP 2: DATABASE CONNECTION")


# URL.create() constructs the database connection URL.

database_url = URL.create(
    drivername="postgresql+psycopg2",
    username=user,
    password=password,
    host=host,
    port=int(port),
    database=dbname
)


# Initialize the user-defined database engine variable.

engine = None

try:

    # Create the SQLAlchemy database engine.

    engine = create_engine(database_url)


    # connect() establishes a database connection.

    with engine.connect() as conn:

        logging.info(
            "PostgreSQL connection established successfully"
        )


    logging.info("STEP 3: SCHEMA INITIALIZATION")


    # read_text() reads the SQL file as a string.

    sql_script = sql_init_file.read_text(
        encoding="utf-8"
    )


    # Validate that the SQL file is not empty.

    if not sql_script.strip():

        raise ValueError(
            "SQL initialization file is empty"
        )


    # Execute SQL within a managed transaction.

    with engine.begin() as conn:

        conn.exec_driver_sql(sql_script)


    logging.info(
        "Both staging tables initialized successfully"
    )


except Exception:

    logging.exception(
        "Database initialization failed"
    )


    # dispose() releases database connection resources.

    if engine is not None:

        engine.dispose()


    # Terminate execution with failure status.

    sys.exit(1)


# ------------------------------------------------------------
# Safe XML document ingestion
# ------------------------------------------------------------

# USER-DEFINED FUNCTION
# Purpose: Parse and validate the incoming XML document.

def read_xml_file():

    try:

        # NEW CONCEPT: ET.parse()
        # Reads an XML file and creates an ElementTree object.
        # tree is a user-defined variable.

        tree = ET.parse(xml_input_file)


        # NEW CONCEPT: getroot()
        # Returns the top-level XML element.
        # root is a user-defined variable.

        root = tree.getroot()


        # NEW PROPERTY / ATTRIBUTE: tag
        # Returns the name of an XML element.
        # Expected root tag is AdvanceShippingNotice.

        if root.tag != "AdvanceShippingNotice":

            raise ValueError(
                f"Unexpected XML root tag: {root.tag}"
            )


        logging.info(
            "XML file loaded successfully: %s",
            xml_input_file.name
        )

        logging.info(
            "XML root element: %s",
            root.tag
        )

        return root


    # NEW CONCEPT: ET.ParseError
    # Exception class used to handle malformed XML syntax.

    except ET.ParseError as error:

        logging.error(
            "Malformed XML document: %s",
            error
        )

        raise


    except FileNotFoundError:

        logging.error(
            "XML input file not found: %s",
            xml_input_file
        )

        raise


# ------------------------------------------------------------
# XML attribute and shipment header extraction
# ------------------------------------------------------------

# USER-DEFINED FUNCTION
# Purpose: Extract ASN-level and dispatch-level metadata.
# root is a user-defined function parameter.

def extract_asn_header(root):

    # NEW CONCEPT: XML Element.get()
    # Retrieves an attribute from an XML element.
    # Returns None by default if the attribute is missing.

    asn_id = root.get("asn_id")

    supplier_name = root.get("supplier")


    # NEW CONCEPT: find()
    # Finds the first matching child element.
    # Returns None if the element is not found.

    shipment_header = root.find(
        "ShipmentHeader"
    )


    # Validate the existence of the shipment header.

    if shipment_header is None:

        raise ValueError(
            "ShipmentHeader element is missing"
        )


    # Extract the dispatch_date attribute.

    dispatch_date = shipment_header.get(
        "dispatch_date"
    )


    # all() checks whether all supplied values are truthy.

    if not all([
        asn_id,
        supplier_name,
        dispatch_date
    ]):

        raise ValueError(
            "Missing mandatory ASN header attributes"
        )


    # NEW CONCEPT: strptime()
    # Converts a formatted string into a datetime object.
    # date() extracts only the date portion.

    dispatch_date = datetime.strptime(
        dispatch_date,
        "%Y-%m-%d"
    ).date()


    # Create a dictionary containing shipment metadata.
    # header_data is a user-defined dictionary variable.

    header_data = {
        "asn_id": asn_id,
        "supplier_name": supplier_name,
        "dispatch_date": dispatch_date
    }


    logging.info(
        "ASN ID: %s",
        asn_id
    )

    logging.info(
        "Supplier name: %s",
        supplier_name
    )

    logging.info(
        "Dispatch date: %s",
        dispatch_date
    )

    return header_data


# ------------------------------------------------------------
# XML line-item extraction and relational flattening
# ------------------------------------------------------------

# USER-DEFINED FUNCTION
# Purpose: Extract nested XML items and calculate valuation.
# root and header_data are user-defined function parameters.

def flatten_xml_items(root, header_data):

    # User-defined list for storing flattened XML records.

    flattened_records = []


    # NEW CONCEPT: findall()
    # Returns a list of all matching XML elements.

    # NEW CONCEPT: Relative XPath
    # "." represents the current element.
    # "./Items/Item" selects Item elements inside Items.

    items = root.findall(
        "./Items/Item"
    )


    # Validate that line items exist.

    if not items:

        raise ValueError(
            "No shipment line items found"
        )


    logging.info(
        "Total XML line items received: %d",
        len(items)
    )


    # Iterate through each Item element.
    # item is a user-defined loop variable.

    for item in items:

        # NEW CONCEPT: findtext()
        # Retrieves text from the first matching child tag.
        # default="" returns an empty string if the tag
        # does not exist.
        # strip() removes surrounding whitespace.

        drug_code = item.findtext(
            "drug_code",
            default=""
        ).strip()

        batch_no = item.findtext(
            "batch_no",
            default=""
        ).strip()

        shipped_vials = item.findtext(
            "shipped_vials",
            default=""
        ).strip()

        unit_cost_usd = item.findtext(
            "unit_cost_usd",
            default=""
        ).strip()


        # Validate mandatory line-item values.

        if not all([
            drug_code,
            batch_no,
            shipped_vials,
            unit_cost_usd
        ]):

            raise ValueError(
                "Missing mandatory XML line-item values"
            )


        # int() is a built-in type conversion function.
        # Converts a string into an integer.

        shipped_vials = int(shipped_vials)


        # float() converts a string into a floating-point number.

        unit_cost_usd = float(unit_cost_usd)


        # Validate that shipped quantity is positive.

        if shipped_vials <= 0:

            raise ValueError(
                f"Invalid shipped quantity: {drug_code}"
            )


        # isfinite() checks whether the number is finite.
        # Validate that unit cost is non-negative.

        if (
            not math.isfinite(unit_cost_usd)
            or unit_cost_usd < 0
        ):

            raise ValueError(
                f"Invalid unit cost: {drug_code}"
            )


        # BUSINESS RULE:
        # Line valuation = Shipped quantity * Unit cost.
        # round() is a built-in Python function.
        # Rounds the result to two decimal places.

        line_total_usd = round(
            shipped_vials * unit_cost_usd,
            2
        )


        # RELATIONAL FLATTENING:
        # Combine parent ASN metadata with individual
        # child item details into a single record.
        # record is a user-defined dictionary variable.

        record = {
            "asn_id": header_data["asn_id"],
            "supplier_name": header_data["supplier_name"],
            "dispatch_date": header_data["dispatch_date"],
            "drug_code": drug_code,
            "batch_no": batch_no,
            "shipped_vials": shipped_vials,
            "unit_cost_usd": unit_cost_usd,
            "line_total_usd": line_total_usd
        }


        # append() adds each record to the list.

        flattened_records.append(record)


        logging.info(
            "Processed drug %s | Vials: %d | "
            "Line total: USD %.2f",
            drug_code,
            shipped_vials,
            line_total_usd
        )


    # Convert the list of dictionaries into a DataFrame.
    # flattened_df is a user-defined DataFrame variable.

    flattened_df = pd.DataFrame(
        flattened_records
    )


    # sum() is a Pandas Series method.
    # Calculates the total of the line_total_usd column.

    total_asn_value = round(
        flattened_df["line_total_usd"].sum(),
        2
    )


    logging.info(
        "Total flattened XML records: %d",
        len(flattened_df)
    )


    # NEW FORMATTING: :,.2f
    # Comma adds thousands separators.
    # .2f displays two decimal places.
    # Example: 162600 becomes 162,600.00.

    logging.info(
        "Calculated ASN valuation: USD %s",
        f"{total_asn_value:,.2f}"
    )


    # to_string() converts DataFrame into readable text.

    logging.info(
        "Flattened XML records:\n%s",
        flattened_df.to_string(index=False)
    )

    return flattened_df


# ------------------------------------------------------------
# Transactional and idempotent database persistence
# ------------------------------------------------------------

# USER-DEFINED FUNCTION
# Purpose: Store flattened XML records in PostgreSQL.

def persist_xml_data(flattened_df):

    # Start an atomic database transaction.
    # Successful execution commits the transaction.
    # An exception automatically rolls it back.

    with engine.begin() as conn:

        # Remove existing XML staging records.
        # Reset the auto-generated ID sequence.

        conn.exec_driver_sql(
            """
            TRUNCATE TABLE stg_xml_supplier_asn
            RESTART IDENTITY
            """
        )


        logging.info(
            "Existing XML staging records truncated"
        )


        # to_sql() inserts DataFrame records into PostgreSQL.
        # append inserts into the existing table.
        # index=False excludes the DataFrame index.
        # method="multi" inserts multiple rows together.

        flattened_df.to_sql(
            name="stg_xml_supplier_asn",
            con=conn,
            if_exists="append",
            index=False,
            method="multi"
        )


        # scalar_one() retrieves exactly one scalar result.

        loaded_count = conn.exec_driver_sql(
            """
            SELECT COUNT(*)
            FROM stg_xml_supplier_asn
            """
        ).scalar_one()


        # Validate persisted row count.

        if loaded_count != len(flattened_df):

            raise RuntimeError(
                "XML database row count mismatch"
            )


        # Retrieve total shipment valuation from PostgreSQL.
        # SUM() calculates the total.
        # COALESCE() replaces a NULL result with zero.

        total_asn_value = conn.exec_driver_sql(
            """
            SELECT COALESCE(
                SUM(line_total_usd),
                0
            )
            FROM stg_xml_supplier_asn
            """
        ).scalar_one()


        # Calculate expected valuation from the DataFrame.

        expected_value = round(
            flattened_df["line_total_usd"].sum(),
            2
        )


        # Compare database valuation with DataFrame valuation.
        # float() converts the PostgreSQL Decimal result.

        if (
            round(float(total_asn_value), 2)
            != expected_value
        ):

            raise RuntimeError(
                "XML database valuation mismatch"
            )


    # Transaction commits after successful verification.

    logging.info(
        "XML transaction committed successfully"
    )

    logging.info(
        "Total XML rows persisted: %d",
        loaded_count
    )

    logging.info(
        "Verified shipment valuation: USD %s",
        f"{total_asn_value:,.2f}"
    )


    # Return both values as a tuple.

    return loaded_count, total_asn_value


# ============================================================
# MAIN FUNCTION - PIPELINE EXECUTION
# ============================================================

# USER-DEFINED FUNCTION
# Purpose: Control the complete XML pipeline.

def main():

    try:

        logging.info("STEP 4: XML SOURCE LOADING")

        root = read_xml_file()


        logging.info(
            "STEP 5: ATTRIBUTE AND HEADER EXTRACTION"
        )

        header_data = extract_asn_header(
            root
        )


        logging.info(
            "STEP 6: LINE-ITEM FLATTENING AND VALUATION"
        )

        flattened_df = flatten_xml_items(
            root,
            header_data
        )


        logging.info(
            "STEP 7: TRANSACTIONAL DATABASE LOADING"
        )


        # Tuple unpacking assigns returned values
        # to separate user-defined variables.

        loaded_count, total_asn_value = (
            persist_xml_data(flattened_df)
        )


        logging.info("STEP 8: EXECUTION SUMMARY")

        logging.info(
            "Total ASN documents processed: 1"
        )

        logging.info(
            "Total shipment line items persisted: %d",
            loaded_count
        )

        logging.info(
            "Total shipped vials: %d",
            flattened_df["shipped_vials"].sum()
        )

        logging.info(
            "Total ASN value: USD %s",
            f"{total_asn_value:,.2f}"
        )

        logging.info(
            "XML PIPELINE COMPLETED SUCCESSFULLY"
        )

        return 0


    except Exception:

        logging.exception(
            "XML pipeline execution failed"
        )

        return 1


    finally:

        # finally executes whether the pipeline
        # succeeds or fails.

        logging.info("RESOURCE CLEANUP")

        engine.dispose()

        logging.info(
            "Database connection resources released"
        )

        logging.info("=" * 70)


# __name__ is a special Python variable.
# Execute main() when the script is run directly.

if __name__ == "__main__":

    sys.exit(main())