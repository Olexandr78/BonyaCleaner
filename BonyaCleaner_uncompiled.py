import os
import sys
import json
import glob
import csv
import io
import shutil
import hashlib
import threading
import subprocess
import platform
import socket
import getpass
import winreg
import tkinter as tk

from tkinter import ttk, filedialog, messagebox
from datetime import datetime
from collections import defaultdict


APP_NAME = "BonyaCleaner"
VERSION = "5.0 Ultimate"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SETTINGS_FILE = os.path.join(BASE_DIR, "settings.json")
BACKUP_DIR = os.path.join(BASE_DIR, "BonyaBackups")

SIZE_THRESHOLD = 100 * 1024 * 1024

C = {
    "bg": "#10131A",
    "sidebar": "#171B24",
    "panel": "#1C222D",
    "card": "#232B38",
    "hover": "#303B4D",
    "accent": "#52DB91",
    "accent_dark": "#2EAC70",
    "text": "#F0F3F8",
    "muted": "#929EAF",
    "border": "#303A49",
    "red": "#FF647C",
    "yellow": "#F3C969",
    "blue": "#65A9FF"
}


class ScrollFrame(tk.Frame):
    """Прокручиваемая область интерфейса."""

    def __init__(self, parent, bg):
        super().__init__(parent, bg=bg)

        self.canvas = tk.Canvas(
            self,
            bg=bg,
            highlightthickness=0
        )

        self.scrollbar = ttk.Scrollbar(
            self,
            orient="vertical",
            command=self.canvas.yview
        )

        self.inner = tk.Frame(
            self.canvas,
            bg=bg
        )

        self.window_id = self.canvas.create_window(
            (0, 0),
            window=self.inner,
            anchor="nw"
        )

        self.inner.bind(
            "<Configure>",
            self.update_scroll
        )

        self.canvas.bind(
            "<Configure>",
            self.resize_inner
        )

        self.canvas.configure(
            yscrollcommand=self.scrollbar.set
        )

        self.canvas.pack(
            side="left",
            fill="both",
            expand=True
        )

        self.scrollbar.pack(
            side="right",
            fill="y"
        )

        self.canvas.bind_all(
            "<MouseWheel>",
            self.mousewheel
        )

    def update_scroll(self, event=None):
        self.canvas.configure(
            scrollregion=self.canvas.bbox("all")
        )

    def resize_inner(self, event):
        self.canvas.itemconfigure(
            self.window_id,
            width=event.width
        )

    def mousewheel(self, event):
        try:
            self.canvas.yview_scroll(
                int(-event.delta / 120),
                "units"
            )
        except tk.TclError:
            pass


