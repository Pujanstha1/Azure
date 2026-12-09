# DHCP and DNS: A Guide for IT Support Engineer

> Two services quietly decide whether a computer can talk to anything else on the network. <br>**DHCP** gives devices their address. <br>**DNS** lets people use names instead of addresses. If you can reason about these two, you can solve a large share of "I can't connect" tickets.

**How to use these notes:** read a section, try the example in a lab (a Windows Server plus one Windows client is enough), then answer the "Check yourself" questions before you peek at the answers at the end.

Example network used throughout:

| Item | Value |
|---|---|
| Company domain | `contoso.local` |
| Network | `192.168.100.0/24` |
| Windows Server (DHCP + DNS + Active Directory) | `192.168.100.2` |
| A staff PC | `WORK-00002` |

---

## 0. The big picture

Before any detail, hold three pictures in your head.

| Service | Everyday analogy | Job |
|---|---|---|
| **DHCP** (Dynamic Host Configuration Protocol) | Hotel front desk handing out room keys | Gives each device an IP address for a limited stay |
| **DNS** (Domain Name System) | The contacts list in your phone | Turns a name into an IP address |
| **AD** (Active Directory) | The staff directory | Knows which computers and users belong to the company |

```mermaid
flowchart LR
    A[New laptop plugged in] -->|1. asks for an address| B[DHCP server]
    B -->|2. gives IP + DNS server| A
    A -->|3. where is WORK-00002?| C[DNS server]
    C -->|4. it is 192.168.100.5| A
    A -->|5. connects| D[WORK-00002]
```

**Rule of thumb you will use for the rest of your career:**

- A device has the wrong or no address: think **DHCP**.
- The address is fine but the *name* does not work: think **DNS**.

---

# PART 1: DHCP

## 1.1 The problem DHCP solves

Every device on a network needs an **IP address**, for example `192.168.100.57`. You could type one into each device by hand (a **static IP**). That works for 5 devices. For 500 it is slow, and one typo that duplicates an address knocks two devices offline.

DHCP automates it. A device joins, asks "who am I?", and the DHCP server answers "you are `.57`, for the next 8 hours."

### What the conversation looks like (DORA)

```mermaid
sequenceDiagram
    participant PC as New PC
    participant S as DHCP server
    PC->>S: Discover (is anyone a DHCP server?)
    S->>PC: Offer (you can have 192.168.100.57)
    PC->>S: Request (I'll take it)
    S->>PC: Acknowledge (yours for 8 hours)
```

**Diagnostic gift:** if a PC shows an address starting with `169.254.`, it asked and nobody answered. Windows gave itself a fallback address. Think: DHCP server down, cable unplugged, wrong VLAN.

---

## 1.2 Finding your way around the DHCP console

Open **DHCP** from Windows Administrative Tools. You can do this on the server itself, or from your own PC if you install the **Remote Server Administration Tools (RSAT)**. Same tool, same data.

```
DHCP
└── server.contoso.local
    ├── IPv4
    │   └── Scope [192.168.100.0] Office network
    │       ├── Address Pool        (the range being handed out)
    │       ├── Address Leases      (who currently holds what)
    │       ├── Reservations        (devices with fixed addresses)
    │       └── Scope Options       (extra info given to clients, e.g. DNS server)
    └── IPv6   (works the same way; ignore it while learning)
```

---

## 1.3 Scopes: the range the server may hand out

A **scope** is the block of addresses a DHCP server is allowed to give away. Think of a looking glass: only what you see inside the circle is on offer.

**Example.** You create a scope called "Office network":

| Setting | Value |
|---|---|
| Start address | `192.168.100.1` |
| End address | `192.168.100.200` |

The server can now give out any address from `.1` to `.200`. Nothing else on that network is its to give.

**Why create more than one scope?** Organisation and tracking.

| Scope | Range | Belongs to |
|---|---|---|
| Head office | `192.168.100.1 - .200` | Office staff |
| Warehouse | `192.168.110.1 - .200` | Warehouse PCs and scanners |
| Guest Wi-Fi | `192.168.120.1 - .200` | Visitors |

