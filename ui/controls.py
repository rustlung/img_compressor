from __future__ import annotations

import tkinter as tk
from tkinter import ttk


class ControlsPanel(ttk.Frame):
    def __init__(
        self,
        master: tk.Misc,
        quality_var: tk.IntVar,
        output_var: tk.StringVar,
        on_choose_folder,
        on_start,
    ) -> None:
        super().__init__(master, padding=(0, 8, 0, 8))
        self.quality_var = quality_var
        self.output_var = output_var

        self.columnconfigure(1, weight=1)

        quality_label = ttk.Label(self, text="Качество")
        quality_label.grid(row=0, column=0, sticky="w", padx=(0, 12), pady=(0, 8))

        quality_scale = ttk.Scale(
            self,
            from_=1,
            to=100,
            orient="horizontal",
            command=self._sync_quality_label,
            variable=self.quality_var,
        )
        quality_scale.grid(row=0, column=1, sticky="ew", pady=(0, 8))

        self.quality_value = ttk.Label(self, width=4, anchor="e", text=str(self.quality_var.get()))
        self.quality_value.grid(row=0, column=2, sticky="e", padx=(12, 0), pady=(0, 8))

        output_label = ttk.Label(self, text="Папка вывода")
        output_label.grid(row=1, column=0, sticky="w", padx=(0, 12))

        output_entry = ttk.Entry(self, textvariable=self.output_var, state="readonly")
        output_entry.grid(row=1, column=1, sticky="ew")

        choose_button = ttk.Button(self, text="Выбрать папку", command=on_choose_folder)
        choose_button.grid(row=1, column=2, sticky="e", padx=(12, 0))

        self.start_button = ttk.Button(self, text="Сжать", style="Accent.TButton", command=on_start)
        self.start_button.grid(row=2, column=0, columnspan=3, sticky="ew", pady=(12, 0))

    def _sync_quality_label(self, value: str) -> None:
        self.quality_value.configure(text=str(int(float(value))))

    def set_start_enabled(self, enabled: bool) -> None:
        state = "normal" if enabled else "disabled"
        self.start_button.configure(state=state)

    def set_busy(self, busy: bool) -> None:
        if busy:
            self.start_button.configure(state="disabled")
        else:
            self.set_start_enabled(True)
