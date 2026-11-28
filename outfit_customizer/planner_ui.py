"""Describe an occasion, review three looks, and save a dated outfit plan."""
from datetime import date
import sqlite3
import tkinter as tk
from tkinter import messagebox

import customtkinter as ctk

from .artwork import outfit_art
from .planner import OCCASIONS, WEATHER_OPTIONS, parse_request, suggest_outfits
from .theme import ACCENT, CARD, INK, LINE, MUTED
from .widgets import ScrollableFrame


class PlannerView:
    def __init__(self, app):
        self.app = app
        self.request = None
        self.results = []
        app.heading("Dress for the day ahead.", "Describe your plans. Find a look in your closet, then save it for that day.")
        app.body.grid_rowconfigure(2, weight=1)
        self.page = ScrollableFrame(app.body, fg_color="transparent", corner_radius=0)
        self.page.grid(row=2, column=0, sticky="nsew")
        self.page.grid_columnconfigure(0, weight=1)
        self._form()
        self.status = app.label(self.page, "Suggestions use your closet, clothing tags, and simple style rules. Weather is your preference, not a live forecast.", 11, MUTED, wraplength=800, anchor="w", justify="left")
        self.status.grid(row=1, column=0, sticky="ew", pady=10)
        self.result_area = ctk.CTkFrame(self.page, fg_color="transparent")
        self.result_area.grid(row=2, column=0, sticky="ew")
        self.plans_area = ctk.CTkFrame(self.page, fg_color="transparent")
        self.plans_area.grid(row=3, column=0, sticky="ew", pady=(14, 0))
        self.show_plans()

    def _form(self):
        app = self.app
        state = app.planner_state
        form = ctk.CTkFrame(self.page, fg_color=CARD, corner_radius=14)
        form.grid(row=0, column=0, sticky="ew", padx=2)
        form.grid_columnconfigure(0, weight=3)
        form.grid_columnconfigure(1, weight=2)
        left = ctk.CTkFrame(form, fg_color="transparent")
        left.grid(row=0, column=0, sticky="nsew", padx=18, pady=16)
        left.grid_columnconfigure(0, weight=1)
        app.label(left, "What do you have planned?", 17, bold=True).grid(row=0, column=0, sticky="w")
        self.description = ctk.CTkTextbox(left, height=85, corner_radius=9, border_width=1, border_color=LINE, fg_color="#F7F6F2", text_color=INK, font=("Segoe UI", 13), wrap="word")
        self.description.grid(row=1, column=0, sticky="ew", pady=8)
        self.description.insert("1.0", state.get("description", "Dinner tomorrow at 7 pm, smart casual, no hat."))
        self.keep_locks = tk.BooleanVar(value=state.get("keep_locks", True))
        ctk.CTkCheckBox(left, text="Keep my locked wardrobe pieces", variable=self.keep_locks, text_color=INK, fg_color=ACCENT, hover_color=INK, font=("Segoe UI", 12)).grid(row=2, column=0, sticky="w", pady=7)
        app.button(left, "Suggest outfits  →", self.generate, width=205).grid(row=3, column=0, sticky="w", pady=(8, 0))
        right = ctk.CTkFrame(form, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew", padx=(0, 18), pady=16)
        right.grid_columnconfigure((0, 1), weight=1)
        for column, (label, key, placeholder) in enumerate((("Date (YYYY-MM-DD)", "day", "From description"), ("Time (24-hour HH:MM)", "at_time", "From description"))):
            app.label(right, label, 11, MUTED).grid(row=0, column=column, sticky="w", padx=4)
            entry = ctk.CTkEntry(right, placeholder_text=placeholder, height=37, width=130)
            entry.grid(row=1, column=column, sticky="ew", padx=4, pady=(2, 9))
            if state.get(key):
                entry.insert(0, state[key])
            setattr(self, key, entry)
        app.label(right, "Occasion", 11, MUTED).grid(row=2, column=0, columnspan=2, sticky="w", padx=4)
        self.occasion = ctk.CTkOptionMenu(right, values=list(OCCASIONS), height=36, fg_color=INK, button_color=INK)
        self.occasion.grid(row=3, column=0, columnspan=2, sticky="ew", padx=4, pady=(2, 9))
        self.occasion.set(state.get("occasion", "From description"))
        app.label(right, "Weather preference", 11, MUTED).grid(row=4, column=0, columnspan=2, sticky="w", padx=4)
        self.weather = ctk.CTkOptionMenu(right, values=list(WEATHER_OPTIONS), height=36, fg_color=INK, button_color=INK)
        self.weather.grid(row=5, column=0, columnspan=2, sticky="ew", padx=4, pady=(2, 4))
        self.weather.set(state.get("weather", "From description"))
        app.label(right, "Specific fields override the description.", 10, MUTED).grid(row=6, column=0, columnspan=2, sticky="w", padx=4)

    def remember_form(self):
        self.app.planner_state = dict(description=self.description.get("1.0", "end").strip(), day=self.day.get().strip(),
                                      at_time=self.at_time.get().strip(), occasion=self.occasion.get(),
                                      weather=self.weather.get(), keep_locks=self.keep_locks.get())
        return self.app.planner_state

    def generate(self):
        state = self.remember_form()
        try:
            request = parse_request(state["description"], state["occasion"], state["day"], state["at_time"], WEATHER_OPTIONS[state["weather"]])
            locked = {category: self.app.draft.items[category] for category in self.app.draft.locked if category in self.app.draft.items} if state["keep_locks"] else {}
            results = suggest_outfits(self.app.catalog, request, locked)
        except ValueError as problem:
            self.status.configure(text=str(problem), text_color=ACCENT)
            # A stale result must not be saved under the new, invalid request.
            self.request = None
            for widget in self.result_area.winfo_children():
                widget.destroy()
            return
        self.request, self.results = request, results
        self.generated_state = dict(state)
        self.status.configure(text=f"{request.occasion} · {request.day.strftime('%A, %b %d, %Y')} · {request.at_time.strftime('%H:%M')} · {request.weather} weather preference", text_color=INK)
        for widget in self.result_area.winfo_children():
            widget.destroy()
        all_items = {item.id: item for pieces in self.app.catalog.values() for item in pieces}
        for column, result in enumerate(results):
            self.result_area.grid_columnconfigure(column, weight=1, uniform="suggestions")
            card = ctk.CTkFrame(self.result_area, fg_color=CARD, corner_radius=14)
            card.grid(row=0, column=column, sticky="nsew", padx=5, pady=5)
            self.app.label(card, ("YOUR BEST MATCH", "A FRESH ALTERNATIVE", "ONE MORE OPTION")[column], 11, ACCENT, True).pack(pady=(14, 5))
            pieces = [all_items[identifier] for identifier in result.items.values()]
            self.app.image_label(card, outfit_art(pieces), (195, 245)).pack(padx=10, pady=6)
            self.app.label(card, " · ".join(piece.name for piece in pieces), 12, INK, True, wraplength=220).pack(padx=12, pady=6)
            self.app.label(card, "\n".join(result.reasons), 11, MUTED, justify="left", wraplength=220).pack(padx=12, pady=6, anchor="w")
            if result.warnings:
                self.app.label(card, "\n".join(result.warnings), 11, ACCENT, justify="left", wraplength=220).pack(padx=12, pady=6, anchor="w")
            actions = ctk.CTkFrame(card, fg_color="transparent")
            actions.pack(side="bottom", pady=13)
            self.app.button(actions, "Wear this", lambda chosen=result: self.wear(chosen), secondary=True, width=90).pack(side="left", padx=3)
            save_button = self.app.button(actions, "Save plan", lambda: None, width=90)
            save_button.configure(command=lambda chosen=result, button=save_button: self.save(chosen, button))
            save_button.pack(side="left", padx=3)

    def wear(self, suggestion):
        previous = dict(self.app.draft.items)
        locks = {category for category in self.app.draft.locked if previous.get(category) == suggestion.items.get(category)}
        self.app.draft.items = dict(suggestion.items)
        self.app.draft.omitted = set(self.app.catalog) - suggestion.items.keys()
        self.app.draft.locked = locks
        self.app.store.save_draft(self.app.draft)
        self.app.show_page("Wardrobe")

    def save(self, suggestion, button):
        request = self.request
        if request is None:
            return
        if self.remember_form() != self.generated_state:
            self.status.configure(text="You changed the details. Choose Suggest outfits again before saving a plan.", text_color=ACCENT)
            return
        try:
            self.app.store.save_plan(request.occasion, request.day.isoformat(), request.at_time.strftime("%H:%M"),
                                     request.occasion, request.description, suggestion.items,
                                     "\n".join(suggestion.reasons + suggestion.warnings))
        except (ValueError, sqlite3.Error) as problem:
            self.status.configure(text=str(problem), text_color=ACCENT)
            return
        button.configure(text="Plan saved", state="disabled")
        self.status.configure(text=f"Saved for {request.day.strftime('%b %d')} at {request.at_time.strftime('%H:%M')}. Find it in Your outfit plans below.", text_color=INK)
        self.show_plans()

    def show_plans(self):
        for widget in self.plans_area.winfo_children():
            widget.destroy()
        self.plans_area.grid_columnconfigure(0, weight=1)
        self.app.label(self.plans_area, "Your outfit plans", 21, bold=True).grid(row=0, column=0, sticky="w", pady=(8, 12))
        plans = self.app.store.planned_outfits()
        if not plans:
            self.app.label(self.plans_area, "Choose Save plan under a suggestion to keep an outfit for a specific day and time.", 12, MUTED, wraplength=750).grid(row=1, column=0, sticky="w", pady=8)
        for row, plan in enumerate(plans, start=1):
            card = ctk.CTkFrame(self.plans_area, fg_color=CARD, corner_radius=12)
            card.grid(row=row, column=0, sticky="ew", pady=5)
            card.grid_columnconfigure(0, weight=1)
            day = date.fromisoformat(plan["day"])
            past = "Past · " if day < date.today() else ""
            self.app.label(card, f'{past}{day.strftime("%a, %b %d, %Y")} · {plan["at_time"]} · {plan["name"]}', 14, bold=True, wraplength=550, anchor="w", justify="left").grid(row=0, column=0, sticky="ew", padx=15, pady=(12, 2))
            self.app.label(card, plan["description"] or plan["occasion"], 11, MUTED, wraplength=550, anchor="w", justify="left").grid(row=1, column=0, sticky="ew", padx=15, pady=(0, 12))
            actions = ctk.CTkFrame(card, fg_color="transparent")
            actions.grid(row=0, column=1, rowspan=2, padx=12, pady=12)
            self.app.button(actions, "Open look", lambda saved=plan: self.app.load_outfit(saved), secondary=True, width=95).pack(side="left", padx=3)
            self.app.button(actions, "Remove", lambda saved=plan: self.delete(saved), secondary=True, width=75).pack(side="left", padx=3)

    def delete(self, plan):
        if messagebox.askyesno("Remove outfit plan?", f'Remove the plan for {plan["day"]} at {plan["at_time"]}?\nYour clothing and saved outfits will stay.', parent=self.app):
            self.app.store.delete_plan(plan["id"])
            self.show_plans()
