"""LabDrop - lab ke PCs ke beech file/text bhejo. Na internet, na login, na sign up.
Sirf Python 3 (standard library). Windows ke liye bana hai.

Receiver (har PC par background me chalta hai):
    pythonw labdrop.py receive

Sender:
    python labdrop.py send file1 file2 ...        -> lab ke saare PC ko
    python labdrop.py send --to PC-07 file.py     -> sirf us PC ko (naam ya IP)
    python labdrop.py send --text "hello"         -> text message (file ban ke aata hai)
"""
import hashlib
import hmac
import io
import json
import os
import queue
import secrets
import socket
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))


def _read_setting(filename):
    """install.bat ye files banata hai (secret.txt, name.txt). Code me kuch badalna nahi padta."""
    try:
        with open(os.path.join(HERE, filename), encoding="utf-8-sig") as fh:
            return fh.read().strip()
    except OSError:
        return ""


# Secret HAR computer par EK JAISA hona chahiye. Jiske paas ye hai wahi file bhej sakta hai.
# Repo me secret kabhi nahi hota; install.bat isse poochh kar secret.txt me rakhta hai.
_s = _read_setting("secret.txt")
SECRET = _s.encode("utf-8") if len(_s) >= 8 else b""
# Popup me "Accept from <ye naam>?" dikhega
SENDER_NAME = _read_setting("name.txt") or os.environ.get("USERNAME") or "Unknown"
SAVE_DIR = os.path.join(os.path.expanduser("~"), "Downloads")
SHOW_FILENAMES = False  # True karo to popup me file ke naam bhi dikhenge
# ---------------------------------------------

TCP_PORT = 5001
UDP_PORT = 5002
MAX_TOTAL = 2 * 1024 ** 3  # ek baar me max 2 GB
ASK_TIMEOUT = 60  # itne second me Accept nahi dabaya to apne aap decline
CHUNK = 64 * 1024


# ---------- common helpers ----------
def sign(*parts):
    h = hmac.new(SECRET, digestmod=hashlib.sha256)
    for p in parts:
        h.update(str(p).encode("utf-8"))
        h.update(b"\x00")
    return h.hexdigest()


def canon(files):
    return json.dumps(files, sort_keys=True, separators=(",", ":"))


def wj(f, obj):
    f.write((json.dumps(obj) + "\n").encode("utf-8"))
    f.flush()


def rj(f):
    line = f.readline(65536)
    if not line.endswith(b"\n"):
        raise ValueError("bad line")
    return json.loads(line)


# ---------- receiver ----------
def safe_name(n):
    n = os.path.basename(str(n).replace("\\", "/")).strip()
    n = "".join(c for c in n if c not in '<>:"/\\|?*' and ord(c) >= 32)
    n = n.strip(" .")
    return n[:150] or "file"


def unique_path(name):
    os.makedirs(SAVE_DIR, exist_ok=True)
    base, ext = os.path.splitext(name)
    p = os.path.join(SAVE_DIR, name)
    i = 1
    while os.path.exists(p):
        p = os.path.join(SAVE_DIR, "%s (%d)%s" % (base, i, ext))
        i += 1
    return p


