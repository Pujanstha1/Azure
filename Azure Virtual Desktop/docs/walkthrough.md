# Lab walkthrough

[← Back to project overview](../README.md)

Identifiers and email addresses in the screenshots are blacked out.

## 1. Budget alert

I set a monthly budget first: **USD 50**, with alerts at 50% and 80%. A budget warns about spend but does not stop it.

<img src="../images/01-budget.png" alt="Budget with alerts" width="90%">


## 2. Resource group

`rg-austech-avd-lab-001` in Australia East, tagged `project=avd-lab` and `environment=lab`.

<img src="../images/02-resource-group.png" alt="Resource group review" width="70%">

## 3. Network security group

`nsg-avd-hosts` with **no custom inbound rules**. The default rules deny inbound traffic from the internet.

<img src="../images/03-nsg.png" alt="NSG review" width="70%">

## 4. Virtual network

`vnet-austec-avd-aue` (10.0.0.0/16) with a private subnet `snet-avd-hosts` (10.0.0.0/24) linked to the NSG. Bastion, Firewall and DDoS Protection were left off to control cost.

*The VNet name is missing an "h" (`austec`). I left it as deployed.*

![VNet review](../images/04-vnet.png)

![Subnet with NSG attached](../images/05-subnet.png)

## 5. Resource provider

Registered `Microsoft.DesktopVirtualization` on the subscription.

![Resource provider registering](../images/06-provider.png)

## 6. Users and groups

Two test users (`finance1`, `support1`) and two security groups (`grp-avd-finance`, `grp-avd-itsupport`). Access is granted to groups, not individuals.

![Test users](../images/07-users.png)

![Creating a security group](../images/08-group.png)

## 7. Host pool

`hp-austech-avd-aue`: pooled, depth-first, maximum 2 sessions per host, standard management.

![Host pool review](../images/10-hostpool-review.png)

![Deployment complete](../images/11-hostpool-deployed.png)

## 8. NAT gateway

The subnet is private, so session hosts need an explicit outbound route. `nat-avd-aue` (StandardV2) with public IP `pip-nat-avd-aue` provides it without allowing inbound connections.

<img src="../images/12-nat-gateway.png" alt="NAT gateway review" width="70%">

## 9. Session hosts

| Setting | Value |
|---|---|
| Names | `avdaus-0`, `avdaus-1` |
| Image | Windows 11 Enterprise multi-session, 25H2 |
| Size | Standard D2as v5 |
| OS disk | 128 GB Standard SSD |
| Join type | Microsoft Entra ID |
| Security type | Standard |
| Public inbound ports | None |

Azure creates each VM, NIC and disk, joins it to Entra ID, then installs the AVD agent and boot loader to register it.

![Session host settings](../images/13-vm-review.png)

![Two machines can connect](../images/14-hostpool-overview.png)

![Both hosts Available](../images/15-hosts-available.png)

## 10. Application group and workspace

Both groups were assigned to `hp-austech-avd-aue-DAG`, which the portal created with the host pool. I then created `ws-austech-avd` and registered the application group.

![Group assignments](../images/16-assignments.png)

![Adding the application group](../images/17-workspace-add.png)

![Workspace review](../images/19-workspace-review.png)

## 11. VM sign-in roles

Seeing a desktop and signing in to it are separate permissions. The intended design, assigned at resource group scope:

| Group | Role |
|---|---|
| `grp-avd-finance` | Virtual Machine User Login |
| `grp-avd-itsupport` | Virtual Machine Administrator Login |

