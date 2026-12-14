# Azure Storage Account: The Complete Hands-On Guide

> Everything you need to know about Azure Storage accounts, from "what is it?" to a secure, cost-optimised, monitored platform you can build with Infrastructure as Code (IaC). Concepts first (short, with analogies), then **12 scenario-based labs** that make it stick.

![Learning roadmap](images/10-learning-roadmap.png)

**Who this is for:** someone who already knows cloud basics (this guide maps every concept to **AWS** and **SQL Server** so it clicks faster) and wants to be job-ready on Azure storage for Cloud / DevOps / Data Engineering roles.

**How to use it:** read a section (5-10 min), do the matching lab (20-40 min), answer the check questions, tick the verification list, take screenshots. Do not binge-read; the labs are where the learning happens.

---

## Table of contents

1. [Setup, cost guardrails and conventions](#1-setup-cost-guardrails-and-conventions)
2. [Storage account fundamentals](#2-storage-account-fundamentals)
3. [Redundancy: where do the copies live?](#3-redundancy-where-do-the-copies-live)
4. [Blob Storage (and Data Lake Gen2)](#4-blob-storage-and-data-lake-gen2)
5. [Access tiers and lifecycle management](#5-access-tiers-and-lifecycle-management)
6. [Azure Files](#6-azure-files)
7. [Queue Storage](#7-queue-storage)
8. [Table Storage](#8-table-storage)
9. [Security: identity, keys, SAS, encryption](#9-security-identity-keys-sas-encryption)
10. [Networking: firewall, service endpoints, private endpoints](#10-networking-firewall-service-endpoints-private-endpoints)
11. [Data protection and disaster recovery](#11-data-protection-and-disaster-recovery)
12. [Moving data: tools and patterns](#12-moving-data-tools-and-patterns)
13. [Monitoring and alerting](#13-monitoring-and-alerting)
14. [Cost model and optimisation](#14-cost-model-and-optimisation)
15. [Infrastructure as Code: Bicep and Terraform](#15-infrastructure-as-code-bicep-and-terraform)
16. [Hands-on labs (1-12)](#16-hands-on-labs)
17. [Scenario quiz: choose the right design](#17-scenario-quiz-choose-the-right-design)
18. [Troubleshooting cheat sheet](#18-troubleshooting-cheat-sheet)
19. [Command and limits cheat sheet](#19-command-and-limits-cheat-sheet)
20. [Glossary, AWS mapping and further reading](#20-glossary-aws-mapping-and-further-reading)

---

## 1. Setup, cost guardrails and conventions

### 1.1 What you need

| Item | Notes |
|---|---|
| Azure subscription | A Free Trial / Free Account is enough for every lab. |
| Azure CLI (Command-Line Interface) 2.60+ | macOS: `brew install azure-cli`. Update with `az upgrade`. Newer features (for example the Cold tier in lifecycle rules) need a recent CLI. |
| AzCopy (optional) | macOS: `brew install azcopy` |
| Python 3.9+ | For the Queue and Table labs. |
| Azure Storage Explorer (optional) | GUI for browsing data. |
| A text editor / VS Code | For JSON, Bicep, Terraform. |

> **Azure Cloud Shell** (the `>_` icon in the portal) works for most labs and needs no installs. Exceptions: Lab 7 (mounting a share) and Lab 9 (testing from inside a VNet) need a VM.

### 1.2 Cost guardrails (do this first)

This guide deliberately does **not** quote dollar figures: Microsoft's pricing pages render live AUD (Australian dollar) rates with JavaScript, so they could not be verified when this guide was written, and prices change. Use the official sources and set guardrails:

- **Blob pricing:** <https://azure.microsoft.com/en-au/pricing/details/storage/blobs/>
- **Files pricing:** <https://azure.microsoft.com/en-au/pricing/details/storage/files/>
- **Queues / Tables pricing:** <https://azure.microsoft.com/en-au/pricing/details/storage/>
- **Pricing calculator** (choose region *Australia East* and currency *AUD*): <https://azure.microsoft.com/en-au/pricing/calculator/>

Labs use a few KB of data, so storage itself should be tiny. The things that **bill by the hour even when idle** are what to watch: a VM (Labs 7 and 9), a Private Endpoint (Lab 9), SFTP if you enable it, Log Analytics ingestion (Lab 10), Microsoft Defender for Storage, and Premium file shares. Remember: Microsoft documents that blob cost depends on volume stored, operations and data transfer, and redundancy option ([source](https://azure.microsoft.com/en-au/pricing/details/storage/blobs/)).

**Do these now:**

1. Portal > *Cost Management > Budgets* > create a monthly budget with email alerts at 50 / 80 / 100%.
2. Put every lab in **one resource group** (`rg-storage-lab`) with a `purpose=learning` tag.
3. At the end of each session run the cleanup in [Lab 12](#lab-12-capstone-contoso-retail-storage-platform) (or `labs/cleanup.sh`).
4. After day one, open *Cost analysis* and filter by the resource group to confirm what is actually costing money.

### 1.3 Conventions used in this guide

- Commands are **bash/zsh** (macOS/Linux/Cloud Shell). Windows PowerShell users: change variable syntax (`$env:SA = "..."`).
- Variables used throughout (set them once per terminal session):

```bash
export LOCATION=australiaeast          # change if your subscription has quota limits there
export RG=rg-storage-lab
export SA=stlab$RANDOM$RANDOM         # must be globally unique, 3-24 lowercase letters/numbers
```

- Never commit secrets: account keys, SAS URLs, connection strings, subscription IDs. Use `.gitignore` and screenshots with IDs blurred.
- **Format of each concept section:** simple explanation > analogy > AWS and SQL Server comparison > architecture > worked example > trade-offs.

---

## 2. Storage account fundamentals

### 2.1 What it is

An **Azure Storage account** is a container resource that gives you a **unique namespace** (a DNS name) for Azure's data services: Blob, Files, Queues and Tables. You pay for what you store and do, and set policies (redundancy, networking, encryption, identity) at the account level. Microsoft's overview describes it as holding all your storage data objects: blobs, files, queues and tables ([source](https://learn.microsoft.com/en-us/azure/storage/common/storage-account-overview)).

> **Analogy:** the storage account is a **building with its own street address** (the DNS name). Inside are four departments: a warehouse (Blob), a shared office drive (Files), an inbox tray (Queue) and an index-card cabinet (Table). The building's security, insurance and opening hours (networking, redundancy, encryption) apply to all departments.

![Storage account overview](images/01-storage-account-overview.png)

| | Azure | AWS | SQL Server |
|---|---|---|---|
| Object store | Blob Storage | S3 | Backup-to-URL target, `FILESTREAM` alternative |
| File share | Azure Files | EFS / FSx | A UNC share (`\\server\share`), FCI shared storage |
| Queue | Queue Storage | SQS | Service Broker / a table used as a queue |
| NoSQL key-value | Table Storage | DynamoDB (roughly) | A two-column-key table without joins |
| Block disks | Managed Disks (separate service) | EBS | Data/log volumes |

### 2.2 Account types (kinds) and performance

Microsoft recommends these account types for most scenarios ([source](https://learn.microsoft.com/en-us/azure/storage/common/storage-account-overview)):

| Type | Services | Redundancy | Use it for |
|---|---|---|---|
| **Standard general-purpose v2 (GPv2)** | Blob, Files, Queue, Table (+ disks via page blobs) | LRS, ZRS, GRS, GZRS, RA-GRS, RA-GZRS | **Default choice** for almost everything. |
| **Premium block blobs** | Blob (block + append), Data Lake | LRS, ZRS | Low, consistent latency; many small objects; high transaction rates (analytics, AI/ML pipelines). |
| **Premium file shares** | Files only | LRS, ZRS | High-performance file shares, SMB **and NFS** (Network File System), databases on files. |
| **Premium page blobs** | Page blobs only | LRS, ZRS | High-performance VM-disk-like random I/O (rare today; most people use managed disks). |

Legacy kinds (GPv1, "BlobStorage", classic) exist; **do not create them**. Upgrade GPv1 to GPv2 and check Microsoft Learn for current retirement notices.

**Standard vs Premium:** Standard = hard disk drives (HDD) with the cheapest cost per GB; Premium = solid-state drives (SSD) with lower latency and pricing optimised for high transaction rates.

**Trade-offs:** Premium is far faster but costs more per GB and has fewer redundancy options (no geo-redundancy), so you handle DR yourself (for example replicate to a second account).

### 2.3 Naming, endpoints and limits you must know

- **Account name:** 3-24 characters, **lowercase letters and numbers only**, **globally unique** across Azure (it becomes part of the DNS name). Cloud Adoption Framework convention: `st<workload><env><region><nnn>`, for example `stcontosoprodaue001`.
- **Container name:** 3-63 chars, lowercase letters, numbers, hyphens.
- **Endpoints:** `https://<account>.blob.core.windows.net`, `.file.`, `.queue.`, `.table.`, `.dfs.` (Data Lake Gen2), `.web.` (static website).
- **Quota:** per Microsoft Learn, a subscription can host up to 250 storage accounts per region, and the default maximum account capacity is 5 PiB ([source](https://learn.microsoft.com/en-us/training/modules/connect-an-app-to-azure-storage/2-explore-azure-storage)). Limits can change, so check the scalability targets page before designing at scale.
- **Block blob** max size ~190.7 TiB; **page blob** max 8 TiB ([source](https://learn.microsoft.com/en-us/azure/storage/blobs/reference)).

### 2.4 Design principle: how many storage accounts?

Think of an account as a **security and cost boundary**, not a folder. Split accounts when you need different: redundancy, network rules, encryption keys, regions, lifecycle policies, or chargeback. Keep one account per *workload and environment* (not one giant shared account, not one per container).

| Option | Pros | Cons |
|---|---|---|
| One shared account for everything | Simple to find | Blast radius is huge; shared limits; one network policy for all |
| One account per workload/environment | Clean RBAC, networking, cost tracking | More resources to manage (solve with IaC) |
| One account per container | Maximum isolation | Account sprawl, hits the per-region limit |

> **SQL Server analogy:** it is like deciding between one SQL instance for every database vs. one per application: shared instance settings (the account) vs. per-database settings (the container).

---

## 3. Redundancy: where do the copies live?

Azure always stores multiple copies. You choose **how far apart** they are.

![Redundancy options](images/02-redundancy-options.png)

| Option | Copies / location | Durability (per year, per Microsoft) | Survives | Notes |
|---|---|---|---|---|
| **LRS** (Locally Redundant) | 3 copies in one datacenter | 11 nines | Disk/rack failure | Cheapest. Dev/test, rebuildable data. |
| **ZRS** (Zone-Redundant) | 3 copies across 3 availability zones (sync) | 12 nines | A zone outage | Good prod default where zones exist. |
| **GRS** (Geo-Redundant) | LRS in primary + async copy to paired region | 16 nines | A region outage | Secondary not readable unless RA-GRS. |
| **GZRS** (Geo-Zone-Redundant) | ZRS in primary + async copy to paired region | 16 nines | Zone **and** region outage | Highest resilience. |
| **RA-GRS / RA-GZRS** | As above + **read access** to secondary endpoint | 16 nines | As above | Apps can read from `<acct>-secondary` during an outage. |

> **Analogy:** photocopies of an important contract. LRS: three copies in the same filing cabinet. ZRS: three copies in three different rooms of the building. GRS: copies in your cabinet plus a courier delivers one to another city, with a delay. RA = you are allowed to read the courier's copy.

**Key facts**

- Geo replication is **asynchronous**, so a failover can lose recent writes. Check the `Last Sync Time` property; there is no hard RPO (Recovery Point Objective) guarantee.
- **Customer-managed account failover** promotes the secondary to primary (after which the account is LRS in the new primary until you reconfigure). Treat it as a DR drill with data-loss risk, not a routine action.
- Premium accounts: LRS and ZRS only. Availability zones depend on the region (Australia East has them).
- You can **change** redundancy later for most combinations (some conversions need a support request or a live migration process); check current docs.

**Comparison**

| Concept | Azure | AWS | SQL Server |
|---|---|---|---|
| Same-site copies | LRS | S3 stores across >= 3 AZs by default | RAID / local storage |
| Multi-zone | ZRS | S3 Standard (multi-AZ) | Synchronous Availability Group (AG) across zones |
| Cross-region | GRS / GZRS | Cross-Region Replication (CRR) | Asynchronous AG / log shipping |

**Worked example:** a payroll-export bucket must survive a region outage but is only read monthly: choose **GRS or GZRS** (Standard), tier **Cool**, enable versioning. A dev scratch account: **LRS**, Hot, delete after 7 days.

**Trade-offs:** each step up (LRS > ZRS > GRS > GZRS) increases cost and write latency slightly and complexity (secondary endpoints, failover). Geo options protect against *infrastructure loss*, **not** against accidental deletion or corruption (replication copies the delete too); that is what soft delete, versioning and backups are for ([section 11](#11-data-protection-and-disaster-recovery)).

---
## 4. Blob Storage (and Data Lake Gen2)

### 4.1 What it is

**Blob** (Binary Large OBject) Storage is Azure's **object store**: you put any file (image, video, backup, log, Parquet) in a **container** and get it back over HTTPS. No servers, no file system to manage, virtually unlimited scale.

> **Analogy:** a giant **warehouse with labelled boxes**. Each container is a box; each blob is an item with a label (its name). There are no real shelves/folders; "folders" are just slashes in the label.

![Blob namespace and types](images/04-blob-namespace-and-types.png)

| Blob type | Built from | Typical use |
|---|---|---|
| **Block blob** | Blocks you upload in parallel and commit | Files, images, backups, data lake files. **99% of cases.** |
| **Append blob** | Blocks that can only be appended | Log files, audit trails |
| **Page blob** | 512-byte pages with random read/write | VM disks (VHD), legacy database files |

### 4.2 Core features you should know

| Feature | One-line explanation |
|---|---|
| **Containers** | Namespace + access boundary inside an account. Public access level: *private* (default), *blob*, *container* (avoid). |
| **Metadata and index tags** | Key/value labels on blobs. **Index tags** are searchable across the account. |
| **Snapshots / versioning** | Point-in-time copies of a blob (manual vs automatic). See [section 11](#11-data-protection-and-disaster-recovery). |
| **Soft delete** | Deleted blobs/containers kept for N days so you can undelete. |
| **Lifecycle management** | Rules that move data between tiers and delete it. See [section 5](#5-access-tiers-and-lifecycle-management). |
| **Immutable storage (WORM)** | Write Once, Read Many: legal hold / time-based retention for compliance. |
| **Change feed** | Ordered log of blob changes (needed for point-in-time restore and object replication). |
| **Object replication** | Async copy of blobs between two accounts (cross-region, cross-subscription). |
| **Events** | Blob created/deleted events go to Event Grid, which triggers Azure Functions / Logic Apps / queues. |
| **Static website** | Serve HTML/CSS/JS from the special `$web` container (see Lab 6). |
| **Data Lake Storage Gen2** | Enable the **hierarchical namespace (HNS)** at creation for real folders, ACLs and big-data performance. |
| **SFTP** | Secure File Transfer Protocol endpoint (needs HNS; billed while enabled). |
| **NFS 3.0** | Mount a container over NFS from Linux (needs HNS and network restrictions). |

### 4.3 Data Lake Gen2: the data engineer's view

Enabling HNS turns the flat blob namespace into a **true file system**: `abfss://container@account.dfs.core.windows.net/path/file`. Directories can be renamed/deleted atomically, and you can set POSIX-style **ACLs** (Access Control Lists) per folder/file. It is the standard landing zone for **Medallion architecture** (bronze/silver/gold) used with Spark, Databricks, Synapse and Microsoft Fabric.

| | Azure ADLS Gen2 | AWS | SQL Server world |
|---|---|---|---|
| Storage | ADLS Gen2 (blob + HNS) | S3 (+ Lake Formation) | Staging folders / file groups |
| Path | `abfss://c@acct.dfs.core.windows.net/` | `s3://bucket/` | `\\share\folder\` or `BULK INSERT` source |
| Folder rename | Atomic (HNS) | Copy + delete | File system rename |

> **Decision:** if the data will be consumed by analytics engines, **enable HNS at creation** (plan ahead; check Microsoft's "Blob Storage feature support" table because some features differ with HNS). If it is just app files and backups, leave it off.

### 4.4 Worked example

An e-commerce site stores product images. Design: GPv2, ZRS, Hot tier, container `product-images` (private), a **user delegation SAS** or CDN (Content Delivery Network) for delivery, lifecycle to Cool after 90 days of no access, soft delete 7 days, versioning on, Event Grid event on upload triggering a thumbnail Function.

**Trade-offs**

| Choice | Benefit | Cost |
|---|---|---|
| HNS on | Folder semantics, ACLs, analytics performance | Fewer supported features/combinations, some costs differ |
| Premium block blob | Low latency, many small objects | Higher $/GB, no geo-redundancy |
| Public container | Easy sharing | Data exposure risk. **Prefer private + SAS / Entra ID.** |

### 4.5 Check your understanding

1. Why is a blob "folder rename" expensive on a standard account?
2. Which blob type would you use for application logs that only grow?
3. When must you decide on HNS?

<details><summary>Answers</summary>

1. There are no real folders; renaming means copying and deleting every blob whose name starts with the prefix.
2. Append blob.
3. At account creation (plan before you create the account).
</details>

---

## 5. Access tiers and lifecycle management

### 5.1 The four tiers

![Access tiers](images/03-access-tiers.png)

| Tier | Online? | Min. stay (early-deletion period) | Storage $/GB | Access $ | Use it for |
|---|---|---|---|---|---|
| **Hot** | Yes | none | Highest | Lowest | Active data |
| **Cool** | Yes | **30 days** | Lower | Higher | Short-term backups, older media |
| **Cold** | Yes | **90 days** | Lower still | Higher still | Rarely accessed but must stay online |
| **Archive** | **No (offline)** | **180 days** | Lowest | Highest + rehydration wait | Compliance retention, old backups |

The 30/90/180-day early-deletion periods are documented on Microsoft's pricing page ([source](https://azure.microsoft.com/en-us/pricing/details/storage/blobs/archive-ga)): moving or deleting a blob earlier than that still incurs a charge for the remaining days.

> **Analogy:** your **wardrobe** (Hot) > **garage** (Cool) > **storage unit across town** (Cold) > **a bank vault that needs a few hours' notice** (Archive). Cheaper to keep, harder and costlier to fetch.

- **Account default tier** is Hot or Cool. **Cold and Archive are set on individual blobs** (manually or by lifecycle policy).
- **Archive blobs cannot be read** until **rehydrated** to Hot/Cool (and Cold where supported). Rehydration priority: *Standard* (up to many hours) or *High* (faster, costs more, best for small blobs).
- Lifecycle rules can also use **last access time** (enable access tracking) to tier by use rather than age.

| Concept | Azure | AWS | SQL Server |
|---|---|---|---|
| Hot | Hot | S3 Standard | Active filegroup on fast disk |
| Cool / Cold | Cool / Cold | S3 Standard-IA / Glacier Instant Retrieval | Partitioned older data on cheaper disks |
| Archive | Archive | S3 Glacier Flexible Retrieval / Deep Archive | Backup tapes / cold backups |
| Rules | Lifecycle management policy | S3 Lifecycle | Partition switching / archive jobs |

### 5.2 Lifecycle management

![Lifecycle timeline](images/08-lifecycle-timeline.png)

A **lifecycle management policy** is a JSON document with rules: *filters* (blob type, prefix, index tags) and *actions* (`tierToCool`, `tierToCold`, `tierToArchive`, `delete`, for base blobs, snapshots and versions). Thresholds must increase (cool < cold < archive < delete). Rules run roughly once a day, so a new policy can take up to a day to show effect. See [`labs/lifecycle-policy.json`](labs/lifecycle-policy.json).

**Worked example (cost):** application logs, read heavily for 30 days, rarely for 6 months, must be kept 1 year: Hot 0-30 > Cool 30-90 > Cold 90-180 > Archive 180-365 > delete at 365. To put numbers on it, use the pricing calculator for *Australia East, AUD*: enter GB per tier, expected operations and retrieval volume, then compare against "all Hot".

**Trade-offs and gotchas**

- Tiering tiny blobs can **cost more** than it saves (per-operation and early-deletion charges).
- Archive reads are slow and expensive: never put anything there that someone might need within an hour.
- Changing tier = write operation + (for moving from Cool/Cold/Archive early) early-deletion charges.
- Versioning + lifecycle: add rules for **previous versions** too, or old versions silently pile up.

### 5.3 Check your understanding

1. A blob moves Hot > Cool on day 5, then you delete it on day 12. What happens cost-wise?
2. Why can't you set a rule that archives at day 30 and cools at day 60?
3. What do you need to do before reading an Archive blob?

<details><summary>Answers</summary>

1. You are charged for the remainder of the 30-day Cool minimum (early deletion).
2. Thresholds must increase in order of colder tiers (cool < cold < archive < delete).
3. Rehydrate it (change tier or copy it to an online tier) and wait for the rehydration to finish.
</details>

---

## 6. Azure Files

### 6.1 What it is

**Azure Files** gives you fully managed **file shares** you mount like a network drive, over **SMB** (Server Message Block, Windows/macOS/Linux), **NFS** (Network File System, Linux) and a REST API. Many VMs and on-premises machines can mount the same share at once.

> **Analogy:** the **shared drive in the office** (`S:\`) that everyone opens, except Microsoft runs the file server for you.

| | Azure Files | AWS | SQL Server |
|---|---|---|---|
| Managed file share | Azure Files | EFS (NFS) / FSx for Windows (SMB) | A UNC path; Premium shares can back **Failover Cluster Instances** |
| Hybrid cache | Azure File Sync | Storage Gateway (file) | n/a |
| Snapshots | Share snapshots | EFS / FSx backups | Database snapshots (different thing) |

### 6.2 Billing models and tiers (important and changing)

Microsoft currently describes **three** billing models: **provisioned v2**, **provisioned v1** and **pay-as-you-go**; it recommends provisioned v2 for all new Azure Files deployments ([source](https://learn.microsoft.com/th-th/Azure/storage/files/understanding-billing)).

| Model | Media | How you pay | Notes |
|---|---|---|---|
| **Provisioned v2** | HDD (standard) and SSD (premium) | Provision storage, IOPS (Input/Output Operations Per Second) and throughput separately; pay for what you provision | Recommended by Microsoft for new deployments; predictable cost. |
| **Provisioned v1** | SSD (premium) | Provision storage (IOPS/throughput scale with size) | Premium file shares; supports SMB **and** NFS. |
| **Pay-as-you-go** | HDD (standard), in a GPv2 account | Used storage + transactions + data transfer | Access tiers: **Transaction optimized, Hot, Cool**. Good for labs (you pay for what you actually use). |

Key points: NFS shares need SSD (premium) media; standard HDD shares are SMB (and REST) only ([source](https://learn.microsoft.com/training/modules/introduction-to-azure-files/3-what-is-azure-file-sync)). Provisioned shares bill for the provisioned amount **even if unused**, so delete lab shares. Microsoft is also rolling out a newer management model where file shares are top-level resources (`Microsoft.FileShares`); read the current Azure Files documentation before choosing for production.

### 6.3 Key features

- **Identity-based access** for SMB: on-premises AD DS (Active Directory Domain Services), Microsoft Entra Domain Services, or Entra Kerberos (hybrid). Share-level RBAC roles: *Storage File Data SMB Share Reader / Contributor / Elevated Contributor*.
- **Snapshots** (point-in-time, read-only, incremental) and **soft delete** for shares.
- **Azure File Sync:** cache Azure Files on a Windows Server, tiering cold files to the cloud.
- **Port 445:** SMB uses TCP 445, often blocked by home ISPs/corporate firewalls. Mount from an Azure VM, use VPN/ExpressRoute, or SMB over QUIC where supported.
- **Private endpoint** supported (sub-resource `file`).

### 6.4 Worked example

Finance team needs a department share replacing an on-prem file server: GPv2 (or provisioned v2), ZRS, SMB, identity-based access, share snapshots daily + soft delete, Azure Backup, private endpoint, mounted via GPO (Group Policy) on domain-joined PCs.

**Trade-offs:** Files is easy and POSIX/Windows-friendly but costs more per GB than blobs, has per-share performance limits, and SMB over the internet depends on port 445. If you only need object storage for apps, use Blob.

---

## 7. Queue Storage

### 7.1 What it is

**Queue Storage** is a simple, very cheap **message queue**: one component adds messages, another processes them later, so spikes don't overload the processor and parts of your system can fail independently.

> **Analogy:** a **ticket spike at a deli counter**: customers (producers) drop order slips in a tray; cooks (consumers) take one, cook it, and only then throw the slip away. If a cook walks off mid-order, the slip reappears for another cook.

![Queue flow](images/09-queue-storage-flow.png)

- Message size up to **64 KiB**; default time-to-live (TTL) is **7 days** (can be set longer or to never expire).
- **Visibility timeout:** when a consumer receives a message it becomes invisible for N seconds (default 30). If not **deleted** before that, it reappears with `dequeue count + 1`. Delivery is **at-least-once**, so processing must be **idempotent** (safe to repeat).
- **Poison messages:** if `dequeue_count` exceeds a threshold, move to a "poison" queue and alert.
- RBAC roles: *Storage Queue Data Contributor / Reader / Message Sender / Message Processor*.

| | Queue Storage | AWS | SQL Server |
|---|---|---|---|
| Simple queue | Queue Storage | SQS Standard | A table + `READPAST` locking, or Service Broker |
| Advanced messaging | **Service Bus** (FIFO-ish sessions, topics, dead-letter, transactions) | SQS FIFO / SNS / Amazon MQ | Service Broker |

**Worked example:** web checkout enqueues `{orderId}`; a Function reads the queue, charges the card, writes an entity in Table Storage, deletes the message. Black Friday spike? The queue absorbs it.

**Trade-offs:** no ordering guarantee, no topics, no built-in dead-letter, small messages. If you need those, use Service Bus (more features, higher cost). Use Queue Storage when "simple and cheap" is the requirement.

---

## 8. Table Storage

### 8.1 What it is

**Table Storage** is a **NoSQL key-attribute store**: rows ("entities") with no fixed schema, addressed by **PartitionKey + RowKey**. It is cheap and scales massively, but supports only simple queries.

> **Analogy:** an **index-card cabinet**. The PartitionKey is the drawer, the RowKey is the card's position within the drawer. Finding a card by drawer + card number is instant; asking "which cards mention Melbourne?" means flipping through everything.

| Concept | Table Storage | DynamoDB | SQL Server |
|---|---|---|---|
| Key | PartitionKey + RowKey | Partition key + sort key | Clustered composite primary key |
| Schema | Per-entity properties (max 252 custom + 3 system) | Per-item attributes | Fixed columns |
| Joins | **None** | None | Yes |
| Secondary indexes | **None** (design your keys) | GSI/LSI | Non-clustered indexes |

**Query performance ladder:** point query (PartitionKey + RowKey) fastest > partition scan > **full table scan** (slow and expensive, avoid).

**Design rules:** choose a PartitionKey that spreads load and matches your most common query; denormalise (store the data how you read it); entity limit 1 MiB. For global distribution, secondary indexes and higher throughput, use **Azure Cosmos DB for Table** (same API, premium capabilities).

**Worked example:** IoT device last-known-state table: `PartitionKey = deviceType`, `RowKey = deviceId`. Lookup by device is a point query.

**Trade-offs:** very cheap and simple, but no joins, no secondary indexes and weak querying. If you find yourself wanting `JOIN` or `ORDER BY`, you wanted a database (Azure SQL, Cosmos DB), not Table Storage.

### 8.2 Which service? (decision flow)

```mermaid
flowchart TD
    A["What are you storing?"] --> B{"Files / objects?"}
    B -- "Mount like a drive (SMB/NFS)" --> F["Azure Files"]
    B -- "Objects over HTTPS, media, backups, data lake" --> G["Blob Storage / ADLS Gen2"]
    A --> C{"Messages between components?"}
    C -- "Simple, cheap, up to 64 KiB" --> Q["Queue Storage"]
    C -- "Ordering, topics, dead-letter, transactions" --> SB["Service Bus"]
    A --> D{"Structured key/value rows?"}
    D -- "Simple key lookups, very cheap" --> T["Table Storage"]
    D -- "Global scale, indexes, SLAs on latency" --> CD["Cosmos DB"]
    D -- "Relational, joins, transactions" --> SQL["Azure SQL"]
    A --> E{"VM disk?"}
    E -- "Yes" --> MD["Managed Disks (not a storage account service)"]
```

---
## 9. Security: identity, keys, SAS, encryption

![Security layers](images/05-security-layers.png)

### 9.1 Four ways to authorise a request

| Method | What it is | Verdict |
|---|---|---|
| **Microsoft Entra ID + Azure RBAC** | Sign in as a user, group, service principal or **managed identity**; roles on the account/container grant access | **Best practice.** Auditable, revocable, no secrets. |
| **User delegation SAS** | Time-limited URL signed with Entra credentials | Good for sharing with outsiders. |
| **Service / Account SAS** | URL signed with the **account key** | Use sparingly; short expiry; stored access policy to enable revoke. |
| **Shared Key (account keys)** | Two 512-bit master keys = full control of the account | **Avoid. Disable it** (`allowSharedKeyAccess = false`) when your apps support Entra ID. |
| **Anonymous** | No credentials, public read | **Disable** at account level unless you truly host public content. |

> **Analogy:** the **account key is the master key to the whole building**. A **SAS is a hotel key card**: opens one room, only until Friday. **Entra ID + RBAC is staff ID badge**: access depends on who you are and can be switched off centrally.

| | Azure | AWS | SQL Server |
|---|---|---|---|
| Identity-based | Entra ID + RBAC | IAM roles/policies | Windows auth / logins and roles |
| Temporary link | SAS | Pre-signed URL | n/a |
| Master secret | Account key | Root/IAM access keys | `sa` password |
| App identity | Managed identity | IAM role for EC2/Lambda | Service account / gMSA |

### 9.2 RBAC essentials (control plane vs data plane)

- **Control plane** = managing the account (create, configure). Roles: Owner, Contributor, **Storage Account Contributor**.
- **Data plane** = reading/writing the data. Roles: **Storage Blob Data Owner / Contributor / Reader**, **Storage Queue Data Contributor / Reader / Message Sender / Message Processor**, **Storage Table Data Contributor / Reader**, **Storage File Data SMB Share Reader / Contributor / Elevated Contributor**.
- **Gotcha:** Owner/Contributor roles do **not** grant data access by themselves **but** they can list the account keys, which grants full data access via Shared Key. Another reason to disable shared key and restrict who has `listKeys`.
- Assign roles at the narrowest scope (a **container** rather than the account) and to **groups**, not individuals. RBAC changes take a few minutes to propagate.

### 9.3 SAS decision guide

![SAS types and flow](images/07-sas-types-and-flow.png)

```mermaid
flowchart TD
    S["Need to give temporary access?"] --> Q1{"Can the recipient sign in with Entra ID?"}
    Q1 -- "Yes" --> R["Use RBAC (no SAS)"]
    Q1 -- "No (external partner / app without identity)" --> Q2{"Blob or Data Lake only?"}
    Q2 -- "Yes" --> U["User delegation SAS (preferred)"]
    Q2 -- "No (file/queue/table)" --> SS["Service SAS tied to a stored access policy"]
```

SAS parameters: **permissions** (r, w, d, l...), **start/expiry**, **IP range**, **protocol (HTTPS only)**, resource scope (blob, container, directory). A SAS is a **bearer token**: anyone with the URL has the access.

### 9.4 Encryption

- **At rest:** always on. Storage Service Encryption (SSE) uses 256-bit AES; keys are **Microsoft-managed** by default. Options: **customer-managed keys (CMK)** in Azure Key Vault / Managed HSM (Hardware Security Module); **infrastructure encryption** (double encryption, set at account creation); **encryption scopes** (different keys per container/blob).
- **In transit:** require HTTPS (`supportsHttpsTrafficOnly`), set **minimum TLS 1.2**. SMB 3.x encryption for Azure Files.
- **Trade-off (CMK):** more control and compliance evidence vs. operational risk: if the key is deleted/disabled or Key Vault is unreachable, **your data is unreadable**. Enable soft delete + purge protection on the vault.

### 9.5 Hardening checklist (apply to every account)

- [ ] GPv2 (or required Premium type); no legacy kinds
- [ ] Anonymous blob access **disabled**
- [ ] Shared key access **disabled** (where possible), apps use managed identity
- [ ] Minimum TLS **1.2**, secure transfer required
- [ ] Cross-tenant replication disabled (unless needed)
- [ ] Public network access limited/disabled; **private endpoint** for production
- [ ] RBAC at container scope; no standing broad Owner/Contributor
- [ ] Soft delete (blobs, containers, shares) + versioning on; resource lock on prod accounts
- [ ] Diagnostic logs to Log Analytics; alerts for deletes and key regeneration
- [ ] Defender for Storage on production accounts (check pricing first)
- [ ] Tags: owner, env, cost-centre; Azure Policy to enforce the above

> Azure Policy can **deny** non-compliant accounts (for example "storage accounts should disable public network access"). Pair policy with IaC so the secure option is the default.

---

## 10. Networking: firewall, service endpoints, private endpoints

By default a storage account has a **public endpoint** reachable from the internet (still needing authorisation). Network rules restrict *where* requests may come from. Layer them on top of identity (not instead of it).

| Option | How it works | Traffic path | Use when |
|---|---|---|---|
| **Public, all networks** | Default | Internet | Dev only |
| **Firewall: selected networks** | Allow specific public IPs / VNet subnets | Public endpoint, filtered | Simple restriction, known IPs |
| **Service endpoint** (`Microsoft.Storage`) | Subnet gets an optimised route + identity to storage | Microsoft backbone, still the **public** IP | Same-region VNet to storage, low complexity |
| **Private endpoint** | A NIC with a **private IP** in your VNet maps to one sub-resource | Private IP inside your VNet | **Production**, on-prem access via VPN/ExpressRoute, no public exposure |
| **Public access disabled** | Only private endpoints work | Private only | Strictest posture |

> **Analogy:** firewall rules are a **guard at the front door checking a guest list**. A private endpoint is a **private door from inside your own building**; you can bolt the front door shut.

![Private endpoint architecture](images/06-private-endpoint-architecture.png)

**How private endpoints work**

1. Create a **private endpoint** per sub-resource you use: `blob`, `file`, `queue`, `table`, `dfs`, `web` (each is separate).
2. Create/link a **private DNS zone** per service: `privatelink.blob.core.windows.net`, `privatelink.file.core.windows.net`, `privatelink.queue.core.windows.net`, `privatelink.table.core.windows.net`, `privatelink.dfs.core.windows.net`, `privatelink.web.core.windows.net`.
3. The normal name `myacct.blob.core.windows.net` **CNAMEs** to `myacct.privatelink.blob...`, which resolves to the **private IP** (for clients that use the private zone).
4. Clients on-prem need **DNS forwarding** to Azure DNS (or a resolver) or they will resolve the public IP.

**Hub-and-spoke tip:** put the private endpoint(s) in the hub or a dedicated "private-endpoints" subnet, link the private DNS zones to hub **and** spokes that need them, and let VNet peering carry the traffic. (The usual hub-and-spoke pattern for shared PaaS services.)

**Other points**

- **Trusted Azure services** exception: some Azure services (Backup, Event Grid...) can bypass the firewall if you tick "Allow Azure services on the trusted services list".
- **Resource instance rules** allow specific resources (a particular Synapse workspace, for example) through the firewall.
- **Static website:** serves anonymously; the storage firewall does not apply to it, and account-level "disable anonymous access" does not affect it ([source](https://learn.microsoft.com/azure/storage/blobs/storage-blob-static-website)).
- **Network Security Perimeter** is a newer way to group PaaS resources under shared network rules; check its current status in the docs.
- Private endpoints bill per hour and per GB processed: confirm in the pricing calculator.

| | Azure | AWS | SQL Server |
|---|---|---|---|
| Private access | Private endpoint (Private Link) | VPC interface endpoint (PrivateLink) | Private IP / VNet integration |
| Same-region optimised | Service endpoint | VPC **gateway** endpoint (S3) | n/a |
| Network allow-list | Storage firewall | Bucket policy + `aws:SourceVpc` | Instance firewall |

**Trade-offs:** private endpoints = strongest isolation but DNS complexity, extra cost and harder access from laptops/portals (you need VPN, Bastion or a jump host). Service endpoints are simple but still expose a public IP and don't cover on-prem.

---

## 11. Data protection and disaster recovery

Redundancy protects against **infrastructure failure**. It does **not** protect against a deleted or overwritten blob (the delete is replicated). Use layers:

| Feature | Protects against | Notes |
|---|---|---|
| **Blob soft delete** | Accidental delete/overwrite | Retention 1-365 days; undelete |
| **Container soft delete** | Deleted container | Same idea at container level |
| **Versioning** | Overwrites, bad uploads | Every write creates a version; manage cost with lifecycle |
| **Snapshots** | Manual point-in-time copy | Cheaper if few changes (store deltas) |
| **Point-in-time restore (PITR)** | Bulk corruption/deletion | Needs versioning + change feed + soft delete; restores block blobs to a past time |
| **Immutability (WORM)** | Ransomware, tampering, compliance | Time-based retention or legal hold; **locking a policy is irreversible** |
| **Azure Backup** (blobs / files) | Long-term retention, vaulted copies in another account | Operational vs vaulted backup options |
| **Share snapshots + soft delete** | File deletions on Azure Files | Per share |
| **Resource lock** (`CanNotDelete`) | Deleting the whole account | Stops accidental `az group delete` of the account |
| **Geo-redundancy + failover** | Regional outage | See [section 3](#3-redundancy-where-do-the-copies-live) |
| **Object replication** | Cross-region/subscription copy | Needs versioning (both) and change feed (source) |
| **Recover a deleted account** | Whole account deleted | Possible for a limited window (about 14 days) if the name is still free. Check current docs. |

> **SQL Server analogy:** soft delete/versioning/PITR = **recovery model + log backups + point-in-time restore**. Immutability = write-once backup targets. Failover = **disaster recovery with an async Availability Group**.

**Design pattern (production blob):** ZRS or GZRS + soft delete (7-30 days) + versioning + lifecycle for old versions + resource lock + vaulted backup for critical data + (optional) immutability for regulated records.

**DR vocabulary:** **RPO** = how much data you can afford to lose (time); **RTO** (Recovery Time Objective) = how long you can be down. Match them to the redundancy and failover design.

---

## 12. Moving data: tools and patterns

| Tool | Best for | Notes |
|---|---|---|
| **Azure portal / Storage Explorer** | Browsing, ad-hoc uploads | GUI, supports Entra ID, SAS, keys |
| **AzCopy** | Fast bulk copy to/from/between accounts, S3 to Blob | CLI; `azcopy login` for Entra ID; resumable; `sync` command |
| **Azure CLI / PowerShell** | Scripts, automation | `az storage ...` |
| **SDKs** (Python, .NET, Java, JS) | Applications | Use `DefaultAzureCredential` |
| **Azure Data Factory / Fabric Data Factory / Synapse pipelines** | Orchestrated ETL (Extract, Transform, Load) | Connectors for blob, files, SQL, etc. |
| **Azure Storage Mover** | Migrating on-prem file shares to Azure | Managed migration service |
| **Azure File Sync / robocopy** | Windows file server to Azure Files | File Sync keeps a hybrid cache |
| **Azure Data Box / Import-Export** | Tens of TB+ offline transfer | Physical devices/disks |
| **BACKUP TO URL (SQL Server)** | Database backups to blob | Uses block blobs |

```bash
# AzCopy examples (after: azcopy login)
azcopy copy "./data/*" "https://$SA.blob.core.windows.net/photos" --recursive
azcopy sync "./data" "https://$SA.blob.core.windows.net/photos" --recursive
azcopy copy "https://$SA.blob.core.windows.net/photos" "https://$SA2.blob.core.windows.net/photos" --recursive   # server-side
```

---

## 13. Monitoring and alerting

You cannot secure or optimise what you cannot see. Use three layers:

1. **Metrics** (Azure Monitor, near real time, free): `UsedCapacity`, `Transactions`, `Ingress`, `Egress`, `SuccessE2ELatency`, `Availability`. Build charts and **metric alerts** (for example Availability < 99%).
2. **Resource logs** (diagnostic settings): categories `StorageRead`, `StorageWrite`, `StorageDelete` for each service. Send to **Log Analytics** (query with KQL, Kusto Query Language), a storage account or Event Hub. Ingestion is billed.
3. **Activity log** (control plane): who changed the account, regenerated keys, changed network rules. Create **alerts** on critical operations.

Also: **Storage insights** (curated dashboards), **Defender for Storage** (malware scanning, sensitive-data and anomaly detection, billed separately).

```kusto
// Who deleted blobs in the last day?
StorageBlobLogs
| where TimeGenerated > ago(1d) and OperationName == "DeleteBlob"
| project TimeGenerated, CallerIpAddress, AuthenticationType, Uri, StatusText
| order by TimeGenerated desc

// Failed (403) requests: wrong role, firewall or SAS?
StorageBlobLogs
| where TimeGenerated > ago(1d) and StatusCode == 403
| summarize count() by StatusText, AuthenticationType, CallerIpAddress
| order by count_ desc

// Requests using the account key (should be ~0 once you disable shared key)
StorageBlobLogs
| where TimeGenerated > ago(7d) and AuthenticationType == "AccountKey"
| summarize count() by CallerIpAddress, UserAgentHeader
```

| | Azure | AWS | SQL Server |
|---|---|---|---|
| Metrics | Azure Monitor metrics | CloudWatch metrics | Performance Monitor / DMVs |
| Access logs | Diagnostic settings > `StorageBlobLogs` | S3 server access logs / CloudTrail data events | SQL Audit / Extended Events |
| Threat detection | Defender for Storage | GuardDuty for S3 | Defender for SQL |

---

## 14. Cost model and optimisation

### 14.1 What you pay for

Per Microsoft, blob cost depends on **volume stored per month, quantity and type of operations plus data transfer, and the redundancy option** ([source](https://azure.microsoft.com/en-au/pricing/details/storage/blobs/)). In practice:

| Cost driver | What increases it | How to control it |
|---|---|---|
| **Capacity** (GB-month) | Data volume, tier (Hot > Cool > Cold > Archive), redundancy level | Lifecycle tiering, delete old data/versions/snapshots, right-size redundancy |
| **Operations** (per 10,000) | Many small reads/writes/lists, tier changes, Archive reads | Batch small files, avoid chatty apps, don't scan with `list` |
| **Data retrieval / early deletion** | Cool/Cold/Archive access; deleting before 30/90/180 days | Only tier data that is truly cold |
| **Data transfer** | Egress to the internet / other regions | Keep consumers in the same region, use CDN |
| **Redundancy replication** | GRS/GZRS geo-replication transfer | Use LRS/ZRS for non-critical data |
| **Features** | Index tags, encryption scopes, SFTP (per hour), Defender, private endpoints, change feed, versioning (stored versions) | Turn on deliberately; clean up |
| **Files** | Provisioned size/IOPS/throughput (provisioned models) or used GB + transactions (pay-as-you-go) | Right-size provisioning; delete idle shares |
| **Commitment discounts** | n/a | **Reserved capacity** (1 or 3 year) for predictable blob/files volume |

### 14.2 Estimate any design in 10 minutes (do this instead of guessing)

1. Open the [Azure pricing calculator](https://azure.microsoft.com/en-au/pricing/calculator/), set **Region = Australia East**, **Currency = AUD**.
2. Add *Storage Accounts*; set type (Block Blob), redundancy, tier, **GB per tier** and **operations per month**.
3. Add *Azure Files*, *Private Link* and *Log Analytics* if you use them.
4. Save the estimate link in your repo's README as evidence.

**Cost-optimisation checklist**

- [ ] Right redundancy per data class (not GZRS for everything)
- [ ] Lifecycle policy on every blob container with ageing data (including **versions** and **snapshots**)
- [ ] Soft delete retention no longer than needed
- [ ] No orphaned snapshots, unused file shares, idle private endpoints, or leftover test accounts
- [ ] Budget + alerts; tags for chargeback
- [ ] Reserved capacity only after 2-3 months of stable usage data

---

## 15. Infrastructure as Code: Bicep and Terraform

Portal clicking is fine to learn; repeatable work is IaC. Both files are in [`labs/`](labs/).

**Bicep** ([`labs/main.bicep`](labs/main.bicep)): secure-by-default account, versioning, soft delete, private container.

```bash
az deployment group create -g $RG -f labs/main.bicep --parameters skuName=Standard_LRS
az deployment group what-if -g $RG -f labs/main.bicep      # preview changes first
```

**Terraform** ([`labs/main.tf`](labs/main.tf)): same intent for the azurerm provider.

```bash
export ARM_SUBSCRIPTION_ID=$(az account show --query id -o tsv)   # do not commit
cd labs && terraform init && terraform plan -var="rg_name=$RG"
```

Both disable shared-key access and anonymous access, require TLS 1.2, and enable soft delete + versioning. Add private endpoints and diagnostic settings in the capstone.

> **Tip (Terraform):** when `shared_access_key_enabled = false`, set `storage_use_azuread = true` in the provider block so Terraform manages containers with Entra ID instead of keys.

---
## 16. Hands-on labs

You are the cloud engineer at **Contoso Retail**. Each lab is a work request with a scenario, steps, a **verification checklist**, check questions and notes. Labs build on one resource group; Lab 7 and Lab 9 use extra resources you delete right after.

| # | Scenario | Skills | Time |
|---|---|---|---|
| 1 | "Provision a safe storage account" | Account, redundancy, endpoints, security flags | 20 min |
| 2 | "Store product images" | Containers, blobs, tiers, AzCopy | 30 min |
| 3 | "A partner needs one file for an hour" | RBAC, SAS, stored policy, disable shared key | 40 min |
| 4 | "Logs are getting expensive" | Lifecycle, Archive, rehydration | 30 min |
| 5 | "An intern overwrote the report" | Soft delete, versioning, restore | 35 min |
| 6 | "Launch a marketing microsite" | Static website | 20 min |
| 7 | "Replace the finance file server" | Azure Files, snapshots, mounting | 40 min |
| 8 | "Process orders asynchronously" | Queue + Table with Python | 40 min |
| 9 | "Security says: no public access" | Private endpoint, private DNS, managed identity | 60 min |
| 10 | "Who deleted that?" | Diagnostic logs, KQL, alerts | 40 min |
| 11 | "Survive a region outage" | RA-GRS, object replication | 40 min |
| 12 | "Build the platform with IaC" | Capstone, cleanup, portfolio | 90 min |

Before Lab 1, set the variables from [section 1.3](#13-conventions-used-in-this-guide) and run:

```bash
az login
az account show --query "{name:name}" -o table     # never publish subscription / tenant IDs
az group create -n $RG -l $LOCATION --tags purpose=learning
```

---

### Lab 1: Provision a safe storage account

**Scenario:** the platform team asks for a baseline storage account for Contoso's dev environment. It must be cheap, HTTPS-only, TLS 1.2+, and block anonymous access from day one.

**Steps**

1. Check that the name is valid and free:

```bash
az storage account check-name --name $SA --query "{available:nameAvailable, reason:reason}" -o json
az storage account check-name --name storage --query "{available:nameAvailable, reason:reason}" -o json   # taken: see the reason
```

2. Create the account (this is the secure baseline you will reuse):

```bash
az storage account create \
  --name $SA --resource-group $RG --location $LOCATION \
  --kind StorageV2 --sku Standard_LRS --access-tier Hot \
  --min-tls-version TLS1_2 --https-only true \
  --allow-blob-public-access false \
  --tags env=lab workload=contoso-storage
```

3. Inspect what you built:

```bash
az storage account show -n $SA -g $RG \
  --query "{kind:kind, sku:sku.name, tier:accessTier, tls:minimumTlsVersion, https:enableHttpsTrafficOnly, anonymous:allowBlobPublicAccess, sharedKey:allowSharedKeyAccess, endpoints:primaryEndpoints}" -o jsonc
```

4. Prove the endpoints exist and are public DNS names:

```bash
nslookup $SA.blob.core.windows.net
nslookup $SA.queue.core.windows.net
```

5. In the portal open the account and find: *Overview*, *Access keys*, *Networking*, *Data protection*, *Configuration*. Note where each setting from step 2 lives.

**Verification checklist**

- [ ] `anonymous` is `false`, `tls` is `TLS1_2`, `https` is `true`
- [ ] `sku` is `Standard_LRS`, `kind` is `StorageV2`
- [ ] Both `nslookup` commands return an IP address
- [ ] You can explain why a second attempt with the name `storage` fails

**Check questions**

1. Why must account names be lowercase and 3-24 characters?
2. Which two settings did you set that apply to *every* service in the account?
3. What would change if you chose `Premium_LRS` with `BlockBlobStorage`?

<details><summary>Answers</summary>

1. The name becomes a DNS hostname (`<name>.blob.core.windows.net`), so it must be a valid, globally unique label.
2. Minimum TLS version and HTTPS-only (also redundancy and networking, which are account-level).
3. SSD performance, only block/append blobs, LRS/ZRS only, higher price per GB, and no Files/Queues/Tables in that account.
</details>

---

### Lab 2: Store product images (Blob basics)

**Scenario:** the website team needs a private container for product images. Nobody should reach it anonymously, and old images should be cheaper to hold.

**Steps**

1. Give **yourself** data-plane access (owners do *not* get blob data access automatically):

```bash
ME=$(az ad signed-in-user show --query id -o tsv)
SA_ID=$(az storage account show -n $SA -g $RG --query id -o tsv)
az role assignment create --assignee-object-id $ME --assignee-principal-type User \
  --role "Storage Blob Data Contributor" --scope $SA_ID
```

> RBAC can take 1-5 minutes to propagate. A `403 AuthorizationPermissionMismatch` in the next steps usually means "wait and retry".

2. Create a container and upload sample files:

```bash
az storage container create --account-name $SA --name photos --auth-mode login
mkdir -p ~/storage-lab/data && cd ~/storage-lab/data
for i in 1 2 3; do echo "sample product image $i - $(date)" > file$i.txt; done
az storage blob upload-batch --account-name $SA -d photos -s . --auth-mode login
az storage blob list --account-name $SA -c photos --auth-mode login \
  --query "[].{name:name, tier:properties.blobTier, type:properties.blobType, bytes:properties.contentLength}" -o table
```

3. Create "folders" (they are just name prefixes):

```bash
az storage blob upload --account-name $SA -c photos -n "2026/dec/banner.txt" -f file1.txt --auth-mode login
az storage blob list --account-name $SA -c photos --prefix "2026/" --auth-mode login --query "[].name" -o tsv
```

4. Change a blob's tier and observe it:

```bash
az storage blob set-tier --account-name $SA -c photos -n file1.txt --tier Cool --auth-mode login
az storage blob show --account-name $SA -c photos -n file1.txt --auth-mode login --query "properties.blobTier" -o tsv
```

5. Prove anonymous access fails:

```bash
curl -s -o /dev/null -w "HTTP %{http_code}\n" "https://$SA.blob.core.windows.net/photos/file2.txt"
```

6. (Optional) Same upload with **AzCopy** using Entra ID:

```bash
azcopy login
azcopy copy "./*.txt" "https://$SA.blob.core.windows.net/photos/azcopy/" 
```

**Verification checklist**

- [ ] `file1.txt` shows tier `Cool`, others `Hot`
- [ ] The `2026/` prefix lists `2026/dec/banner.txt`
- [ ] The anonymous `curl` is **not** `200` (expect an error such as 409 `PublicAccessNotPermitted`)
- [ ] In the portal *Container > Access policy*, access level is **Private**

**Check questions**

1. Why did you assign a role although you are the subscription owner?
2. What is the difference between `--auth-mode login` and using an account key?
3. Is `2026/dec` a real folder?

<details><summary>Answers</summary>

1. Control-plane roles (Owner) manage the account; data-plane roles (Storage Blob Data *) grant read/write of blobs.
2. `login` uses your Entra identity and RBAC (auditable, revocable); keys are a shared master secret with full access.
3. No. It is part of the blob name unless HNS (Data Lake Gen2) is enabled.
</details>

---

### Lab 3: A partner needs one file for an hour (RBAC, SAS, shared key)

**Scenario:** a logistics partner needs to download `file1.txt` for one hour. You will also revoke a SAS on demand and finally **turn off account keys entirely**.

Helper (works on macOS and Linux) to create expiry timestamps in UTC:

```bash
expiry() { python3 -c "import datetime as d,sys; print((d.datetime.now(d.timezone.utc)+d.timedelta(minutes=int(sys.argv[1]))).strftime('%Y-%m-%dT%H:%MZ'))" "$1"; }
```

**Part A: user delegation SAS (recommended)**

```bash
SAS_URL=$(az storage blob generate-sas --account-name $SA -c photos -n file1.txt \
  --permissions r --expiry "$(expiry 5)" --https-only --as-user --auth-mode login --full-uri -o tsv)
curl -s -o /dev/null -w "valid SAS: HTTP %{http_code}\n" "$SAS_URL"
curl -s -o /dev/null -w "tampered SAS: HTTP %{http_code}\n" "${SAS_URL/sp=r/sp=rw}"   # permission edited -> signature mismatch
```

Wait about 6 minutes (do Part B meanwhile), then repeat the first `curl`: it should be `403` (expired).

**Part B: service SAS with a stored access policy (revocable)**

```bash
KEY=$(az storage account keys list -g $RG -n $SA --query "[0].value" -o tsv)
az storage container policy create --account-name $SA --account-key "$KEY" -c photos \
  -n partner-read --permissions r --expiry "$(expiry 1440)"
POLICY_URL=$(az storage blob generate-sas --account-name $SA --account-key "$KEY" -c photos -n file2.txt \
  --policy-name partner-read --https-only --full-uri -o tsv)
curl -s -o /dev/null -w "before revoke: HTTP %{http_code}\n" "$POLICY_URL"
az storage container policy delete --account-name $SA --account-key "$KEY" -c photos -n partner-read
sleep 30
curl -s -o /dev/null -w "after revoke: HTTP %{http_code}\n" "$POLICY_URL"      # expect 403
```

**Part C: disable shared key and prove it**

```bash
az storage account update -g $RG -n $SA --allow-shared-key-access false
az storage blob list --account-name $SA -c photos --account-key "$KEY" -o table      # expect 403 KeyBasedAuthenticationNotPermitted
az storage blob list --account-name $SA -c photos --auth-mode login -o table         # still works (Entra ID)
```

**Part D (optional): least privilege at container scope**

```bash
az role assignment create --assignee-object-id $ME --assignee-principal-type User \
  --role "Storage Blob Data Reader" --scope "$SA_ID/blobServices/default/containers/photos"
```

In the portal open *Access control (IAM) > Check access* on the container and see the effective roles.

**Verification checklist**

- [ ] Valid SAS = 200; tampered = 403; expired = 403
- [ ] Policy-based SAS works, then fails after the policy is deleted
- [ ] Key-based call returns 403 after step C; login-based call still works
- [ ] You can explain why a user delegation SAS is safer than an account SAS

**Check questions**

1. Which SAS type can you revoke without rotating the account key?
2. What breaks when `allowSharedKeyAccess = false`?
3. Why is it risky that a Contributor can still "see" the data on an account where keys are enabled?

<details><summary>Answers</summary>

1. A service SAS tied to a stored access policy (delete/modify the policy). A user delegation SAS can be revoked by revoking the user delegation key (or the identity's access).
2. Anything using Shared Key or account-key-signed SAS (including legacy tools and key-based connection strings). Use Entra ID/managed identity or a user delegation SAS instead.
3. Contributor can call `listKeys` and use the key for full data access, bypassing data-plane RBAC.
</details>

---

### Lab 4: Logs are getting expensive (lifecycle management)

**Scenario:** application logs under `photos/logs/` are hot for 30 days, rare afterwards, and must be kept one year. Automate tiering and deletion. (You cannot wait 30 days, so you will also simulate the tiers by hand.)

**Steps**

1. Review the policy in [`labs/lifecycle-policy.json`](labs/lifecycle-policy.json) and apply it:

```bash
az storage account management-policy create -g $RG --account-name $SA --policy @labs/lifecycle-policy.json
az storage account management-policy show -g $RG --account-name $SA --query "policy.rules[].{name:name, enabled:enabled}" -o table
```

2. (Optional) Tier by *last access* instead of last modified: turn on tracking and read about `daysAfterLastAccessTimeGreaterThan` in the policy docs:

```bash
az storage account blob-service-properties update -g $RG -n $SA --enable-last-access-tracking true
```

3. Simulate the journey of one blob:

```bash
echo "log line $(date)" > app.log
az storage blob upload --account-name $SA -c photos -n logs/app.log -f app.log --auth-mode login
for T in Cool Cold Archive; do
  az storage blob set-tier --account-name $SA -c photos -n logs/app.log --tier $T --auth-mode login
  az storage blob show --account-name $SA -c photos -n logs/app.log --auth-mode login --query "properties.blobTier" -o tsv
done
```

4. Try to read the Archive blob and watch it fail, then rehydrate:

```bash
az storage blob download --account-name $SA -c photos -n logs/app.log -f /tmp/app.log --auth-mode login     # expect an error: archived blob
az storage blob set-tier --account-name $SA -c photos -n logs/app.log --tier Hot --rehydrate-priority High --auth-mode login
az storage blob show --account-name $SA -c photos -n logs/app.log --auth-mode login \
  --query "properties.{tier:blobTier, rehydration:rehydrationStatus}" -o json
```

Rehydration takes time (leave it; do not wait). The blob stays in Archive with a pending rehydrate status until done.

> A blob is small here, so the **Archive early-deletion charge** for deleting it within 180 days is tiny, but remember it exists for real data.

**Verification checklist**

- [ ] The management policy exists and the rule is enabled
- [ ] You saw the blob move through Cool > Cold > Archive
- [ ] The download from Archive failed, and `rehydrationStatus` shows a pending rehydrate
- [ ] You can explain why a 1 KB blob is a poor candidate for tiering

**Check questions**

1. Why must `tierToCool` days be lower than `tierToArchive` days?
2. A rule uses `prefixMatch: ["photos/logs"]`. Which blobs does it match?
3. How long until a new policy takes effect?

<details><summary>Answers</summary>

1. Blobs move colder over time; thresholds must increase in order or the policy is invalid.
2. Blobs in container `photos` whose names start with `logs`. The prefix is `container/prefix`.
3. Policies are evaluated about once a day; the first run can take up to ~24 hours.
</details>

---

### Lab 5: An intern overwrote the report (soft delete, versioning, restore)

**Scenario:** `report.txt` was overwritten with garbage, then someone deleted a whole container. Recover both and protect against repeats.

**Part A: soft delete (blobs and containers)**

```bash
az storage account blob-service-properties update -g $RG -n $SA \
  --enable-delete-retention true --delete-retention-days 7 \
  --enable-container-delete-retention true --container-delete-retention-days 7

az storage container create --account-name $SA -n docs --auth-mode login
echo "Q4 numbers v1" > report.txt
az storage blob upload --account-name $SA -c docs -n report.txt -f report.txt --auth-mode login
az storage blob delete --account-name $SA -c docs -n report.txt --auth-mode login
az storage blob list --account-name $SA -c docs --include d --auth-mode login --query "[].{name:name, deleted:deleted}" -o table
az storage blob undelete --account-name $SA -c docs -n report.txt --auth-mode login
```

Delete and restore the **container**:

```bash
az storage container delete --account-name $SA -n docs --auth-mode login
az storage container list --account-name $SA --include-deleted --auth-mode login --query "[?deleted].{name:name, version:version}" -o table
az storage container restore --account-name $SA -n docs --deleted-version <VERSION_FROM_ABOVE> --auth-mode login
```

**Part B: versioning, change feed and point-in-time restore**

```bash
az storage account blob-service-properties update -g $RG -n $SA --enable-versioning true --enable-change-feed true
az storage account blob-service-properties update -g $RG -n $SA --enable-restore-policy true --restore-days 6
```

(Restore days must be **less than** soft-delete retention days.) Now simulate the overwrite:

```bash
echo "Q4 numbers v2" > report.txt && az storage blob upload --account-name $SA -c docs -n report.txt -f report.txt --overwrite --auth-mode login
echo "GARBAGE"      > report.txt && az storage blob upload --account-name $SA -c docs -n report.txt -f report.txt --overwrite --auth-mode login
az storage blob list --account-name $SA -c docs --include v --auth-mode login \
  --query "[?name=='report.txt'].{versionId:versionId, current:isCurrentVersion}" -o table
```

Restore a good version by downloading it and uploading it as the new current version:

```bash
az storage blob download --account-name $SA -c docs -n report.txt --version-id <GOOD_VERSION_ID> -f restored.txt --auth-mode login
cat restored.txt
az storage blob upload --account-name $SA -c docs -n report.txt -f restored.txt --overwrite --auth-mode login
```

(In the portal you can do the same with *Versions > Make current version*.)

> **Behaviour to remember:** with versioning enabled, deleting a blob keeps its data as a **previous version** (it stops being a "current" blob), so you restore from *Versions*, not only with `undelete`.

**Part C: point-in-time restore (portal)**

Portal > *Storage account > Data protection > Restore containers* (or *Containers > Restore containers*): pick a time before the overwrite and restore the `docs` container. Observe that blobs are restored in place.

**Part D (optional): immutability (portal, read the warning)**

Portal > container `docs` > *Access policy > Add policy > Time-based retention* (1 day), leave it **unlocked**, then try deleting a blob. Never lock a policy in a lab: **locked policies cannot be removed or shortened.**

**Verification checklist**

- [ ] A soft-deleted blob and container were both restored
- [ ] Versions list shows several versions; you recovered the good content
- [ ] Restore policy and change feed are enabled (portal *Data protection*)
- [ ] You can explain why geo-redundancy would **not** have saved the deleted blob

**Check questions**

1. Which three features does point-in-time restore depend on?
2. After overwriting a blob with versioning on, where does the old content go?
3. Why can immutability policies be dangerous in labs?

<details><summary>Answers</summary>

1. Soft delete, versioning and change feed.
2. It becomes a previous version of the same blob (billed as additional storage).
3. A locked time-based policy cannot be shortened or deleted; the data (and the account) cannot be removed until the retention ends.
</details>

---
### Lab 6: Launch a marketing microsite (static website)

**Scenario:** marketing wants a simple landing page with no web server.

**Steps**

1. Portal > storage account > *Data management > Static website* > **Enabled**. Index document `index.html`, error document `404.html` > Save. Note the **primary endpoint** (a `.web.core.windows.net` URL). A `$web` container is created for you.
2. Create and upload the pages:

```bash
cd ~/storage-lab
echo '<h1>Contoso Retail</h1><p>Hello from Azure Storage static website.</p>' > index.html
echo '<h1>404</h1><p>Page not found.</p>' > 404.html
az storage blob upload-batch --account-name $SA -d '$web' -s . --pattern "*.html" --content-type text/html --auth-mode login --overwrite
WEB=$(az storage account show -n $SA -g $RG --query primaryEndpoints.web -o tsv)
curl -s "$WEB"
curl -s -o /dev/null -w "HTTP %{http_code}\n" "${WEB}missing.html"
```

3. Compare endpoints: the website endpoint is **anonymous**, while the blob endpoint for the same file is still private:

```bash
curl -s -o /dev/null -w "blob endpoint: HTTP %{http_code}\n" "https://$SA.blob.core.windows.net/\$web/index.html"
```

**Verification checklist**

- [ ] The site loads over HTTPS and the missing page returns your 404 content
- [ ] The blob endpoint for `$web` is **not** publicly readable while the website endpoint is
- [ ] You understand that disabling anonymous blob access does **not** make the static website private

**Check questions**

1. How would you add a custom domain with HTTPS?
2. When is Static Web Apps or App Service a better choice?

<details><summary>Answers</summary>

1. Put Azure Front Door (or CDN) in front of the static website endpoint and attach the domain and certificate there.
2. When you need server-side APIs, authentication, staging environments or CI/CD integration out of the box; storage hosting only serves static files.
</details>

---

### Lab 7: Replace the finance file server (Azure Files)

**Scenario:** finance needs a shared drive with daily snapshots and delete protection. You use a **separate** storage account (good practice: different workload, different settings) that allows key-based SMB mounting for the lab.

**Steps**

1. Create the account and an SMB share (pay-as-you-go standard media is cheap for labs):

```bash
export SAF=stfiles$RANDOM$RANDOM
az storage account create -n $SAF -g $RG -l $LOCATION --kind StorageV2 --sku Standard_LRS --min-tls-version TLS1_2 --allow-blob-public-access false
az storage share-rm create -g $RG --storage-account $SAF --name finance --quota 5 --access-tier TransactionOptimized
az storage account file-service-properties update -g $RG --account-name $SAF --enable-delete-retention true --delete-retention-days 7
SAF_KEY=$(az storage account keys list -g $RG -n $SAF --query "[0].value" -o tsv)
```

2. Check that SMB (TCP 445) is reachable from where you are:

```bash
nc -vz $SAF.file.core.windows.net 445
```

3. **Mount the share**, using one of:

- **macOS (Finder):** Go > Connect to Server > `smb://$SAF.file.core.windows.net/finance` (replace `$SAF`), user = storage account name, password = key.
- **Windows:** `net use Z: \\<SAF>.file.core.windows.net\finance /user:localhost\<SAF> <KEY>`
- **Linux (or an Azure VM if port 445 is blocked for you):**

```bash
sudo apt-get update && sudo apt-get install -y cifs-utils
sudo mkdir -p /mnt/finance
sudo mount -t cifs //$SAF.file.core.windows.net/finance /mnt/finance \
  -o username=$SAF,password="$SAF_KEY",serverino,nosharesock,actimeo=30,vers=3.0,dir_mode=0777,file_mode=0777
```

> If port 445 is blocked, create a small Linux VM in the resource group (`az vm create -g $RG -n vm-files --image Ubuntu2204 --size Standard_B1s --admin-username azureuser --generate-ssh-keys`; pick any size your subscription allows), mount from there, and **delete the VM afterwards**.

4. Create data, snapshot, delete, restore:

```bash
echo "budget 2027" > /mnt/finance/budget.txt                      # adapt the path to your mount
SNAP=$(az storage share snapshot --account-name $SAF --account-key "$SAF_KEY" -n finance --query snapshot -o tsv)
rm /mnt/finance/budget.txt
az storage file download --account-name $SAF --account-key "$SAF_KEY" --share-name finance \
  --path budget.txt --snapshot "$SNAP" --dest ./budget-restored.txt
cat budget-restored.txt
```

5. In the portal open *File shares > finance > Snapshots* and restore a file from the snapshot. Also delete the *share* and undelete it (soft delete).

**Verification checklist**

- [ ] The share mounted and you wrote a file
- [ ] The snapshot let you recover a deleted file
- [ ] The deleted share was recovered via soft delete
- [ ] You can state why NFS shares need premium (SSD) media

**Check questions**

1. Why is SMB over the public internet often a problem?
2. Pay-as-you-go vs provisioned: which one bills you even when the share is empty?
3. In production, how should users authenticate to the share instead of the account key?

<details><summary>Answers</summary>

1. Port 445 is commonly blocked by ISPs/firewalls; use a VPN/ExpressRoute, private endpoint, or SMB over QUIC where supported.
2. Provisioned (you pay for provisioned capacity/performance regardless of use).
3. Identity-based access (AD DS, Entra Domain Services or Entra Kerberos) with the SMB share RBAC roles.
</details>

---

### Lab 8: Process orders asynchronously (Queue + Table)

**Scenario:** the checkout app drops orders in a queue; a worker processes them, retries failures and parks "poison" messages; customer status lives in a table. You code against both services with Entra ID (no keys).

**Steps**

1. Grant yourself data roles and set up Python:

```bash
az role assignment create --assignee-object-id $ME --assignee-principal-type User --role "Storage Queue Data Contributor" --scope $SA_ID
az role assignment create --assignee-object-id $ME --assignee-principal-type User --role "Storage Table Data Contributor" --scope $SA_ID
python3 -m venv .venv && source .venv/bin/activate
pip install azure-identity azure-storage-queue azure-data-tables
export SA            # scripts read the account name from this variable
```

2. Run the queue demo ([`labs/queue_demo.py`](labs/queue_demo.py)): it sends 5 orders (one malformed), processes them, retries the bad one and moves it to `orders-poison` after 3 attempts.

```bash
python labs/queue_demo.py
```

3. Run the table demo ([`labs/table_demo.py`](labs/table_demo.py)): upserts customers, then runs a **point query**, a **partition query** and a **filtered query**.

```bash
python labs/table_demo.py
```

4. In the portal (*Queues*, *Tables*, or Storage Explorer) inspect `orders-poison` and the `customers` table. Role needed for the portal to browse with Entra ID: Reader on the account plus the data role.

5. **Experiment:** change `visibility_timeout` to 60 s and observe the delay before retries; change the PartitionKey strategy in `table_demo.py` and think about how it would affect hot partitions.

**Verification checklist**

- [ ] The script printed processed orders and one poison message
- [ ] `orders-poison` contains the bad message
- [ ] Table queries return the expected entities
- [ ] You can describe at-least-once delivery and why handlers must be idempotent

**Check questions**

1. What happens if the consumer crashes after receiving a message but before deleting it?
2. Which query type is cheapest in Table Storage?
3. When would you pick Service Bus over Queue Storage?

<details><summary>Answers</summary>

1. The visibility timeout expires, the message reappears and is delivered again (dequeue count increments).
2. A point query with both PartitionKey and RowKey.
3. When you need ordering/sessions, topics/subscriptions, built-in dead-lettering, duplicate detection or transactions, or messages larger than 64 KiB.
</details>

---

### Lab 9: Security says "no public access" (private endpoint + private DNS)

**Scenario:** policy now forbids internet access to the storage account. Only workloads inside the VNet may read it, using a **managed identity** (no keys, no SAS). You will build and *prove* it.

> **Cost warning:** the VM and the private endpoint bill by the hour. Do this lab in one sitting and run the cleanup block at the end. Check prices in the calculator first.

![Private endpoint architecture](images/06-private-endpoint-architecture.png)

**Steps**

1. Network and VM (no public IP; you will run commands with `run-command`):

```bash
az network vnet create -g $RG -n vnet-lab --address-prefixes 10.0.0.0/16 --subnet-name snet-workload --subnet-prefixes 10.0.1.0/24
az network vnet subnet create -g $RG --vnet-name vnet-lab -n snet-pe --address-prefixes 10.0.2.0/24
az vm create -g $RG -n vm-lab --image Ubuntu2204 --size Standard_B1s --admin-username azureuser --generate-ssh-keys \
  --vnet-name vnet-lab --subnet snet-workload --public-ip-address "" --assign-identity
VM_PRINCIPAL=$(az vm show -g $RG -n vm-lab --query identity.principalId -o tsv)
az role assignment create --assignee-object-id $VM_PRINCIPAL --assignee-principal-type ServicePrincipal \
  --role "Storage Blob Data Reader" --scope $SA_ID
```

2. Private endpoint for the **blob** sub-resource, plus private DNS:

```bash
az network private-endpoint create -g $RG -n pe-$SA-blob --vnet-name vnet-lab --subnet snet-pe \
  --private-connection-resource-id $SA_ID --group-id blob --connection-name conn-blob
az network private-dns zone create -g $RG -n privatelink.blob.core.windows.net
az network private-dns link vnet create -g $RG -z privatelink.blob.core.windows.net -n link-vnet-lab \
  --virtual-network vnet-lab --registration-enabled false
az network private-endpoint dns-zone-group create -g $RG --endpoint-name pe-$SA-blob -n default \
  --private-dns-zone privatelink.blob.core.windows.net --zone-name blob
```

3. Close the public door:

```bash
az storage account update -g $RG -n $SA --public-network-access Disabled
```

4. **Test from outside** (your laptop) and **inside** (the VM):

```bash
# Outside: DNS resolves a public IP and the request is refused
nslookup $SA.blob.core.windows.net
az storage blob list --account-name $SA -c photos --auth-mode login -o table     # expect 403 AuthorizationFailure

# Inside: private IP + managed identity token
cat > /tmp/inside.sh <<EOF
getent hosts $SA.blob.core.windows.net
TOKEN=\$(curl -s -H Metadata:true "http://169.254.169.254/metadata/identity/oauth2/token?api-version=2018-02-01&resource=https://storage.azure.com/" | python3 -c "import sys,json;print(json.load(sys.stdin)['access_token'])")
curl -s -o /dev/null -w "blob read via private endpoint: HTTP %{http_code}\n" -H "Authorization: Bearer \$TOKEN" -H "x-ms-version: 2023-11-03" "https://$SA.blob.core.windows.net/photos/file2.txt"
EOF
az vm run-command invoke -g $RG -n vm-lab --command-id RunShellScript --scripts @/tmp/inside.sh --query "value[0].message" -o tsv
```

5. **Break it on purpose:** unlink the private DNS zone from the VNet (`az network private-dns link vnet delete ...`), rerun the inside test, and see the name resolve to the *public* IP and fail. Re-create the link. This is the number-one private-endpoint failure in real life.

6. Cleanup of the billable pieces (keeps the account):

```bash
az vm delete -g $RG -n vm-lab --yes
az network private-endpoint delete -g $RG -n pe-$SA-blob
az storage account update -g $RG -n $SA --public-network-access Enabled     # so you can continue other labs
```

**Verification checklist**

- [ ] Outside: public IP in DNS and `403 AuthorizationFailure`
- [ ] Inside: DNS returns `10.0.2.x` and the blob read returns `200`
- [ ] You reproduced the DNS-link failure and fixed it
- [ ] The VM and private endpoint are deleted

**Check questions**

1. Why do you need a separate private endpoint for `file` if you already have one for `blob`?
2. What must on-premises DNS do for private endpoints to work over VPN?
3. Service endpoint vs private endpoint: which gives the storage account a private IP in your VNet?

<details><summary>Answers</summary>

1. Each endpoint maps to one sub-resource (blob, file, queue, table, dfs, web), each with its own DNS zone.
2. Forward the `privatelink` (and public) zone queries to Azure DNS (or a resolver linked to the private zones).
3. The private endpoint. A service endpoint keeps using the service's public IP over an optimised route.
</details>

---

### Lab 10: "Who deleted that?" (monitoring and alerting)

**Scenario:** after the intern incident, ops wants audit trails and alerts.

**Steps**

1. Send blob logs and metrics to Log Analytics:

```bash
az monitor log-analytics workspace create -g $RG -n law-storage-lab -l $LOCATION
LAW_ID=$(az monitor log-analytics workspace show -g $RG -n law-storage-lab --query id -o tsv)
az monitor diagnostic-settings create --name diag-blob --resource "$SA_ID/blobServices/default" --workspace $LAW_ID \
  --logs '[{"category":"StorageRead","enabled":true},{"category":"StorageWrite","enabled":true},{"category":"StorageDelete","enabled":true}]' \
  --metrics '[{"category":"Transaction","enabled":true}]'
```

2. Generate activity: upload, read, delete and a few failing requests (anonymous `curl`).
3. Wait 5-10 minutes, then in the portal open the workspace > *Logs* and run the KQL queries from [section 13](#13-monitoring-and-alerting): deleted blobs, 403s, account-key usage.
4. Create alerts:

```bash
az monitor action-group create -g $RG -n ag-storage-ops --short-name stgops --action email ops you@example.com
AG_ID=$(az monitor action-group show -g $RG -n ag-storage-ops --query id -o tsv)

az monitor metrics alert create -g $RG -n alert-availability --scopes $SA_ID \
  --condition "avg Availability < 99" --window-size 5m --evaluation-frequency 1m --action $AG_ID \
  --description "Storage availability dropped"

az monitor activity-log alert create -g $RG -n alert-key-regeneration --scope $SA_ID \
  --condition category=Administrative and operationName=Microsoft.Storage/storageAccounts/regenerateKey/action \
  --action-group $AG_ID
```

5. Trigger the activity-log alert: `az storage account keys renew -g $RG -n $SA --key key1`, and see it fire (email and *Monitor > Alerts*).
6. Look at Metrics: *Transactions* split by `ResponseType` and *Used capacity*.

**Verification checklist**

- [ ] `StorageBlobLogs` has rows and you found the delete you made
- [ ] The key-regeneration alert fired
- [ ] You know which table and fields identify caller IP and authentication type

**Check questions**

1. Metric vs log: which tells you who deleted a blob?
2. Which log would show a key being regenerated?
3. What is the main cost of enabling diagnostic logs?

<details><summary>Answers</summary>

1. Logs (`StorageBlobLogs` has caller IP, identity/auth type, URI). Metrics are aggregated counts.
2. The Activity log (control plane), not the storage resource logs.
3. Log Analytics ingestion and retention (per GB), which grows with request volume.
</details>

---

### Lab 11: Survive a region outage (geo-redundancy and object replication)

**Scenario:** the business wants product images to survive losing Australia East.

**Part A: geo-redundancy with read access**

```bash
az storage account show -g $RG -n $SA --query "{sku:sku.name, secondary:secondaryEndpoints.blob}" -o json   # no secondary yet
az storage account update -g $RG -n $SA --sku Standard_RAGRS
az storage account show -g $RG -n $SA --expand geoReplicationStats \
  --query "{sku:sku.name, secondary:secondaryEndpoints.blob, geoStatus:geoReplicationStats.status, lastSync:geoReplicationStats.lastSyncTime, canFailover:geoReplicationStats.canFailover}" -o json
```

Initial sync can take a while; `lastSync` may be empty at first. Re-run later.

> **Do not run a failover in a lab you care about.** `az storage account failover` is a deliberate DR action that can lose recently written data and leaves the account as LRS in the new primary. Read the Microsoft failover documentation and practice only on a throwaway account.

**Part B: object replication to another account/region**

1. Create a destination account in the paired region and enable versioning (destination) and versioning + change feed (source):

```bash
export SA2=stdr$RANDOM$RANDOM
az storage account create -n $SA2 -g $RG -l australiasoutheast --kind StorageV2 --sku Standard_LRS --allow-blob-public-access false --min-tls-version TLS1_2
az storage account blob-service-properties update -g $RG -n $SA2 --enable-versioning true
az storage account blob-service-properties update -g $RG -n $SA --enable-versioning true --enable-change-feed true
az role assignment create --assignee-object-id $ME --assignee-principal-type User --role "Storage Blob Data Contributor" --scope $(az storage account show -n $SA2 -g $RG --query id -o tsv)
az storage container create --account-name $SA2 -n photos-replica --auth-mode login
```

2. Portal > source account > *Data management > Object replication > Create replication rules*: destination = `$SA2`, source container `photos`, destination `photos-replica`, copy **new objects only**.
3. Upload a new blob to `photos`; after a few minutes list `photos-replica`:

```bash
az storage blob upload --account-name $SA -c photos -n replicate-me.txt -f ~/storage-lab/data/file1.txt --auth-mode login --overwrite
az storage blob list --account-name $SA2 -c photos-replica --auth-mode login -o table
```

**Verification checklist**

- [ ] SKU shows `Standard_RAGRS` and a secondary blob endpoint exists
- [ ] `geoReplicationStats` shows a status (and eventually a last sync time)
- [ ] The new blob appears in the replica container
- [ ] You can explain GRS vs object replication (whole-account vs container rules, readable destination, different accounts/subscriptions)

**Check questions**

1. Why can a GRS failover lose data?
2. What prerequisites does object replication have?
3. Which protects you from accidental deletion: GRS or versioning? Why?

<details><summary>Answers</summary>

1. Geo replication is asynchronous; writes after the last sync time are not on the secondary.
2. Blob versioning on both accounts and change feed on the source.
3. Versioning (with soft delete). GRS faithfully replicates deletes.
</details>

---

### Lab 12: Capstone: Contoso Retail storage platform

**Scenario:** build the platform from code and prove each requirement. This is your GitHub portfolio piece.

**Requirements**

| ID | Requirement |
|---|---|
| R1 | One GPv2 account for product images/logs in Australia East, **ZRS**, Hot default, named by convention (`stcontosoprodaue###`) |
| R2 | No anonymous access, **no shared key**, TLS 1.2+, HTTPS only |
| R3 | Containers `images` and `logs`; `logs` has lifecycle: Cool 30 > Cold 90 > Archive 180 > delete 365 |
| R4 | Soft delete 14 days (blobs + containers), versioning on, old versions deleted after 90 days |
| R5 | Private endpoint for blob + private DNS; public network access disabled |
| R6 | Diagnostic logs to Log Analytics; alerts on key regeneration and blob delete spikes |
| R7 | Delete lock on the account |
| R8 | Tags (owner, env, cost-centre), a budget alert, and an AUD estimate from the pricing calculator saved as a link/screenshot |
| R9 | Everything deployed from **Bicep or Terraform** (starting from [`labs/main.bicep`](labs/main.bicep) / [`labs/main.tf`](labs/main.tf)) |

**Deliver**

1. Extend the IaC to cover R3-R8 (add lifecycle policy, private endpoint + DNS zone group, diagnostic setting, lock).
2. Run `what-if` / `terraform plan`, then deploy.
3. **Prove** each requirement with a command or screenshot:

| Test | How | Expected |
|---|---|---|
| Anonymous blocked | `curl` a blob URL | not 200 |
| Key blocked | `az storage blob list --account-key ...` | 403 `KeyBasedAuthenticationNotPermitted` |
| Entra works | `--auth-mode login` from inside the VNet (VM + managed identity) | 200 |
| Public blocked | request from your laptop | 403 `AuthorizationFailure` |
| Recovery | delete + restore a blob/version | restored |
| Alert | rotate a key | alert fires |
| Policy | `az storage account management-policy show` | 4 actions on `logs` |

4. Write a README for your repo (template below), blur IDs, commit.

**Repo README template**

```markdown
# Contoso Retail: Secure Azure Storage Platform
## Architecture            (diagram + 3-sentence summary)
## Requirements and decisions   (table: requirement > decision > trade-off)
## What I built            (resource inventory)
## How to deploy           (commands, parameters, no secrets)
## Evidence                (screenshots: tests above)
## Cost                    (AUD calculator link/screenshot, budget, cleanup)
## Troubleshooting and lessons learned
```

**Cleanup (always)**

```bash
az lock list -g $RG -o table                                  # delete any locks you created first
az group delete -n $RG --yes --no-wait
rm -rf ~/storage-lab
az group exists -n $RG                                         # eventually returns false
```

(Also available as [`labs/cleanup.sh`](labs/cleanup.sh).) Deleting a storage account that is protected by a lock, or that holds a **locked** immutability policy, will fail by design. A deleted storage account can sometimes be recovered for a limited time; check the docs if you delete one by mistake.

---
## 17. Scenario quiz: choose the right design

Answer first, then open the solution. There is rarely one right answer; defend your **trade-offs**.

**S1.** A startup stores user-uploaded profile photos (10 KB-5 MB), served via a website. Region: Australia East. Budget-conscious, but a datacenter outage must not take the site down.
<details><summary>Suggested design</summary>
GPv2, **ZRS**, Hot, private container + short-lived user delegation SAS (or CDN), soft delete + versioning, lifecycle to Cool after long inactivity. ZRS covers a zone/datacenter outage at lower cost than geo options.
</details>

**S2.** Compliance requires keeping audit logs for 7 years, rarely read, and tamper-proof.
<details><summary>Suggested design</summary>
Blob with **immutability (time-based retention, locked after approval)**, lifecycle to Cool/Cold then **Archive**, GRS/GZRS if the logs must survive regional loss, RBAC so only the logging identity can write. Trade-off: Archive access is slow; locked policies are irreversible.
</details>

**S3.** A Linux application needs a POSIX shared file system mounted on several VMs with sub-millisecond latency.
<details><summary>Suggested design</summary>
**Premium file shares with NFS** (SSD), private endpoint, ZRS if zones are required. Standard shares do not support NFS. Alternatives for extreme performance: Azure NetApp Files or Managed Disks with shared disk features. Trade-off: higher $/GB and provisioned billing.
</details>

**S4.** A nightly job processes 5 million small JSON files with Spark and needs folder-level security.
<details><summary>Suggested design</summary>
**Data Lake Storage Gen2** (HNS enabled) with POSIX ACLs per zone folder (bronze/silver/gold), Premium block blob only if latency/transaction rate demands it, managed identity from Databricks/Fabric. Trade-off: some blob features differ with HNS.
</details>

**S5.** An orders API occasionally gets 100x traffic spikes. The backend can only process 50 orders/second.
<details><summary>Suggested design</summary>
**Queue Storage** (or Service Bus if you need ordering/dead-letter) to buffer; autoscaled consumers; idempotent handlers; poison queue after N retries. Trade-off: eventual processing, not synchronous.
</details>

**S6.** A partner uploads a 200 MB file once a month from their own system; they have no Azure identity.
<details><summary>Suggested design</summary>
**User delegation SAS** with write permission, 1-hour expiry, restricted to one blob name, HTTPS only, IP-restricted if possible; event on `BlobCreated` to start processing. Never share the account key.
</details>

**S7.** Security demands that no traffic to storage touches the public internet, including from on-premises through VPN.
<details><summary>Suggested design</summary>
**Private endpoint(s)** per service, private DNS zones linked to the VNets, **DNS forwarding** from on-prem to Azure, public network access disabled, shared key disabled. Trade-off: cost and DNS complexity.
</details>

**S8.** The monthly storage bill doubled; no new customers.
<details><summary>Suggested investigation</summary>
Cost analysis by resource/meter: capacity growth (versions/snapshots piling up?), transactions (chatty app, `list` scans), egress, geo replication transfer, new features (SFTP, Defender, log ingestion), a provisioned file share left running. Fix: lifecycle for versions/snapshots, cache/batch, remove unused features, right-size redundancy.
</details>

**S9.** An engineer accidentally deleted a production container.
<details><summary>Suggested response</summary>
If container soft delete is on: restore the container (portal or CLI). If not: check Azure Backup, replicated copies (object replication), or PITR (only if configured). Prevent: soft delete, versioning, resource lock, tighter RBAC, immutability for critical data.
</details>

**S10.** An app uses an account key in its connection string, stored in source control.
<details><summary>Suggested response</summary>
Rotate the key now, remove it from history, move to **managed identity + RBAC**, disable shared key access, add secret scanning, review logs for unauthorised use (`AuthenticationType == "AccountKey"`).
</details>

**S11.** You need a cheap key lookup store for 50 million device records read by `deviceId`.
<details><summary>Suggested design</summary>
**Table Storage** with PartitionKey = device group, RowKey = deviceId (point queries). If you need secondary indexes, global distribution or SLAs on latency: **Cosmos DB** (Table API or NoSQL API).
</details>

**S12.** Backups of an on-premises SQL Server must go to the cloud and be retained for 1 year cheaply.
<details><summary>Suggested design</summary>
`BACKUP TO URL` to a **block blob** container (managed identity or SAS), lifecycle: Cool at 30 days, Archive after 90, delete at 365; GRS if the backups are the last line of defence; immutability for ransomware resilience.
</details>

**S13.** A department wants to keep using drive letters and Windows ACLs for 2 TB of files, some used only locally in the office.
<details><summary>Suggested design</summary>
**Azure Files + Azure File Sync** with cloud tiering on a local Windows Server cache; identity-based SMB authentication; snapshots + Azure Backup.
</details>

**S14.** A data science team wants to read the same dataset from a secondary region during a primary outage, read-only.
<details><summary>Suggested design</summary>
**RA-GRS / RA-GZRS** (read from the secondary endpoint) with application retry logic that falls back to the secondary, or object replication to an account in another region. Trade-off: secondary data may be slightly stale.
</details>

---

## 18. Troubleshooting cheat sheet

| Symptom / error | Likely cause | Fix |
|---|---|---|
| `403 AuthorizationPermissionMismatch` | Missing **data-plane** role (Owner is not enough) or RBAC not propagated | Assign `Storage Blob Data *` role; wait 1-5 min |
| `403 AuthorizationFailure` / "This request is not authorized to perform this operation" | Storage firewall / private-endpoint-only | Allow your IP/VNet or test from inside the VNet |
| `403 KeyBasedAuthenticationNotPermitted` | Shared key disabled | Use `--auth-mode login` / managed identity |
| `403 AuthenticationFailed` (SAS) | Expired, wrong permissions, clock skew, edited URL | Regenerate SAS; check `se`, `sp`, `sig` |
| `409 PublicAccessNotPermitted` | Anonymous access disabled at account level | Intended. Use SAS/RBAC |
| `404 ContainerNotFound` / `BlobNotFound` | Wrong name/case, deleted, or anonymous request hiding private data | Check names (case-sensitive), soft-deleted items |
| `409 BlobArchived` / "operation not permitted on an archived blob" | Blob is in Archive | Rehydrate to an online tier |
| `409 ... lease` / `412 ConditionNotMet` | Leased blob / ETag precondition | Break lease, refetch ETag |
| Name resolves to a public IP from the VNet | Private DNS zone missing, not linked, or custom DNS not forwarding | Link zone to the VNet; fix DNS forwarders |
| Cannot mount Azure Files (error 53 / hang) | TCP 445 blocked | Use VM in Azure, VPN/private endpoint, SMB over QUIC |
| `ServerBusy` / `503` / `429` | Throttling (scalability targets hit) | Retry with exponential backoff, spread load, split accounts/partitions |
| Costs jump | Versions/snapshots pile up, chatty operations, egress, Archive reads | Cost analysis by meter; lifecycle; cache; batch |
| Lifecycle rule "did nothing" | Not yet run (up to ~24 h), prefix wrong (`container/prefix`), thresholds invalid | Check policy JSON and wait |
| Cannot delete account/RG | Delete lock or locked immutability policy | Remove lock; wait for retention (locked WORM cannot be removed) |
| Portal can't list blobs | Your IP blocked by firewall, or Entra authorisation without data role | Add IP/role; use VM/Bastion for private-only accounts |

---

## 19. Command and limits cheat sheet

### 19.1 Azure CLI quick reference

| Task | Command |
|---|---|
| Create account | `az storage account create -n $SA -g $RG -l $LOCATION --sku Standard_LRS --kind StorageV2` |
| Show config | `az storage account show -n $SA -g $RG` |
| Change redundancy | `az storage account update -n $SA -g $RG --sku Standard_GRS` |
| Disable shared key | `az storage account update -n $SA -g $RG --allow-shared-key-access false` |
| Disable anonymous | `az storage account update -n $SA -g $RG --allow-blob-public-access false` |
| Disable public network | `az storage account update -n $SA -g $RG --public-network-access Disabled` |
| Container create/list | `az storage container create/list --account-name $SA --auth-mode login` |
| Upload folder | `az storage blob upload-batch -d <container> -s <dir> --account-name $SA --auth-mode login` |
| Set tier | `az storage blob set-tier --tier Cool ...` |
| User delegation SAS | `az storage blob generate-sas ... --as-user --auth-mode login --full-uri` |
| Lifecycle policy | `az storage account management-policy create -g $RG --account-name $SA --policy @policy.json` |
| Soft delete / versioning | `az storage account blob-service-properties update ...` |
| Queue / table (data) | `az storage queue create`, `az storage table create` (or the SDKs) |
| Share create | `az storage share-rm create -g $RG --storage-account $SA --name <share> --quota <GiB>` |
| Private endpoint | `az network private-endpoint create ... --group-id blob` |
| Delete everything | `az group delete -n $RG --yes --no-wait` |

### 19.2 Key limits and facts to remember

| Item | Value |
|---|---|
| Account name | 3-24 chars, lowercase letters and digits, globally unique |
| Container name | 3-63 chars, lowercase letters, digits, hyphens |
| Storage accounts per region per subscription | 250 (default; check current docs) |
| Default max account capacity | 5 PiB (check current docs) |
| Block blob max size | ~190.7 TiB |
| Page blob max size | 8 TiB |
| Queue message size | 64 KiB; default TTL 7 days |
| Table entity | up to 1 MiB; PartitionKey + RowKey + Timestamp + up to 252 custom properties |
| Early-deletion periods | Cool 30 d, Cold 90 d, Archive 180 d |
| User delegation SAS max lifetime | 7 days |
| Durability | LRS 11 nines, ZRS 12 nines, GRS/GZRS 16 nines |

Always verify limits and feature support against Microsoft Learn ("Azure Storage scalability and performance targets" and "Blob Storage feature support") before you size or design a production system.

---

## 20. Glossary, AWS mapping and further reading

### 20.1 Glossary (abbreviations)

| Term | Meaning |
|---|---|
| ACL | Access Control List (per-folder/file permissions in Data Lake Gen2) |
| ADLS | Azure Data Lake Storage |
| AzCopy | Command-line tool for bulk data transfer |
| CMK | Customer-Managed Key |
| HNS | Hierarchical Namespace (turns blob storage into a file system) |
| GPv2 | General-Purpose version 2 storage account |
| IaC | Infrastructure as Code |
| KQL | Kusto Query Language (Log Analytics) |
| LRS / ZRS / GRS / GZRS | Locally / Zone / Geo / Geo-Zone Redundant Storage (RA- = Read-Access) |
| NFS / SMB | Network File System / Server Message Block (file protocols) |
| PITR | Point-In-Time Restore |
| RBAC | Role-Based Access Control |
| RPO / RTO | Recovery Point / Recovery Time Objective |
| SAS | Shared Access Signature |
| SSE | Storage Service Encryption |
| TLS | Transport Layer Security |
| TTL | Time To Live |
| VNet | Virtual Network |
| WORM | Write Once, Read Many (immutable storage) |

### 20.2 Azure vs AWS vs SQL Server cheat table

| Need | Azure | AWS | SQL Server |
|---|---|---|---|
| Object storage | Blob Storage | S3 | Backup to URL target |
| Data lake | ADLS Gen2 | S3 + Lake Formation | n/a (file staging) |
| File shares | Azure Files | EFS / FSx | UNC share |
| Queue | Queue Storage / Service Bus | SQS / SNS | Service Broker |
| Key-value NoSQL | Table Storage / Cosmos DB | DynamoDB | Key-structured table |
| Block disk | Managed Disks | EBS | Data/log volumes |
| Archive | Archive tier | Glacier | Tape/offline backup |
| Lifecycle | Lifecycle management | S3 Lifecycle | Archive jobs / partition switch |
| Temporary access | SAS | Pre-signed URL | n/a |
| Identity access | Entra ID + RBAC | IAM | Windows auth + roles |
| Private access | Private endpoint | VPC interface endpoint | Private IP |
| WORM | Immutable storage | S3 Object Lock | n/a |
| Versioning/undelete | Versioning + soft delete | S3 Versioning | Recovery model + backups |
| Replication | GRS / object replication | CRR | Async AG / log shipping |
| Logging | Diagnostic logs | S3 access logs / CloudTrail | SQL Audit |

### 20.3 Further reading (official)

- Storage documentation hub: <https://learn.microsoft.com/azure/storage/>
- Storage account overview: <https://learn.microsoft.com/en-us/azure/storage/common/storage-account-overview>
- Redundancy: <https://learn.microsoft.com/en-us/azure/storage/common/storage-redundancy>
- Azure Files billing models: <https://learn.microsoft.com/en-us/azure/storage/files/understanding-billing>
- Static website hosting: <https://learn.microsoft.com/azure/storage/blobs/storage-blob-static-website>
- Pricing: <https://azure.microsoft.com/en-au/pricing/details/storage/> and the [calculator](https://azure.microsoft.com/en-au/pricing/calculator/)
- Certification where this appears heavily: **AZ-104 (Azure Administrator)**; design topics also appear in AZ-305.

### 20.4 Where to go next

1. Redo Lab 12 in the *other* IaC tool (Bicep vs Terraform).
2. Add an Event Grid subscription: `BlobCreated` > Azure Function (resize image or load Parquet into a database).
3. Build a bronze/silver/gold lake on ADLS Gen2 and connect Databricks or Microsoft Fabric with a managed identity.
4. Add Azure Policy initiatives that deny insecure storage accounts across a subscription.

---

*Key facts were cross-checked against Microsoft Learn and Microsoft pricing pages in December 2026. Azure changes quickly: confirm limits, prices, retirement notices and feature availability on the official pages before production use. Run the labs in a sandbox subscription; CLI flags can differ slightly between Azure CLI versions (use `az <command> -h` if a flag is rejected).*
