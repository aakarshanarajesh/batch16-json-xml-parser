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
# 1. Initialize project-based timestamped logging.
# 2. Read external configuration.
# 3. Establish PostgreSQL connection.
# 4. Initialize staging tables.
# 5. Read and validate JSON payload.
# 6. Flatten nested shipment and sensor records.
# 7. Apply temperature compliance rules.
# 8. Load records into PostgreSQL.
# 9. Validate persisted records.
# 10. Release resources and log completion time.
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

# Built-in module for execution logging.
import logging

# Built-in module for reading INI configuration files.
import configparser

# External library for tabular data processing.
# pd is an alias for pandas.
import pandas as pd

# Path class manages filesystem paths.
from pathlib import Path

# datetime class handles dates and timestamps.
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

# Retrieve the current Python script name.
script_name = Path(__file__).name

# User-defined configuration file path.
config_path = base_dir / "config" / "settings.ini"

# Initialize the standard project log directory.
# Logging is initialized before reading configuration
# so that configuration failures can also be recorded.

log_directory = base_dir / "logs"

# mkdir() creates a directory.
# parents=True creates missing parent directories.
# exist_ok=True prevents errors if the directory exists.

log_directory.mkdir(parents=True, exist_ok=True)

# User-defined variable for the combined log file.
log_file = log_directory / "json_xml_parser.log"

# now() returns the current date and time.
# strftime() converts datetime into a formatted string.
# %f represents microseconds.

timestamp = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

# Construct the project-based timestamped log filename.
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
# Safe JSON ingestion
# ------------------------------------------------------------

# USER-DEFINED FUNCTION
# Purpose: Read and validate the incoming JSON file.
# json_input_file is a user-defined function parameter.

def read_json_file(json_input_file):

    try:

        # open() is a Path method for opening files.
        # "r" represents read mode.
        # with automatically closes the file.

        with json_input_file.open(
            mode="r",
            encoding="utf-8"
        ) as file:

            # NEW METHOD: json.load()
            # Reads JSON from a file and converts it
            # into Python lists and dictionaries.

            json_data = json.load(file)

        # isinstance() is a built-in Python function.
        # Checks whether an object belongs to a given type.

        if not isinstance(json_data, list):

            raise ValueError(
                "JSON payload must contain a list"
            )

        # Validate that the list is not empty.

        if not json_data:

            raise ValueError(
                "JSON payload contains no shipments"
            )

        # len() returns the number of elements.

        logging.info(
            f"Total shipments received: {len(json_data)}"
        )

        return json_data

    # NEW EXCEPTION CLASS: JSONDecodeError
    # Handles malformed JSON syntax.

    except json.JSONDecodeError as error:

        logging.error(
            f"Malformed JSON payload: {error}"
        )

        # raise forwards the exception to main().
        raise

    except FileNotFoundError:

        logging.error(
            f"JSON file not found: {json_input_file}"
        )

        raise


# ------------------------------------------------------------
# Relational flattening
# ------------------------------------------------------------

# USER-DEFINED FUNCTION
# Purpose: Convert nested shipment readings into rows.
# json_data is a user-defined parameter.

