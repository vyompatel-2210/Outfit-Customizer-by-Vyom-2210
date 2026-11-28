"""CustomTkinter screens and user actions. Data and selection rules live in other modules."""
from datetime import datetime
from pathlib import Path
import sqlite3
from tkinter import filedialog, messagebox

import customtkinter as ctk

from .artwork import garment_art, outfit_art
from .storage import WardrobeStore
from .theme import ACCENT, ACCENT_HOVER, BG, CARD, INK, LINE, MUTED, PALE
from .widgets import ScrollableFrame


class OutfitApp(ctk.CTk):
    def __init__(self, data_dir: Path):
        ctk.set_appearance_mode("light")
        super().__init__()
        self.title("Outfit Customizer 2.0 | Vyom")
        width, height = min(1300, self.winfo_screenwidth() - 60), min(850, self.winfo_screenheight() - 100)
        self.geometry(f"{width}x{height}")
        self.minsize(1080, 700)
        self.configure(fg_color=BG)
        self.data_dir = Path(data_dir)
        self.store = WardrobeStore(self.data_dir / "wardrobe.db")
        self.catalog = self.store.catalog()
        self.draft = self.store.load_draft()
        self.page = "Home"
        self.active_dialog = None
        self.planner_state = {}
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self._build_sidebar()
        self.body = ctk.CTkFrame(self, fg_color=BG, corner_radius=0)
        self.body.grid(row=0, column=1, sticky="nsew", padx=28, pady=25)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.bind("<Control-s>", lambda event: self.save_dialog())
        self.bind("<Control-r>", lambda event: self.randomize())
        self.show_page("Home")

    def label(self, parent, text, size=14, color=INK, bold=False, **kwargs):
        return ctk.CTkLabel(parent, text=text, text_color=color, font=("Segoe UI", size, "bold" if bold else "normal"), **kwargs)

    def button(self, parent, text, command, secondary=False, **kwargs):
        return ctk.CTkButton(
            parent, text=text, command=command, height=40, corner_radius=10,
            fg_color=PALE if secondary else ACCENT,
            hover_color=LINE if secondary else ACCENT_HOVER,
            text_color=INK if secondary else "#FFFFFF", font=("Segoe UI", 13, "bold"), **kwargs,
        )

    def _build_sidebar(self):
        sidebar = ctk.CTkFrame(self, width=190, corner_radius=0, fg_color=INK)
        sidebar.grid(row=0, column=0, sticky="ns")
        sidebar.grid_propagate(False)
        sidebar.grid_rowconfigure(7, weight=1)
        self.label(sidebar, "OC /", 36, "#E5AD86", True).grid(row=0, column=0, padx=25, pady=(30, 0), sticky="w")
        self.label(sidebar, "OUTFIT\nCUSTOMIZER", 17, "#FFFFFF", True, justify="left").grid(row=1, column=0, padx=25, pady=(3, 35), sticky="w")
        self.nav_buttons = {}
        for row, name in enumerate(("Home", "Closet", "Wardrobe", "Saved outfits", "Outfit planner"), start=2):
            button = ctk.CTkButton(sidebar, text=name, anchor="w", width=154, height=43, corner_radius=9,
                                   fg_color="transparent", hover_color="#3D534A", text_color="#FFFFFF",
                                   font=("Segoe UI", 14), command=lambda target=name: self.show_page(target))
            button.grid(row=row, column=0, padx=18, pady=4)
            self.nav_buttons[name] = button
        self.sidebar_count = self.label(sidebar, "", 12, "#C1CCBF", justify="left")
        self.sidebar_count.grid(row=8, column=0, padx=25, pady=(10, 18), sticky="w")
        self.label(sidebar, "Made for your everyday.\nBy Vyom Patel", 11, "#B1BFB2", justify="left").grid(row=9, column=0, padx=25, pady=(0, 24), sticky="w")

    def selected(self):
        return [item for category, items in self.catalog.items() for item in items if self.draft.items.get(category) == item.id]

    def show_page(self, page):
        if self.page == "Outfit planner" and hasattr(self, "planner_view"):
            self.planner_view.remember_form()
        self.page = page
        for widget in self.body.winfo_children():
            widget.destroy()
        # Reset row weights left by the previous screen.
        for row in range(8):
            self.body.grid_rowconfigure(row, weight=0)
        for column in range(6):
            self.body.grid_columnconfigure(column, weight=0)
        self.body.grid_columnconfigure(0, weight=1)
        for name, button in self.nav_buttons.items():
            button.configure(fg_color="#3D534A" if name == page else "transparent")
        self.sidebar_count.configure(text=f"{sum(map(len, self.catalog.values()))} pieces in your closet\n{len(self.store.saved_outfits())} saved outfits\n\nSaved on this computer")
        {"Home": self._home, "Closet": self._closet, "Wardrobe": self._wardrobe,
         "Saved outfits": self._saved, "Outfit planner": self._planner}[page]()

    def heading(self, title, subtitle):
        self.label(self.body, title, 30, bold=True, anchor="w").grid(row=0, column=0, sticky="ew")
        self.label(self.body, subtitle, 13, MUTED, anchor="w").grid(row=1, column=0, sticky="ew", pady=(3, 20))

    def image_label(self, parent, image, size):
        photo = ctk.CTkImage(light_image=image, dark_image=image, size=size)
        label = ctk.CTkLabel(parent, text="", image=photo)
        return label

    def _home(self):
        self.heading("A good outfit starts here.", "Your closet, your combinations, your everyday style.")
        self.body.grid_rowconfigure(2, weight=1)
        hero = ctk.CTkFrame(self.body, fg_color="#ECEFE6", corner_radius=18)
        hero.grid(row=2, column=0, sticky="nsew")
        hero.grid_columnconfigure(0, weight=1)
        hero.grid_columnconfigure(1, weight=1)
        hero.grid_rowconfigure(0, weight=1)
        intro = ctk.CTkFrame(hero, fg_color="transparent")
        intro.grid(row=0, column=0, padx=30, pady=35, sticky="ew")
        self.label(intro, "THE EVERYDAY EDIT", 12, ACCENT, True).pack(anchor="w", pady=(0, 16))
        self.label(intro, "Less guessing.\nMore you.", 39, INK, True, justify="left").pack(anchor="w")
        self.label(intro, "Mix your favorite pieces into a look\nthat feels right. Keep it. Change it.\nMake it yours.", 15, MUTED, justify="left").pack(anchor="w", pady=20)
        self.button(intro, "Continue  →", lambda: self.show_page("Closet"), width=190).pack(anchor="w", pady=(4, 10))
        self.button(intro, "Open wardrobe", lambda: self.show_page("Wardrobe"), secondary=True, width=190).pack(anchor="w")
        self.button(intro, "Plan for an occasion", lambda: self.show_page("Outfit planner"), secondary=True, width=190).pack(anchor="w", pady=(9, 0))
        self.image_label(hero, outfit_art(self.selected()), (320, 435)).grid(row=0, column=1, padx=15, pady=25)
        details = ctk.CTkFrame(self.body, fg_color="transparent")
        details.grid(row=3, column=0, sticky="ew", pady=(20, 8))
        for column, (number, text) in enumerate((("01", "Choose your pieces"), ("02", "Lock & randomize"), ("03", "Save your favorites"))):
            details.grid_columnconfigure(column, weight=1)
            tile = ctk.CTkFrame(details, fg_color=CARD, corner_radius=12)
            tile.grid(row=0, column=column, sticky="ew", padx=(0, 12 if column < 2 else 0))
            self.label(tile, number, 14, ACCENT, True).pack(anchor="w", padx=18, pady=(13, 0))
            self.label(tile, text, 13, bold=True).pack(anchor="w", padx=18, pady=(0, 14))

    def _closet(self):
        self.heading("Pick your pieces.", "Choose one from each column. Your look updates as you go.")
        actions = ctk.CTkFrame(self.body, fg_color="transparent")
        actions.grid(row=2, column=0, sticky="ew", pady=(0, 14))
        self.button(actions, "+ Upload / add clothing", self.add_dialog, secondary=True, width=185).pack(side="left")
        self.button(actions, "Preview in wardrobe  →", lambda: self.show_page("Wardrobe"), width=200).pack(side="right")
        self.body.grid_rowconfigure(3, weight=1)
        panel = ctk.CTkFrame(self.body, fg_color="transparent")
        panel.grid(row=3, column=0, sticky="nsew")
        panel.grid_rowconfigure(0, weight=1)
        self.choice_buttons = {}
        for column, (category, label) in enumerate(self.store.categories()):
            panel.grid_columnconfigure(column, weight=1, uniform="categories")
            section = ctk.CTkFrame(panel, width=140, fg_color=CARD, corner_radius=12)
            section.grid(row=0, column=column, sticky="nsew", padx=(0, 8))
            # The scrolling canvas must follow its assigned column instead of
            # increasing that column's requested width during resize events.
            section.grid_propagate(False)
            section.grid_rowconfigure(1, weight=1)
            section.grid_columnconfigure(0, weight=1)
            self.label(section, label.upper(), 12, MUTED, True).grid(row=0, column=0, pady=14)
            scroll = ScrollableFrame(section, fg_color=CARD, corner_radius=0, width=120)
            scroll.grid(row=1, column=0, sticky="nsew", padx=3, pady=(0, 10))
            scroll.grid_columnconfigure(0, weight=1)
            if category == "hats":
                empty_hat = self.button(scroll, "No hat", self.omit_hat, secondary=True, width=110)
                empty_hat.grid(row=0, column=0, sticky="ew", padx=3, pady=4)
                if "hats" in self.draft.omitted:
                    empty_hat.configure(border_width=2, border_color=ACCENT)
                self.choice_buttons["none-hats"] = empty_hat
            for row, item in enumerate(self.catalog[category]):
                art = ctk.CTkImage(garment_art(item), size=(77, 77))
                selected = self.draft.items.get(category) == item.id
                card = ctk.CTkButton(scroll, text=item.name, image=art, compound="top", width=112, height=115,
                                     corner_radius=10, border_width=2, border_color=ACCENT if selected else CARD,
                                     fg_color=PALE if selected else CARD, hover_color=PALE, text_color=INK,
                                     font=("Segoe UI", 11), command=lambda piece=item: self.choose(piece))
                card.grid(row=row + (1 if category == "hats" else 0), column=0, sticky="ew", padx=3, pady=4)
                self.choice_buttons[item.id] = card
        column = len(self.catalog)
        preview = ctk.CTkFrame(panel, width=200, fg_color="#F1EFE8", corner_radius=12)
        preview.grid(row=0, column=column, sticky="ns")
        preview.pack_propagate(False)
        self.label(preview, "YOUR LOOK", 12, MUTED, True).pack(pady=(16, 6))
        self.closet_preview = self.image_label(preview, outfit_art(self.selected()), (185, 300))
        self.closet_preview.pack(padx=8, pady=10, expand=True)
        self.button(preview, "Save outfit", self.save_dialog, width=165).pack(padx=15, pady=(5, 12))
        self.label(preview, "One piece. Many possibilities.", 10, MUTED).pack(pady=(0, 15))

    def choose(self, item):
        previous = self.draft.items.get(item.category)
        self.draft.choose(item)
        self.store.save_draft(self.draft)
        if self.page == "Closet":
            if previous in self.choice_buttons:
                self.choice_buttons[previous].configure(border_color=CARD, fg_color=CARD)
            if item.category == "hats":
                self.choice_buttons["none-hats"].configure(border_width=0)
            self.choice_buttons[item.id].configure(border_color=ACCENT, fg_color=PALE)
            photo = ctk.CTkImage(outfit_art(self.selected()), size=(185, 300))
            self.closet_preview.configure(image=photo)
        else:
            self.show_page(self.page)

    def omit_hat(self):
        self.draft.omit("hats")
        self.store.save_draft(self.draft)
        self.show_page("Closet")

    def _wardrobe(self):
        self.heading("Make it your own.", "Lock the pieces you love. Randomize the rest until the outfit feels right.")
        self.body.grid_rowconfigure(2, weight=1)
        layout = ctk.CTkFrame(self.body, fg_color="transparent")
        layout.grid(row=2, column=0, sticky="nsew")
        layout.grid_columnconfigure(0, weight=1)
        layout.grid_columnconfigure(1, weight=1)
        layout.grid_rowconfigure(0, weight=1)
        stage = ctk.CTkFrame(layout, fg_color="#F1EFE8", corner_radius=16)
        stage.grid(row=0, column=0, sticky="nsew", padx=(0, 22))
        self.image_label(stage, outfit_art(self.selected()), (325, 445)).pack(expand=True, padx=10, pady=10)
        self.button(stage, "Export look as PNG", self.export_outfit, secondary=True, width=200).pack(pady=(0, 18))
        controls = ScrollableFrame(layout, fg_color="transparent", corner_radius=0, width=310)
        controls.grid(row=0, column=1, sticky="nsew")
        controls.grid_columnconfigure(0, weight=1)
        for row, (category, label) in enumerate(self.store.categories()):
            item = next((item for item in self.catalog[category] if item.id == self.draft.items.get(category)), None)
            if item is None:
                if category == "hats" and self.catalog[category]:
                    tile = ctk.CTkFrame(controls, fg_color=CARD, corner_radius=12)
                    tile.grid(row=row, column=0, sticky="ew", pady=(0, 11))
                    self.label(tile, "HATS · No hat for this look", 13, MUTED).pack(anchor="w", padx=15, pady=(12, 5))
                    self.button(tile, "Add a hat", lambda: self.choose(self.catalog["hats"][0]), secondary=True, width=120).pack(anchor="w", padx=15, pady=(0, 12))
                continue
            locked = category in self.draft.locked
            tile = ctk.CTkFrame(controls, fg_color=CARD, corner_radius=12, border_width=1, border_color=LINE)
            tile.grid(row=row, column=0, sticky="ew", pady=(0, 11))
            tile.grid_columnconfigure(1, weight=1)
            self.image_label(tile, garment_art(item), (65, 65)).grid(row=0, column=0, rowspan=3, padx=(12, 6), pady=10)
            self.label(tile, label.upper(), 10, MUTED, True).grid(row=0, column=1, sticky="w", pady=(9, 0))
            self.label(tile, item.name, 14, bold=True).grid(row=1, column=1, sticky="w")
            row_actions = ctk.CTkFrame(tile, fg_color="transparent")
            row_actions.grid(row=2, column=1, columnspan=2, sticky="w", pady=(4, 10))
            for symbol, direction in (("‹", -1), ("›", 1)):
                self.button(row_actions, symbol, lambda cat=category, step=direction: self.cycle(cat, step), secondary=True, width=35).pack(side="left", padx=(0, 5))
            lock = self.button(row_actions, "Locked" if locked else "Lock piece", lambda cat=category: self.toggle_lock(cat), secondary=not locked, width=100)
            lock.pack(side="left", padx=4)
        footer = ctk.CTkFrame(self.body, fg_color="transparent")
        footer.grid(row=3, column=0, sticky="ew", pady=(18, 0))
        self.button(footer, "Randomize unlocked", self.randomize, secondary=True, width=175).pack(side="left")
        self.button(footer, "Reset", self.reset_draft, secondary=True, width=70).pack(side="left", padx=8)
        self.button(footer, "Satisfied? Save outfit", self.save_dialog, width=205).pack(side="right")

    def cycle(self, category, step):
        if category in self.draft.locked:
            messagebox.showinfo("Piece locked", "Unlock this piece to cycle through alternatives.", parent=self)
            return
        garments = self.catalog[category]
        index = next((i for i, item in enumerate(garments) if item.id == self.draft.items.get(category)), 0)
        self.choose(garments[(index + step) % len(garments)])

    def toggle_lock(self, category):
        self.draft.toggle_lock(category)
        self.store.save_draft(self.draft)
        self.show_page("Wardrobe")

    def randomize(self):
        self.draft.randomize(self.catalog)
        self.store.save_draft(self.draft)
        self.show_page("Wardrobe")

    def reset_draft(self):
        self.draft.reset(self.catalog)
        self.store.save_draft(self.draft)
        self.show_page("Wardrobe")

    def _saved(self):
        self.heading("Your favorite combinations.", "A little inspiration, ready whenever you are.")
        self.body.grid_rowconfigure(2, weight=1)
        outfits = self.store.saved_outfits()
        if not outfits:
            empty = ctk.CTkFrame(self.body, fg_color=CARD, corner_radius=16)
            empty.grid(row=2, column=0, sticky="nsew")
            self.label(empty, "Your first favorite is waiting.", 25, bold=True).pack(pady=(100, 12))
            self.label(empty, "Put a look together, give it a name, and find it here.", 14, MUTED).pack(pady=10)
            self.button(empty, "Create an outfit  →", lambda: self.show_page("Closet"), width=200).pack(pady=18)
            return
        scroll = ScrollableFrame(self.body, fg_color="transparent", corner_radius=0)
        scroll.grid(row=2, column=0, sticky="nsew")
        columns = 3 if self.winfo_width() >= 1200 else 2
        for column in range(columns):
            scroll.grid_columnconfigure(column, weight=1, uniform="saved")
        all_items = {item.id: item for items in self.catalog.values() for item in items}
        for index, outfit in enumerate(outfits):
            tile = ctk.CTkFrame(scroll, fg_color=CARD, corner_radius=14)
            tile.grid(row=index // columns, column=index % columns, sticky="nsew", padx=7, pady=7)
            items = [all_items[garment_id] for garment_id in outfit["items"].values() if garment_id in all_items]
            self.image_label(tile, outfit_art(items), (206, 260)).pack(padx=12, pady=(12, 8))
            self.label(tile, outfit["name"], 16, bold=True, wraplength=215).pack(padx=12)
            date = datetime.fromisoformat(outfit["created_at"]).astimezone().strftime("%b %d, %Y")
            self.label(tile, f"{len(items)} pieces  ·  {date}", 11, MUTED).pack(pady=(2, 12))
            actions = ctk.CTkFrame(tile, fg_color="transparent")
            actions.pack(pady=(0, 14))
            self.button(actions, "Wear this", lambda saved=outfit: self.load_outfit(saved), width=100).pack(side="left", padx=4)
            self.button(actions, "Delete", lambda saved=outfit: self.delete_outfit(saved), secondary=True, width=75).pack(side="left", padx=4)

    def load_outfit(self, outfit):
        # Use defaults for any categories added after an outfit was saved.
        self.draft.reset(self.catalog)
        self.draft.items.update(outfit["items"])
        if "hats" not in outfit["items"]:
            self.draft.omit("hats")
        self.store.save_draft(self.draft)
        self.show_page("Wardrobe")

    def delete_outfit(self, outfit):
        if messagebox.askyesno("Delete saved outfit?", f'Delete “{outfit["name"]}” from saved outfits?\nYour clothing will stay in the closet.', parent=self):
            self.store.delete_outfit(outfit["id"])
            self.show_page("Saved outfits")

    def _dialog(self, title, geometry):
        if self.active_dialog is not None and self.active_dialog.winfo_exists():
            self.active_dialog.lift()
            return None
        dialog = ctk.CTkToplevel(self)
        dialog.title(title)
        dialog.geometry(geometry)
        dialog.resizable(False, False)
        dialog.configure(fg_color=BG)
        dialog.transient(self)
        dialog.after(120, dialog.grab_set)
        self.active_dialog = dialog
        return dialog

    def save_dialog(self):
        dialog = self._dialog("Save your outfit", "420x265")
        if dialog is None:
            return
        self.label(dialog, "Give this look a name.", 23, bold=True).pack(anchor="w", padx=25, pady=(24, 5))
        self.label(dialog, "Find it again in Saved outfits.", 13, MUTED).pack(anchor="w", padx=25)
        entry = ctk.CTkEntry(dialog, placeholder_text="e.g. Friday favorite", width=370, height=42, border_color=LINE)
        entry.pack(padx=25, pady=18)
        error = self.label(dialog, "", 11, ACCENT, wraplength=365)
        error.pack()

        def save():
            try:
                self.store.save_outfit(entry.get(), dict(self.draft.items))
            except (ValueError, sqlite3.Error) as problem:
                error.configure(text=str(problem))
                return
            dialog.destroy()
            self.show_page("Saved outfits")

        self.button(dialog, "Save outfit", save, width=370).pack(padx=25, pady=8)
        entry.bind("<Return>", lambda event: save())
        dialog.after(180, entry.focus_set)

    def add_dialog(self):
        from .import_ui import ClothingImport
        self.clothing_import = ClothingImport(self)

    def _planner(self):
        from .planner_ui import PlannerView
        self.planner_view = PlannerView(self)

    def export_outfit(self):
        path = filedialog.asksaveasfilename(parent=self, title="Export your outfit", defaultextension=".png", initialfile="my-outfit.png", filetypes=[("PNG image", "*.png")])
        if path:
            try:
                outfit_art(self.selected(), (1000, 1400)).save(path, format="PNG")
            except OSError as problem:
                messagebox.showerror("Could not export", str(problem), parent=self)
                return
            messagebox.showinfo("Outfit exported", f"Saved your outfit to:\n{path}", parent=self)

    def report_callback_exception(self, exception, value, traceback):
        # Unexpected callback failures remain visible and actionable instead of silently failing.
        import traceback as traceback_module
        traceback_module.print_exception(exception, value, traceback)
        messagebox.showerror("Could not finish that action", str(value), parent=self)

    def close(self):
        try:
            self.store.save_draft(self.draft)
        except sqlite3.Error as problem:
            messagebox.showerror("Could not save your draft", str(problem), parent=self)
            return
        self.store.close()
        self.destroy()
