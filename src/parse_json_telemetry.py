# ============================================================
# Script Name   : parse_json_telemetry.py
# Objective     : Parse nested JSON cold-chain telemetry,
#                 flatten sensor readings, validate temperature
#                 compliance and load records into PostgreSQL.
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
# 6. Read JSON data with exception handling.
# 7. Extract shipment metadata and nested sensor readings.
# 8. Flatten nested JSON into relational records.
# 9. Apply cold-chain compliance rules.
# 10. Truncate and reload the JSON staging table.
# 11. Verify persisted records and excursion counts.
# 12. Log execution summary and release resources.
# ============================================================


# ============================================================
# PART 1: JSON COLD-CHAIN TELEMETRY PARSER
# ============================================================


# ------------------------------------------------------------
# Import required libraries
# ------------------------------------------------------------

# Built-in module for reading JSON files.
import json

# Built-in module for controlling program execution.
import sys

# Built-in module for mathematical validation.
import math

# Built-in module for recording execution details.
import logging

# Built-in module for reading configuration files.
import configparser

# External library for tabular data processing.
# pd is an alias for pandas.
import pandas as pd

# Path class is used for filesystem path management.
from pathlib import Path

# datetime class is used for timestamp generation.
from datetime import datetime

# SQLAlchemy function for database connectivity.
from sqlalchemy import create_engine

# SQLAlchemy class for constructing connection URLs.
from sqlalchemy.engine import URL


# ------------------------------------------------------------
# Configuration and logging setup
# ------------------------------------------------------------

# base_dir is a user-defined variable.
# __file__ represents the current Python script.
# resolve() returns the absolute path.
# parent.parent moves from src to the project root.

base_dir = Path(__file__).resolve().parent.parent


# name is a Path property that returns the folder name.

project_folder_name = base_dir.name


# Construct the configuration file path.

config_path = base_dir / "config" / "settings.ini"


# ConfigParser() creates a configuration reader object.
# interpolation=None prevents special characters such as %
# in passwords from being interpreted as placeholders.

config = configparser.ConfigParser(interpolation=None)


# read() is a ConfigParser method used to read INI files.

if not config.read(config_path, encoding="utf-8"):

    raise FileNotFoundError(
        f"Configuration file not found: {config_path}"
    )


# Extract configured file paths.
# All the variables below are user-defined.

json_input_file = (
    base_dir / config["paths"]["json_input_file"]
)

sql_init_file = (
    base_dir / config["paths"]["sql_init_file"]
)

log_file = (
    base_dir / config["paths"]["log_file"]
)


# mkdir() is a Path method for creating directories.
# parents=True creates missing parent directories.
# exist_ok=True avoids an error if the directory exists.

log_file.parent.mkdir(
    parents=True,
    exist_ok=True
)


# now() returns the current date and time.
# strftime() converts datetime into a formatted string.
# %Y = Year, %m = Month, %d = Day.
# %H = Hour, %M = Minute, %S = Second.
# %f = Microseconds.

timestamp = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)


# Create a timestamped log filename using the project name.

timestamped_log = log_file.parent / (
    f"{project_folder_name}_{timestamp}.log"
)


# basicConfig() configures the logging system.
# FileHandler writes log messages into files.
# StreamHandler displays messages in the terminal.
# INFO records informational messages and higher levels.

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
logging.info("JSON COLD-CHAIN TELEMETRY PIPELINE STARTED")
logging.info("=" * 70)

logging.info("STEP 1: CONFIGURATION AND LOGGING SETUP")


# Extract database credentials.
# These are user-defined variables.

host = config["database"]["host"]
port = config["database"]["port"]
dbname = config["database"]["dbname"]
user = config["database"]["user"]
password = config["database"]["password"]


# getfloat() is a ConfigParser method.
# It retrieves configuration values as floating-point numbers.

min_safe_temp_c = config.getfloat(
    "compliance",
    "min_safe_temp_c"
)

max_safe_temp_c = config.getfloat(
    "compliance",
    "max_safe_temp_c"
)


# isfinite() is a math module function.
# It checks whether a number is finite.
# It rejects invalid values such as NaN and infinity.

if (
    not math.isfinite(min_safe_temp_c)
    or not math.isfinite(max_safe_temp_c)
    or min_safe_temp_c > max_safe_temp_c
):

    logging.error("Invalid temperature thresholds")
    sys.exit(1)


logging.info("Configuration loaded successfully")

logging.info(
    "Project folder: %s",
    project_folder_name
)

logging.info(
    "Timestamped log file: %s",
    timestamped_log.name
)

logging.info(
    "Minimum safe temperature: %.2f C",
    min_safe_temp_c
)

