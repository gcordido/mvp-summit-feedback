#!/usr/bin/env python3
"""Backup and restore Cosmos DB data for MVP Summit Feedback.

Usage:
    # Export all containers to JSON files
    python scripts/cosmos_backup.py export --output backup/

    # Import data from JSON files into Cosmos DB
    python scripts/cosmos_backup.py import --input backup/

Environment variables required:
    COSMOS_ENDPOINT   Cosmos DB account endpoint
    COSMOS_KEY        Cosmos DB account primary key
    COSMOS_DATABASE   Database name (default: mvp-summit-feedback)
"""

import argparse
import json
import os
import sys
from pathlib import Path

from azure.cosmos import CosmosClient, PartitionKey, exceptions

CONTAINERS = {
    "topics": {"partition_key": "/category"},
    "feedback": {"partition_key": "/topic_id"},
}

# Cosmos DB system properties to strip on export
SYSTEM_KEYS = {"_rid", "_self", "_etag", "_attachments", "_ts"}


def get_client():
    endpoint = os.environ.get("COSMOS_ENDPOINT")
    key = os.environ.get("COSMOS_KEY")
    if not endpoint or not key:
        print("Error: COSMOS_ENDPOINT and COSMOS_KEY environment variables are required.")
        sys.exit(1)
    return CosmosClient(endpoint, credential=key)


def get_database(client):
    db_name = os.environ.get("COSMOS_DATABASE", "mvp-summit-feedback")
    return client.get_database_client(db_name), db_name


def clean_item(item):
    """Remove Cosmos DB system properties from an item."""
    return {k: v for k, v in item.items() if k not in SYSTEM_KEYS}


def export_data(output_dir):
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    client = get_client()
    database, db_name = get_database(client)

    print(f"Exporting from database: {db_name}")

    for container_name in CONTAINERS:
        try:
            container = database.get_container_client(container_name)
            items = list(container.query_items(
                query="SELECT * FROM c",
                enable_cross_partition_query=True,
            ))
            cleaned = [clean_item(item) for item in items]

            file_path = output_path / f"{container_name}.json"
            with open(file_path, "w") as f:
                json.dump(cleaned, f, indent=2, default=str)

            print(f"  {container_name}: {len(cleaned)} items → {file_path}")
        except exceptions.CosmosResourceNotFoundError:
            print(f"  {container_name}: container not found, skipping")

    print("Export complete.")


def import_data(input_dir):
    input_path = Path(input_dir)
    if not input_path.exists():
        print(f"Error: directory '{input_dir}' does not exist.")
        sys.exit(1)

    client = get_client()
    database_client, _ = get_database(client)

    # Ensure database exists
    db_name = os.environ.get("COSMOS_DATABASE", "mvp-summit-feedback")
    database_client = client.create_database_if_not_exists(id=db_name)

    for container_name, config in CONTAINERS.items():
        file_path = input_path / f"{container_name}.json"
        if not file_path.exists():
            print(f"  {container_name}: {file_path} not found, skipping")
            continue

        with open(file_path) as f:
            items = json.load(f)

        if not items:
            print(f"  {container_name}: empty file, skipping")
            continue

        container = database_client.create_container_if_not_exists(
            id=container_name,
            partition_key=PartitionKey(path=config["partition_key"]),
        )

        created = 0
        skipped = 0
        for item in items:
            try:
                container.upsert_item(item)
                created += 1
            except Exception as e:
                print(f"    Failed to upsert {item.get('id', '?')}: {e}")
                skipped += 1

        print(f"  {container_name}: {created} upserted, {skipped} failed (from {file_path})")

    print("Import complete.")


def main():
    parser = argparse.ArgumentParser(description="Backup and restore Cosmos DB data")
    subparsers = parser.add_subparsers(dest="command", required=True)

    export_parser = subparsers.add_parser("export", help="Export containers to JSON")
    export_parser.add_argument("--output", "-o", default="backup", help="Output directory (default: backup/)")

    import_parser = subparsers.add_parser("import", help="Import JSON files into Cosmos DB")
    import_parser.add_argument("--input", "-i", default="backup", help="Input directory (default: backup/)")

    args = parser.parse_args()

    if args.command == "export":
        export_data(args.output)
    elif args.command == "import":
        import_data(args.input)


if __name__ == "__main__":
    main()
