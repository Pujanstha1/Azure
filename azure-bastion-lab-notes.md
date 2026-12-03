# Azure Bastion: Secure Access to Two Private Windows VMs
![alt text](images/logo.png)
> **Lab:** One virtual network, one Azure Bastion deployment, two
> Windows Server 2025 VMs in separate subnets\
> **Purpose:** Understand how Azure Bastion provides secure RDP access
> to private Azure VMs without assigning public IP addresses to those
> VMs.

------------------------------------------------------------------------

## 1. Lab overview

In this lab, Azure Bastion is deployed once in `vnet-1`. It provides
browser-based Remote Desktop Protocol (RDP) access to two Windows
virtual machines located in different subnets of that same virtual
network.

  Component                  Configuration
  -------------------------- -----------------------------------------------
  Resource group             `azure-vm-rg`
  Virtual network            `vnet-1`
  VM 1                       `VM1`
  VM 1 subnet                `snet-eastus-2`
  VM 2                       `VM2`
  VM 2 subnet                `snet-eastus-4`
  VM operating system        Windows Server 2025 Datacenter: Azure Edition
  VM public IP addresses     None
  Bastion deployment scope   `vnet-1`
  Bastion authentication     VM username and password
  VM access protocol         RDP
  Default RDP port           TCP 3389

**Important:** The subnet names suggest East US, but confirm the actual
Azure region on the VNet, VMs and Bastion resource. The exact subnet
address ranges, VM sizes, private IP addresses, Bastion resource name,
Bastion SKU and Bastion public IP name were not supplied. Record those
values from the Azure portal in the configuration worksheet below rather
than assuming them.

## 2. Architecture

The following is a lab-specific architecture diagram based on
Microsoft's Azure Bastion deployment model. It shows the two VM subnets
and one Bastion subnet inside your `vnet-1`.

![alt text](images/architecture.png)


**Microsoft architecture reference:** [Design architecture for Azure
Bastion -- Microsoft
Learn](https://learn.microsoft.com/en-us/azure/bastion/design-architecture)

Microsoft's architecture documentation explains that Bastion is deployed
into a VNet and can manage RDP/SSH connectivity to VMs in that VNet. The
VMs do not need public IP addresses. The diagram above adapts that
design to this lab's two VM subnets.

## 3. What Azure Bastion does

Azure Bastion is a fully managed Azure platform service (PaaS) that
provides secure RDP and SSH connectivity to virtual machines using their
private IP addresses.

Without Bastion, administrators commonly expose a VM to the internet
using a public IP address and an open management port such as TCP 3389.
This increases the VM's exposure to internet-based scanning and attacks.

With a standard Azure Bastion deployment:

1.  The administrator signs in to the Azure portal.
2.  The administrator selects the target VM and chooses **Connect →
    Bastion**.
3.  The browser establishes a secure HTTPS/TLS connection to the Bastion
    service.
4.  Bastion connects to the VM over the VNet using the VM's private IP
    address.
5.  The administrator authenticates to Windows using the VM's username
    and password.
6.  The RDP session appears in the browser.

The administrator does not RDP directly from the internet to the VM. The
VM does not need its own public IP address, and its RDP port does not
need to be exposed to the public internet.

### Two different network connections

It is important to understand that there are two separate connection
legs:

| Connection | Typical Traffic | Purpose |
|---|---|---|
| Administrator's browser → Bastion | HTTPS/TLS, TCP 443 | Securely reach the Azure Bastion service |
| Bastion → Target Windows VM | RDP, TCP 3389 by default | Reach the VM over its private IP address |

The VM's RDP listener remains on the VM. Bastion provides the managed
access path to it.

## 4. Network design and subnet configuration

A VNet is a private network boundary in Azure. Subnets divide that VNet
into smaller network segments. VMs in different subnets can communicate
when routing and network security rules permit the traffic.

Our uses one VNet with three functional subnet roles:
| Subnet | Purpose | Resources |
|---|---|---|
| `snet-eastus-2` | VM workload subnet | `VM1` |
| `snet-eastus-4` | VM workload subnet | `VM2` |
| `AzureBastionSubnet` | Dedicated Bastion subnet | Azure Bastion |

![alt text](images/subnets.png)

### Why does Bastion need its own subnet?

For a dedicated Bastion deployment (Basic, Standard or Premium), Azure
requires a subnet with the exact name:

`AzureBastionSubnet`

This subnet is reserved for Azure Bastion. Do not place your application
VMs or unrelated resources in it.

Microsoft's current guidance requires the subnet to be at least `/26`
for new dedicated Bastion deployments. A `/26` provides 64 total IPv4
addresses, with Azure reserving some addresses for platform use.

**Do not confuse `AzureBastionSubnet` with the VM subnets.** Bastion is
not installed inside `snet-eastus-2` or `snet-eastus-4`.

### Record the actual address ranges

Open **Azure portal → Virtual networks → vnet-1 → Subnets** and record
the exact address ranges:

| Subnet | Address Range (CIDR) | Notes |
|---|---|---|
| `snet-eastus-2` | To be confirmed | Contains VM1 |
| `snet-eastus-4` | To be confirmed | Contains VM2 |
| `AzureBastionSubnet` | To be confirmed | Dedicated Bastion subnet; /26 or larger for a new dedicated deployment |

Do not use the example ranges from a tutorial as your actual network
values. Use the values shown in your VNet.

## 5. VM configuration

Both VMs use the same Windows operating system but are placed in
separate subnets.

| Setting | VM1 | VM2 |
|---|---|---|
| VM name | `VM1` | `VM2` |
| Resource group | `azure-vm-rg` | `azure-vm-rg` (confirm) |
| Virtual network | `vnet-1` | `vnet-1` |
| Subnet | `snet-eastus-2` | `snet-eastus-4` |
| Operating system | Windows Server 2025 Datacenter: Azure Edition | Windows Server 2025 Datacenter: Azure Edition |
| Public IP | None | None |
| Private IP | Record from VM Networking page | Record from VM Networking page |
| VM size | Record from VM Overview | Record from VM Overview |
| Authentication | VM username and password | VM username and password |
| RDP port | TCP 3389 (default) | TCP 3389 (default) |

![alt text](images/vms.png)

### Why do the VMs not need public IP addresses?

A public IP address would make it possible to address a VM from outside
the VNet, subject to the applicable network rules. In this lab, Bastion
reaches the VMs through their private IP addresses.

This reduces the VMs' direct exposure to the internet. It also means you
should not try to connect to them by entering a public IP address in the
Remote Desktop client.

**Security distinction:** A VM having no public IP does not, by itself,
prove that it has no outbound internet access. Outbound connectivity
depends on the network's routing and egress configuration (for example,
NAT Gateway, Azure Firewall, load balancer outbound rules, or other
applicable platform configuration). Describe these VMs as having no
public IP and no direct public inbound RDP access unless you have
separately verified that outbound internet access is blocked.

