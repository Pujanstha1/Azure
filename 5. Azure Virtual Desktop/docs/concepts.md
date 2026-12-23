# AVD concepts and design notes

[← Back to project overview](../README.md)

## 1. Who manages what

| Microsoft manages (control plane) | You manage |
|---|---|
| Web access (the list of desktops) | Session host VMs and their Windows patching |
| Connection broker (picks a session host) | Images and applications |
| Gateway (carries the connection) | Virtual network and outbound access |
| Diagnostics service | Users, groups and roles |
| Metadata about your AVD objects | User profiles and data, monitoring, cost |

## 2. Core components

| Component | What it does | Simple comparison |
|---|---|---|
| Host pool | A group of session hosts with the same settings | A team of identical service counters |
| Session host | A VM that runs user sessions | One counter |
| Application group | Defines what is published: a full desktop or selected apps | The menu |
| Workspace | What the user sees in Windows App | The shopfront |
| AVD Agent | Registers the VM and reports health | The counter's link to head office |
| Agent Boot Loader | Loads and updates the agent | The starter for that link |
| Registration key | Temporary token that lets a VM join a host pool | A temporary pass |

### Host pool types

| Type | How it works | Use it for |
|---|---|---|
| Pooled | Many users share the hosts | Office staff with standard apps |
| Personal | Each user gets their own VM | Developers, special software, admin rights |

### Load balancing (pooled only)

| Method | Behaviour | Benefit | Trade-off |
|---|---|---|---|
| Breadth-first | Spreads users across hosts | Better performance per user | More VMs stay running |
| Depth-first | Fills one host to its limit, then uses the next | Can reduce cost | That host is busier |

**Max session limit** is the most sessions one host accepts. Depth-first depends on it.
**Drain mode** stops new sessions on a host so you can do maintenance. Existing sessions continue.

### Other host pool settings

| Setting | Meaning |
|---|---|
| Validation environment | Receives AVD service updates early, for testing. Use `No` for normal pools. |
| Deployment scope | Where the service metadata is handled (regional or geographical). |
| Session host configuration | Azure manages host creation and updates from a stored template. This lab used `No` (standard management). |

### Disconnected and signed out

- **Disconnected:** the session is still running on the host. The user can reconnect, and the session still counts.
- **Signed out:** the session has ended and apps are closed.

## 3. What is created for you, and what is not

When you create a host pool in the Azure portal, a **Desktop application group is created automatically**. It is named after the host pool with `-DAG` on the end.

This is portal behaviour. With Azure CLI, PowerShell, Bicep or Terraform, do not assume it; check, or create the application group in your code.

### When you create a host pool (portal)

| Item | Automatic? | Notes |
|---|---|---|
| Desktop application group (`<hostpool>-DAG`) | **Yes** | Created even if the preferred app group type is RemoteApp |
| `SessionDesktop` inside that group | **Yes** | This is the full desktop users see |
| Workspace | No | Only if you choose to create one in the wizard |
| User or group assignment | **No** | You must add it |
| Session hosts | No | Only if you choose to add VMs |
| Scaling plan | No | Separate resource |
| Log Analytics and diagnostics | No | Separate setup |

### When you add session hosts (portal), per VM

| Item | Notes |
|---|---|
| Virtual machine | The session host |
| Network interface (NIC) | Connects the VM to the subnet |
| Managed OS disk | Billed even when the VM is deallocated |
| Entra join extension (`AADLoginForWindows`) | Added when you choose Entra ID join |
| AVD setup extension (DSC) | Installs the agent and boot loader, and registers the host |
| Registration key | Generated and used by the wizard, so you never had to copy it |
| Device object in Entra ID | Appears under devices; remove it at cleanup |
| Attestation extension | May be added with Trusted launch integrity monitoring |

### Other things that appear or exist by default

| Item | Notes |
|---|---|
| NSG default rules | Allow VNet and Azure load balancer inbound, deny other inbound; allow VNet and internet outbound |
| Network Watcher and `NetworkWatcherRG` | Azure may create these when a virtual network is created |
| System routes in the subnet | Built-in routing |

An NSG rule that allows outbound traffic does **not** give a private subnet a route to the internet. You still need a NAT gateway, firewall or another outbound method.

### Always manual

- Resource group, VNet, subnet and NSG
- Outbound access (NAT gateway and its public IP)
- Entra users, groups and licences
- Application group assignment
- VM sign-in roles
- Single sign-on settings
- MFA and Conditional Access
- Monitoring, backup, profiles and budgets

To check what exists in your own lab: open the resource group, then select **Show hidden types**.

## 4. Networking

