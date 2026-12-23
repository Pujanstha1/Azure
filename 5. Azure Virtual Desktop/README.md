# Azure Virtual Desktop lab: Pooled host pool

<img src="images/W365_AVD.svg" alt="Azure Logo" width="80%">

This project provides a practical guide to **Azure Virtual Desktop (AVD)**, Microsoft's cloud-based desktop and application virtualisation service. It enables organisations to securely deliver Windows desktops and applications to users from anywhere, using Azure infrastructure.

The project covers AVD architecture, host pools, session hosts, application groups, workspaces, networking, identity management, security, monitoring, and cost optimisation.

### Key Use Cases
- **Remote Work:** Provide employees with secure access to corporate desktops from anywhere.
- **Hybrid Workforce:** Support employees working across office and remote environments.
- **Application Virtualisation:** Deliver specific Windows applications without requiring full desktop access.
- **Bring Your Own Device (BYOD):** Allow users to access corporate resources from personal devices.
- **Business Continuity:** Maintain desktop and application availability during disruptions.
- **Development and Testing:** Provide isolated, scalable environments for developers and testers.
- **Centralised IT Management:** Simplify desktop deployment, maintenance, security, and administration.

**Goal:** Build practical knowledge of Azure Virtual Desktop by exploring its architecture, implementation, configuration, security, and real-world deployment scenarios.<br>


This is a hands-on lab in which I built, secured, tested and troubleshot an Azure Virtual Desktop (AVD) environment for **Austech Solutions**, a fictional company.

- **[Step-by-step walkthrough with screenshots](docs/walkthrough.md)** 
- **[Concepts and design notes](docs/concepts.md)**

## Skills shown

Azure Virtual Desktop · Microsoft Entra ID · Azure RBAC · virtual networking (VNet, NSG, NAT gateway) · Windows 11 multi-session · PowerShell · monitoring · troubleshooting · cost control

## Architecture

![Architectue](<images/Azure Virtual Desktop Connection Flow.png>)

Session hosts have no inbound RDP from the internet. They connect outbound to the AVD service.

## What I built

| Area | Configuration |
|---|---|
| Region | Australia East |
| Host pool | `hp-austech-avd-aue`, Pooled |
| Session hosts | 2 × Standard D2as v5, Windows 11 multi-session 25H2, Entra joined |
| Publishing | Desktop application group and `ws-austech-avd` workspace |
| Access | Entra security groups, VM login roles, single sign-on |
| Data controls | Clipboard, drive, printer and USB redirection off |
| Cost control | USD 50 monthly budget alert |

## Test results

| Test | Result |
|---|---|
| Both session hosts register |  Available |
| Finance and IT users sign in |  Connected |
| Depth-first load balancing |  2 sessions on one host, 0 on the other |
| Breadth-first load balancing | 1 session on each host |
| Drain mode and 7-Zip install |  Verified on `avdaus-1` |
| Boot loader failure and recovery |  Unavailable, then Available |
| Clipboard blocking (copy and paste test) |  Configured |

## Troubleshooting highlight

A user could see the desktop but could not sign in. The first role assignments were **Eligible** rather than active, and Finance had been given the Arc role *Virtual Machine Local User Login*. Assigning the sign-in roles fixed it. [Read the incident](docs/walkthrough.md#incident-1-sign-in-failed).

## Not covered yet

FSLogix profiles, Conditional Access and MFA, Log Analytics and AVD Insights, custom images, scaling plans, and infrastructure as code (Bicep or Terraform).