Now when a ticket says "the device at `192.168.110.34` is misbehaving," you instantly know it is in the warehouse.

---

## 1.4 Leases: renting an address, not owning it

A **lease** is how long a device may keep its address before it must renew. **Analogy:** a library book. You borrow it for a fixed time, then renew it or it goes back on the shelf for someone else.

- A client usually starts trying to renew about halfway through the lease, so active devices keep the same address.
- A device that vanishes (the laptop left in a taxi) simply stops renewing, and its address returns to the pool.

Open **Address Leases** and you will see two kinds of entries. Learn to tell them apart on sight.

| | Dynamic lease | Reservation lease |
|---|---|---|
| Assigned how | From the pool, whatever is free | Fixed for one specific device |
| Marked as | Plain entry | Labelled **Reservation** |
| Safe to delete? | Yes, when troubleshooting (ask first if unsure) | **No.** Only if your task is to remove it or you were told to |

### Why deleting a dynamic lease is safe

The device just asks again and receives a new address. Nothing is lost.

### Why deleting a reservation is risky

Imagine the reception printer is reserved at `.21` and everyone prints to `.21`. Delete the reservation and the printer may come back as `.87`. Suddenly nobody can print and the phones start ringing.

**Worked example.** A user's PC cannot reach the network. In *Address Leases* you find three entries with the same computer name, all dynamic, with different addresses. You right-click and delete the old two. On the PC you run `ipconfig /release`, then `ipconfig /renew`, and it picks up a clean lease. You asked a colleague first, as a beginner should.

---

## 1.5 MAC addresses: how the server recognises a device

A **MAC address** (Media Access Control address) is a hardware ID built into a network adapter. It looks like `AA-BB-CC-11-22-33` and is meant to be unique worldwide. Anything with a network connection has one: laptops, phones, printers, tablets, IP cameras, door controllers.

**Finding it:**

| Device | How |
|---|---|
| Windows PC | Run `ipconfig /all`, look for **Physical Address** under the correct adapter |
| Printer | Print the configuration or status page |
| IP camera | Label on the device, or its admin web page |
| Phone | Wi-Fi settings, "About" or "Network" screen |

Tip: a PC with both Ethernet and Wi-Fi has **two** MAC addresses. Make sure you copy the one for the adapter that will actually be used.

---

## 1.6 Reservations: "this device always gets this address"

A **reservation** tells the server: when the device with *this* MAC address asks for an address, always give it *this* IP.

**Compare it with a static IP:**

| | Static IP | DHCP reservation |
|---|---|---|
| Configured where | On the device itself | On the DHCP server |
| Device setting | Manual | Still "obtain automatically" |
| Tracking | Scattered across many devices | One central list |
| Changing it later | Visit every device | Edit one entry |
| Risk | Typos can clash with the pool | Server already knows it is taken |

**Trade-off:** a reservation depends on the DHCP server being up when the device starts. A static IP works even if DHCP is down. For most office printers and cameras, central control wins, which is why reservations are the modern habit.

### Step-by-step: reserve an address for a printer

Say the printer's MAC is `2C-9E-FC-1E-7D-84` (an example value).

1. In the DHCP console expand the scope, right-click **Reservations**, choose **New Reservation**.
2. **Reservation name:** `PRN-Reception-01`
3. **IP address:** pick one that is inside the scope **and not already used**. Check the existing reservations first. If `.15` is taken, you cannot use `.15`. Choose `192.168.100.20`.
4. **MAC address:** type it with **no dashes and no spaces**: `2C9EFC1E7D84`
5. **Description:** `HP LaserJet, reception, level 1`
6. **Supported types:** leave as **Both**.
7. Click **Add**, then **Close**.
8. Click the **Reservations** folder and confirm the printer is listed with `192.168.100.20`.

The moment that printer connects, the server recognises its MAC and gives it `.20`. Every time.

