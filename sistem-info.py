import customtkinter as ctk
import platform
import psutil
import screeninfo
import GPUtil
import threading
import time
import cpuinfo
import subprocess
import os
import tkinter as tk
import socket
from tkinter import filedialog
from collections import deque
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# --- Konfigurasi Tampilan ---
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class AboutWindow(ctk.CTkToplevel):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.title("About System Monitor Ultimate")
        self.geometry("400x250")
        self.resizable(False, False)
        self.transient(self.master)
        self.grab_set()

        ctk.CTkLabel(self, text="System Monitor Ultimate", font=ctk.CTkFont(size=20, weight="bold")).pack(pady=20)
        ctk.CTkLabel(self, text="Version: 2.1 (Bugfix Release)\nDeveloped by Gemini", justify="center").pack(pady=5)
        ctk.CTkLabel(self, text="A comprehensive, cross-platform utility\nto monitor system health and performance.", justify="center").pack(pady=10)
        ctk.CTkButton(self, text="Close", command=self.destroy).pack(pady=20)

class SystemMonitorApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("System Monitor Ultimate")
        self.minsize(1000, 800)
        self.grid_columnconfigure(0, weight=1); self.grid_rowconfigure(1, weight=1)

        self.info_widgets = {}; self.auto_refresh_job = None; self.last_data = {}
        self.cpu_history = deque([0]*60, maxlen=60)

        self._create_menubar()
        self._create_main_content_frame()
        self._create_bottom_bar()
        self.start_update_thread()

    def _create_menubar(self):
        self.menubar = tk.Menu(self)
        self.config(menu=self.menubar)
        help_menu = tk.Menu(self.menubar, tearoff=0)
        self.menubar.add_cascade(label="Help", menu=help_menu)
        help_menu.add_command(label="About", command=self.show_about_window)

    def show_about_window(self):
        if not hasattr(self, "about_window") or not self.about_window.winfo_exists():
            self.about_window = AboutWindow(self)
        self.about_window.focus()

    def _create_main_content_frame(self):
        frame = ctk.CTkFrame(self, corner_radius=10)
        frame.grid(row=1, column=0, sticky="nsew", padx=10, pady=10)
        frame.grid_columnconfigure((0, 1), weight=1); frame.grid_rowconfigure(2, weight=1)
        self._create_hardware_frame(frame); self._create_system_frame(frame)
        self._create_storage_frame(frame); self._create_network_frame(frame)

    def _create_hardware_frame(self, parent):
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.grid(row=0, column=0, rowspan=2, padx=(10, 5), pady=10, sticky="nsew")
        
        cpu_frame = self._create_info_section(frame, "💻 CPU", ["Processor", "Cores (P/L)", "Cache (L2/L3)", "Uptime"])
        cpu_frame.pack(fill="x", pady=(0, 10))
        self.info_widgets["CPU Usage"] = ctk.CTkProgressBar(cpu_frame)
        self.info_widgets["CPU Usage"].grid(row=5, column=0, columnspan=2, padx=15, pady=(5, 10), sticky="ew")

        fig = Figure(figsize=(5, 2), dpi=100, facecolor="#2B2B2B")
        self.ax = fig.add_subplot(111)
        self.ax.set_facecolor("#2B2B2B")
        self.ax.tick_params(axis='y', colors='white'); self.ax.tick_params(axis='x', colors='white')
        self.ax.spines['bottom'].set_color('white'); self.ax.spines['left'].set_color('white')
        self.ax.set_ylim(0, 100); self.ax.set_title("CPU Usage (%)", color="white")
        self.line, = self.ax.plot(self.cpu_history, color="#1F6AA5")
        fig.tight_layout()
        
        canvas = FigureCanvasTkAgg(fig, master=cpu_frame)
        canvas.get_tk_widget().grid(row=6, column=0, columnspan=2, padx=15, pady=10, sticky="ew")
        self.canvas = canvas

        ram_frame = self._create_info_section(frame, "🧠 RAM", ["Total", "Used"])
        ram_frame.pack(fill="x", pady=(20, 10))
        self.info_widgets["RAM Usage"] = ctk.CTkProgressBar(ram_frame)
        self.info_widgets["RAM Usage"].grid(row=3, column=0, columnspan=2, padx=15, pady=(5, 10), sticky="ew")
    
    def _create_system_frame(self, parent):
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.grid(row=0, column=1, rowspan=2, padx=(5, 10), pady=10, sticky="nsew")
        
        os_frame = self._create_info_section(frame, "📀 System", ["OS", "Version", "Architecture"])
        os_frame.pack(fill="x", pady=(0, 10))
        
        gpu_frame = self._create_info_section(frame, "🎮 GPU", ["Name", "VRAM (Total)", "Temperature"])
        gpu_frame.pack(fill="x", pady=(0, 10))
        
        display_frame = self._create_info_section(frame, "🖥️ Display", ["Resolution"])
        display_frame.pack(fill="x", pady=(0, 10))

        battery_frame = self._create_info_section(frame, "🔋 Battery", ["Status", "Percentage", "Time Left"])
        battery_frame.pack(fill="x")

    def _create_storage_frame(self, parent):
        frame = ctk.CTkFrame(parent)
        frame.grid(row=2, column=0, pady=(0, 10), padx=(10, 5), sticky="nsew")
        frame.grid_rowconfigure(1, weight=1); frame.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(frame, text="💽 Storage", font=ctk.CTkFont(size=16, weight="bold")).grid(row=0, column=0, pady=(10, 5), padx=15, sticky="w")
        textbox = ctk.CTkTextbox(frame, font=ctk.CTkFont(family="monospace", size=12), wrap="none")
        textbox.grid(row=1, column=0, padx=15, pady=(0, 10), sticky="nsew")
        self.info_widgets["Storage"] = textbox

    def _create_network_frame(self, parent):
        frame = ctk.CTkFrame(parent)
        frame.grid(row=2, column=1, pady=(0, 10), padx=(5, 10), sticky="nsew")
        frame.grid_rowconfigure(1, weight=1); frame.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(frame, text="🌐 Network", font=ctk.CTkFont(size=16, weight="bold")).grid(row=0, column=0, pady=(10, 5), padx=15, sticky="w")
        textbox = ctk.CTkTextbox(frame, font=ctk.CTkFont(family="monospace", size=12), wrap="none")
        textbox.grid(row=1, column=0, padx=15, pady=(0, 10), sticky="nsew")
        self.info_widgets["Network"] = textbox

    def _create_bottom_bar(self):
        frame = ctk.CTkFrame(self, corner_radius=0)
        frame.grid(row=2, column=0, sticky="sew", padx=10, pady=(0, 10))
        
        # === INI ADALAH PERBAIKANNYA ===
        self.refresh_button = ctk.CTkButton(frame, text="Refresh Now", command=self.start_update_thread)
        self.refresh_button.pack(side="left", padx=10, pady=5)
        # ================================

        self.copy_button = ctk.CTkButton(frame, text="Copy Info", command=self.copy_info_to_clipboard)
        self.copy_button.pack(side="left", padx=(0, 10), pady=5)
        ctk.CTkButton(frame, text="Export to File", command=self.export_to_file).pack(side="left", padx=(0,10), pady=5)
        
        self.status_label = ctk.CTkLabel(frame, text="", font=ctk.CTkFont(size=10))
        self.status_label.pack(side="right", padx=10, pady=5)
        self.refresh_interval_entry = ctk.CTkEntry(frame, width=40); self.refresh_interval_entry.insert(0, "3")
        self.refresh_interval_entry.pack(side="right", padx=(0, 5), pady=5)
        self.auto_refresh_switch = ctk.CTkSwitch(frame, text="Auto Refresh (sec)", command=self.toggle_auto_refresh)
        self.auto_refresh_switch.pack(side="right", padx=10, pady=5)

    def get_system_info(self):
        data = {}
        # CPU Info
        cpu_info = cpuinfo.get_cpu_info()
        data["Processor"] = cpu_info.get('brand_raw', "N/A")
        data["Architecture"] = cpu_info.get('arch_string_raw', "N/A")
        data["Cores (P/L)"] = f"{psutil.cpu_count(logical=False)}/{psutil.cpu_count(logical=True)}"
        l2_cache = cpu_info.get('l2_cache_size', 0) / (1024*1024)
        l3_cache = cpu_info.get('l3_cache_size', 0) / (1024*1024)
        data["Cache (L2/L3)"] = f"{l2_cache:.0f}MB / {l3_cache:.0f}MB"
        
        # Uptime
        uptime_seconds = time.time() - psutil.boot_time()
        data["Uptime"] = f"{int(uptime_seconds // 3600)}h {int((uptime_seconds % 3600) // 60)}m"
        
        data["cpu_percent"] = psutil.cpu_percent(interval=1)
        self.cpu_history.append(data["cpu_percent"])

        # GPU with advanced Temp detection
        try:
            gpus = GPUtil.getGPUs()
            if not gpus: raise Exception("Non-NVIDIA GPU")
            gpu = gpus[0]; data["Name"] = gpu.name; data["VRAM (Total)"] = f"{gpu.memoryTotal/1024:.2f} GB"; data["Temperature"] = f"{gpu.temperature}°C"
        except Exception:
            data["Name"] = self._get_gpu_info_fallback(); data["VRAM (Total)"] = self._get_vram_info(); data["Temperature"] = self._get_temp_fallback()

        # Other info (condensed)
        uname = platform.uname(); data["OS"] = f"{uname.system} {uname.release}"; data["Version"] = uname.version
        mem = psutil.virtual_memory(); data["Total"] = f"{mem.total/(1024**3):.2f} GB"; data["Used"] = f"{mem.used/(1024**3):.2f} GB ({mem.percent}%)"; data["ram_percent"] = mem.percent
        try: data["Resolution"] = f"{screeninfo.get_monitors()[0].width}x{screeninfo.get_monitors()[0].height}"
        except Exception: data["Resolution"] = "N/A"
        try:
            battery = psutil.sensors_battery()
            if not battery: raise Exception()
            data["Percentage"] = f"{battery.percent}%"; secs = battery.secsleft
            if secs is not None and secs < 36000000: data["Time Left"] = f"{secs//3600}h {(secs//60)%60}m"
            else: data["Time Left"] = "Unlimited"
            data["Status"] = "Charging" if battery.power_plugged else "Discharging"
        except Exception: data["Status"], data["Percentage"], data["Time Left"] = "N/A", "N/A", "N/A"
        
        # Storage & Network
        try:
            partitions = [p for p in psutil.disk_partitions() if 'squashfs' not in p.fstype and p.mountpoint and os.path.exists(p.mountpoint)]
            data["Storage"] = "\n".join([f"{p.mountpoint:<15} Total: {psutil.disk_usage(p.mountpoint).total/(1024**3):>6.2f} GB | Used: {psutil.disk_usage(p.mountpoint).used/(1024**3):>6.2f} GB ({psutil.disk_usage(p.mountpoint).percent}%)" for p in partitions]) or "No partitions found."
        except Exception: data["Storage"] = "Error reading partitions."
        try:
            net_io = psutil.net_io_counters(pernic=True)
            active_ifaces = [iface for iface, addrs in psutil.net_if_addrs().items() if iface != 'lo' and addrs]
            data["Network"] = "\n\n".join([f"Interface: {iface}\n" + "\n".join([f"  MAC: {addr.address}" for addr in psutil.net_if_addrs()[iface] if addr.family == psutil.AF_LINK] + [f"  IPv4: {addr.address}" for addr in psutil.net_if_addrs()[iface] if addr.family == socket.AF_INET] + ([f"  Data Sent: {net_io[iface].bytes_sent/(1024**3):.2f} GB\n  Data Recv: {net_io[iface].bytes_recv/(1024**3):.2f} GB"] if iface in net_io else [])) for iface in active_ifaces]) or "No active network interfaces."
        except Exception: data["Network"] = "Error reading network info."
        
        self.last_data = data
        return data

    def update_ui(self, data):
        for key, value in data.items():
            if key in self.info_widgets:
                if isinstance(self.info_widgets[key], ctk.CTkLabel): self.info_widgets[key].configure(text=str(value))
                elif isinstance(self.info_widgets[key], ctk.CTkTextbox): self.update_textbox(self.info_widgets[key], value)
        
        cpu_p = data.get("cpu_percent", 0); self.info_widgets["CPU Usage"].set(cpu_p / 100)
        ram_p = data.get("ram_percent", 0); self.info_widgets["RAM Usage"].set(ram_p / 100)
        self.info_widgets["CPU Usage"].configure(progress_color="red" if cpu_p > 90 else "orange" if cpu_p > 70 else "#1F6AA5")
        self.info_widgets["RAM Usage"].configure(progress_color="red" if ram_p > 90 else "orange" if ram_p > 70 else "#1F6AA5")
        
        self.line.set_ydata(list(self.cpu_history)); self.ax.relim(); self.ax.autoscale_view(True, True, True)
        self.canvas.draw()
        
        self.status_label.configure(text=f"Last updated: {time.strftime('%H:%M:%S')}")

    def fetch_and_update(self):
        data = self.get_system_info()
        self.after(0, self.update_ui, data)
        if self.auto_refresh_switch.get() == 0:
            self.after(100, lambda: self.refresh_button.configure(state="normal", text="Refresh Now"))

    def start_update_thread(self):
        self.refresh_button.configure(state="disabled", text="Refreshing...")
        threading.Thread(target=self.fetch_and_update, daemon=True).start()

    def toggle_auto_refresh(self):
        if self.auto_refresh_switch.get() == 1:
            self.refresh_button.configure(state="disabled")
            self.schedule_next_update()
        else:
            self.refresh_button.configure(state="normal")
            if self.auto_refresh_job: self.after_cancel(self.auto_refresh_job); self.auto_refresh_job = None
    
    def schedule_next_update(self):
        if not self.auto_refresh_switch.get(): return
        try:
            interval_ms = max(1000, int(self.refresh_interval_entry.get()) * 1000)
            self.start_update_thread()
            self.auto_refresh_job = self.after(interval_ms, self.schedule_next_update)
        except (ValueError, TypeError): self.auto_refresh_switch.deselect()

    def export_to_file(self):
        if not self.last_data: return
        filepath = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")], title="Save System Report")
        if not filepath: return
        with open(filepath, 'w', encoding='utf-8') as f:
            for key, value in self.last_data.items():
                if isinstance(value, str) and '\n' in value: f.write(f"--- {key.upper()} ---\n{value}\n\n")
                elif 'percent' not in key: f.write(f"{key}: {value}\n")
    
    def _get_temp_fallback(self):
        system = platform.system()
        try:
            if system == "Linux":
                sensors_output = subprocess.check_output("sensors", text=True, stderr=subprocess.DEVNULL)
                for line in sensors_output.splitlines():
                    if any(gpu in line.lower() for gpu in ["amdgpu", "radeon", "nvidia"]):
                        if any(temp_id in line for temp_id in ["temp1", "edge"]):
                            return line.split(':')[1].strip().split(' ')[0]
                return "N/A"
            elif system == "Windows" and wmi:
                temps = wmi.WMI(namespace="root\\WMI").MSAcpi_ThermalZoneTemperature()
                if temps: return f"{(temps[-1].CurrentTemperature - 2732) / 10.0:.1f}°C"
        except Exception: return "N/A"
        return "N/A"
    
    def _create_info_section(self, parent, title, keys):
        frame = ctk.CTkFrame(parent); frame.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(frame, text=title, font=ctk.CTkFont(size=16, weight="bold")).grid(row=0, column=0, columnspan=2, pady=(10, 10), padx=15, sticky="w")
        for i, key in enumerate(keys):
            ctk.CTkLabel(frame, text=f"{key}:", font=ctk.CTkFont(size=12)).grid(row=i + 1, column=0, padx=15, pady=4, sticky="w")
            value_widget = ctk.CTkLabel(frame, text="...", font=ctk.CTkFont(size=12), anchor="w"); value_widget.grid(row=i + 1, column=1, padx=10, pady=4, sticky="ew")
            self.info_widgets[key] = value_widget
        return frame
    def update_textbox(self, textbox, value):
        textbox.configure(state="normal"); textbox.delete("1.0", "end"); textbox.insert("1.0", str(value)); textbox.configure(state="disabled")
    def copy_info_to_clipboard(self):
        if not self.last_data: return
        info_str = f"--- System Specs ---\nOS: {self.last_data.get('OS', 'N/A')}\nCPU: {self.last_data.get('Processor', 'N/A')}\nGPU: {self.last_data.get('Name', 'N/A')}\nRAM: {self.last_data.get('Total', 'N/A')}\nDisplay: {self.last_data.get('Resolution', 'N/A')}\n--------------------"
        self.clipboard_clear(); self.clipboard_append(info_str)
        original_text = self.copy_button.cget("text"); self.copy_button.configure(text="Copied!", state="disabled")
        self.after(2000, lambda: self.copy_button.configure(text=original_text, state="normal"))
    def _get_vram_info(self):
        system = platform.system()
        try:
            if system == "Windows" and wmi: return f"{wmi.WMI().Win32_VideoController()[0].AdapterRAM / (1024**3):.2f} GB"
            elif system == "Linux":
                try:
                    with open("/sys/class/drm/card0/device/mem_info_vram_total", 'r') as f: return f"{int(f.read()) / (1024**3):.2f} GB"
                except Exception: return f"{int(subprocess.check_output('glxinfo | grep \"Total available memory\"', shell=True, text=True, stderr=subprocess.DEVNULL).strip().split()[-2]) / 1024:.2f} GB"
        except Exception: return "N/A"
        return "N/A"
    def _get_gpu_info_fallback(self):
        system = platform.system()
        try:
            if system == "Windows": return subprocess.check_output("wmic path win32_videocontroller get name", shell=True, text=True, stderr=subprocess.DEVNULL).strip().split('\n')[-1].strip()
            elif system == "Linux": return subprocess.check_output("lspci | grep -i 'vga\\|3d\\|display'", shell=True, text=True, stderr=subprocess.DEVNULL).split(':')[-1].strip().split('(')[0].strip()
        except Exception: return "N/A"
        return "N/A"

if __name__ == "__main__":
    if not hasattr(psutil, 'AF_LINK'): psutil.AF_LINK = -1
    app = SystemMonitorApp()
    app.mainloop()