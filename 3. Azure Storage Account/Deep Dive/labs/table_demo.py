"""Lab 8: Table Storage demo: point, partition and filtered queries (Entra ID auth).

Prereqs: export SA=<account name>; az login; role "Storage Table Data Contributor".
"""
import os

from azure.data.tables import TableServiceClient
from azure.identity import DefaultAzureCredential

ACCOUNT = os.environ["SA"]
svc = TableServiceClient(endpoint=f"https://{ACCOUNT}.table.core.windows.net", credential=DefaultAzureCredential())
table = svc.create_table_if_not_exists("customers")

# PartitionKey = state (spreads load, matches the common query); RowKey = customer id
customers = [
    {"PartitionKey": "VIC", "RowKey": "c001", "Name": "Ava", "Tier": "Gold"},
    {"PartitionKey": "VIC", "RowKey": "c002", "Name": "Ben", "Tier": "Silver"},
    {"PartitionKey": "NSW", "RowKey": "c003", "Name": "Chloe", "Tier": "Gold"},
    {"PartitionKey": "NSW", "RowKey": "c004", "Name": "Dev", "Tier": "Bronze", "Newsletter": True},  # schemaless
]
for c in customers:
    table.upsert_entity(entity=c)
print("upserted", len(customers), "entities")

print("\nPoint query (PartitionKey + RowKey): fastest")
print(dict(table.get_entity(partition_key="VIC", row_key="c001")))

print("\nPartition query (all of VIC):")
for e in table.query_entities("PartitionKey eq @pk", parameters={"pk": "VIC"}):
    print(" ", e["RowKey"], e["Name"])

print("\nFiltered query across partitions (a table scan: avoid at scale):")
for e in table.query_entities("Tier eq @t", parameters={"t": "Gold"}):
    print(" ", e["PartitionKey"], e["RowKey"], e["Name"])

# Uncomment to clean up:
# svc.delete_table("customers")