### Plan your address "neighbourhoods"

Do not pick numbers at random. Give each device type its own street:

| Range | Used for | Examples |
|---|---|---|
| `.1 - .9` | Network gear | Router `.1`, server `.2` |
| `.10 - .19` | Spare / servers | |
| `.20 - .29` | Printers | Reception `.20`, Accounts `.21` |
| `.30 - .49` | IP cameras | Corridor 1 `.30`, Car park `.31` |
| `.50 - .200` | Dynamic pool for PCs and phones | |

**Worked example: add a second printer.** Name `PRN-Accounts-01`, IP `.21` (next number in the printer block), its own MAC, description "Accounts office". You did not create a new scope; you simply followed a naming habit so any address tells you its device type at a glance.

**Worked example: add a camera.** Name `CAM-Corridor-01`, IP `.30`, the camera's MAC, description "Corridor 1, ground floor".

> Tip: a number written down in a spreadsheet beats a number remembered. Keep your plan somewhere shared.

---

## 1.7 DHCP troubleshooting

| Symptom | Likely cause | First move |
|---|---|---|
| PC shows `169.254.x.x` | Cannot reach a DHCP server | Check cable or Wi-Fi, confirm the DHCP service is running, then `ipconfig /renew` |
| Printer address keeps changing | No reservation | Create one using the printer's MAC |
| Two devices clash on one address | A hand-typed static IP inside the pool | Find the culprit, convert it to a reservation |
| "No addresses available" | Pool too small or leases too long | Enlarge the scope or shorten the lease |
| PC has several stale leases and drops off the network | Lease clutter | Delete the **dynamic** leases only, then release and renew on the PC |

### Check yourself (DHCP)

1. What is the difference between a scope and a lease?
2. A PC has `169.254.12.7`. What does that tell you?
3. You see two entries for `ACCT-PC-04` in Address Leases. One is labelled Reservation. Which can you delete?
4. Why do we type a MAC address without dashes in the reservation form?
5. Why is a reservation better than a static IP for a printer in a 300-person company?

---

# PART 2: DNS

## 2.1 The problem DNS solves

People remember names. Computers need numbers. DNS translates.

**See it yourself:**

1. Open `google.com` in a browser. It loads.
2. In Command Prompt run `ping google.com`. You get a reply showing Google's IP address, something like `142.250.x.x`.
3. Type `https://` followed by that IP into the browser. Google still loads (your browser may warn about the certificate, because you skipped the name).

Lesson: the name was just a convenience. The real destination was always the number. DNS did the lookup so you did not have to.

This works on the whole internet, and exactly the same idea works inside a company for names like `WORK-00002`.

---

## 2.2 Which DNS server is my computer asking?

Run:

```
ipconfig /all
```

Read these two lines:

| Line | Meaning |
|---|---|
| **DNS Servers** | The server(s) your PC asks to translate names |
| **DNS Suffix Search List** | The domain appended to short names. With `contoso.local`, typing `WORK-00002` becomes `WORK-00002.contoso.local` |

At home, the DNS server is usually your router or your internet provider's server. At work, it should be the company's own DNS server, usually the Windows Server that is also the domain controller.

---

## 2.3 Changing the DNS server (and when not to)

On Windows: **Settings → Network adapter options → right-click the adapter → Properties → Internet Protocol Version 4 (TCP/IPv4) → Properties → "Use the following DNS server addresses"**.

You could enter Google's public DNS: preferred `8.8.8.8`, alternate `8.8.4.4`. Your PC would then ask Google to translate `youtube.com` and friends.

**Use this only as a quick test** ("is my usual DNS server the problem?"), then put it back.

**Warning for work PCs.** A company PC that only knows `8.8.8.8` can still browse the internet but will fail to find the domain controller, file shares and internal names. Google's DNS has never heard of `contoso.local`. On a domain-joined PC, DNS must point at the company's own DNS servers.

---

## 2.4 DNS inside a company

