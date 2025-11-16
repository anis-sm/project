import os
import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk, ImageOps

from comparison import show_comparison_window
from stego import hide_message_with_dct

SECTION_SIZE = (360, 360)
SECTION_COUNT = 2
SECTION_IMAGE_SIZES = [
    (340, 340),
    (340, 340)
]

root: tk.Tk | None = None

section_image_labels: list[tk.Label] = []
section_images = [None] * SECTION_COUNT
section_original_images = [None] * SECTION_COUNT

message_text_widget: tk.Text | None = None
status_var: tk.StringVar | None = None
action_buttons_frame: tk.Frame | None = None
embed_button: tk.Button | None = None
save_button_section_two: tk.Button | None = None


def _reset_ui_state() -> None:
    section_image_labels.clear()
    for idx in range(SECTION_COUNT):
        section_images[idx] = None
        section_original_images[idx] = None

    global message_text_widget, status_var, action_buttons_frame, embed_button, save_button_section_two
    message_text_widget = None
    status_var = None
    action_buttons_frame = None
    embed_button = None
    save_button_section_two = None


def _get_target_label_size(section_index: int) -> tuple[int, int]:
    if 0 <= section_index < len(SECTION_IMAGE_SIZES):
        return SECTION_IMAGE_SIZES[section_index]
    return SECTION_SIZE


def _display_image_on_label(section_index: int, image: Image.Image) -> None:
    target_width, target_height = _get_target_label_size(section_index)
    if image.size != (target_width, target_height):
        to_render = ImageOps.fit(image, (target_width, target_height), Image.LANCZOS)
    else:
        to_render = image

    section_images[section_index] = ImageTk.PhotoImage(to_render)
    section_image_labels[section_index].config(image=section_images[section_index], text="")


def _display_text_on_section(section_index: int, text: str) -> None:
    section_images[section_index] = None
    wrap = max(_get_target_label_size(section_index)[0] - 20, 100)
    section_image_labels[section_index].config(
        image="",
        text=text,
        wraplength=wrap,
        justify="left"
    )


def _ensure_action_buttons_visible() -> None:
    if action_buttons_frame is None:
        return
    if not action_buttons_frame.winfo_ismapped():
        action_buttons_frame.pack(fill="x", pady=(10, 0))
    if embed_button is not None:
        embed_button.config(state="normal")


def _show_save_button() -> None:
    if save_button_section_two is None:
        return
    if not save_button_section_two.winfo_manager():
        save_button_section_two.pack(pady=10, fill="x")
    save_button_section_two.config(state="normal")


def _hide_save_button() -> None:
    if save_button_section_two is None:
        return
    if save_button_section_two.winfo_manager():
        save_button_section_two.pack_forget()


def import_image(section_index: int) -> None:
    file_path = filedialog.askopenfilename(
        title="Select an Image",
        filetypes=[("Image files", "*.jpg *.jpeg *.png *.bmp *.gif")]
    )

    if file_path:
        img = Image.open(file_path).convert("RGB")

        section_original_images[section_index] = img.copy()
        _display_image_on_label(section_index, img)
        if section_index == 0:
            _ensure_action_buttons_visible()
            section_original_images[1] = None
            section_images[1] = None
            _display_text_on_section(1, "No output available yet.")
            _hide_save_button()


def save_embedded_image() -> None:
    if section_original_images[1] is None:
        messagebox.showerror("No Embedded Image", "Please embed a message before saving.")
        return

    file_path = filedialog.asksaveasfilename(
        title="Save Embedded Image",
        defaultextension=".png",
        filetypes=[
            ("PNG Image", "*.png"),
            ("Bitmap Image", "*.bmp"),
            ("TIFF Image", "*.tiff *.tif")
        ]
    )

    if not file_path:
        return

    _, ext = os.path.splitext(file_path)
    ext = ext.lower()
    lossless_exts = {".png", ".bmp", ".tiff", ".tif"}
    if not ext:
        file_path += ".png"
        ext = ".png"
    if ext not in lossless_exts:
        messagebox.showerror(
            "Use a lossless format",
            "Please save the embedded image as PNG, BMP, or TIFF so the hidden message remains intact."
        )
        return

    section_original_images[1].save(file_path)
    if status_var is not None:
        status_var.set(f"Embedded image saved to {file_path}.")
    messagebox.showinfo("Image Saved", f"Embedded image saved to:\n{file_path}")


def embed_message_into_section_two() -> None:
    if section_original_images[0] is None:
        messagebox.showerror("Missing Image", "Load an image into Section 1 first.")
        return

    if message_text_widget is None:
        messagebox.showerror("Input Missing", "Message input field not found.")
        return

    message = message_text_widget.get("1.0", "end").strip()
    if not message:
        messagebox.showerror("No Message", "Please enter a message to hide.")
        return

    try:
        encoded = hide_message_with_dct(section_original_images[0], message)
    except ValueError as exc:
        messagebox.showerror("Embedding Error", str(exc))
        return

    section_original_images[1] = encoded.copy()
    _display_image_on_label(1, encoded)
    if status_var is not None:
        status_var.set("Message successfully embedded into Section 2.")
    _show_save_button()


def handle_show_comparison() -> None:
    if section_original_images[0] is None:
        messagebox.showerror("Missing Image", "Load an image into Section 1 first.")
        return

    if section_original_images[1] is None:
        messagebox.showerror(
            "Missing Encoded Image",
            "Embed a message to generate the comparison image in Section 2."
        )
        return

    if root is None:
        messagebox.showerror("Window Error", "Main window is not available yet.")
        return

    show_comparison_window(root, section_original_images[0], section_original_images[1])


