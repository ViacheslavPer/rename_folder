import os
import re
import json
import shutil
from datetime import datetime

# ---------------- ТРАНСЛИТ ----------------
translit_map = {
    'а': 'a','б': 'b','в': 'v','г': 'g','д': 'd','е': 'e','ё': 'e','ж': 'zh',
    'з': 'z','и': 'i','й': 'y','к': 'k','л': 'l','м': 'm','н': 'n','о': 'o',
    'п': 'p','р': 'r','с': 's','т': 't','у': 'u','ф': 'f','х': 'h','ц': 'ts',
    'ч': 'ch','ш': 'sh','щ': 'sh','ъ': '', 'ы': 'y', 'ь': '',
    'э': 'e','ю': 'yu','я': 'ya',

    'А': 'A','Б': 'B','В': 'V','Г': 'G','Д': 'D','Е': 'E','Ё': 'E','Ж': 'Zh',
    'З': 'Z','И': 'I','Й': 'Y','К': 'K','Л': 'L','М': 'M','Н': 'N','О': 'O',
    'П': 'P','Р': 'R','С': 'S','Т': 'T','У': 'U','Ф': 'F','Х': 'H','Ц': 'Ts',
    'Ч': 'Ch','Ш': 'Sh','Щ': 'Sh','Ъ': '', 'Ы': 'Y', 'Ь': '',
    'Э': 'E','Ю': 'Yu','Я': 'Ya'
}

def transliterate(text):
    return ''.join(translit_map.get(ch, ch) for ch in text)

def normalize_name(name):
    name = re.sub(r'\s*([-–—_,.()!])\s*', r'\1', name)
    name = re.sub(r'\s+', '_', name)
    name = re.sub(r'_+', '_', name)
    return name


# ----------- подготовка рабочей среды ----------
def prepare_workspace(folder, dry_run):
    parent = os.path.dirname(folder)
    base = os.path.basename(folder)

    container = os.path.join(parent, base + "_renamed")

    if not os.path.exists(container):
        os.mkdir(container)

    new_root = os.path.join(container, base)

    if not dry_run:
        if not os.path.exists(new_root):
            shutil.move(folder, container)
    else:
        print("[DRY RUN] Папка не переносится. Работаем по старому пути.")

    return container, new_root if not dry_run else folder


# ---------------- РЕКУРСИВНЫЙ РЕНЕЙМ ----------------
def rename_recursive(root, dry_run):
    backup = []

    for current_path, dirs, files in os.walk(root, topdown=False):
        for f in files:
            old_full = os.path.join(current_path, f)
            new_name = normalize_name(transliterate(f))
            new_full = os.path.join(current_path, new_name)

            if old_full != new_full:
                print(f"[FILE] {f} -> {new_name}")
                backup.append({"type": "file", "old": old_full, "new": new_full})
                if not dry_run:
                    os.rename(old_full, new_full)

        for d in dirs:
            old_full = os.path.join(current_path, d)
            new_name = normalize_name(transliterate(d))
            new_full = os.path.join(current_path, new_name)

            if old_full != new_full:
                print(f"[DIR]  {d} -> {new_name}")
                backup.append({"type": "dir", "old": old_full, "new": new_full})
                if not dry_run:
                    os.rename(old_full, new_full)

    return backup


# ------------------- RESTORE -------------------
def restore_from_backup(backup_file):
    if not os.path.exists(backup_file):
        print("Бэкап файл не найден!")
        return

    with open(backup_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    items = data["items"]
    working_dir = data["working_directory"]
    original_input_path = data["original_folder_input"]

    # 1️⃣ Восстанавливаем имена файлов и папок
    for item in reversed(items):
        if os.path.exists(item["new"]):
            print(f"Восстанавливаю {item['new']} -> {item['old']}")
            os.rename(item["new"], item["old"])
        else:
            print(f"Пропущено (нет файла): {item['new']}")

    # 2️⃣ Возвращаем папку назад
    container_dir = os.path.dirname(working_dir)

    if os.path.exists(working_dir):
        print(f"\nВозвращаем папку назад: {working_dir} -> {original_input_path}")
        shutil.move(working_dir, os.path.dirname(original_input_path))

    # 3️⃣ Удаляем контейнер
    if os.path.exists(container_dir):
        print(f"Удаляю контейнер: {container_dir}")
        shutil.rmtree(container_dir)

    print("\nГотово! Вся структура полностью восстановлена.")


# ---------------- MAIN ----------------
def main():
    mode = input("Выберите режим: (1 = rename, 2 = restore): ").strip()

    if mode == "2":
        backup_file = input("Введите путь к backup.json: ").strip()
        restore_from_backup(backup_file)
        return

    folder = input("Введите путь к папке: ").strip()
    dry_run = input("Включить dry-run? (y/n): ").lower() == "y"

    if not os.path.exists(folder):
        print("Такой папки не существует!")
        return

    container_dir, work_dir = prepare_workspace(folder, dry_run)

    print("\nНачинаю обработку...\n")

    backup = rename_recursive(work_dir, dry_run)

    base = os.path.basename(folder.rstrip("/"))
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M")
    backup_file = os.path.join(container_dir, f"{base}_{timestamp}.json")

    data = {
        "original_folder_input": folder,
        "working_directory": work_dir,
        "dry_run": dry_run,
        "items": backup
    }

    with open(backup_file, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    if dry_run:
        print("\n[DRY RUN] Бэкап создан, но ничего не переименовано")
    else:
        print("\nГотово! Всё переименовано")

    print(f"Backup файл: {backup_file}")


if __name__ == "__main__":
    main()