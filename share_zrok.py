# -*- coding: utf-8 -*-
"""
Lanceur de tunnel public zrok pour AURA Nutraceutics
Démarre 'zrok share public http://localhost:8080 --backend-mode proxy',
intercepte l'URL publique générée, génère le QR Code et l'affiche en grand.
"""
import subprocess
import re
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')

ZROK_EXE = r"E:\App\Pc\Installer\Cmd\Path\zrok.exe" if os.path.exists(r"E:\App\Pc\Installer\Cmd\Path\zrok.exe") else "zrok"
PORT = 8080
DIRECTORY = os.path.dirname(os.path.abspath(__file__))

def check_status():
    res = subprocess.run([ZROK_EXE, "status"], capture_output=True, text=True, errors="ignore")
    return "zrok enable" not in res.stdout

def enable_zrok(token):
    res = subprocess.run([ZROK_EXE, "enable", token], capture_output=True, text=True, errors="ignore")
    print(res.stdout)
    return res.returncode == 0

def run_share():
    print(f"Lancement du tunnel zrok vers http://localhost:{PORT}...")
    cmd = [ZROK_EXE, "share", "public", f"http://localhost:{PORT}", "--backend-mode", "proxy", "--headless"]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
    
    url_found = False
    for line in iter(proc.stdout.readline, ''):
        print(line, end='')
        match = re.search(r'https://[a-zA-Z0-9_\-\.]+\.share\.zrok\.io', line)
        if match and not url_found:
            url_found = True
            url = match.group(0)
            print("\n" + "=" * 60)
            print("🚀 VOTRE URL ZROK PUBLIQUE POUR VOTRE SMARTPHONE :")
            print(f"👉 {url}")
            print("=" * 60 + "\n")
            try:
                import qrcode
                qr = qrcode.QRCode(border=1)
                qr.add_data(url)
                qr.make(fit=True)
                qr.make_image(fill_color="black", back_color="white").save(os.path.join(DIRECTORY, "qr_zrok.png"))
                print("📷 SCANNEZ CE QR CODE SUR VOTRE TÉLÉPHONE :")
                qr.print_ascii(invert=True)
            except Exception:
                pass

    proc.wait()

if __name__ == '__main__':
    if not check_status():
        print("[!] Environnement zrok non activé.")
        token = input("Veuillez coller votre token zrok (obtenu sur zrok.io) : ").strip()
        if token:
            enable_zrok(token)
        else:
            print("Token requis pour zrok.")
            sys.exit(1)
            
    run_share()
