#!/usr/bin/env python3
"""
Update inventory CSV with 7-day moving average sales from database.

This script connects to a PostgreSQL database, calculates the 7-day moving
average sales quantity for each SKU from the orders table, and updates the
inventory CSV file with the calculated values.

Supports ~/.pgpass file for secure password storage.
"""

import os
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, Dict

import polars as pl


def parse_pgpass_file(pgpass_path: Optional[Path] = None) -> Dict[str, dict]:
    """Parse PostgreSQL .pgpass file.

    The .pgpass file format: hostname:port:database:username:password

    Args:
        pgpass_path: Path to .pgpass file. Defaults to ~/.pgpass

    Returns:
        Dictionary mapping connection keys to connection parameters
    """
    if pgpass_path is None:
        pgpass_path = Path.home() / '.pgpass'

    if not pgpass_path.exists():
        return {}

    connections = {}

    try:
        with open(pgpass_path, 'r') as f:
            for line_num, line in enumerate(f, 1):
                # Skip comments and empty lines
                line = line.strip()
                if not line or line.startswith('#'):
                    continue

                parts = line.split(':')
                if len(parts) != 5:
                    print(f"⚠️  Warning: Invalid .pgpass entry at line {line_num}")
                    continue

                hostname, port, database, username, password = parts

                # Create connection key (use wildcards for matching)
                key = f"{hostname}:{port}:{database}:{username}"
                connections[key] = {
                    'host': hostname,
                    'port': int(port) if port != '*' else 5432,
                    'dbname': database if database != '*' else None,  # psycopg3 uses 'dbname'
                    'user': username,
                    'password': password
                }

    except Exception as e:
        print(f"⚠️  Warning: Error reading .pgpass file: {e}")

    return connections


def find_pgpass_connection(
    pgpass_connections: Dict[str, dict],
    host: str,
    port: int,
    database: str,
    user: str
) -> Optional[dict]:
    """Find matching connection in .pgpass entries.

    Args:
        pgpass_connections: Parsed .pgpass connections
        host: Target host
        port: Target port
        database: Target database
        user: Target user

    Returns:
        Matching connection dict or None
    """
    # Try exact match first
    exact_key = f"{host}:{port}:{database}:{user}"
    if exact_key in pgpass_connections:
        return pgpass_connections[exact_key]

    # Try wildcard matches
    for key, conn in pgpass_connections.items():
        conn_host, conn_port, conn_db, conn_user = key.split(':')

        # Check if connection matches (support wildcards)
        if (conn_host in ('*', host) and
            conn_port in ('*', str(port)) and
            conn_db in ('*', database) and
            conn_user in ('*', user)):
            return conn

    return None


def get_database_connection_params() -> dict:
    """Get database connection parameters from environment variables or .pgpass.

    Priority:
    1. Environment variables (DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD)
    2. .pgpass file with environment variables (DB_HOST, DB_PORT, DB_NAME, DB_USER)
    3. Prompt for required parameters

    Returns:
        Dictionary with connection parameters
    """
    # Method 1: All environment variables including password
    if all([
        os.getenv('DB_HOST'),
        os.getenv('DB_NAME'),
        os.getenv('DB_USER'),
        os.getenv('DB_PASSWORD')
    ]):
        return {
            'host': os.getenv('DB_HOST'),
            'port': int(os.getenv('DB_PORT', 5432)),
            'dbname': os.getenv('DB_NAME'),  # psycopg3 uses 'dbname' not 'database'
            'user': os.getenv('DB_USER'),
            'password': os.getenv('DB_PASSWORD')
        }

    # Method 2: Use .pgpass file
    pgpass_connections = parse_pgpass_file()

    if pgpass_connections:
        # Get connection parameters from environment
        host = os.getenv('DB_HOST', 'localhost')
        port = int(os.getenv('DB_PORT', 5432))
        database = os.getenv('DB_NAME')
        user = os.getenv('DB_USER')

        if database and user:
            # Try to find matching .pgpass entry
            conn = find_pgpass_connection(
                pgpass_connections,
                host,
                port,
                database,
                user
            )

            if conn:
                print(f"✅ Using connection from ~/.pgpass file")
                return conn
            else:
                print(f"⚠️  Warning: ~/.pgpass file exists but no matching entry found")
                print(f"   Looking for: {host}:{port}:{database}:{user}")

    # Method 3: Prompt user
    print("\n📝 Database connection parameters not found.")
    print("💡 Tip: Create a ~/.pgpass file with format: hostname:port:database:username:password\n")

    host = input("Database host [localhost]: ").strip() or 'localhost'
    port_str = input("Database port [5432]: ").strip() or '5432'
    port = int(port_str)
    database = input("Database name: ").strip()
    user = input("Database user: ").strip()
    password = input("Database password: ").strip()

    return {
        'host': host,
        'port': port,
        'dbname': database,  # psycopg3 uses 'dbname'
        'user': user,
        'password': password
    }


