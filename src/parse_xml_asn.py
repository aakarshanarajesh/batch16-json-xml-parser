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
# 1. Initialize project-based timestamped logging.
# 2. Read external configuration.
# 3. Establish PostgreSQL connection.
# 4. Initialize staging tables.
# 5. Parse incoming XML document.
# 6. Extract root attributes and shipment header.
# 7. Flatten nested shipment line items.
# 8. Calculate shipment valuation.
# 9. Load records into PostgreSQL.
# 10. Validate persisted records and valuation.
# 11. Release resources and log completion time.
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

# Built-in module for reading INI configuration files.
import configparser

# External library for tabular data processing.
import pandas as pd

# NEW MODULE: ElementTree
# Built-in Python module for parsing and traversing XML.
# ET is an alias for the ElementTree module.

import xml.etree.ElementTree as ET

# Class for filesystem path management.
from pathlib import Path

# Class for handling dates and timestamps.
from datetime import datetime

# SQLAlchemy function for database connectivity.
from sqlalchemy import create_engine

# SQLAlchemy class for constructing database URLs.
from sqlalchemy.engine import URL


# ------------------------------------------------------------
# Project path and logging initialization
# ------------------------------------------------------------

# base_dir is a user-defined variable.
# __file__ represents the current Python script.
# resolve() returns the absolute path.
# parent.parent moves from src to the project root.

base_dir = Path(__file__).resolve().parent.parent

# name is a Path property that returns the folder name.

project_folder_name = base_dir.name

# Retrieve the current script name.

script_name = Path(__file__).name

# Construct the configuration file path.

config_path = base_dir / "config" / "settings.ini"

# Initialize the standard project log directory.

log_directory = base_dir / "logs"

# mkdir() creates a directory.
# parents=True creates missing parent directories.
# exist_ok=True avoids an error if the directory exists.

log_directory.mkdir(
    parents=True,
    exist_ok=True
)

# User-defined variable for the combined log file.

log_file = log_directory / "json_xml_parser.log"

# now() returns the current date and time.
# strftime() converts datetime into a formatted string.
# %f represents microseconds.

timestamp = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

# Construct project-based timestamped log filename.

timestamped_log = log_directory / (
    f"{project_folder_name}_{timestamp}.log"
)

# basicConfig() configures the logging system.
# %(message)s displays only the actual message.
# FileHandler writes logs into files.
# StreamHandler displays logs in the terminal.

