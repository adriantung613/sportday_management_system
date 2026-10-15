import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import sqlite3
import os
import shutil
from copy import deepcopy
from typing import Any

from custom_widget import SheetFrame, CustomEntryFrame
from host import get_local_ip, ServerManager
from client import ClientManager
from database import create_database_file, read_database_file
from helper import (
    ErrorCode, error_code_decode, EventScore,
    APP_BG, APP_FG, APP_MUTED_FG, APP_BORDER, APP_BUTTON_BG, APP_BUTTON_FG, APP_ENTRY_BG, APP_ENTRY_FG,
    APP_HEADER_BG, APP_HEADER_FG, APP_CELL_BG, APP_CELL_FG, APP_ERROR
)


FOOTER_TEXT = "Demo-1 • Designed by Adrian"


class MainApplication(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Sport Day Management System")
        self.geometry("500x400")
        self.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.resizable(False, False)

        # This class manage everything about receiving request, apply change to database, and send back response, 
        # only being used when the user is hosting the server
        self.server_manager: ServerManager = ServerManager()

        # This class handles all the client side request, it applies to all user including the host
        self.client_manager: ClientManager = ClientManager()

        # identity of the app: (0, 1, 2) stands for (Not yet initialized, host, client)
        # Note that being host still requires user to make changes as a client
        self.host_or_client: int = 0

        self.conn: sqlite3.Connection | None = None
        
        container: tk.Frame = tk.Frame(self, bg=APP_BG)
        container.pack(side="top", fill="both", expand=True)

        container.columnconfigure(0, weight=1)
        container.rowconfigure(0, weight=1)

        self.frames: dict[type[BaseScreen], BaseScreen] = {}

        # Initialize all the frame (screen), save them into self.frame array
        for FrameClass in (HomeScreen, CreateServerScreen, JoinServerScreen, MainMenuScreen, ProjectInfoScreen, StudentInfoScreen):
            frames = FrameClass(parent=container, controller=self)
            self.frames[FrameClass] = frames
            
            frames.grid(row=0, column=0, sticky="nsew")

        # Showing home screen when the app is launched
        self.show_screen(HomeScreen)

    def show_screen(self, page_class):
        frame = self.frames[page_class]
        frame.tkraise()

        # If the function "on_enter" exist in the frame being shown, call it
        if hasattr(frame, "on_enter"):
            frame.on_enter()

    def on_closing(self):
        """
        Automatically being called when closing the app
        """
        if self.conn:
            self.conn.close()
        self.server_manager.stop_server()
        self.destroy()


class BaseScreen(tk.Frame):
    """
    This is the parent of all the screens
    """
    def __init__(self, parent, controller):
        super().__init__(parent, bg=APP_BG)   # The parent is "MainApplication.container, which is used to contain a screen"
        self.controller: MainApplication = controller  # The controller is the class "MainApplication"

    def on_enter(self):
        """
        Would be overwritten if the child class contains the function "on_enter", it serves no purpose other than typehint
        """
        pass


class HomeScreen(BaseScreen):
    """
    The home screen, allow user to either create or join a server
    """
    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        self.grid_columnconfigure(0, weight=1)

        self.grid_rowconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self.grid_rowconfigure(2, weight=1)
        self.grid_rowconfigure(3, weight=1)
        self.grid_rowconfigure(4, weight=1)
        self.grid_rowconfigure(5, weight=1)

        self.title_label = tk.Label(
            self,
            text="Sport Day Management System",
            bg=APP_BG,
            fg=APP_FG,
            font=("Arial", 18, "bold"),
        )
        self.title_label.grid(row=0, column=0, padx=20, pady=(30, 5), sticky="nsew")

        self.subtitle_label = tk.Label(
            self,
            text="Select an action below to configure your local hosting environment.",
            bg=APP_BG,
            fg=APP_MUTED_FG,
            font=("Arial", 10),
        )
        self.subtitle_label.grid(
            row=1, column=0, padx=20, pady=(0, 25), sticky="nsew"
        )

        self.divider = tk.Frame(self, height=1, bg=APP_BORDER)
        self.divider.grid(row=2, column=0, sticky="nsew", padx=40, pady=(0, 25))

        self.create_server_btn = tk.Button(
            self,
            text="Configure New Server",
            bg=APP_BUTTON_BG,
            fg=APP_BUTTON_FG,
            activebackground=APP_BUTTON_BG,
            activeforeground=APP_BUTTON_FG,
            highlightbackground=APP_BORDER,
            highlightcolor=APP_BUTTON_BG,
            font=("Arial", 10, "bold"),
            height=2,
            command=lambda: self.controller.show_screen(CreateServerScreen),
        )
        self.create_server_btn.grid(row=3, column=0, padx=40, pady=10, sticky="nsew")

        self.join_server_button = tk.Button(
            self,
            text="Join Active Connections",
            bg=APP_BUTTON_BG,
            fg=APP_BUTTON_FG,
            activebackground=APP_BUTTON_BG,
            activeforeground=APP_BUTTON_FG,
            highlightbackground=APP_BORDER,
            highlightcolor=APP_BUTTON_BG,
            font=("Arial", 10, "bold"),
            height=2,
            command=lambda: self.controller.show_screen(JoinServerScreen),
        )
        self.join_server_button.grid(row=4, column=0, padx=40, pady=10, sticky="nsew")

        self.footer_label = tk.Label(
            self,
            text=FOOTER_TEXT,
            bg=APP_BG,
            fg=APP_MUTED_FG,
            font=("Arial", 8, "italic"),
        )
        self.footer_label.grid(row=5, column=0, pady=(40, 20), sticky="nsew")

    def on_enter(self):
        self.controller.geometry("500x400")


class CreateServerScreen(BaseScreen):
    """
    This screen is used to create a host (server), where other user can access
    """
    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        # The file path to sqlite3 database, can be either absolute or relative path
        self.file_path: str = ""

        # Check whether there is a default database file saved, if not, make it empty
        self.file_path = self.check_default_path()

        self.grid_columnconfigure(0, weight=1)

        self.grid_rowconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self.grid_rowconfigure(2, weight=1)
        self.grid_rowconfigure(3, weight=1)
        self.grid_rowconfigure(4, weight=1)
        self.grid_rowconfigure(5, weight=1)
        self.grid_rowconfigure(6, weight=1)
        self.grid_rowconfigure(7, weight=1)
        self.grid_rowconfigure(8, weight=1)

        self.title_label = tk.Label(
            self,
            text="Configure Server Setting",
            bg=APP_BG,
            fg=APP_FG,
            font=("Arial", 18, "bold"),
        )
        self.title_label.grid(
            row=0, column=0, padx=20, pady=(30, 5), sticky="nsew"
        )

        _, _, current_ip = get_local_ip()
        if current_ip is None:
            self.current_ip = "failed to extract local IP Adress"
        else:
            self.current_ip: str = current_ip
            
        self.subtitle_label = tk.Label(
            self,
            text=f"Current IP Address: {self.current_ip}",
            bg=APP_BG,
            fg=APP_MUTED_FG,
            font=("Arial", 10),
        )
        self.subtitle_label.grid(
            row=1, column=0, padx=20, pady=(0, 25), sticky="nsew"
        )

        self.divider = tk.Frame(self, height=1, bg=APP_BORDER)
        self.divider.grid(row=2, column=0, sticky="nsew", padx=40, pady=(0, 25))

        self.port_frame = tk.Frame(self, bg=APP_BG)
        self.port_frame.grid(row=3, column=0, padx=40, pady=5, sticky="nsew")
        self.port_frame.grid_columnconfigure(1, weight=1)

        self.port_label = tk.Label(
            self, text="Enter port number:", bg=APP_BG, fg=APP_FG, font=("Arial", 10)
        )
        self.port_label.grid(row=3, column=0, padx=(40, 10), pady=5, sticky="w")

        self.port_entry_var = tk.StringVar()
        self.port_entry_var.trace_add("write", lambda *args: self.on_port_change())

        self.port_entry_frame = CustomEntryFrame(self)
        self.port_entry_frame.grid(row=3, column=0, padx=(170, 40), pady=0, sticky="ew")

        self.port_entry = tk.Entry(self.port_entry_frame, textvariable=self.port_entry_var, bg=APP_ENTRY_BG, fg=APP_ENTRY_FG, insertbackground=APP_FG, 
                                   highlightbackground=APP_BORDER, highlightcolor=APP_FG, highlightthickness=1)
        self.port_entry_frame.attach_entry(self.port_entry)
        self.port_entry.insert(0, "8000")

        self.file_btn = tk.Button(
            self,
            text="Choose a file from computer",
            bg=APP_BUTTON_BG,
            fg=APP_BUTTON_FG,
            activebackground=APP_BUTTON_BG,
            activeforeground=APP_BUTTON_FG,
            highlightbackground=APP_BORDER,
            highlightcolor=APP_BUTTON_BG,
            font=("Arial", 10, "bold"),
            height=2,
            command=self.select_file,
        )
        self.file_btn.grid(row=4, column=0, padx=40, pady=10, sticky="nsew")

        file_status_label_text = "No file selected"
        if self.file_path != "":
            file_status_label_text = f"Selected: {self.file_path}"

        self.file_status_label = tk.Label(
            self,
            text=file_status_label_text,
            bg=APP_BG,
            fg=APP_MUTED_FG,
            font=("Arial", 10),
        )
        self.file_status_label.grid(
            row=5, column=0, padx=20, pady=5, sticky="nsew"
        )

        self.submit_btn = tk.Button(
            self,
            text="Submit",
            bg=APP_BUTTON_BG,
            fg=APP_BUTTON_FG,
            activebackground=APP_BUTTON_BG,
            activeforeground=APP_BUTTON_FG,
            highlightbackground=APP_BORDER,
            highlightcolor=APP_BUTTON_BG,
            font=("Arial", 10, "bold"),
            height=2,
            command=self.submit
        )
        self.submit_btn.grid(row=6, column=0, padx=40, pady=10, sticky="nsew")

        self.back_home_btn = tk.Button(
            self,
            text="Back to home page",
            bg=APP_BUTTON_BG,
            fg=APP_BUTTON_FG,
            activebackground=APP_BUTTON_BG,
            activeforeground=APP_BUTTON_FG,
            highlightbackground=APP_BORDER,
            highlightcolor=APP_BUTTON_BG,
            font=("Arial", 10, "bold"),
            height=2,
            command=lambda: self.controller.show_screen(HomeScreen)
        )
        self.back_home_btn.grid(row=7, column=0, padx=40, pady=10, sticky="nsew")

        self.footer_label = tk.Label(
            self,
            text=FOOTER_TEXT,
            bg=APP_BG,
            fg=APP_MUTED_FG,
            font=("Arial", 8, "italic"),
        )
        self.footer_label.grid(
            row=8, column=0, pady=(40, 20), sticky="nsew"
        )

    def on_port_change(self):
        """
        Automatically being called when self.port_entry is being modified
        Validation checking would be performed
        """
        port = self.port_entry.get().strip()
        if not port.isdigit():
            self.port_entry_frame.enable_underline()
            self.port_entry_frame.enable_hover_info("Invalid port number (It has to be a positive integer)")
            return
        port = int(port)

        if not 1024 <= port <= 49151:
            self.port_entry_frame.enable_underline()
            self.port_entry_frame.enable_hover_info("Invalid port number (It has to be between 1024-49151)")
            return
        
        self.port_entry_frame.disable_underline()
        self.port_entry_frame.disable_hover_info()

    def select_file(self):
        """
        Save the file path user selected to self.file_path 
        """
        file_path = filedialog.askopenfilename()
        if file_path:
            self.file_path = file_path
            self.file_status_label.config(text=f"Selected: {self.file_path}")

    @staticmethod
    def check_default_path():
        """
        Check if there is already a default database file being stored, if yes, return the file path
        """
        default_relative_path = "data"
        if not os.path.isdir(default_relative_path):
            return ""
        
        default_file_relative_path = "data/database.db"
        if not os.path.isfile(default_file_relative_path):
            return ""
        
        return default_file_relative_path

    def quit_connection_and_server(self):
        if self.controller.conn:
            self.controller.conn.close()
        self.controller.server_manager.stop_server()
        
    def submit(self):
        """
        Automatically being called when self.submit_btn is being pressed, if data are valid, create the server and show MainMenuScreen
        """
        default_file_relative_path = "data/database.db"

        if not os.path.isdir("data"):
            try:
                os.mkdir("data")
            except:
                messagebox.showerror("Error", "Failed to create default directory.")
                return

        # Create database file if there is no default file found, nor user selected any file
        if self.file_path == "":
            error_code, error_message = create_database_file(default_file_relative_path)
            if error_code != ErrorCode.success:
                messagebox.showerror("Error", f"Failed to create the database file, \nError Code: {error_code_decode(error_code)}, "
                                     f"\nError Message: {error_message}")
                return
            self.file_path = default_file_relative_path
        
        # Check if the user selected path exist or not
        if not os.path.isfile(self.file_path):
            messagebox.showerror("Error", "The file given does not exist.")
            return
        
        # If the user selected path is the same as default path, then replace the user selected one with default one
        # The purpose of this part is to ensure that we won't copy the same file into the same file
        # It's to prevent error in the next part
        if os.path.samefile(self.file_path, default_file_relative_path):
            self.file_path = default_file_relative_path

        # Make the directory "data", then copy it to the default location
        if self.file_path != default_file_relative_path:
            try:
                if not os.path.isdir("data"):
                    os.mkdir("data")
                shutil.copy(self.file_path, default_file_relative_path)
            except Exception as e:
                messagebox.showerror("Error", f"Failed to copy the file to the app, \nError Message: {repr(e)}")
                return
        
        # Check whether the port provided is a positive integer
        port = self.port_entry.get().strip()
        if not port.isdigit():
            messagebox.showerror("Error", f"Invalid port number (It has to be a positive integer)")
            return
        port = int(port)

        # Check wether the port provided is betweeen 1024 and 49151
        if not 1024 <= port <= 49151:
            messagebox.showerror("Error", f"Invalid port number (It has to be between 1024-49151)")
            return
        
        # Connect to the sqlite3 file
        error_code, error_message, conn = read_database_file(default_file_relative_path)
        if not conn:
            messagebox.showerror("Error", f"Failed to extract data from the database file, \nError Code: {error_code_decode(error_code)}, "
                                 f"\nError Message: {error_message}")
            self.quit_connection_and_server()
            return
        self.controller.conn = conn

        # Start the server (host)
        error_code, error_message = self.controller.server_manager.start_server(self.controller.conn, port)
        if error_code != ErrorCode.success:
            messagebox.showerror("Error", f"Failed to start the server, \nError Code: {error_code_decode(error_code)}, "
                                 f"\nError Message: {error_message}")
            self.quit_connection_and_server()
            return
        
        # Start the client side manager
        self.controller.client_manager.init_server_info(self.current_ip, port)
        error_code, error_message = self.controller.client_manager.verify_app_name()
        if error_code != ErrorCode.success:
            messagebox.showerror("Error", f"Failed to connect to the server, \nError Code: {error_code_decode(error_code)}, "
                                 f"\nError Message: {error_message}")
            self.quit_connection_and_server()
            return

        self.file_status_label.config(text=f"Selected: {self.file_path}")    
        self.controller.host_or_client = 1
        self.controller.show_screen(MainMenuScreen)


class JoinServerScreen(BaseScreen):
    """
    This screen is used to connect to the server that is already being created on the same network
    """
    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        self.grid_columnconfigure(0, weight=1)

        self.grid_rowconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self.grid_rowconfigure(2, weight=1)
        self.grid_rowconfigure(3, weight=1)
        self.grid_rowconfigure(4, weight=1)
        self.grid_rowconfigure(5, weight=1)
        self.grid_rowconfigure(6, weight=1)
        self.grid_rowconfigure(7, weight=1)

        self.title_label = tk.Label(
            self,
            text="Join Active Connections",
            bg=APP_BG,
            fg=APP_FG,
            font=("Arial", 18, "bold"),
        )
        self.title_label.grid(
            row=0, column=0, padx=20, pady=(30, 5), sticky="nsew"
        )

        self.subtitle_label = tk.Label(
            self,
            text="Enter the remote hosting details below.",
            bg=APP_BG,
            fg=APP_MUTED_FG,
            font=("Arial", 10),
        )
        self.subtitle_label.grid(
            row=1, column=0, padx=20, pady=(0, 25), sticky="nsew"
        )

        self.divider = tk.Frame(self, height=1, bg=APP_BORDER)
        self.divider.grid(row=2, column=0, sticky="nsew", padx=40, pady=(0, 25))

        self.ip_label = tk.Label(
            self, text="Enter IP Address:", bg=APP_BG, fg=APP_FG, font=("Arial", 10)
        )
        self.ip_label.grid(row=3, column=0, padx=(40, 10), pady=5, sticky="w")

        self.ip_entry_var = tk.StringVar()
        self.ip_entry_var.trace_add("write", lambda *args: self.on_ip_change())

        self.ip_entry_frame = CustomEntryFrame(self)
        self.ip_entry_frame.grid(row=3, column=0, padx=(170, 40), pady=5, sticky="ew")

        self.ip_entry = tk.Entry(self.ip_entry_frame, textvariable=self.ip_entry_var, bg=APP_ENTRY_BG, fg=APP_ENTRY_FG, insertbackground=APP_FG, highlightbackground=APP_BORDER, highlightcolor=APP_FG, highlightthickness=1)
        self.ip_entry_frame.attach_entry(self.ip_entry)
        self.ip_entry.insert(0, "127.0.0.1")

        self.port_label = tk.Label(
            self, text="Enter port number:", bg=APP_BG, fg=APP_FG, font=("Arial", 10)
        )
        self.port_label.grid(row=4, column=0, padx=(40, 10), pady=5, sticky="w")

        self.port_entry_var = tk.StringVar()
        self.port_entry_var.trace_add("write", lambda *args: self.on_port_change())

        self.port_entry_frame = CustomEntryFrame(self)
        self.port_entry_frame.grid(row=4, column=0, padx=(170, 40), pady=5, sticky="ew")

        self.port_entry = tk.Entry(self.port_entry_frame, textvariable=self.port_entry_var, bg=APP_ENTRY_BG, fg=APP_ENTRY_FG, insertbackground=APP_FG, highlightbackground=APP_BORDER, highlightcolor=APP_FG, highlightthickness=1)
        self.port_entry_frame.attach_entry(self.port_entry)
        self.port_entry.insert(0, "8000")

        self.submit_btn = tk.Button(
            self,
            text="Connect",
            bg=APP_BUTTON_BG,
            fg=APP_BUTTON_FG,
            activebackground=APP_BUTTON_BG,
            activeforeground=APP_BUTTON_FG,
            highlightbackground=APP_BORDER,
            highlightcolor=APP_BUTTON_BG,
            font=("Arial", 10, "bold"),
            height=2,
            command=self.submit
        )
        self.submit_btn.grid(row=5, column=0, padx=40, pady=10, sticky="nsew")

        self.back_home_btn = tk.Button(
            self,
            text="Back to home page",
            bg=APP_BUTTON_BG,
            fg=APP_BUTTON_FG,
            activebackground=APP_BUTTON_BG,
            activeforeground=APP_BUTTON_FG,
            highlightbackground=APP_BORDER,
            highlightcolor=APP_BUTTON_BG,
            font=("Arial", 10, "bold"),
            height=2,
            command=lambda: self.controller.show_screen(HomeScreen)
        )
        self.back_home_btn.grid(row=6, column=0, padx=40, pady=10, sticky="nsew")

        self.footer_label = tk.Label(
            self,
            text=FOOTER_TEXT,
            bg=APP_BG,
            fg=APP_MUTED_FG,
            font=("Arial", 8, "italic"),
        )
        self.footer_label.grid(
            row=7, column=0, pady=(40, 20), sticky="nsew"
        )

    def on_ip_change(self):
        """
        Automatically being called when self.ip_entry is being changed, then perform validation checking
        """
        ip_address = self.ip_entry.get().strip()

        try:
            import ipaddress
            ipaddress.ip_address(ip_address)
        except Exception as e:
            self.ip_entry_frame.enable_underline()
            self.ip_entry_frame.enable_hover_info(f"Invalid IP address, \nError Message: {repr(e)}")
            return
        
        self.ip_entry_frame.disable_underline()
        self.ip_entry_frame.disable_hover_info()

    def on_port_change(self):
        """
        Automatically being called when self.port_entry is being changed, then perform validation checking
        """

        port = self.port_entry.get().strip()
        if not port.isdigit():
            self.port_entry_frame.enable_underline()
            self.port_entry_frame.enable_hover_info("Invalid port number (It has to be a positive integer)")
            return
        port = int(port)

        if not 1024 <= port <= 49151:
            self.port_entry_frame.enable_underline()
            self.port_entry_frame.enable_hover_info("Invalid port number (It has to be between 1024-49151)")
            return
        
        self.port_entry_frame.disable_underline()
        self.port_entry_frame.disable_hover_info()


    def submit(self):
        """
        Automatically beinf called when self.submit is being pressed, then intialize self.client_manager for connection to the host
        """
        ip_address = self.ip_entry.get().strip()
        port = self.port_entry.get().strip()

        try:
            import ipaddress
            ipaddress.ip_address(ip_address)
        except Exception as e:
            messagebox.showerror("Error", f"Invalid IP address, \nError Message: {repr(e)}")
            return

        if not port.isdigit():
            messagebox.showerror("Error", "Invalid port number (It has to be a positive integer).")
            return
        
        port = int(port)
        if not 1024 <= port <= 49151:
            messagebox.showerror("Error", "Invalid port number (It has to be between 1024-49151).")
            return
        
        self.controller.client_manager.init_server_info(ip_address, port)
        error_code, error_message = self.controller.client_manager.verify_app_name()
        if error_code != ErrorCode.success:
            messagebox.showerror("Error", f"Failed to connect to the server, \nError Code: {error_code_decode(error_code)}, "
                                 f"\nError Message: {error_message}")
            return
            
        self.controller.host_or_client = 2
        self.controller.show_screen(MainMenuScreen)


class MainMenuScreen(BaseScreen):
    """
    The main menu for different options
    """
    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        self.grid_columnconfigure(0, weight=1)

        self.grid_rowconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self.grid_rowconfigure(2, weight=1)
        self.grid_rowconfigure(3, weight=1)
        self.grid_rowconfigure(4, weight=1)
        self.grid_rowconfigure(5, weight=1)
        self.grid_rowconfigure(6, weight=1)

        self.title_label = tk.Label(
            self,
            text="Main Menu",
            bg=APP_BG,
            fg=APP_FG,
            font=("Arial", 18, "bold"),
        )
        self.title_label.grid(row=0, column=0, padx=20, pady=(30, 5), sticky="nsew")

        self.subtitle_label = tk.Label(
            self,
            text="Select an administrative option below to manage the system.",
            bg=APP_BG,
            fg=APP_MUTED_FG,
            font=("Arial", 10),
        )
        self.subtitle_label.grid(row=1, column=0, padx=20, pady=(0, 25), sticky="nsew")

        self.divider = tk.Frame(self, height=1, bg=APP_BORDER)
        self.divider.grid(row=2, column=0, sticky="nsew", padx=40, pady=(0, 25))

        self.project_info_btn = tk.Button(
            self,
            text="Configure Project Info",
            bg=APP_BUTTON_BG,
            fg=APP_BUTTON_FG,
            activebackground=APP_BUTTON_BG,
            activeforeground=APP_BUTTON_FG,
            highlightbackground=APP_BORDER,
            highlightcolor=APP_BUTTON_BG,
            font=("Arial", 10, "bold"),
            height=2,
            command=lambda: self.controller.show_screen(ProjectInfoScreen),
        )
        self.project_info_btn.grid(row=3, column=0, padx=40, pady=10, sticky="nsew")

        self.student_info_btn = tk.Button(
            self,
            text="Configure Student Info",
            bg=APP_BUTTON_BG,
            fg=APP_BUTTON_FG,
            activebackground=APP_BUTTON_BG,
            activeforeground=APP_BUTTON_FG,
            highlightbackground=APP_BORDER,
            highlightcolor=APP_BUTTON_BG,
            font=("Arial", 10, "bold"),
            height=2,
            command=lambda: self.controller.show_screen(StudentInfoScreen),
        )
        self.student_info_btn.grid(row=4, column=0, padx=40, pady=10, sticky="nsew")

        self.disconnect_btn = tk.Button(
            self,
            text="Disconnect / Exit",
            bg=APP_BUTTON_BG,
            fg=APP_BUTTON_FG,
            activebackground=APP_BUTTON_BG,
            activeforeground=APP_BUTTON_FG,
            highlightbackground=APP_BORDER,
            highlightcolor=APP_BUTTON_BG,
            font=("Arial", 10, "bold"),
            height=2,
            command=self.disconnect,
        )
        self.disconnect_btn.grid(row=5, column=0, padx=40, pady=10, sticky="nsew")

        self.footer_label = tk.Label(
            self,
            text=FOOTER_TEXT,
            bg=APP_BG,
            fg=APP_MUTED_FG,
            font=("Arial", 8, "italic"),
        )
        self.footer_label.grid(row=6, column=0, pady=(40, 20), sticky="nsew")

    def disconnect(self):
        if self.controller.host_or_client == 1:
            self.controller.server_manager.stop_server()
            if self.controller.conn:
                self.controller.conn.close()
                self.controller.conn = None

        self.controller.client_manager = ClientManager()
        
        self.controller.host_or_client = 0
        self.controller.show_screen(HomeScreen)

    def on_enter(self):
        self.controller.geometry("500x400")

        # Get the project name from the database
        error_code, error_message, project_name = self.controller.client_manager.get_project_name()
        if error_code != ErrorCode.success:
            messagebox.showerror("Error", f"Failed to extract project name, \nError Code: {error_code_decode(error_code)}, "
                                 f"\nError Message: {error_message}")
            self.disconnect()
            return
        
        self.controller.title(project_name)


class ProjectInfoScreen(BaseScreen):
    """
    Showing information like server ip address, and configure information such as project name, the
    scores every project has, and the score of every place of the ranking
    """
    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        self.grid_columnconfigure(0, weight=1)

        self.grid_rowconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self.grid_rowconfigure(2, weight=1)
        self.grid_rowconfigure(3, weight=1)
        self.grid_rowconfigure(4, weight=2)
        self.grid_rowconfigure(5, weight=2)
        self.grid_rowconfigure(6, weight=5)
        self.grid_rowconfigure(7, weight=2)
        self.grid_rowconfigure(8, weight=2)
        self.grid_rowconfigure(9, weight=1)

        self.title_label = tk.Label(
            self,
            text="Configure Project Info",
            bg=APP_BG,
            fg=APP_FG,
            font=("Arial", 18, "bold"),
        )
        self.title_label.grid(row=0, column=0, padx=20, pady=(30, 5), sticky="nsew")

        self.subtitle_label = tk.Label(
            self,
            text="Update the project information and the scores used by the system.",
            bg=APP_BG,
            fg=APP_MUTED_FG,
            font=("Arial", 10),
        )
        self.subtitle_label.grid(row=1, column=0, padx=20, pady=(0, 5), sticky="nsew")

        self.ip_label = tk.Label(
            self,
            text="Current IP Address and Port Number: Loading...",
            bg=APP_BG,
            fg=APP_MUTED_FG,
            font=("Arial", 10),
        )
        self.ip_label.grid(row=2, column=0, padx=20, pady=(0, 10), sticky="nsew")

        self.divider = tk.Frame(self, height=1, bg=APP_BORDER)
        self.divider.grid(row=3, column=0, sticky="nsew", padx=40, pady=(0, 15))

        self.name_frame = tk.Frame(self, bg=APP_BG)
        self.name_frame.grid(row=4, column=0, padx=40, pady=5, sticky="nsew")
        self.name_frame.grid_columnconfigure(1, weight=1)

        self.name_label = tk.Label(
            self, text="Project Name:", bg=APP_BG, fg=APP_FG, font=("Arial", 10)
        )
        self.name_label.grid(row=4, column=0, padx=(40, 10), pady=5, sticky="w")

        self.project_var = tk.StringVar()
        self.project_var.trace_add("write", lambda *args: self.on_project_name_change())

        self.project_name_entry_frame = CustomEntryFrame(self)
        self.project_name_entry_frame.grid(row=4, column=0, padx=(170, 40), pady=5, sticky="ew")

        self.project_name_entry = tk.Entry(self.project_name_entry_frame, textvariable=self.project_var, bg=APP_ENTRY_BG, fg=APP_ENTRY_FG, insertbackground=APP_FG, highlightbackground=APP_BORDER, highlightcolor=APP_FG, highlightthickness=1)
        self.project_name_entry_frame.attach_entry(self.project_name_entry)

        """
        The scores every project has, one entry per field of event_default_score. The entry is
        wrapped in a CustomEntryFrame, which is what underlines an invalid score and shows the
        reason when the entry is hovered
        """
        self.default_score_frame = tk.Frame(self, bg=APP_BG)
        self.default_score_frame.grid(row=5, column=0, padx=40, pady=(5, 5), sticky="nsew")

        for column_index in range(len(EventScore.DEFAULT)):
            self.default_score_frame.grid_columnconfigure(column_index, weight=1)

        self.default_score_title_label = tk.Label(
            self.default_score_frame,
            text="Default Event Scores:",
            bg=APP_BG,
            fg=APP_FG,
            font=("Arial", 10, "bold"),
        )
        self.default_score_title_label.grid(row=0, column=0, columnspan=len(EventScore.DEFAULT), sticky="w", pady=(0, 5))

        self.default_score_vars: dict[str, tk.StringVar] = {}
        self.default_score_entry_frames: dict[str, CustomEntryFrame] = {}

        for column_index, field in enumerate(EventScore.DEFAULT):
            score_cell = tk.Frame(self.default_score_frame, bg=APP_BG)
            score_cell.grid(row=1, column=column_index, sticky="ew", padx=(0, 10))
            score_cell.grid_columnconfigure(1, weight=1)

            score_label = tk.Label(score_cell, text=f"{field}:", bg=APP_BG, fg=APP_FG, font=("Arial", 10))
            score_label.grid(row=0, column=0, sticky="w", padx=(0, 5))

            score_var = tk.StringVar()
            score_var.trace_add("write", lambda *args, changed_field=field: self.validate_default_score(changed_field))

            score_entry_frame = CustomEntryFrame(score_cell)
            score_entry_frame.grid(row=0, column=1, sticky="ew")

            score_entry = tk.Entry(score_entry_frame, textvariable=score_var, width=8, justify="center", bg=APP_ENTRY_BG, fg=APP_ENTRY_FG, insertbackground=APP_FG, highlightbackground=APP_BORDER, highlightcolor=APP_FG, highlightthickness=1)
            score_entry_frame.attach_entry(score_entry)

            self.default_score_vars[field] = score_var
            self.default_score_entry_frames[field] = score_entry_frame

        self.default_score_error_label = tk.Label(
            self.default_score_frame, text="", bg=APP_BG, fg=APP_ERROR, font=("Arial", 8)
        )
        self.default_score_error_label.grid(row=2, column=0, columnspan=len(EventScore.DEFAULT), sticky="w")

        """
        The score of every place of the ranking. The list is drawn from ranking_score_values, which
        is the only thing that holds the scores, so a place can be added or removed by changing that
        list and drawing it again
        """
        self.ranking_frame = tk.Frame(self, bg=APP_BG)
        self.ranking_frame.grid(row=6, column=0, padx=40, pady=(5, 5), sticky="nsew")
        self.ranking_frame.grid_columnconfigure(0, weight=1)
        self.ranking_frame.grid_rowconfigure(2, weight=1)

        self.ranking_title_label = tk.Label(
            self.ranking_frame,
            text="Ranking Scores:",
            bg=APP_BG,
            fg=APP_FG,
            font=("Arial", 10, "bold"),
        )
        self.ranking_title_label.grid(row=0, column=0, sticky="w")

        self.ranking_hint_label = tk.Label(
            self.ranking_frame,
            text="Add a place to build the ranking, only the last place can be deleted.",
            bg=APP_BG,
            fg=APP_MUTED_FG,
            font=("Arial", 8, "italic"),
        )
        self.ranking_hint_label.grid(row=1, column=0, sticky="w", pady=(0, 5))

        self.ranking_list_frame = tk.Frame(self.ranking_frame, bg=APP_BG)
        self.ranking_list_frame.grid(row=2, column=0, sticky="nsew")
        self.ranking_list_frame.grid_columnconfigure(0, weight=1)
        self.ranking_list_frame.grid_rowconfigure(0, weight=1)

        self.ranking_canvas = tk.Canvas(self.ranking_list_frame, bg=APP_BG, highlightthickness=0, height=140)
        ranking_scrollbar = ttk.Scrollbar(self.ranking_list_frame, orient="vertical", command=self.ranking_canvas.yview)
        self.ranking_rows_frame = tk.Frame(self.ranking_canvas, bg=APP_BG)

        self.ranking_rows_frame.bind(
            "<Configure>",
            lambda event: self.ranking_canvas.configure(scrollregion=self.ranking_canvas.bbox("all")))

        self.ranking_canvas_window = self.ranking_canvas.create_window((0, 0), window=self.ranking_rows_frame, anchor="nw")
        self.ranking_canvas.bind("<Configure>", lambda event: self.ranking_canvas.itemconfig(self.ranking_canvas_window, width=event.width))
        self.ranking_canvas.configure(yscrollcommand=ranking_scrollbar.set)
        self.ranking_canvas.bind("<MouseWheel>", self.on_ranking_mouse_wheel)

        self.ranking_canvas.grid(row=0, column=0, sticky="nsew")
        ranking_scrollbar.grid(row=0, column=1, sticky="ns")

        self.ranking_btn_frame = tk.Frame(self.ranking_frame, bg=APP_BG)
        self.ranking_btn_frame.grid(row=3, column=0, sticky="ew", pady=(5, 0))
        self.ranking_btn_frame.grid_columnconfigure(0, weight=1)
        self.ranking_btn_frame.grid_columnconfigure(1, weight=1)

        self.add_place_btn = tk.Button(
            self.ranking_btn_frame,
            text="Add Place",
            bg=APP_BUTTON_BG,
            fg=APP_BUTTON_FG,
            activebackground=APP_BUTTON_BG,
            activeforeground=APP_BUTTON_FG,
            highlightbackground=APP_BORDER,
            highlightcolor=APP_BUTTON_BG,
            font=("Arial", 10, "bold"),
            command=self.add_ranking_place,
        )
        self.add_place_btn.grid(row=0, column=0, padx=(0, 5), sticky="ew")

        self.delete_place_btn = tk.Button(
            self.ranking_btn_frame,
            text="Delete Last Place",
            bg=APP_BUTTON_BG,
            fg=APP_BUTTON_FG,
            activebackground=APP_BUTTON_BG,
            activeforeground=APP_BUTTON_FG,
            highlightbackground=APP_BORDER,
            highlightcolor=APP_BUTTON_BG,
            font=("Arial", 10, "bold"),
            command=self.delete_last_ranking_place,
        )
        self.delete_place_btn.grid(row=0, column=1, padx=(5, 0), sticky="ew")

        self.ranking_error_label = tk.Label(
            self.ranking_frame, text="", bg=APP_BG, fg=APP_ERROR, font=("Arial", 8)
        )
        self.ranking_error_label.grid(row=4, column=0, sticky="w")

        self.save_btn = tk.Button(
            self,
            text="Save Changes",
            bg=APP_BUTTON_BG,
            fg=APP_BUTTON_FG,
            activebackground=APP_BUTTON_BG,
            activeforeground=APP_BUTTON_FG,
            highlightbackground=APP_BORDER,
            highlightcolor=APP_BUTTON_BG,
            font=("Arial", 10, "bold"),
            height=2,
            command=self.save_changes,
        )
        self.save_btn.grid(row=7, column=0, padx=40, pady=10, sticky="nsew")

        self.back_btn = tk.Button(
            self,
            text="Back to Main Menu",
            bg=APP_BUTTON_BG,
            fg=APP_BUTTON_FG,
            activebackground=APP_BUTTON_BG,
            activeforeground=APP_BUTTON_FG,
            highlightbackground=APP_BORDER,
            highlightcolor=APP_BUTTON_BG,
            font=("Arial", 10, "bold"),
            height=2,
            command=lambda: self.back_to_main_menu(),
        )
        self.back_btn.grid(row=8, column=0, padx=40, pady=10, sticky="nsew")

        self.footer_label = tk.Label(
            self,
            text=FOOTER_TEXT,
            bg=APP_BG,
            fg=APP_MUTED_FG,
            font=("Arial", 8, "italic"),
        )
        self.footer_label.grid(row=9, column=0, pady=(10, 10), sticky="nsew")

        self.current_project_name: str = ""

        self.undo_history: list[dict[str, Any]] = []
        self.redo_history: list[dict[str, Any]] = []
        self.last_save_undo_history = []

        self.non_user_change: bool = False

        """
        current_default_score: The text every score of a project was last saved with, which is what
            tells whether the user has changed one of them since
        ranking_score_values: The text of the score of every place of the ranking, where the
            position in the list is the place itself, index 0 being the 1st place
        current_ranking_score: The ranking that was last saved, which is what tells whether the user
            has changed a score, added a place or removed one since
        ranking_score_vars: The variable of the entry of each place, which is rebuilt whenever a
            place is added or removed and always holds the same text as ranking_score_values
        ranking_entry_frames: The wrapper of the entry of each place, which is what underlines an
            invalid score
        """
        self.current_default_score: dict[str, str] = {}
        self.ranking_score_values: list[str] = []
        self.current_ranking_score: list[str] = []
        self.ranking_score_vars: list[tk.StringVar] = []
        self.ranking_entry_frames: list[CustomEntryFrame] = []
    """
    Here start the undo and redo logic

    If there are changed, append a dictionary into the undo list
    If undo is being called, the last item in the undo list append to the redo list
    If redo is being called, the last item in the redo list append to the undo list
    """

    def on_project_name_change(self):
        if self.non_user_change:
            return
        
        """
        If a change is made on the same grid right after another change is made on the same grid, 
            we normally merge 2 changes as 1. But there are 2 exceptional case:
        1. There is a save in between
        2. If there is nothing in the undo stack
        3. If there is something in the redo stack (As it means the 2 user input is actually seperated)
        """

        if self.undo_history == self.last_save_undo_history:
            self.undo_history.append({"change_type": "project_name_change", "change_from": self.current_project_name,
                                      "change_to": self.project_name_entry.get().strip()})
        
        elif len(self.undo_history) == 0 or len(self.redo_history) != 0:
            self.undo_history.append({"change_type": "project_name_change", "change_from": self.current_project_name,
                                      "change_to": self.project_name_entry.get().strip()})

        elif self.undo_history[-1]["change_type"] == "project_name_change":
            self.undo_history[-1]["change_to"] = self.project_name_entry.get().strip()

        else:
            self.undo_history.append({"change_type": "project_name_change", "change_from": self.current_project_name,
                                      "change_to": self.project_name_entry.get().strip()})

        self.current_project_name = self.project_name_entry.get()
        self.redo_history = []

    def validate_default_score(self, field: str) -> bool:
        """
        Check the score of one of the fields every project has, which is called on every change of
        its entry so that the user is told about an invalid score while typing it

        Args:
            field: The field of event_default_score the entry belongs to

        Return:
            Whether the score is valid
        """
        score_var = self.default_score_vars[field]
        is_valid = EventScore.is_valid(score_var.get())
        self.show_score_error(self.default_score_entry_frames[field], is_valid)

        self.default_score_error_label.config(text=self.default_score_error_text())
        return is_valid

    def validate_all_default_score(self) -> bool:
        """
        Check the score of every field every project has, so that all of them are checked and
        underlined at once rather than stopping at the first invalid one

        Return:
            Whether every score is valid
        """
        return all([self.validate_default_score(field) for field in EventScore.DEFAULT])

    def default_score_error_text(self) -> str:
        """
        The message shown under the scores every project has, which names the first score that is
        not valid

        Return:
            The message, which is empty when every score is valid
        """
        for field in EventScore.DEFAULT:
            value = self.default_score_vars[field].get()
            if value.strip() == "":
                return f"{field} cannot be empty"

            if not EventScore.is_valid(value):
                return f"{field} has to be a whole number"

        return ""

    def collect_default_score(self) -> dict[str, str]:
        """
        The text of every score entry of the fields every project has

        Return:
            A dictionary holding the text of the entry of each field
        """
        return {field: self.default_score_vars[field].get().strip() for field in EventScore.DEFAULT}

    def default_score_changes_exist(self) -> bool:
        """
        Whether the user has changed a score of the fields every project has since they were saved

        Return:
            Whether one of the scores differs from the one that was last saved
        """
        return self.collect_default_score() != self.current_default_score

    def validate_ranking_score(self, index: int) -> bool:
        """
        Check the score of one place of the ranking, which is called on every change of its entry so
        that the user is told about an invalid score while typing it

        Args:
            index: The position of the place in the ranking, where 0 is the 1st place

        Return:
            Whether the score is valid
        """
        score_var = self.ranking_score_vars[index]
        self.ranking_score_values[index] = score_var.get()

        is_valid = EventScore.is_valid(score_var.get())
        self.show_score_error(self.ranking_entry_frames[index], is_valid)

        self.ranking_error_label.config(text=self.ranking_error_text())
        return is_valid

    def validate_all_ranking_score(self) -> bool:
        """
        Check the score of every place of the ranking

        Return:
            Whether every score is valid
        """
        return all([self.validate_ranking_score(index) for index in range(len(self.ranking_score_values))])

    def ranking_error_text(self) -> str:
        """
        The message shown under the ranking, which names the first score that is not valid

        Return:
            The message, which is empty when every score is valid
        """
        for value in self.ranking_score_values:
            if value.strip() == "":
                return "Every place of the ranking needs a score"

            if not EventScore.is_valid(value):
                return "Every score of the ranking has to be a whole number"

        return ""

    def show_score_error(self, entry_frame: CustomEntryFrame, is_valid: bool):
        """
        Underline the entry of a score that is not valid and show the reason when it is hovered, or
        remove both of them when it is valid

        Args:
            entry_frame: The wrapper of the entry holding the score
            is_valid: Whether the score of that entry is valid
        """
        if is_valid:
            entry_frame.disable_underline()
            entry_frame.disable_hover_info()
            return

        entry_frame.enable_underline()
        entry_frame.enable_hover_info(text="This has to be a whole number and cannot be empty")

    def collect_ranking_score(self) -> list[int]:
        """
        The score of every place of the ranking, in the order of their place, ready to be sent to the
        server. Every score has to be valid, which is what validate_all_ranking_score checks

        Return:
            The score of the 1st place first, then the one of the 2nd place, and so on
        """
        return [int(value.strip()) for value in self.ranking_score_values]

    def collect_ranking_score_text(self) -> list[str]:
        """
        The text of every place of the ranking, in the order of their place, which is what tells
        whether the ranking the user is looking at differs from the one that was saved

        Return:
            The text of the 1st place first, then the one of the 2nd place, and so on
        """
        return [value.strip() for value in self.ranking_score_values]

    def ranking_score_changes_exist(self) -> bool:
        """
        Whether the user has changed the ranking since it was last saved, which also covers a place
        that was added or removed

        Return:
            Whether the ranking differs from the one that was last saved
        """
        return self.collect_ranking_score_text() != self.current_ranking_score

    def render_ranking_rows(self):
        """
        Draw the ranking list from self.ranking_score_values, one row per place

        The whole list is drawn again whenever a place is added or removed, and since the text of
        the entries that are already there is kept in self.ranking_score_values, no change is lost
        """
        for widget in self.ranking_rows_frame.winfo_children():
            widget.destroy()

        self.ranking_score_vars = []
        self.ranking_entry_frames = []

        self.ranking_rows_frame.grid_columnconfigure(0, weight=0, minsize=120)
        self.ranking_rows_frame.grid_columnconfigure(1, weight=1)

        place_header = tk.Label(self.ranking_rows_frame, text="Place", font=("Arial", 10, "bold"), bg=APP_HEADER_BG, fg=APP_HEADER_FG, bd=1, relief="groove")
        place_header.grid(row=0, column=0, sticky="nsew", padx=(0, 5), pady=1)

        score_header = tk.Label(self.ranking_rows_frame, text="Score", font=("Arial", 10, "bold"), bg=APP_HEADER_BG, fg=APP_HEADER_FG, bd=1, relief="groove")
        score_header.grid(row=0, column=1, sticky="nsew", pady=1)

        for header in (place_header, score_header):
            header.bind("<MouseWheel>", self.on_ranking_mouse_wheel)

        for index, value in enumerate(self.ranking_score_values):
            place_cell = tk.Label(self.ranking_rows_frame, text=EventScore.place_label(index + 1), font=("Arial", 10), bg=APP_CELL_BG, fg=APP_CELL_FG, bd=1, relief="groove", anchor="w", padx=5)
            place_cell.grid(row=index + 1, column=0, sticky="nsew", padx=(0, 5), pady=1)

            score_var = tk.StringVar()
            score_var.trace_add("write", lambda *args, changed_index=index: self.validate_ranking_score(changed_index))

            score_entry_frame = CustomEntryFrame(self.ranking_rows_frame)
            score_entry_frame.grid(row=index + 1, column=1, sticky="nsew", pady=1)

            score_entry = tk.Entry(score_entry_frame, textvariable=score_var, justify="center", bg=APP_ENTRY_BG, fg=APP_ENTRY_FG, insertbackground=APP_FG, highlightbackground=APP_BORDER, highlightcolor=APP_FG, highlightthickness=1)
            score_entry_frame.attach_entry(score_entry)

            self.ranking_score_vars.append(score_var)
            self.ranking_entry_frames.append(score_entry_frame)

            # Setting the variable writes the same text back into ranking_score_values and checks it
            score_var.set(value)

            for widget in (place_cell, score_entry, score_entry_frame):
                widget.bind("<MouseWheel>", self.on_ranking_mouse_wheel)

        self.delete_place_btn.config(state=("normal" if len(self.ranking_score_values) > 0 else "disabled"))

        self.ranking_canvas.update_idletasks()
        self.ranking_canvas.configure(scrollregion=self.ranking_canvas.bbox("all"))

    def on_ranking_mouse_wheel(self, event):
        """
        Scroll the ranking list with the wheel of the mouse, which only reaches this function while
        the mouse is over a part of the ranking
        """
        self.ranking_canvas.yview_scroll(int(-2 * (event.delta / 120)), "units")

    def scroll_ranking(self, position: float):
        """
        Scroll the ranking list to the given position

        Args:
            position: The position to scroll to, where 0 is the top and 1 the bottom
        """
        self.ranking_canvas.update_idletasks()
        self.ranking_canvas.yview_moveto(position)

    def add_ranking_place(self):
        """
        Add a place after the last one of the ranking, which is left without a score for the user to
        fill in
        """
        self.ranking_score_values.append("")

        self.render_ranking_rows()
        self.scroll_ranking(1)

    def delete_last_ranking_place(self):
        """
        Remove the last place of the ranking

        A place in the middle cannot be removed, as the places always run from the 1st to the last
        one without a gap, so the button that calls this only ever removes the last one
        """
        if len(self.ranking_score_values) == 0:
            return

        self.ranking_score_values.pop()
        self.render_ranking_rows()

    def save_ranking_score(self) -> bool:
        """
        Save the ranking scores to the database, which is the whole ranking, so the places the user
        removed are the ones the database no longer holds

        Return:
            Whether the ranking scores are saved, which is also True when the ranking is already the
            one the database holds
        """
        if not self.ranking_score_changes_exist():
            return True

        if not self.validate_all_ranking_score():
            messagebox.showerror("Error", "Failed to save the ranking scores, every score has to be a whole number and cannot be empty.")
            return False

        error_code, error_message = self.controller.client_manager.change_ranking_score(self.collect_ranking_score())
        if error_code != ErrorCode.success:
            messagebox.showerror("Error", f"Failed to save the ranking scores, \nError Code: {error_code_decode(error_code)}, "
                                 f"\nError Message: {error_message}")
            return False

        self.current_ranking_score = self.collect_ranking_score_text()
        return True

    def load_event_default_score(self, score_table: list[tuple[str, int]]):
        """
        Fill the score entries and the ranking list from the rows of event_default_score

        A database created before the scores every project has existed holds no row for them, in
        which case the scores a new project starts with are shown and are stored once the user saves

        Args:
            score_table: The list of (field, score) the server returned
        """
        stored_score = {field: score for field, score in score_table}

        for field, starting_score in EventScore.DEFAULT.items():
            self.default_score_vars[field].set(str(stored_score.get(field, starting_score)))

        self.current_default_score = self.collect_default_score()

        # The place of a ranking row is held by its own field, so the ranking is rebuilt in the
        # order of the places rather than in the order the rows are returned in. A database holds no
        # ranking row until the user adds a place, which leaves the ranking empty to begin with
        stored_ranking_score: dict[int, int] = {}
        for field, score in score_table:
            place = EventScore.ranking_place(field)
            if place is not None:
                stored_ranking_score[place] = score

        self.ranking_score_values = [str(stored_ranking_score[place]) for place in sorted(stored_ranking_score)]
        self.current_ranking_score = self.collect_ranking_score_text()

        self.render_ranking_rows()
        self.scroll_ranking(0)

    def save_changes(self) -> bool:
        """
        Save the changes of the screen to the database, which are the project name, the scores every
        project has, and the ranking

        Everything is checked before anything is written, so a score that is not valid never leaves
        a part of the changes saved

        Return:
            Whether the changes are saved, which is also True when there is nothing to save
        """
        is_project_name_changed = self.undo_history != self.last_save_undo_history
        is_default_score_changed = self.default_score_changes_exist()
        is_ranking_score_changed = self.ranking_score_changes_exist()

        if not is_project_name_changed and not is_default_score_changed and not is_ranking_score_changed:
            return True

        if not self.validate_all_default_score():
            messagebox.showerror("Error", "Failed to save the changes, every score has to be a whole number and cannot be empty.")
            return False

        if not self.validate_all_ranking_score():
            messagebox.showerror("Error", "Failed to save the changes, every score of the ranking has to be a whole number and cannot be empty.")
            return False

        if is_project_name_changed:
            project_name = self.project_name_entry.get().strip()
            error_code, error_message = self.controller.client_manager.change_project_info(project_name)
            if error_code != ErrorCode.success:
                messagebox.showerror("Error", f"Failed to save the changes, \nError Code: {error_code_decode(error_code)}, "
                                     f"\nError Message: {error_message}")
                return False

            self.last_save_undo_history = deepcopy(self.undo_history)

        if is_default_score_changed:
            default_score = {field: int(value) for field, value in self.collect_default_score().items()}

            error_code, error_message = self.controller.client_manager.change_event_default_score(default_score)
            if error_code != ErrorCode.success:
                messagebox.showerror("Error", f"Failed to save the default event scores, \nError Code: {error_code_decode(error_code)}, "
                                     f"\nError Message: {error_message}")
                return False

            self.current_default_score = self.collect_default_score()

        if not self.save_ranking_score():
            return False

        messagebox.showinfo("Success", "Saved changes")
        return True

    def undo_changes(self, event=None):
        if len(self.undo_history) == 0:
            return

        self.redo_history.append(self.undo_history[-1])
        change = self.undo_history.pop()

        self.non_user_change = True
        self.project_name_entry.delete(0, tk.END)
        self.project_name_entry.insert(0, change["change_from"])
        self.non_user_change = False

    def redo_changes(self, event=None):
        if len(self.redo_history) == 0:
            return
        
        self.undo_history.append(self.redo_history[-1])
        change = self.redo_history.pop()

        self.non_user_change = True
        self.project_name_entry.delete(0, tk.END)
        self.project_name_entry.insert(0, change["change_to"])
        self.non_user_change = False

    def on_enter(self):
        self.controller.geometry("820x720")

        self.bind_all("<Control-z>", self.undo_changes)
        self.bind_all("<Control-Z>", self.undo_changes)
        self.bind_all("<Control-y>", self.redo_changes)
        self.bind_all("<Control-Y>", self.redo_changes)

        self.undo_history = []
        self.redo_history = []
        self.last_save_undo_history = []
        
        self.ip_label.config(text=f"Current IP Address and Port Number: {self.controller.client_manager.ip_address}: "
                                  f"{self.controller.client_manager.port}")

        error_code, error_message, self.current_project_name = self.controller.client_manager.get_project_name()
        if error_code != ErrorCode.success:
            messagebox.showerror("Error", f"Failed to extract project name, \nError Code: {error_code_decode(error_code)}, "
                                 f"\nError Message: {error_message}")
            self.controller.show_screen(MainMenuScreen)
            return
        
        self.non_user_change = True
        self.project_name_entry.delete(0, tk.END)
        self.project_name_entry.insert(0, self.current_project_name)
        self.non_user_change = False

        error_code, error_message, score_table = self.controller.client_manager.get_event_default_score()
        if error_code != ErrorCode.success or score_table is None:
            messagebox.showerror("Error", f"Failed to extract the default event scores, \nError Code: {error_code_decode(error_code)}, "
                                 f"\nError Message: {error_message}")
            self.controller.show_screen(MainMenuScreen)
            return

        self.load_event_default_score(score_table)

    def back_to_main_menu(self):
        is_project_name_changed = self.undo_history != self.last_save_undo_history
        is_default_score_changed = self.default_score_changes_exist()
        is_ranking_score_changed = self.ranking_score_changes_exist()

        if not is_project_name_changed and not is_default_score_changed and not is_ranking_score_changed:
            self.controller.show_screen(MainMenuScreen)
            return
        
        response = messagebox.askyesnocancel(
            "Unsaved Changes", 
            "Do you want to save changes before exiting?"
        )

        if response is True:
            if not self.save_changes():
                return

            self.controller.show_screen(MainMenuScreen)
        
        elif response is False:
            self.controller.show_screen(MainMenuScreen)

        else:
            pass


class StudentInfoScreen(BaseScreen):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        self.grid_columnconfigure(0, weight=1)

        self.grid_rowconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self.grid_rowconfigure(2, weight=1)
        self.grid_rowconfigure(3, weight=1)
        self.grid_rowconfigure(4, weight=7)
        self.grid_rowconfigure(5, weight=2)
        self.grid_rowconfigure(6, weight=1)

        self.title_label = tk.Label(
            self,
            text="Configure Student Info",
            bg=APP_BG,
            fg=APP_FG,
            font=("Arial", 18, "bold"),
        )
        self.title_label.grid(row=0, column=0, padx=20, pady=(20, 5), sticky="nsew")

        self.subtitle_label = tk.Label(
            self,
            text="Manage and update the student roster grid below.",
            bg=APP_BG,
            fg=APP_MUTED_FG,
            font=("Arial", 10),
        )
        self.subtitle_label.grid(row=1, column=0, padx=20, pady=(0, 15), sticky="nsew")

        self.divider = tk.Frame(self, height=1, bg=APP_BORDER)
        self.divider.grid(row=2, column=0, sticky="ew", padx=40, pady=(0, 15))

        self.filter_frame = tk.Frame(self, bg=APP_BG)
        self.filter_frame.grid(row=3, column=0, padx=40, pady=5, sticky="ew")
        
        self.filter_frame.grid_columnconfigure(0, weight=1)
        self.filter_frame.grid_columnconfigure(1, weight=1)
        self.filter_frame.grid_columnconfigure(2, weight=1)
        self.filter_frame.grid_columnconfigure(3, weight=1)

        style = ttk.Style()
        style.theme_use('clam')
        style.configure("TCombobox",
                        fieldbackground=APP_BG,
                        foreground=APP_FG,
                        background=APP_BG,
                        arrowcolor=APP_FG)
        
        style.map("TCombobox",
          fieldbackground=[("readonly", APP_BG)],
          foreground=[("readonly", APP_FG)],
          selectbackground=[("readonly", APP_BG)], 
          selectforeground=[("readonly", APP_FG)])

        self.master.option_add("*TCombobox*Listbox.background", APP_BG)
        self.master.option_add("*TCombobox*Listbox.foreground", APP_FG)
        self.master.option_add("*TCombobox*Listbox.selectBackground", APP_FG) # Color when hovering over an item
        self.master.option_add("*TCombobox*Listbox.selectForeground", APP_BG)

        self.form_label = tk.Label(self.filter_frame, text="Form:", bg=APP_BG, fg=APP_FG, font=("Arial", 10))
        self.form_label.grid(row=0, column=0, sticky="ew", padx=5)

        self.form_combo = ttk.Combobox(self.filter_frame, state="readonly", style="TCombobox")
        self.form_combo.grid(row=0, column=1, sticky="ew", padx=5)

        self.form_combo.bind("<<ComboboxSelected>>", lambda *args: self.on_form_class_selected())

        self.class_label = tk.Label(self.filter_frame, text="Class:", bg=APP_BG, fg=APP_FG, font=("Arial", 10))
        self.class_label.grid(row=0, column=2, sticky="ew", padx=5)

        self.class_combo = ttk.Combobox(self.filter_frame, state="readonly", style="TCombobox")
        self.class_combo.grid(row=0, column=3, sticky="ew", padx=5)

        self.class_combo.bind("<<ComboboxSelected>>", lambda *args: self.on_form_class_selected())

        self.sheet_frame = SheetFrame(self, bg=APP_BG)
        self.sheet_frame.grid(row=4, column=0, padx=40, pady=10, sticky="nsew")

        self.action_frame = tk.Frame(self, bg=APP_BG)
        self.action_frame.grid(row=5, column=0, padx=40, pady=10, sticky="ew")
        self.action_frame.grid_columnconfigure(0, weight=1)
        self.action_frame.grid_columnconfigure(1, weight=1)
        self.action_frame.grid_columnconfigure(2, weight=1)
        self.action_frame.grid_columnconfigure(3, weight=1)

        self.insert_btn = tk.Button(
            self.action_frame,
            text="Insert New Row",
            bg=APP_BUTTON_BG,
            fg=APP_BUTTON_FG,
            activebackground=APP_BUTTON_BG,
            activeforeground=APP_BUTTON_FG,
            highlightbackground=APP_BORDER,
            highlightcolor=APP_BUTTON_BG,
            font=("Arial", 10, "bold"),
            height=2,
            command=self.insert_row
        )
        self.insert_btn.grid(row=0, column=0, padx=(0, 5), sticky="ew")

        self.delete_btn = tk.Button(
            self.action_frame,
            text="Delete Row",
            bg=APP_BUTTON_BG,
            fg=APP_BUTTON_FG,
            activebackground=APP_BUTTON_BG,
            activeforeground=APP_BUTTON_FG,
            highlightbackground=APP_BORDER,
            highlightcolor=APP_BUTTON_BG,
            font=("Arial", 10, "bold"),
            height=2,
            command=self.delete_row
        )
        self.delete_btn.grid(row=0, column=1, padx=5, sticky="ew")

        self.save_btn = tk.Button(
            self.action_frame,
            text="Save Changes",
            bg=APP_BUTTON_BG,
            fg=APP_BUTTON_FG,
            activebackground=APP_BUTTON_BG,
            activeforeground=APP_BUTTON_FG,
            highlightbackground=APP_BORDER,
            highlightcolor=APP_BUTTON_BG,
            font=("Arial", 10, "bold"),
            height=2,
            command=self.save_grid_data
        )
        self.save_btn.grid(row=0, column=2, padx=5, sticky="ew")

        self.back_btn = tk.Button(
            self.action_frame,
            text="Back to Main Menu",
            bg=APP_BUTTON_BG,
            fg=APP_BUTTON_FG,
            activebackground=APP_BUTTON_BG,
            activeforeground=APP_BUTTON_FG,
            highlightbackground=APP_BORDER,
            highlightcolor=APP_BUTTON_BG,
            font=("Arial", 10, "bold"),
            height=2,
            command=self.back_to_main_menu
        )
        self.back_btn.grid(row=0, column=3, padx=(5, 0), sticky="ew")

        self.footer_label = tk.Label(
            self,
            text=FOOTER_TEXT,
            bg=APP_BG,
            fg=APP_MUTED_FG,
            font=("Arial", 8, "italic"),
        )
        self.footer_label.grid(row=6, column=0, pady=(20, 10), sticky="ew")

        self.form_list: list[int] = []  # Used to save the unique form of students
        self.class_list: list[str] = []  # Used to save the unique class of students
        self.house_list: list[str] = []  # Used to save the unique house of students

    def on_form_class_selected(self):
        """
        Automatically being called when form or class combo has changes
        The full table is always the one loaded in the grid, the form and class selected only hide
        the rows that do not match, no row is removed and no unsaved change is lost
        """
        selected_form = self.form_combo.get()
        selected_class = self.class_combo.get()

        current_data: list[list[str]] = self.sheet_frame.get_current_data()
        is_deleted_data: list[bool] = self.sheet_frame.get_is_deleted_data()

        is_hidden_data: list[bool] = []
        for row_index, row in enumerate(current_data):
            # A row the user deleted is not shown, and is not taken into account by the filter
            if is_deleted_data[row_index]:
                is_hidden_data.append(True)
                continue

            same_form = (selected_form == "") or (str(row[2]) == selected_form)
            same_class = (selected_class == "") or (row[3] == selected_class)
            is_hidden_data.append(not(same_form and same_class))

        self.sheet_frame.set_filter_hidden_rows(is_hidden_data)

    def on_form_text_change(self, row_idx: int | None, col_idx: int | None):
        """
        This function check if the data changed is valid or not, if not, underline and show a warning box
        """
        current_data: list[list[str]] = self.sheet_frame.get_current_data()
        is_hidden_data: list[bool] = self.sheet_frame.get_is_hidden_data()
        is_deleted_data: list[bool] = self.sheet_frame.get_is_deleted_data()
        no_of_insert_data: int = self.sheet_frame.get_no_of_insert_data()

        # Only the rows that are shown are validated: a row hidden by the filter or deleted by the
        # user cannot be edited, and its widgets are not drawn
        for row_index, row in enumerate(current_data):
            if is_hidden_data[row_index] or is_deleted_data[row_index]:
                continue

            # The rows that are not drawn were already skipped, so a row is an inserted one when it
            # is part of the rows that were appended at the end of the grid
            is_insert_data = len(current_data) - row_index <= no_of_insert_data

            for col_idx, cell in enumerate(row):
                is_entry_cell = is_insert_data or col_idx >= 1
                if not is_entry_cell:
                    continue

                self.sheet_frame.disable_underline(row_index, col_idx)
                self.sheet_frame.disable_hover_info(row_index, col_idx)

                if cell == "" and col_idx == 0:
                    self.sheet_frame.enable_underline(row_index, col_idx)
                    self.sheet_frame.enable_hover_info(row_index, col_idx, text="This cannot be empty")

                elif cell == "" and col_idx in [1, 2, 3]:
                    self.sheet_frame.enable_underline(row_index, col_idx, color="#FFFF00")
                    self.sheet_frame.enable_hover_info(row_index, col_idx, text="This cannot be empty")

                elif col_idx == 0:
                    table_student_ids = [each_row[0] for each_index, each_row in enumerate(current_data)
                                         if not is_hidden_data[each_index] and not is_deleted_data[each_index]]
                    if table_student_ids.count(cell) > 1:
                        self.sheet_frame.enable_underline(row_index, col_idx)
                        self.sheet_frame.enable_hover_info(row_index, col_idx, text="There should not be duplicate of student id")
                
                elif col_idx == 2 and not cell.isdigit():
                    self.sheet_frame.enable_underline(row_index, col_idx)
                    self.sheet_frame.enable_hover_info(row_index, col_idx, text="This should be a positive integer")
                
                elif col_idx == 2 and not is_insert_data and int(cell) not in self.form_list:
                    self.sheet_frame.enable_underline(row_index, col_idx, color="#FFFF00")
                    self.sheet_frame.enable_hover_info(row_index, col_idx, text="This form does not exist")
                
                elif col_idx == 3 and not is_insert_data and cell not in self.class_list:
                    self.sheet_frame.enable_underline(row_index, col_idx, color="#FFFF00")
                    self.sheet_frame.enable_hover_info(row_index, col_idx, text="This class does not exist")
                
                elif col_idx == 4 and cell not in ["M", "F", "m", "f"]:
                    self.sheet_frame.enable_underline(row_index, col_idx)
                    self.sheet_frame.enable_hover_info(row_index, col_idx, text="Gender should be in (M, F)")

                elif col_idx == 5 and cell == "":
                    self.sheet_frame.enable_underline(row_index, col_idx)
                    self.sheet_frame.enable_hover_info(row_index, col_idx, text="This cannot be empty")

                elif col_idx == 5 and not is_insert_data and cell not in self.house_list:
                    self.sheet_frame.enable_underline(row_index, col_idx, color="#FFFF00")
                    self.sheet_frame.enable_hover_info(row_index, col_idx, text="This house does not exist")
        
    def insert_row(self):
        self.sheet_frame.insert_row()

    def delete_row(self):
        self.sheet_frame.activate_delete_mode()

    def prepare_tables_for_save(self) -> list[list[str]]:
        """
        Build the table that is sent to the server when saving

        The server reads the student table of the database itself, so only the table of the current
        grid is sent. Every row that is not deleted is part of it, a row that the filter is hiding is
        still part of the table, as it is still in the database, only a row the user deleted leaves it

        Return:
            The current table, with the rows the user deleted left out
        """
        current_data: list[list[str]] = self.sheet_frame.get_current_data()
        is_deleted_data: list[bool] = self.sheet_frame.get_is_deleted_data()

        current_table: list[list[str]] = [list(row) for row_index, row in enumerate(current_data)
                                          if not is_deleted_data[row_index]]

        return current_table

    def save_grid_data(self):
        """
        Save the current grid data to the database
        """
        current_table = self.prepare_tables_for_save()

        error_code, error_message = self.controller.client_manager.change_student_info(current_table)

        if error_code != ErrorCode.success:
            messagebox.showerror("Error", f"Failed to save the changes, \nError Code: {error_code_decode(error_code)}, "
                                f"\nError Message: {error_message}")
            return

        self.sheet_frame.save_changes()

        error_code, error_message, self.form_list, self.class_list, self.house_list = self.controller.client_manager.get_student_unique_form_class()
        if error_code != ErrorCode.success or self.form_list is None or self.class_list is None or self.house_list is None:
            messagebox.showerror("Error", f"Failed to extract student form, class and house, \nError Code: {error_code_decode(error_code)}, "
                                 f"\nError Message: {error_message}")
            self.controller.show_screen(MainMenuScreen)
            return
        
        self.form_combo['values'] = [""] + self.form_list
        self.class_combo['values'] = [""] + self.class_list

        self.on_form_text_change(None, None)

        messagebox.showinfo("Success", "Saved changes")

    def on_enter(self):
        self.controller.geometry("800x600")

        error_code, error_message, full_student_table = self.controller.client_manager.get_student_info()
        if error_code != ErrorCode.success or full_student_table is None:
            messagebox.showerror("Error", f"Failed to extract student information, \nError Code: {error_code_decode(error_code)}, "
                                 f"\nError Message: {error_message}")
            self.controller.show_screen(MainMenuScreen)
            return
        
        error_code, error_message, self.form_list, self.class_list, self.house_list = self.controller.client_manager.get_student_unique_form_class()
        if error_code != ErrorCode.success or self.form_list is None or self.class_list is None or self.house_list is None:
            messagebox.showerror("Error", f"Failed to extract student form, class and house, \nError Code: {error_code_decode(error_code)}, "
                                 f"\nError Message: {error_message}")
            self.controller.show_screen(MainMenuScreen)
            return
        
        self.form_combo['values'] = [""] + self.form_list
        self.class_combo['values'] = [""] + self.class_list
        self.form_combo.set("")
        self.class_combo.set("")

        self.sheet_frame.init_grid(["Student ID", "Name", "Form", "Class", "Gender", "House"], full_student_table, [0, 1, 1, 1, 1, 1], self.on_form_text_change)

    def back_to_main_menu(self):
        if not self.sheet_frame.changes_is_made_after_last_save():
            self.controller.show_screen(MainMenuScreen)
            return
        
        response = messagebox.askyesnocancel(
            "Unsaved Changes",
            "Do you want to save changes before exiting?"
        )

        if response is True:
            current_table = self.prepare_tables_for_save()

            error_code, error_message = self.controller.client_manager.change_student_info(current_table)

            if error_code != ErrorCode.success:
                messagebox.showerror("Error", f"Failed to save the changes, \nError Code: {error_code_decode(error_code)}, "
                                    f"\nError Message: {error_message}")
                return

            messagebox.showinfo("Success", "Saved changes")
            self.controller.show_screen(MainMenuScreen)

        elif response is False:
            self.controller.show_screen(MainMenuScreen)
        
        else:
            pass

if __name__ == "__main__":
    app = MainApplication()
    app.mainloop()