## 6. Azure Bastion configuration

Record the values from **Azure portal → Bastions → your Bastion resource
→ Overview and Configuration**.

  | Bastion Setting | Your Value |
|---|---|
| Bastion resource name | To be confirmed |
| Resource group | `azure-vm-rg` (confirm in portal) |
| Region | To be confirmed |
| Virtual network | `vnet-1` |
| Subnet | `AzureBastionSubnet` |
| SKU / Tier | To be confirmed |
| Deployment type | Confirm whether Dedicated or Developer |
| Public IP resource | To be confirmed (standard dedicated deployments normally use a public IP) |
| Public IP SKU / assignment | To be confirmed in Public IP resource |
| Instance count / scaling | To be confirmed (depends on SKU) |
| Private-only deployment | To be confirmed |
| Connection method | Azure portal browser session |
| VM authentication | Username and password |
| Protocol to Windows VM | RDP (TCP 3389 by default) |

![alt text](images/bastion.png)

### Important SKU note

Bastion's SKU controls which features are available and can affect
deployment requirements. Dedicated Basic, Standard and Premium
deployments use `AzureBastionSubnet`. Standard public deployments
normally use a public IP address for the administrator-to-Bastion
connection. Premium also supports a private-only deployment model.
Bastion Developer is a different shared-service offering and does not
use the same dedicated subnet architecture.

Check the actual SKU in your resource rather than assuming it from the
connection experience.

## 7. How to connect to VM1 and VM2

You use the same Bastion resource for both VMs.

### Connect to VM1

