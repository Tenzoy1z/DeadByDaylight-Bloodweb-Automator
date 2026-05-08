import os
import time
import threading
import pyautogui
import customtkinter as ctk
import keyboard 
import random
import json
import sys
from PIL import Image

# --- Configuration & Persistence ---
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ICON_PATH = os.path.join(SCRIPT_DIR, "Icons")
CONFIG_FILE = os.path.join(SCRIPT_DIR, "config.json")

DEFAULT_SETTINGS = {
    "confidence": 0.8,
    "speed_multiplier": 1.0,
    "appearance": "Dark",
    "safe_zone_x": 500,
    "safe_zone_y": 500,
    "hotkey_start": "r",
    "hotkey_stop": "t",
    "auto_shutdown": True
}

def load_settings():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r") as f:
            try:
                data = json.load(f)
                return {**DEFAULT_SETTINGS, **data}
            except:
                return DEFAULT_SETTINGS
    return DEFAULT_SETTINGS

def save_settings(data):
    with open(CONFIG_FILE, "w") as f:
        json.dump(data, f, indent=4)

class BloodwebApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.settings = load_settings()
        ctk.set_appearance_mode(self.settings["appearance"])

        self.title("DBD Bloodweb Automator Pro")
        self.geometry("1000x850")
        
        self.running = False
        self.last_activity = time.time()
        self.listening_for = None 
        self.categories = {"Killers": {}, "Survivors": {}, "Offerings": {}}

        # UI Grid
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Sidebar
        self.sidebar = ctk.CTkFrame(self, width=220, corner_radius=0)
        self.sidebar.grid(row=0, column=0, rowspan=2, sticky="nsew")
        self.logo = ctk.CTkLabel(self.sidebar, text="BLOODWEB\nPRO", font=("Impact", 32), text_color="#3498db")
        self.logo.pack(pady=50)

        # Tabview
        self.tabview = ctk.CTkTabview(self, segmented_button_fg_color="gray10")
        self.tabview.grid(row=0, column=1, padx=20, pady=(10, 20), sticky="nsew")
        self.tab_dash = self.tabview.add("Dashboard")
        self.tab_settings = self.tabview.add("Settings")

        self._build_dashboard()
        self._build_settings_pro()

        # Footer
        self.controls = ctk.CTkFrame(self, height=100, fg_color="gray12", corner_radius=0)
        self.controls.grid(row=1, column=1, sticky="ew")
        self.status_lbl = ctk.CTkLabel(self.controls, text="Status: Ready", font=("Arial", 16), text_color="#2ecc71")
        self.status_lbl.pack(side="left", padx=40)
        
        self.start_btn = ctk.CTkButton(self.controls, text=f"START BOT ({self.settings['hotkey_start'].upper()})", 
                                       fg_color="#2ecc71", hover_color="#27ae60", width=280, height=50, 
                                       font=("Arial", 18, "bold"), command=self.toggle_bot)
        self.start_btn.pack(side="right", padx=40, pady=20)

        self.scan_icons()
        self.refresh_hotkeys()

        # Start the inactivity monitor
        threading.Thread(target=self.inactivity_checker, daemon=True).start()

    def _build_dashboard(self):
        self.main_view = ctk.CTkScrollableFrame(self.tab_dash, label_text="Item Priority List", fg_color="gray14")
        self.main_view.pack(fill="both", expand=True, padx=10, pady=10)
        
        cat_frame = ctk.CTkFrame(self.tab_dash, fg_color="transparent")
        cat_frame.pack(fill="x", pady=5)
        for cat in ["Killers", "Survivors", "Offerings"]:
            ctk.CTkButton(cat_frame, text=cat, width=120, height=35, command=lambda c=cat: self.show_category(c)).pack(side="left", padx=5)

    def _build_settings_pro(self):
        self.settings_scroll = ctk.CTkScrollableFrame(self.tab_settings, fg_color="transparent")
        self.settings_scroll.pack(fill="both", expand=True, padx=5, pady=5)

        # BIG WARNING CARD
        warning_card = ctk.CTkFrame(self.settings_scroll, fg_color="#441111", corner_radius=12, border_width=2, border_color="#ff4444")
        warning_card.pack(fill="x", pady=10, padx=10)
        ctk.CTkLabel(warning_card, text="⚠️ ANTI-BAN SAFETY WARNING", font=("Arial", 16, "bold"), text_color="#ff4444").pack(pady=(15, 5))
        ctk.CTkLabel(warning_card, text="Running automation scripts during active matches can result in a permanent ban.\nUse the 'Auto-Shutdown' feature below to ensure the app closes after use.", 
                     font=("Arial", 12), text_color="white", wraplength=600).pack(pady=(0, 15), padx=20)

        # Auto-Shutdown Setting
        self.add_setting_card("AUTO-SHUTDOWN (1 MIN)", "Closes app after 60s of inactivity.", "MANDATORY FOR SAFETY: Closes process so anti-cheat doesn't flag it.")
        self.shutdown_switch = ctk.CTkSwitch(self.last_card, text="Enabled", command=self.update_activity)
        self.shutdown_switch.select() if self.settings["auto_shutdown"] else self.shutdown_switch.deselect()
        self.shutdown_switch.pack(pady=(0, 15), padx=20, anchor="w")

        # Standard Settings
        self.add_setting_card("START HOTKEY", "Key to begin automation.", "Avoid game keys (W,A,S,D).")
        self.btn_start_key = ctk.CTkButton(self.last_card, text=self.settings["hotkey_start"].upper(), width=120, fg_color="gray25", command=lambda: self.start_key_listen("hotkey_start"))
        self.btn_start_key.pack(pady=(0,15), padx=20, anchor="w")

        self.add_setting_card("STOP HOTKEY", "Key to emergency stop.", "Always keep a hand near this key.")
        self.btn_stop_key = ctk.CTkButton(self.last_card, text=self.settings["hotkey_stop"].upper(), width=120, fg_color="gray25", command=lambda: self.start_key_listen("hotkey_stop"))
        self.btn_stop_key.pack(pady=(0,15), padx=20, anchor="w")

        self.add_setting_card("SCAN CONFIDENCE", "Matching strictness.", f"Current: {self.settings['confidence']}")
        self.conf_slider = ctk.CTkSlider(self.last_card, from_=0.4, to=0.95, number_of_steps=11)
        self.conf_slider.set(self.settings["confidence"])
        self.conf_slider.pack(fill="x", padx=20, pady=(0, 15))

        ctk.CTkButton(self.settings_scroll, text="SAVE & APPLY SETTINGS", height=50, fg_color="#3498db", command=self.apply_settings).pack(pady=30)

    def add_setting_card(self, title, desc, risk):
        card = ctk.CTkFrame(self.settings_scroll, fg_color="gray18", corner_radius=12)
        card.pack(fill="x", pady=10, padx=10)
        ctk.CTkLabel(card, text=title, font=("Arial", 15, "bold"), text_color="#3498db").pack(anchor="w", padx=20, pady=(15, 2))
        ctk.CTkLabel(card, text=desc, font=("Arial", 12), text_color="gray80").pack(anchor="w", padx=20, pady=0)
        ctk.CTkLabel(card, text=risk, font=("Arial", 11, "italic"), text_color="#e67e22").pack(anchor="w", padx=20, pady=(2, 10))
        self.last_card = card

    # --- Inactivity Logic ---
    def update_activity(self, *args):
        self.last_activity = time.time()

    def inactivity_checker(self):
        while True:
            if self.shutdown_switch.get() == 1 and not self.running:
                if time.time() - self.last_activity > 60: # 1 Minute
                    print("Auto-Shutdown Triggered for Safety.")
                    os._exit(0) 
            time.sleep(5)

    # --- Hotkey / Setting Engine ---
    def start_key_listen(self, target):
        self.update_activity()
        self.listening_for = target
        btn = self.btn_start_key if target == "hotkey_start" else self.btn_stop_key
        btn.configure(text="RECORDING...", fg_color="#e67e22")
        keyboard.unhook_all()
        threading.Thread(target=self.wait_for_key, daemon=True).start()

    def wait_for_key(self):
        event = keyboard.read_event()
        if event.event_type == keyboard.KEY_DOWN:
            self.settings[self.listening_for] = event.name
            self.listening_for = None
            self.after(0, self.finish_key_bind)

    def finish_key_bind(self):
        self.btn_start_key.configure(text=self.settings["hotkey_start"].upper(), fg_color="gray25")
        self.btn_stop_key.configure(text=self.settings["hotkey_stop"].upper(), fg_color="gray25")
        self.start_btn.configure(text=f"START BOT ({self.settings['hotkey_start'].upper()})")
        self.refresh_hotkeys()

    def refresh_hotkeys(self):
        keyboard.unhook_all()
        keyboard.add_hotkey(self.settings["hotkey_start"], lambda: self.toggle_bot() if not self.running else None)
        keyboard.add_hotkey(self.settings["hotkey_stop"], lambda: self.toggle_bot() if self.running else None)

    def apply_settings(self):
        self.update_activity()
        self.settings["confidence"] = round(self.conf_slider.get(), 2)
        self.settings["auto_shutdown"] = True if self.shutdown_switch.get() == 1 else False
        save_settings(self.settings)
        self.status_lbl.configure(text="Safety Settings Applied!", text_color="#2ecc71")

    # --- Bot Logic ---
    def bot_loop(self):
        m = 1.0 # Speed multiplier can be added back if needed
        time.sleep(2.0)
        self.status_lbl.configure(text="Status: ACTIVE", text_color="#e74c3c")
        while self.running:
            self.update_activity() # Bot running counts as activity
            pyautogui.moveTo(self.settings["safe_zone_x"], self.settings["safe_zone_y"])
            time.sleep(0.9 * m) 
            found = False
            search_targets = [f for cat in self.categories.values() for sub in cat.values() for f, info in sub.items() if info["var"].get()]
            for target in search_targets:
                if self.execute_click(os.path.join(ICON_PATH, target), self.settings["confidence"], m):
                    found = True; break
            if not found and self.running:
                fb = os.path.join(ICON_PATH, "all.png")
                if os.path.exists(fb): self.execute_click(fb, 0.5, m)
            time.sleep(0.7 if found else 0.2)

    def execute_click(self, path, conf, m):
        try:
            match = pyautogui.locateOnScreen(path, confidence=conf, grayscale=True)
            if match:
                p = pyautogui.center(match)
                pyautogui.moveTo(p.x, p.y, duration=0.12)
                pyautogui.mouseDown(); time.sleep(0.75); pyautogui.mouseUp()
                pyautogui.moveTo(self.settings["safe_zone_x"], self.settings["safe_zone_y"], duration=0.05)
                return True
        except: pass
        return False

    # --- UI Elements ---
    def scan_icons(self):
        if not os.path.exists(ICON_PATH): os.makedirs(ICON_PATH); return
        for file in os.listdir(ICON_PATH):
            if "_" not in file: continue
            try:
                raw_img = Image.open(os.path.join(ICON_PATH, file))
                ctk_img = ctk.CTkImage(light_image=raw_img, dark_image=raw_img, size=(45, 45))
                # Category logic...
                tag = file.rsplit("_", 1)[1].replace(".png", "").strip()
                cat = "Offerings" if "offering" in tag.lower() else "Survivors" if "survivor" in tag.lower() else "Killers"
                sub = tag if cat == "Killers" else "Global"
                if sub not in self.categories[cat]: self.categories[cat][sub] = {}
                self.categories[cat][sub][file] = {"var": ctk.BooleanVar(value=False), "img": ctk_img}
            except: continue
        self.show_category("Killers")

    def show_category(self, category):
        self.update_activity()
        for child in self.main_view.winfo_children(): child.destroy()
        for sub, items in self.categories[category].items():
            ctk.CTkLabel(self.main_view, text=sub.upper(), font=("Arial", 12, "bold"), fg_color="gray25").pack(fill="x", pady=(10, 5))
            f = ctk.CTkFrame(self.main_view, fg_color="transparent")
            f.pack(fill="x", padx=5); f.grid_columnconfigure((0, 1), weight=1)
            for i, (file, info) in enumerate(items.items()):
                card = ctk.CTkFrame(f, fg_color="gray20", corner_radius=8)
                card.grid(row=i//2, column=i%2, padx=5, pady=5, sticky="nsew")
                ctk.CTkLabel(card, text="", image=info["img"]).pack(side="left", padx=8, pady=5)
                ctk.CTkCheckBox(card, text=file.split("_")[0].title(), variable=info["var"], command=self.update_activity).pack(side="left", padx=5)

    def toggle_bot(self):
        self.update_activity()
        if not self.running:
            self.running = True
            self.start_btn.configure(text=f"STOP BOT ({self.settings['hotkey_stop'].upper()})", fg_color="#e74c3c")
            threading.Thread(target=self.bot_loop, daemon=True).start()
        else:
            self.running = False
            self.start_btn.configure(text=f"START BOT ({self.settings['hotkey_start'].upper()})", fg_color="#2ecc71")

if __name__ == "__main__":
    app = BloodwebApp()
    app.mainloop()