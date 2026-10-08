import socket
from config import save_wifi
import machine

def load_html():
    with open("wifi.html", "r") as f:
        return f.read()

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

            ssid = data.get("ssid", "")
            password = data.get("password", "")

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
