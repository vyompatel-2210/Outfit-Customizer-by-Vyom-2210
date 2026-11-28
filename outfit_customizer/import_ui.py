"""Photo import with a matching illustrated preview before anything is saved."""
from io import BytesIO
from pathlib import Path
import re
import sqlite3
import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox

import customtkinter as ctk
from PIL import Image, ImageOps

from .artwork import garment_art, normalized_photo
from .catalog import STYLES
from .models import Garment
from .photo_style import photo_palette
from .theme import ACCENT, BG, CARD, INK, LINE, MUTED
from .widgets import ScrollableFrame


class ClothingImport:
    def __init__(self, app):
        self.app = app
        self.dialog = app._dialog("Add your own illustrated clothing", "850x720")
        if self.dialog is None:
            return
        dialog = self.dialog
        dialog.grid_columnconfigure(0, weight=1)
        dialog.grid_columnconfigure(1, weight=1)
        dialog.grid_rowconfigure(0, weight=1)
        self.photo = None
        self.pending_preview = None
        dialog.protocol("WM_DELETE_WINDOW", self.close)
        self.name = tk.StringVar()
        self.color = tk.StringVar(value="#408CA8")
        self.accent = tk.StringVar(value="#EFE7D6")
        self.form = ScrollableFrame(dialog, width=405, fg_color=BG, corner_radius=0)
        self.form.grid(row=0, column=0, sticky="nsew", padx=(18, 4), pady=18)
        form = self.form
        app.label(form, "Bring your closet in.", 25, bold=True).pack(anchor="w", pady=(0, 4))
        app.label(form, "Upload one piece on a plain background.\nWe sample its colors for a matching illustration.", 12, MUTED, justify="left").pack(anchor="w", pady=(0, 13))
        app.button(form, "Upload clothing photo", self.pick_photo, width=365).pack(pady=(0, 4))
        self.photo_name = app.label(form, "PNG, JPG, or WebP · up to 20 MB", 11, MUTED, wraplength=365)
        self.photo_name.pack(pady=(0, 10))
        app.label(form, "Name", 12, MUTED).pack(anchor="w")
        ctk.CTkEntry(form, textvariable=self.name, placeholder_text="My favorite piece", width=365, height=37).pack(pady=(3, 10))
        self.category_map = {label: category for category, label in app.store.categories()}
        app.label(form, "Category", 12, MUTED).pack(anchor="w")
        self.category = ctk.CTkOptionMenu(form, values=list(self.category_map), width=365, height=36,
                                        fg_color=INK, button_color=INK, command=self.change_category)
        self.category.pack(pady=(3, 10))
        app.label(form, "Clothing shape", 12, MUTED).pack(anchor="w")
        self.shape = ctk.CTkOptionMenu(form, values=["Baseball cap"], width=365, height=36,
                                     fg_color=INK, button_color=INK, command=lambda value: self.refresh())
        self.shape.pack(pady=(3, 10))
        self.change_category(self.category.get())
        colors = ctk.CTkFrame(form, fg_color="transparent")
        colors.pack(fill="x", pady=(0, 10))
        for column, (text, variable) in enumerate((("Main color", self.color), ("Pattern color", self.accent))):
            frame = ctk.CTkFrame(colors, fg_color="transparent")
            frame.grid(row=0, column=column, padx=(0, 12))
            app.label(frame, text, 12, MUTED).pack(anchor="w")
            entry = ctk.CTkEntry(frame, textvariable=variable, width=165, height=35)
            entry.pack(pady=3)
            app.button(frame, "Pick color", lambda var=variable: self.pick_color(var), secondary=True, width=165).pack()
        app.label(form, "Pattern", 12, MUTED).pack(anchor="w")
        self.pattern = ctk.CTkOptionMenu(form, values=["Solid", "Stripes", "Checks"], width=365, height=36,
                                       fg_color=INK, button_color=INK, command=lambda value: self.refresh())
        self.pattern.pack(pady=(3, 10))
        app.label(form, "Style tag for outfit suggestions", 12, MUTED).pack(anchor="w")
        self.dress_map = {"Automatic from shape": "auto", "Casual": "casual", "Smart casual": "smart", "Formal": "formal", "Sporty": "sporty"}
        self.dress = ctk.CTkOptionMenu(form, values=list(self.dress_map), width=365, height=36, fg_color=INK, button_color=INK)
        self.dress.pack(pady=(3, 10))
        app.label(form, "Weather tag", 12, MUTED).pack(anchor="w")
        self.climate_map = {"Any weather": "any", "Warm / hot": "warm", "Cool": "cool", "Cold": "cold", "Rainy": "rain"}
        self.climate = ctk.CTkOptionMenu(form, values=list(self.climate_map), width=365, height=36, fg_color=INK, button_color=INK)
        self.climate.pack(pady=(3, 10))
        preview = ctk.CTkFrame(dialog, fg_color=CARD, corner_radius=14)
        preview.grid(row=0, column=1, sticky="nsew", padx=(10, 20), pady=20)
        app.label(preview, "YOUR MATCHING PIECE", 12, MUTED, True).pack(pady=(20, 5))
        self.result = app.image_label(preview, garment_art(Garment("preview", "hats", "", self.color.get(), "cap")), (265, 265))
        self.result.pack(padx=15, pady=(0, 5))
        self.mode = ctk.CTkOptionMenu(preview, values=["Match app illustration", "Keep original photo"], width=275, height=37,
                                    fg_color=INK, button_color=INK, command=lambda value: self.refresh())
        self.mode.pack(pady=5)
        self.source_preview = ctk.CTkLabel(preview, text="Your original photo will appear here.", text_color=MUTED, height=105)
        self.source_preview.pack(padx=15, pady=10)
        app.label(preview, "Choose the shape and pattern above.\nDetailed logos and exact cuts are simplified.", 11, MUTED, justify="center", wraplength=290).pack(padx=15)
        self.error = app.label(preview, "", 11, ACCENT, wraplength=290)
        self.error.pack(padx=15, pady=(4, 0))
        app.button(preview, "Add to my closet", self.save, width=280).pack(padx=15, pady=10)
        self.color.trace_add("write", self.debounce)
        self.accent.trace_add("write", self.debounce)
        self.refresh()

    def change_category(self, value):
        category = self.category_map[value]
        self.styles = {label: style for style, label in STYLES.get(category, (("generic", "Generic piece"),))}
        self.shape.configure(values=list(self.styles))
        self.shape.set(next(iter(self.styles)))
        if hasattr(self, "result"):
            self.refresh()

    def debounce(self, *args):
        if self.pending_preview:
            self.dialog.after_cancel(self.pending_preview)
        self.pending_preview = self.dialog.after(180, self.refresh)

    def piece(self):
        color, accent = self.color.get().strip(), self.accent.get().strip()
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", color) or not re.fullmatch(r"#[0-9a-fA-F]{6}", accent):
            raise ValueError("Use a color such as #408CA8, or choose it with Pick color.")
        image = self.photo if self.mode.get() == "Keep original photo" else None
        if self.mode.get() == "Keep original photo" and self.photo is None:
            raise ValueError("Upload a photo first, or choose Match app illustration.")
        return Garment("preview", self.category_map[self.category.get()], self.name.get(), color,
                       self.styles[self.shape.get()], image, self.photo, self.dress_map[self.dress.get()],
                       self.climate_map[self.climate.get()], self.pattern.get().lower(), accent)

    def refresh(self):
        if self.pending_preview:
            self.dialog.after_cancel(self.pending_preview)
        self.pending_preview = None
        if not self.dialog.winfo_exists():
            return
        try:
            piece = self.piece()
            self.result.configure(image=ctk.CTkImage(garment_art(piece), size=(265, 265)))
            self.error.configure(text="")
        except ValueError as problem:
            self.error.configure(text=str(problem))

    def pick_photo(self):
        path = filedialog.askopenfilename(parent=self.dialog, title="Upload a clothing photo", filetypes=[("Clothing photos", "*.png *.jpg *.jpeg *.webp"), ("All files", "*.*")])
        if not path:
            return
        try:
            photo = normalized_photo(path)
            primary, accent = photo_palette(photo)
        except (OSError, ValueError, Image.DecompressionBombError) as problem:
            messagebox.showerror("Could not read photo", str(problem), parent=self.dialog)
            return
        self.photo = photo
        self.color.set(primary)
        self.accent.set(accent)
        if not self.name.get().strip():
            self.name.set(Path(path).stem.replace("_", " ").replace("-", " ")[:80])
        self.photo_name.configure(text=Path(path).name)
        with Image.open(BytesIO(photo)) as source:
            art = ImageOps.contain(source.convert("RGBA"), (130, 105)).copy()
        self.source_preview.configure(text="", image=ctk.CTkImage(art, size=art.size))
        self.refresh()

    def save(self):
        try:
            piece = self.piece()
            item = self.app.store.add_garment(
                piece.name, piece.category, piece.color, piece.image, style=piece.style,
                source_image=piece.source_image, dress_code=piece.dress_code, climate=piece.climate,
                pattern=piece.pattern, accent=piece.accent
            )
            self.app.catalog = self.app.store.catalog()
            self.app.draft.choose(item)
            self.app.store.save_draft(self.app.draft)
        except (ValueError, sqlite3.Error) as problem:
            self.error.configure(text=str(problem))
            return
        self.close()
        self.app.show_page("Closet")

    def close(self):
        if self.pending_preview:
            self.dialog.after_cancel(self.pending_preview)
            self.pending_preview = None
        self.dialog.destroy()
