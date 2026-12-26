import socket
from config import save_wifi
import machine

def load_html():
    with open("wifi.html", "r") as f:
        return f.read()

def url_decode(s):
    """Undo browser form encoding: '+' is a space, '%40' is '@', etc."""
    s = s.replace("+", " ")
    out = bytearray()
    i = 0
    while i < len(s):
        if s[i] == "%":
            out.append(int(s[i + 1:i + 3], 16))
            i += 3
        else:
            out.append(ord(s[i]))
            i += 1
    return bytes(out).decode()

def start():
    html = load_html()

    s = socket.socket()
    s.bind(("0.0.0.0", 80))
    s.listen(1)
    print("Web server running")

    while True:
        conn, addr = s.accept()
        request = conn.recv(1024).decode()

        if request.startswith("GET /save?"):
            params = request.split("/save?")[1].split(" ")[0]
            data = dict(p.split("=") for p in params.split("&"))

            # Decode after splitting, so "&" or "=" in a password is safe.
            ssid = url_decode(data.get("ssid", ""))
            password = url_decode(data.get("password", ""))

            save_wifi(ssid, password)

            conn.send("HTTP/1.1 200 OK\n\nSaved. Rebooting...")
            conn.close()
            machine.reset()

        else:
            response = "HTTP/1.1 200 OK\n"
            response += "Content-Type: text/html\n\n"
            response += html
            conn.send(response)
            conn.close()