def calculate_7day_moving_average_sql(
    table_name: str = 'dw_jms_ods.s_trd_orders_df',
    days: int = 7
) -> str:
    """Generate SQL query to calculate 7-day moving average sales.

    Args:
        table_name: Database table name
        days: Number of days for moving average (default: 7)

    Returns:
        SQL query string
    """
    return f"""
    WITH
    -- Get orders from the last N days (only shipped orders)
    recent_orders AS (
        SELECT
            sku,
            quantity,
            DATE(purchase_date_pdt) as order_date
        FROM {table_name}
        WHERE purchase_date_pdt >= CURRENT_DATE - INTERVAL '{days} days'
          AND order_status = 'Shipped'
    ),
    -- Calculate total quantity and order count per SKU
    sku_metrics AS (
        SELECT
            sku,
            SUM(quantity) AS total_quantity,
            COUNT(DISTINCT order_date) AS days_with_orders
        FROM recent_orders
        GROUP BY sku
    )
    -- Calculate moving average (handle SKUs with fewer than N days of data)
    SELECT
        sku,
        CASE
            WHEN days_with_orders > 0 THEN
                ROUND(total_quantity::numeric / {days}, 2)
            ELSE 0
        END AS avg_daily_qty
    FROM sku_metrics
    ORDER BY sku;
    """


def fetch_moving_average_from_db(
    connection_params: dict,
    table_name: str = 'dw_jms_ods.s_trd_orders_df',
    days: int = 7
) -> pl.DataFrame:
    """Fetch 7-day moving average sales from database.

    Args:
        connection_params: Database connection parameters
        table_name: Database table name
        days: Number of days for moving average

    Returns:
        Polars DataFrame with sku and avg_daily_qty columns
    """
    try:
        import psycopg
    except ImportError:
        raise ImportError(
            "psycopg is required. Install it with: pip install 'psycopg[binary]'"
        )

    query = calculate_7day_moving_average_sql(table_name, days)

    try:
        # Connect to database using psycopg3
        conn = psycopg.connect(**connection_params)

        # Use DictCursor to get dict-like rows
        cursor = conn.cursor(row_factory=psycopg.rows.dict_row)

        # Execute query
        cursor.execute(query)

        # Fetch results - psycopg3 returns dict-like rows by default
        rows = cursor.fetchall()

        # Convert to Polars DataFrame
        data = {'sku': [], 'avg_daily_qty': []}
        for row in rows:
            data['sku'].append(row['sku'])
            data['avg_daily_qty'].append(row['avg_daily_qty'])

        df = pl.DataFrame(data)

        cursor.close()
        conn.close()

        return df

    except Exception as e:
        raise RuntimeError(f"Database query failed: {e}")


def update_inventory_csv(
    csv_path: str,
    sales_data: pl.DataFrame,
    backup: bool = True
) -> pl.DataFrame:
    """Update inventory CSV with 7-day moving average sales data.

    Args:
        csv_path: Path to inventory CSV file
        sales_data: DataFrame with sku and avg_daily_qty columns
        backup: Whether to create a backup of the original file

    Returns:
        Updated DataFrame
    """
    # Read existing inventory CSV
    inventory_df = pl.read_csv(csv_path)

    # Create backup if requested
    if backup:
        backup_path = csv_path.replace('.csv', f'.backup_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv')
        inventory_df.write_csv(backup_path)
        print(f"✅ Backup created: {backup_path}")

    # Convert sales data to dictionary for efficient lookup
    sales_dict = dict(zip(sales_data['sku'], sales_data['avg_daily_qty']))

    # Update avg_daily_qty column
    updated_values = []
    for sku in inventory_df['product_id']:
        avg_qty = sales_dict.get(sku, None)
        updated_values.append(avg_qty)

    # Create updated DataFrame
    updated_df = inventory_df.with_columns(
        pl.Series('avg_daily_qty', updated_values)
    )

    # Write updated CSV
    updated_df.write_csv(csv_path)

    return updated_df