logging.info(
    "Maximum safe temperature: %.2f C",
    max_safe_temp_c
)


# ------------------------------------------------------------
# Database connection and schema initialization
# ------------------------------------------------------------

logging.info("STEP 2: DATABASE CONNECTION")


# URL.create() is a SQLAlchemy method.
# It constructs the database connection URL safely.

database_url = URL.create(
    drivername="postgresql+psycopg2",
    username=user,
    password=password,
    host=host,
    port=int(port),
    database=dbname
)


# engine is a user-defined variable.
# None indicates that the engine is not yet initialized.

engine = None

try:

    # create_engine() creates a SQLAlchemy engine object.

    engine = create_engine(database_url)


    # connect() establishes a database connection.
    # with automatically manages the connection.

    with engine.connect() as conn:

        logging.info(
            "PostgreSQL connection established successfully"
        )


    logging.info("STEP 3: SCHEMA INITIALIZATION")


    # read_text() is a Path method.
    # It reads the contents of a file as a string.

    sql_script = sql_init_file.read_text(
        encoding="utf-8"
    )


    # strip() removes leading and trailing whitespace.
    # Validate that the SQL file is not empty.

    if not sql_script.strip():

        raise ValueError(
            "SQL initialization file is empty"
        )


    # engine.begin() starts a managed transaction.
    # exec_driver_sql() executes raw SQL statements.

    with engine.begin() as conn:

        conn.exec_driver_sql(sql_script)


    logging.info(
        "Both staging tables initialized successfully"
    )


except Exception:

    # exception() records the error along with its traceback.

    logging.exception(
        "Database initialization failed"
    )


    # dispose() releases database connection resources.

    if engine is not None:

        engine.dispose()


    # sys.exit(1) terminates execution with failure status.

    sys.exit(1)


# ------------------------------------------------------------
# Safe JSON ingestion and exception handling
# ------------------------------------------------------------

# USER-DEFINED FUNCTION
# Purpose: Read and validate the incoming JSON file.

def read_json_file():

    try:

        # open() is a Path method for opening files.
        # "r" represents read mode.
        # with automatically closes the file after reading.

        with json_input_file.open(
            mode="r",
            encoding="utf-8"
        ) as file:

            # NEW CONCEPT: json.load()
            # Reads JSON data from a file and converts it
            # into Python objects such as lists and dictionaries.
            # json_data is a user-defined variable.

            json_data = json.load(file)


        # isinstance() is a built-in Python function.
        # It checks whether an object belongs to a given type.

        if not isinstance(json_data, list):

            raise ValueError(
                "JSON payload must contain a list of shipments"
            )


        # Check whether the JSON list is empty.

        if not json_data:

            raise ValueError(
                "JSON payload contains no shipments"
            )


        logging.info(
            "JSON file loaded successfully: %s",
            json_input_file.name
        )


        # len() is a built-in Python function.
        # It returns the number of elements.

        logging.info(
            "Total shipments received: %d",
            len(json_data)
        )

        return json_data


    # NEW CONCEPT: JSONDecodeError
    # Exception class used to handle malformed JSON syntax.

    except json.JSONDecodeError as error:

        logging.error(
            "Malformed JSON payload: %s",
            error
        )


        # raise forwards the exception to the calling function.

        raise


    except FileNotFoundError:

        logging.error(
            "JSON input file not found: %s",
            json_input_file
        )

        raise


# ------------------------------------------------------------
# Relational flattening of nested JSON
# ------------------------------------------------------------

# USER-DEFINED FUNCTION
# Purpose: Convert nested shipment readings into rows.
# json_data is a user-defined function parameter.

