# LabDrop

Send files, code, images or text from one Windows computer to other computers on the **same network**, with **no internet, no login, no sign-up and no app account**.

The receiving computer sees one small popup, **"Accept from Ashish?"**. One click on **Accept** and the file lands in its **Downloads** folder.

Made for a college lab (30-35 computers) but it works at home too, for example two computers on the same WiFi.

---

## What you need

| Requirement | Details |
|---|---|
| Windows | Windows 10 or 11 |
| Python 3 | Install from python.org and tick **"Add python.exe to PATH"**. Nothing else to install, no `pip` packages. |
| Network | All computers on the same network (LAN cable or the same WiFi). Internet is **not** needed. |

> Not sure if Python is installed? Press `Win + R`, type `cmd`, press Enter, type `python --version`.

---

## Install (once per computer, no terminal)

1. Get this repo onto the computer: on GitHub click **Code → Download ZIP**, then right-click the ZIP and **Extract All**. Or copy the folder from a pen drive.
2. Open the extracted folder and **double-click `install.bat`**.
3. It asks two questions:
   - **Secret key**: choose any word or phrase of 8+ characters. It must be **exactly the same on every computer**. Do not share it outside your group.
   - **Your name**: this is what other computers will see in "Accept from ___?".
4. When it says **"LabDrop install ho gaya aur chalu hai"**, you are done.

From now on LabDrop starts by itself every time you log in. You never have to open it.

**If a Windows Firewall popup appears, click Allow.** (Without admin rights the installer cannot add the firewall rule itself.)

---

## Send something

**Easiest way:** drag a file (or several) and drop it on `send.bat`.
`send.bat` is in `%LOCALAPPDATA%\LabDrop` (paste that in File Explorer's address bar). Right-click it, **Send to → Desktop (create shortcut)**, and you can drop files on the Desktop shortcut.

**From a terminal:**

```
send.bat main.py                       send to every computer found
send.bat main.py photo.png             several files at once
send.bat --to PC-07 main.py            only one computer (by name)
send.bat --to 192.168.1.25 main.py     only one computer (by IP)
send.bat --text "hello, check this"    a text message (arrives as a .txt file)
```

The sender sees a result for each computer: `sent OK`, `declined`, or `failed`.

On the other computer, a popup appears: **Accept from Ashish?** Click **Accept** and the file is saved in **Downloads**. If nobody clicks within 60 seconds it is declined automatically.

---

## Troubleshooting

**"Koi computer nahi mila" (no computers found)**

1. **Is LabDrop running on the other computer?** Run `install.bat` there.
2. **Same secret key on both?** The secret is stored in `%LOCALAPPDATA%\LabDrop\secret.txt`. To change it, delete that file and run `install.bat` again.
3. **Same network?** On both, run `ipconfig`. The first three numbers of IPv4 should match (like `192.168.1.x`).
4. **Firewall?** Set the network to **Private** (Settings → Network & Internet) and allow LabDrop if Windows asks.
5. **Can the computers see each other at all?** Run `ping <other-ip>`. If it times out, the network is blocking computer-to-computer traffic (AP/client isolation, or separate VLANs). Ask the lab in-charge or use a different network.
6. **Discovery fails but ping works?** Send directly: `send.bat --to <ip> file`.

**College / lab networks:** a captive-portal login (like Fortinet) usually only blocks internet access, not computer-to-computer traffic. Still, tell your lab in-charge before installing on many computers, as some labs have policies against such programs. If the lab uses Deep Freeze or resets computers on restart, the install will be wiped on restart.

---

## Safety

- Only computers with the **same secret key** can send. A wrong key is dropped silently.
- Nothing is saved until the person clicks **Accept**.
- Received files are **only saved, never run**. Still, do not open files from people you do not trust.
- Filenames are cleaned, so a file cannot be written outside Downloads, and existing files are never overwritten (you get `name (1).ext`).
- Maximum 2 GB per send.
- **Files are not encrypted** on the network. Do not send passwords or private documents.
- **Never commit `secret.txt` to GitHub.** (It is already in `.gitignore`.) This repo contains no secret.

---

## Uninstall

Double-click `uninstall.bat`. It removes LabDrop, the auto-start entry and the firewall rules. Note that it closes all running `pythonw` programs.

---

## How it works (short)

- **Receiver** (`labdrop.py receive`) runs in the background. It listens on TCP port **5001** for files and UDP port **5002** for "who is here?" calls.
- **Sender** (`labdrop.py send`) broadcasts a signed "who is here?" message on the LAN. Every computer with the same secret replies with its name.
- The sender connects to each one. Both sides prove they know the secret using an HMAC challenge, the receiver shows the Accept popup, and on Accept the file is streamed over.

## Files in this repo

| File | Purpose |
|---|---|
| `labdrop.py` | The whole program (receiver and sender), Python standard library only |
| `install.bat` | One-time setup on each computer |
| `send.bat` | Drag-and-drop sender |
| `uninstall.bat` | Removes everything |
