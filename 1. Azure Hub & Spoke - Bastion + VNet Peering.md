# Azure Hub-and-Spoke Networking Lab

A practical, hands-on Azure networking project covering virtual networks, subnets, Network Security Groups (NSGs), Azure Bastion, private virtual machines, global VNet peering and hub-and-spoke network architecture.

This lab was built and troubleshot step by step using the **Microsoft Azure Portal**, with additional verification performed from Windows Server PowerShell sessions.

The environment progresses from a basic single-VNet deployment to a multi-region hub-and-spoke architecture spanning **East US, West US 2 and Australia East**.

> **Lab environment**
>
> - Cloud platform: Microsoft Azure
> - Management interface: Azure Portal
> - Operating systems: Windows Server 2025 Datacenter: Azure Edition
> - Remote access: Browser-based Azure Bastion
> - VM connectivity: Private IP addresses only
> - Public IP exposure: No public IP addresses assigned to virtual machines
> - Network architecture: Hub-and-spoke with global VNet peering

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Learning Objectives](#2-learning-objectives)
3. [Project Structure](#3-project-structure)
4. [Network Architecture](#4-network-architecture)
5. [Azure Resource Inventory](#5-azure-resource-inventory)
6. [Stage 1 – Building the Hub Network](#6-stage-1--building-the-hub-network)
7. [Stage 2 – Building the Spoke Networks](#7-stage-2--building-the-spoke-networks)
8. [Network Connectivity and Verification](#8-network-connectivity-and-verification)
9. [Troubleshooting Scenarios](#9-troubleshooting-scenarios)
10. [Configuration Discrepancies and Verification](#10-configuration-discrepancies-and-verification)
11. [Technical Knowledge and Lessons Learned](#11-technical-knowledge-and-lessons-learned)
12. [Outstanding Tasks and Future Improvements](#12-outstanding-tasks-and-future-improvements)
13. [Cost Management and Resource Cleanup](#13-cost-management-and-resource-cleanup)

---

# 1. Project Overview

The objective of this project was to gain practical experience designing, deploying, configuring and troubleshooting Azure networking infrastructure.

Rather than simply deploying Azure resources, the lab focuses on understanding how different networking components interact and how connectivity problems can be identified and resolved.

The project was completed in two major stages.

### Stage 1 – Single VNet and Private VM Connectivity

The initial deployment established the foundation of the networking environment.

It included:

- Creating an Azure Resource Group.
- Deploying a Virtual Network (VNet).
- Configuring dedicated subnets for Azure Bastion and workloads.
- Deploying Azure Bastion.
- Deploying private Windows Server virtual machines.
- Configuring Network Security Groups.
- Connecting to private VMs through Azure Bastion.
- Inspecting Windows network configurations and routing tables.
- Testing communication between VMs.
- Troubleshooting ICMP connectivity using NSGs and Windows Firewall.

<badge color="success">Completed</badge>

### Stage 2 – Multi-Region Hub-and-Spoke Architecture

The second stage expanded the original environment into a multi-region architecture.

It included:

- Creating two additional VNets in different Azure regions.
- Deploying private VMs in each spoke.
- Configuring regional NSGs.
- Establishing global VNet peering between the hub and spokes.
- Connecting to remote VMs through the existing hub Bastion.
- Testing private IP connectivity across Azure regions.
- Investigating routing behaviour and peering limitations.

<badge color="success">Core deployment completed</badge>

### Project completion summary

| Component | Status |
|---|---|
| Hub VNet deployment | Completed |
| Azure Bastion deployment | Completed |
| Private Windows Server VMs | Completed |
| NSG configuration | Completed |
| VM-to-VM connectivity testing | Completed |
| Windows Firewall troubleshooting | Completed |
| West US 2 spoke deployment | Completed |
| Australia East spoke deployment | Completed |
| Global VNet peering | Completed |
| Hub-to-spoke connectivity | Verified |
| Spoke-to-spoke connectivity | Not supported by current design |
| Network Watcher verification | Pending |
| Azure Firewall / NVA routing | Future enhancement |

---

# 2. Learning Objectives

The primary goal was to develop practical Azure infrastructure and cloud networking skills applicable to cloud engineering, DevOps and IT support roles.

The following Azure concepts and operational tasks were covered.

| Area | Practical skills developed |
|---|---|
| Azure Resource Management | Resource Groups, resource deployment and resource organisation |
| Virtual Networking | VNets, address spaces, subnetting and IP allocation |
| Network Security | NSGs, inbound rules, outbound rules and security priorities |
| Secure Remote Access | Azure Bastion and private VM administration |
| Windows Administration | PowerShell, IP configuration, routing tables and Windows Firewall |
| Network Troubleshooting | ICMP, ping, TCP connectivity and firewall investigation |
| Azure Routing | System routes, default gateways and VNet peering |
| Global Networking | Cross-region VNet peering |
| Network Architecture | Hub-and-spoke design and network segmentation |
| Monitoring and Diagnostics | Resource Visualizer and planned Network Watcher exercises |

---

# 3. Project Structure

## 3.1 GitHub Repository Structure

The project is organised to keep architecture diagrams, screenshots and implementation documentation together.

```text
azure-hub-spoke-lab/
│
├── README.md
│
└── images/
    ├── architecture-stage1.png
    ├── architecture-hub-spoke.png
    ├── connectivity-summary.png
    │
    ├── step-01.png
    ├── step-02.png
    ├── step-03.png
    ├── ...
    └── step-30.png
```

**Directory descriptions:**

- `README.md`: Complete implementation guide and technical documentation.
- `architecture-stage1.png`: Initial single-VNet network architecture.
- `architecture-hub-spoke.png`: Final multi-region hub-and-spoke architecture.
- `connectivity-summary.png`: Summary of network connectivity tests.
- `step-01.png` to `step-30.png`: Screenshots documenting the Azure Portal configuration and testing process.

## 3.2 Azure Resource Organisation

All primary networking resources were intended to be maintained in a single resource group.

```text
Subscription: Azure subscription 1
│
└── Resource Group: rg-network-lab
    │
    ├── Hub VNet: vnet-lab-01 (East US)
    │   │
    │   ├── AzureBastionSubnet
    │   │   └── bastion-network-lab-001
    │   │
    │   └── snet-workload
    │       ├── vm-private-01
    │       └── vm-private-02
    │
    ├── Spoke VNet: vnet-spoke-01 (West US 2)
    │   │
    │   └── snet-spoke-01
    │       ├── nsg-snet-spoke-01
    │       └── vm-private-03
    │
    ├── Spoke VNet: vnet-spoke-03 (Australia East)
    │   │
    │   └── snet-spoke-03
    │       └── vm-private-04
    │
    └── Supporting resources
        ├── Network Interfaces
        ├── Managed Disks
        ├── Network Security Groups
        └── Public IP resources
```

---

# 4. Network Architecture

## 4.1 Stage 1 – Single VNet Architecture

The initial architecture consists of one VNet in East US.

The VNet contains two subnets:

1. `AzureBastionSubnet`: Dedicated to Azure Bastion.
2. `snet-workload`: Hosts the private Windows Server virtual machines.

Azure Bastion provides secure remote access to the VMs without requiring public IP addresses on their network interfaces.

![Stage 1 architecture](images/architecture-stage1.png)

## 4.2 Stage 2 – Hub-and-Spoke Architecture

The architecture was expanded by introducing two additional VNets in separate Azure regions.

The original East US VNet became the central hub, while the West US 2 and Australia East VNets became spokes.

The hub provides the central connectivity point and hosts Azure Bastion.

Each spoke has its own address space, workload subnet and regional network security configuration.

![Hub-and-spoke architecture](images/architecture-hub-spoke.png)

### Architecture characteristics

- The hub hosts Azure Bastion.
- Each VNet has a non-overlapping address space.
- VNet peering connects the hub to both spokes.
- Virtual machines communicate using private IP addresses.
- Remote VM administration is performed through Bastion.
- VNet peering provides direct connectivity between the hub and each spoke.
- Spoke-to-spoke communication is not automatically enabled because VNet peering is non-transitive.

---

# 5. Azure Resource Inventory

## 5.1 Virtual Network Address Plan

One of the most important considerations when designing a multi-VNet environment is ensuring that address spaces do not overlap.

Overlapping VNet address spaces prevent normal peering connectivity between those networks.

The following addressing scheme was used.

| VNet | Network role | Azure region | Address space | Workload subnet |
|---|---|---|---|---|
| `vnet-lab-01` | Hub | East US | `10.10.0.0/16` | `10.10.1.0/24` |
| `vnet-spoke-01` | Spoke 1 | West US 2 | `10.20.0.0/16` | `10.20.1.0/24` |
| `vnet-spoke-03` | Spoke 2 | Australia East | `10.40.0.0/16` | `10.40.1.0/24` |

**Reserved address space**

`10.30.0.0/16` was deliberately left unused to allow another spoke network to be introduced in the future without changing the existing address plan.

## 5.2 Subnet Configuration

| VNet | Subnet | Address range | Purpose |
|---|---|---|---|
| Hub | `AzureBastionSubnet` | `10.10.0.0/26` | Azure Bastion |
| Hub | `snet-workload` | `10.10.1.0/24` | Private VMs |
| Spoke 1 | `snet-spoke-01` | `10.20.1.0/24` (planned) | West US 2 workloads |
| Spoke 2 | `snet-spoke-03` | `10.40.1.0/24` | Australia East workloads |

> **Addressing note:** The actual configuration of `vm-private-03` requires verification. Its recorded private IP is `10.20.0.4`, which does not belong to the planned `10.20.1.0/24` workload subnet. See Section 10.

## 5.3 Azure Bastion Configuration

| Setting | Configuration |
|---|---|
| Name | `bastion-network-lab-001` |
| Region | East US |
| SKU | Standard |
| Subnet | `AzureBastionSubnet` |
| Subnet CIDR | `10.10.0.0/26` |
| Instances | 2 |
| Availability Zone | Zone 1 |
| Public IP | `vnet-lab-01-IPv4` |
| Copy and paste | Enabled |
| Native client support | Enabled |

Azure Bastion uses a public IP address for its managed gateway service. The virtual machines themselves remain private.

## 5.4 Virtual Machine Inventory

Four Windows Server virtual machines were deployed across the three Azure regions.

| VM | Region | VNet | Private IP | Public IP | Size |
|---|---|---|---|---|---|
| `vm-private-01` | East US | `vnet-lab-01` | `10.10.1.4` | None | Standard D2_v4 |
| `vm-private-02` | East US | `vnet-lab-01` | `10.10.1.5` | None | Standard D2_v4 |
| `vm-private-03` | West US 2 | Spoke 1 | `10.20.0.4` | None | Standard B4s v2 |
| `vm-private-04` | Australia East | `vnet-spoke-03` | `10.40.1.4` | None | Standard B4s v2 |

**Operating system:** Windows Server 2025 Datacenter: Azure Edition.

The first two VMs were deployed using Trusted Launch with Secure Boot and vTPM enabled.

![VM list: four VMs, none with a public IP](images/step-19.png)

---

# 6. Stage 1 – Building the Hub Network

This stage establishes the initial Azure networking environment and verifies private VM connectivity.

## Step 1: Create the Resource Group and Hub VNet

### 1.1 Create the Resource Group

Navigate to:

**Azure Portal → Resource Groups → Create**

Configure the following:

| Setting | Value |
|---|---|
| Subscription | Azure subscription 1 |
| Resource Group | `rg-network-lab` |
| Region | East US |

The resource group provides a logical container for managing the networking resources.

### 1.2 Create the Virtual Network

Navigate to:

**Azure Portal → Virtual Networks → Create**

Configure:

| Setting | Value |
|---|---|
| Name | `vnet-lab-01` |
| Resource Group | `rg-network-lab` |
| Region | East US |
| Address space | `10.10.0.0/16` |

### 1.3 Create the Subnets

Create the following two subnets.

**Subnet 1 – Azure Bastion**

| Setting | Value |
|---|---|
| Name | `AzureBastionSubnet` |
| Address range | `10.10.0.0/26` |

**Subnet 2 – Workload**

| Setting | Value |
|---|---|
| Name | `snet-workload` |
| Address range | `10.10.1.0/24` |

The name `AzureBastionSubnet` is mandatory for Azure Bastion deployments.

### 1.4 Deploy Azure Bastion

Navigate to:

**Azure Portal → Bastions → Create**

Deploy the following configuration:

- Name: `bastion-network-lab-001`
- Region: East US
- Resource Group: `rg-network-lab`
- SKU: Standard
- Virtual Network: `vnet-lab-01`
- Subnet: `AzureBastionSubnet`
- Instances: 2
- Public IP: `vnet-lab-01-IPv4`

Enable copy/paste and native client support.

### 1.5 Deploy the First Private VM

Navigate to:

**Azure Portal → Virtual Machines → Create → Azure Virtual Machine**

Configure:

| Setting | Value |
|---|---|
| VM name | `vm-private-01` |
| Resource Group | `rg-network-lab` |
| Region | East US |
| Image | Windows Server 2025 Datacenter: Azure Edition |
| Size | Standard D2_v4 |
| Security type | Trusted Launch |
| Public inbound ports | None |
| Virtual Network | `vnet-lab-01` |
| Subnet | `snet-workload` |
| Public IP | None |

The VM was assigned the private IP address:

`10.10.1.4`

> **Important:** No public IP was assigned to the VM. All administrative access is performed through Azure Bastion.

---

## Step 2: Configure the Network Security Group

A Network Security Group controls inbound and outbound network traffic associated with Azure network interfaces or subnets.

For this lab, an NSG was associated with `snet-workload`.

The screenshots identify the NSG as `vm-private-01-nsg`. This differs from an earlier planned name and is documented in Section 10.

### 2.1 Associate the NSG

Navigate to:

**Virtual Networks → vnet-lab-01 → Subnets → snet-workload**

Associate the existing NSG with the workload subnet.

### 2.2 Create an Inbound RDP Rule

The objective is to permit RDP traffic from the Azure Bastion subnet.

Configure the inbound security rule:

| Setting | Value |
|---|---|
| Name | `Allow-RDP-From-Bastion` |
| Priority | 300 |
| Source | IP Addresses |
| Source IP range | `10.10.0.0/26` |
| Source port | `*` |
| Destination | Any |
| Service | RDP |
| Destination port | 3389 |
| Protocol | TCP |
| Action | Allow |

![NSG inbound rule Allow-RDP-From-Bastion](images/step-01.png)

**Why is this rule required?**

RDP uses TCP port 3389. The NSG must allow the required inbound traffic for the private VM to accept administrative connections through Bastion.

> **Security consideration:** This lab uses the Bastion subnet CIDR as the source restriction. Validate the effective security rules and Bastion connectivity requirements for the deployed configuration. Do not assume this source range represents every possible Bastion data-plane connection.

---

## Step 3: Connect to the Private VM Using Azure Bastion

Once the VM and Bastion are deployed successfully, test remote access.

Navigate to:

**Virtual Machines → vm-private-01 → Connect → Bastion**

Select:

- Connection type: Bastion
- Authentication type: VM Password
- Username: Configured administrator account
- Password: VM administrator password

Click **Connect**.

![Bastion connect blade for vm-private-01 (Standard SKU, provisioning Succeeded)](images/step-02.png)

Azure opens a browser-based remote desktop session.

![Server Manager on vm-private-01 via Bastion](images/step-03.png)

**Expected result:**

The Windows Server desktop should open successfully in the browser.

This demonstrates that a private Azure VM can be administered without assigning it a public IP address.

---

## Step 4: Inspect the Windows Network Configuration

After connecting to `vm-private-01`, open PowerShell as Administrator.

Run:

```powershell
Get-NetIPConfiguration
```

This command displays the network adapter configuration, including:

- IPv4 address
- Subnet configuration
- Default gateway
- DNS server addresses

![Get-NetIPConfiguration output](images/step-04.png)

### 4.1 Understanding the Network Configuration

| Parameter | Observed value | Explanation |
|---|---|---|
| IPv4 Address | `10.10.1.4` | Private IP assigned to the VM |
| Default Gateway | `10.10.1.1` | Azure virtual gateway for the subnet |
| DNS Server | `168.63.129.16` | Azure platform virtual IP used for supported platform services, including Azure-provided DNS |

### 4.2 Inspect the Routing Table

Run:

```powershell
route print -4
```

![route print -4 output](images/step-05.png)

The routing table provides information about how Windows determines the next hop for network traffic.

Important entries:

| Route | Next hop | Purpose |
|---|---|---|
| `0.0.0.0/0` | `10.10.1.1` | Default route |
| `10.10.1.0/24` | On-link | Local subnet communication |
| `168.63.129.16` | Azure platform routing | Azure platform virtual IP |

**Key concept:**

Traffic destined for the local subnet can be delivered directly without routing through the default gateway.

Traffic destined for other networks is evaluated against the routing table to determine the appropriate next hop.

---

## Step 5: Deploy the Second Private VM

The second VM allows us to test communication between two machines within the same VNet and subnet.

Navigate to:

**Virtual Machines → Create → Azure Virtual Machine**

Use the following configuration:

| Setting | Value |
|---|---|
| Resource Group | `rg-network-lab` |
| VM name | `vm-private-02` |
| Region | East US |
| Image | Windows Server 2025 Datacenter: Azure Edition |
| Size | Standard D2_v4 |
| Public inbound ports | None |
| Virtual Network | `vnet-lab-01` |
| Subnet | `snet-workload` |
| Public IP | None |
| NIC NSG | Existing NSG |

The VM was assigned:

`10.10.1.5`

Connect to the VM using Azure Bastion.

![Bastion connect blade for vm-private-02](images/step-06.png)

![vm-private-02 desktop via Bastion](images/step-07.png)

At this point, both VMs are deployed in the same subnet.

| VM | Private IP |
|---|---|
| `vm-private-01` | `10.10.1.4` |
| `vm-private-02` | `10.10.1.5` |

---

## Step 6: Test VM-to-VM Connectivity

This exercise demonstrates the difference between Azure network security and Windows operating system firewall rules.

The initial test was deliberately configured so that inbound ICMP traffic was enabled on VM 1 but not on VM 2.

### 6.1 Enable ICMPv4 on VM 1

On `vm-private-01`:

1. Press `Win + R`.
2. Enter `wf.msc`.
3. Open Windows Defender Firewall with Advanced Security.
4. Select Inbound Rules.
5. Locate `File and Printer Sharing (Echo Request - ICMPv4-In)`.
6. Right-click the rule.
7. Select Enable Rule.
8. Ensure the rule applies to the active network profile.

![Enabling the ICMPv4 echo rule in Windows Firewall](images/step-08.png)

**Why is this necessary?**

Windows Firewall can block incoming ICMP echo requests even when Azure networking permits the traffic.

### 6.2 Test Connectivity from VM 2 to VM 1

From `vm-private-02`, run:

```powershell
ping 10.10.1.4
```

<badge color="success">Successful</badge>

![ping 10.10.1.4 from vm-private-02: 0% loss](images/step-09.png)

The ping succeeds because VM 1 allows inbound ICMPv4 traffic.

### 6.3 Test Connectivity from VM 1 to VM 2

From `vm-private-01`, run:

```powershell
ping 10.10.1.5
```

<badge color="danger">Failed initially</badge>

![ping 10.10.1.5 from vm-private-01: 100% loss](images/step-10.png)

The ping fails even though both machines are in the same subnet.

### 6.4 Identify the Root Cause

The investigation considers three areas:

1. Azure Network Security Group.
2. Azure network routing.
3. Windows Defender Firewall.

The NSG's default `AllowVnetInBound` rule permits traffic originating from the VirtualNetwork service tag, subject to rule evaluation.

Both VMs are in the same subnet, so the destination is directly reachable at the network-routing level.

The actual issue is the Windows Firewall on VM 2, which does not allow the incoming ICMP echo request.

### 6.5 Resolve the Issue

Connect to `vm-private-02` through Bastion.

Open:

`wf.msc → Inbound Rules`

Enable:

`File and Printer Sharing (Echo Request - ICMPv4-In)`

Alternatively, use PowerShell:

```powershell
New-NetFirewallRule `
  -DisplayName "Allow ICMPv4-In" `
  -Protocol ICMPv4 `
  -IcmpType 8 `
  -Direction Inbound `
  -Action Allow `
  -Profile Any
```

Retest the ping from VM 1.

![ping from vm-private-01 to vm-private-02 after enabling the rule](images/step-11.png)

**Expected result:** Successful ICMP communication between the two VMs.

**Lesson learned:** An Azure NSG allowing traffic does not automatically mean the guest operating system will accept that traffic.

---

## Step 7: Inspect the Azure Resource Visualizer

Azure Resource Visualizer helps understand relationships between Azure resources.

Navigate to:

**Resource Groups → rg-network-lab → Resource Visualizer**

Inspect the relationships between:

- Virtual Network
- Subnet
- Network Security Group
- Network Interface
- Virtual Machine

![Resource Visualizer for vnet-lab-01](images/step-12.png)

This is useful when troubleshooting resource dependencies and understanding how network resources are connected.

---

# 7. Stage 2 – Building the Spoke Networks

The next stage expands the original VNet into a multi-region architecture.

The existing East US VNet becomes the hub, and two additional VNets become spokes.

## Step 8: Create the West US 2 Spoke VNet

Navigate to:

**Azure Portal → Virtual Networks → Create**

Configure the following:

| Setting | Value |
|---|---|
| Name | `vnet-spoke-01` |
| Resource Group | `rg-network-lab` |
| Region | West US 2 |
| Address space | `10.20.0.0/16` |
| Subnet | `snet-spoke-01` |
| Subnet address range | `10.20.1.0/24` |
| Azure Bastion | Disabled |
| Azure Firewall | Disabled |
| DDoS protection | Disabled |

Remove the default address space if it overlaps with the intended network plan.

![Add a subnet: starting address 10.20.1.0, size /24](images/step-13.png)

Review the configuration and deploy the VNet.

![Review + create: validation passed](images/step-14.png)

**Important observation:**

The subnet configuration showed Private Subnet enabled, meaning default outbound internet access was not provided.

For this lab, the primary requirement was private network connectivity and Bastion-based VM administration.

---

## Step 9: Create a Regional Network Security Group

A separate NSG was created for the West US 2 environment.

The original hub NSG cannot simply be attached to resources in another region. Azure networking resources have regional deployment and association requirements.

Navigate to:

**Azure Portal → Network Security Groups → Create**

Configure:

| Setting | Value |
|---|---|
| Name | `nsg-snet-spoke-01` |
| Resource Group | `rg-network-lab` |
| Region | West US 2 |

Associate this NSG with:

`snet-spoke-01`

![Create network security group nsg-snet-spoke-01 in West US 2](images/step-15.png)

### 9.1 Configure ICMP Inbound Traffic

Create an inbound security rule to permit ICMPv4 traffic from the hub workload subnet.

![Add inbound rule: Allow-ICMP-From-Hub, ICMPv4, priority 310](images/step-16.png)

Configure:

| Setting | Value |
|---|---|
| Name | `Allow-ICMP-From-Hub` |
| Priority | 310 |
| Source | IP Addresses |
| Source range | `10.10.1.0/24` |
| Destination | Any |
| Protocol | ICMPv4 |
| Destination port | `*` |
| Action | Allow |

### 9.2 Review the NSG Rules

The resulting rules are:

| Priority | Rule name | Port | Protocol | Source | Action |
|---|---|---|---|---|---|
| 300 | `Allow-RDP-From-Bastion` | 3389 | TCP | `10.10.0.0/26` | Allow |
| 310 | `Allow-ICMP-From-Hub` | `*` | ICMP | `10.10.1.0/24` | Allow |
| 65000 | `AllowVnetInBound` | `*` | Any | VirtualNetwork | Allow |
| 65001 | `AllowAzureLoadBalancerInBound` | `*` | Any | AzureLoadBalancer | Allow |
| 65500 | `DenyAllInBound` | `*` | Any | Any | Deny |

![nsg-snet-spoke-01 inbound security rules](images/step-17.png)

**Important:** The ICMP rule permits traffic from the hub workload subnet. It does not automatically permit traffic from every subnet in the hub.

---

## Step 10: Create the Australia East Spoke VNet

Repeat the VNet creation process for the Australia East region.

Navigate to:

**Azure Portal → Virtual Networks → Create**

Configure:

| Setting | Value |
|---|---|
| Name | `vnet-spoke-03` |
| Resource Group | `rg-network-lab` |
| Region | Australia East |
| Address space | `10.40.0.0/16` |
| Subnet | `snet-spoke-03` |
| Subnet address range | `10.40.1.0/24` |

![Creating vnet-spoke-03 and its subnet](images/step-18.png)

The Australia East network now has its own address space and workload subnet.

---

## Step 11: Deploy the Spoke Virtual Machines

Deploy two additional Windows Server virtual machines.

### VM 3 – West US 2

| Setting | Value |
|---|---|
| Name | `vm-private-03` |
| Region | West US 2 |
| VNet | `vnet-spoke-01` (to be verified) |
| Private IP | `10.20.0.4` |
| Public IP | None |
| Image | Windows Server 2025 Datacenter: Azure Edition |
| Size | Standard B4s v2 |

### VM 4 – Australia East

| Setting | Value |
|---|---|
| Name | `vm-private-04` |
| Region | Australia East |
| VNet | `vnet-spoke-03` |
| Private IP | `10.40.1.4` |
| Public IP | None |
| Image | Windows Server 2025 Datacenter: Azure Edition |
| Size | Standard B4s v2 |

Both VMs were deployed without public IP addresses and without public inbound ports.

The B4s v2 size was used during deployment, although a smaller size would be more appropriate for a basic networking lab.

---

## Step 12: Configure Global VNet Peering

VNet peering allows two Azure virtual networks to communicate through Microsoft's private backbone infrastructure.

Global VNet peering allows communication between VNets located in different Azure regions.

In this lab, the hub must be peered with both spokes.

### 12.1 Create Hub-to-West US 2 Peering

Navigate to:

**Virtual Networks → vnet-lab-01 → Peerings → Add**

Select the remote virtual network:

`vnet-spoke-01`

Configure the peering options.

| Setting | Configuration |
|---|---|
| Peering type | Virtual network |
| Remote VNet | `vnet-spoke-01` |
| Allow virtual network access | Enabled |
| Allow forwarded traffic | Enabled |
| Allow gateway transit | Disabled |
| Use remote gateways | Disabled |

![Add peering form from vnet-lab-01 to vnet-spoke-01](images/step-20.png)

### 12.2 Understanding the Peering Options

**Allow virtual network access**

Allows resources in the peered VNets to communicate with each other using private IP addresses.

**Allow forwarded traffic**

Allows traffic forwarded from another network to be received through the peering connection. This is important in routed hub-and-spoke designs involving an NVA or Azure Firewall.

**Allow gateway transit**

Allows the remote network to use a gateway in the current VNet.

**Use remote gateways**

Allows the current VNet to use a gateway in the peered VNet.

Gateway transit was not required for the current lab configuration.

### 12.3 Understand the Two-Sided Peering Relationship

Azure VNet peering establishes two peering relationships:

- One on the local VNet.
- One on the remote VNet.

Both sides must be configured successfully.

A healthy peering connection should display:

- Peering status: Connected
- Synchronization status: Fully Synchronized

If one side displays Initiated, the corresponding peering relationship may be missing.

If the status is Disconnected, investigate whether the other VNet or its peering relationship was deleted.

### 12.4 Create the Australia East Peering

Repeat the same process between:

`vnet-lab-01` and `vnet-spoke-03`

Once both peerings are established, the hub has connections to both spoke networks.

![vnet-lab-01 Peerings list](images/step-24.png)

The Virtual Networks overview confirms the three deployed VNets.

![Virtual networks: East US, West US 2, Australia East, all in rg-network-lab](images/step-23.png)

---

# 8. Network Connectivity and Verification

After completing the peering configuration, connectivity tests were performed from the spoke VMs to the hub VM.

The purpose was to verify that private IP communication worked across different Azure regions.

## 8.1 Connectivity Testing Commands

The following commands were used or identified for network verification.

### Test ICMP connectivity

```powershell
ping <target-private-ip>
```

### Inspect network configuration

```powershell
ipconfig /all
```

### Inspect the Windows routing table

```powershell
route print -4
```

### Test TCP connectivity

```powershell
Test-NetConnection 10.10.1.4 -Port 3389
```

The TCP test checks whether the destination can be reached on port 3389. Its result depends on the relevant network security rules, guest firewall and RDP service configuration.

---

## 8.2 Test 1 – West US 2 to East US

The first test verified whether a VM in West US 2 could communicate with a VM in the East US hub.

### Connect to VM 3 Using Bastion

Navigate to:

**Virtual Machines → vm-private-03 → Connect → Bastion**

![Bastion connect blade for vm-private-03](images/step-25.png)

The Windows desktop opens through the existing Bastion deployment in East US.

![vm-private-03 desktop (Settings > System shows host name)](images/step-26.png)

This demonstrates that the hub Bastion can provide administrative access to a VM in a different region through the configured network connectivity.

### Test Private IP Connectivity

From `vm-private-03`, run:

```powershell
ping 10.10.1.4
```

<badge color="success">Connectivity verified</badge>

![ping 10.10.1.4 from West US 2: 4/4 replies, avg 60 ms](images/step-27.png)

**Observed result:**

| Metric | Result |
|---|---|
| Source VM | `vm-private-03` |
| Source IP | `10.20.0.4` |
| Destination VM | `vm-private-01` |
| Destination IP | `10.10.1.4` |
| Packets sent | 4 |
| Packets received | 4 |
| Packet loss | 0% |
| Average latency | Approximately 60 ms |

This confirms successful ICMP connectivity between the West US 2 spoke and the East US hub.

### Inspect the Guest Routing Table

Run:

```powershell
route print -4
```

![route print -4 on vm-private-03](images/step-28.png)

An important observation was made during this test.

The Windows routing table showed:

- The local subnet route.
- The default route through the Azure subnet gateway.
- No explicit route for the hub address space `10.10.0.0/16`.

This is expected with Azure VNet peering.

**Why does the route not appear in Windows?**

Azure VNet peering operates through Azure's software-defined networking infrastructure.

The platform manages the peering routes outside the guest operating system.

To inspect these routes, use:

**Azure Portal → Virtual Machines → vm-private-03 → Networking → Network Interface → Effective Routes**

The expected route to the hub should have a next hop of `VNet peering`, provided the VM is attached to the correctly peered VNet.

---

## 8.3 Test 2 – Australia East to East US

The second connectivity test involved the Australia East spoke.

### Connect to VM 4 Using Bastion

Navigate to:

**Virtual Machines → vm-private-04 → Connect → Bastion**

![Bastion connect blade for vm-private-04](images/step-29.png)

The VM can be accessed through the existing hub Bastion.

### Inspect Routing and Test Connectivity

From `vm-private-04`, run:

```powershell
route print -4
```

Then:

```powershell
ping 10.10.1.4
```

![route print and ping 10.10.1.4 from Australia East: avg about 205 ms](images/step-30.png)

<badge color="success">Connectivity verified</badge>

**Observed result:**

| Metric | Result |
|---|---|
| Source VM | `vm-private-04` |
| Source IP | `10.40.1.4` |
| Destination VM | `vm-private-01` |
| Destination IP | `10.10.1.4` |
| Packets sent | 4 |
| Packets received | 4 |
| Packet loss | 0% |
| Average latency | Approximately 205 ms |

This confirms that private IP communication works between the Australia East spoke and the East US hub.

---

## 8.4 Connectivity Test Summary

The following table summarises the connectivity tests performed during the lab.

| Source | Destination | Result | Observed latency |
|---|---|---|---|
| `vm-private-02` | `vm-private-01` | Successful | ~2 ms |
| `vm-private-01` | `vm-private-02` | Initially failed; successful after firewall change | ~3 ms |
| `vm-private-03` | `vm-private-01` | Successful | ~60 ms |
| `vm-private-04` | `vm-private-01` | Successful | ~205 ms |
| `vm-private-04` | `vm-private-02` | Successful | Not captured |
| `vm-private-03` | `vm-private-04` | Failed – non-transitive peering | N/A |

![Connectivity summary table](images/connectivity-summary.png)

### Understanding the Latency Differences

The observed latency increased as the distance between the Azure regions increased.

| Connectivity | Approximate observed latency |
|---|---|
| East US to East US | 2 ms |
| West US 2 to East US | 60 ms |
| Australia East to East US | 205 ms |

These measurements are observations from this particular lab session, not guaranteed Azure regional latency figures.

### Overall Result

The lab successfully demonstrated:

1. Private VM connectivity within the same VNet.
2. Secure VM administration through Azure Bastion.
3. Private communication between a hub and a remote spoke.
4. Global VNet peering across different Azure regions.
5. The behaviour of Azure-managed routes.
6. The non-transitive nature of VNet peering.

---

# 9. Troubleshooting Scenarios

This section documents the practical troubleshooting exercises performed during the project.

## Scenario A – Ping Fails Between VMs in the Same Subnet

**Symptom**

Running the following command from VM 1:

```powershell
ping 10.10.1.5
```

Returns:

`Request timed out.`

All packets are lost.

### Investigation

Three areas need to be considered.

**1. Network Security Group**

Inspect the inbound and outbound NSG rules.

The default `AllowVnetInBound` rule permits traffic from the VirtualNetwork service tag, subject to the effective security rules.

**2. Network Routing**

Both VMs are in the same subnet.

Their traffic should use the local subnet route rather than being forwarded through another network.

**3. Windows Firewall**

The target VM may block incoming ICMP echo requests.

### Root Cause

Windows Defender Firewall on `vm-private-02` was blocking inbound ICMPv4 traffic.

### Resolution

Enable:

`File and Printer Sharing (Echo Request - ICMPv4-In)`

Alternatively:

```powershell
New-NetFirewallRule `
  -DisplayName "Allow ICMPv4-In" `
  -Protocol ICMPv4 `
  -IcmpType 8 `
  -Direction Inbound `
  -Action Allow `
  -Profile Any
```

### Key Learning

Successful network communication requires the relevant Azure network security rules, a valid network route and permission from the guest operating system firewall.

---

## Scenario B – Configuring ICMP in an NSG

**Problem**

The ICMP protocol was not immediately visible in the NSG Service dropdown.

### Resolution

When creating a custom inbound rule:

1. Select Custom under Service.
2. Locate the Protocol configuration.
3. Select ICMPv4.
4. Leave the destination port as `*`.
5. Configure the appropriate source address.
6. Select Allow.

ICMP does not use TCP or UDP destination ports.

### Azure CLI Alternative

The following command creates an equivalent inbound rule:

```bash
az network nsg rule create \
  --resource-group rg-network-lab \
  --nsg-name nsg-snet-spoke-01 \
  --name Allow-ICMP-From-Hub \
  --priority 310 \
  --direction Inbound \
  --access Allow \
  --protocol Icmp \
  --source-address-prefixes 10.10.1.0/24 \
  --source-port-ranges '*' \
  --destination-address-prefixes '*' \
  --destination-port-ranges '*'
```

This is useful when configuring NSGs through the Azure CLI rather than the portal.

---

## Scenario C – Virtual Machines Deployed in Different Resource Groups

**Problem**

During deployment, `vm-private-04` was initially created in an automatically generated resource group:

`vm-private-04_group`

This created a resource-management issue because deleting `rg-network-lab` would not necessarily delete resources located in the separate resource group.

### Resolution

The VM and its dependencies were moved into:

`rg-network-lab`

### Key Learning

Always verify the Resource Group field when deploying Azure resources.

Resources in separate resource groups have independent lifecycles and can continue generating charges even when the primary lab resource group is deleted.

---

# 10. Configuration Discrepancies and Verification

During documentation review, several differences were identified between the original configuration notes and the available screenshots.

These should be checked in the Azure Portal before treating the documentation as a final record of the deployed environment.

| No. | Area | Observed discrepancy | Required action |
|---|---|---|---|
| 1 | Hub NSG | Notes refer to `nsg-vm-private-01`; screenshots show `vm-private-01-nsg` | Confirm the actual NSG name |
| 2 | West US 2 VNet | Planned subnet is `10.20.1.0/24`, but VM 3 has `10.20.0.4` and a local `10.20.0.0/24` route | Verify VM NIC VNet and subnet |
| 3 | VNet peering | Hub peering names appear reversed | Confirm local and remote link names |
| 4 | RDP rule | One rule is named `Allow-SSH-From-Bastion` but allows port 3389 | Rename to `Allow-RDP-From-Bastion` |
| 5 | Forwarded traffic | Enabled on both sides, although originally intended to remain disabled | Record the actual setting |
| 6 | VM sizes | Spoke VMs use B4s v2 rather than the planned smaller B2s | Consider resizing |
| 7 | VM 4 connectivity test | Documentation refers to `10.10.1.5`, while the screenshot shows `10.10.1.4` | Retest against `10.10.1.5` |

### Important: West US 2 Addressing Discrepancy

This is the most important item to investigate.

The documented configuration is:

```text
VNet: vnet-spoke-01
Address space: 10.20.0.0/16

Subnet:
snet-spoke-01
10.20.1.0/24
```

However, the deployed VM is recorded as:

```text
VM: vm-private-03
Private IP: 10.20.0.4

Windows routing table:
10.20.0.0/24
```

The private IP `10.20.0.4` does not belong to the planned `10.20.1.0/24` subnet.

Possible explanations include:

- The VM was deployed into a different subnet.
- The actual subnet configuration differs from the original plan.
- The VM is attached to a different VNet.
- The original deployment notes contain an addressing error.

**Verification procedure:**

Navigate to:

`Virtual Machines → vm-private-03 → Networking`

Inspect:

1. Virtual Network.
2. Subnet.
3. Network Interface.
4. Private IP address.
5. Associated NSG.

Then compare these values against the hub's Peering configuration.

Do not change the VNet or subnet until the actual deployed configuration has been identified.

---

# 11. Technical Knowledge and Lessons Learned

The project provided practical experience with several important Azure networking concepts.

## 11.1 Azure Bastion and Private VM Access

Azure Bastion provides secure remote access to VMs without requiring public IP addresses on their network interfaces.

The lab demonstrated that the hub Bastion can be used to access private VMs in connected remote VNets.

## 11.2 Azure Bastion Subnet Requirements

Azure Bastion requires a dedicated subnet named:

`AzureBastionSubnet`

The subnet used in this lab was:

`10.10.0.0/26`

The subnet size and other deployment requirements depend on the Bastion SKU and current Azure service requirements.

## 11.3 Network Security Groups Are Regional

The lab used separate NSGs for the hub and West US 2 spoke.

This demonstrated that regional resource placement matters when associating network security resources.

## 11.4 Understanding the Three Layers of Connectivity

When troubleshooting network connectivity, investigate:

1. Network Security Groups.
2. Azure routing.
3. Guest operating system firewall.

A successful NSG evaluation does not guarantee that the destination operating system will accept the traffic.

## 11.5 VNet Peering Creates Two-Sided Relationships

A peering connection requires both sides to be configured successfully.

The connection should show:

- Connected
- Fully Synchronized

## 11.6 Azure Peering Routes Are Managed Outside Windows

The Windows routing table does not necessarily display individual VNet peering routes.

Azure manages these routes within its software-defined network.

Use the VM NIC's Effective Routes view to inspect Azure-managed routing information.

## 11.7 Global VNet Peering

Global peering allows communication between VNets in different Azure regions.

The lab demonstrated private IP communication between:

- East US and West US 2.
- East US and Australia East.

## 11.8 VNet Peering Is Non-Transitive

This is one of the most important architectural lessons from the project.

Consider:
<img src="images/Azure%20Hub-and-Spoke%20Network%20Diagram.png"
     alt="Azure Hub-and-Spoke Network Diagram"
     width="500">

The hub can communicate with both spokes.

However, the spokes cannot automatically communicate with each other through the hub.

This is because VNet peering is non-transitive.

To enable spoke-to-spoke communication through the hub, a routing solution such as Azure Firewall or a Network Virtual Appliance (NVA), together with appropriate User Defined Routes (UDRs), is required.

## 11.9 Resource Group Organisation Matters

A VM deployed into a separate resource group can remain active even when the main lab resource group is deleted.

Always check resource ownership and deployment locations.

## 11.10 VM Sizing and Cost Awareness

The spoke VMs were deployed using Standard B4s v2.

For a basic networking lab, smaller VM sizes may be sufficient, depending on regional availability and workload requirements.

VM sizing should consider:

- vCPU requirements.
- Memory requirements.
- Azure regional availability.
- Disk and networking requirements.
- Hourly compute cost.

---

# 12. Outstanding Tasks and Future Improvements

The following exercises were identified as the next steps for extending the lab.

These tasks have not yet been verified or completed and should not be treated as existing capabilities.

## 12.1 Azure Network Watcher

Network Watcher provides tools for diagnosing Azure network connectivity.

The following exercises are recommended.

| Tool | Purpose | Planned exercise |
|---|---|---|
| Effective Security Rules | Inspect evaluated NSG rules | Check rules applied to each VM |
| Effective Routes | Inspect the VM's effective routing table | Identify VNet peering routes |
| IP Flow Verify | Determine whether traffic is allowed or denied | Test TCP 3389 |
| Next Hop | Identify the next hop for a destination IP | Test routing to the other spoke |
| Connection Troubleshoot | Diagnose network connectivity | Test hub-to-spoke connectivity |
| Topology | Visualise network resources and relationships | Inspect the hub-and-spoke topology |

### Effective Routes

Navigate to:

`VM → Networking → Network Interface → Effective Routes`

Expected observations:

- Spoke VMs should have a route to the hub address space through VNet peering.
- A spoke should not automatically have a peering route to another spoke through the hub.

### IP Flow Verify

Use Network Watcher to investigate whether TCP port 3389 is permitted.

This helps identify whether an NSG rule is allowing or denying a specific flow.

### Next Hop

Test the next hop from a spoke VM towards the other spoke's private IP.

For the current non-transitive architecture, the expected result is that no valid forwarding path exists through the hub.

### Connection Troubleshoot

Use this tool to investigate connectivity between:

- West US 2 and East US.
- Australia East and East US.
- West US 2 and Australia East.

---

## 12.2 Additional TCP Connectivity Tests

ICMP testing alone is not sufficient to validate application connectivity.

Perform TCP tests from the spoke VMs.

Example:

```powershell
Test-NetConnection 10.10.1.4 -Port 3389
```

Test the following:

| Source | Destination | Port | Purpose |
|---|---|---|---|
| `vm-private-03` | `10.10.1.4` | 3389 | Test hub RDP connectivity |
| `vm-private-04` | `10.10.1.4` | 3389 | Test hub RDP connectivity |
| `vm-private-03` | `10.40.1.4` | 3389 | Investigate spoke-to-spoke connectivity |

Remember that a successful network path does not guarantee a successful TCP connection. The destination firewall and listening service must also permit the connection.

## 12.3 Demonstrate Non-Transitive Peering

From `vm-private-03`, execute:

```powershell
ping 10.40.1.4
```

The expected outcome is failure because the current hub-and-spoke design does not provide transitive routing between spokes.

This is an important practical demonstration of Azure VNet peering behaviour.

## 12.4 Introduce Azure Firewall or a Network Virtual Appliance

A future enhancement is to introduce a routing component in the hub.

Two possible options are:

- Azure Firewall.
- A Network Virtual Appliance (NVA).

The objective is to enable controlled communication between the spoke networks.

The high-level architecture would become:

<img src="images/Azure Firewall Hub-and-Spoke Network.png"
     alt="Azure Hub-and-Spoke Network Diagram"
     width="500">


The implementation would require:

1. Deploying Azure Firewall or an NVA in the hub.
2. Configuring the appropriate network interfaces and subnets.
3. Enabling the required forwarded traffic settings on the VNet peerings.
4. Creating route tables.
5. Associating User Defined Routes with the spoke workload subnets.
6. Configuring the next hop to the firewall or NVA.
7. Configuring firewall rules to allow the intended traffic.
8. Testing spoke-to-spoke connectivity.
9. Verifying the traffic path through the hub.

This will extend the project from basic hub-and-spoke peering into a centrally managed network architecture.

---

# 13. Cost Management and Resource Cleanup

Azure resources can continue generating charges even when they are not actively being used.

Cost management is particularly important in this lab because it includes:

- Four Windows Server virtual machines.
- Managed disks.
- Azure Bastion Standard.
- Public IP resources.
- Cross-region VNet peering.

## 13.1 Cost Management During Lab Sessions

### Stop and Deallocate Virtual Machines

After completing each lab session, deallocate all VMs.

This can be performed through:

**Azure Portal → Virtual Machines → Select VM → Stop**

Verify that the VM reaches the **Stopped (deallocated)** state.

Simply shutting down Windows from inside the guest operating system does not necessarily stop Azure compute billing.

### Manage Azure Bastion

Azure Bastion Standard with two instances can be a significant ongoing cost.

If the lab will not be used for an extended period, consider deleting Bastion and redeploying it when required.

Keep in mind that deleting Bastion may also require recreating or retaining its associated public IP resource.

### Monitor Cross-Region Peering Charges

Global VNet peering can incur data-transfer charges in both directions.

Although the ICMP traffic generated during this lab is negligible, larger workloads can create additional costs.

### Monitor Azure Spending

Use:

**Azure Portal → Cost Management + Billing**

Review:

- Current spending.
- Resource-level costs.
- Remaining trial credits, if applicable.
- Cost forecasts.
- Unexpected resource charges.

For current pricing, refer to:

[Azure Pricing Calculator](https://azure.microsoft.com/pricing/calculator/)

---

## 13.2 Final Resource Cleanup

All primary resources are intended to be contained in:

`rg-network-lab`

Once the project is complete, the resource group can be deleted.

### Azure CLI Cleanup

```bash
az group delete \
  --name rg-network-lab \
  --yes \
  --no-wait
```

This initiates deletion of the resource group and its contained resources.

### Verify Resource Group Deletion

```bash
az group list -o table
```

Confirm that `rg-network-lab` no longer appears.

### Check for the Previously Created Resource Group

The following group was used during the initial deployment of VM 4:

`vm-private-04_group`

Check whether it still exists:

```bash
az group show --name vm-private-04_group
```

If it exists and is no longer needed, verify its contents and delete it.

### Check for Remaining Azure Resources

Run:

```bash
az resource list -o table
```

Inspect the remaining resources for:

- Virtual Machines.
- Managed Disks.
- Network Interfaces.
- Network Security Groups.
- Public IP addresses.
- Virtual Networks.
- Bastion resources.
- Route Tables.

**Important:** Deleting the main resource group does not delete resources that were deployed into other resource groups.

Always verify that no resources have been left behind.

---

# Final Project Summary

This project provided practical experience designing and implementing a multi-region Azure networking environment.

Starting with a single VNet, the lab progressively introduced private virtual machines, Azure Bastion, NSGs, Windows Firewall troubleshooting, global VNet peering and a hub-and-spoke architecture.

The completed implementation demonstrated private communication between VMs in different Azure regions without assigning public IP addresses to the virtual machines.

It also highlighted important Azure networking behaviours, particularly the distinction between Azure network security and guest operating system firewalls, the management of peering routes by Azure, and the non-transitive nature of VNet peering.

### Skills demonstrated

- Azure Virtual Network deployment and subnet configuration.
- IP addressing and network segmentation.
- Azure Bastion deployment and private VM administration.
- NSG configuration and security rule management.
- Windows Server network administration using PowerShell.
- ICMP and TCP connectivity troubleshooting.
- Windows Defender Firewall configuration.
- Azure global VNet peering.
- Multi-region hub-and-spoke architecture.
- Azure resource organisation and cost management.

### Next milestone

**Extend the existing architecture by introducing Azure Firewall or an NVA, configuring User Defined Routes, and demonstrating controlled spoke-to-spoke communication through the hub.**

This will build on the current implementation and introduce practical Azure routing, network security and traffic inspection concepts.

---
