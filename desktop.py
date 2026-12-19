import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from organizer import VERSION, execute, make_plan


POLICY_LABELS = {
    "Cancel if conflicts exist": "cancel",
    "Skip conflicting files": "skip",
    "Use suggested names": "rename",
}


class FolderFlowWindow:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.plan = None
        self.folder = tk.StringVar(root)
        self.policy = tk.StringVar(root, next(iter(POLICY_LABELS)))
        self.status = tk.StringVar(root, "Select a folder to preview its files.")
        root.title("FolderFlow")
        root.geometry("820x520")
        root.minsize(640, 400)
        icon = Path(__file__).with_name("assets") / "FolderFlow.ico"
        if icon.is_file():
            root.iconbitmap(default=str(icon))

        style = ttk.Style(root)
        style.configure("FolderFlow.Treeview", rowheight=29)
        body = ttk.Frame(root, padding=20)
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=1)
        body.rowconfigure(3, weight=1)

        title = ttk.Frame(body)
        title.grid(row=0, sticky="ew", pady=(0, 18))
        ttk.Label(title, text="FolderFlow", font=("Segoe UI", 21, "bold")).pack(side="left")
        ttk.Label(title, text=f"v{VERSION}").pack(side="right")

        ttk.Label(body, text="Folder").grid(row=1, sticky="w")
        path_row = ttk.Frame(body)
        path_row.grid(row=2, sticky="ew", pady=(5, 14))
        self.folder_field = ttk.Entry(path_row, textvariable=self.folder)
        self.folder_field.pack(side="left", fill="x", expand=True)
        self.folder_field.bind("<Return>", lambda _event: self.preview())
        ttk.Button(path_row, text="Browse…", command=self.browse).pack(side="left", padx=8)
        ttk.Button(path_row, text="Preview", command=self.preview).pack(side="left")
        self.folder.trace_add("write", self.invalidate_preview)

        table_frame = ttk.Frame(body)
        table_frame.grid(row=3, sticky="nsew")
        table_frame.columnconfigure(0, weight=1)
        table_frame.rowconfigure(0, weight=1)
        self.table = ttk.Treeview(
            table_frame, columns=("source", "destination", "status"),
            show="headings", style="FolderFlow.Treeview",
        )
        self.table.grid(sticky="nsew")
        scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.table.yview)
        scroll.grid(row=0, column=1, sticky="ns")
        self.table.configure(yscrollcommand=scroll.set)
        for column, label, width in (
            ("source", "File", 185), ("destination", "Preview destination", 240),
            ("status", "Status", 155),
        ):
            self.table.heading(column, text=label, anchor="w")
            self.table.column(column, width=width, minwidth=95)
        self.table.tag_configure("conflict", foreground="#825100")
        self.table.tag_configure("blocked", foreground="#9C2525")

        actions = ttk.Frame(body)
        actions.grid(row=4, sticky="ew", pady=(14, 9))
        ttk.Label(actions, text="Conflicts").pack(side="left")
        ttk.Combobox(actions, values=tuple(POLICY_LABELS), textvariable=self.policy,
                     state="readonly", width=28).pack(side="left", padx=8)
        self.organize_button = ttk.Button(actions, text="Organize files", command=self.organize)
        self.organize_button.pack(side="right")
        self.organize_button.state(["disabled"])
        ttk.Label(body, textvariable=self.status, wraplength=600).grid(row=5, sticky="w")
        self.folder_field.focus_set()

    def invalidate_preview(self, *_args):
        self.plan = None
        self.table.delete(*self.table.get_children())
        self.organize_button.state(["disabled"])
        self.status.set("Preview this folder before organizing.")

    def browse(self):
        selected = filedialog.askdirectory(parent=self.root, mustexist=True)
        if selected:
            self.folder.set(selected)
            self.preview()

    def preview(self):
        self.invalidate_preview()
        if not self.folder.get().strip():
            self.status.set("Select or enter a folder first.")
            return
        try:
            self.plan = make_plan(Path(self.folder.get()))
        except OSError as error:
            self.status.set("Unable to preview this folder.")
            messagebox.showerror("FolderFlow", str(error), parent=self.root)
            return
        conflicts = 0
        for entry in self.plan.entries:
            destination = entry.suggested or entry.destination
            status = "Ready"
            tag = ""
            if entry.blocked:
                status, tag = f"Blocked · {entry.blocked}", "blocked"
            elif entry.suggested:
                status, tag = "Conflict · suggested name", "conflict"
                conflicts += 1
            relative = destination.relative_to(self.plan.folder).as_posix()
            self.table.insert("", "end", values=(entry.source.name, relative, status), tags=(tag,))
        self.status.set(f"{len(self.plan.entries)} files in preview · {conflicts} conflicts")
        if any(not entry.blocked for entry in self.plan.entries):
            self.organize_button.state(["!disabled"])

    def organize(self):
        if self.plan is None or self.organize_button.instate(["disabled"]):
            return
        label = self.policy.get()
        policy = POLICY_LABELS[label]
        if policy == "cancel" and any(entry.suggested for entry in self.plan.entries):
            self.status.set("Cancelled. Choose a conflict option to proceed.")
            return
        if not messagebox.askyesno(
            "Organize files",
            f"Move the previewed files in this folder?\n\n{self.plan.folder}\n\n"
            f"Conflict policy: {label}",
            default="no", parent=self.root,
        ):
            self.status.set("Cancelled. No files moved.")
            return

        result = execute(self.plan, policy, confirmed=True)
        self.invalidate_preview()
        summary = f"Moved: {result.moved} · Skipped: {result.skipped} · Errors: {len(result.errors)}"
        self.status.set(summary)
        if result.errors:
            details = "\n".join(result.errors[:10])
            if len(result.errors) > 10:
                details += f"\n… and {len(result.errors) - 10} more."
            messagebox.showwarning("Organization completed with errors", details, parent=self.root)


def main() -> int:
    root = tk.Tk()
    FolderFlowWindow(root)
    root.mainloop()
    return 0
