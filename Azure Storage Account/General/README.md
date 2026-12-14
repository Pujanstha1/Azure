# Azure Storage Accounts: Detailed Notes

 ## What is Azure Storage?

Azure Storage is Microsoft's cloud storage platform. It provides durable, highly available and scalable storage services that applications, users and Azure resources can access over standard network protocols and APIs.

A **storage account** is the top-level Azure resource that provides a unique namespace for storage data. It also defines shared settings such as region, redundancy, security and networking.

Typical use cases:

- Store application uploads, images, videos, documents and backups.
- Share files between Windows or Linux machines.
- Decouple application components with message queues.
- Store large volumes of key/attribute NoSQL data.
- Build data lakes and analytics platforms.
- Host static website assets.

---

## Table of contents

1. [The big picture](#1-the-big-picture)
2. [Creating an account: the decisions that matter](#2-creating-an-account-the-decisions-that-matter)
3. [Redundancy (LRS, ZRS, GRS, GZRS)](#3-redundancy)
4. [The four core services](#4-the-four-core-services)
5. [Blob access tiers and lifecycle management](#5-blob-access-tiers-and-lifecycle-management)
6. [Security](#6-security)
7. [Data protection](#7-data-protection)
8. [Networking](#8-networking)
9. [Cost model (no invented prices)](#9-cost-model)
10. [Hands-on labs](#10-hands-on-labs)
11. [AWS comparison cheat sheet](#11-aws-comparison-cheat-sheet)
12. [AZ-104 quick revision](#12-az-104-quick-revision)
13. [Cleanup](#13-cleanup)

---

## 1. The big picture

**Analogy:** a storage account is like a **self-storage facility**. The facility (account) has an address, a security system and one bill. Inside it you rent different kinds of units: a warehouse for boxes (Blob), a shared office filing room (Files), a pigeonhole mailbox for notes (Queue), and a card index (Table).

![Storage account overview](images/01-storage-account-overview.png)

| Service | What it stores | Typical use |
|---|---|---|
| **Blob Storage** | Unstructured objects (files) | Images, backups, logs, static websites, data lake |
| **Azure Files** | Managed file shares (SMB / NFS) | Replace on-prem file servers, shared config |
| **Queue Storage** | Small messages | Decouple app components, background jobs |
| **Table Storage** | NoSQL key/attribute entities | Cheap lookups: device state, user profiles |

(Azure **managed disks** for VMs are billed and managed separately from a storage account; page blobs are the older underlying disk format.)

### Naming and endpoints

![Endpoints](images/02-endpoints.png)

- Account name: **3 to 24 characters, lowercase letters and digits only, globally unique** across all of Azure.
- Every service gets a predictable HTTPS endpoint from the name. This is why the name cannot be changed later.

### Which service do I need?

![Service chooser](images/08-service-chooser.png)

---

## 2. Creating an account: the decisions that matter

Most decisions are hard or impossible to change later, so decide deliberately.

| Setting | Options | Notes |
|---|---|---|
| **Region** | e.g. Australia East | Pick near your users/compute. Data stays in the region (plus its pair if you choose geo-redundancy). |
| **Performance** | Standard (HDD-backed) or Premium (SSD-backed) | Premium has its own account kinds below. |
| **Account kind** | **StorageV2 (general-purpose v2)**, BlockBlobStorage (premium block blobs), FileStorage (premium file shares), premium page blobs | **GPv2 is the default recommendation.** Older GPv1 and "BlobStorage" kinds are legacy. |
| **Redundancy** | LRS, ZRS, GRS, GZRS (+ read-access variants) | See next section. Changeable later (some conversions need a request or downtime). |
| **Default access tier** | Hot or Cool | Applies to blobs that do not set their own tier. |
| **Hierarchical namespace** | On / Off | On = Data Lake Storage Gen2 (real folders, POSIX-style ACLs). Decide at creation; an upgrade path exists but has limitations. |
| **Networking** | Public (all / selected networks) or private endpoint | See section 8. |
| **Encryption** | Microsoft-managed keys or customer-managed keys | Encryption at rest is always on. |

**Trade-off in one line:** Standard GPv2 is the cheapest and most flexible; Premium trades higher cost per GB for low, predictable latency.

---

## 3. Redundancy

**Analogy:** photocopies of a document. LRS = three photocopies in the same filing cabinet. ZRS = one copy in each of three buildings in the same city. GRS = copies in your city plus a courier-delivered set in another city.

![Redundancy options](images/03-redundancy-options.png)

| Option | Expands to | Where copies live | Survives | Notes |
|---|---|---|---|---|
| **LRS** | Locally Redundant Storage | 3 copies, one datacenter | Disk/rack failure | Cheapest. A datacenter-wide disaster can lose data. |
| **ZRS** | Zone-Redundant Storage | 3 copies across 3 availability zones | A whole zone outage | Needs a region with availability zones. |
| **GRS** | Geo-Redundant Storage | LRS in primary + LRS in paired region | Regional disaster | Secondary copy is **asynchronous**, so some recent writes can be lost on failover. |
| **GZRS** | Geo-Zone-Redundant Storage | ZRS in primary + LRS in paired region | Zone **and** regional failure | Highest protection of the standard options. |
| **RA-GRS / RA-GZRS** | Read-Access variants | Same as GRS / GZRS | Same | Adds a **read-only secondary endpoint** (`<account>-secondary...`) so apps can read during an outage. |

Durability targets (Microsoft's published design goals): LRS 11 nines, ZRS 12 nines, GRS/GZRS 16 nines (nines of durability over a year, e.g. 99.999999999%). Durability (not losing data) is different from availability (being able to reach it).

Key points:

- Replication to the secondary region is asynchronous. Measure recovery point with the account's **Last Sync Time**.
- Failover to the secondary is a deliberate action (customer-managed account failover) and, once done, the account typically ends up LRS in the new primary until you reconfigure.
- Redundancy covers **hardware/site loss, not mistakes**. Deleting a blob replicates the deletion. Use soft delete, versioning and backups (section 7) for that.

```mermaid
flowchart TD
    A[Need to survive a disk or rack failure?] -->|Only that| LRS[LRS]
    A -->|Also a datacenter or zone outage| B[Region has availability zones?]
    B -->|Yes| ZRS[ZRS]
    B -->|No| LRS
    ZRS --> C[Need to survive a whole-region disaster?]
    LRS --> C
    C -->|Yes, zone resilience too| GZRS[GZRS or RA-GZRS]
    C -->|Yes, cost matters more| GRS[GRS or RA-GRS]
    C -->|No| Done[Stay as chosen]
```

---

## 4. The four core services

### 4.1 Blob Storage

**Analogy:** a warehouse with labelled boxes. You do not edit a box in place; you fetch, replace or add to it.

Hierarchy: **account > container > blob**. A container is like a top-level folder with its own access settings.

![Blob types](images/05-blob-types.png)

| Blob type | Best for |
|---|---|
| **Block blob** | Default. Documents, media, backups. Uploaded in blocks, can be very large. |
| **Append blob** | Log files (you can only add to the end). |
| **Page blob** | Random read/write, e.g. VM disk (VHD) files. |

Other Blob features worth knowing: static website hosting, **snapshots**, **versioning**, **soft delete**, **object replication** (async copy between accounts), **immutability / WORM** (write once read many) for compliance, **change feed**, **blob index tags** for searching metadata.

**Data Lake Storage Gen2:** turn on the hierarchical namespace and Blob becomes a data lake with real directories, atomic folder rename, POSIX-style ACLs and the `dfs` endpoint. Great for analytics (Spark, Synapse, Databricks, Fabric). Some Blob features have restrictions with it enabled, so check compatibility.

**Trade-offs:** cheap and virtually unlimited, but it is **not a file system** (without hierarchical namespace, "folders" are just name prefixes) and not a database.

### 4.2 Azure Files

**Analogy:** the shared drive in an office, but hosted in the cloud.

- Protocols: **SMB** (Windows, Linux, macOS) and **NFS 4.1** (Linux, premium shares), plus REST.
- **Azure File Sync** caches a share on a Windows Server so on-prem users get local speed with cloud as the master copy.
- Standard shares offer transaction-optimized, hot and cool options; **premium shares are SSD** for low latency.
- Supports snapshots and, with identity configuration, NTFS-style permissions (via AD DS or Microsoft Entra Kerberos).
- Common gotcha: SMB uses **TCP port 445**, which many ISPs and corporate networks block. Use a VPN/ExpressRoute or private endpoint, or SMB over QUIC where supported.

**Trade-off:** easier lift-and-shift than rewriting to Blob, but costs more per GB and is less scalable for web-scale object storage.

### 4.3 Queue Storage

**Analogy:** a ticket rail in a kitchen. The front-of-house adds tickets; the cooks take one at a time.

- A message is small (up to **64 KiB**), time-to-live defaults to 7 days (configurable).
- Consumers get a message, process it, then **delete** it. If they crash, it reappears after a **visibility timeout**, so design processing to be **idempotent** (safe to run twice).
- Order is not strictly guaranteed (no FIFO guarantee).

**Trade-off vs Service Bus:** Queue Storage is simple and cheap, huge in capacity. Choose **Service Bus** when you need ordering, sessions, dead-lettering, topics/subscriptions or transactions.

### 4.4 Table Storage

**Analogy:** an index-card box where each card has a **PartitionKey** (which drawer) and **RowKey** (position in the drawer). Cards in the same drawer can have different fields.

- Schemaless NoSQL; an entity is a set of properties (size limits apply, around 1 MiB per entity).
- Fast, cheap lookups by `PartitionKey + RowKey`. **No joins, no foreign keys, limited querying.**
- Good partition-key design spreads load across partitions.

**Trade-off vs Cosmos DB for Table:** same API, but Cosmos adds global distribution, higher throughput and richer SLAs at higher cost.

---

## 5. Blob access tiers and lifecycle management

![Access tiers](images/04-access-tiers.png)

| Tier | Use for | Min. retention (early deletion charge applies if removed sooner) | Latency / availability |
|---|---|---|---|
| **Hot** | Active data | None | Online, milliseconds |
| **Cool** | Infrequent access | 30 days | Online, milliseconds |
| **Cold** | Rare access | 90 days | Online, milliseconds |
| **Archive** | Long-term retention | 180 days | **Offline**: must **rehydrate** to Hot/Cool/Cold (hours) before reading |

Rules of thumb:

- The cheaper the **storage**, the dearer the **transactions/reads**. Putting frequently read data in Cool or Archive can cost *more* than Hot.
- **Account default tier** can only be Hot or Cool. **Cold and Archive are set on individual blobs** (manually or by lifecycle rule).
- Archive rehydration has priorities (standard takes hours; high priority is faster but costs more).
- **Premium** block blob accounts do not use these tiers; they are always SSD.

### Lifecycle management (automatic tiering)

![Lifecycle management](images/07-lifecycle-management.png)

Policy rules move or delete blobs based on age (days since creation, modification or last access, where last-access tracking is enabled) and filters (prefix, blob type, index tags). Rules are evaluated on a schedule, not instantly.

Example policy (ages are placeholders; set yours from real access patterns):

```json
{
  "rules": [
    {
      "enabled": true,
      "name": "age-out-logs",
      "type": "Lifecycle",
      "definition": {
        "filters": { "blobTypes": ["blockBlob"], "prefixMatch": ["logs/"] },
        "actions": {
          "baseBlob": {
            "tierToCool":    { "daysAfterModificationGreaterThan": 30 },
            "tierToCold":    { "daysAfterModificationGreaterThan": 90 },
            "tierToArchive": { "daysAfterModificationGreaterThan": 180 },
            "delete":        { "daysAfterModificationGreaterThan": 2555 }
          }
        }
      }
    }
  ]
}
```

---

## 6. Security

![Security layers](images/06-security-layers.png)

**Analogy:** a building with a perimeter fence (network), a front desk checking IDs (identity), temporary visitor passes (SAS), a master key (account key), and a safe inside (encryption and data protection).

### 6.1 Authorisation methods (best to worst)

| Method | What it is | Recommendation |
|---|---|---|
| **Microsoft Entra ID + Azure RBAC** | Users, groups, service principals and **managed identities** get roles | **Preferred.** No secrets to leak. Roles like *Storage Blob Data Reader / Contributor / Owner*. |
| **User delegation SAS** | Time-limited token signed with Entra credentials | Best way to hand out temporary, scoped access to Blob. |
| **Service / account SAS** | Token signed with the account key | OK with short expiry and minimal permissions; revoking means rotating the key or deleting a stored access policy. |
| **Shared Key (account keys)** | Two keys that grant **full control** | Avoid in apps. Rotate regularly; consider disabling Shared Key authorisation once everything uses Entra ID. |
| **Anonymous (public) access** | Anyone with the URL can read | Off by default on new accounts. Keep it off unless intentionally publishing public content. |

```mermaid
sequenceDiagram
    participant App
    participant Entra as Microsoft Entra ID
    participant Storage
    App->>Entra: Sign in (managed identity)
    Entra-->>App: OAuth token
    App->>Storage: Request + token
    Storage->>Storage: Check RBAC role assignment
    Storage-->>App: Data or 403
```

**RBAC gotcha:** *Owner/Contributor* on the account are **management-plane** roles (they manage the account). Reading blob **data** needs a **data-plane** role such as *Storage Blob Data Reader*, though Owner/Contributor can fetch keys and so reach data that way.

### 6.2 Encryption

- **At rest:** always on, AES-256. Keys are **Microsoft-managed** by default, or **customer-managed** in Azure Key Vault / Managed HSM for extra control. Infrastructure (double) encryption is an optional extra layer.
- **In transit:** enforce **Secure transfer required** (HTTPS only) and set a minimum **TLS version (1.2)**.

---

## 7. Data protection

Redundancy is not backup. Add these for accidental or malicious deletion:

| Feature | Protects against | Notes |
|---|---|---|
| **Soft delete (blobs, containers, file shares)** | Accidental delete/overwrite | Retention period you choose; recover within it. |
| **Versioning** | Overwrites | Keeps previous versions automatically (storage costs grow, so pair with lifecycle rules). |
| **Snapshots** | Point-in-time copies | Manual or scripted. |
| **Point-in-time restore** | Restore block blobs to an earlier time | Requires versioning, change feed and soft delete. |
| **Immutability (WORM) policies** | Tampering, ransomware, compliance | Time-based retention or legal hold. |
| **Resource lock** | Deleting the account itself | Azure resource lock (CanNotDelete). |
| **Backup (Azure Backup)** | Longer-term recovery | Available for Blob and Files. |

---

## 8. Networking

| Option | Behaviour | When |
|---|---|---|
| **Public endpoint, all networks** | Reachable from the internet (still needs auth) | Dev/test only |
| **Firewall: selected networks / IP ranges** | Allow only listed VNet subnets and public IPs | Common baseline |
| **Service endpoint** | Traffic from a subnet goes over Azure backbone to the service's public endpoint | Simple, free |
| **Private endpoint (Private Link)** | Gives the account a **private IP in your VNet**; disable public access | Most secure; needs **private DNS** (`privatelink.blob.core.windows.net` etc.) |

Gotcha: you need a **separate private endpoint per sub-resource** (blob, file, queue, table, dfs).

---

## 9. Cost model

I am deliberately **not quoting prices**: they vary by region, redundancy, tier and currency, and change over time. Get real AUD numbers from the [Azure Pricing Calculator](https://azure.microsoft.com/pricing/calculator/) and the [Blob Storage pricing page](https://azure.microsoft.com/pricing/details/storage/blobs/), choosing your region (e.g. Australia East) and currency.

**What you pay for:**

1. **Capacity** (GB stored per month), which depends on **tier** and **redundancy** (LRS < ZRS < GRS < GZRS).
2. **Transactions** (read, write, list operations), which is higher on cooler tiers.
3. **Data retrieval** and **early deletion** fees on Cool/Cold/Archive.
4. **Data egress** (leaving the Azure region/internet; inbound is free). Geo-replication also incurs a data transfer charge.
5. **Features:** versioning/snapshots (extra stored copies), premium performance, Azure File Sync, private endpoints, etc.

**Cost-saving habits:** right-size redundancy per workload (not everything needs GZRS), use lifecycle rules, delete old versions/snapshots, and keep compute in the same region as the data.

---

## 10. Hands-on labs

Use a **free trial or sandbox subscription**. Replace `<unique>` with something random (lowercase and digits). Commands use Azure CLI in Bash; in PowerShell adjust variable syntax.

### Lab 0: Set up

```bash
az login
RG=rg-storage-lab
LOC=australiaeast
SA=stlab<unique>          # 3-24 chars, lowercase letters and digits
az group create -n $RG -l $LOC
```

### Lab 1: Create a secure GPv2 account

```bash
az storage account create \
  -n $SA -g $RG -l $LOC \
  --kind StorageV2 --sku Standard_LRS \
  --access-tier Hot \
  --min-tls-version TLS1_2 \
  --allow-blob-public-access false \
  --https-only true
```

Check in the portal: **Overview**, **Data protection**, **Networking**, **Encryption**. Take screenshots into `images/` if you want to extend this guide.

### Lab 2: Blob with Entra ID auth (no keys)

```bash
# Give yourself a data-plane role
ME=$(az ad signed-in-user show --query id -o tsv)
SCOPE=$(az storage account show -n $SA -g $RG --query id -o tsv)
az role assignment create --assignee $ME --role "Storage Blob Data Contributor" --scope $SCOPE

# Wait a minute for the role to propagate, then:
echo "hello azure storage" > hello.txt
az storage container create --account-name $SA -n docs --auth-mode login
az storage blob upload --account-name $SA -c docs -n hello.txt -f hello.txt --auth-mode login
az storage blob list --account-name $SA -c docs --auth-mode login -o table
```

### Lab 3: Change the tier

```bash
az storage blob set-tier --account-name $SA -c docs -n hello.txt --tier Cool --auth-mode login
az storage blob show --account-name $SA -c docs -n hello.txt --auth-mode login --query properties.blobTier
```

### Lab 4: Temporary access with a user delegation SAS

```bash
EXPIRY=$(date -u -d "+1 hour" '+%Y-%m-%dT%H:%MZ')
az storage blob generate-sas --account-name $SA -c docs -n hello.txt \
  --permissions r --expiry $EXPIRY --auth-mode login --as-user --full-uri
```

Open the URL in a browser (works), wait for expiry (fails).

### Lab 5: Change redundancy

```bash
az storage account update -n $SA -g $RG --sku Standard_GRS
az storage account show -n $SA -g $RG --query "{sku:sku.name, status:statusOfSecondary}"
```

### Lab 6: Lifecycle rule

Save the JSON from section 5 as `policy.json`, then:

```bash
az storage account management-policy create --account-name $SA -g $RG --policy @policy.json
```

### Lab 7: Azure Files share

```bash
az storage share-rm create --storage-account $SA -g $RG --name labshare --quota 5
```

In the portal open the share, click **Connect**, and copy the script for your OS. (Needs outbound port 445.)

### Lab 8: Queue and Table

```bash
# Queue
az storage queue create --account-name $SA -n jobs --auth-mode login
az storage message put --account-name $SA --queue-name jobs --content "process-order-1001" --auth-mode login
az storage message peek --account-name $SA --queue-name jobs --auth-mode login

# Table (may need role "Storage Table Data Contributor")
az storage table create --account-name $SA -n devices --auth-mode login
az storage entity insert --account-name $SA -t devices --auth-mode login \
  -e PartitionKey=melbourne RowKey=device001 Status=online
```

### Lab 9: Break it on purpose (learning gold)

1. Set the firewall to **Selected networks** with no rules, retry Lab 2 commands, and read the 403 error.
2. Remove your RBAC role and retry. Note the difference between a network denial and an authorisation denial.
3. Enable soft delete, delete a blob, then restore it from the portal.

---

## 11. AWS comparison cheat sheet

| Azure | Closest AWS | Key difference |
|---|---|---|
| Storage account | *(no direct equivalent)* | A namespace/billing/config wrapper holding several services; S3 buckets stand alone. |
| Blob container | S3 bucket | Container lives inside an account; account name is globally unique. |
| Blob Storage | Amazon S3 | Similar object model. |
| Hot / Cool / Cold / Archive | S3 Standard / Standard-IA / Glacier tiers | Azure sets default tier per account and individual tier per blob. |
| Azure Files | Amazon EFS / FSx | Azure Files natively speaks SMB and NFS. |
| Queue Storage | Amazon SQS (standard) | Simpler; Service Bus is nearer SQS FIFO / SNS. |
| Table Storage | DynamoDB (loosely) | Much simpler, far fewer features. |
| ADLS Gen2 | S3 + Lake Formation (loosely) | Adds hierarchical namespace and POSIX ACLs. |
| SAS token | S3 pre-signed URL | SAS can cover whole containers and carry permission sets. |
| Entra ID + RBAC | IAM roles/policies | Role assignments at a scope, not JSON policy documents. |
| Lifecycle management | S3 Lifecycle | Same idea. |
| Private endpoint | VPC interface endpoint | Same idea. |

---

## 12. AZ-104 quick revision

- Account names: 3-24, lowercase+digits, globally unique. Endpoints derive from the name.
- Recommended kind: **StorageV2 (GPv2)**.
- Default tier: **Hot or Cool only**; Archive is blob-level and offline.
- Min retention: Cool 30d, Cold 90d, Archive 180d.
- **LRS** 1 datacenter, **ZRS** 3 zones, **GRS** LRS + paired region, **GZRS** ZRS + paired region; **RA-** adds read access to the secondary.
- Replication to a secondary region is **asynchronous**.
- Prefer **Entra ID/RBAC**; use **user delegation SAS** for temporary Blob access; **stored access policies** let you revoke service SAS.
- **Private endpoint** = private IP; needs private DNS; one per sub-service.
- **Soft delete + versioning + point-in-time restore** protect against mistakes; redundancy does not.
- **Lifecycle management** automates tiering/deletion.
- **Azure File Sync** = on-prem caching of Azure Files. **Import/Export** and **AzCopy** move data in bulk; **Storage Explorer** is the GUI.
- **Hierarchical namespace** = Data Lake Gen2.
- Management roles (Contributor) differ from **data roles** (Storage Blob Data *).

---

## 13. Cleanup

Everything from the labs sits in one resource group. Delete it to stop all charges:

```bash
az group delete -n rg-storage-lab --yes --no-wait
```

Also remove local files (`hello.txt`, `policy.json`) and check **Cost Management** the next day to confirm nothing is still running.

---

## References

- Microsoft Learn: [Storage account overview](https://learn.microsoft.com/azure/storage/common/storage-account-overview)
- Microsoft Learn: [Redundancy](https://learn.microsoft.com/azure/storage/common/storage-redundancy)
- Microsoft Learn: [Blob access tiers](https://learn.microsoft.com/azure/storage/blobs/access-tiers-overview)
- Microsoft Learn: [Lifecycle management](https://learn.microsoft.com/azure/storage/blobs/lifecycle-management-overview)
- Microsoft Learn: [Security recommendations for Blob Storage](https://learn.microsoft.com/azure/storage/blobs/security-recommendations)
- Source video (topic base): https://www.youtube.com/watch?v=z70X-uu6s-Q
