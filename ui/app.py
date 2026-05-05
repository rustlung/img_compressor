from __future__ import annotations

import os
from pathlib import Path
import queue
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from PIL import UnidentifiedImageError
from tkinterdnd2 import DND_FILES, TkinterDnD

from core.compressor import SUPPORTED_EXTENSIONS, build_output_path, compress_image
from ui.controls import ControlsPanel
from ui.file_list import FileList, format_size
from utils.dnd import split_dnd_files


class MainWindow(TkinterDnD.Tk):
    """Main application window with native drag and drop support."""


class ImageCompressorApp:
    def __init__(self) -> None:
        self.root = MainWindow()
        self.root.title("Image Compressor")
        self.root.minsize(700, 500)
        self.root.geometry("860x620")

        self.files: list[dict] = []
        self.file_index: set[str] = set()
        self.result_queue: queue.Queue = queue.Queue()
        self.worker_thread: threading.Thread | None = None

        self.quality_var = tk.IntVar(value=80)
        self.output_var = tk.StringVar(value="Папка будет выбрана автоматически")
        self.status_var = tk.StringVar(value="Добавьте PNG или JPEG изображения для начала.")
        self.progress_var = tk.DoubleVar(value=0)

        self._configure_styles()
        self._build_layout()
        self._bind_drop_target()

    def _configure_styles(self) -> None:
        style = ttk.Style(self.root)
        style.theme_use("clam")

        self.root.configure(bg="#f1f5f9")

        style.configure("TFrame", background="#f1f5f9")
        style.configure("Card.TFrame", background="#ffffff", relief="flat")
        style.configure("TLabel", background="#f1f5f9", font=("Segoe UI", 10))
        style.configure("SectionTitle.TLabel", font=("Segoe UI", 11, "bold"), foreground="#0f172a")
        style.configure("Muted.TLabel", foreground="#64748b")
        style.configure("TButton", font=("Segoe UI", 10), padding=(12, 8))
        style.configure(
            "Accent.TButton",
            font=("Segoe UI", 10, "bold"),
            padding=(12, 10),
            background="#16a34a",
            foreground="#ffffff",
            bordercolor="#15803d",
            focuscolor="#16a34a",
        )
        style.map(
            "Accent.TButton",
            background=[("active", "#15803d"), ("disabled", "#94a3b8")],
            foreground=[("disabled", "#e2e8f0")],
        )
        style.configure("TProgressbar", troughcolor="#dbeafe", background="#16a34a", bordercolor="#dbeafe")

    def _build_layout(self) -> None:
        container = ttk.Frame(self.root, padding=16)
        container.pack(fill="both", expand=True)
        container.columnconfigure(0, weight=1)
        container.rowconfigure(1, weight=1)

        header = ttk.Label(container, text="Пакетное сжатие изображений", style="SectionTitle.TLabel")
        header.grid(row=0, column=0, sticky="w", pady=(0, 12))

        self.file_list = FileList(
            container,
            on_add=self.add_files_via_dialog,
            on_clear=self.clear_files,
            on_remove=self.remove_file,
        )
        self.file_list.grid(row=1, column=0, sticky="nsew")

        self.controls = ControlsPanel(
            container,
            quality_var=self.quality_var,
            output_var=self.output_var,
            on_choose_folder=self.choose_output_folder,
            on_start=self.start_compression,
        )
        self.controls.grid(row=2, column=0, sticky="ew", pady=(12, 0))
        self.controls.set_start_enabled(False)

        progress_frame = ttk.Frame(container)
        progress_frame.grid(row=3, column=0, sticky="ew", pady=(12, 0))
        progress_frame.columnconfigure(0, weight=1)

        self.progress_bar = ttk.Progressbar(progress_frame, maximum=100, variable=self.progress_var)
        self.progress_bar.grid(row=0, column=0, sticky="ew")

        status = ttk.Label(container, textvariable=self.status_var, style="Muted.TLabel")
        status.grid(row=4, column=0, sticky="ew", pady=(12, 0))

    def _bind_drop_target(self) -> None:
        drop_widgets = [self.root, self.file_list.drop_container, self.file_list.canvas]
        for widget in drop_widgets:
            widget.drop_target_register(DND_FILES)
            widget.dnd_bind("<<DragEnter>>", self._on_drag_enter)
            widget.dnd_bind("<<DragLeave>>", self._on_drag_leave)
            widget.dnd_bind("<<DropEnter>>", self._on_drag_enter)
            widget.dnd_bind("<<DropLeave>>", self._on_drag_leave)
            widget.dnd_bind("<<Drop>>", self._on_drop)

    def _on_drag_enter(self, _event):
        self.file_list.set_drop_highlight(True)
        return "break"

    def _on_drag_leave(self, _event):
        self.file_list.set_drop_highlight(False)
        return "break"

    def _on_drop(self, event):
        self.file_list.set_drop_highlight(False)
        self.add_file_paths(split_dnd_files(event.data))
        return "break"

    def add_files_via_dialog(self) -> None:
        file_paths = filedialog.askopenfilenames(
            title="Выберите изображения",
            filetypes=[
                ("Изображения", "*.png *.jpg *.jpeg"),
                ("PNG", "*.png"),
                ("JPEG", "*.jpg *.jpeg"),
            ],
        )
        self.add_file_paths(list(file_paths))

    def add_file_paths(self, file_paths: list[str]) -> None:
        added_count = 0
        invalid_files: list[str] = []

        for raw_path in file_paths:
            path = str(Path(raw_path).resolve())
            if not os.path.isfile(path):
                continue

            if Path(path).suffix.lower() not in SUPPORTED_EXTENSIONS:
                invalid_files.append(Path(path).name)
                continue

            if path in self.file_index:
                continue

            try:
                size = os.path.getsize(path)
            except OSError:
                continue

            self.files.append({"path": path, "size": size})
            self.file_index.add(path)
            added_count += 1

        if not self.output_var.get() or self.output_var.get() == "Папка будет выбрана автоматически":
            self._set_default_output_dir()

        self.file_list.refresh(self.files)
        self.controls.set_start_enabled(bool(self.files))

        if invalid_files:
            messagebox.showwarning(
                "Некорректные файлы",
                "Пропущены неподдерживаемые файлы:\n" + "\n".join(invalid_files[:10]),
            )

        if added_count:
            self.status_var.set(f"Добавлено файлов: {len(self.files)}.")
        elif self.files:
            self.status_var.set("Новые файлы не добавлены: дубликаты были пропущены.")

    def remove_file(self, path: str) -> None:
        self.files = [item for item in self.files if item["path"] != path]
        self.file_index.discard(path)
        self.file_list.refresh(self.files)
        self.controls.set_start_enabled(bool(self.files))
        if not self.files:
            self.output_var.set("Папка будет выбрана автоматически")
            self.status_var.set("Список файлов очищен.")

    def clear_files(self) -> None:
        self.files.clear()
        self.file_index.clear()
        self.file_list.clear()
        self.progress_var.set(0)
        self.output_var.set("Папка будет выбрана автоматически")
        self.controls.set_start_enabled(False)
        self.status_var.set("Список файлов очищен.")

    def _set_default_output_dir(self) -> None:
        if not self.files:
            return
        first_parent = Path(self.files[0]["path"]).parent
        default_dir = first_parent / "compressed"
        self.output_var.set(str(default_dir))

    def choose_output_folder(self) -> None:
        initial_dir = None
        current = self.output_var.get()
        if current and current != "Папка будет выбрана автоматически":
            initial_dir = current
        elif self.files:
            initial_dir = str(Path(self.files[0]["path"]).parent)

        selected = filedialog.askdirectory(title="Выберите папку вывода", initialdir=initial_dir)
        if selected:
            self.output_var.set(selected)

    def start_compression(self) -> None:
        if not self.files:
            return

        output_dir = self.output_var.get()
        if not output_dir or output_dir == "Папка будет выбрана автоматически":
            self._set_default_output_dir()
            output_dir = self.output_var.get()

        if not output_dir:
            messagebox.showerror("Ошибка", "Не удалось определить папку вывода.")
            return

        output_path = Path(output_dir)
        if output_path.exists() and not output_path.is_dir():
            messagebox.showerror("Ошибка", "Указанный путь вывода не является папкой.")
            return

        try:
            output_path.mkdir(parents=True, exist_ok=True)
            test_file = output_path / ".write_test"
            with open(test_file, "w", encoding="utf-8") as handle:
                handle.write("ok")
            test_file.unlink()
        except OSError as exc:
            messagebox.showerror("Ошибка", f"Папка вывода недоступна:\n{exc}")
            return

        if self.worker_thread and self.worker_thread.is_alive():
            return

        self.progress_var.set(0)
        self.controls.set_busy(True)
        self.status_var.set("Сжатие запущено...")

        payload = {
            "files": list(self.files),
            "quality": int(self.quality_var.get()),
            "output_dir": str(output_path),
        }
        self.worker_thread = threading.Thread(target=self._compress_worker, args=(payload,), daemon=True)
        self.worker_thread.start()
        self.root.after(100, self._poll_worker_queue)

    def _compress_worker(self, payload: dict) -> None:
        files = payload["files"]
        quality = payload["quality"]
        output_dir = payload["output_dir"]

        processed = 0
        failed: list[str] = []
        original_total = 0
        compressed_total = 0

        for index, item in enumerate(files, start=1):
            source_path = item["path"]
            try:
                destination = build_output_path(output_dir, source_path)
                result = compress_image(source_path, destination, quality=quality)
                processed += 1
                original_total += result["original_size"]
                compressed_total += result["compressed_size"]
            except (OSError, UnidentifiedImageError, ValueError) as exc:
                failed.append(f"{Path(source_path).name}: {exc}")

            progress = round(index / len(files) * 100, 1)
            self.result_queue.put(("progress", progress, index, len(files)))

        saved_percent = round((1 - compressed_total / original_total) * 100, 1) if original_total else 0.0
        self.result_queue.put(
            (
                "done",
                {
                    "processed": processed,
                    "failed": failed,
                    "original_total": original_total,
                    "compressed_total": compressed_total,
                    "saved_percent": saved_percent,
                },
            )
        )

    def _poll_worker_queue(self) -> None:
        try:
            while True:
                message = self.result_queue.get_nowait()
                kind = message[0]

                if kind == "progress":
                    _, progress, current, total = message
                    self.progress_var.set(progress)
                    self.status_var.set(f"Обработка: {current}/{total}")
                elif kind == "done":
                    _, summary = message
                    self._handle_completion(summary)
                    return
        except queue.Empty:
            pass

        if self.worker_thread and self.worker_thread.is_alive():
            self.root.after(100, self._poll_worker_queue)
        else:
            self.controls.set_start_enabled(bool(self.files))

    def _handle_completion(self, summary: dict) -> None:
        self.controls.set_start_enabled(bool(self.files))

        processed = summary["processed"]
        original_total = summary["original_total"]
        compressed_total = summary["compressed_total"]
        saved_percent = summary["saved_percent"]
        failed = summary["failed"]

        result_text = (
            f"Готово. Обработано: {processed}. "
            f"Было: {format_size(original_total)}, стало: {format_size(compressed_total)}, "
            f"экономия: {saved_percent}%."
        )
        self.status_var.set(result_text)

        if failed:
            messagebox.showwarning(
                "Обработка завершена с предупреждениями",
                result_text + "\n\nПропущенные файлы:\n" + "\n".join(failed[:15]),
            )
        else:
            messagebox.showinfo("Сжатие завершено", result_text)

    def run(self) -> None:
        self.root.mainloop()
