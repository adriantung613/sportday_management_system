import tkinter as tk
from tkinter import ttk
import tkinter.font as tkfont
from copy import deepcopy
import math
from typing import Any, Callable

from helper import APP_BG, APP_FG, APP_BORDER, APP_ENTRY_BG, APP_ENTRY_FG, APP_HEADER_BG, APP_HEADER_FG, APP_CELL_BG, APP_CELL_FG, APP_ERROR


# row_idx, col_idx of the change, current_data
TextChangeCallback = Callable[[int | None, int | None], None]

"""
The width in characters that every cell of the sheet asks for.
A tk.Entry already asks for 20 characters by itself, but a tk.Label only asks for the width of its
text. A column is as wide as the widest thing it holds, so without a common width a column of Labels
(the non editable cells, such as a Student ID on a row that was already saved) ends up much narrower
than a column of Entries, and the grid looks uneven. Both kinds of cell are given this width so every
column asks for the same one and the sheet stays an even grid whatever the row holds
"""
CELL_WIDTH = 20


class CustomEntryFrame(tk.Frame):
    """
    This frame is used to wrap an Entry widget and provide additional features such as a custom underline and hover information. 
    It allows enabling or disabling the underline, and displaying hover information when the mouse hovers over the Entry widget.

    Example Usage:
        root = tk.Tk()
        entry_frame = CustomEntryFrame(root)
        entry_frame.pack(padx=10, pady=10)

        entry_widget = tk.Entry(entry_frame)
        entry_frame.attach_entry(entry_widget)  # Attach a text entry widget into the frame

        entry_frame.enable_underline(color=APP_ERROR, style="squiggly")  # Enable underline of the widget
        entry_frame.enable_hover_info(text="This is a custom Entry widget with an underline and hover info.")

        # Uncomment the following lines to disable these feature respectively
        # entry_frame.disable_underline()
        # entry_frame.disable_hover_info()

        root.mainloop()
    """
    def __init__(self, *arg, **kwargs):
        super().__init__(*arg, **kwargs)
        self._underline_enabled: bool = False
        self._underline_color: str = APP_ERROR
        self._underline_style: str = "squiggly"

        self._hover_enabled: bool = False
        self._hover_text: str = ""
        self._hover_timer: str | None = None
        self._tooltip_window: tk.Toplevel | None = None

        self._canvas: tk.Canvas | None = None
        self._text_entry: tk.Entry = tk.Entry()

        self.bind("<Configure>", lambda event: self._redraw())

    def attach_entry(self, entry_widget: tk.Entry):
        """
        Attach tk.Entry to the frame, and initalize the frame element
        """
        self._text_entry = entry_widget
        self._canvas = tk.Canvas(self, height=6, width=1, bg=APP_ENTRY_BG, highlightthickness=0)

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self.configure(bg=APP_BG)
        self._text_entry.configure(bg=APP_ENTRY_BG, fg=APP_ENTRY_FG, insertbackground=APP_ENTRY_FG)
        self._text_entry.grid(row=0, column=0, sticky="nsew", ipady=8)
        self._canvas.grid(row=0, column=0, sticky="sew", padx=2, pady=1)

        self._text_entry.bind("<KeyRelease>", self._on_key_release)
        self._text_entry.bind("<Enter>", self._on_mouse_enter)
        self._text_entry.bind("<Leave>", self._on_mouse_leave)

        if self._underline_enabled:
            self._redraw()

    def enable_underline(self, color=APP_ERROR, style="squiggly"):
        self._underline_enabled = True
        self._underline_color = color
        self._underline_style = style.lower()
        if self._text_entry:
            self._redraw()

    def disable_underline(self):
        if not self._canvas:
            return
        self._underline_enabled = False
        self._canvas.delete("underline_graphic")

    def is_underline_enabled(self):
        return self._underline_enabled

    def _on_key_release(self, event):
        if self._underline_enabled:
            self._redraw()

    def _redraw(self):
        """
        In charged of drawing the underline graphics in the self._canvas
        """
        if not self._canvas:
            return
        
        self._canvas.delete("underline_graphic")
        if not self._underline_enabled or not self._text_entry:
            return

        text_entry_width = self.winfo_width()

        start_x = 0
        end_x = text_entry_width

        if self._underline_style == "squiggly":
            points = []
            amplitude = 1.5
            frequency = 0.5
            y_offset = 2

            for x in range(int(start_x), int(end_x)):
                y = y_offset + amplitude * math.sin(frequency * x)
                points.append((x, y))

            if len(points) > 1:
                self._canvas.create_line(
                    points, fill=self._underline_color, width=1.5, smooth=True, tags="underline_graphic"
                )
        else:
            self._canvas.create_line(
                start_x, 2, end_x, 2, fill=self._underline_color, width=1.5, tags="underline_graphic"
            )

    def enable_hover_info(self, text=""):
        self._hover_enabled = True
        self._hover_text = text

    def disable_hover_info(self):
        self._hover_enabled = False
        self._cancel_timer()
        self._close_tooltip()

    def _on_mouse_enter(self, event):
        if not self._hover_enabled:
            return
        self._cancel_timer()
        self._hover_timer = self.after(300, self._show_tooltip)

    def _on_mouse_leave(self, event):
        self._cancel_timer()
        self._close_tooltip()

    def _cancel_timer(self):
        if self._hover_timer:
            self.after_cancel(self._hover_timer)
            self._hover_timer = None

    def _show_tooltip(self):
        if not self._hover_enabled or self._tooltip_window or not self._text_entry:
            return

        x = self._text_entry.winfo_rootx() + 10
        y = self._text_entry.winfo_rooty() + self._text_entry.winfo_height() + 10

        self._tooltip_window = tk.Toplevel(self)
        self._tooltip_window.wm_overrideredirect(True)
        self._tooltip_window.wm_geometry(f"+{x}+{y}")

        inner_frame = tk.Frame(
            self._tooltip_window,
            bg=APP_BG,
            highlightbackground=APP_BORDER,
            highlightthickness=1,
            padx=8, pady=6
        )
        inner_frame.pack()

        msg_label = tk.Label(
            inner_frame,
            text=self._hover_text,
            font=("Arial", 10),
            bg=APP_BG,
            fg=APP_FG,
            justify="left"
        )
        msg_label.pack()

    def _close_tooltip(self):
        if self._tooltip_window:
            self._tooltip_window.destroy()
            self._tooltip_window = None