Your own DNS server keeps a list of your own computers. Here is the proof it matters.

**Example.** From the server, open File Explorer and type:

```
\\WORK-00002\c$
```

| Part | Meaning |
|---|---|
| `\\` | "This is a network path" (a UNC path) |
| `WORK-00002` | The computer name |
| `c$` | The hidden **administrative share** of the C: drive. The `$` hides it. You need admin rights to open it |

It opens. That worked because DNS translated `WORK-00002` into an address. If DNS were broken you would have to type the address yourself:

```
\\192.168.100.5\c$
```

Same result, but you had to *know* that address. With 1,000 computers, nobody can. That is the whole point of DNS.

The same goes for Remote Desktop (RDP): you connect to `WORK-00002`, or fall back to its IP if DNS is down. (RDP must be enabled on the target PC.)

**Division of labour inside the company:**

| Question | Answered by |
|---|---|
| "Does this computer belong to us?" | Active Directory |
| "What is its address right now?" | DNS |
| "What address did it get?" | DHCP |

---

## 2.5 Zones and records

DNS data lives in **zones**, and zones hold **records**.

- **Forward lookup zone:** name → IP. ("Where is WORK-00002?")
- **A record** (Address record): one row in that table, e.g. `WORK-00002 → 192.168.100.5`.

Open the **DNS** console, expand **Forward Lookup Zones**, click `contoso.local`, and you will see rows like:

| Name | Type | Data |
|---|---|---|
| `work-00002` | Host (A) | `192.168.100.5` |
| `work-00003` | Host (A) | `192.168.100.6` |
| `srv-files` | Host (A) | `192.168.100.10` |

Double-click a record to see its properties, including the IP it points to and a timestamp.

### Where do A records come from?

| Device type | How its record appears |
|---|---|
| PC or server **joined to the domain** | **Automatically.** Join it and its record is created for you |
| Printer, camera, anything not joined | **By hand.** You must add it |

---

## 2.6 Add an A record by hand (network printer)

**Scenario:** a network printer has a hard-coded address of `192.168.100.25`. Staff want to print to a name.

1. Print the printer's status page and confirm the address.
2. In the DNS console right-click `contoso.local` under Forward Lookup Zones → **New Host (A or AAAA)...**
3. **Name:** `PRN-Reception-01`
4. **IP address:** `192.168.100.25`
5. Leave **Create associated pointer (PTR) record** ticked.
6. Click **Add Host**. You should get a success message.

**Naming rules.** No spaces. A name like `network printer` is rejected. Stick to letters, numbers and hyphens.

Now staff can use `\\PRN-Reception-01` instead of memorising `.25`.

**Best of both worlds:** give that printer a **DHCP reservation** (fixed address, controlled centrally) *and* a **DNS A record** (friendly name). If the address ever changes, update one record and nobody has to reconfigure anything.

**The same idea on the public internet.** If you buy `mynewsite.com`, you log into your domain provider's DNS settings and add an A record pointing the name to your web server's IP. Same record, same concept, bigger network.

---

## 2.7 Finding one record among thousands

A real company's zone can hold thousands of records. In the DNS console:

**Right-click the zone → View → Filter → Names start with... → type `work-00002` → OK.** If the list does not change, right-click and **Refresh**.

**Beginner trap:** the filter stays on. When you finish, **untick the filter and refresh**, or you will think records are missing.

---

## 2.8 The classic fault: duplicate or stale records

**How it happens.** A laptop is plugged into the network cable and registers as `192.168.100.40`. Later it is used on Wi-Fi and gets `192.168.100.77`. DNS now holds two A records for the same name and answers inconsistently. Result: sometimes you reach the laptop, sometimes you do not.

```mermaid
flowchart TD
    A[Can't reach PC by name] --> B{ping IP works?}
    B -- No --> C[Network or device problem]
    B -- Yes --> D[DNS problem]
    D --> E[Find the record in the zone]
    E --> F{Two records for the same name?}
    F -- Yes --> G[Delete the one with the OLDEST timestamp]
    F -- No --> H[Check IP is correct, fix it]
    G --> I[On the PC: ipconfig /flushdns]
    H --> I
    I --> J[Wait, then retest by name]
```

