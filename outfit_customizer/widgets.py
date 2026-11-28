"""Scrolling surfaces with tolerant configure callbacks during page transitions."""
import customtkinter as ctk


class ScrollableFrame(ctk.CTkScrollableFrame):
    def bind(self, sequence=None, func=None, add=None):
        if sequence == "<Configure>" and func is not None:
            # Some Tk configure notifications arrive without an event payload.
            # CustomTkinter's scroll-region handler ignores the event, but requires
            # a positional argument; supply None for those notifications.
            def configure_event(event=None):
                return func(event)
            return super().bind(sequence, configure_event, add)
        return super().bind(sequence, func, add)

    def _fit_frame_dimensions_to_canvas(self, event=None):
        return super()._fit_frame_dimensions_to_canvas(event)

    def _check_if_valid_scroll(self, widget):
        # Native file-dialog and combobox events can expose a Tcl widget path
        # instead of a Tk widget object. They do not belong to this surface.
        if not hasattr(widget, "master"):
            return False
        return super()._check_if_valid_scroll(widget)