- **VNet:** your private network in Azure.
- **Subnet:** a section of the VNet for the session hosts.
- **NSG:** allow and deny rules for traffic.
- **NAT gateway:** gives private VMs outbound internet access without accepting inbound connections.

Session hosts need outbound TCP 443 to the required AVD, Entra ID and Windows services. In a locked-down network, use Microsoft's published required-URL list and the `WindowsVirtualDesktop` service tag.

## 5. RDP properties and data protection

| Setting | To block | RDP property |
|---|---|---|
| Clipboard | Copy and paste between devices | `redirectclipboard:i:0` |
| Drives | Local drives appearing in the session | `drivestoredirect:s:` (empty) |
| Printers | Local printing | `redirectprinters:i:0` |

These settings apply to the whole host pool. If two departments need different rules, use separate host pools.

They reduce data leaving the session, but they are **not complete data loss prevention**. A user can still photograph the screen, or send data by email or web upload if those are allowed.

## 6. Installing applications

| Method | How it works | Good for | Watch out for |
|---|---|---|---|
| Manual install | Install on each host | Quick tests only | Hosts drift apart |
| Custom image | Build one VM, generalise it with Sysprep, store it in Azure Compute Gallery, deploy hosts from it | Core apps everyone needs | Rebuild the image to update |
| Microsoft Intune | Push apps to managed hosts | Central deployment and updates | On multi-session, install per device |
| App Attach | Attach packaged apps from a file share to user sessions | Apps for certain users only | Needs supported packaging and storage |

**Example:** put Microsoft 365 Apps in the image, deploy a common tool with Intune, and deliver a finance-only app with App Attach.

**Lab status:** only a manual install (7-Zip on one host) was done.

## 7. User profiles

In a pooled host pool, a user can land on a different VM each time. Without profile management, their settings and files may not follow them.

**FSLogix** stores each user's profile in a container on shared storage, such as Azure Files, and attaches it at sign-in. It is recommended for production pooled pools. **It was not configured in this lab.**

## 8. Troubleshooting

### General method

1. **Who** is affected: one user, one host, or everyone?
2. **Which stage** fails: feed, connection, or Windows sign-in?
3. **What changed** recently?
4. Read the evidence, fix one thing, then test again.

| Symptom | Check first |
|---|---|
| User sees no desktop | Application group assignment, workspace registration, correct account |
| Sees desktop, cannot sign in | VM sign-in role, then SSO, MFA and Conditional Access, sign-in logs, Entra join state |
| Session host Unavailable | VM running, agent and Boot Loader services, health checks, registration, outbound access, Event Viewer |
| VM created but not in the pool | DSC extension status, registration key validity, outbound access |
| "No resources available" | Hosts running, drain mode, session limits |
| Slow session | CPU, memory, disk, number of sessions, user network delay |
| Second password prompt | SSO settings |

## 9. Monitoring

| Tool | What it tells you |
|---|---|
| Session hosts page | Health, status, session count |
| VM metrics | CPU, memory, disk |
| Activity log | Who changed Azure resources |
| Entra sign-in logs | Why a sign-in was blocked |
| Log Analytics and AVD Insights | Connection history, errors, performance (needs setup) |
| Event Viewer on the host | Agent and Windows errors |

## 10. Security considerations

- No public IP addresses and no inbound RDP on session hosts.
- Require MFA with Conditional Access for all AVD users.
- Assign access to groups, not individuals.
- Give each role the least access it needs.
- Limit redirection where the data is sensitive.
- Keep images and session hosts patched.
- Never publish subscription IDs, tenant IDs, usernames, passwords, registration keys or client logs.

## 11. Cost considerations

| Cost item | Charged when |
|---|---|
| VM compute | The VM is allocated (running, or stopped from inside Windows) |
| OS disks | The disk exists, even if the VM is deallocated |
| NAT gateway and public IP | The resource exists, plus data processed |
| Log Analytics | Data is ingested and retained |
| Licences | Per user, separate from Azure consumption |

**Stop (deallocate)** releases compute only. To end lab charges, delete the resources.

Ways to save later: scaling plans, Start VM on Connect, depth-first balancing, correct VM size, and reservations or savings plans for steady use.

## 12. What production would add

- FSLogix profiles on Azure Files or Azure NetApp Files
- A tested image pipeline and staged updates
- Availability zones and enough spare capacity
- Conditional Access and MFA
- Scaling plan and Start VM on Connect
- Central monitoring and alerts
- Infrastructure as code (Bicep or Terraform)
- Backup and recovery plan

## References


- [Deploy Azure Virtual Desktop](https://learn.microsoft.com/en-us/azure/virtual-desktop/deploy-azure-virtual-desktop)
- [Preferred application group type](https://learn.microsoft.com/en-us/azure/virtual-desktop/preferred-application-group-type)
