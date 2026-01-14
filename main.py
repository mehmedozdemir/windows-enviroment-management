import customtkinter as ctk
import winreg
import ctypes
import sys
import os

ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")

def is_admin():
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False

class EnvManagerApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Windows Environment Manager")
        self.geometry("1000x650")

        # Data storage
        self.user_vars = {}
        self.system_vars = {}
        self.current_scope = "User" # or "System"
        self.selected_var_key = None
        self.search_query = ""

        # Layout
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1) # Content area expands

        # --- Header (Search + Scope Selection) ---
        self.header_frame = ctk.CTkFrame(self)
        self.header_frame.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 5))
        self.header_frame.grid_columnconfigure(1, weight=1)

        self.scope_seg = ctk.CTkSegmentedButton(self.header_frame, values=["User", "System"], command=self.change_scope)
        self.scope_seg.set("User")
        self.scope_seg.grid(row=0, column=0, padx=10, pady=10)

        self.search_entry = ctk.CTkEntry(self.header_frame, placeholder_text="Search variables...")
        self.search_entry.grid(row=0, column=1, sticky="ew", padx=10, pady=10)
        self.search_entry.bind("<KeyRelease>", self.on_search)

        # --- Content Area (List of Variables) ---
        self.scroll_frame = ctk.CTkScrollableFrame(self)
        self.scroll_frame.grid(row=1, column=0, sticky="nsew", padx=10, pady=5)
        self.scroll_frame.grid_columnconfigure(0, weight=0) # Name
        self.scroll_frame.grid_columnconfigure(1, weight=1) # Value

        # --- Footer (Action Buttons) ---
        self.footer_frame = ctk.CTkFrame(self)
        self.footer_frame.grid(row=2, column=0, sticky="ew", padx=10, pady=(5, 10))

        # Left aligned buttons
        self.btn_add = ctk.CTkButton(self.footer_frame, text="Add New", width=100, command=self.add_variable_dialog)
        self.btn_add.pack(side="left", padx=(10, 5), pady=10)

        self.btn_duplicate = ctk.CTkButton(self.footer_frame, text="Duplicate", width=100, state="disabled", command=self.duplicate_variable)
        self.btn_duplicate.pack(side="left", padx=5, pady=10)

        self.btn_edit = ctk.CTkButton(self.footer_frame, text="Edit", width=100, state="disabled", command=self.edit_variable_dialog)
        self.btn_edit.pack(side="left", padx=5, pady=10)

        self.btn_copy = ctk.CTkButton(self.footer_frame, text="Copy Value", width=100, state="disabled", command=self.copy_variable)
        self.btn_copy.pack(side="left", padx=5, pady=10)

        # Right aligned buttons
        self.btn_delete = ctk.CTkButton(self.footer_frame, text="Delete", width=100, fg_color="transparent", border_width=2, text_color=("gray10", "#DCE4EE"), state="disabled", command=self.delete_variable)
        self.btn_delete.pack(side="right", padx=10, pady=10)

        # Status Bar (Below footer)
        self.status_label = ctk.CTkLabel(self, text="", anchor="w")
        self.status_label.grid(row=3, column=0, sticky="ew", padx=20, pady=(0, 10))

        # Load Data
        self.refresh_data()
        
        # Check Admin for System scope warning
        if not is_admin():
            self.status_label.configure(text="Note: Run as Admin to modify System variables", text_color="orange")

    def change_scope(self, value):
        self.current_scope = value
        self.selected_var_key = None
        self.update_buttons()
        self.render_list()

    def on_search(self, event):
        self.search_query = self.search_entry.get().lower()
        self.render_list()

    def get_reg_handle(self, scope, access=winreg.KEY_READ):
        if scope == "User":
            return winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Environment", 0, access)
        else:
            return winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment", 0, access)

    def refresh_data(self):
        self.user_vars = self.load_vars("User")
        self.system_vars = self.load_vars("System")
        self.render_list()

    def load_vars(self, scope):
        variables = {}
        try:
            with self.get_reg_handle(scope) as key:
                i = 0
                while True:
                    try:
                        name, value, _ = winreg.EnumValue(key, i)
                        variables[name] = value
                        i += 1
                    except OSError:
                        break
        except PermissionError:
            if scope == "System":
                pass 
        return variables

    def render_list(self):
        # Clear existing
        for widget in self.scroll_frame.winfo_children():
            widget.destroy()

        data = self.user_vars if self.current_scope == "User" else self.system_vars
        
        # Header Row
        ctk.CTkLabel(self.scroll_frame, text="Name", font=("Arial", 12, "bold")).grid(row=0, column=0, sticky="w", padx=5, pady=5)
        ctk.CTkLabel(self.scroll_frame, text="Value", font=("Arial", 12, "bold")).grid(row=0, column=1, sticky="w", padx=5, pady=5)

        row_idx = 1
        sorted_keys = sorted(data.keys(), key=str.lower)
        
        for name in sorted_keys:
            value = data[name]
            if self.search_query and (self.search_query not in name.lower() and self.search_query not in value.lower()):
                continue

            # Highlight selected
            fg_color = None
            if name == self.selected_var_key:
                fg_color = ("#3B8ED0", "#1F6AA5") # CustomTkinter theme primary color

            # Variable Name Button (acts as selection)
            btn = ctk.CTkButton(self.scroll_frame, text=name, fg_color=fg_color if fg_color else "transparent", 
                                border_width=0 if fg_color else 1, anchor="w",
                                command=lambda n=name: self.select_variable(n))
            
            # If selected, make text white to ensure contrast on blue background
            if name == self.selected_var_key:
                btn.configure(text_color="white")
            else:
                btn.configure(text_color=("black", "white"))

            btn.grid(row=row_idx, column=0, sticky="ew", padx=2, pady=2)
            
            # Value Label
            display_val = value if len(value) < 80 else value[:80] + "..."
            lbl = ctk.CTkLabel(self.scroll_frame, text=display_val, anchor="w")
            lbl.grid(row=row_idx, column=1, sticky="ew", padx=5, pady=2)
            
            row_idx += 1

    def select_variable(self, name):
        self.selected_var_key = name
        self.update_buttons()
        self.render_list() # Re-render to show selection highlight

    def get_selected_value(self):
        if not self.selected_var_key: return None
        data = self.user_vars if self.current_scope == "User" else self.system_vars
        return data.get(self.selected_var_key)

    def update_buttons(self):
        state = "normal" if self.selected_var_key else "disabled"
        self.btn_edit.configure(state=state)
        self.btn_delete.configure(state=state)
        self.btn_copy.configure(state=state)
        self.btn_duplicate.configure(state=state)

    def add_variable_dialog(self):
        dialog = VariableDialog(self, "Add Variable")
        self.wait_window(dialog)
        if dialog.result:
            name, value = dialog.result
            self.write_variable(name, value)

    def duplicate_variable(self):
        if not self.selected_var_key: return
        val = self.get_selected_value()
        
        # Open dialog with suggested name
        dialog = VariableDialog(self, "Duplicate Variable", name=self.selected_var_key + "_COPY", value=val, edit_mode=False)
        self.wait_window(dialog)
        if dialog.result:
            name, value = dialog.result
            self.write_variable(name, value)

    def copy_variable(self):
        if not self.selected_var_key: return
        val = self.get_selected_value()
        if val is not None:
            self.clipboard_clear()
            self.clipboard_append(val)
            self.update() # Keep clipboard content available
            self.status_label.configure(text=f"Copied value of '{self.selected_var_key}' to clipboard.", text_color="green")

    def edit_variable_dialog(self):
        if not self.selected_var_key: return
        val = self.get_selected_value()
        
        dialog = VariableDialog(self, "Edit Variable", name=self.selected_var_key, value=val, edit_mode=True)
        self.wait_window(dialog)
        if dialog.result:
            name, value = dialog.result
            self.write_variable(name, value)

    def write_variable(self, name, value):
        try:
            access = winreg.KEY_WRITE | winreg.KEY_READ
            with self.get_reg_handle(self.current_scope, access) as key:
                reg_type = winreg.REG_EXPAND_SZ if "%" in value else winreg.REG_SZ
                winreg.SetValueEx(key, name, 0, reg_type, value)
            
            self.broadcast_change()
            self.refresh_data()
            self.select_variable(name) # Select the new/edited variable
            self.status_label.configure(text=f"Saved '{name}' successfully.", text_color="green")
        except PermissionError:
            self.status_label.configure(text="Error: Access Denied. Run as Admin.", text_color="red")
        except Exception as e:
            self.status_label.configure(text=f"Error: {str(e)}", text_color="red")

    def delete_variable(self):
        if not self.selected_var_key: return
        
        confirm = ctk.CTkToplevel(self)
        confirm.title("Confirm Delete")
        confirm.geometry("300x150")
        
        # Center popup
        x = self.winfo_x() + (self.winfo_width() // 2) - 150
        y = self.winfo_y() + (self.winfo_height() // 2) - 75
        confirm.geometry(f"+{x}+{y}")
        
        ctk.CTkLabel(confirm, text=f"Delete '{self.selected_var_key}'?").pack(pady=20)
        
        def do_delete():
            try:
                access = winreg.KEY_WRITE | winreg.KEY_READ
                with self.get_reg_handle(self.current_scope, access) as key:
                    winreg.DeleteValue(key, self.selected_var_key)
                
                self.broadcast_change()
                self.selected_var_key = None
                self.update_buttons()
                self.refresh_data()
                self.status_label.configure(text="Deleted successfully.", text_color="green")
            except PermissionError:
                self.status_label.configure(text="Error: Access Denied. Run as Admin.", text_color="red")
            except Exception as e:
                self.status_label.configure(text=f"Error: {str(e)}", text_color="red")
            confirm.destroy()

        ctk.CTkButton(confirm, text="Yes, Delete", fg_color="red", command=do_delete).pack(pady=5)
        ctk.CTkButton(confirm, text="Cancel", command=confirm.destroy).pack(pady=5)
        
        # Modal behavior
        confirm.transient(self)
        confirm.grab_set()
        self.wait_window(confirm)


    def broadcast_change(self):
        try:
            ctypes.windll.user32.SendMessageTimeoutW(
                0xFFFF, 0x001A, 0, "Environment", 0x0002, 5000, ctypes.byref(ctypes.c_ulong())
            )
        except:
            pass

class VariableDialog(ctk.CTkToplevel):
    def __init__(self, parent, title, name="", value="", edit_mode=False):
        super().__init__(parent)
        self.title(title)
        self.geometry("450x300")
        self.result = None
        
        # Center dialog
        x = parent.winfo_x() + (parent.winfo_width() // 2) - 225
        y = parent.winfo_y() + (parent.winfo_height() // 2) - 150
        self.geometry(f"+{x}+{y}")

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)
        
        ctk.CTkLabel(self, text="Name:").grid(row=0, column=0, padx=10, pady=(15, 5), sticky="w")
        self.name_entry = ctk.CTkEntry(self)
        self.name_entry.insert(0, name)
        self.name_entry.grid(row=0, column=1, padx=10, pady=(15, 5), sticky="ew")
        
        if edit_mode:
            self.name_entry.configure(state="disabled")

        ctk.CTkLabel(self, text="Value:").grid(row=1, column=0, padx=10, pady=5, sticky="nw")
        self.value_textbox = ctk.CTkTextbox(self)
        self.value_textbox.insert("0.0", value)
        self.value_textbox.grid(row=1, column=1, padx=10, pady=5, sticky="nsew")
        
        self.save_btn = ctk.CTkButton(self, text="Save", command=self.on_save)
        self.save_btn.grid(row=2, column=1, padx=10, pady=15, sticky="e")
        
        self.transient(parent)
        self.grab_set()
        self.name_entry.focus()

    def on_save(self):
        name = self.name_entry.get().strip()
        value = self.value_textbox.get("0.0", "end-1c").strip()
        
        if name:
            self.result = (name, value)
            self.destroy()

if __name__ == "__main__":
    app = EnvManagerApp()
    app.mainloop()