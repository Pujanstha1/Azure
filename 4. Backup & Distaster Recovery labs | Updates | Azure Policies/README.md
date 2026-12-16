# Azure Backup, Disaster Recovery, Update Management and Policy Lab

A hands-on lab that protects a Windows Server VM in **Australia East** with **Azure Backup**, replicates it to **Australia Southeast** with **Azure Site Recovery (ASR)**, keeps it patched with **Azure Update Manager**, and governs where resources can be deployed with **Azure Policy**.

> **Environment:** Azure Free Trial subscription, Azure Portal (primary tool). All screenshots are from my own lab run; subscription IDs, public IPs and account details are redacted.

---

## What this lab demonstrates

| Skill | Evidence in this lab |
|---|---|
| Backup design | Recovery Services vault, Standard vs Enhanced policy choice, 30-day retention policy |
| Backup operations | On-demand and scheduled VM backups, restore points, monitoring backup jobs |
| Recovery | Full VM restore to a new VM and verification of recovered data |
| Disaster recovery | ASR replication Australia East → Australia Southeast, replication health and RPO |
| Patch management | Azure Update Manager maintenance configuration (daily schedule, critical + security updates) |
| Governance | Azure Policy "Allowed locations" assignment at subscription scope |

## Lab status

| Part | Status |
|---|---|
| 1. VM, vault, backup policy, backup, restore | Completed |
| 2. ASR replication configured and healthy | Completed (RPO 1 min, health *Healthy*) |
| 3. ASR test failover, failover, re-protect, failback | Completed |
| 4. Update Manager maintenance configuration | Configured |
| 5. Azure Policy "Allowed locations" | Assigned; deployment-block test documented as steps |

---

## Table of contents