def udp_server():
    """Sender 'koi hai?' broadcast karta hai, ye apna naam bata deta hai."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(("", UDP_PORT))
    name = socket.gethostname()
    while True:
        try:
            data, addr = s.recvfrom(2048)
            m = json.loads(data)
            if m.get("t") == "find" and hmac.compare_digest(
                str(m.get("s")), sign("find", m.get("n"))
            ):
                reply = {"t": "here", "n": m["n"], "name": name,
                         "s": sign("here", m["n"], name)}
                s.sendto(json.dumps(reply).encode("utf-8"), addr)
        except Exception:
            time.sleep(0.05)


def tcp_server(srv, reqs):
    while True:
        try:
            conn, _ = srv.accept()
        except Exception:
            time.sleep(0.1)
            continue
        threading.Thread(target=handle, args=(conn, reqs), daemon=True).start()


def handle(conn, reqs):
    conn.settimeout(30)
    f = conn.makefile("rwb")
    try:
        nonce = secrets.token_hex(16)
        wj(f, {"nonce": nonce})
        h = rj(f)
        files = h["files"]
        # secret sahi nahi to chupchap connection band
        if not hmac.compare_digest(str(h["s"]), sign(nonce, h["from"], canon(files))):
            return
        if not isinstance(files, list) or not files or len(files) > 200:
            return
        sizes = [int(x["size"]) for x in files]
        if min(sizes) < 0 or sum(sizes) > MAX_TOTAL:
            wj(f, {"ok": False})
            return
        who = "".join(c for c in str(h["from"]) if c.isprintable())[:40] or "Unknown"
        names = [safe_name(x["name"]) for x in files]

        ev, box = threading.Event(), []
        reqs.put((who, names, box, ev))
        if not ev.wait(ASK_TIMEOUT + 15):
            box.append(False)
            ev.set()
        ok = bool(box and box[0])
        wj(f, {"ok": ok})
        if not ok:
            return

        conn.settimeout(60)
        for name, left in zip(names, sizes):
            path = unique_path(name)
            try:
                with open(path, "wb") as out:
                    while left:
                        b = f.read(min(CHUNK, left))
                        if not b:
                            raise ConnectionError("cut")
                        out.write(b)
                        left -= len(b)
            except Exception:
                try:
                    os.remove(path)
                except OSError:
                    pass
                raise
        wj(f, {"done": True})
    except Exception:
        pass
    finally:
        try:
            f.close()
        except Exception:
            pass
        conn.close()


def ask(root, who, names):
    """Chhota popup: 'Accept from Ashish?'  [Accept] [Decline]"""
    import tkinter as tk

    res = []
    win = tk.Toplevel(root)
    win.title("LabDrop")
    win.attributes("-topmost", True)
    win.resizable(False, False)

    def done(v):
        if not res:
            res.append(v)
        win.destroy()

    win.protocol("WM_DELETE_WINDOW", lambda: done(False))
    tk.Label(win, text="Accept from %s?" % who,
             font=("Segoe UI", 16), padx=40, pady=20).pack()
    if SHOW_FILENAMES:
        txt = "\n".join(names[:5]) + ("\n..." if len(names) > 5 else "")
        tk.Label(win, text=txt, fg="gray", font=("Segoe UI", 9)).pack()
    row = tk.Frame(win)
    row.pack(pady=(10, 20))
    tk.Button(row, text="Accept", width=10, command=lambda: done(True)).pack(side="left", padx=8)
    tk.Button(row, text="Decline", width=10, command=lambda: done(False)).pack(side="left", padx=8)
    win.after(ASK_TIMEOUT * 1000, lambda: done(False))

    win.update_idletasks()
    x = (win.winfo_screenwidth() - win.winfo_width()) // 2
    y = (win.winfo_screenheight() - win.winfo_height()) // 3
    win.geometry("+%d+%d" % (x, y))
    win.lift()
    win.focus_force()
    root.wait_window(win)
    return bool(res and res[0])


def receive_main():
    import tkinter as tk

    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        srv.bind(("", TCP_PORT))
    except OSError:
        return  # pehle se chal raha hai
    srv.listen(16)

    reqs = queue.Queue()
    root = tk.Tk()
    root.withdraw()
    threading.Thread(target=udp_server, daemon=True).start()
    threading.Thread(target=tcp_server, args=(srv, reqs), daemon=True).start()

    def poll():
        try:
            who, names, box, ev = reqs.get_nowait()
        except queue.Empty:
            root.after(300, poll)
            return
        if not box:  # timeout ho chuka ho to dobara mat poochho
            box.append(ask(root, who, names))
            ev.set()
        root.after(100, poll)

    poll()
    root.mainloop()


# ---------- sender ----------
def discover(wait=1.5):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    s.settimeout(0.3)
    n = secrets.token_hex(8)
    msg = json.dumps({"t": "find", "n": n, "s": sign("find", n)}).encode("utf-8")
    found, sent, end = {}, 0, time.time() + wait
    while time.time() < end:
        if sent < 3:
            try:
                s.sendto(msg, ("255.255.255.255", UDP_PORT))
            except OSError:
                pass
            sent += 1
        try:
            data, addr = s.recvfrom(2048)
            m = json.loads(data)
            if (m.get("t") == "here" and m.get("n") == n and
                    hmac.compare_digest(str(m["s"]), sign("here", n, m["name"]))):
                found[addr[0]] = m["name"]
        except Exception:
            pass
    return found


def send_to(ip, items, results, label):
    """items: [(name, size, filepath_ya_bytes)]"""
    try:
        s = socket.create_connection((ip, TCP_PORT), timeout=10)
        s.settimeout(ASK_TIMEOUT + 30)
        f = s.makefile("rwb")
        nonce = rj(f)["nonce"]
        files = [{"name": n, "size": z} for n, z, _ in items]
        wj(f, {"from": SENDER_NAME, "files": files,
               "s": sign(nonce, SENDER_NAME, canon(files))})
        if not rj(f).get("ok"):
            results[label] = "declined / nahi liya"
            return
        for _, _, src in items:
            fh = open(src, "rb") if isinstance(src, str) else io.BytesIO(src)
            with fh:
                while True:
                    b = fh.read(CHUNK)
                    if not b:
                        break
                    f.write(b)
        f.flush()
        rj(f)
        results[label] = "sent OK"
    except Exception as e:
        results[label] = "failed (%s)" % e.__class__.__name__


def send_main(args):
    to, texts, paths = [], [], []
    i = 0
    while i < len(args):
        a = args[i]
        if a in ("--to", "--text") and i + 1 < len(args):
            (to if a == "--to" else texts).append(args[i + 1])
            i += 2
        else:
            paths.append(a)
            i += 1

    items = []
    for p in paths:
        if os.path.isfile(p):
            items.append((os.path.basename(p), os.path.getsize(p), p))
        else:
            print("Skip (file nahi hai / folder hai, folder ko zip kar do):", p)
    for t in texts:
        data = t.encode("utf-8")
        items.append(("message-%s.txt" % time.strftime("%H%M%S"), len(data), data))
    if not items:
        print(__doc__)
        return

    print("Lab ke computers dhoond raha hoon...")
    found = discover()
    targets = dict(found)
    if to:
        want = [t.lower() for t in to]
        targets = {ip: nm for ip, nm in found.items()
                   if nm.lower() in want or ip in want}
        for t in to:  # discovery me na dikhe to seedha IP se try karo
            if t.count(".") == 3 and t not in targets:
                targets[t] = t
    if not targets:
        print("Koi computer nahi mila. Receiver chalu hai? Secret same hai? Firewall?")
        return

    print("Mile: " + ", ".join("%s (%s)" % (nm, ip) for ip, nm in targets.items()))
    results, threads = {}, []
    for ip, nm in targets.items():
        t = threading.Thread(target=send_to, args=(ip, items, results, nm), daemon=True)
        t.start()
        threads.append(t)
    for t in threads:
        t.join()
    for nm, r in sorted(results.items()):
        print("  %-20s %s" % (nm, r))


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] in ("receive", "send") and not SECRET:
        # secret.txt nahi hai ya 8 se chhota hai: koi default secret use nahi karte
        print("secret.txt nahi mila. install.bat dobara chalao aur secret key daalo.")
        sys.exit(1)
    if len(sys.argv) >= 2 and sys.argv[1] == "receive":
        receive_main()
    elif len(sys.argv) >= 2 and sys.argv[1] == "send":
        send_main(sys.argv[2:])
    else:
        print(__doc__)