def flatten_json_data(json_data):

    # User-defined empty list for flattened records.
    flattened_records = []

    # Outer loop processes each shipment.
    # item is a user-defined loop variable.

    for item in json_data:

        if not isinstance(item, dict):

            raise ValueError(
                "Invalid shipment object"
            )

        # NEW METHOD: Dictionary get()
        # Retrieves a value using its key.
        # Returns None if the key does not exist.

        shipment_id = item.get("shipment_id")

        # NEW CONCEPT: Nested dictionary extraction.
        # or {} provides an empty dictionary when
        # the original value is missing or None.

        carrier = item.get("carrier") or {}

        route = item.get("route") or {}

        # Validate nested dictionary types.

        if (
            not isinstance(carrier, dict)
            or not isinstance(route, dict)
        ):

            raise ValueError(
                f"Invalid carrier or route: {shipment_id}"
            )

        # Extract parent shipment metadata.
        # These are user-defined variables.

        carrier_name = carrier.get("name")

        origin_hub = route.get("origin_hub")

        destination_site = route.get(
            "destination_site"
        )

        # all() is a built-in function.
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
        # or [] provides an empty list if missing.

        readings = item.get("readings") or []

        if not isinstance(readings, list):

            raise ValueError(
                f"Invalid readings list: {shipment_id}"
            )

        if not readings:

            raise ValueError(
                f"No readings found: {shipment_id}"
            )

        # NEW CONCEPT: Nested loop.
        # Inner loop processes each sensor reading.

        for reading in readings:

            if not isinstance(reading, dict):

                raise ValueError(
                    f"Invalid reading: {shipment_id}"
                )

            # Extract child sensor values.

            sensor_timestamp = reading.get(
                "timestamp"
            )

            temp_celsius = reading.get(
                "temp_celsius"
            )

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

            # NEW METHOD: math.isfinite()
            # Rejects invalid numbers such as NaN and infinity.

            if not math.isfinite(temp_celsius):

                raise ValueError(
                    f"Invalid temperature: {shipment_id}"
                )

            # NEW CONCEPT: Relational flattening.
            # Combine parent metadata and child sensor
            # details into one relational record.
            # record is a user-defined dictionary.

            record = {
                "shipment_id": shipment_id,
                "carrier_name": carrier_name,
                "origin_hub": origin_hub,
                "destination_site": destination_site,
                "sensor_timestamp": sensor_timestamp,
                "temp_celsius": temp_celsius
            }

            # append() is a list method.
            # Adds one record to the end of the list.

            flattened_records.append(record)

    # DataFrame() is a Pandas constructor.
    # Converts dictionaries into rows and columns.
    # flattened_df is a user-defined DataFrame variable.

    flattened_df = pd.DataFrame(
        flattened_records
    )

    # NEW PROPERTY: empty
    # Checks whether the DataFrame has an empty axis.

    if flattened_df.empty:

        raise ValueError(
            "No flattened JSON records available"
        )

    # pd.to_datetime() is a Pandas function.
    # Converts timestamp strings into datetime values.
    # errors="raise" raises an error for invalid dates.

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
        f"Total flattened records: {len(flattened_df)}"
    )

    return flattened_df


# ------------------------------------------------------------
# Temperature compliance evaluation
# ------------------------------------------------------------

# USER-DEFINED FUNCTION
# Purpose: Classify temperature readings as safe or breached.
# All three parameters are user-defined.

def evaluate_compliance(
    flattened_df,
    min_safe_temp_c,
    max_safe_temp_c
):

    # copy() creates a separate DataFrame.
    # Avoids modifying the original DataFrame.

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
    # Updates rows satisfying the Boolean condition.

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
        f"Safe readings: {safe_count}"
    )

    logging.info(
        f"Excursion breaches: {breach_count}"
    )

    return compliance_df


# ------------------------------------------------------------
# Transactional database persistence
# ------------------------------------------------------------

# USER-DEFINED FUNCTION
# Purpose: Load validated JSON records into PostgreSQL.
# conn and compliance_df are user-defined parameters.

def persist_json_data(conn, compliance_df):

    # TRUNCATE removes existing staging records.
    # RESTART IDENTITY resets the serial ID sequence.
    # This prevents duplicate records during reruns.

    conn.exec_driver_sql(
        """
        TRUNCATE TABLE stg_json_cold_chain
        RESTART IDENTITY
        """
    )

    # to_sql() is a Pandas DataFrame method.
    # name specifies the target table.
    # con specifies the database connection.
    # if_exists="append" inserts into the existing table.
    # index=False excludes the DataFrame index.
    # method="multi" inserts multiple rows together.

    compliance_df.to_sql(
        name="stg_json_cold_chain",
        con=conn,
        if_exists="append",
        index=False,
        method="multi"
    )


# ------------------------------------------------------------
# Database validation
# ------------------------------------------------------------

# USER-DEFINED FUNCTION
# Purpose: Verify persisted records and excursion counts.