**The fix, step by step:**

1. Filter the zone for the hostname.
2. Compare the **timestamp** column. Delete the record with the **oldest** timestamp. (Deleting both is also fine; the correct one re-creates itself.)
3. On the affected PC run `ipconfig /flushdns`. That clears the PC's local memory of the old answer.
4. Wait. The fresh record can take **15 to 30 minutes** to reappear. Refresh the console to check.
5. Retest: `ping WORK-00002` or `\\WORK-00002\c$`.

To speed things up, run `ipconfig /registerdns` on the PC. It makes the PC re-register its record right away.

---

## 2.9 Reverse lookup zones and PTR records

The mirror image of a forward lookup.

| Direction | Question | Record type |
|---|---|---|
| Forward | "What is the IP for `WORK-00002`?" | **A** |
| Reverse | "Which name belongs to `192.168.100.5`?" | **PTR** (pointer) |

You may see old PTR records pointing at machines that no longer exist. That is normal clutter. The tick-box in section 2.6 is what created a PTR for the printer.

**Where to spend your time as a beginner:** the **forward** zone for your own domain. Reverse zones matter when you only have an IP, for example in logs or security alerts.

---

## 2.10 DNS troubleshooting

| Symptom | Likely cause | Try |
|---|---|---|
| `ping name` fails, `ping IP` works | DNS record missing, wrong or duplicated | Check the zone, fix, flush |
| Internal names fail, internet works | PC is pointed at public DNS only | Set DNS to the company servers |
| Name works for some users, not others | Stale local cache | `ipconfig /flushdns` on the affected PCs |
| Name points to an old address | Stale A record | Correct it or delete it and let it re-register |
| New printer cannot be reached by name | No A record (not domain joined) | Add it manually |

**The golden pair:**

- `ping <name>` fails but `ping <IP>` works → **DNS problem**.
- Both fail → **network or device problem**.

---

### Worked ticket: "I can't open the share on WORK-00002"

1. Ask the user to run `ping WORK-00002`. It says the host could not be found.
2. Run `ping 192.168.100.5`. It replies. The PC is up, so suspect DNS.
3. On the server: DNS → Forward Lookup Zones → `contoso.local` → filter on `work-00002`.
4. Two A records: `.40` (old timestamp, from the cable) and `.77` (new, Wi-Fi). Delete `.40`.
5. On the user's PC: `ipconfig /flushdns`. Retest after a few minutes.
6. `\\WORK-00002\c$` opens. Ticket note: "Removed stale duplicate A record, flushed DNS cache, confirmed access by name."

### Check yourself (DNS)

1. In one sentence, what does DNS do?
2. What is the difference between an A record and a PTR record?
3. `ping server01` fails. `ping 192.168.100.10` works. Where do you look first?
4. Why does `8.8.8.8` as the only DNS server break a domain-joined PC?
5. You delete a duplicate record and the user still cannot connect. What command do you run on their PC?
6. Why must a host name not contain a space?

---

# PART 3: Putting it all together

### Scenario A: a new employee's laptop

```text
1. Laptop is plugged in      → DHCP gives it 192.168.100.57 and the DNS server's address
2. Laptop is joined to domain → it finds the domain controller using DNS
3. Computer account created   → appears in Active Directory Users and Computers
4. A record appears in DNS    → WORK-00057 = 192.168.100.57
5. You, from your desk        → open \\WORK-00057\c$ or RDP by NAME, no IP needed
```

### Scenario B: a new office printer

```text
1. Print the config page      → note the MAC address and current IP
2. DHCP reservation           → fixed IP, tied to the MAC
3. DNS A record (manual)      → PRN-Level2-01 → that IP (tick the PTR box)
4. Tell users                 → \\PRN-Level2-01
5. Document it                → add the name, MAC, IP and location to your list
```