def flatten_json_data(json_data):

    # User-defined empty list to store flattened records.

    flattened_records = []


    # Iterate through each shipment.
    # item is a user-defined loop variable.

    for item in json_data:

        if not isinstance(item, dict):

            raise ValueError(
                "Invalid shipment object"
            )


        # NEW CONCEPT: Dictionary get()
        # Retrieves a value using its key.
        # Returns None by default if the key is missing.

        shipment_id = item.get("shipment_id")


        # NEW CONCEPT: Nested dictionary extraction.
        # or {} provides an empty dictionary if the
        # carrier or route value is missing or None.

        carrier = item.get("carrier") or {}

        route = item.get("route") or {}


        # Validate that nested objects are dictionaries.

        if (
            not isinstance(carrier, dict)
            or not isinstance(route, dict)
        ):

            raise ValueError(
                f"Invalid carrier or route: {shipment_id}"
            )


        # Extract shipment-level metadata.
        # These are user-defined variables.

        carrier_name = carrier.get("name")

        origin_hub = route.get("origin_hub")

        destination_site = route.get("destination_site")


        # all() is a built-in Python function.
        # Returns True if all supplied values are truthy.

        if not all([
            shipment_id,
            carrier_name,
            origin_hub,
            destination_site
        ]):

            raise ValueError(
                f"Missing shipment metadata: {shipment_id}"
            )


        # Retrieve the nested readings list.
        # or [] provides an empty list if readings is missing.

        readings = item.get("readings") or []


        if not isinstance(readings, list):

            raise ValueError(
                f"Invalid readings list: {shipment_id}"
            )


        if not readings:

            raise ValueError(
                f"No readings found: {shipment_id}"
            )


        logging.info(
            "Processing shipment %s with %d readings",
            shipment_id,
            len(readings)
        )


        # NEW CONCEPT: Nested loop.
        # Outer loop processes shipments.
        # Inner loop processes each shipment's readings.

        for reading in readings:

            if not isinstance(reading, dict):

                raise ValueError(
                    f"Invalid reading: {shipment_id}"
                )


            # Extract individual sensor reading values.

            sensor_timestamp = reading.get("timestamp")

            temp_celsius = reading.get("temp_celsius")


            # is None checks whether a value is missing.

            if (
                sensor_timestamp is None
                or temp_celsius is None
            ):

                raise ValueError(
                    f"Incomplete reading: {shipment_id}"
                )


            # float() is a built-in type conversion function.

            temp_celsius = float(temp_celsius)


            # Reject non-finite temperature values.

            if not math.isfinite(temp_celsius):

                raise ValueError(
                    f"Invalid temperature: {shipment_id}"
                )


            # NEW CONCEPT: Relational flattening.
            # Combine parent shipment metadata with
            # child sensor details into a single dictionary.
            # record is a user-defined dictionary variable.

            record = {
                "shipment_id": shipment_id,
                "carrier_name": carrier_name,
                "origin_hub": origin_hub,
                "destination_site": destination_site,
                "sensor_timestamp": sensor_timestamp,
                "temp_celsius": temp_celsius
            }


            # append() is a built-in list method.
            # Adds one record to the end of the list.

            flattened_records.append(record)


    # DataFrame() is a Pandas constructor.
    # Converts the list of dictionaries into rows and columns.
    # flattened_df is a user-defined DataFrame variable.

    flattened_df = pd.DataFrame(
        flattened_records
    )


    # NEW PROPERTY: empty
    # Returns True if the DataFrame has an empty axis.

    if flattened_df.empty:

        raise ValueError(
            "No flattened JSON records available"
        )


    # pd.to_datetime() is a Pandas function.
    # Converts timestamp strings into datetime values.
    # errors="raise" raises an exception for invalid dates.

    flattened_df["sensor_timestamp"] = (
        pd.to_datetime(
            flattened_df["sensor_timestamp"],
            format="%Y-%m-%d %H:%M:%S",
            errors="raise"
        )
    )


    # isna() detects missing values.
    # any() checks whether at least one value is True.

    if flattened_df["sensor_timestamp"].isna().any():

        raise ValueError(
            "Missing sensor timestamp detected"
        )


    logging.info(
        "Total flattened sensor readings: %d",
        len(flattened_df)
    )


    # to_string() converts the DataFrame into readable text.
    # index=False hides the DataFrame row index.

    logging.info(
        "Flattened JSON records:\n%s",
        flattened_df.to_string(index=False)
    )

    return flattened_df


# ------------------------------------------------------------
# Cold-chain compliance rule evaluation
# ------------------------------------------------------------

# USER-DEFINED FUNCTION
# Purpose: Classify temperature readings as safe or breached.

def evaluate_compliance(flattened_df):

    # copy() creates a separate DataFrame.
    # Avoids modifying the original DataFrame.
    # compliance_df is a user-defined DataFrame variable.

    compliance_df = flattened_df.copy()


    # BUSINESS RULE:
    # Temperature below 2 C or above 8 C is a breach.
    # Temperatures within the inclusive range are safe.

    # breach_mask is a user-defined Boolean Series.
    # | represents element-wise OR in Pandas.

    breach_mask = (
        (
            compliance_df["temp_celsius"]
            < min_safe_temp_c
        )
        |
        (
            compliance_df["temp_celsius"]
            > max_safe_temp_c
        )
    )


    # Assign SAFE as the default compliance status.

    compliance_df["compliance_status"] = "SAFE"


    # loc is a Pandas label-based indexer.
    # Selects rows satisfying the Boolean condition
    # and updates the specified column.

    compliance_df.loc[
        breach_mask,
        "compliance_status"
    ] = "EXCURSION_BREACH"


    # sum() counts True values in a Boolean Series.
    # True is treated as 1 and False as 0.

    safe_count = int(
        (
            compliance_df["compliance_status"]
            == "SAFE"
        ).sum()
    )

    breach_count = int(
        (
            compliance_df["compliance_status"]
            == "EXCURSION_BREACH"
        ).sum()
    )


    logging.info(
        "Safe temperature readings: %d",
        safe_count
    )

    logging.info(
        "Temperature excursions detected: %d",
        breach_count
    )

    logging.info(
        "Compliance validation results:\n%s",
        compliance_df.to_string(index=False)
    )

    return compliance_df