1. [Concepts](#1-concepts)
2. [Lab environment and architecture](#2-lab-environment-and-architecture)
3. [Create the virtual machine](#3-create-the-virtual-machine)
4. [Create the Recovery Services vault](#4-create-the-recovery-services-vault)
5. [Enable Azure Backup](#5-enable-azure-backup)
6. [Create test data and run the first backup](#6-create-test-data-and-run-the-first-backup)
7. [Configure Azure Site Recovery](#7-configure-azure-site-recovery-disaster-recovery)
8. [Verify recovery points and restore the VM](#8-verify-recovery-points-and-restore-the-vm)
9. [Verify ASR replication and run a test failover](#9-verify-asr-replication-and-run-a-test-failover)
10. [Azure Update Manager](#10-azure-update-manager)
11. [Azure Policy: Allowed locations](#11-azure-policy-allowed-locations)
12. [Verification checklist](#12-verification-checklist)
13. [Cost notes and cleanup](#13-cost-notes-and-cleanup)

---

## 1. Concepts

### Backup

**Backup** is the process of creating recoverable copies of data and systems at different points in time. It protects against accidental deletion, data corruption, ransomware, failed software upgrades, operating system failures and other forms of data loss.

*Analogy: backup is a photo album of your VM taken at intervals. You can go back to any photo.*

### Disaster recovery (DR)

**Disaster recovery** is the process of restoring IT infrastructure and business services after a major disruption, such as a complete data centre failure, an Azure regional outage, a natural disaster or a major infrastructure failure.

*Analogy: DR is a second office in another city that you can move into if the first one burns down.*

### High availability and business continuity

| Term | Meaning | Typical Azure feature |
|---|---|---|
| **High availability (HA)** | Designing a workload to stay up through *component* failures (a host, a rack, a zone) | Availability sets, availability zones, load balancers |
| **Backup** | Point-in-time copies to recover from data loss or corruption | Azure Backup |
| **Disaster recovery** | Restoring service in another location after a *site or region* failure | Azure Site Recovery |
| **Business continuity (BC)** | The overall plan (technology, people, process) to keep the business running through any disruption. HA, backup and DR are all parts of it | Combination of the above plus runbooks and testing |

### RPO and RTO

* **RPO (Recovery Point Objective):** the maximum amount of data you can afford to lose, measured in time. An RPO of 1 hour means you can lose up to the last hour of changes.
* **RTO (Recovery Time Objective):** the maximum time the service can be down before it must be restored.

```mermaid
flowchart LR
    A["Last good<br/>recovery point"] -- "RPO<br/>(data you may lose)" --> B["Disaster<br/>occurs"]
    B -- "RTO<br/>(downtime)" --> C["Service<br/>restored"]
```

| Mechanism | Typical RPO | Typical RTO |
|---|---|---|
| Azure Backup (daily policy) | Up to 24 hours | Minutes to hours (restore time depends on VM size) |
| Azure Site Recovery | Seconds to minutes (this lab shows **1 min**) | Minutes (failover time) |

### Backup types

| Backup type | Description |
|---|---|
| Full backup | Copies all selected data |
| Incremental backup | Copies changes since the previous backup |
| Differential backup | Copies changes since the last full backup |
| Snapshot | Captures the state of a disk at a particular time |
| Application-consistent backup | Captures data in a state coordinated with supported applications (on Windows, via VSS) |
| Crash-consistent backup | Captures disk data without coordinating application transactions, like pulling the power cord |
| File-system-consistent backup | Captures files in a consistent file-system state |

Azure VM backup takes a full copy on the first run and incremental changes afterwards. The restore points in this lab are **application consistent** (see [screenshot 20](#8-verify-recovery-points-and-restore-the-vm)).

### Backup vs Site Recovery: which do I need?

| | Azure Backup | Azure Site Recovery |
|---|---|---|
| Protects against | Deletion, corruption, ransomware, bad patches | Region or datacentre outage |
| Recovery point | Daily (or several per day with Enhanced) | Continuous, asynchronous replication |
| Where data lives | Recovery Services vault in the **same region** (LRS) or paired region (GRS) | Replica disks in the **target region** |
| Recovery action | Restore a VM, disk or files | Failover to a VM in the target region |
| Vault location | Source region | **Target** region |

Production workloads normally need **both**: backup for "oops" moments and ASR for "region is down" moments.

---

## 2. Lab environment and architecture

| Item | Value |
|---|---|
| Resource group | `rg-ae-lab-001` |
| Source VM | `vm-ae-lab-001` (Windows Server 2025 Datacenter: Azure Edition, size `Standard_B2als_v2`, Australia East) |
| Backup vault | `pujan-recovery-service-vault` (Australia East, locally-redundant) |
| Backup policy | `DailyPolicy-Vault` (Standard, daily 11:00 PM UTC, 30-day retention) |
| Restored VM | `recovery-backup-pujan` |
| DR target region | Australia Southeast |
| ASR vault | `Site-recovery-vault-australiasoutheast` (in `Site-recovery-vault-RG`) |
| ASR replication policy | `24-hour-retention-policy` |
| Update configuration | `update-config-001` |
| Policy | Allowed locations (subscription scope) |

```mermaid
flowchart LR
    subgraph AE["Australia East (primary)"]
        VM["vm-ae-lab-001<br/>Windows Server 2025"]
        DISK["OS managed disk"]
        RSV1["Recovery Services vault<br/>pujan-recovery-service-vault<br/>(Azure Backup)"]
        CACHE["ASR cache<br/>storage account"]
        VM --- DISK
        DISK -- "daily backup<br/>DailyPolicy-Vault" --> RSV1
        DISK -- "changes" --> CACHE
    end
    subgraph ASE["Australia Southeast (DR)"]
        RSV2["Recovery Services vault<br/>Site-recovery-vault-australiasoutheast<br/>(Site Recovery)"]
        REPL["Replica managed disk"]
        RVM["Recovery VM<br/>(created only at failover)"]
        CACHE -- "continuous asynchronous<br/>replication" --> REPL
        RSV2 -. "orchestrates" .-> REPL
        REPL -. "failover" .-> RVM
    end
    POL["Azure Policy: Allowed locations<br/>(subscription scope)"] -.-> AE
    POL -.-> ASE
```

---

## 3. Create the virtual machine

Portal: **Virtual machines → Create → Azure virtual machine**.

| Setting | Value |
|---|---|
| Resource group | `rg-ae-lab-001` (create new) |
| Virtual machine name | `vm-ae-lab-001` |
| Region | Australia East |
| Availability options | No infrastructure redundancy required |
| Security type | Standard |
| Image | Windows Server 2025 Datacenter: Azure Edition (Gen 1) |
| Size | `Standard_B2als_v2` |
| Username | your own admin name (password: use a strong one and **never commit it**) |
| Inbound ports | RDP (3389) for the lab |

Select **Review + create**, confirm the summary and select **Create**.

![VM review and create](images/01-create-vm-review.png)

> The Review page showed `Standard_B2als_v2` at **0.0567 USD/hr** with subscription credits applied.

**Security note:** open RDP (3389) only for the lab. Restrict the NSG rule source to your own public IP, and delete the rule (or use Bastion / JIT access) when you finish. This lab created an `Allow-RDP` NSG rule so the VM could be reached from the Internet.

---

## 4. Create the Recovery Services vault

Portal: search **Recovery Services vaults → + Create**.

| Setting | Value |
|---|---|
| Subscription | Azure subscription 1 |
| Resource group | `rg-ae-lab-001` |
| Vault name | `pujan-recovery-service-vault` |
| Region | Australia East (**must be the same region as the VM**) |

![Create vault: Basics](images/02-create-vault-basics.png)

### Recommended vault settings

The review screen below shows the values I used (the lab defaults). The right-hand column shows what I would change for a production vault.

| Tab / setting | Lab value | Production recommendation |
|---|---|---|
| **Redundancy:** backup storage redundancy | Locally-redundant (LRS), cheapest | **Geo-redundant (GRS)** and enable **Cross Region Restore** if you need to restore in the paired region. This can only be changed *before* the first item is protected |
| **Vault properties:** immutability | Disabled | Enable immutability (start with *unlocked*; **locked is irreversible**, so do not lock it in a lab) |
| **Vault properties:** system-assigned identity | Disabled | Enable if you use customer-managed keys or private endpoints |
| **Vault properties:** CMK encryption | Disabled | Enable only if policy requires customer-managed keys |
| **Networking:** connectivity | Allow public access from all networks | Private endpoint + disable public access |
| **Tags** | none | `Environment`, `Owner`, `CostCentre` so costs are traceable |
| Soft delete (vault *Properties* after creation) | On by default | Keep **on** so deleted backups can be recovered |

Also consider after creation: email alerts for backup failures (Azure Monitor), and a Resource Guard / multi-user authorisation for critical production vaults.

Select **Review + create → Create**.

![Create vault: Review](images/03-create-vault-review.png)

Open the vault overview. It shows the **Backup** and **Site Recovery** entry points used later.

![Vault overview](images/06-vault-overview.png)

---

## 5. Enable Azure Backup

There are two equivalent routes.

### Route A: from the VM (used in this lab)

1. Open the VM `vm-ae-lab-001`.
2. In the left menu select **Backup + disaster recovery → Backup**.
3. Choose **Select existing** vault and pick the vault in the same region.

![Enable backup from the VM](images/04-enable-backup-from-vm.png)

### Route B: from the vault

1. Open `pujan-recovery-service-vault` → **Backup**.
2. **Where is your workload running?** → **Azure** (other options: Azure Stack Hub, Azure Stack HCI, On-premises).
3. **What do you want to back up?** → **Virtual machine** (other options: Azure file share, SQL Server in Azure VM, SQL Server in Azure VM (snapshot), SAP ASE, SAP HANA).
4. Select **Backup**, which opens *Configure backup*.

![Backup goal](images/07-backup-goal.png)

### Choose the policy sub type: Enhanced vs Standard

| | **Standard** | **Enhanced** |
|---|---|---|
| Backup frequency | Once a day | **Multiple backups per day** |
| Instant-recovery snapshot retention (operational tier) | Up to 5 days | Up to 30 days |
| Trusted Launch VMs | Not supported | **Supported** |
| Ultra Disks and Premium SSD v2 | Not supported | **Supported** |

**When to choose Standard:** simple lab or dev/test VMs, a once-a-day RPO is acceptable, the VM uses regular disks and the *Standard* security type, and you want the simplest policy. This lab uses Standard because the VM's security type is Standard.

**When to choose Enhanced:** production or business-critical VMs that need a lower RPO than 24 hours, VMs that use **Trusted Launch** (the Azure default for many new VM images) or Ultra / Premium SSD v2 disks, or where you want a longer window of fast, snapshot-based restores.

> Check the sub type before you enable backup. The vault overview's *What's new* list showed migration from Standard to Enhanced policy as a public preview at the time of this lab; verify the current status in the portal before relying on it.

### Create the backup policy

Select **Create a new policy** and set:

| Setting | Value |
|---|---|
| Policy name | `DailyPolicy-Vault` |
| Frequency | Daily |
| Time | 11:00 pm |
| Timezone | (UTC) Coordinated Universal Time |
| Instant restore: retain snapshots for | 5 days |
| Retention of daily backup point | 30 days |
| Weekly / monthly / yearly retention | Not configured |

![Create backup policy](images/05-create-backup-policy.png)

> **Timezone gotcha:** 11:00 pm UTC is **10:00 am the next day in Melbourne** (AEDT, UTC+11). If you want backups overnight local time, pick the Melbourne / Sydney timezone in the policy.

Review the policy details (backup frequency, instant restore, retention and the **Application or file-system consistent** consistency type). Under **Virtual machines → Add**, select the VM and its disks (`vm-ae-lab-001_OsDisk_1_...`, and choose **Include future disks**), then select **Enable backup**.

![Configure backup summary](images/08-configure-backup-policy.png)

---

## 6. Create test data and run the first backup

1. On the VM blade open **Connect → Native RDP**, check access, then **Download RDP file** and sign in with the VM credentials.

   ![RDP connect blade](images/09-rdp-connect-source-vm.png)

2. Inside the VM, create a text file in the root of `C:\` named `Pujans-Notebook.txt` with the text:
   `This Notebook belongs to Pujan. Lets back it up and retrieve it!`

   ![alt text](images/10-test-file-created.png)

3. In the Azure Portal open the VM → **Backup** → **Backup now** to trigger the initial backup. While it runs, the status shows a warning: *Initial backup pending*. This is expected.

   ![Initial backup pending](images/11-initial-backup-pending.png)

The initial backup took about **56 minutes** (Backup Jobs page, see [section 8](#8-verify-recovery-points-and-restore-the-vm)). Continue with disaster recovery while you wait.

---

## 7. Configure Azure Site Recovery (disaster recovery)

Open the VM → **Backup + disaster recovery → Disaster recovery**.

**Basics tab**

| Setting | Value |
|---|---|
| Disaster recovery between availability zones | No |
| Target region | **Australia Southeast** |

The map shows the source region (Australia East) and the selected target region.

![ASR basics: target region](images/12-asr-basics-target-region.png)

**Advanced settings tab**

| Setting | Value used |
|---|---|
| Target resource group | `rg-ae-lab-001-asr` (new) |
| Target virtual network | `vnet-australiaeast-1-asr` (new) |
| Availability | Single instance |
| Churn for the VM | Normal churn |
| Cache storage account | new Standard_LRS account in the source region |
| Replica managed disk type | Standard HDD |
| Recovery Services vault (target) | `Site-recovery-vault-australiasoutheast` (new) |
| Vault resource group | `Site-recovery-vault-RG` (new) |
| Replication policy | `24-hour-retention-policy` (new) |

![ASR advanced settings](images/13-asr-advanced-settings.png)

Select **Next: Review + Start replication**, check the summary, then **Start replication**.

Behind the scenes ASR installs the Mobility service extension on the VM, sends changed data to the **cache storage account** in the source region, and replicates it asynchronously to **replica disks** in the target region. The recovery VM is only created when you fail over or run a test failover.

---

## 8. Verify recovery points and restore the VM

### 8.1 Verify the recovery points

Open the VM → **Backup**. After the backups complete you should see **Last backup status: Success** and the recovery points listed:

* `15/12/2026 10:48:52 pm`: Application consistent, *Snapshot and Vault-Standard* (initial backup)
* `16/12/2026 12:20:17 am`: Application consistent, *Snapshot* (a second on-demand backup)

![Two recovery points](images/20-two-recovery-points.png)

The same two restore points are visible at the VM's **Restore point** blade (grouped by restore point collection):

![Restore point collection](images/21-restore-point-collection.png)

### 8.2 Restore the VM to a new VM

1. VM → **Backup** → **Restore VM**.
2. Under **Restore point** select the restore point (`15/12/2026, 10:48:52 pm`, *Snapshot and Vault-Standard*) and confirm with **OK**.

   ![Select restore point](images/15-restore-select-restore-point.png)

3. Configure the restore:

   | Setting | Value |
   |---|---|
   | Restore target | Create new |
   | Restore type | Create new virtual machine |
   | Virtual machine name | `recovery-backup-pujan` |
   | Availability zone | NoZone |
   | Subscription / resource group | Azure subscription 1 / `rg-ae-lab-001` |
   | Virtual network / subnet | `vnet-australiaeast-1` / `snet-australiaeast-1` |
   | Staging location | a Standard LRS storage account in the region |

   ![Restore configuration](images/16-restore-configuration.png)

4. Select **Restore**. The notification confirms *Restore triggered successfully*. Track it in **Backup Jobs** (operation *Restore*).

   ![Restore triggered and Backup Jobs](images/17-restore-triggered-backup-jobs.png)

### 8.3 Verify the restored data

1. Open the new VM `recovery-backup-pujan` → **Connect** → **Check access**, which should show *Port 3389 is accessible*.

   ![Restored VM connect blade](images/18-restored-vm-connect.png)

2. RDP into `recovery-backup-pujan`. `Pujans-Notebook.txt` is present in `C:\` with the original content.

   ![File recovered on the restored VM](images/19-restored-vm-file-verified.png)

**Result:** the file created on the source VM was restored intact from the backup.

### 8.4 Monitor backup jobs

Vault → **Monitoring → Backup jobs** lists every operation with status and duration. In this lab: *Configure backup* (1 min), *Backup* (56 min, initial), *Backup* (second on-demand run) and *Restore*.

### 8.5 Other restore options (not shown above)

* **File recovery** (restore individual files): VM → Backup → **File Recovery** → choose a recovery point → **Download executable**, run it on a Windows machine, copy the files from the mounted volumes, then unmount.
* **Restore disks**: *Restore type → Restore disks* creates managed disks you can attach to an existing VM.
* **Replace existing**: overwrites the original VM's disk. Use with care.

---

## 9. Verify ASR replication and run a test failover

### 9.1 Check replication (completed)

1. Search **Recovery Services vaults** and open the **ASR vault** (`Site-recovery-vault-australiasoutheast`).
2. **Protected items → Replicated items** → select `vm-ae-lab-001`.

![Replicated item health](images/22-asr-replicated-item-health.png)

| Property | What to check | Observed |
|---|---|---|
| Replication health | Healthy | ✅ Healthy |
| Status | Protected | ✅ Protected |
| RPO | Data you could lose | **1 min** |
| Agent status | Healthy | ✅ Healthy (version 9.69.8009.1) |
| Configuration issues | None | ✅ No issues |
| Last successful test failover | A recent date | *Performed successfully* (next step) |

The infrastructure view shows the source VM and cache storage account in `australiaeast` and Azure Site Recovery plus the managed disk in `australiasoutheast`.

### 9.2 Test failover (⏳ to do)

A test failover creates a VM from a recovery point in an **isolated test network** in the target region. It does **not** affect production or replication.

1. Replicated item → **Test Failover**.
2. Choose a recovery point (*Latest processed* is fine) and a **test virtual network** (not the production network).
3. Wait for the job to finish and confirm the test VM appears in the target resource group.
4. RDP into it (needs a public IP / NSG rule in the test network) and verify `Pujans-Notebook.txt`.
5. **Cleanup test failover** (important, otherwise the test VM keeps running and costing money).

### 9.3 Full DR cycle

| Step | Action | Purpose |
|---|---|---|
| Failover | Replicated item → Failover | Bring the workload up in Australia Southeast |
| Commit | Commit | Finalise the failover (discards other recovery points) |
| Re-protect | Re-protect | Reverse replication (Southeast → East) |
| Failback | Failover again, then Commit and Re-protect | Return to Australia East |


---

## 10. Azure Update Manager

**Azure Update Manager** assesses and installs OS updates on Azure VMs and Arc-enabled servers.

Ways to use it from the VM (**Operations → Updates**) or from **Azure Update Manager → Machines**:

* **Check for updates**: run an assessment now.
* **One-time update**: install updates immediately.
* **Periodic assessment**: enable it so Azure checks for missing updates automatically.
* **Schedule updates**: a maintenance configuration (below).

### Create a maintenance configuration

Update Manager → **Machines → Schedule updates → Create a maintenance configuration**.

| Setting | Value |
|---|---|
| Resource group | `rg-ae-lab-001` |
| Configuration name | `update-config-001` |
| Region | Australia Southeast |
| Maintenance scope | Guest (Azure VM, Arc-enabled VMs/servers) |
| Reboot setting | Reboot if required |
| Schedule | Starts 16/12/2026 01:45, repeats every 1 day, 3-hour maintenance window |

A schedule is mandatory for guest patching. The portal blocks the form with *Schedule cannot be empty for Guest patching* until you add one.

![Maintenance configuration and schedule](images/23-maintenance-config-schedule.png)

**Dynamic scope:** instead of picking VMs one by one, define a filter (resource groups, resource types, locations, OS type, tags). In this lab: OS type **Windows**, locations filtered to two regions. The preview shows which machines match (*Available* vs *Unavailable*).

![Dynamic scope](images/24-maintenance-dynamic-scope.png)

**Updates tab:** classifications **Critical updates** and **Security updates**. Review and create (*Validation passed*):

![Maintenance configuration review](images/25-maintenance-review.png)

> Production tip: patch a **test or pilot group first**, schedule outside business hours, and make sure a recent backup exists before patching.

---

## 11. Azure Policy: Allowed locations

### What is Azure Policy and why enforce it?

**Azure Policy** evaluates resources against rules (policy definitions) and can **audit**, **deny**, or automatically **remediate** non-compliant resources. Organisations use it to enforce standards consistently: allowed regions, allowed VM sizes, mandatory tags, required encryption, and so on, instead of relying on every engineer to remember the rules.

### Where can Azure Policy be applied?

Azure Policy is not limited to locations or to one level of Azure. A policy can be assigned at different **scopes**, and child scopes inherit it:

| Scope | Applies to |
|---|---|
| Management group | All subscriptions under the group |
| Subscription | All resource groups and resources in the subscription |
| Resource group | Resources in that resource group |
| Individual resource | That resource only |

Specific child scopes can also be excluded from an assignment.

**This example uses one built-in policy, *Allowed locations*, assigned at subscription scope.**

### Scenario

A new junior cloud engineer is asked to deploy a resource. By mistake they select **East US**. The company policy says resources may only be deployed in Australia (data sovereignty and latency). With the **Allowed locations** policy assigned, Azure **rejects** the deployment before anything is created and returns a `RequestDisallowedByPolicy` error that names the policy. No non-compliant resource exists, and no cost or compliance problem is created.

### Assign the policy

1. Portal → **Policy** → **Authoring → Assignments**. Note the existing assignment (`ASC Default`, the Defender for Cloud initiative) and select **Assign policy**.

   ![Policy assignments before](images/26-policy-assignments-before.png)

2. **Basics:**

   | Setting | Value |
   |---|---|
   | Scope | Azure subscription 1 |
   | Policy definition | **Allowed locations** (built-in) |
   | Assignment name | Allowed locations |
   | Policy enforcement | Default (enforcement) |

   ![Assign policy: Basics](images/27-assign-policy-basics.png)

3. **Parameters → Allowed locations:** select **Australia East** (`australiaeast`) and **Australia Southeast** (`australiasoutheast`).

   ![Assign policy: Parameters](images/28-assign-policy-parameters.png)

4. **Review + create → Create.** The assignment now appears in the list as a *Policy*:

   ![Policy assignments after](images/29-policy-assignments-after.png)

Policy assignments can take several minutes (Microsoft documents up to about 30) to start enforcing.

### Test the policy

#### Check 1: Create a resource in a region that is not allowed

1. Portal → **Storage accounts → Create**.
2. Set **Region** to **East US** and fill in the other required fields.
3. Select **Review + create**.

**Result:** validation failed and the storage account was **not created**. The error has this form:

```text
Code: RequestDisallowedByPolicy
Message: Resource '<storage-account-name>' was disallowed by policy.
Policy assignment: Allowed locations
```

![Storage account blocked in East US](images/30-policy-test-eastus-denied.png)

#### Check 2: Create the same resource in an allowed region

1. Go back to the **Basics** tab.
2. Change **Region** to **Australia East**.
3. Select **Review + create → Create**.

**Result:** validation passed and the deployment succeeded.

![Storage account allowed in Australia East](images/31-policy-test-australiaeast-success.png)

#### Summary

| Test | Region | Expected | Actual |
|---|---|---|---|
| Create storage account | East US | Denied | Denied (`RequestDisallowedByPolicy`) |
| Create storage account | Australia East | Allowed | Created |

### Notes

- The *Allowed locations* policy applies to **resources**. Resource-group locations are controlled by a separate built-in policy (*Allowed locations for resource groups*).
- Resources that use the `global` location are not blocked by this policy.
- A deny policy does not remove existing resources. Those in other regions stay, but show as non-compliant under **Compliance**.

---

## 12. Verification checklist

- VM `vm-ae-lab-001` running in Australia East
- Recovery Services vault created in the same region as the VM
- Backup policy `DailyPolicy-Vault` created and VM protected
- Initial backup completed (*Success*), restore points visible
- Test file restored on a new VM (`recovery-backup-pujan`)
- ASR replication to Australia Southeast: *Healthy / Protected*, RPO 1 min
- ASR test failover performed and cleaned up
- Failover, re-protect and failback performed
- Update Manager maintenance configuration validated and created
- *Allowed locations* policy assigned
- Deployment to a disallowed region blocked (test)

---

## 13. Cost notes and cleanup

**Cost drivers in this lab** (check the [Azure pricing calculator](https://azure.microsoft.com/pricing/calculator/) for current AUD prices): the VM compute and disk, Azure Backup protected-instance fee plus snapshot and vault storage, ASR per-protected-instance fee plus replica disks and the cache storage account, and the restored VM and any test-failover VM. Set a **Cost Management budget with alerts** before starting.

**Cleanup order** (avoids "can't delete" errors):

1. **Disable replication** on the ASR replicated item (this removes ASR resources in the target region).
2. Delete any test-failover VM (**Cleanup test failover**) and the restored VM `recovery-backup-pujan` and its disks.
3. Backup vault: VM → Backup → **Stop backup → Delete backup data**. With soft delete on, backups are retained for a period; undelete and delete again, or wait, before the vault can be deleted.
4. Delete the vaults.
5. Delete the resource groups: `rg-ae-lab-001`, `rg-ae-lab-001-asr`, `Site-recovery-vault-RG`, and the auto-created `AzureBackupRG_*` (snapshot resource group).
6. Delete the maintenance configuration `update-config-001` and remove the *Allowed locations* assignment if you no longer want it.
7. Remove the `Allow-RDP` NSG rule (deleting the resource group does this).


We can delete the groups through CLI
```
az resource list -o table

az group delete -n MyResourceGroup   (Delete a resource group)

az group delete -n MyResourceGroup --force-deletion-types Microsoft.Compute/virtualMachines

```

---

## Repository structure

```
azure-backup-dr-lab/
├── README.md
└── images/
    ├── 01-create-vm-review.png
    ├── ...
    └── 29-policy-assignments-after.png
```