def update_inventory_from_db(
    csv_path: str,
    table_name: str = 'dw_jms_ods.s_trd_orders_df',
    days: int = 7,
    connection_params: Optional[dict] = None
) -> pl.DataFrame:
    """Main function to update inventory CSV from database.

    Args:
        csv_path: Path to inventory CSV file
        table_name: Database table name
        days: Number of days for moving average calculation
        connection_params: Optional database connection parameters.
                         If None, will use environment variables.

    Returns:
        Updated DataFrame
    """
    print(f"📊 Updating inventory from database...")
    print(f"   CSV path: {csv_path}")
    print(f"   Table: {table_name}")
    print(f"   Moving average period: {days} days\n")

    # Get connection parameters
    if connection_params is None:
        connection_params = get_database_connection_params()

    # Fetch sales data from database
    print("🔍 Fetching sales data from database...")
    sales_df = fetch_moving_average_from_db(connection_params, table_name, days)
    print(f"   Found {len(sales_df)} SKUs with sales data")

    # Update inventory CSV
    print("\n✏️  Updating inventory CSV...")
    updated_df = update_inventory_csv(csv_path, sales_df, backup=True)

    # Show summary
    print(f"\n📈 Update Summary:")
    print(f"   Total SKUs in inventory: {len(updated_df)}")
    updated_count = updated_df.filter(pl.col('avg_daily_qty').is_not_null()).shape[0]
    print(f"   SKUs with sales data: {updated_count}")
    print(f"   SKUs without sales data: {len(updated_df) - updated_count}")

    # Show sample of updated data
    print(f"\n📋 Sample of updated data:")
    sample_df = updated_df.filter(
        pl.col('avg_daily_qty').is_not_null()
    ).sort('avg_daily_qty', descending=True).head(5)

    for row in sample_df.iter_rows(named=True):
        print(f"   {row['product_id']}: {row['avg_daily_qty']:.2f} units/day (stock: {row['current_inventory']})")

    print(f"\n✅ Inventory CSV updated successfully!")

    return updated_df


def main():
    """Command-line interface."""
    import argparse

    parser = argparse.ArgumentParser(
        description='Update inventory CSV with 7-day moving average from database'
    )
    parser.add_argument(
        'csv_path',
        help='Path to inventory CSV file'
    )
    parser.add_argument(
        '--table',
        default='dw_jms_ods.s_trd_orders_df',
        help='Database table name (default: dw_jms_ods.s_trd_orders_df)'
    )
    parser.add_argument(
        '--days',
        type=int,
        default=7,
        help='Moving average period in days (default: 7)'
    )
    parser.add_argument(
        '--no-backup',
        action='store_true',
        help='Do not create a backup of the original CSV'
    )

    args = parser.parse_args()

    # Check for ~/.pgpass file or required environment variables
    pgpass_path = Path.home() / '.pgpass'

    if not pgpass_path.exists():
        # No .pgpass file, check environment variables
        missing_params = []
        required_params = ['DB_HOST', 'DB_NAME', 'DB_USER']

        # DB_PASSWORD is only required if not using .pgpass
        if not os.getenv('DB_PASSWORD'):
            required_params.append('DB_PASSWORD')

        for param in required_params:
            if not os.getenv(param):
                missing_params.append(param)

        if missing_params:
            print(f"⚠️  Database connection parameters not found.")
            print(f"\n💡 You have two options:")
            print(f"\n   Option 1: Create ~/.pgpass file (recommended)")
            print(f"   Format: hostname:port:database:username:password")
            print(f"   Example: localhost:5432:your_db:your_user:your_password")
            print(f"   Permissions: chmod 600 ~/.pgpass")
            print(f"\n   Option 2: Set environment variables")
            for param in missing_params:
                print(f"   export {param}=value")
            print(f"\nOr put them in a .env file")
            sys.exit(1)
    else:
        # .pgpass file exists, check for required env vars
        missing_params = []
        required_params = ['DB_HOST', 'DB_NAME', 'DB_USER']

        for param in required_params:
            if not os.getenv(param):
                missing_params.append(param)

        if missing_params:
            print(f"⚠️  ~/.pgpass file found, but missing environment variables: {', '.join(missing_params)}")
            print(f"\nPlease set:")
            for param in missing_params:
                print(f"   export {param}=value")
            sys.exit(1)

    try:
        # Update inventory from database
        update_inventory_from_db(
            csv_path=args.csv_path,
            table_name=args.table,
            days=args.days
        )

    except Exception as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
