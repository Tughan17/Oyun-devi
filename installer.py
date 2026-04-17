"""
Space Invaders – Installer
Tekil Kurulum Mekanizması:
  - İlk kurulumda benzersiz bir HWID (donanım kimliği) ve
    kurulum zaman damgası hesaplanır.
  - Bu bilgiler %APPDATA% veya ~/.spaceinvaders/ altındaki
    .install_lock dosyasına ve Windows Registry'ye (varsa)
    yazılır.
  - Sonraki kurulum denemelerinde kilit dosyası kontrol
    edilir; varsa kurulum ENGELLENİR.
  - Uygulama kaldırılsa bile kilit kaydı silinmez,
    böylece aynı paket tekrar yüklenemez.
"""

import os
import sys
import hashlib
import platform
import uuid
import datetime
import shutil
import subprocess
import json
import tkinter as tk
from tkinter import ttk, messagebox
import threading
import time

# ─────────────────────────────────────────────────────────
# LOCK FILE LOCATIONS
# ─────────────────────────────────────────────────────────
APP_NAME     = "SpaceInvadersOOP"
APP_VERSION  = "1.0.0"
INSTALL_DIR  = os.path.join(os.path.expanduser("~"), APP_NAME)

if platform.system() == "Windows":
    LOCK_DIR = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")),
                            "SpaceInvaders_InstallData")
else:
    LOCK_DIR = os.path.join(os.path.expanduser("~"), ".spaceinvaders_installdata")

LOCK_FILE    = os.path.join(LOCK_DIR, ".install_lock")
LOG_FILE     = os.path.join(LOCK_DIR, "install.log")

# Windows Registry key (opsiyonel, sadece Windows'ta çalışır)
REG_KEY_PATH = r"SOFTWARE\SpaceInvadersOOP"


# ─────────────────────────────────────────────────────────
# HWID – Donanım Kimliği Üretimi
# ─────────────────────────────────────────────────────────
class HWIDGenerator:
    """
    Makine bazlı benzersiz kimlik üretir.
    Kapsülleme: hesaplama mantığı dışarıya kapalı.
    """
    @staticmethod
    def _get_machine_factors() -> list[str]:
        factors = []
        factors.append(platform.node())            # hostname
        factors.append(platform.machine())         # architecture
        factors.append(str(uuid.getnode()))        # MAC address
        factors.append(platform.processor())       # CPU info
        try:
            factors.append(str(os.cpu_count()))
        except Exception:
            pass
        return factors

    @staticmethod
    def generate() -> str:
        factors = HWIDGenerator._get_machine_factors()
        raw = "|".join(f for f in factors if f)
        hwid = hashlib.sha256(raw.encode()).hexdigest()[:24].upper()
        return f"HWID-{hwid[:6]}-{hwid[6:12]}-{hwid[12:18]}-{hwid[18:24]}"


# ─────────────────────────────────────────────────────────
# InstallLockManager – Tekil kurulum kontrol mekanizması
# ─────────────────────────────────────────────────────────
class InstallLockManager:
    """
    Tekil kurulum mekanizmasını yöneten sınıf.

    Çalışma prensibi:
      1. Kurulum başlatıldığında lock dosyası kontrol edilir.
      2. Dosya mevcutsa → kurulum engellenir.
      3. Dosya yoksa    → kurulum yapılır ve lock yazılır.
      4. Lock dosyası kasıtlı olarak uygulama klasörü DIŞINDA
         tutulur; böylece uygulama silinse dahi kayıt kalır.
      5. Windows'ta ek güvence için Registry'e de yazılır.
    """

    def __init__(self):
        self.__hwid = HWIDGenerator.generate()

    @property
    def hwid(self):
        return self.__hwid

    def is_already_installed(self) -> tuple[bool, dict | None]:
        """
        Returns (True, lock_data) if already installed,
                (False, None)      if not installed.
        """
        # 1. Check lock file
        if os.path.isfile(LOCK_FILE):
            try:
                with open(LOCK_FILE, "r") as f:
                    data = json.load(f)
                return True, data
            except Exception:
                pass  # corrupt file → treat as installed anyway
                return True, {"install_date": "unknown", "hwid": "unknown"}

        # 2. Check Windows Registry (additional layer)
        if platform.system() == "Windows":
            try:
                import winreg
                key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG_KEY_PATH)
                val, _ = winreg.QueryValueEx(key, "Installed")
                winreg.CloseKey(key)
                if val:
                    return True, {"install_date": "Registry record", "hwid": self.__hwid}
            except Exception:
                pass

        return False, None

    def write_lock(self) -> bool:
        """Kurulum kilit dosyasını yazar."""
        try:
            os.makedirs(LOCK_DIR, exist_ok=True)
            lock_data = {
                "app_name":     APP_NAME,
                "version":      APP_VERSION,
                "hwid":         self.__hwid,
                "install_date": datetime.datetime.now().isoformat(),
                "lock_version": "1.0",
                "note": (
                    "Bu dosya kaldırıldığında bile kurulum kaydı "
                    "Registry'de mevcuttur. Yeniden kurulum engellenir."
                ),
            }
            with open(LOCK_FILE, "w") as f:
                json.dump(lock_data, f, indent=2, ensure_ascii=False)

            # ── Registry (Windows only) ──
            if platform.system() == "Windows":
                try:
                    import winreg
                    key = winreg.CreateKey(winreg.HKEY_CURRENT_USER, REG_KEY_PATH)
                    winreg.SetValueEx(key, "Installed",    0, winreg.REG_DWORD, 1)
                    winreg.SetValueEx(key, "InstallDate",  0, winreg.REG_SZ,
                                      lock_data["install_date"])
                    winreg.SetValueEx(key, "HWID",         0, winreg.REG_SZ,
                                      self.__hwid)
                    winreg.SetValueEx(key, "InstallPath",  0, winreg.REG_SZ,
                                      INSTALL_DIR)
                    winreg.CloseKey(key)
                except Exception:
                    pass  # Registry yazma opsiyonel

            self._write_log("INSTALL_SUCCESS", lock_data)
            return True
        except Exception as e:
            self._write_log("INSTALL_ERROR", {"error": str(e)})
            return False

    def _write_log(self, event: str, data: dict):
        try:
            os.makedirs(LOCK_DIR, exist_ok=True)
            entry = {
                "timestamp": datetime.datetime.now().isoformat(),
                "event":     event,
                **data,
            }
            with open(LOG_FILE, "a") as f:
                f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        except Exception:
            pass