My first attempt, shown below, had two mistakes. See [Incident 1](#incident-1-sign-in-failed).

![Access control](../images/20-iam.png)

![First attempt: wrong role, Eligible](../images/23-role-finance-first-attempt.png)

![First attempt: Eligible](../images/24-role-it-first-attempt.png)

![Role assignments after the first attempt](../images/25-roles-first-attempt.png)

## 12. Single sign-on

Two settings: Entra authentication for remote desktop on **Windows Cloud Login** in the tenant, and Entra single sign-on in the host pool RDP properties.

![Remote connection configuration](../images/26-remote-connection.png)

![Windows Cloud Login enabled](../images/27-cloud-login.png)

![Host pool SSO setting](../images/28-sso-rdp.png)

## 13. Connect and validate

Connected through `windows.cloud.microsoft`. Inside the session, `whoami`, `hostname` and `dsregcmd /status` confirm the user, the host and the Entra join.

![Windows App in the browser](../images/29-windows-app.png)

![Session desktop](../images/30-desktop.png)

![finance1 on avdaus-0](../images/31-finance-session.png)

![finance1 command checks](../images/32-finance-checks.png)

## Incident 1: sign-in failed

**Symptom:** the desktop was listed, but sign-in failed with a username or password message.

![Sign-in failed](../images/33-signin-failed.png)

**Cause:** the VM sign-in roles were not in effect. My screenshots of the first attempt show:

- Finance was given **Virtual Machine *Local* User Login**, a role for Azure Arc servers, instead of **Virtual Machine User Login**.
- Both assignments were **Eligible** (Privileged Identity Management). An eligible role grants nothing until it is activated.

**Fix:** assigned the sign-in roles to the groups on the resource group. Sign-in worked after about 5 minutes.

**Lesson:** check the exact role name, the assignment type (**Active** or Eligible) and the scope.

![support1 signed in after the fix](../images/34-support-checks.png)

## 14. Load balancing: depth-first

With a limit of 2, both users landed on `avdaus-0` and `avdaus-1` stayed empty.

![Host pool with an active session](../images/35-sessions-overview.png)

![Two sessions on one host](../images/36-depth-first.png)

## 15. Load balancing: breadth-first

After signing both users out, I switched to breadth-first. Each host then took one session.

![Changing the algorithm](../images/37-breadth-setting.png)

![One session per host](../images/38-breadth-result.png)

## 16. RDP device redirection

Clipboard, drive, printer and USB redirection are set to off. COM port redirection is still on and would be the next item to tighten.

These settings apply to the whole host pool. They reduce data leaving the session but are not full data loss prevention: screenshots by phone, email and web upload remain possible. A copy and paste test was not captured.

![Device redirection settings](../images/39-rdp-redirection.png)

## 17. Application install with drain mode

I turned drain mode on for one host `avdaus-1` to steer the new session to the other, then installed 7-Zip for all users with admin account `support1`:


![Turning drain mode on](../images/40-drain-mode.png)

![avdaus-0 draining, session on avdaus-1](../images/43-drain-avdaus0.png)
I logged into the session host VM `audaus-1` with `IT Support` group member as they have `Administration Privilage` so I could install an application (7-Zip in this example).<br> After the installation, I will connect to this session host with `Finance` user to see if the `7-Zip` application is available for end user.
![support1 on avdaus-1](../images/41-support-hostname.png)

- Here, we can see that the `7-Zip` app is successfully installed.
![7-Zip installed](../images/42-7zip-installed.png)


Now, I will log in to the session host using the `Finance` user and as the `avdaus-0` session host is on `Drain Mode ON`, the user sessions are directed towards next available session host i.e, `avdaus-1` which is what we want for this example. <br> Upon runnning
```
whoami
hostname
```
we can see the user and the host. <br>We can also see the `7-Zip` app here in Start Menu meaning that the app installed by `IT Group` in this session host is avaible for all the users that run in this host VM.
![finance1 sees 7-Zip on avdaus-1](../images/44-7zip-finance.png)

7-Zip was verified on `avdaus-1` only.<br> At scale, we would use a `custom image`, `Intune` or `App Attach` so hosts do not drift apart.

## 18. Monitoring

Checked CPU and available memory in VM metrics. 

![CPU and memory metrics](../images/45-metrics.png)

Reviewed role assignments and VM starts in the activity log.

![Activity log](../images/46-activity-log.png)

---

## Incident 2: Stopped Boot Loader (deliberate test)

I stopped the boot loader on `avdaus-0` using **Run command**:<br>
Go to `Virtual Machine` > `avdaus-0` > `Operations` > `Run Command` > Select `RunPowerShellScript` to execute a PowerShell Script

```powershell
Stop-Service RDAgentBootLoader -Force
```

![Run command](../images/47-run-command.png)

After the command runs, wait for about 5 minutes and check in `Host Pool`, in the Dashboard, we can see:
<img src="../images/48-one-cannot-connect.png" alt="One host can't connect" width="70%">

We can go in the `Session hosts` and also see the status of the hosts.

![avdaus-0 Unavailable](../images/49-host-unavailable.png)

To check the status of the VM, again <br>Go to `Virtual Machine` > `avdaus-0` > `Operations` > `Run Command` > Select `RunPowerShellScript` to execute a PowerShell Script and run<br> `Get-Service RDAgentBootLoader` <br> this reported **Stopped** while the VM was still **Running**. The fix, run:

```powershell
Start-Service RDAgentBootLoader
```
and wait for the about 5 minutes

![Starting the service](../images/50-start-service.png)

now we can refresh the page and see that both the VMs Health State shows `Available`
![Both hosts Available again](../images/51-host-recovered.png)

**Lesson:** a running VM is not the same as a healthy session host.
