"""Utilities to visualize histogram comparisons between images."""
from __future__ import annotations

from typing import List, Sequence, Tuple

import numpy as np
import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg


def _generate_histogram_image(title: str, image: Image.Image) -> Image.Image:
    fig = Figure(figsize=(5, 3), dpi=110)
    axis = fig.add_subplot(111)
    gray = image.convert("L")
    arr = np.array(gray).flatten()
    axis.hist(arr, bins=256, range=(0, 255), color="#1f77b4", alpha=0.85)
    axis.set_title(title, fontsize=11)
    axis.set_xlabel("Intensity (0-255)", fontsize=10)
    axis.set_ylabel("Pixels", fontsize=10)
    axis.grid(alpha=0.2)
    fig.tight_layout()

    canvas = FigureCanvasAgg(fig)
    canvas.draw()
    width, height = map(int, canvas.get_width_height())
    buf = canvas.buffer_rgba()
    return Image.frombuffer("RGBA", (width, height), buf, "raw", "RGBA", 0, 1).convert("RGB")


def _compute_intensity_table(image: Image.Image) -> Sequence[Tuple[int, int]]:
    arr = np.array(image.convert("L"), dtype=np.uint8).flatten()
    values, counts = np.unique(arr, return_counts=True)
    return list(zip(values.tolist(), counts.tolist()))


def show_comparison_window(parent: tk.Tk, original_image: Image.Image, encoded_image: Image.Image) -> tk.Toplevel:
    comparison_window = tk.Toplevel(parent)
    comparison_window.title("Histogram & Intensity Comparison")
    comparison_window.geometry("1180x780")
    comparison_window.configure(bg="#f4f4f4")

    assets: List[ImageTk.PhotoImage] = []

    images = [
        ("Original Image", original_image),
        ("Encoded Image", encoded_image),
    ]

    for column, (title, image) in enumerate(images):
        comparison_window.columnconfigure(column, weight=1)

        column_frame = tk.Frame(
            comparison_window,
            bg="white",
            bd=2,
            relief="ridge",
            padx=15,
            pady=15,
        )
        column_frame.grid(row=0, column=column, padx=10, pady=10, sticky="nsew")

        hist_img = _generate_histogram_image(title, image)
        hist_photo = ImageTk.PhotoImage(hist_img)
        assets.append(hist_photo)

        hist_label = tk.Label(column_frame, image=hist_photo, bg="white")
        hist_label.pack(fill="both", expand=True)

        table_label = tk.Label(
            column_frame,
            text=f"Intensity counts for {title.lower()}",
            font=("Arial", 11, "bold"),
            bg="white",
        )
        table_label.pack(anchor="w", pady=(10, 4))

        table_frame = tk.Frame(column_frame, bg="white")
        table_frame.pack(fill="both", expand=True)

        tree = ttk.Treeview(
            table_frame,
            columns=("intensity", "count"),
            show="headings",
            height=10,
        )
        tree.heading("intensity", text="Intensity")
        tree.heading("count", text="Pixels")
        tree.column("intensity", width=80, anchor="center")
        tree.column("count", width=140, anchor="center")

        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)

        tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        for intensity, count in _compute_intensity_table(image):
            tree.insert("", "end", values=(intensity, count))

    comparison_window._assets = assets  # type: ignore[attr-defined]
    comparison_window.focus()
    return comparison_window
