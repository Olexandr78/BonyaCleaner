import os
import shutil
import time
import sys
import tkinter as tk
from tkinter import messagebox

def clean_folder(path):
    if os.path.exists(path):
        try:
            for root, dirs, files in os.walk(path):
                for file in files:
                    try:
                        os.remove(os.path.join(root, file))
                    except Exception as e:
                        print(f"[Ошибка удаления файла] {file}: {e}")
                for dir in dirs:
                    try:
                        shutil.rmtree(os.path.join(root, dir))
                    except Exception as e:
                        print(f"[Ошибка удаления папки] {dir}: {e}")
            print(f"[Очищено] {path}")
        except Exception as e:
            print(f"[Ошибка] {path}: {e}")

def analyze_disk_usage(path):
    total, used, free = shutil.disk_usage(path)
    return f"Total: {total // (2**30)} GB, Used: {used // (2**30)} GB, Free: {free // (2**30)} GB"

def search_large_files(path, size_threshold=100 * 2**20):  # 100 MB
    large_files = []
    for root, dirs, files in os.walk(path):
        for file in files:
            file_path = os.path.join(root, file)
            if os.path.getsize(file_path) > size_threshold:
                large_files.append(file_path)
    return large_files

def clean_temp_files():
    clean_folder(os.getenv('TEMP'))
    messagebox.showinfo("Info", "Темповые файлы очищены.")

def clean_browser_caches():
    userprofile = os.getenv('USERPROFILE')
    browsers = {
        "Chrome": os.path.join(userprofile, "AppData", "Local", "Google", "Chrome", "User Data", "Default", "Cache"),
        "Firefox": os.path.join(userprofile, "AppData", "Roaming", "Mozilla", "Firefox", "Profiles", "*default-release*", "cache2"),
        "Edge": os.path.join(userprofile, "AppData", "Local", "Microsoft", "Edge", "User Data", "Default", "Cache")
    }
    for browser, cache_path in browsers.items():
        clean_folder(cache_path)
        messagebox.showinfo("Info", f"{browser} кэши очищены.")

def analyze_disk():
    disk_path = os.getenv('TEMP')
    disk_usage_info = analyze_disk_usage(disk_path)
    messagebox.showinfo("Disk Usage", disk_usage_info)

def find_large_files():
    large_files = search_large_files(os.getenv('TEMP'))
    if large_files:
        messagebox.showinfo("Large Files", "\n".join(large_files))
    else:
        messagebox.showinfo("Info", "Нет больших файлов.")

def manage_startup():
    userprofile = os.getenv('USERPROFILE')
    startup_path = os.path.join(userprofile, "AppData", "Roaming", "Microsoft", "Windows", "Start Menu", "Programs", "Startup")
    clean_folder(startup_path)
    messagebox.showinfo("Info", "Автозагрузка очищена.")

def analyze_installed_programs():
    programs = []
    for root, dirs, files in os.walk("C:\\Program Files"):
        for dir in dirs:
            programs.append(dir)
    messagebox.showinfo("Installed Programs", "\n".join(programs))

def check_free_space():
    disk_path = os.getenv('TEMP')
    total, used, free = shutil.disk_usage(disk_path)
    messagebox.showinfo("Free Space", f"Свободное пространство: {free // (2**30)} GB")

def preview_deletion():
    # Placeholder for preview deletion functionality
    messagebox.showinfo("Info", "Предварительный просмотр удаления. Реализуйте это по мере необходимости.")

def protect_important_files():
    # Placeholder for protecting important files functionality
    messagebox.showinfo("Info", "Защита важных файлов. Реализуйте это по мере необходимости.")

def update_statistics():
    disk_path = os.getenv('TEMP')
    total, used, free = shutil.disk_usage(disk_path)
    messagebox.showinfo("Statistics", f"Общее пространство: {total // (2**30)} GB, Использовано: {used // (2**30)} GB, Свободно: {free // (2**30)} GB")

def main():
    root = tk.Tk()
    root.title("BonyaCleaner")

    btn_clean_temp = tk.Button(root, text="Очистить временные файлы", command=clean_temp_files)
    btn_clean_temp.pack(pady=10)

    btn_clean_browser_caches = tk.Button(root, text="Очистить кэши браузеров", command=clean_browser_caches)
    btn_clean_browser_caches.pack(pady=10)

    btn_analyze_disk = tk.Button(root, text="Анализировать место на диске", command=analyze_disk)
    btn_analyze_disk.pack(pady=10)

    btn_find_large_files = tk.Button(root, text="Найти большие файлы", command=find_large_files)
    btn_find_large_files.pack(pady=10)

    btn_manage_startup = tk.Button(root, text="Управление автозагрузкой", command=manage_startup)
    btn_manage_startup.pack(pady=10)

    btn_analyze_installed_programs = tk.Button(root, text="Анализ установленных программ", command=analyze_installed_programs)
    btn_analyze_installed_programs.pack(pady=10)

    btn_check_free_space = tk.Button(root, text="Проверить свободное место", command=check_free_space)
    btn_check_free_space.pack(pady=10)

    btn_preview_deletion = tk.Button(root, text="Предварительный просмотр удаления", command=preview_deletion)
    btn_preview_deletion.pack(pady=10)

    btn_protect_important_files = tk.Button(root, text="Защита важных файлов", command=protect_important_files)
    btn_protect_important_files.pack(pady=10)

    btn_update_statistics = tk.Button(root, text="Обновить статистику", command=update_statistics)
    btn_update_statistics.pack(pady=10)

    root.mainloop()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n[Bonya орёт:] Боняяя, у нас отмена!")
        sys.exit(0)