class BonyaCleaner:

    def __init__(self, root):

        self.root = root

        self.root.title(
            "BonyaCleaner Ultimate 5.0"
        )

        self.root.geometry("1250x800")
        self.root.minsize(950, 600)
        self.root.configure(bg=C["bg"])

        self.important_files = []
        self.cleanup_data = {}
        self.busy = False
        self.nav_buttons = {}

        self.load_settings()
        self.setup_styles()
        self.build_interface()
        self.show_dashboard()

        self.root.protocol(
            "WM_DELETE_WINDOW",
            self.close
        )

    # ==================================================
    # SETTINGS
    # ==================================================

    def load_settings(self):

        try:
            with open(
                SETTINGS_FILE,
                "r",
                encoding="utf-8"
            ) as file:

                data = json.load(file)

                self.important_files = data.get(
                    "important_files",
                    []
                )

        except (OSError, ValueError):
            self.important_files = []
            self.save_settings()

    def save_settings(self):

        with open(
            SETTINGS_FILE,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                {
                    "important_files": self.important_files
                },
                file,
                indent=4,
                ensure_ascii=False
            )

    # ==================================================
    # STYLES
    # ==================================================

    def setup_styles(self):

        style = ttk.Style()
        style.theme_use("clam")

        style.configure(
            "Treeview",
            background=C["panel"],
            foreground=C["text"],
            fieldbackground=C["panel"],
            rowheight=30,
            borderwidth=0,
            font=("Segoe UI", 10)
        )

        style.configure(
            "Treeview.Heading",
            background=C["card"],
            foreground=C["text"],
            font=("Segoe UI", 10, "bold"),
            padding=8
        )

        style.map(
            "Treeview",
            background=[
                ("selected", C["accent_dark"])
            ],
            foreground=[
                ("selected", "#FFFFFF")
            ]
        )

        style.configure(
            "Horizontal.TProgressbar",
            troughcolor=C["card"],
            background=C["accent"],
            thickness=10
        )

        style.configure(
            "Vertical.TScrollbar",
            background=C["card"],
            troughcolor=C["bg"]
        )

    # ==================================================
    # INTERFACE
    # ==================================================

    def build_interface(self):

        self.main = tk.Frame(
            self.root,
            bg=C["bg"]
        )

        self.main.pack(
            fill="both",
            expand=True
        )

        self.sidebar = tk.Frame(
            self.main,
            bg=C["sidebar"],
            width=250
        )

        self.sidebar.pack(
            side="left",
            fill="y"
        )

        self.sidebar.pack_propagate(False)

        tk.Label(
            self.sidebar,
            text="BONYA",
            bg=C["sidebar"],
            fg=C["accent"],
            font=("Segoe UI", 26, "bold")
        ).pack(
            anchor="w",
            padx=22,
            pady=(20, 0)
        )

        tk.Label(
            self.sidebar,
            text="CLEANER ULTIMATE",
            bg=C["sidebar"],
            fg=C["text"],
            font=("Segoe UI", 9, "bold")
        ).pack(
            anchor="w",
            padx=25,
            pady=(0, 15)
        )

        self.nav_scroll = ScrollFrame(
            self.sidebar,
            C["sidebar"]
        )

        self.nav_scroll.pack(
            fill="both",
            expand=True
        )

        navigation = {
            "OVERVIEW": [
                ("Dashboard", self.show_dashboard),
                ("Smart Cleanup", self.show_cleanup),
                ("Statistics", self.show_statistics)
            ],

            "CLEANING": [
                ("Junk Files", self.show_junk),
                ("Deletion Preview", self.show_temp_preview),
                ("Large Files", self.show_large_files),
                ("Duplicate Finder", self.show_duplicates),
                ("Empty Folders", self.show_empty_folders),
                ("Download Analyzer", self.show_downloads)
            ],

            "TOOLS": [
                ("Folder Analyzer", self.show_folder_analyzer),
                ("File Type Analyzer", self.show_file_types),
                ("Recent Files", self.show_recent_files),
                ("Process Monitor", self.show_processes),
                ("Startup Manager", self.show_startup),
                ("Installed Apps", self.show_programs)
            ],

            "PROTECTION": [
                ("Important Files", self.show_protection),
                ("Backup Manager", self.show_backups)
            ],

            "SYSTEM": [
                ("System Information", self.show_system),
                ("Network Information", self.show_network),
                ("Battery Information", self.show_battery),
                ("Disk Health", self.show_disk_health)
            ]
        }

        for section, items in navigation.items():

            tk.Label(
                self.nav_scroll.inner,
                text=section,
                bg=C["sidebar"],
                fg=C["muted"],
                font=("Segoe UI", 8, "bold")
            ).pack(
                anchor="w",
                padx=22,
                pady=(12, 5)
            )

            for name, command in items:
                self.create_nav_button(
                    name,
                    command
                )

        tk.Label(
            self.sidebar,
            text=f"Version {VERSION}",
            bg=C["sidebar"],
            fg=C["muted"],
            font=("Segoe UI", 9)
        ).pack(pady=10)

        self.content = tk.Frame(
            self.main,
            bg=C["bg"]
        )

        self.content.pack(
            side="right",
            fill="both",
            expand=True
        )

        self.header = tk.Frame(
            self.content,
            bg=C["bg"],
            height=70
        )

        self.header.pack(fill="x")
        self.header.pack_propagate(False)

        self.page_title = tk.Label(
            self.header,
            text="Dashboard",
            bg=C["bg"],
            fg=C["text"],
            font=("Segoe UI", 21, "bold")
        )

        self.page_title.pack(
            side="left",
            padx=25,
            pady=15
        )

        self.status = tk.Label(
            self.header,
            text="● SYSTEM READY",
            bg=C["bg"],
            fg=C["accent"],
            font=("Segoe UI", 9, "bold")
        )

        self.status.pack(
            side="right",
            padx=25
        )

        self.page_scroll = ScrollFrame(
            self.content,
            C["bg"]
        )

        self.page_scroll.pack(
            fill="both",
            expand=True,
            padx=20,
            pady=5
        )

        self.page = self.page_scroll.inner

    def create_nav_button(self, name, command):

        button = tk.Button(
            self.nav_scroll.inner,
            text="   " + name,
            command=lambda: self.navigate(
                name,
                command
            ),
            bg=C["sidebar"],
            fg=C["muted"],
            activebackground=C["card"],
            activeforeground=C["accent"],
            relief="flat",
            anchor="w",
            font=("Segoe UI", 10),
            cursor="hand2",
            padx=15,
            pady=9,
            bd=0
        )

        button.pack(
            fill="x",
            padx=10,
            pady=1
        )

        self.nav_buttons[name] = button

    def navigate(self, name, command):

        for button in self.nav_buttons.values():

            button.configure(
                bg=C["sidebar"],
                fg=C["muted"]
            )

        self.nav_buttons[name].configure(
            bg=C["card"],
            fg=C["accent"]
        )

        command()

        self.page_scroll.canvas.yview_moveto(0)

    def clear_page(self, title):

        for widget in self.page.winfo_children():
            widget.destroy()

        self.page_title.configure(
            text=title
        )

    # ==================================================
    # COMPONENTS
    # ==================================================

    def section(self, title, subtitle=""):

        tk.Label(
            self.page,
            text=title,
            bg=C["bg"],
            fg=C["text"],
            font=("Segoe UI", 17, "bold")
        ).pack(
            anchor="w",
            pady=(12, 3)
        )

        if subtitle:

            tk.Label(
                self.page,
                text=subtitle,
                bg=C["bg"],
                fg=C["muted"],
                font=("Segoe UI", 9)
            ).pack(
                anchor="w",
                pady=(0, 10)
            )

    def button(
        self,
        parent,
        text,
        command,
        primary=False
    ):

        return tk.Button(
            parent,
            text=text,
            command=command,
            bg=(
                C["accent_dark"]
                if primary else C["card"]
            ),
            fg="#FFFFFF",
            activebackground=C["accent"],
            activeforeground="#FFFFFF",
            relief="flat",
            bd=0,
            font=("Segoe UI", 10, "bold"),
            padx=16,
            pady=10,
            cursor="hand2"
        )

    def tree(self, parent, columns):

        tree = ttk.Treeview(
            parent,
            columns=columns,
            show="headings",
            selectmode="extended"
        )

        for column, title, width in columns:

            tree.heading(
                column,
                text=title
            )

            tree.column(
                column,
                width=width,
                minwidth=70
            )

        return tree

    def format_size(self, size):

        for unit in ["B", "KB", "MB", "GB", "TB"]:

            if size < 1024:
                return f"{size:.2f} {unit}"

            size /= 1024

        return f"{size:.2f} PB"

    def notify(self, title, text):

        messagebox.showinfo(
            title,
            text,
            parent=self.root
        )

    def error(self, title, text):

        messagebox.showerror(
            title,
            text,
            parent=self.root
        )

    # ==================================================
    # BACKGROUND OPERATIONS
    # ==================================================

    def background(self, function, *args):

        if self.busy:

            self.notify(
                "BonyaCleaner",
                "Дождись завершения предыдущей операции."
            )

            return

        self.busy = True

        self.status.configure(
            text="● WORKING",
            fg=C["yellow"]
        )

        def worker():

            try:
                function(*args)

            except Exception as exception:

                error_text = str(exception)

                self.root.after(
                    0,
                    lambda: self.error(
                        "Operation Error",
                        error_text
                    )
                )

            finally:

                self.root.after(
                    0,
                    self.operation_finished
                )

        threading.Thread(
            target=worker,
            daemon=True
        ).start()

    def operation_finished(self):

        self.busy = False

        self.status.configure(
            text="● SYSTEM READY",
            fg=C["accent"]
        )

    # ==================================================
    # DASHBOARD
    # ==================================================

    def disk_info(self):

        drive = os.environ.get(
            "SystemDrive",
            "C:"
        ) + "\\"

        return shutil.disk_usage(drive)

    def show_dashboard(self):

        self.clear_page("Dashboard")

        self.section(
            "Welcome back!",
            "BonyaCleaner system maintenance center."
        )

        total, used, free = self.disk_info()

        cards = tk.Frame(
            self.page,
            bg=C["bg"]
        )

        cards.pack(
            fill="x",
            pady=15
        )

        for title, value in [
            ("TOTAL STORAGE", total),
            ("USED STORAGE", used),
            ("FREE STORAGE", free)
        ]:

            frame = tk.Frame(
                cards,
                bg=C["card"],
                padx=15,
                pady=15
            )

            frame.pack(
                side="left",
                expand=True,
                fill="both",
                padx=5
            )

            tk.Label(
                frame,
                text=title,
                bg=C["card"],
                fg=C["muted"]
            ).pack(anchor="w")

            tk.Label(
                frame,
                text=self.format_size(value),
                bg=C["card"],
                fg=C["accent"],
                font=("Segoe UI", 20, "bold")
            ).pack(anchor="w", pady=5)

        percent = (
            used / total * 100
            if total else 0
        )

        self.section("Storage Overview")

        tk.Label(
            self.page,
            text=f"{percent:.1f}% USED",
            bg=C["bg"],
            fg=C["accent"],
            font=("Segoe UI", 20, "bold")
        ).pack(anchor="w", pady=10)

        ttk.Progressbar(
            self.page,
            maximum=100,
            value=percent
        ).pack(fill="x", pady=10)

        tk.Label(
            self.page,
            text=f"{self.format_size(free)} available",
            bg=C["bg"],
            fg=C["muted"]
        ).pack(anchor="w")

        self.section("Quick Actions")

        actions = tk.Frame(
            self.page,
            bg=C["bg"]
        )

        actions.pack(anchor="w")

        self.button(
            actions,
            "SMART CLEANUP",
            self.show_cleanup,
            True
        ).pack(side="left", padx=4)

        self.button(
            actions,
            "LARGE FILES",
            self.show_large_files
        ).pack(side="left", padx=4)

        self.button(
            actions,
            "SYSTEM INFO",
            self.show_system
        ).pack(side="left", padx=4)

        self.button(
            actions,
            "STATISTICS",
            self.show_statistics
        ).pack(side="left", padx=4)

    # ==================================================
    # CLEANUP
    # ==================================================

    def cleanup_paths(self):

        local = os.getenv("LOCALAPPDATA")
        roaming = os.getenv("APPDATA")

        return {
            "User TEMP": [
                os.getenv("TEMP")
            ],

            "Windows TEMP": [
                os.path.join(
                    os.getenv("WINDIR", "C:\\Windows"),
                    "Temp"
                )
            ],

            "Chrome Cache": [
                os.path.join(
                    local,
                    "Google",
                    "Chrome",
                    "User Data",
                    "*",
                    "Cache"
                )
            ],

            "Edge Cache": [
                os.path.join(
                    local,
                    "Microsoft",
                    "Edge",
                    "User Data",
                    "*",
                    "Cache"
                )
            ],

            "Firefox Cache": [
                os.path.join(
                    local,
                    "Mozilla",
                    "Firefox",
                    "Profiles",
                    "*",
                    "cache2"
                ),

                os.path.join(
                    roaming,
                    "Mozilla",
                    "Firefox",
                    "Profiles",
                    "*",
                    "cache2"
                )
            ]
        }

    def show_cleanup(self):

        self.clear_page("Smart Cleanup")

        self.section(
            "Smart Cleanup",
            "Scan temporary files before removing them."
        )

        self.cleanup_status = tk.Label(
            self.page,
            text="Ready to scan",
            bg=C["bg"],
            fg=C["muted"]
        )

        self.cleanup_status.pack(anchor="w")

        self.cleanup_progress = ttk.Progressbar(
            self.page,
            maximum=100
        )

        self.cleanup_progress.pack(
            fill="x",
            pady=10
        )

        self.cleanup_tree = self.tree(
            self.page,
            [
                ("category", "CATEGORY", 280),
                ("files", "FILES", 120),
                ("size", "SIZE", 150)
            ]
        )

        self.cleanup_tree.pack(
            fill="both",
            expand=True,
            pady=15
        )

        buttons = tk.Frame(
            self.page,
            bg=C["bg"]
        )

        buttons.pack(anchor="w")

        self.button(
            buttons,
            "SCAN NOW",
            self.start_cleanup_scan,
            True
        ).pack(side="left", padx=4)

        self.button(
            buttons,
            "CLEAN SELECTED",
            self.clean_selected
        ).pack(side="left", padx=4)

        self.cleanup_data = {}

    def start_cleanup_scan(self):

        self.cleanup_tree.delete(
            *self.cleanup_tree.get_children()
        )

        self.cleanup_status.configure(
            text="Scanning..."
        )

        self.background(
            self.cleanup_worker
        )

    def cleanup_worker(self):

        results = {}

        categories = self.cleanup_paths()

        protected = {
            os.path.normcase(os.path.abspath(path))
            for path in self.important_files
        }

        for category, patterns in categories.items():

            found = {}

            for pattern in patterns:

                if not pattern:
                    continue

                for folder in glob.glob(pattern):

                    if not os.path.isdir(folder):
                        continue

                    for current, dirs, filenames in os.walk(folder):

                        dirs[:] = [
                            directory
                            for directory in dirs
                            if not os.path.islink(
                                os.path.join(
                                    current,
                                    directory
                                )
                            )
                        ]

                        for filename in filenames:

                            path = os.path.join(
                                current,
                                filename
                            )

                            try:

                                if os.path.islink(path):
                                    continue

                                normalized = os.path.normcase(
                                    os.path.abspath(path)
                                )

                                if normalized in protected:
                                    continue

                                if any(
                                    normalized.startswith(
                                        item + os.sep
                                    )
                                    for item in protected
                                ):
                                    continue

                                found[normalized] = (
                                    path,
                                    os.path.getsize(path)
                                )

                            except OSError:
                                pass

            results[category] = list(
                found.values()
            )

        self.root.after(
            0,
            lambda: self.finish_cleanup(results)
        )

    def finish_cleanup(self, results):

        self.cleanup_data = results

        total_files = 0
        total_size = 0

        for category, files in results.items():

            size = sum(
                item[1]
                for item in files
            )

            total_files += len(files)
            total_size += size

            self.cleanup_tree.insert(
                "",
                "end",
                iid=category,
                values=(
                    category,
                    len(files),
                    self.format_size(size)
                )
            )

        self.cleanup_progress.configure(
            value=100
        )

        self.cleanup_status.configure(
            text=(
                f"Found {total_files} files | "
                f"{self.format_size(total_size)}"
            )
        )

    def clean_selected(self):

        selected = self.cleanup_tree.selection()

        if not selected:
            self.notify(
                "Cleanup",
                "Select categories first."
            )
            return

        files = []

        for category in selected:

            files.extend(
                self.cleanup_data.get(
                    category,
                    []
                )
            )

        if not files:
            self.notify(
                "Cleanup",
                "No files to delete."
            )
            return

        if not messagebox.askyesno(
            "Cleanup Confirmation",
            f"Delete {len(files)} temporary files?\n\n"
            "Close browsers before cleaning their caches.",
            parent=self.root
        ):
            return

        self.background(
            self.cleanup_delete_worker,
            files
        )

    def cleanup_delete_worker(self, files):

        deleted = 0
        failed = 0

        protected = {
            os.path.normcase(os.path.abspath(path))
            for path in self.important_files
        }

        for path, _ in files:

            try:

                normalized = os.path.normcase(
                    os.path.abspath(path)
                )

                if normalized in protected:
                    continue

                if os.path.islink(path):
                    continue

                if os.path.isfile(path):
                    os.remove(path)
                    deleted += 1

            except OSError:
                failed += 1

        self.root.after(
            0,
            lambda: self.cleanup_delete_finished(
                deleted,
                failed
            )
        )

    def cleanup_delete_finished(self, deleted, failed):

        self.notify(
            "Cleanup Complete",
            f"Deleted: {deleted}\nFailed: {failed}"
        )

        self.start_cleanup_scan()

    # ==================================================
    # JUNK FILES
    # ==================================================

    def show_junk(self):

        self.clear_page("Junk Files")

        self.section(
            "Junk Files",
            "Temporary files and browser cache management."
        )

        self.button(
            self.page,
            "OPEN SMART CLEANUP",
            self.show_cleanup,
            True
        ).pack(anchor="w", pady=8)

        self.button(
            self.page,
            "OPEN TEMP FOLDER",
            lambda: self.open_folder(
                os.getenv("TEMP")
            )
        ).pack(anchor="w", pady=8)

        self.button(
            self.page,
            "OPEN LOCAL APPDATA",
            lambda: self.open_folder(
                os.getenv("LOCALAPPDATA")
            )
        ).pack(anchor="w", pady=8)

        self.button(
            self.page,
            "OPEN WINDOWS TEMP",
            lambda: self.open_folder(
                os.path.join(
                    os.getenv("WINDIR", "C:\\Windows"),
                    "Temp"
                )
            )
        ).pack(anchor="w", pady=8)

    def open_folder(self, path):

        if path and os.path.isdir(path):
            os.startfile(path)

        else:
            self.notify(
                "Folder",
                "Folder does not exist."
            )

    # ==================================================
    # LARGE FILES
    # ==================================================

    def show_large_files(self):

        self.clear_page("Large Files")

        self.section(
            "Large Files Finder",
            "Find files larger than 100 MB."
        )

        self.large_tree = self.tree(
            self.page,
            [
                ("name", "FILE", 220),
                ("size", "SIZE", 120),
                ("path", "LOCATION", 550)
            ]
        )

        self.large_tree.pack(
            fill="both",
            expand=True,
            pady=15
        )

        self.large_status = tk.Label(
            self.page,
            text="Select a folder.",
            bg=C["bg"],
            fg=C["muted"]
        )

        self.large_status.pack(anchor="w")

        self.button(
            self.page,
            "SCAN FOLDER",
            self.start_large_scan,
            True
        ).pack(anchor="w", pady=10)

        self.button(
            self.page,
            "OPEN SELECTED FILE LOCATION",
            self.open_selected_large
        ).pack(anchor="w", pady=5)

    def start_large_scan(self):

        folder = filedialog.askdirectory()

        if not folder:
            return

        self.large_tree.delete(
            *self.large_tree.get_children()
        )

        self.large_status.configure(
            text="Scanning..."
        )

        self.background(
            self.large_worker,
            folder
        )

    def large_worker(self, folder):

        results = []

        for current, dirs, files in os.walk(folder):

            dirs[:] = [
                d for d in dirs
                if not os.path.islink(
                    os.path.join(current, d)
                )
            ]

            for filename in files:

                path = os.path.join(
                    current,
                    filename
                )

                try:

                    if os.path.islink(path):
                        continue

                    size = os.path.getsize(path)

                    if size >= SIZE_THRESHOLD:
                        results.append((path, size))

                except OSError:
                    pass

        results.sort(
            key=lambda item: item[1],
            reverse=True
        )

        self.root.after(
            0,
            lambda: self.finish_large(results)
        )

    def finish_large(self, results):

        for path, size in results:

            self.large_tree.insert(
                "",
                "end",
                values=(
                    os.path.basename(path),
                    self.format_size(size),
                    path
                )
            )

        self.large_status.configure(
            text=f"Found {len(results)} large files."
        )

    def open_selected_large(self):

        selected = self.large_tree.selection()

        if not selected:
            return

        path = self.large_tree.item(
            selected[0],
            "values"
        )[2]

        if os.path.exists(path):
            subprocess.Popen(
                ["explorer", "/select,", path]
            )

    # ==================================================
    # DUPLICATES
    # ==================================================

    def show_duplicates(self):

        self.clear_page("Duplicate Finder")

        self.section(
            "Duplicate Finder",
            "Find identical files using SHA-256."
        )

        self.duplicate_tree = self.tree(
            self.page,
            [
                ("size", "SIZE", 120),
                ("count", "COPIES", 100),
                ("path", "FILE", 650)
            ]
        )

        self.duplicate_tree.pack(
            fill="both",
            expand=True,
            pady=15
        )

        self.duplicate_status = tk.Label(
            self.page,
            text="No scan performed.",
            bg=C["bg"],
            fg=C["muted"]
        )

        self.duplicate_status.pack(anchor="w")

        self.button(
            self.page,
            "SCAN FOR DUPLICATES",
            self.start_duplicate_scan,
            True
        ).pack(anchor="w", pady=10)

    def start_duplicate_scan(self):

        folder = filedialog.askdirectory()

        if not folder:
            return

        self.duplicate_tree.delete(
            *self.duplicate_tree.get_children()
        )

        self.background(
            self.duplicate_worker,
            folder
        )

    def duplicate_worker(self, folder):

        groups = defaultdict(list)

        for current, dirs, files in os.walk(folder):

            dirs[:] = [
                d for d in dirs
                if not os.path.islink(
                    os.path.join(current, d)
                )
            ]

            for filename in files:

                path = os.path.join(
                    current,
                    filename
                )

                try:

                    if os.path.islink(path):
                        continue

                    size = os.path.getsize(path)

                    if size:
                        groups[size].append(path)

                except OSError:
                    pass

        duplicates = []

        for size, paths in groups.items():

            if len(paths) < 2:
                continue

            hashes = defaultdict(list)

            for path in paths:

                try:

                    digest = hashlib.sha256()

                    with open(path, "rb") as file:

                        for chunk in iter(
                            lambda: file.read(1024 * 1024),
                            b""
                        ):
                            digest.update(chunk)

                    hashes[digest.hexdigest()].append(path)

                except OSError:
                    pass

            for matching in hashes.values():

                if len(matching) > 1:
                    duplicates.append(
                        (size, matching)
                    )

        self.root.after(
            0,
            lambda: self.finish_duplicates(duplicates)
        )

    def finish_duplicates(self, duplicates):

        for size, paths in duplicates:

            for path in paths:

                self.duplicate_tree.insert(
                    "",
                    "end",
                    values=(
                        self.format_size(size),
                        len(paths),
                        path
                    )
                )

        self.duplicate_status.configure(
            text=f"Found {len(duplicates)} duplicate groups."
        )

    # ==================================================
    # EMPTY FOLDERS
    # ==================================================

    def show_empty_folders(self):

        self.clear_page("Empty Folders")

        self.section(
            "Empty Folder Finder",
            "Find empty directories."
        )

        self.empty_tree = self.tree(
            self.page,
            [
                ("path", "EMPTY FOLDER", 750)
            ]
        )

        self.empty_tree.pack(
            fill="both",
            expand=True,
            pady=15
        )

        self.button(
            self.page,
            "SCAN FOLDERS",
            self.start_empty_scan,
            True
        ).pack(anchor="w", pady=10)

    def start_empty_scan(self):

        folder = filedialog.askdirectory()

        if not folder:
            return

        self.empty_tree.delete(
            *self.empty_tree.get_children()
        )

        self.background(
            self.empty_worker,
            folder
        )

    def empty_worker(self, folder):

        empty = []

        for current, dirs, files in os.walk(
            folder,
            topdown=False
        ):

            dirs[:] = [
                d for d in dirs
                if not os.path.islink(
                    os.path.join(current, d)
                )
            ]

            try:

                if not os.listdir(current):
                    empty.append(current)

            except OSError:
                pass

        self.root.after(
            0,
            lambda: self.finish_empty(empty)
        )

    def finish_empty(self, empty):

        for path in empty:

            self.empty_tree.insert(
                "",
                "end",
                values=(path,)
            )

    # ==================================================
    # FOLDER ANALYZER
    # ==================================================

    def show_folder_analyzer(self):

        self.clear_page("Folder Analyzer")

        self.section(
            "Folder Analyzer",
            "Compare folder sizes."
        )

        self.folder_tree = self.tree(
            self.page,
            [
                ("folder", "FOLDER", 450),
                ("size", "SIZE", 200)
            ]
        )

        self.folder_tree.pack(
            fill="both",
            expand=True,
            pady=15
        )

        self.button(
            self.page,
            "ANALYZE FOLDER",
            self.start_folder_analysis,
            True
        ).pack(anchor="w", pady=10)

    def start_folder_analysis(self):

        folder = filedialog.askdirectory()

        if not folder:
            return

        self.folder_tree.delete(
            *self.folder_tree.get_children()
        )

        self.background(
            self.folder_worker,
            folder
        )

    def folder_worker(self, folder):

        results = []

        try:

            for name in os.listdir(folder):

                path = os.path.join(folder, name)

                if not os.path.isdir(path):
                    continue

                size = 0

                for current, dirs, files in os.walk(path):

                    dirs[:] = [
                        d for d in dirs
                        if not os.path.islink(
                            os.path.join(current, d)
                        )
                    ]

                    for filename in files:

                        try:

                            file_path = os.path.join(
                                current,
                                filename
                            )

                            if not os.path.islink(file_path):
                                size += os.path.getsize(file_path)

                        except OSError:
                            pass

                results.append((name, size))

        except OSError:
            pass

        results.sort(
            key=lambda item: item[1],
            reverse=True
        )

        self.root.after(
            0,
            lambda: self.finish_folder_analysis(results)
        )

    def finish_folder_analysis(self, results):

        for name, size in results:

            self.folder_tree.insert(
                "",
                "end",
                values=(
                    name,
                    self.format_size(size)
                )
            )

    # ==================================================
    # FILE TYPES
    # ==================================================

    def show_file_types(self):

        self.clear_page("File Type Analyzer")

        self.section(
            "File Type Analyzer",
            "Storage distribution by extension."
        )

        self.type_tree = self.tree(
            self.page,
            [
                ("extension", "EXTENSION", 180),
                ("count", "FILES", 120),
                ("size", "TOTAL SIZE", 200)
            ]
        )

        self.type_tree.pack(
            fill="both",
            expand=True,
            pady=15
        )

        self.button(
            self.page,
            "ANALYZE",
            self.start_type_analysis,
            True
        ).pack(anchor="w", pady=10)

    def start_type_analysis(self):

        folder = filedialog.askdirectory()

        if not folder:
            return

        self.type_tree.delete(
            *self.type_tree.get_children()
        )

        self.background(
            self.type_worker,
            folder
        )

    def type_worker(self, folder):

        data = defaultdict(
            lambda: [0, 0]
        )

        for current, dirs, files in os.walk(folder):

            dirs[:] = [
                d for d in dirs
                if not os.path.islink(
                    os.path.join(current, d)
                )
            ]

            for filename in files:

                path = os.path.join(
                    current,
                    filename
                )

                extension = (
                    os.path.splitext(filename)[1].lower()
                    or "[NO EXTENSION]"
                )

                try:

                    if os.path.islink(path):
                        continue

                    size = os.path.getsize(path)

                    data[extension][0] += 1
                    data[extension][1] += size

                except OSError:
                    pass

        results = sorted(
            data.items(),
            key=lambda item: item[1][1],
            reverse=True
        )

        self.root.after(
            0,
            lambda: self.finish_type_analysis(results)
        )

    def finish_type_analysis(self, results):

        for extension, values in results:

            self.type_tree.insert(
                "",
                "end",
                values=(
                    extension,
                    values[0],
                    self.format_size(values[1])
                )
            )

    # ==================================================
    # DOWNLOADS
    # ==================================================

    def show_downloads(self):

        self.clear_page("Download Analyzer")

        self.section(
            "Download Analyzer",
            "Review downloaded files."
        )

        self.download_tree = self.tree(
            self.page,
            [
                ("name", "FILE", 300),
                ("size", "SIZE", 120),
                ("modified", "LAST MODIFIED", 200),
                ("path", "LOCATION", 400)
            ]
        )

        self.download_tree.pack(
            fill="both",
            expand=True,
            pady=15
        )

        self.button(
            self.page,
            "SCAN DOWNLOADS",
            self.scan_downloads,
            True
        ).pack(anchor="w", pady=10)

        self.button(
            self.page,
            "OPEN SELECTED",
            self.open_selected_download
        ).pack(anchor="w", pady=5)

    def scan_downloads(self):

        folder = os.path.join(
            os.path.expanduser("~"),
            "Downloads"
        )

        self.download_tree.delete(
            *self.download_tree.get_children()
        )

        if not os.path.isdir(folder):
            self.notify(
                "Downloads",
                "Downloads folder not found."
            )
            return

        self.background(
            self.download_worker,
            folder
        )

    def download_worker(self, folder):

        results = []

        for current, dirs, files in os.walk(folder):

            for filename in files:

                path = os.path.join(
                    current,
                    filename
                )

                try:

                    results.append((
                        filename,
                        os.path.getsize(path),
                        os.path.getmtime(path),
                        path
                    ))

                except OSError:
                    pass

        results.sort(
            key=lambda item: item[2],
            reverse=True
        )

        self.root.after(
            0,
            lambda: self.finish_downloads(results)
        )

    def finish_downloads(self, results):

        for name, size, modified, path in results:

            date = datetime.fromtimestamp(
                modified
            ).strftime("%Y-%m-%d %H:%M")

            self.download_tree.insert(
                "",
                "end",
                values=(
                    name,
                    self.format_size(size),
                    date,
                    path
                )
            )

    def open_selected_download(self):

        selected = self.download_tree.selection()

        if not selected:
            return

        path = self.download_tree.item(
            selected[0],
            "values"
        )[3]

        if os.path.exists(path):
            os.startfile(path)

    # ==================================================
    # RECENT FILES
    # ==================================================

    def show_recent_files(self):

        self.clear_page("Recent Files")

        self.section(
            "Recently Modified Files",
            "Find recently changed files."
        )

        self.recent_tree = self.tree(
            self.page,
            [
                ("name", "FILE", 250),
                ("modified", "MODIFIED", 180),
                ("path", "LOCATION", 500)
            ]
        )

        self.recent_tree.pack(
            fill="both",
            expand=True,
            pady=15
        )

        self.button(
            self.page,
            "SCAN FOLDER",
            self.start_recent_scan,
            True
        ).pack(anchor="w", pady=10)

    def start_recent_scan(self):

        folder = filedialog.askdirectory()

        if not folder:
            return

        self.recent_tree.delete(
            *self.recent_tree.get_children()
        )

        self.background(
            self.recent_worker,
            folder
        )

    def recent_worker(self, folder):

        results = []

        for current, dirs, files in os.walk(folder):

            dirs[:] = [
                d for d in dirs
                if not os.path.islink(
                    os.path.join(current, d)
                )
            ]

            for filename in files:

                path = os.path.join(
                    current,
                    filename
                )

                try:

                    results.append((
                        path,
                        os.path.getmtime(path)
                    ))

                except OSError:
                    pass

        results.sort(
            key=lambda item: item[1],
            reverse=True
        )

        self.root.after(
            0,
            lambda: self.finish_recent(results[:500])
        )

    def finish_recent(self, results):

        for path, timestamp in results:

            modified = datetime.fromtimestamp(
                timestamp
            ).strftime("%Y-%m-%d %H:%M")

            self.recent_tree.insert(
                "",
                "end",
                values=(
                    os.path.basename(path),
                    modified,
                    path
                )
            )

    # ==================================================
    # PROCESS MONITOR
    # ==================================================

    def show_processes(self):

        self.clear_page("Process Monitor")

        self.section(
            "Running Processes",
            "View Windows processes."
        )

        self.process_tree = self.tree(
            self.page,
            [
                ("name", "PROCESS", 350),
                ("pid", "PID", 100),
                ("memory", "MEMORY", 150)
            ]
        )

        self.process_tree.pack(
            fill="both",
            expand=True,
            pady=15
        )

        self.button(
            self.page,
            "REFRESH PROCESSES",
            self.refresh_processes,
            True
        ).pack(anchor="w", pady=10)

        self.refresh_processes()

    def refresh_processes(self):

        self.process_tree.delete(
            *self.process_tree.get_children()
        )

        try:

            result = subprocess.run(
                [
                    "tasklist",
                    "/FO",
                    "CSV",
                    "/NH"
                ],
                capture_output=True,
                text=True,
                encoding="cp866",
                errors="replace",
                timeout=20
            )

            reader = csv.reader(
                io.StringIO(result.stdout)
            )

            for row in reader:

                if len(row) >= 5:

                    self.process_tree.insert(
                        "",
                        "end",
                        values=(
                            row[0],
                            row[1],
                            row[4]
                        )
                    )

        except Exception as exception:

            self.error(
                "Process Monitor",
                str(exception)
            )

    # ==================================================
    # STARTUP
    # ==================================================

    def show_startup(self):

        self.clear_page("Startup Manager")

        self.section(
            "Startup Manager",
            "Review programs configured to start with Windows."
        )

        self.startup_tree = self.tree(
            self.page,
            [
                ("name", "PROGRAM", 250),
                ("command", "COMMAND", 650)
            ]
        )

        self.startup_tree.pack(
            fill="both",
            expand=True,
            pady=15
        )

        locations = [
            (
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Run"
            ),
            (
                winreg.HKEY_LOCAL_MACHINE,
                r"Software\Microsoft\Windows\CurrentVersion\Run"
            ),
            (
                winreg.HKEY_LOCAL_MACHINE,
                r"Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Run"
            )
        ]

        for hive, path in locations:

            try:

                with winreg.OpenKey(
                    hive,
                    path
                ) as key:

                    count = winreg.QueryInfoKey(key)[1]

                    for index in range(count):

                        try:

                            name, value, _ = winreg.EnumValue(
                                key,
                                index
                            )

                            self.startup_tree.insert(
                                "",
                                "end",
                                values=(
                                    name,
                                    str(value)
                                )
                            )

                        except OSError:
                            pass

            except OSError:
                pass

        self.button(
            self.page,
            "OPEN STARTUP FOLDER",
            self.open_startup_folder
        ).pack(anchor="w", pady=10)

    def open_startup_folder(self):

        path = os.path.join(
            os.getenv("APPDATA", ""),
            "Microsoft",
            "Windows",
            "Start Menu",
            "Programs",
            "Startup"
        )

        self.open_folder(path)

    # ==================================================
    # INSTALLED APPS
    # ==================================================

    def show_programs(self):

        self.clear_page("Installed Apps")

        self.section(
            "Installed Applications",
            "Programs registered in Windows."
        )

        self.program_tree = self.tree(
            self.page,
            [
                ("name", "APPLICATION", 300),
                ("version", "VERSION", 150),
                ("publisher", "PUBLISHER", 300)
            ]
        )

        self.program_tree.pack(
            fill="both",
            expand=True,
            pady=15
        )

        self.button(
            self.page,
            "OPEN WINDOWS APP SETTINGS",
            lambda: os.startfile(
                "ms-settings:appsfeatures"
            ),
            True
        ).pack(anchor="w", pady=10)

        self.background(
            self.program_worker
        )

    def program_worker(self):

        locations = [
            (
                winreg.HKEY_LOCAL_MACHINE,
                r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"
            ),
            (
                winreg.HKEY_LOCAL_MACHINE,
                r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"
            ),
            (
                winreg.HKEY_CURRENT_USER,
                r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"
            )
        ]

        programs = {}

        for hive, path in locations:

            try:

                with winreg.OpenKey(
                    hive,
                    path
                ) as key:

                    count = winreg.QueryInfoKey(key)[0]

                    for index in range(count):

                        try:

                            sub_name = winreg.EnumKey(
                                key,
                                index
                            )

                            with winreg.OpenKey(
                                key,
                                sub_name
                            ) as sub:

                                try:
                                    name = winreg.QueryValueEx(
                                        sub,
                                        "DisplayName"
                                    )[0]
                                except OSError:
                                    continue

                                try:
                                    version = winreg.QueryValueEx(
                                        sub,
                                        "DisplayVersion"
                                    )[0]
                                except OSError:
                                    version = "-"

                                try:
                                    publisher = winreg.QueryValueEx(
                                        sub,
                                        "Publisher"
                                    )[0]
                                except OSError:
                                    publisher = "-"

                                programs[name] = (
                                    version,
                                    publisher
                                )

                        except OSError:
                            pass

            except OSError:
                pass

        self.root.after(
            0,
            lambda: self.finish_programs(programs)
        )

    def finish_programs(self, programs):

        for name in sorted(
            programs,
            key=str.lower
        ):

            version, publisher = programs[name]

            self.program_tree.insert(
                "",
                "end",
                values=(
                    name,
                    version,
                    publisher
                )
            )

    # ==================================================
    # IMPORTANT FILES
    # ==================================================

    def show_protection(self):

        self.clear_page("Important Files")

        self.section(
            "Important Files Protection",
            "Manage and back up files you want to preserve."
        )

        self.protection_tree = self.tree(
            self.page,
            [
                ("name", "FILE", 200),
                ("status", "STATUS", 130),
                ("path", "LOCATION", 550)
            ]
        )

        self.protection_tree.pack(
            fill="both",
            expand=True,
            pady=15
        )

        self.refresh_protection()

        buttons = tk.Frame(
            self.page,
            bg=C["bg"]
        )

        buttons.pack(anchor="w", pady=10)

        self.button(
            buttons,
            "ADD FILE",
            self.add_important_file,
            True
        ).pack(side="left", padx=3)

        self.button(
            buttons,
            "CHANGE PATH",
            self.change_important_file
        ).pack(side="left", padx=3)

        self.button(
            buttons,
            "REMOVE",
            self.remove_important_file
        ).pack(side="left", padx=3)

        self.button(
            buttons,
            "BACKUP",
            self.backup_selected
        ).pack(side="left", padx=3)

        self.button(
            buttons,
            "BACKUP ALL",
            self.backup_all
        ).pack(side="left", padx=3)

    def refresh_protection(self):

        self.protection_tree.delete(
            *self.protection_tree.get_children()
        )

        for index, path in enumerate(
            self.important_files
        ):

            status = (
                "AVAILABLE"
                if os.path.isfile(path)
                else "MISSING"
            )

            self.protection_tree.insert(
                "",
                "end",
                iid=str(index),
                values=(
                    os.path.basename(path),
                    status,
                    path
                )
            )

    def add_important_file(self):

        path = filedialog.askopenfilename()

        if not path:
            return

        if path in self.important_files:
            return

        self.important_files.append(path)

        self.save_settings()
        self.refresh_protection()

    def change_important_file(self):

        selected = self.protection_tree.selection()

        if not selected:
            return

        index = int(selected[0])

        path = filedialog.askopenfilename()

        if path:

            self.important_files[index] = path

            self.save_settings()
            self.refresh_protection()

    def remove_important_file(self):

        selected = self.protection_tree.selection()

        if not selected:
            return

        index = int(selected[0])

        if messagebox.askyesno(
            "Confirm",
            "Remove from important files?",
            parent=self.root
        ):

            self.important_files.pop(index)

            self.save_settings()
            self.refresh_protection()

    def backup_selected(self):

        selected = self.protection_tree.selection()

        if not selected:
            return

        path = self.important_files[
            int(selected[0])
        ]

        if self.backup_file(path):

            self.notify(
                "Backup",
                "Backup created successfully."
            )

        else:

            self.notify(
                "Backup",
                "Unable to create backup."
            )

    def backup_file(self, path, timestamp=None):

        if not os.path.isfile(path):
            return False

        os.makedirs(
            BACKUP_DIR,
            exist_ok=True
        )

        timestamp = timestamp or datetime.now().strftime(
            "%Y%m%d_%H%M%S_%f"
        )

        destination = os.path.join(
            BACKUP_DIR,
            f"{timestamp}_{os.path.basename(path)}"
        )

        try:

            shutil.copy2(
                path,
                destination
            )

            return True

        except OSError:
            return False

    def backup_all(self):

        if not self.important_files:
            return

        if not messagebox.askyesno(
            "Backup",
            "Create backups of all available important files?",
            parent=self.root
        ):
            return

        timestamp = datetime.now().strftime(
            "%Y%m%d_%H%M%S_%f"
        )

        successful = sum(
            self.backup_file(
                path,
                timestamp
            )
            for path in self.important_files
        )

        self.notify(
            "Backup Complete",
            f"Successfully backed up: {successful}"
        )

    # ==================================================
    # BACKUP MANAGER
    # ==================================================

    def show_backups(self):

        self.clear_page("Backup Manager")

        self.section(
            "Backup Manager",
            "View and restore backups."
        )

        self.backup_tree = self.tree(
            self.page,
            [
                ("name", "BACKUP", 400),
                ("size", "SIZE", 130),
                ("date", "CREATED", 200)
            ]
        )

        self.backup_tree.pack(
            fill="both",
            expand=True,
            pady=15
        )

        os.makedirs(
            BACKUP_DIR,
            exist_ok=True
        )

        for filename in os.listdir(BACKUP_DIR):

            path = os.path.join(
                BACKUP_DIR,
                filename
            )

            if not os.path.isfile(path):
                continue

            try:

                size = os.path.getsize(path)

                date = datetime.fromtimestamp(
                    os.path.getmtime(path)
                ).strftime("%Y-%m-%d %H:%M")

                self.backup_tree.insert(
                    "",
                    "end",
                    values=(
                        filename,
                        self.format_size(size),
                        date
                    )
                )

            except OSError:
                pass

        buttons = tk.Frame(
            self.page,
            bg=C["bg"]
        )

        buttons.pack(anchor="w", pady=10)

        self.button(
            buttons,
            "RESTORE SELECTED",
            self.restore_backup,
            True
        ).pack(side="left", padx=5)

        self.button(
            buttons,
            "OPEN BACKUP FOLDER",
            lambda: self.open_folder(BACKUP_DIR)
        ).pack(side="left", padx=5)

    def restore_backup(self):

        selected = self.backup_tree.selection()

        if not selected:
            return

        filename = self.backup_tree.item(
            selected[0],
            "values"
        )[0]

        backup = os.path.join(
            BACKUP_DIR,
            filename
        )

        destination = filedialog.asksaveasfilename(
            initialfile=filename,
            title="Restore backup as"
        )

        if not destination:
            return

        if os.path.exists(destination):

            if not messagebox.askyesno(
                "Overwrite",
                "This file already exists. Overwrite it?",
                parent=self.root
            ):
                return

        try:

            shutil.copy2(
                backup,
                destination
            )

            self.notify(
                "Restore Complete",
                destination
            )

        except OSError as exception:

            self.error(
                "Restore Error",
                str(exception)
            )

    # ==================================================
    # SYSTEM INFORMATION
    # ==================================================

    def show_system(self):

        self.clear_page("System Information")

        self.section(
            "System Information",
            "Hardware and operating system overview."
        )

        info = [
            ("COMPUTER", platform.node()),
            ("USER", getpass.getuser()),
            ("OS", platform.system()),
            ("OS VERSION", platform.version()),
            ("ARCHITECTURE", platform.machine()),
            ("PYTHON", platform.python_version()),
            ("PROCESSOR", platform.processor()),
            ("SYSTEM DRIVE", os.environ.get("SystemDrive", "C:"))
        ]

        for name, value in info:

            panel = tk.Frame(
                self.page,
                bg=C["panel"],
                padx=15,
                pady=12
            )

            panel.pack(
                fill="x",
                pady=4
            )

            tk.Label(
                panel,
                text=name,
                bg=C["panel"],
                fg=C["muted"],
                width=20,
                anchor="w"
            ).pack(side="left")

            tk.Label(
                panel,
                text=str(value),
                bg=C["panel"],
                fg=C["text"]
            ).pack(side="left")

    # ==================================================
    # NETWORK
    # ==================================================

    def show_network(self):

        self.clear_page("Network Information")

        self.section(
            "Network Information",
            "Local network configuration."
        )

        hostname = socket.gethostname()

        try:

            addresses = socket.getaddrinfo(
                hostname,
                None
            )

            ips = sorted({
                item[4][0]
                for item in addresses
                if ":" not in item[4][0]
            })

        except OSError:
            ips = []

        tk.Label(
            self.page,
            text=f"Hostname: {hostname}",
            bg=C["bg"],
            fg=C["text"],
            font=("Segoe UI", 12)
        ).pack(anchor="w", pady=10)

        for ip in ips:

            tk.Label(
                self.page,
                text=ip,
                bg=C["bg"],
                fg=C["accent"]
            ).pack(anchor="w")

        output = tk.Text(
            self.page,
            bg=C["panel"],
            fg=C["text"],
            relief="flat",
            font=("Consolas", 9),
            height=20
        )

        output.pack(
            fill="both",
            expand=True,
            pady=15
        )

        try:

            result = subprocess.run(
                ["ipconfig", "/all"],
                capture_output=True,
                text=True,
                encoding="cp866",
                errors="replace",
                timeout=15
            )

            output.insert(
                "1.0",
                result.stdout
            )

        except Exception as exception:

            output.insert(
                "1.0",
                str(exception)
            )

        output.configure(
            state="disabled"
        )

    # ==================================================
    # BATTERY
    # ==================================================

    def show_battery(self):

        self.clear_page("Battery Information")

        self.section(
            "Battery Information",
            "Battery status, if supported."
        )

        output = tk.Text(
            self.page,
            bg=C["panel"],
            fg=C["text"],
            relief="flat",
            height=15
        )

        output.pack(
            fill="both",
            expand=True,
            pady=10
        )

        def worker():

            try:

                result = subprocess.run(
                    [
                        "powershell",
                        "-NoProfile",
                        "-Command",
                        "Get-CimInstance Win32_Battery | "
                        "Select-Object Name,EstimatedChargeRemaining,"
                        "BatteryStatus | ConvertTo-Json"
                    ],
                    capture_output=True,
                    text=True,
                    timeout=15
                )

                text = result.stdout.strip()

                if not text:
                    text = "No battery detected."

            except Exception as exception:
                text = str(exception)

            self.root.after(
                0,
                lambda: self.display_text(
                    output,
                    text
                )
            )

        threading.Thread(
            target=worker,
            daemon=True
        ).start()

    # ==================================================
    # DISK HEALTH
    # ==================================================

    def show_disk_health(self):

        self.clear_page("Disk Health")

        self.section(
            "Disk Health",
            "Windows physical disk health information."
        )

        output = tk.Text(
            self.page,
            bg=C["panel"],
            fg=C["text"],
            relief="flat",
            font=("Consolas", 10)
        )

        output.pack(
            fill="both",
            expand=True,
            pady=15
        )

        output.insert(
            "1.0",
            "Retrieving disk information..."
        )

        def worker():

            try:

                result = subprocess.run(
                    [
                        "powershell",
                        "-NoProfile",
                        "-Command",
                        "Get-PhysicalDisk | "
                        "Select-Object FriendlyName,MediaType,"
                        "HealthStatus,OperationalStatus,Size | "
                        "ConvertTo-Json"
                    ],
                    capture_output=True,
                    text=True,
                    timeout=20
                )

                text = result.stdout.strip()

                if not text:
                    text = (
                        "Disk health information unavailable.\n"
                        + result.stderr
                    )

            except Exception as exception:
                text = str(exception)

            self.root.after(
                0,
                lambda: self.display_text(
                    output,
                    text
                )
            )

        threading.Thread(
            target=worker,
            daemon=True
        ).start()

    def display_text(self, widget, text):

        try:

            widget.configure(
                state="normal"
            )

            widget.delete(
                "1.0",
                "end"
            )

            widget.insert(
                "1.0",
                text
            )

            widget.configure(
                state="disabled"
            )

        except tk.TclError:
            pass

    # ==================================================
    # STATISTICS
    # ==================================================

    def show_statistics(self):

        total, used, free = self.disk_info()

        percent = (
            used / total * 100
            if total else 0
        )

        self.clear_page("Statistics")

        self.section(
            "Disk Statistics",
            "Current system drive usage."
        )

        values = [
            ("Total Storage", total),
            ("Used Storage", used),
            ("Free Storage", free)
        ]

        for title, value in values:

            panel = tk.Frame(
                self.page,
                bg=C["card"],
                padx=20,
                pady=15
            )

            panel.pack(
                fill="x",
                pady=6
            )

            tk.Label(
                panel,
                text=title,
                bg=C["card"],
                fg=C["muted"]
            ).pack(anchor="w")

            tk.Label(
                panel,
                text=self.format_size(value),
                bg=C["card"],
                fg=C["accent"],
                font=("Segoe UI", 18, "bold")
            ).pack(anchor="w")

        self.section(
            "Drive Utilization",
            f"{percent:.2f}% occupied"
        )

        ttk.Progressbar(
            self.page,
            maximum=100,
            value=percent
        ).pack(
            fill="x",
            pady=10
        )

    # ==================================================
    # DELETION PREVIEW
    # ==================================================

    def show_temp_preview(self):

        self.clear_page("Deletion Preview")

        self.section(
            "Deletion Preview",
            "Review temporary files before deletion."
        )

        self.preview_tree = self.tree(
            self.page,
            [
                ("path", "FILE", 650),
                ("size", "SIZE", 120)
            ]
        )

        self.preview_tree.pack(
            fill="both",
            expand=True,
            pady=15
        )

        self.preview_status = tk.Label(
            self.page,
            text="Press SCAN to begin.",
            bg=C["bg"],
            fg=C["muted"]
        )

        self.preview_status.pack(anchor="w")

        buttons = tk.Frame(
            self.page,
            bg=C["bg"]
        )

        buttons.pack(anchor="w", pady=10)

        self.button(
            buttons,
            "SCAN TEMP",
            self.start_preview_scan,
            True
        ).pack(side="left", padx=4)

        self.button(
            buttons,
            "DELETE SELECTED",
            self.delete_preview_selected
        ).pack(side="left", padx=4)

    def start_preview_scan(self):

        self.preview_tree.delete(
            *self.preview_tree.get_children()
        )

        self.preview_status.configure(
            text="Scanning..."
        )

        self.background(
            self.preview_worker
        )

    def preview_worker(self):

        files = []

        temp = os.getenv("TEMP")

        if temp and os.path.isdir(temp):

            for current, dirs, filenames in os.walk(temp):

                dirs[:] = [
                    d for d in dirs
                    if not os.path.islink(
                        os.path.join(current, d)
                    )
                ]

                for filename in filenames:

                    path = os.path.join(
                        current,
                        filename
                    )

                    try:

                        if os.path.islink(path):
                            continue

                        files.append((
                            path,
                            os.path.getsize(path)
                        ))

                    except OSError:
                        pass

        self.root.after(
            0,
            lambda: self.finish_preview(files)
        )

    def finish_preview(self, files):

        protected = {
            os.path.normcase(os.path.abspath(path))
            for path in self.important_files
        }

        for path, size in files:

            normalized = os.path.normcase(
                os.path.abspath(path)
            )

            if normalized in protected:
                continue

            self.preview_tree.insert(
                "",
                "end",
                values=(
                    path,
                    self.format_size(size)
                )
            )

        self.preview_status.configure(
            text=f"Found {len(files)} temporary files."
        )

    def delete_preview_selected(self):

        selected = self.preview_tree.selection()

        if not selected:
            return

        if not messagebox.askyesno(
            "Confirm",
            f"Delete {len(selected)} selected files?",
            parent=self.root
        ):
            return

        paths = [
            self.preview_tree.item(
                item,
                "values"
            )[0]
            for item in selected
        ]

        self.background(
            self.preview_delete_worker,
            paths
        )

    def preview_delete_worker(self, paths):

        deleted = 0
        failed = 0

        protected = {
            os.path.normcase(os.path.abspath(path))
            for path in self.important_files
        }

        for path in paths:

            try:

                normalized = os.path.normcase(
                    os.path.abspath(path)
                )

                if normalized in protected:
                    continue

                if os.path.islink(path):
                    continue

                if os.path.isfile(path):
                    os.remove(path)
                    deleted += 1

            except OSError:
                failed += 1

        self.root.after(
            0,
            lambda: self.notify(
                "Deletion Complete",
                f"Deleted: {deleted}\nFailed: {failed}"
            )
        )

    # ==================================================
    # EXIT
    # ==================================================

    def close(self):

        self.root.destroy()


def main():

    root = tk.Tk()

    app = BonyaCleaner(root)

    root.mainloop()


if __name__ == "__main__":

    try:
        main()

    except KeyboardInterrupt:

        print(
            "\n[Bonya орёт:] Боняяяя! "
            "Завершаем работу!"
        )

        sys.exit(0)
