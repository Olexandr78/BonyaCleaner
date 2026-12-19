import os
import shutil
import time
import sys

# Чистка содержимого папки, но саму папку не удаляем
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

def main():
    os.system("title BonyaCleaner")

    print("[Bonya орёт:] Боняяя, убираемся!\n")
    time.sleep(1)

    # Чистим мусор Windows
    clean_folder(os.getenv('TEMP'))
    clean_folder("C:\\Windows\\Temp")
    clean_folder("C:\\Windows\\Prefetch")
    clean_folder("C:\\ProgramData\\Microsoft\\Windows\\WER\\ReportQueue")

    # Чистим мессенджеры
    userprofile = os.getenv('USERPROFILE')

    # Discord
    clean_folder(os.path.join(userprofile, "AppData", "Roaming", "discord", "Cache"))
    clean_folder(os.path.join(userprofile, "AppData", "Roaming", "discord", "Code Cache"))
    clean_folder(os.path.join(userprofile, "AppData", "Roaming", "discord", "GPUCache"))

    # Telegram
    clean_folder(os.path.join(userprofile, "AppData", "Roaming", "Telegram Desktop", "tdata"))

    # Viber
    clean_folder(os.path.join(userprofile, "AppData", "Roaming", "ViberPC", "Cache"))

    print("\n[Bonya орёт:] Боняяя, всё почищено, брат!")
    time.sleep(2)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n[Bonya орёт:] Боняяя, у нас отмена!")
        sys.exit(0)