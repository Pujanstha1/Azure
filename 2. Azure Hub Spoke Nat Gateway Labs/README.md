# Azure Hub-and-Spoke Network with NAT Gateway

A hands-on Azure networking lab in **Australia East**: a hub VNet with Azure Bastion and a management VM, a spoke VNet with a private Windows workload VM, VNet peering between them, and an Azure NAT Gateway giving the spoke **outbound-only** internet access.

**What this lab demonstrates**

- Hub-and-spoke topology with VNet peering
- Secure administration with Azure Bastion (no public IPs on any VM, no public RDP)
- Jump-host pattern: PC → Bastion → Hub VM → private RDP → Spoke VM
- Subnet-level outbound SNAT with Azure NAT Gateway (StandardV2)
- NSG rules scoped to /32 addresses
- Network troubleshooting with Windows tools and Azure Network Watcher
- Cost control with a Cost Management budget, and full cleanup

---

## Contents

1. [Architecture](#1-architecture)
2. [Design decisions and resource inventory](#2-design-decisions-and-resource-inventory)
3. [Cost and safeguards](#3-cost-and-safeguards)
4. [Concepts: NAT and Azure NAT Gateway](#4-concepts-nat-and-azure-nat-gateway)
5. [Build steps](#5-build-steps)
6. [Troubleshooting toolkit](#6-troubleshooting-toolkit)
7. [Verified results](#7-verified-results)
8. [Security notes](#8-security-notes)
9. [Cleanup](#9-cleanup)
10. [Key takeaways](#10-key-takeaways)

---

## 1. Architecture

<img src="images/03-architecture-overview.png" alt="Architecture overview" width="1000">

Two traffic flows are deliberately kept separate:

| Flow | Path |
| --- | --- |
| **Management (blue)** | Admin workstation → Bastion public IP (HTTPS 443) → Azure Bastion → Hub VM (RDP 3389, private) → Spoke VM (RDP 3389 via VNet peering) |
| **Outbound (green)** | Spoke VM → NAT Gateway (subnet association) → NAT public IP (SNAT) → Internet |

```mermaid
flowchart LR
  Admin["Admin workstation<br/>(browser)"] -->|HTTPS 443| PIPB["pip-bastion-aue-01"]
  PIPB --> Bas["bas-hub-aue-01<br/>Bastion Basic"]
  Bas -->|RDP 3389| Hub["vm-hub-management-01<br/>10.10.1.4"]
  Hub -->|"RDP 3389 via VNet peering"| Spoke["vm-spoke-workload-01<br/>10.20.1.4"]
  Spoke -->|outbound| NAT["nat-spoke-aue-01"]
  NAT -->|SNAT| PIPN["pip-nat-spoke-aue-01<br/>68.218.144.148"]
  PIPN --> Net(("Internet"))
  linkStyle 0,1,2,3 stroke:#1f6feb,stroke-width:2px
  linkStyle 4,5,6 stroke:#2da44e,stroke-width:2px
```

Final architecture as built:

<img src="images/24-architecture-final.png" alt="Final architecture" width="1000">

**Management path in plain text**

```
Your computer
     | HTTPS (443)
     v
Azure Bastion (public IP)
     |
     v
Hub Management VM  10.10.1.4
     | Private RDP (TCP 3389) over VNet peering
     v
Spoke Workload VM  10.20.1.4
```

Both VMs have no public IP. The Spoke VM is reachable only through the Hub, never directly from the internet.

---

## 2. Design decisions and resource inventory

### Design decisions

| Decision | Choice |
| --- | --- |
| Region | Australia East |
| VM OS | Windows Server 2025 Datacenter: Azure Edition (both VMs) |
| VM size | Standard B2s_v2 (2 vCPU, 8 GiB) |
| VM public IPs | None |
| Remote access | Azure Bastion **Basic** |
| Outbound internet | NAT Gateway **StandardV2** on the spoke subnet |
| VNet connectivity | VNet peering |
| Filtering | NSGs plus Windows Firewall |
| DNS | Azure-provided |
| Method | Azure Portal, with CLI for verification |

### IP plan

| Network | Address space | Subnet | Range | Host |
| --- | --- | --- | --- | --- |
| Hub `vnet-hub-aue-01` | 10.10.0.0/16 | `AzureBastionSubnet` | 10.10.0.0/26 | Bastion |
| | | `snet-management` | 10.10.1.0/24 | `vm-hub-management-01` at 10.10.1.4 |
| Spoke `vnet-spoke-aue-01` | 10.20.0.0/16 | `snet-workload` | 10.20.1.0/24 | `vm-spoke-workload-01` at 10.20.1.4 |

10.30.0.0/16 and 10.40.0.0/16 are reserved for future spokes (planned, not deployed). Address spaces do not overlap, which peering requires. Azure assigns .4 as the first usable host address in each subnet.

### Resource inventory

| Resource | Name | Notes |
| --- | --- | --- |
| Resource group | `rg-hub-spoke-nat-lab` | Australia East |
| Hub VNet | `vnet-hub-aue-01` | 10.10.0.0/16 |
| Spoke VNet | `vnet-spoke-aue-01` | 10.20.0.0/16 |
| Peerings | `peer-hub-to-spoke`, `peer-spoke-to-hub` | Both *Connected* |
| Bastion public IP | `pip-bastion-aue-01` | Standard, Static, IPv4 |
| Bastion host | `bas-hub-aue-01` | Basic tier |
| Hub VM | `vm-hub-management-01` | NIC-level NSG `vm-hub-management-01-nsg` |
| Spoke VM | `vm-spoke-workload-01` | NIC-level NSG `vm-spoke-workload-01-nsg` |
| NAT public IP | `pip-nat-spoke-aue-01` | StandardV2, Regional, Static, IPv4 |
| NAT Gateway | `nat-spoke-aue-01` | StandardV2, associated with `snet-workload` |
| Budget | `budget-for-rg-hub-spoke-nat-lab` | Monthly, alerts at 50/80/100% |

---

## 3. Cost and safeguards

Prices below are from the Azure portal estimate shown on each VM's *Review + create* page (compute only, subscription credits applied).

| Running time | One VM (US$0.115/hr) | Both VMs (US$0.23/hr) |
| --- | --- | --- |
| 1 hour | US$0.115 | US$0.23 |
| 8 hours | US$0.92 | US$1.84 |
| 10 hours | US$1.15 | US$2.30 |
| 30 days continuous (730 h) | US$83.95 | US$167.90 |

These figures exclude disks, Bastion, NAT Gateway and public IPs. **Bastion Basic is billed hourly while deployed, even when nobody is connected.**

**A budget is an alert, not a spending cap.** One VM running continuously already exceeds a US$20 budget, so the lab is built, tested and deleted in one sitting. Auto-shutdown was left **Off** on both VMs; deallocate or delete them when not testing.

### Budget setup (Cost Management)

1. Azure Portal → **Cost Management + Billing** → **Cost Management**.
2. Check the **Scope** at the top matches the target.
3. Under **Monitoring**, select **Budgets** → **+ Add**.
4. Configure:

| Setting | Value used |
| --- | --- |
| Name | `budget-for-rg-hub-spoke-nat-lab` |
| Reset period | Monthly |
| Creation date | 01/12/2026 |
| Expiration date | 30/01/2027 |
| Amount | 20 (shown as **USD 20**, in the billing account's currency) |

5. **Alert conditions** (three rows):

| Type | % of budget | Amount | Purpose |
| --- | --- | --- | --- |
| Actual | 50 | USD 10 | Early warning at halfway |
| Actual | 80 | USD 16 | High-usage warning |
| Actual | 100 | USD 20 | Limit reached |

6. Enter an email under **Alert recipients**. Optionally add an **Action group** for SMS, webhooks or an Automation runbook.
7. Click **Create**.

<img src="images/07-cost-management-budget.png" alt="Budget" width="700">

---

## 4. Concepts: NAT and Azure NAT Gateway

### What is NAT?

**NAT** (Network Address Translation) lets a private device reach public internet services by translating its private source address into a public one. A private address such as `10.20.1.4` is not routable across the public internet.

A home router does the same: a laptop (192.168.1.10), phone (192.168.1.11) and TV (192.168.1.12) all appear to websites as the home's single public IP. **Azure NAT Gateway does this for Azure subnets.**

<img src="images/01-nat-concept-private-subnet.jpg" alt="NAT concept" width="600">

### How NAT Gateway works

Example: the spoke VM (10.20.1.4) connects to `https://www.microsoft.com`.

| Stage | Source | Destination |
| --- | --- | --- |
| 1. VM creates packet | 10.20.1.4 | Microsoft public IP |
| 2. NAT receives packet | 10.20.1.4 | Microsoft public IP |
| 3. NAT translates source | NAT public IP | Microsoft public IP |
| 4. Website receives packet | NAT public IP | Microsoft public IP |
| 5. Response returns | Microsoft public IP | NAT public IP |
| 6. NAT translates destination | Microsoft public IP | 10.20.1.4 |

NAT Gateway keeps connection state so each response returns to the correct private VM.

### What is an SNAT port?

IP addresses alone cannot distinguish simultaneous connections, so NAT Gateway also translates the **source port**:

```
VM connection:        10.20.1.4:51000
        |
        v
NAT translation:      203.x.x.x:62000
        |
        v
Internet destination: Microsoft web server :443
```

This lets many private VMs share one public IP. Each NAT Gateway public IP provides up to **64,512 SNAT ports**, which is why NAT Gateway suits workloads with many outbound connections.

### Why is NAT Gateway associated with a subnet?

NAT Gateway works at the **subnet** level, not per VM. One association gives centralised outbound connectivity to every applicable workload in that subnet, and you can use separate subnets for workloads that need different outbound arrangements.

<img src="images/02-subnet-level-nat-association.png" alt="Subnet-level association" width="600">

### Outbound versus inbound

| Direction | Path | Result |
| --- | --- | --- |
| Outbound | Private VM → NAT Gateway → Internet | Allowed, subject to network rules and a reachable destination |
| Unsolicited inbound | Internet → NAT Gateway → Private VM | **Not provided.** A new connection to the NAT public IP is not forwarded to the VM |
| Return traffic | Internet → NAT Gateway → VM | Allowed for connections the VM started |

<img src="images/20-nat-gateway-concept.jpg" alt="NAT Gateway outbound pattern" width="600">

---

## 5. Build steps

Steps follow the order the lab was actually built.

### Step 1 — Create the resource group

| Setting | Value |
| --- | --- |
| Name | `rg-hub-spoke-nat-lab` |
| Region | Australia East |

### Step 2 — Create the Hub VNet and subnets

Portal → **Virtual networks** → **Create**.

| Setting | Value |
| --- | --- |
| Subscription | Azure subscription 1 |
| Resource group | `rg-hub-spoke-nat-lab` |
| Name | `vnet-hub-aue-01` |
| Region | Australia East |
| Azure Bastion / Firewall / DDoS Protection | Disabled (Bastion is deployed separately later) |
| Address space | 10.10.0.0/16 (65,536 addresses) |

<img src="images/04-hub-vnet-review.png" alt="Hub VNet review" width="600">

Subnets:

| Subnet | Range | Purpose |
| --- | --- | --- |
| `AzureBastionSubnet` | 10.10.0.0/26 | Dedicated subnet for Azure Bastion Basic |
| `snet-management` | 10.10.1.0/24 | Hosts the private Windows management VM |

<img src="images/08-hub-subnets.png" alt="Hub subnets" width="900">

### Step 3 — Create the Spoke VNet and subnet

| Setting | Value |
| --- | --- |
| Resource group | `rg-hub-spoke-nat-lab` |
| VNet name | `vnet-spoke-aue-01` |
| Region | Australia East |
| Address space | 10.20.0.0/16 |
| Subnet name | `snet-workload` |
| Subnet range | 10.20.1.0/24 |

<img src="images/05-spoke-vnet-review.png" alt="Spoke VNet review" width="600">

---

Current layout:

| Network | Address range | Subnets |
| --- | --- | --- |
| Hub `vnet-hub-aue-01` | 10.10.0.0/16 | `AzureBastionSubnet`, `snet-management` |
| Spoke `vnet-spoke-aue-01` | 10.20.0.0/16 | `snet-workload` |

### Step 4 — Peer the VNets

VNet peering connects the two virtual networks over Azure's private network. It does **not** merge them: each VNet keeps its own address space and subnet boundaries.

Two peerings exist, one in each direction: `peer-hub-to-spoke` and `peer-spoke-to-hub`.

Verify with the CLI (Cloud Shell):

```bash
az network vnet list -o table
```

```
Name               ResourceGroup         Location       NumSubnets    Prefixes
-----------------  --------------------  -------------  ------------  -------------
vnet-hub-aue-01    rg-hub-spoke-nat-lab  australiaeast  2             10.10.0.0/16
vnet-spoke-aue-01  rg-hub-spoke-nat-lab  australiaeast  1             10.20.0.0/16
```

```bash
az network vnet peering list \
  --resource-group rg-hub-spoke-nat-lab \
  --vnet-name vnet-hub-aue-01 \
  --query "[].{Name:name,State:peeringState,RemoteVNet:remoteVirtualNetwork.id}" \
  -o table
```

```
Name               State      RemoteVNet
-----------------  ---------  --------------------------------------------------------------------------------------------------
peer-hub-to-spoke  Connected  /subscriptions/<subscription-id>/resourceGroups/rg-hub-spoke-nat-lab/providers/Microsoft.Network/virtualNetworks/vnet-spoke-aue-01
```

Repeat with `--vnet-name vnet-spoke-aue-01`:

```
Name               State      RemoteVNet
-----------------  ---------  --------------------------------------------------------------------------------------------------
peer-spoke-to-hub  Connected  /subscriptions/<subscription-id>/resourceGroups/rg-hub-spoke-nat-lab/providers/Microsoft.Network/virtualNetworks/vnet-hub-aue-01
```

<img src="images/06-vnet-peering-overview.png" alt="Peering overview" width="600">

### Step 5 — Set up the cost budget

Create the monthly budget and 50/80/100% alerts before deploying anything billable. See [Cost and safeguards](#budget-setup-cost-management).

### Step 6 — Deploy Azure Bastion Basic

Bastion lets you connect to the Windows Server VMs through the Azure Portal without public IPs on the VMs.

**6.1 Confirm the Bastion subnet exists**

```bash
az network vnet subnet show \
  --resource-group rg-hub-spoke-nat-lab \
  --vnet-name vnet-hub-aue-01 \
  --name AzureBastionSubnet \
  --query "{Name:name,AddressPrefix:addressPrefix}" \
  -o table
```

Expected: a row for `AzureBastionSubnet` (it can also be checked in the portal under the VNet's **Subnets** blade).

**6.2 Create the Bastion public IP**

Portal → **Public IP addresses** → **Create**.

| Setting | Value |
| --- | --- |
| Resource group | `rg-hub-spoke-nat-lab` |
| Name | `pip-bastion-aue-01` |
| Region | Australia East |
| IP version | IPv4 |
| SKU | Standard |
| Availability zone | Zone-redundant, if available |
| Assignment | Static |

**6.3 Create the Bastion host**

Portal → **Bastions** → **Create**, **Basics** tab:

| Setting | Value |
| --- | --- |
| Subscription | Azure subscription 1 |
| Resource group | `rg-hub-spoke-nat-lab` |
| Bastion name | `bas-hub-aue-01` |
| Region | Australia East |
| Tier | **Basic** |
| Virtual network | `vnet-hub-aue-01` |
| Subnet | `AzureBastionSubnet` |
| Public IP address | `pip-bastion-aue-01` (existing) |

Configuration options:

- Leave the default instance configuration for Basic.
- Enable copy and paste if available.
- Leave custom NSG configuration off.
- Do not enable features that need the Standard tier.
- Do not create another public IP.

Before **Create**, verify: 

- tier is Basic (not Standard), 
- VNet is `vnet-hub-aue-01`, 
- subnet is `AzureBastionSubnet`, 
- public IP is `pip-bastion-aue-01`.

> **Cost:** Bastion Basic is billed hourly while deployed.

### Step 7 — Create the Hub management VM

This is the secure administration machine. You connect to it through Bastion, then use it to reach the Spoke VM over private networking.

Portal → **Virtual machines** → **Create → Azure virtual machine** → **Basics**:

| Setting | Value |
| --- | --- |
| Resource group | `rg-hub-spoke-nat-lab` |
| VM name | `vm-hub-management-01` |
| Region | Australia East |
| Availability options | No infrastructure redundancy required |
| Security type | Trusted launch (Secure Boot on, vTPM on, integrity monitoring off) |
| Image | Windows Server 2025 Datacenter: Azure Edition |
| Size | Standard B2s_v2 (2 vCPU, 8 GiB RAM) |
| Authentication | Password |
| Username | `pujan` |
| Public inbound ports | **None** |
| Existing Windows license | No |

Use a strong, unique administrator password and store it securely. Never put it in the repo or in chat.

B2s_v2 gives 8 GiB RAM, more than the older B2s (4 GiB), which suits Windows Server.

**Networking tab:** VNet `vnet-hub-aue-01`, subnet `snet-management`, **Public IP: None**, accelerated networking On.

<details>
<summary>Full Review + create values</summary>

| Section | Setting | Value |
| --- | --- | --- |
| Basics | Priority | On-demand |
| Disks | OS disk type | Standard_LRS |
| Disks | Managed disks / Delete OS disk with VM | Yes / Yes |
| Disks | Ephemeral OS disk | None |
| Networking | Public IP | None |
| Networking | NIC network security group (review page) | None |
| Networking | Accelerated networking | On |
| Networking | Delete NIC when VM is deleted | Enabled |
| Networking | Load balancing | No |
| Management | Managed identity / Entra login | Off / Off |
| Management | Backup / Site Recovery / Periodic assessment | Off |
| Management | Hotpatch | On |
| Management | Patch orchestration / Reboot setting | Azure-orchestrated / Reboot if required |
| Management | Auto-shutdown / Hibernation | Off / Off |
| Management | IMDS / WireServer enforcement | Disabled |
| Monitoring | Boot diagnostics | On |
| Monitoring | Alerts / OS guest diagnostics / App health | Off |
| Advanced | Extensions, VM applications, cloud-init, capacity reservation | None |
| Advanced | Disk controller type | SCSI |

</details>

The VM has no public IP and no public inbound ports, which is the goal: Bastion provides the only access.

**Verify deployment**

```bash
az vm get-instance-view \
  --resource-group rg-hub-spoke-nat-lab \
  --name vm-hub-management-01 \
  --query "instanceView.statuses[].displayStatus" \
  -o table
```

```
Result
----------------------
Provisioning succeeded
VM running
```

**Connect through Bastion**

1. Portal → open `vm-hub-management-01` → **Connect**.
2. Choose **Connect via Bastion**.
3. Authentication type **VM password**, username `pujan`, enter the password.
4. Select **Connect**. A new browser tab opens with the Windows Server desktop.

<img src="images/09-bastion-to-hub-vm-flow.png" alt="Bastion to Hub VM" width="600">

**Verify inside the VM** (PowerShell):

```powershell
hostname
ipconfig
Get-NetIPConfiguration
```

Confirm the IPv4 address is **10.10.1.4**. <br>The screenshot below shows gateway 10.10.1.1 and DNS server 168.63.129.16 (Azure-provided DNS) as per our configuration. <br>`hostname` prints `vm-hub-manageme` because Windows truncates computer names to 15 characters. This gives a baseline for later troubleshooting.

<img src="images/10-hub-vm-via-bastion-powershell.png" alt="Hub VM via Bastion" width="800">

### Step 8 — Create the Spoke workload VM

The second Windows Server VM lives in the Spoke VNet and demonstrates private communication between the two peered VNets.

| Setting | Value |
| --- | --- |
| Subscription | Azure subscription 1 |
| Resource group | `rg-hub-spoke-nat-lab` |
| VM name | `vm-spoke-workload-01` |
| Region | Australia East |
| Availability options | No infrastructure redundancy required |
| Security type | Trusted launch (Secure Boot on, vTPM on) |
| Image | Windows Server 2025 Datacenter: Azure Edition |
| Size | Standard B2s_v2 |
| Architecture | x64 |
| Authentication / Username | Password / `pujan` |
| Public inbound ports | **None** |
| Existing Windows license | No |
| Virtual network / Subnet | `vnet-spoke-aue-01` / `snet-workload` |
| Public IP | None |

All other settings (disks, management, monitoring, advanced) match the Hub VM.

---

**Why the same size and image?** 

Identical specs make troubleshooting and comparisons easier. The Hub VM is the administration machine; the Spoke VM represents a private workload server.

**Cost:** each VM adds US$0.115/hr, so both together are about US$0.23/hr (see [Cost](#3-cost-and-safeguards)).

Intended communication path:

<img src="images/11-hub-to-spoke-private-path.png" alt="Hub to Spoke private path" width="600">

---

**Check the Resource Visualizer to see what we have deployed and how they are linked:<br>** Resource groups → `rg-hub-spoke-nat-lab` → **Resource visualizer**.

<img src="images/12-resource-visualizer-vms.png" alt="Resource visualizer" width="800">

**Spoke VM** details: W
- indows Server 2025 Datacenter Azure Edition, 
- Standard B2s v2 (2 vCPU, 8 GiB), 
- VNet/subnet `vnet-spoke-aue-01/snet-workload`, 
- private IP **10.20.1.4**, no public IP.

### Step 9 — Configure NSGs

An NSG is a stateful traffic filter that allows or denies traffic by source, destination, port and protocol.

**Objectives**

- Allow RDP from the Hub Management VM to the Spoke VM.
- Do not expose RDP to the internet.
- Keep rules limited to the required management traffic.

Although the review page listed *NIC NSG: None*, Azure created one NIC-level NSG per VM (visible in the resource visualizer): `vm-hub-management-01-nsg` and `vm-spoke-workload-01-nsg`. **No extra NSG is needed**, so the existing Spoke NSG is reused.

**9.1 Inspect the Spoke NSG**

1. Open `vm-spoke-workload-01-nsg` → **Inbound security rules**.
2. Check for custom rules. Defaults such as `AllowVnetInBound` (65000), `AllowAzureLoadBalancerInBound` (65001) and `DenyAllInBound` (65500) are normal.
3. Do **not** delete or modify the default rules.

**9.2 Add the RDP rule**

If no equivalent rule exists, select **+ Add**:

| Setting | Value |
| --- | --- |
| Source | IP Addresses |
| Source IP | `10.10.1.4/32` |
| Source port | `*` |
| Destination | IP Addresses |
| Destination IP | `10.20.1.4/32` |
| Service | Custom |
| Destination port | `3389` |
| Protocol | TCP |
| Action | Allow |
| Priority | `300` |
| Name | `Allow-RDP-From-Hub-Management` |

This permits RDP only from the Hub Management VM to the Spoke VM.

<img src="images/13-spoke-nsg-inbound-rules.png" alt="Spoke NSG inbound rules" width="800">

**9.3 Confirm where the NSG is associated**

Open `vm-spoke-workload-01-nsg` → **Network interfaces** (or **Subnets**). <br>It is attached to the Spoke VM's NIC (`vm-spoke-workload-01474`, 10.20.1.4); no subnet-level NSG is used.

<img src="images/14-spoke-nic-nsg-attachment.png" alt="Spoke NIC and NSG" width="800">

Spoke VNet topology:

<img src="images/15-spoke-vnet-topology.png" alt="Spoke topology" width="500">

### Step 10 — Test the private management path

**10.1 Bastion to the Hub VM**

Bastion was first opened against the Spoke VM directly (the Bastion blade on `vm-spoke-workload-01`):

<img src="images/16-bastion-connect-blade-spoke-vm.png" alt="Bastion blade on spoke VM" width="600">

That connection was then dropped, and the intended jump-host path was used instead: connect Bastion to the **Hub VM**, then RDP from the Hub VM to the Spoke VM.

**10.2 Test the RDP port** (PowerShell):

```powershell
Test-NetConnection 10.20.1.4 -Port 3389
```

In the output below, we can see `TcpTestSucceeded : True`, it ran **on the Spoke VM itself** (SourceAddress 10.20.1.4), so it proves the RDP listener is up. The Hub → Spoke proof is the RDP session in 10.3.

<img src="images/17-spoke-vm-test-netconnection-3389.png" alt="Test-NetConnection on spoke" width="800">

**10.3 RDP from the Hub VM to the Spoke VM**

While connected to the Hub VM through Bastion:

1. Press **Win + R**.
2. Enter `mstsc` and press Enter.
3. In **Computer**, enter `10.20.1.4` (***Spoke Subnet Private VM***)
4. Click **Connect**.
5. Enter the Spoke VM's Windows credentials.

<img src="images/18-rdp-from-hub-to-spoke.png" alt="RDP from Hub to Spoke" width="800">

Once connected, run `hostname` and `ipconfig`. <br>Expect the Spoke VM name (`vm-spoke-worklo`, truncated to 15 characters) and private IP **10.20.1.4** (gateway 10.20.1.1).

<img src="images/19-spoke-vm-rdp-session.png" alt="Spoke VM RDP session" width="800">

This demonstrates the jump-server architecture:

```
Your computer → Azure Bastion → Hub VM → Private RDP → Spoke VM
```

The Spoke VM stays private, with no public IP and no internet-facing RDP.

---
### Step 11 — Configure Azure NAT Gateway for the Spoke

This gives the Spoke VM controlled outbound internet access while keeping it private. When the Spoke VM reaches an external site:

1. The request leaves `vm-spoke-workload-01` (10.20.1.4).
2. NAT Gateway translates the private source IP to a public IP.
3. The request reaches the internet.
4. The response returns through NAT Gateway.

NAT Gateway does not allow unsolicited inbound internet connections.

**11.1 Create a StandardV2 public IP**

Portal → **Public IP addresses** → **Create**:

| Setting | Value |
| --- | --- |
| Resource group | `rg-hub-spoke-nat-lab` |
| Name | `pip-nat-spoke-aue-01` |
| Region | Australia East |
| IP version | IPv4 |
| Assignment | Static |
| SKU | **StandardV2** |
| Availability zone | Zone-redundant, if available |

Click **Review + create**, then **Create**. The resulting address is `68.218.144.148` (Tier: Regional).

<img src="images/21-nat-public-ip.png" alt="NAT public IP" width="800">

**11.2 Create the NAT Gateway**

Portal → **NAT gateways** → **Create**, **Basics**:

| Setting | Value |
| --- | --- |
| Subscription | Your current subscription |
| Resource group | `rg-hub-spoke-nat-lab` |
| NAT gateway name | `nat-spoke-aue-01` |
| Region | Australia East |
| SKU | **StandardV2** |
| TCP idle timeout | 4 minutes |

Then:

| Tab | Value |
| --- | --- |
| Outbound IP | `pip-nat-spoke-aue-01` |
| Subnet | `vnet-spoke-aue-01` → `snet-workload` |

**Why StandardV2?** It provides zone-redundant outbound connectivity and supports higher throughput. It requires a **StandardV2 public IP**; a regular Standard public IP will not work with it.

The deployed gateway shows SKU StandardV2, 1 subnet in `vnet-spoke-aue-01`, 1 public IP address, 0 public IP prefixes, NAT64 disabled.

<img src="images/22-nat-gateway-overview.png" alt="NAT Gateway overview" width="800">

Resource group visualizer after deployment:

<img src="images/23-resource-visualizer-final.png" alt="Resource visualizer final" width="800">

### Step 12 — Verify outbound internet access

Connect to `vm-spoke-workload-01` through the existing RDP session from the Hub VM (Bastion → Hub VM → RDP). Open PowerShell and run, one at a time:

**1. Internet connectivity**

```powershell
Test-NetConnection www.microsoft.com -Port 443
```

Expect `TcpTestSucceeded : True`.

**2. Public IP used for outbound traffic**

```powershell
(Invoke-RestMethod -Uri "https://api.ipify.org?format=json").ip
```

Expect `68.218.144.148`, the NAT Gateway public IP.

**3. Private IP**

```powershell
ipconfig
```

Expect IPv4 `10.20.1.4`.

| Test | What it verifies |
| --- | --- |
| TCP 443 | The Spoke VM can reach the internet |
| Public IP | Outbound traffic uses the NAT Gateway |
| Private IP | The VM remains on its private subnet |

<img src="images/25-spoke-outbound-verification.png" alt="Spoke outbound verification" width="800">

The internet can also be tested directly from the browser on the Spoke VM:

<img src="images/26-spoke-browser-internet-test.png" alt="Browser test" width="800">

State of play: connected to the Hub VM through Bastion, with an RDP session to the Spoke VM, which reaches the internet through the NAT Gateway on its subnet.

### Step 13 — Network Watcher: Next hop

Azure **Next hop** answers: *"If this VM sends traffic to this destination IP, which next hop will Azure use?"*

Portal → **Network Watcher** → **Next hop**:

| Setting | Value |
| --- | --- |
| Source VM | `vm-hub-management-01` |
| Source IP | 10.10.1.4 |
| Destination IP | 10.20.1.4 |

**Result**

| Field | Result | Meaning |
| --- | --- | --- |
| Next hop type | `VirtualNetworkPeering` | Traffic is forwarded through VNet peering |
| IP address | - | No specific next-hop IP needed |
| Route table ID | `SystemRoute` | Azure's automatically generated system route |

Azure creates system routes when you create a VNet and a peering, so no custom route table is needed for basic hub-to-spoke communication. The effective route is:

```
Destination: 10.20.0.0/16
Next hop:    VirtualNetworkPeering
Source:      SystemRoute
```

**Further Next hop tests (expected results, not yet run):**

| Source | Destination | Expected |
| --- | --- | --- |
| `vm-spoke-workload-01` (10.20.1.4) | 10.10.1.4 | `VirtualNetworkPeering`, `SystemRoute` |
| `vm-spoke-workload-01` (10.20.1.4) | 8.8.8.8 | `Internet` |

Next hop only identifies the Azure next-hop type. It does not prove NAT Gateway translated the source address; the public IP test in Step 12 (68.218.144.148) does that.

---

## 6. Troubleshooting toolkit

Troubleshoot layer by layer to find exactly where traffic stops:

1. Is the source VM sending traffic?
2. Does DNS resolve the destination?
3. Is traffic routed correctly?
4. Is an NSG blocking it?
5. Is Windows Firewall blocking it?
6. Is the destination service listening?
7. Can the return traffic get back?

### 6.1 Essential Windows commands

**A. `Test-NetConnection`: test a specific port**

```powershell
Test-NetConnection 10.20.1.4 -Port 3389                      # RDP
Test-NetConnection www.microsoft.com -Port 443               # HTTPS
Test-NetConnection 8.8.8.8 -Port 53                          # DNS
Test-NetConnection 10.20.1.4 -Port 3389 -InformationLevel Detailed
```

Example output:

```
ComputerName     : 10.20.1.4
RemoteAddress    : 10.20.1.4
RemotePort       : 3389
InterfaceAlias   : Ethernet
SourceAddress    : 10.10.1.4
TcpTestSucceeded : True
```

| Result | Possible explanation |
| --- | --- |
| `TcpTestSucceeded: True` | TCP connection succeeded |
| `TcpTestSucceeded: False` | Failed; investigate route, firewall, NSG or service |
| `PingSucceeded: False` | ICMP may be blocked; this alone does not prove the destination is unreachable |

A failed TCP test does **not** identify the exact device or rule that dropped the packet.

**B. `tracert`: identify network hops**

```powershell
tracert 10.20.1.4
tracert www.microsoft.com
```

Azure virtual network routing can make the destination appear directly reachable without exposing internal Azure components. `tracert` uses ICMP, which Azure devices may not answer, so `* * *` does not necessarily mean traffic is blocked.

**C. `tracert` with a timeout**

```powershell
tracert -d -w 2000 10.20.1.4
```

`-d` skips DNS name resolution; `-w 2000` waits 2,000 ms per response. Useful when DNS lookups slow the trace.

**D. `pathping`: route tracing plus packet-loss statistics**

```powershell
pathping 10.20.1.4
pathping www.microsoft.com
```

Useful for intermittent connectivity or suspected packet loss.

**E. `ping`: basic IP connectivity**

```powershell
ping 10.20.1.4
ping 10.20.1.4 -t      # continuous; stop with Ctrl + C
```

ICMP may be blocked by Windows Firewall or an NSG even when RDP works.

**F. `nslookup`: DNS troubleshooting**

```powershell
nslookup www.microsoft.com
nslookup www.microsoft.com 8.8.8.8    # query a specific DNS server
```

Separates name-resolution problems from connectivity problems.

**G. `ipconfig /all`: IP configuration**

```powershell
ipconfig /all
```

Check IPv4 address, subnet mask, default gateway, DNS servers and DHCP configuration. The Spoke VM should show 10.20.1.4.

**H. `route print`: Windows routing table**

```powershell
route print
route print -4                              # shorter, IPv4 only
Find-NetRoute -RemoteIPAddress 10.20.1.4    # which route Windows would use
```

### 6.2 Route tables in Azure

`route print` shows routes known to the VM's operating system. Azure also has its **own** routing layer, so a packet can leave Windows fine and still be affected by Azure routing or security controls. Hub-to-Spoke example:

```
Hub VM 10.10.1.4
   -> Windows route selection
   -> Hub VNet 10.10.0.0/16
   -> VNet peering and Azure routing
   -> Spoke VNet 10.20.0.0/16
   -> Spoke NSG and Windows Firewall
   -> Spoke VM 10.20.1.4 : TCP 3389
```

Each layer has a different troubleshooting method.

**A. Windows routing table**: on the Hub VM run `route print -4` and look at Network Destination, Netmask, Gateway, Interface and Metric. Windows selects the most specific matching route (longest prefix match), then uses metrics. `Find-NetRoute` shows the local route chosen; it does not prove Azure forwards the packet.

**B. Azure Effective routes**

1. Portal → **Virtual machines** → `vm-hub-management-01`.
2. **Networking** → select the network interface.
3. Under **Help**, open **Effective routes** (menu location can vary).
4. Inspect the route for destination `10.20.0.0/16`.

You should find a route for the Spoke address space through VNet peering. Repeat for `vm-spoke-workload-01` and inspect `10.10.0.0/16`.

| Field | What it tells you |
| --- | --- |
| Address prefix | Destination network |
| Next hop type | Where Azure sends the traffic (should be VNet peering here) |
| Next hop IP | Next-hop address, if applicable |
| Source | Where the route originated |
| State | Whether the route is active |

**C. Network Watcher → Next hop**: see [Step 13](#step-13--network-watcher-next-hop). Next hop shows the selected route, not whether the destination's firewall or application accepts the connection.

### 6.3 Azure Network Watcher: find exactly where traffic is blocked

**A. IP flow verify: find the NSG rule responsible**

Use it when RDP from Hub to Spoke suddenly stops. It tells you whether an NSG allows or denies TCP 3389 and which rule is responsible.

Portal → **Network Watcher** → **IP flow verify**:

| Setting | Value |
| --- | --- |
| Virtual machine | `vm-spoke-workload-01` |
| Network interface | Spoke VM NIC |
| Direction | Inbound |
| Protocol | TCP |
| Local IP address | 10.20.1.4 |
| Local port | 3389 |
| Remote IP address | 10.10.1.4 |
| Remote port | 50000 (example client-side ephemeral port, **not** the RDP server port) |

Click **Check**. Result is **Allow** (names the allowing NSG rule) or **Deny** (names the blocking rule). It evaluates Azure network security rules only, not every possible firewall or application issue.

**B. Effective security rules: see all applicable NSG rules**

1. Open `vm-spoke-workload-01` → **Networking** → its NIC.
2. Select **Effective security rules**.

Look for the custom `Allow-RDP-From-Hub-Management` rule, default `AllowVNetInBound`, default `DenyAllInBound`, and outbound rules. When both subnet-level and NIC-level NSGs exist, traffic must be allowed by **both**.

**C. Connection troubleshoot: investigate the whole connection**

The best all-in-one tool for this lab. If `Test-NetConnection 10.20.1.4 -Port 3389` fails:

1. Portal → **Network Watcher** → **Connection troubleshoot**.
2. Source: `vm-hub-management-01`.
3. Destination type: IP address; Destination: `10.20.1.4`.
4. Protocol: TCP; Destination port: `3389`.
5. Select diagnostics for connectivity, NSG and next hop, where available.
6. Run the diagnostic.

It can identify missing routes, NSG restrictions, guest OS firewalls, DNS resolution problems, destination services not listening, and connectivity failures or latency. It can also show a graphical path.

### 6.4 Packet capture: inspect the actual packets

When routes and NSG rules all look correct but the connection still fails, use Network Watcher **Packet capture** and analyse the capture in Wireshark.

Useful Wireshark filters:

```
tcp.port == 3389
ip.addr == 10.20.1.4
```

| Packet behaviour | What it might indicate |
| --- | --- |
| SYN sent, no response | Packet dropped or destination not responding |
| SYN followed by SYN-ACK | TCP connection being established |
| RST received | Connection refused or actively reset |
| Repeated retransmissions | Possible packet loss or missing response |

### 6.5 Azure route tables (UDR): how traffic is directed

A route table contains routes that influence how traffic leaves a subnet. **Illustration only (not deployed in this lab):** if Azure Firewall were later added to the Hub and all Spoke internet traffic had to pass through it:

| Setting | Example |
| --- | --- |
| Route name | `route-to-firewall` |
| Destination prefix | `0.0.0.0/0` |
| Next hop type | Virtual appliance |
| Next hop address | `10.10.1.10` (illustrative firewall private IP) |

The route table is associated with the Spoke subnet, giving the path:

```
Spoke VM -> Spoke subnet -> User Defined Route -> Azure Firewall (Hub) -> Internet
```

To troubleshoot: inspect the route table associated with the subnet, inspect the route's prefix and next hop, inspect the VM's effective routes, then use Next hop to check the actual selected hop. Azure uses longest-prefix matching; if prefix lengths tie, route-source preference rules decide.

### 6.6 Which tool answers which question

| Tool | What it tells you |
| --- | --- |
| `tracert` | Which network hops respond to traceroute probes |
| `pathping` | Route and packet-loss information |
| `route print` | Routes known to Windows |
| `Find-NetRoute` | Which local route Windows selects |
| Azure Effective routes | Routes available to the VM's NIC |
| Azure Next hop | Which Azure next hop is selected for a destination |
| IP flow verify | Whether an NSG allows or denies a specific flow |
| Connection troubleshoot | Whether the connection works, and detected reasons for failure |
| Packet capture | What packets are actually sent and received |

Azure Next hop is not the same as `tracert`: you cannot always see every internal Azure component as a traceroute hop.

### 6.7 Practical troubleshooting sequence

1. **IP configuration:** `ipconfig /all`. Verify IP, mask, gateway, DNS.
2. **DNS:** `nslookup www.microsoft.com`.
3. **Connectivity and port:** `Test-NetConnection 10.20.1.4 -Port 3389`.
4. **Local routes:** `route print -4` and `Find-NetRoute -RemoteIPAddress 10.20.1.4`.
5. **Azure routes:** Effective routes and Next hop.
6. **Security rules:** IP flow verify and Effective security rules.
7. **Windows Firewall and service:** `Get-NetFirewallProfile` and `Get-Service TermService`.
8. **Azure Connection troubleshoot:** routing, NSG, guest firewall and connectivity.
9. **Packet capture** if still unresolved: Network Watcher capture, analysed in Wireshark.

---

## 7. Verified results

Only tests that were actually run are listed.

| # | Test | Result | Evidence |
| --- | --- | --- | --- |
| 1 | VNet peering state (both directions) | `Connected` | Step 4 CLI output |
| 2 | Hub VM deployment (`az vm get-instance-view`) | Provisioning succeeded, VM running | Step 7 |
| 3 | Bastion → Hub VM; `ipconfig` | Connected; IPv4 10.10.1.4 | [image](images/10-hub-vm-via-bastion-powershell.png) |
| 4 | RDP port check on Spoke VM (run on the Spoke VM) | `TcpTestSucceeded : True` | [image](images/17-spoke-vm-test-netconnection-3389.png) |
| 5 | Hub VM → Spoke VM over RDP (private, via peering) | Session established; Spoke hostname and 10.20.1.4 confirmed | [image](images/19-spoke-vm-rdp-session.png) |
| 6 | Spoke → `www.microsoft.com:443` | `TcpTestSucceeded : True` | [image](images/25-spoke-outbound-verification.png) |
| 7 | Spoke public IP as seen by `api.ipify.org` | `68.218.144.148`, matches `pip-nat-spoke-aue-01` | [image](images/25-spoke-outbound-verification.png) |
| 8 | Spoke browser access (Edge, Bing search) | Page loaded | [image](images/26-spoke-browser-internet-test.png) |
| 9 | Network Watcher Next hop, Hub → Spoke (10.10.1.4 → 10.20.1.4) | `VirtualNetworkPeering`, `SystemRoute` | Step 13 |

**Not yet run:** `Test-NetConnection 10.20.1.4 -Port 3389` from the Hub VM; Next hop Spoke → Hub; Next hop Spoke → 8.8.8.8; IP flow verify, Connection troubleshoot and Packet capture exercises from section 6.

---

## 8. Security notes

- Neither VM has a public IP; administration is only through Azure Bastion.
- The Spoke NIC NSG has a custom rule allowing TCP 3389 only from the Hub VM (`10.10.1.4/32` → `10.20.1.4/32`).
- NAT Gateway provides **outbound** connectivity only; it does not provide unsolicited inbound access.
- **Hardening to consider:** the default `AllowVNetInBound` rule (65000) also covers the peered Hub address space. To restrict RDP strictly to 10.10.1.4, add a **Deny** rule for TCP 3389 from `VirtualNetwork` with a priority number greater than 300 (so the specific Allow is evaluated first) and below 65000. Not implemented in this lab.
- Auto-shutdown is off; delete or deallocate VMs after testing.
- Never commit passwords, keys or subscription IDs. Subscription and billing IDs in the screenshots and CLI output have been redacted.

---

## 9. Cleanup

All lab resources are in `rg-hub-spoke-nat-lab`. Deleting the group removes them all.

```bash
az group delete --name rg-hub-spoke-nat-lab --yes --no-wait
```

This starts deletion of the resource group and everything in it. Verify:

```bash
az group list -o table
```

In the run, `rg-hub-spoke-nat-lab` showed **Deleting**. The other groups listed belong to earlier labs or to Azure itself:

| Group | Note |
| --- | --- |
| `rg-network-lab` (eastus) | Earlier lab, not part of this project |
| `vm-private-04_group` (australiaeast) | Created during an earlier VM deployment; check its contents before deleting |
| `NetworkWatcherRG` (australiaeast) | Created by Azure when Network Watcher is used |

<img src="images/27-cleanup-resource-group-deletion.png" alt="Cleanup" width="800">

Deleting one resource group does **not** delete resources deployed into other groups, so check for leftovers:

```bash
az resource list -o table
```

Look for: virtual machines, managed disks, network interfaces, NSGs, public IP addresses, virtual networks, Bastion resources and route tables.

Also confirm the Cost Management budget is still the safety net for any future labs.

---

## 10. Key takeaways

- A **budget alerts but does not cap** spending; Bastion and VMs bill hourly while they exist.
- NAT Gateway is a **subnet-level** outbound service. StandardV2 NAT Gateway needs a **StandardV2** public IP.
- NAT Gateway gives outbound-only access; return traffic for connections the VM started is allowed, new inbound connections are not.
- Azure adds **system routes** for VNet peering automatically, so no user-defined route was needed for Hub-to-Spoke traffic.
- NSG default rules (`AllowVNetInBound`, `DenyAllInBound`) matter when reasoning about peered VNets.
- `tracert` asterisks and failed pings do not prove blocking; use Azure's own tools (Effective routes, Next hop, IP flow verify, Connection troubleshoot).
- Windows truncates computer names to 15 characters, so `hostname` output can look shorter than the Azure VM name.
- Always verify cleanup across all resource groups, not just the main one.