def validate_json_data(conn, compliance_df):

    # scalar_one() is a SQLAlchemy result method.
    # Retrieves exactly one scalar result.

    loaded_count = conn.exec_driver_sql(
        """
        SELECT COUNT(*)
        FROM stg_json_cold_chain
        """
    ).scalar_one()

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

    # Verify database row count.

    if loaded_count != len(compliance_df):

        raise RuntimeError(
            "JSON database row count mismatch"
        )

    # Verify database excursion count.

    if breach_count != expected_breach_count:

        raise RuntimeError(
            "Temperature excursion count mismatch"
        )

    logging.info(
        f"Total records loaded: {loaded_count}"
    )

    logging.info(
        f"Verified excursion breaches: {breach_count}"
    )


# ============================================================
# MAIN FUNCTION - PIPELINE EXECUTION
# ============================================================

# USER-DEFINED FUNCTION
# Purpose: Control the complete execution sequence.

def main():

    # User-defined variables.
    # engine=None indicates no database engine exists yet.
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

        # read() reads the external INI file.

        if not config.read(
            config_path,
            encoding="utf-8"
        ):

            raise FileNotFoundError(
                f"Configuration file not found: {config_path}"
            )

        # Extract configured file paths.

        json_input_file = (
            base_dir / config["paths"]["json_input_file"]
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

        # getfloat() retrieves a configuration value
        # as a floating-point number.

        min_safe_temp_c = config.getfloat(
            "compliance",
            "min_safe_temp_c"
        )

        max_safe_temp_c = config.getfloat(
            "compliance",
            "max_safe_temp_c"
        )

        # Validate configured temperature thresholds.

        if (
            not math.isfinite(min_safe_temp_c)
            or not math.isfinite(max_safe_temp_c)
            or min_safe_temp_c > max_safe_temp_c
        ):

            raise ValueError(
                "Invalid temperature thresholds"
            )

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

        # URL.create() constructs a database connection URL.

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

            # Execute a simple query to verify connectivity.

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

        # read_text() reads file content as a string.

        sql_script = sql_init_file.read_text(
            encoding="utf-8"
        )

        # strip() removes surrounding whitespace.

        if not sql_script.strip():

            raise ValueError(
                "SQL initialization file is empty"
            )

        # engine.begin() starts a managed transaction.
        # exec_driver_sql() executes raw SQL statements.

        with engine.begin() as conn:

            conn.exec_driver_sql(sql_script)

        logging.info(
            "step_3 completed successfully."
        )


        # ----------------------------------------------------
        # JSON source loading
        # ----------------------------------------------------

        current_step = 4

        logging.info(
            "\nstep_4: Reading JSON file started."
        )

        json_data = read_json_file(json_input_file)

        logging.info(
            "step_4 completed successfully."
        )


        # ----------------------------------------------------
        # Relational flattening
        # ----------------------------------------------------

        current_step = 5

        logging.info(
            "\nstep_5: Flattening nested JSON records started."
        )

        flattened_df = flatten_json_data(json_data)

        logging.info(
            "step_5 completed successfully."
        )


        # ----------------------------------------------------
        # Compliance validation
        # ----------------------------------------------------

        current_step = 6

        logging.info(
            "\nstep_6: Temperature compliance validation started."
        )

        compliance_df = evaluate_compliance(
            flattened_df,
            min_safe_temp_c,
            max_safe_temp_c
        )

        logging.info(
            "step_6 completed successfully."
        )


        # ----------------------------------------------------
        # Database loading and validation
        # ----------------------------------------------------

        # Both loading and validation occur within
        # the same atomic database transaction.
        # If validation fails, loading is rolled back.

        with engine.begin() as conn:

            current_step = 7

            logging.info(
                "\nstep_7: Loading records into "
                "stg_json_cold_chain started."
            )

            persist_json_data(
                conn,
                compliance_df
            )

            logging.info(
                "step_7 completed successfully."
            )

            current_step = 8

            logging.info(
                "\nstep_8: Validating staging table started."
            )

            validate_json_data(
                conn,
                compliance_df
            )

        # Transaction commits after leaving the with block.

        logging.info(
            "step_8 validation successfully completed."
        )

        # Return 0 indicates successful execution.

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

        # Return 1 indicates execution failure.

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