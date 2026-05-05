from __future__ import annotations

import os
from pathlib import Path
import tkinter as tk
from tkinter import ttk

from PIL import Image, ImageOps, ImageTk


def format_size(size_bytes: int) -> str:
    if size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    return f"{size_bytes / (1024 * 1024):.2f} MB"


class FileList(ttk.Frame):
    def __init__(self, master: tk.Misc, on_add, on_clear, on_remove) -> None:
        super().__init__(master)
        self.on_remove = on_remove
        self._preview_refs: dict[str, ImageTk.PhotoImage] = {}
        self._item_frames: dict[str, ttk.Frame] = {}

        header = ttk.Frame(self)
        header.pack(fill="x", pady=(0, 8))

        ttk.Label(header, text="Файлы", style="SectionTitle.TLabel").pack(side="left")
        ttk.Button(header, text="Добавить файлы", command=on_add).pack(side="right")
        ttk.Button(header, text="Очистить", command=on_clear).pack(side="right", padx=(0, 8))

        self.drop_container = tk.Frame(
            self,
            bg="#f8fafc",
            highlightthickness=2,
            highlightbackground="#cbd5e1",
            highlightcolor="#16a34a",
            bd=0,
        )
        self.drop_container.pack(fill="both", expand=True)

        self.canvas = tk.Canvas(
            self.drop_container,
            background="#f8fafc",
            highlightthickness=0,
            borderwidth=0,
        )
        self.scrollbar = ttk.Scrollbar(self.drop_container, orient="vertical", command=self.canvas.yview)
        self.content = ttk.Frame(self.canvas, padding=8)

        self.content.bind("<Configure>", self._on_frame_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)

        self.canvas_window = self.canvas.create_window((0, 0), window=self.content, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")

        self.empty_label = ttk.Label(
            self.content,
            text="Перетащите изображения сюда или добавьте через кнопку",
            style="Muted.TLabel",
            anchor="center",
        )
        self.empty_label.pack(fill="both", expand=True, pady=48)

    def _on_frame_configure(self, _event=None) -> None:
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas_configure(self, event) -> None:
        self.canvas.itemconfigure(self.canvas_window, width=event.width)

    def set_drop_highlight(self, active: bool) -> None:
        color = "#16a34a" if active else "#cbd5e1"
        bg = "#ecfdf5" if active else "#f8fafc"
        self.drop_container.configure(highlightbackground=color, highlightcolor=color, bg=bg)
        self.canvas.configure(background=bg)

    def clear(self) -> None:
        for frame in self._item_frames.values():
            frame.destroy()
        self._preview_refs.clear()
        self._item_frames.clear()
        self._show_empty_state()

    def refresh(self, files: list[dict]) -> None:
        for frame in self._item_frames.values():
            frame.destroy()
        self._preview_refs.clear()
        self._item_frames.clear()

        if not files:
            self._show_empty_state()
            return

        self.empty_label.pack_forget()
        for item in files:
            self._add_row(item)

    def _show_empty_state(self) -> None:
        self.empty_label.pack(fill="both", expand=True, pady=48)

    def _add_row(self, item: dict) -> None:
        path = item["path"]
        frame = ttk.Frame(self.content, style="Card.TFrame", padding=8)
        frame.pack(fill="x", pady=(0, 8))
        frame.columnconfigure(1, weight=1)

        preview = self._load_preview(path)
        preview_label = ttk.Label(frame, image=preview)
        preview_label.grid(row=0, column=0, rowspan=2, sticky="nw", padx=(0, 12))

        name = Path(path).name
        ttk.Label(frame, text=name).grid(row=0, column=1, sticky="w")
        ttk.Label(
            frame,
            text=format_size(item["size"]),
            style="Muted.TLabel",
        ).grid(row=1, column=1, sticky="w", pady=(4, 0))

        remove_button = ttk.Button(
            frame,
            text="Удалить",
            command=lambda file_path=path: self.on_remove(file_path),
            width=10,
        )
        remove_button.grid(row=0, column=2, rowspan=2, sticky="e")

        self._preview_refs[path] = preview
        self._item_frames[path] = frame

    def _load_preview(self, path: str) -> ImageTk.PhotoImage:
        try:
            with Image.open(path) as image:
                image = ImageOps.exif_transpose(image)
                image.thumbnail((64, 64))
                preview = ImageTk.PhotoImage(image.copy())
        except Exception:
            fallback = Image.new("RGB", (64, 64), color="#e5e7eb")
            preview = ImageTk.PhotoImage(fallback)
        return preview