1.  Sign in to the [Azure portal](https://portal.azure.com/).
2.  Open **Virtual machines**.
3.  Select **VM1**.
4.  In the VM menu, select **Connect → Bastion**.
5.  Choose the configured authentication type.
6.  Enter the Windows VM username and password.
7.  Select **Connect**.
8.  Wait for the browser-based Windows desktop session to open.

VM1 is reached through its private IP address in `snet-eastus-2`.

![alt text](images/conn-bast.png)

![alt text](images/vm1_login.png)

### Connect to VM2

Repeat the same steps:

1.  Open **Virtual machines**.
2.  Select **VM2**.
3.  Select **Connect → Bastion**.
4.  Enter the VM2 username and password.
5.  Select **Connect**.

VM2 is reached through its private IP address in `snet-eastus-4`.
![alt text](images/vm2_login.png)
### Key learning

You do not create a separate Bastion deployment for VM1 and VM2. You
deploy Bastion once in `vnet-1`, and it can connect to eligible VMs
across the different subnets in that VNet, provided network security
rules and permissions allow the connection.

## 8. Network security and connectivity checks

If a Bastion connection fails, check the following.

### Bastion subnet and deployment

-   The dedicated subnet is named exactly `AzureBastionSubnet`.
-   The subnet is in `vnet-1`.
-   The subnet has a suitable address range (at least `/26` for a new
    dedicated deployment).
-   The Bastion resource deployment has completed successfully.
-   The Bastion SKU and public/private deployment settings are
    consistent with the intended connection method.

### VM and subnet

-   VM1 is connected to `snet-eastus-2`.
-   VM2 is connected to `snet-eastus-4`.
-   Both VMs are running.
-   Both VMs have private IP addresses.
-   Neither VM needs a public IP for Bastion access.
-   Windows Firewall and any Network Security Group (NSG) allow the
    required RDP traffic from the Bastion path.
-   The Windows Remote Desktop service is running and listening on the
    configured RDP port.

### Permissions and credentials

-   The administrator has the Azure permissions required to view the VM
    and use Bastion.
-   The username and password are valid for the target Windows VM.
-   The account is allowed to sign in through Remote Desktop.
-   The correct credentials for each VM are used; VM1 and VM2 may have
    different local accounts and passwords.

### Ports to understand

-   TCP 443: browser/client access to a standard public Bastion
    deployment.
-   TCP 3389: default RDP port from Bastion to a Windows VM.
-   Bastion also has required platform network rules. Do not add or
    remove NSG rules blindly; follow Microsoft's current requirements
    for the deployed SKU and configuration.

## 9. Troubleshooting guide

  | Symptom | What to Investigate |
|---|---|
| Bastion option is unavailable | Confirm Bastion deployment, SKU, region and VM/VNet relationship. |
| Bastion deployment fails | Check `AzureBastionSubnet` name, size, VNet and deployment validation errors. |
| Browser cannot reach Bastion | Check client internet access, Bastion public IP (if applicable), and required network rules. |
| Bastion opens but VM connection fails | Check VM state, private IP, NSGs, Windows Firewall and RDP service. |
| Username/password rejected | Verify the correct VM credentials, account status and sign-in permissions. |
| VM1 works but VM2 fails | Compare VM2 subnet/NSG rules, private IP, Windows Firewall and RDP configuration with VM1. |
| Connection times out | Check network security rules and whether the Bastion-to-VM path is allowed. |


## 10. Cost and cleanup

A dedicated Azure Bastion deployment can incur ongoing charges while it
exists, even when you are not actively connected. Public IP and
data-transfer charges may also apply depending on the configuration.

For a short learning lab:

-   Check the current Bastion SKU pricing for your Azure region.
-   Disconnect active sessions when finished.
-   If you no longer need the lab, delete the Bastion resource and any
    resources you intentionally created only for this exercise.
-   Before deleting anything, confirm that the VMs, disks, VNet, public
    IPs and other resources are not needed by another lab or workload.

See [Azure Bastion
pricing](https://azure.microsoft.com/pricing/details/azure-bastion/) for
current rates.

## 11. Microsoft documentation

-   [What is Azure
    Bastion?](https://learn.microsoft.com/en-us/azure/bastion/bastion-overview)
-   [Azure Bastion design and
    architecture](https://learn.microsoft.com/en-us/azure/bastion/design-architecture)
-   [Azure Bastion configuration
    settings](https://learn.microsoft.com/en-us/azure/bastion/configuration-settings)
-   [Deploy Azure Bastion from the Azure
    portal](https://learn.microsoft.com/en-us/azure/bastion/quickstart-host-portal)
-   [Azure Bastion and VNet
    peering](https://learn.microsoft.com/en-us/azure/bastion/vnet-peering)

------------------------------------------------------------------------

## Summary

This lab demonstrates that **Azure Bastion is deployed for a virtual
network, not separately for each VM or workload subnet**. Your single
Bastion deployment in `vnet-1` provides a managed RDP access path to
`VM1` in `snet-eastus-2` and `VM2` in `snet-eastus-4`. The Windows VMs
can remain without public IP addresses, while administrators connect
through the Bastion service using the Azure portal and the VMs'
credentials.