def build_main_window() -> None:
    global root, status_var, action_buttons_frame, embed_button, message_text_widget, save_button_section_two

    _reset_ui_state()
    root = tk.Tk()
    root.title("Image Importer")
    root.geometry("1800x820")
    root.resizable(True, True)
    root.configure(bg="#f4f4f4")

    status_var = tk.StringVar(master=root, value="")

    main_frame = tk.Frame(root, bg="#f4f4f4", padx=20, pady=20)
    main_frame.pack(fill="both", expand=True)

    title_label = tk.Label(
        main_frame,
        text="Import Images",
        font=("Arial", 20, "bold"),
        bg="#f4f4f4"
    )
    title_label.pack(anchor="w")

    subtitle_label = tk.Label(
        main_frame,
        text="Each section can load a different image.",
        font=("Arial", 12),
        bg="#f4f4f4"
    )
    subtitle_label.pack(anchor="w", pady=(0, 15))

    sections_frame = tk.Frame(main_frame, bg="#f4f4f4")
    sections_frame.pack(fill="both", expand=True)

    for column in range(SECTION_COUNT):
        sections_frame.columnconfigure(column, weight=1, uniform="sections")

        section_container = tk.Frame(
            sections_frame,
            bg="white",
            bd=2,
            relief="ridge",
            padx=15,
            pady=15
        )
        section_container.grid(row=0, column=column, padx=10, sticky="nsew")

        header = tk.Label(
            section_container,
            text=f"Section {column + 1}",
            font=("Arial", 14, "bold"),
            bg="white"
        )
        header.pack(anchor="w")

        display_width, display_height = _get_target_label_size(column)

        display_frame = tk.Frame(
            section_container,
            width=display_width,
            height=display_height,
            bg="#f2f2f2",
            relief="sunken",
            bd=1
        )
        display_frame.pack(fill="both", expand=True)
        display_frame.pack_propagate(False)

        image_label = tk.Label(
            display_frame,
            text="No image loaded",
            font=("Arial", 11),
            bg="#f2f2f2"
        )
        image_label.pack(fill="both", expand=True)

        section_image_labels.append(image_label)

        if column == 0:
            import_btn = tk.Button(
                section_container,
                text="Select Image",
                font=("Arial", 12),
                command=lambda idx=column: import_image(idx)
            )
            import_btn.pack(pady=10, fill="x")

            message_label = tk.Label(
                section_container,
                text="Message to hide",
                font=("Arial", 11),
                bg="white"
            )
            message_label.pack(anchor="w", pady=(10, 2))

            message_entry = tk.Text(
                section_container,
                height=4,
                wrap="word",
                font=("Arial", 11)
            )
            message_entry.pack(fill="x")

            action_buttons_frame = tk.Frame(section_container, bg="white")
            action_buttons_frame.pack(fill="x", pady=(10, 0))

            embed_button = tk.Button(
                action_buttons_frame,
                text="Embed message into Section 2",
                font=("Arial", 11),
                command=embed_message_into_section_two,
                state="disabled"
            )
            embed_button.pack(pady=(10, 5), fill="x")

            message_text_widget = message_entry
        else:
            save_button_section_two = tk.Button(
                section_container,
                text="Save embedded image",
                font=("Arial", 11),
                command=save_embedded_image
            )

    comparison_btn = tk.Button(
        main_frame,
        text="Show comparison",
        font=("Arial", 12, "bold"),
        command=handle_show_comparison
    )
    comparison_btn.pack(anchor="e", pady=(15, 0))

    status_label = tk.Label(
        main_frame,
        textvariable=status_var,
        font=("Arial", 11),
        fg="#1a7f37",
        bg="#f4f4f4"
    )
    status_label.pack(anchor="w", pady=(15, 0))

    root.mainloop()


def show_intro_window() -> bool:
    intro = tk.Tk()
    intro.title("LSB Adaptative using DCT")
    intro.configure(bg="white")
    intro.geometry("720x420")
    intro.minsize(620, 360)

    started = {"value": False}

    def start_app() -> None:
        started["value"] = True
        intro.destroy()

    def on_close() -> None:
        intro.destroy()

    intro.protocol("WM_DELETE_WINDOW", on_close)

    container = tk.Frame(intro, bg="white", padx=40, pady=40)
    container.pack(fill="both", expand=True)

    title_label = tk.Label(
        container,
        text="LSB Adaptative using DCT",
        font=("Arial", 28, "bold"),
        bg="white"
    )
    title_label.pack(pady=(20, 30))

    start_button = tk.Button(
        container,
        text="Start Now",
        font=("Arial", 14, "bold"),
        bg="#1a7f37",
        fg="white",
        relief="ridge",
        padx=30,
        pady=10,
        command=start_app
    )
    start_button.pack()

    info_frame = tk.Frame(container, bg="white")
    info_frame.pack(fill="x", expand=True, pady=(60, 0))

    left_label = tk.Label(
        info_frame,
        text="Made by :\nSMIRA Anis\nSaadalah Dhia Eddine\nTelili Akram Abdelraouf",
        font=("Arial", 12),
        justify="left",
        bg="white"
    )
    left_label.pack(side="left", anchor="w")

    right_label = tk.Label(
        info_frame,
        text="Supervised by :\nPf Hamissi Sabra",
        font=("Arial", 12),
        justify="right",
        bg="white"
    )
    right_label.pack(side="right", anchor="e")

    intro.mainloop()
    return started["value"]


def main() -> None:
    if not show_intro_window():
        return
    build_main_window()


if __name__ == "__main__":
    main()