# ─────────────────────────────────────────────────────────
# InstallerApp – GUI Installer
# ─────────────────────────────────────────────────────────
class InstallerApp:
    """
    Kurulum arayüzü.
    Soyutlama: kurulum adımları soyut metotlar olarak tanımlanır.
    """
    def __init__(self):
        self.__lock_mgr = InstallLockManager()
        self.__root     = tk.Tk()
        self.__root.title(f"{APP_NAME} Setup v{APP_VERSION}")
        self.__root.geometry("520x400")
        self.__root.resizable(False, False)
        self.__root.configure(bg="#0d1117")

        # Center window
        self.__root.update_idletasks()
        x = (self.__root.winfo_screenwidth()  - 520) // 2
        y = (self.__root.winfo_screenheight() - 400) // 2
        self.__root.geometry(f"+{x}+{y}")

        self.__setup_ui()

    # ── UI ──
    def __setup_ui(self):
        tk.Label(self.__root, text=f"⚡ {APP_NAME}", font=("Consolas", 18, "bold"),
                 bg="#0d1117", fg="#58d9f7").pack(pady=(22, 2))
        tk.Label(self.__root, text=f"Version {APP_VERSION}  |  OOP Game",
                 font=("Consolas", 10), bg="#0d1117", fg="#8b949e").pack()

        sep = tk.Frame(self.__root, bg="#21262d", height=1)
        sep.pack(fill="x", padx=30, pady=12)

        # Info frame
        info_frame = tk.Frame(self.__root, bg="#161b22", bd=0, relief="flat")
        info_frame.pack(fill="x", padx=30)

        tk.Label(info_frame, text="Install Directory:", font=("Consolas", 9, "bold"),
                 bg="#161b22", fg="#8b949e", anchor="w").pack(fill="x", padx=10, pady=(8, 0))
        self.__dir_var = tk.StringVar(value=INSTALL_DIR)
        tk.Label(info_frame, textvariable=self.__dir_var, font=("Consolas", 9),
                 bg="#161b22", fg="#c9d1d9", anchor="w").pack(fill="x", padx=10, pady=(0, 4))

        tk.Label(info_frame, text=f"HWID: {self.__lock_mgr.hwid}",
                 font=("Consolas", 8), bg="#161b22", fg="#8b949e",
                 anchor="w").pack(fill="x", padx=10, pady=(0, 10))

        sep2 = tk.Frame(self.__root, bg="#21262d", height=1)
        sep2.pack(fill="x", padx=30, pady=10)

        # Progress bar
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Install.Horizontal.TProgressbar",
                         troughcolor="#21262d", background="#58d9f7",
                         thickness=14)
        self.__progress = ttk.Progressbar(self.__root, style="Install.Horizontal.TProgressbar",
                                          length=460, mode="determinate")
        self.__progress.pack(padx=30, pady=(0, 6))

        self.__status_var = tk.StringVar(value="Ready to install.")
        tk.Label(self.__root, textvariable=self.__status_var,
                 font=("Consolas", 9), bg="#0d1117", fg="#8b949e").pack()

        # Buttons
        btn_frame = tk.Frame(self.__root, bg="#0d1117")
        btn_frame.pack(pady=18)

        self.__install_btn = tk.Button(
            btn_frame, text="  INSTALL  ",
            font=("Consolas", 11, "bold"),
            bg="#238636", fg="white",
            activebackground="#2ea043", activeforeground="white",
            bd=0, padx=20, pady=8,
            cursor="hand2",
            command=self.__start_install)
        self.__install_btn.pack(side="left", padx=8)

        tk.Button(btn_frame, text=" Cancel ",
                  font=("Consolas", 10),
                  bg="#21262d", fg="#c9d1d9",
                  activebackground="#30363d", activeforeground="white",
                  bd=0, padx=14, pady=8,
                  cursor="hand2",
                  command=self.__root.destroy).pack(side="left", padx=8)

    def __start_install(self):
        # ── TEKİL KURULUM KONTROLÜ ──
        already, lock_data = self.__lock_mgr.is_already_installed()
        if already:
            date_str = lock_data.get("install_date", "unknown") if lock_data else "unknown"
            messagebox.showerror(
                "Installation Blocked",
                f"{APP_NAME} has already been installed on this machine.\n\n"
                f"Install Date : {date_str}\n"
                f"HWID         : {lock_data.get('hwid', 'N/A') if lock_data else 'N/A'}\n\n"
                "This installer can only be used ONCE per machine.\n"
                "Even if the application was uninstalled, re-installation\n"
                "with this package is permanently blocked.",
                parent=self.__root
            )
            return  # Kurulum engellendi

        self.__install_btn.config(state="disabled")
        thread = threading.Thread(target=self.__perform_install, daemon=True)
        thread.start()

    def __set_status(self, msg: str, pct: float):
        self.__root.after(0, lambda: self.__status_var.set(msg))
        self.__root.after(0, lambda: self.__progress.config(value=pct))

    def __perform_install(self):
        """Gerçek kurulum adımları."""
        steps = [
            (5,  "Checking system requirements..."),
            (15, "Preparing installation directory..."),
            (30, "Copying game files..."),
            (55, "Writing configuration..."),
            (70, "Creating shortcuts..."),
            (85, "Registering installation lock..."),
            (95, "Finalizing..."),
        ]

        try:
            for pct, msg in steps:
                self.__set_status(msg, pct)
                time.sleep(0.45)

                if pct == 15:
                    os.makedirs(INSTALL_DIR, exist_ok=True)

                elif pct == 30:
                    # Copy game.py (ya da .exe varsa onu kopyala)
                    src = os.path.abspath("game.py")
                    dst = os.path.join(INSTALL_DIR, "game.py")
                    if os.path.isfile(src):
                        shutil.copy2(src, dst)
                    # Readme yaz
                    readme = os.path.join(INSTALL_DIR, "README.txt")
                    with open(readme, "w") as f:
                        f.write(f"{APP_NAME} v{APP_VERSION}\n")
                        f.write("Installed: " + datetime.datetime.now().isoformat() + "\n")
                        f.write("HWID: " + self.__lock_mgr.hwid + "\n")

                elif pct == 55:
                    cfg = {
                        "version":       APP_VERSION,
                        "install_dir":   INSTALL_DIR,
                        "hwid":          self.__lock_mgr.hwid,
                        "installed_at":  datetime.datetime.now().isoformat(),
                    }
                    with open(os.path.join(INSTALL_DIR, "config.json"), "w") as f:
                        json.dump(cfg, f, indent=2)

                elif pct == 85:
                    ok = self.__lock_mgr.write_lock()
                    if not ok:
                        raise RuntimeError("Could not write install lock!")

            self.__set_status("✔  Installation complete!", 100)
            time.sleep(0.5)
            self.__root.after(0, self.__show_success)

        except Exception as e:
            self.__set_status(f"✖  Error: {e}", 0)
            self.__root.after(0, lambda: messagebox.showerror(
                "Installation Error", str(e), parent=self.__root))

    def __show_success(self):
        top = tk.Toplevel(self.__root)
        top.title("Installation Complete")
        top.configure(bg="#0d1117")
        top.geometry("380x220")
        top.resizable(False, False)

        tk.Label(top, text="✔  Installed Successfully!",
                 font=("Consolas", 14, "bold"), bg="#0d1117", fg="#3fb950").pack(pady=(30, 8))
        tk.Label(top,
                 text=f"Game installed to:\n{INSTALL_DIR}",
                 font=("Consolas", 9), bg="#0d1117", fg="#8b949e",
                 justify="center").pack()
        tk.Label(top,
                 text="Note: Re-installation is permanently blocked.",
                 font=("Consolas", 8), bg="#0d1117", fg="#f85149",
                 justify="center").pack(pady=(8, 0))

        def launch_and_close():
            game_py = os.path.join(INSTALL_DIR, "game.py")
            if os.path.isfile(game_py):
                subprocess.Popen([sys.executable, game_py])
            top.destroy()
            self.__root.destroy()

        tk.Button(top, text=" Launch Game & Close ",
                  font=("Consolas", 10, "bold"),
                  bg="#238636", fg="white",
                  activebackground="#2ea043",
                  bd=0, padx=12, pady=8,
                  cursor="hand2",
                  command=launch_and_close).pack(pady=20)

    def run(self):
        self.__root.mainloop()


# ─────────────────────────────────────────────────────────
# Entry point
# ─────────────────────────────────────────────────────────
if __name__ == "__main__":
    app = InstallerApp()
    app.run()