logging.basicConfig(
    level=logging.INFO,
    format="%(message)s",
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


# ------------------------------------------------------------
# Safe XML document ingestion
# ------------------------------------------------------------

# USER-DEFINED FUNCTION
# Purpose: Parse and validate the incoming XML document.
# xml_input_file is a user-defined parameter.

def read_xml_file(xml_input_file):

    try:

        # NEW FUNCTION: ET.parse()
        # Reads an XML file and creates an ElementTree object.
        # tree is a user-defined variable.

        tree = ET.parse(xml_input_file)

        # NEW METHOD: getroot()
        # Returns the top-level XML element.
        # root is a user-defined variable.

        root = tree.getroot()

        # NEW ATTRIBUTE: tag
        # Returns the name of an XML element.

        if root.tag != "AdvanceShippingNotice":

            raise ValueError(
                f"Unexpected XML root tag: {root.tag}"
            )

        return root

    # NEW EXCEPTION CLASS: ET.ParseError
    # Handles malformed XML syntax.

    except ET.ParseError as error:

        logging.error(
            f"Malformed XML document: {error}"
        )

        raise

    except FileNotFoundError:

        logging.error(
            f"XML file not found: {xml_input_file}"
        )

        raise


# ------------------------------------------------------------
# XML attribute and shipment header extraction
# ------------------------------------------------------------

# USER-DEFINED FUNCTION
# Purpose: Extract ASN-level and dispatch-level metadata.
# root is a user-defined function parameter.

def extract_asn_header(root):

    # NEW METHOD: XML Element.get()
    # Retrieves an attribute from an XML element.
    # Returns None if the attribute does not exist.

    asn_id = root.get("asn_id")

    supplier_name = root.get("supplier")

    # NEW METHOD: find()
    # Finds the first matching child element.
    # Returns None if the element is not found.

    shipment_header = root.find(
        "ShipmentHeader"
    )

    # Validate whether the shipment header exists.

    if shipment_header is None:

        raise ValueError(
            "ShipmentHeader element is missing"
        )

    # Extract the dispatch_date attribute.

    dispatch_date = shipment_header.get(
        "dispatch_date"
    )

    # all() is a built-in Python function.
    # Returns True if all supplied values are truthy.

    if not all([
        asn_id,
        supplier_name,
        dispatch_date
    ]):

        raise ValueError(
            "Missing mandatory ASN header attributes"
        )

    # NEW METHOD: strptime()
    # Converts a formatted string into a datetime object.
    # date() extracts only the date portion.

    dispatch_date = datetime.strptime(
        dispatch_date,
        "%Y-%m-%d"
    ).date()

    # header_data is a user-defined dictionary.
    # Stores parent shipment metadata.

    header_data = {
        "asn_id": asn_id,
        "supplier_name": supplier_name,
        "dispatch_date": dispatch_date
    }

    logging.info(
        f"ASN ID: {asn_id}"
    )

    logging.info(
        f"Supplier: {supplier_name}"
    )

    logging.info(
        f"Dispatch date: {dispatch_date}"
    )

    return header_data


# ------------------------------------------------------------
# XML line-item extraction and relational flattening
# ------------------------------------------------------------

# USER-DEFINED FUNCTION
# Purpose: Flatten nested XML items and calculate valuation.
# root and header_data are user-defined parameters.

def flatten_xml_items(root, header_data):

    # User-defined empty list for flattened records.

    flattened_records = []

    # NEW METHOD: findall()
    # Returns a list of all matching XML elements.

    # NEW CONCEPT: Relative XPath
    # "." represents the current element.
    # "./Items/Item" selects Item elements inside Items.

    items = root.findall(
        "./Items/Item"
    )

    # Validate that shipment line items exist.

    if not items:

        raise ValueError(
            "No shipment line items found"
        )

    # item is a user-defined loop variable.

    for item in items:

        # NEW METHOD: findtext()
        # Retrieves text from the first matching child tag.
        # default="" returns an empty string if missing.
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

        # int() converts a string into an integer.

        shipped_vials = int(shipped_vials)

        # float() converts a string into a floating-point number.

        unit_cost_usd = float(unit_cost_usd)

        # Validate that shipped quantity is positive.

        if shipped_vials <= 0:

            raise ValueError(
                f"Invalid shipped quantity: {drug_code}"
            )

        # math.isfinite() rejects NaN and infinity.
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
        # Combine parent ASN metadata with child item details.
        # record is a user-defined dictionary.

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

    # DataFrame() converts dictionaries into rows and columns.
    # flattened_df is a user-defined DataFrame variable.

    flattened_df = pd.DataFrame(
        flattened_records
    )

    # empty is a Pandas DataFrame property.

    if flattened_df.empty:

        raise ValueError(
            "No flattened XML records available"
        )

    # sum() is a Pandas Series method.
    # Calculates the total of a column.

    total_vials = int(
        flattened_df["shipped_vials"].sum()
    )

    total_asn_value = round(
        flattened_df["line_total_usd"].sum(),
        2
    )

    logging.info(
        f"Total line items: {len(flattened_df)}"
    )

    logging.info(
        f"Total shipped vials: {total_vials}"
    )

    # NEW FORMATTING: :,.2f
    # Comma adds thousands separators.
    # .2f displays two decimal places.

    logging.info(
        f"Total ASN valuation: USD {total_asn_value:,.2f}"
    )

    return flattened_df


# ------------------------------------------------------------
# Transactional database persistence
# ------------------------------------------------------------

# USER-DEFINED FUNCTION
# Purpose: Store flattened XML records in PostgreSQL.
# conn and flattened_df are user-defined parameters.

def persist_xml_data(conn, flattened_df):

    # TRUNCATE removes existing staging records.
    # RESTART IDENTITY resets the serial ID sequence.

    conn.exec_driver_sql(
        """
        TRUNCATE TABLE stg_xml_supplier_asn
        RESTART IDENTITY
        """
    )

    # to_sql() is a Pandas DataFrame method.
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


# ------------------------------------------------------------
# Database validation
# ------------------------------------------------------------

# USER-DEFINED FUNCTION
# Purpose: Verify persisted records and shipment valuation.

def validate_xml_data(conn, flattened_df):

    # scalar_one() retrieves exactly one scalar result.

    loaded_count = conn.exec_driver_sql(
        """
        SELECT COUNT(*)
        FROM stg_xml_supplier_asn
        """
    ).scalar_one()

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

    total_vials = conn.exec_driver_sql(
        """
        SELECT COALESCE(
            SUM(shipped_vials),
            0
        )
        FROM stg_xml_supplier_asn
        """
    ).scalar_one()

    # Calculate expected values from the DataFrame.

    expected_value = round(
        flattened_df["line_total_usd"].sum(),
        2
    )

    expected_vials = int(
        flattened_df["shipped_vials"].sum()
    )

    # Verify database row count.

    if loaded_count != len(flattened_df):

        raise RuntimeError(
            "XML database row count mismatch"
        )

    # Verify persisted shipment quantity.

    if total_vials != expected_vials:

        raise RuntimeError(
            "XML shipment quantity mismatch"
        )

    # Verify database valuation.
    # float() converts the PostgreSQL Decimal result.

    if (
        round(float(total_asn_value), 2)
        != expected_value
    ):

        raise RuntimeError(
            "XML database valuation mismatch"
        )

    logging.info(
        f"Total records loaded: {loaded_count}"
    )

    logging.info(
        f"Verified shipped vials: {total_vials}"
    )

    logging.info(
        f"Verified ASN valuation: USD {total_asn_value:,.2f}"
    )


# ============================================================
# MAIN FUNCTION - PIPELINE EXECUTION
# ============================================================

# USER-DEFINED FUNCTION
# Purpose: Control the complete XML execution sequence.

def main():

    # User-defined variables.
    # current_step identifies the executing step.

    engine = None

    current_step = 1

    start_time = datetime.now().strftime(
        "%d/%m/%Y %H:%M:%S"
    )

    logging.info(
        f"\n{script_name} started at {start_time}"
    )

    try:

        # ----------------------------------------------------
        # Configuration loading
        # ----------------------------------------------------

        logging.info(
            "\nstep_1: Reading configuration file started."
        )

        # ConfigParser() creates a configuration reader.
        # interpolation=None allows literal % characters.

        config = configparser.ConfigParser(
            interpolation=None
        )

        if not config.read(
            config_path,
            encoding="utf-8"
        ):

            raise FileNotFoundError(
                f"Configuration file not found: {config_path}"
            )

        # Extract configured file paths.

        xml_input_file = (
            base_dir / config["paths"]["xml_input_file"]
        )

        sql_init_file = (
            base_dir / config["paths"]["sql_init_file"]
        )

        # Verify the configured combined log path.

        configured_log_file = (
            base_dir / config["paths"]["log_file"]
        )

        if configured_log_file.resolve() != log_file.resolve():

            raise ValueError(
                "Configured log path does not match project log path"
            )

        # Extract database credentials.

        host = config["database"]["host"]
        port = config["database"]["port"]
        dbname = config["database"]["dbname"]
        user = config["database"]["user"]
        password = config["database"]["password"]

        logging.info(
            "step_1 completed successfully."
        )


        # ----------------------------------------------------
        # Database connection
        # ----------------------------------------------------

        current_step = 2

        logging.info(
            "\nstep_2: Connecting to PostgreSQL started."
        )

        # URL.create() constructs the connection URL.

        database_url = URL.create(
            drivername="postgresql+psycopg2",
            username=user,
            password=password,
            host=host,
            port=int(port),
            database=dbname
        )

        # create_engine() creates a SQLAlchemy engine.

        engine = create_engine(database_url)

        # connect() establishes a database connection.

        with engine.connect() as conn:

            conn.exec_driver_sql("SELECT 1")

        logging.info(
            "step_2 connected to PostgreSQL successfully."
        )


        # ----------------------------------------------------
        # Schema initialization
        # ----------------------------------------------------

        current_step = 3

        logging.info(
            "\nstep_3: Initializing staging tables started."
        )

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
            "step_3 completed successfully."
        )


        # ----------------------------------------------------
        # XML source loading
        # ----------------------------------------------------

        current_step = 4

        logging.info(
            "\nstep_4: Reading XML file started."
        )

        root = read_xml_file(xml_input_file)

        logging.info(
            "step_4 completed successfully."
        )


        # ----------------------------------------------------
        # ASN header extraction
        # ----------------------------------------------------

        current_step = 5

        logging.info(
            "\nstep_5: Extracting ASN header details started."
        )

        header_data = extract_asn_header(root)

        logging.info(
            "step_5 completed successfully."
        )


        # ----------------------------------------------------
        # XML flattening and valuation
        # ----------------------------------------------------

        current_step = 6

        logging.info(
            "\nstep_6: Flattening XML items "
            "and calculating valuation started."
        )

        flattened_df = flatten_xml_items(
            root,
            header_data
        )

        logging.info(
            "step_6 completed successfully."
        )


        # ----------------------------------------------------
        # Database loading and validation
        # ----------------------------------------------------

        # Loading and validation occur within the
        # same atomic transaction.
        # An exception automatically rolls back loading.

        with engine.begin() as conn:

            current_step = 7

            logging.info(
                "\nstep_7: Loading records into "
                "stg_xml_supplier_asn started."
            )

            persist_xml_data(
                conn,
                flattened_df
            )

            logging.info(
                "step_7 completed successfully."
            )

            current_step = 8

            logging.info(
                "\nstep_8: Validating staging table started."
            )

            validate_xml_data(
                conn,
                flattened_df
            )

        # Transaction commits after successful validation.

        logging.info(
            "step_8 validation successfully completed."
        )

        return 0

    except Exception as error:

        # error is a user-defined exception variable.

        logging.error(
            f"step_{current_step} failed: {error}"
        )

        logging.error(
            f"{script_name} failed at "
            f"{datetime.now().strftime('%d/%m/%Y %H:%M:%S')}"
        )

        return 1

    finally:

        # finally executes regardless of success or failure.
        # dispose() releases database connection resources.

        if engine is not None:

            engine.dispose()


# __name__ is a special Python variable.
# Executes main() when the script is run directly.

if __name__ == "__main__":

    # exit_code is a user-defined variable.

    exit_code = main()

    if exit_code == 0:

        logging.info(
            f"\n{script_name} completed at "
            f"{datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\n"
        )

    sys.exit(exit_code)