# ------------------------------------------------------------
# Transactional and idempotent database persistence
# ------------------------------------------------------------

# USER-DEFINED FUNCTION
# Purpose: Store validated JSON records in PostgreSQL.

def persist_json_data(compliance_df):

    # engine.begin() starts an atomic transaction.
    # Successful execution commits the transaction.
    # An exception automatically rolls it back.

    with engine.begin() as conn:

        # TRUNCATE removes existing staging records.
        # RESTART IDENTITY resets the serial ID sequence.
        # This prevents duplicate records during reruns.

        conn.exec_driver_sql(
            """
            TRUNCATE TABLE stg_json_cold_chain
            RESTART IDENTITY
            """
        )


        logging.info(
            "Existing JSON staging records truncated"
        )


        # to_sql() is a Pandas DataFrame method.
        # name specifies the target table.
        # con specifies the database connection.
        # if_exists="append" inserts records.
        # index=False excludes the DataFrame index.
        # method="multi" inserts multiple rows together.

        compliance_df.to_sql(
            name="stg_json_cold_chain",
            con=conn,
            if_exists="append",
            index=False,
            method="multi"
        )


        # scalar_one() is a SQLAlchemy result method.
        # Retrieves exactly one scalar result.

        loaded_count = conn.exec_driver_sql(
            """
            SELECT COUNT(*)
            FROM stg_json_cold_chain
            """
        ).scalar_one()


        # Verify persisted row count before committing.

        if loaded_count != len(compliance_df):

            raise RuntimeError(
                "JSON database row count mismatch"
            )


        # Retrieve persisted temperature excursion count.

        breach_count = conn.exec_driver_sql(
            """
            SELECT COUNT(*)
            FROM stg_json_cold_chain
            WHERE compliance_status = 'EXCURSION_BREACH'
            """
        ).scalar_one()


        # Calculate expected excursion count.

        expected_breach_count = int(
            (
                compliance_df["compliance_status"]
                == "EXCURSION_BREACH"
            ).sum()
        )


        # Verify database excursion count.

        if breach_count != expected_breach_count:

            raise RuntimeError(
                "Temperature excursion count mismatch"
            )


    # Transaction commits after leaving the with block.

    logging.info(
        "JSON transaction committed successfully"
    )

    logging.info(
        "Total JSON rows persisted: %d",
        loaded_count
    )

    logging.info(
        "Persisted temperature excursions: %d",
        breach_count
    )


    # Return multiple values as a tuple.

    return loaded_count, breach_count


# ============================================================
# MAIN FUNCTION - PIPELINE EXECUTION
# ============================================================

# USER-DEFINED FUNCTION
# Purpose: Control the execution sequence of the pipeline.

def main():

    try:

        logging.info("STEP 4: JSON SOURCE LOADING")

        json_data = read_json_file()


        logging.info("STEP 5: RELATIONAL FLATTENING")

        flattened_df = flatten_json_data(
            json_data
        )


        logging.info(
            "STEP 6: COLD-CHAIN COMPLIANCE VALIDATION"
        )

        compliance_df = evaluate_compliance(
            flattened_df
        )


        logging.info(
            "STEP 7: TRANSACTIONAL DATABASE LOADING"
        )


        # Tuple unpacking assigns returned values
        # to separate user-defined variables.

        loaded_count, breach_count = (
            persist_json_data(compliance_df)
        )


        logging.info("STEP 8: EXECUTION SUMMARY")

        logging.info(
            "Total shipments processed: %d",
            len(json_data)
        )

        logging.info(
            "Total readings persisted: %d",
            loaded_count
        )

        logging.info(
            "Total safe readings: %d",
            loaded_count - breach_count
        )

        logging.info(
            "Total excursion breaches: %d",
            breach_count
        )

        logging.info(
            "JSON PIPELINE COMPLETED SUCCESSFULLY"
        )


        # Return 0 to indicate successful execution.

        return 0


    except Exception:

        logging.exception(
            "JSON pipeline execution failed"
        )


        # Return 1 to indicate execution failure.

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
# This condition executes main() when the script
# is run directly.

if __name__ == "__main__":

    sys.exit(main())