---

## Commands cheat sheet

| Command | What it does | Use it when |
|---|---|---|
| `ipconfig /all` | Shows IP, MAC (Physical Address), DNS servers, suffix, DHCP server, lease times | Start of nearly every network ticket |
| `ping <name>` | Tests name resolution and connectivity | "Is DNS working?" |
| `ping <IP>` | Tests connectivity without DNS | Separating DNS faults from network faults |
| `ipconfig /release` then `/renew` | Drop and request a new DHCP lease | After removing a stale lease |
| `ipconfig /flushdns` | Clears the PC's DNS memory | After changing or deleting a record |
| `ipconfig /registerdns` | Forces the PC to re-register its record | After a record was deleted |
| `nslookup <name>` | Asks the DNS server directly and shows the answer | To see what the server really holds |

---

## Rules of thumb

**Do**

- Name and describe every reservation and record properly.
- Check an address is free before you reserve it.
- Keep device types in their own ranges.
- Delete the *older* duplicate, then flush.
- Ask a colleague when unsure.

**Don't**

- Delete a reservation unless you have been asked to.
- Put dashes or spaces in the MAC field.
- Put spaces in DNS host names.
- Panic if a record takes 15 to 30 minutes to return.
- Forget to remove the DNS console filter.

---

## Glossary

| Term | Plain meaning |
|---|---|
| IP address | A device's network address, e.g. `192.168.100.20` |
| DHCP | Service that hands out addresses automatically |
| Scope | The range of addresses a DHCP server may give out |
| Address pool | The start-to-end range inside a scope |
| Lease | How long a device may keep its address |
| Reservation | A fixed address tied to one device's MAC |
| MAC address | Hardware ID of a network adapter |
| Static IP | An address typed by hand on the device |
| DNS | Service that translates names to addresses |
| Zone | A container of DNS records for a domain |
| Forward lookup | Name → IP |
| Reverse lookup | IP → name |
| A record | One name → IP row |
| PTR record | One IP → name row |
| DNS cache | A PC's short-term memory of DNS answers |
| RSAT | Tools to manage servers from a normal PC |
| UNC path | Network path like `\\computer\share` |
| RDP | Remote Desktop Protocol, for controlling a PC remotely |

---

## Hands-on practice

1. **Make two reservations** for imaginary printers at `.20` and `.21`. Check they show under *Reservations*.
2. **Spot the difference** in *Address Leases* between a reservation and a dynamic lease.
3. **Break DNS on purpose:** delete the A record of a lab PC. Try `\\PCNAME\c$` (it should fail), then `ipconfig /registerdns` and `ipconfig /flushdns` on the PC. Watch the name work again.
4. **By name and by IP:** open the same share both ways. Write down what each result proves.
5. **Manual A record:** add `PRN-TEST-01` at an unused address with the PTR box ticked, then find its entry in the reverse zone.
6. **Break the naming rule:** try a host name containing a space and note the error.
7. **Stretch:** run `nslookup` for the PC name and compare the answer with `ipconfig /all` on the PC.

---

## Answer key

**DHCP**

1. A scope is the range of addresses available. A lease is one device's temporary right to one address from that range.
2. It could not get an address from DHCP and gave itself a fallback. Check the cable, the DHCP service and the network path.
3. The dynamic one. Leave the reservation alone.
4. The form expects the bare 12 characters. Extra characters make it invalid or fail to match.
5. One central list, easy to change, no walking to each device, and the server knows the address is taken.

**DNS**

1. It translates names into IP addresses so people do not have to remember numbers.
2. An A record maps a name to an IP. A PTR record maps an IP back to a name.
3. DNS: check the zone for a missing, wrong or duplicate record.
4. Public DNS knows nothing about your private domain, so the PC cannot find the domain controller or internal names.
5. `ipconfig /flushdns`, and wait for the new record to appear.
6. Spaces are not valid in host names, so the record is rejected.