class SheetFrame(tk.Frame):
    """
    This frame is used to create an excel like sheet frame
    It also includes basic utilities such as undo and redo, error highlight, modify, insert, delete data

    Example Usage:
        def on_frame_text_change(self, row_idx: int | None, col_idx: int | None):
            print(row_idx, col_idx)

        root = tk.Tk()
        sheet_frame = SheetFrame(root)
        sheet_frame.pack(fill="both", expand=True, padx=10, pady=10)

        headers = ["Name", "Score"]
        data = [("Alice", 90), ("Bob", 85)]
        grid_type = [0, 1]  # 0 for Label, 1 for Entry

        sheet_frame.init_grid(headers, data, grid_type, on_frame_text_change)

        root.mainloop()

    Every row is always kept in the grid data, a row is only hidden by the caller (the form and
    class filter) or deleted by the user, and both cases are tracked by their own list. A row that is
    hidden or deleted is not drawn, so its widgets do not exist, and every function that reaches a
    row by its index ignores the rows that are not drawn
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=0)
        self.grid_rowconfigure(1, weight=1)

        self.configure(bg=APP_BG)
        self._top_bar = tk.Frame(self, bg=APP_BG)
        self._top_bar.grid(row=0, column=0, columnspan=2, sticky="ew", padx=10, pady=5)
        self._top_bar.grid_columnconfigure(0, weight=1)

        self._btn_container = tk.Frame(self._top_bar, bg=APP_BG)
        self._btn_container.grid(row=0, column=1, sticky="e")

        self._btn_confirm_delete = tk.Button(
            self._btn_container, text="Confirm Delete", bg="#D32F2F", fg="white",
            font=("Arial", 9, "bold"), relief="flat", padx=10, pady=2,
            command=self._on_confirm_delete
        )
        self._btn_cancel = tk.Button(
            self._btn_container, text="Cancel", bg="#757575", fg="white",
            font=("Arial", 9), relief="flat", padx=10, pady=2,
            command=self._cancel_delete
        )

        self._canvas = tk.Canvas(self, bg=APP_BG, highlightthickness=0)
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=self._canvas.yview)
        self._scrollable_frame = tk.Frame(self._canvas, bg=APP_BG)

        self._scrollable_frame.bind(
            "<Configure>",
            lambda event: self._canvas.configure(scrollregion=self._canvas.bbox("all")))

        canvas_frame_window = self._canvas.create_window((0, 0), window=self._scrollable_frame, anchor="nw")
        self._canvas.bind("<Configure>", lambda event: self._canvas.itemconfig(canvas_frame_window, width=event.width))
        self._canvas.configure(yscrollcommand=scrollbar.set)
        self._canvas.bind_all("<MouseWheel>", lambda event: self._canvas.yview_scroll(int(-2 * (event.delta / 120)), "units"))

        self._canvas.grid(row=1, column=0, sticky="nsew")
        scrollbar.grid(row=1, column=1, sticky="ns")

        """
        self._entry_vars: All the string variables of the entry widget
        self._entry_widgets: All the Entry
        self._entry_frames: All the Entry wrapper CustomEntryFrame
        self._checkbox_vars: When deleted mode is activated, it would save all the checkbox boolean variable
        self._checkbox_widgets: When delete mode is activated, it would save all the checkbox
        self._checkbox_row_indices: The row index of each checkbox of the delete mode, since a row that
            is not drawn has no checkbox, the position of a checkbox in the lists above is not its row index
        """
        self._entry_vars: list[list[tk.StringVar]] = []
        self._entry_widgets: list[list[tk.Entry | tk.Label]] = []
        self._entry_frames: list[list[CustomEntryFrame]] = []
        self._checkbox_vars: list[tk.BooleanVar] = []
        self._checkbox_widgets: list[tk.Checkbutton] = []
        self._checkbox_row_indices: list[int] = []

        """
        self._headers: The list of column value for all fields
        self._current_data: It saved all the data in the current grid, including the rows that are hidden or deleted
        self._is_hidden_data: It saved whether the row is hidden by the form/class filter, the row is kept in the data
        self._is_deleted_data: It saved whether the row is deleted by the user, the row is kept in the data and filtered out when saving
        self._grid_type: It saves all the grid type for all fields, where (0, 1) correspond to (tk.Label, tk.Entry)
        """
        self._headers: list[str] = []
        self._current_data: list[list[str]] = []
        self._is_hidden_data: list[bool] = []
        self._is_deleted_data: list[bool] = []
        self._grid_type: list[int] = []

        self._no_of_insert_data: int = 0  # Number of data inserted
        self._is_delete_mode: bool = False  # Indicate the sheet of the mode

        """
        self._undo_history: Act as an undo stack for the sheet
        self._redo_history: Act as an redo stack for the sheet
        self._is_rendering_grid: Act as an indaicator of whether the change is from user or the system itself
        self._text_change_callback: Whenever a text change is done by the user, call it from the outside of the class, 
            where it can perform utilities such as auto correction, error highlighting
        """
        self._undo_history: list[dict[str, Any]] = []
        self._redo_history: list[dict[str, Any]] = []
        self._is_rendering_grid: bool = False
        self._text_change_callback: TextChangeCallback | None = None

    def set_filter_hidden_rows(self, is_hidden_data: list[bool]):
        """
        Call from the outside of the class to apply the form/class filter
        Only the visibility of the rows changes, no row is removed from the data, and _is_deleted_data is untouched

        Args:
            is_hidden_data: One flag per row of the current data, True hides the row
        """
        if len(is_hidden_data) != len(self._current_data):
            return

        self._is_hidden_data = [bool(hidden) for hidden in is_hidden_data]
        self._render_grid()
        self._scroll_to_top()

    """
    These scroll function is used for showing top, bottom, or a specific row of the sheet
    """

    def _scroll_to_top(self):
        self.update_idletasks()
        self._canvas.yview_moveto(0)

    def _scroll_to_bottom(self):
        self.update_idletasks()
        self._canvas.yview_moveto(1)

    def _scroll_to_row(self, row):
        self.update_idletasks()
        if self._no_of_visible_rows() == 0:
            self._scroll_to_top()
            return
        self._canvas.yview_moveto(1 / (self._no_of_visible_rows()) * row)

    def _no_of_visible_rows(self) -> int:
        """
        Count the rows that are actually drawn, a row hidden by the filter or deleted is not drawn
        """
        return sum(1 for hidden, deleted in zip(self._is_hidden_data, self._is_deleted_data)
                   if not hidden and not deleted)

    def init_grid(self, headers: list[str], data: list[tuple[str | int, ...]], grid_type: list[int], 
                  text_change_callback: TextChangeCallback | None = None):
        """
        Save headers, data and grid type into class variable
        Then init the grid by these data
        text_change_callback is being called when there are changes in grid value
        """
        self.bind_all("<Control-z>", self._undo_changes)
        self.bind_all("<Control-Z>", self._undo_changes)
        self.bind_all("<Control-y>", self._redo_changes)
        self.bind_all("<Control-Y>", self._redo_changes)

        new_data: list[list[str]] = []
        for row in data:
            new_value: list[str] = []
            for value in row:
                new_value.append(str(value))
            new_data.append(new_value)

        self._undo_history = []
        self._redo_history = []
        self._last_save_undo_history = []
        self._checkbox_row_indices = []

        self._no_of_insert_data = 0
        self._is_delete_mode = False

        self._headers = headers
        self._current_data = deepcopy(new_data)
        self._is_hidden_data = [False] * len(new_data)
        self._is_deleted_data = [False] * len(new_data)
        self._grid_type = grid_type
        self._text_change_callback = text_change_callback

        self._render_grid()
        self._scroll_to_top()

    def _render_grid(self):
        """
        The function where it render the whole sheet,
        There are 2 modes, edit mode and delete mode

        Where edit mode allow user to edit data
        delete mode allow user to delete any row
        """
        self._is_rendering_grid = True
        self._entry_vars = []
        self._entry_widgets = []
        self._entry_frames = []
        self._checkbox_vars = []
        self._checkbox_widgets = []
        self._checkbox_row_indices = []

        if self._is_delete_mode:
            self._btn_confirm_delete.grid(row=0, column=0, padx=5)
            self._btn_cancel.grid(row=0, column=1, padx=5)
        else:
            self._btn_confirm_delete.grid_forget()
            self._btn_cancel.grid_forget()

        for widget in self._scrollable_frame.winfo_children():
            widget.destroy()

        if self._is_delete_mode:
            self._scrollable_frame.grid_columnconfigure(0, weight=0, minsize=40)
            start_col = 1
        else:
            start_col = 0

        for i in range(len(self._headers)):
            self._scrollable_frame.grid_columnconfigure(start_col + i, weight=1)

        if self._is_delete_mode:
            lbl_select = tk.Label(self._scrollable_frame, text="Select", font=("Arial", 10, "bold"), bg=APP_HEADER_BG, fg=APP_HEADER_FG, bd=1, relief="groove")
            lbl_select.grid(row=0, column=0, sticky="nsew")
        for col_idx, header_text in enumerate(self._headers):
            lbl = tk.Label(
                self._scrollable_frame,
                text=header_text,
                font=("Arial", 10, "bold"),
                bg=APP_HEADER_BG,
                fg=APP_HEADER_FG,
                bd=1,
                relief="groove",
                width=CELL_WIDTH,
            )
            lbl.grid(row=0, column=start_col + col_idx, sticky="nsew")

        for row_idx, row_data in enumerate(self._current_data):
            self._entry_vars.append([])
            self._entry_frames.append([])
            self._entry_widgets.append([])

            if self._is_hidden_data[row_idx] or self._is_deleted_data[row_idx]:
                continue

            if self._is_delete_mode:
                var = tk.BooleanVar()
                chk = tk.Checkbutton(self._scrollable_frame, variable=var, bg=APP_BG, fg=APP_BG, activebackground=APP_BG, activeforeground=APP_BG)
                chk.grid(row=row_idx+1, column=0, sticky="nsew")

                self._checkbox_vars.append(var)
                self._checkbox_widgets.append(chk)
                self._checkbox_row_indices.append(row_idx)

            for col_idx, cell_value in enumerate(row_data):
                self._entry_vars[row_idx].append(tk.StringVar())
                self._entry_vars[row_idx][col_idx].trace_add("write", lambda *args, r=row_idx, c=col_idx: self._on_text_change(r, c))
                self._entry_frames[row_idx].append(CustomEntryFrame(self._scrollable_frame))

                # If the sheet is in delete mode, then it should all be tk.Label
                if self._is_delete_mode:
                    cell_label = tk.Label(
                        self._scrollable_frame,
                        font=("Arial", 10),
                        bg=APP_CELL_BG,
                        fg=APP_CELL_FG,
                        relief="groove",
                        bd=1,
                        anchor="center",
                        width=CELL_WIDTH,
                        textvariable=self._entry_vars[row_idx][col_idx]
                    )
                    self._entry_vars[row_idx][col_idx].set(cell_value)
                    cell_label.grid(row=row_idx+1, column=start_col + col_idx, sticky="nsew", ipady=5)
                    self._entry_widgets[row_idx].append(cell_label)

                # Else if the row is inserted, then it should all be tk.Entry
                elif len(self._current_data) - row_idx <= self._no_of_insert_data:
                    self._entry_frames[row_idx][col_idx].grid(row=row_idx+1, column=start_col + col_idx, sticky="nsew", ipady=4)
                    cell_entry = tk.Entry(
                        self._entry_frames[row_idx][col_idx],
                        font=("Arial", 10),
                        relief="groove",
                        bd=1,
                        bg=APP_ENTRY_BG,
                        fg=APP_ENTRY_FG,
                        justify="center",
                        textvariable=self._entry_vars[row_idx][col_idx]
                    )
                    self._entry_frames[row_idx][col_idx].attach_entry(cell_entry)
                    self._entry_widgets[row_idx].append(cell_entry)
                    cell_entry.insert(0, cell_value)

                # Else the cell is a Label or an Entry, depending on the grid type of its column
                elif self._is_delete_mode or self._grid_type[col_idx] == 0:
                    cell_label = tk.Label(
                        self._scrollable_frame,
                        font=("Arial", 10),
                        bg=APP_CELL_BG,
                        fg=APP_CELL_FG,
                        relief="groove",
                        bd=1,
                        anchor="center",
                        width=CELL_WIDTH,
                        textvariable=self._entry_vars[row_idx][col_idx]
                    )
                    self._entry_vars[row_idx][col_idx].set(cell_value)
                    cell_label.grid(row=row_idx+1, column=start_col + col_idx, sticky="nsew", ipady=5)
                    self._entry_widgets[row_idx].append(cell_label)

                else:
                    self._entry_frames[row_idx][col_idx].grid(row=row_idx+1, column=start_col + col_idx, sticky="nsew", ipady=4)
                    cell_entry = tk.Entry(
                        self._entry_frames[row_idx][col_idx],
                        font=("Arial", 10),
                        relief="groove",
                        bd=1,
                        bg=APP_ENTRY_BG,
                        fg=APP_ENTRY_FG,
                        justify="center",
                        textvariable=self._entry_vars[row_idx][col_idx]
                    )
                    self._entry_frames[row_idx][col_idx].attach_entry(cell_entry)
                    self._entry_widgets[row_idx].append(cell_entry)
                    cell_entry.insert(0, cell_value)

        self._is_rendering_grid = False

        # Call the function outside of the class with the respective current data
        if self._text_change_callback is not None:
            self.update_idletasks()
            self._text_change_callback(None, None)
        self.focus()

    def get_current_data(self):
        return self._current_data
    
    def get_undo_history(self):
        return self._undo_history
    
    def get_last_save_undo_history(self):
        return self._last_save_undo_history
    
    def get_is_hidden_data(self):
        return self._is_hidden_data
    
    def get_is_deleted_data(self):
        return self._is_deleted_data
    
    def get_no_of_insert_data(self):
        return self._no_of_insert_data
    
    """
    Here start the undo and redo logic

    If there are changes, append a dictionary into the undo list
    If undo is being called, the last item in the undo list append to the redo list
    If redo is being called, the last item in the redo list append to the undo list
    """

    def _on_text_change(self, row_idx, col_idx):
        """
        Automatically being called when any cell value is changed
        """
        if self._is_rendering_grid:
            return

        if self._is_deleted_data[row_idx] or self._is_hidden_data[row_idx]:
            return

        """
        If a change is made on the same grid right after another change is made on the same grid, 
            we normally merge 2 changes as 1. But there are 2 exceptional case:
        1. There is a save in between
        2. If there is nothing in the undo stack
        3. If there is something in the redo stack (As it means the 2 user input is actually seperated)
        """

        if self._undo_history == self._last_save_undo_history:
            self._undo_history.append({"change_type": "sheet_change", "change_from": self._current_data[row_idx][col_idx],
                                       "change_to": self._entry_vars[row_idx][col_idx].get().strip(), "pos": (row_idx, col_idx)})

        elif len(self._undo_history) == 0 or len(self._redo_history) != 0:
            self._undo_history.append({"change_type": "sheet_change", "change_from": self._current_data[row_idx][col_idx],
                                       "change_to": self._entry_vars[row_idx][col_idx].get().strip(), "pos": (row_idx, col_idx)})
            
        elif self._undo_history[-1]["change_type"] == "sheet_change" and self._undo_history[-1]["pos"] == (row_idx, col_idx):
            self._undo_history[-1]["change_to"] = self._entry_vars[row_idx][col_idx].get().strip()

        else:
            self._undo_history.append({"change_type": "sheet_change", "change_from": self._current_data[row_idx][col_idx],
                                       "change_to": self._entry_vars[row_idx][col_idx].get().strip(), "pos": (row_idx, col_idx)})
            
        self._current_data[row_idx][col_idx] = self._entry_vars[row_idx][col_idx].get().strip()
        self._redo_history = []

        # Call the function outside of the class with the respective current data
        if self._text_change_callback is not None:
            self.update_idletasks()
            self._text_change_callback(None, None)

    def insert_row(self):
        """
        Call from the outside of the class
        Where it will append a row to the sheet
        An appended row only has entries, as it holds no data yet, and it can hold more than the
        number of columns since the sheet does not require the full row to be given
        """
        self._no_of_insert_data += 1
        self._current_data += [[""] * len(self._grid_type)]
        self._is_hidden_data.append(False)
        self._is_deleted_data.append(False)
        self._render_grid()
        self._undo_history.append({"change_type": "sheet_insert"})

        if len(self._current_data) != 0 and len(self._current_data[0]) != 0:
            self._entry_widgets[-1][0].focus()
        self._scroll_to_bottom()

    def activate_delete_mode(self):
        """
        Call from the outside of the class
        Where it will activate delete mode
        """
        self._is_delete_mode = True
        self._render_grid()
        self._scroll_to_top()

    def _on_confirm_delete(self):
        """
        Automatically being called when "confirm delete" button is pressed
        Then delete the selected checkbox row
        The delete in this sheet is not really a delete, but marks the row as deleted, the row stays
        in the data and is left out of the table that is sent when saving
        Finally quit delete mode, enter edit mode
        """
        deleted_rows = []
        for checkbox_index, var in enumerate(self._checkbox_vars):
            if var.get():
                deleted_rows += [self._checkbox_row_indices[checkbox_index]]

        if len(deleted_rows) != 0:
            self._undo_history.append({"change_type": "sheet_delete", "rows": deleted_rows})
            self.hide_rows(deleted_rows)

        self._is_delete_mode = False
        self._render_grid()
        self.focus()
        self._scroll_to_top()

    def hide_rows(self, rows: list[int]):
        """
        Mark the given rows as deleted by the user, the rows stay in the data and are left out when saving
        """
        for row in rows:
            self._is_deleted_data[row] = True

    def _cancel_delete(self):
        """
        Quit delete mode, enter edit mode
        """
        self._is_delete_mode = False
        self._render_grid()
        self.focus()
        self._scroll_to_top()

    def save_changes(self):
        """
        Save the snapshot of the saving, called from the outside to indicate saving has occured
        Only the undo history is saved, as whether there are changes since the last save is decided
        by comparing it with the current one
        """
        self._last_save_undo_history = deepcopy(self._undo_history)

    def _undo_changes(self, event=None):
        if len(self._undo_history) == 0:
            return

        self._redo_history.append(self._undo_history[-1])
        change = self._undo_history.pop()
        self._render_undo_change(change)

    def _render_undo_change(self, change: dict[str, Any]):
        if change["change_type"] == "sheet_change":
            self._current_data[change["pos"][0]][change["pos"][1]] = change["change_from"]

        elif change["change_type"] == "sheet_insert":
            self._current_data.pop()
            self._no_of_insert_data -= 1

        elif change["change_type"] == "sheet_delete":
            for row in change["rows"]:
                self._is_deleted_data[row] = False

        self._render_grid()

        if len(self._undo_history) == 0:
            self.focus()
            return
        previous_change = self._undo_history[-1]

        if previous_change["change_type"] == "sheet_change":
            row_idx: int = previous_change["pos"][0]
            col_idx: int = previous_change["pos"][1]
            self._scroll_to_row(row_idx)
            self._entry_widgets[row_idx][col_idx].focus()

        elif previous_change["change_type"] == "sheet_insert":
            self._scroll_to_bottom()
            self._entry_widgets[-1][0].focus()

        elif previous_change["change_type"] == "sheet_delete":
            self._scroll_to_top()
            self.focus()

    def _redo_changes(self, event=None):
        if len(self._redo_history) == 0:
            return

        self._undo_history.append(self._redo_history[-1])
        change = self._redo_history.pop()
        self._render_redo_change(change)

    def _render_redo_change(self, change: dict[str, Any]):
        if change["change_type"] == "sheet_change":
            self._current_data[change["pos"][0]][change["pos"][1]] = change["change_to"]

        elif change["change_type"] == "sheet_insert":
            self._current_data += [[""] * len(self._grid_type)]
            self._no_of_insert_data += 1

        elif change["change_type"] == "sheet_delete":
            for row in change["rows"]:
                self._is_deleted_data[row] = True

        self._render_grid()

        if len(self._undo_history) == 0:
            self.focus()
            return
        previous_change = self._undo_history[-1]

        if previous_change["change_type"] == "sheet_change":
            row_idx: int = previous_change["pos"][0]
            col_idx: int = previous_change["pos"][1]
            self._scroll_to_row(row_idx)
            self._entry_widgets[row_idx][col_idx].focus()

        elif previous_change["change_type"] == "sheet_insert":
            self._scroll_to_bottom()
            self._entry_widgets[-1][0].focus()

        elif previous_change["change_type"] == "sheet_delete":
            self._scroll_to_top()
            self.focus()

    def changes_is_made_after_last_save(self):
        return self._last_save_undo_history != self._undo_history

    """
    These functions enable or disable things in the specific grid cell, given their row_index and col_index
    A row that is hidden or deleted is not drawn, so it has no cell to work on and the call is ignored
    """
    def enable_underline(self, row_idx: int, col_idx: int, color=APP_ERROR, style="squiggly"):
        if self._is_deleted_data[row_idx] or self._is_hidden_data[row_idx]:
            return
        self._entry_frames[row_idx][col_idx].enable_underline(color=color, style=style)

    def disable_underline(self, row_idx: int, col_idx: int):
        if self._is_deleted_data[row_idx] or self._is_hidden_data[row_idx]:
            return
        self._entry_frames[row_idx][col_idx].disable_underline()

    def enable_hover_info(self, row_idx: int, col_idx: int, text=""):
        if self._is_deleted_data[row_idx] or self._is_hidden_data[row_idx]:
            return
        self._entry_frames[row_idx][col_idx].enable_hover_info(text=text)

    def disable_hover_info(self, row_idx: int, col_idx: int):
        if self._is_deleted_data[row_idx] or self._is_hidden_data[row_idx]:
            return
        self._entry_frames[row_idx][col_idx].disable_hover_info()

    def is_underline_enabled(self, row_idx: int, col_idx: int):
        if self._is_deleted_data[row_idx] or self._is_hidden_data[row_idx]:
            return False
        self._entry_frames[row_idx][col_idx].is_underline_enabled()
