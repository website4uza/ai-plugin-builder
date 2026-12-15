"""AI Plugin & App Builder (Unlimited Local + Free Cloud) - v1.2.0.

Antigravity-inspired 3-pane agentic IDE built purely with Python standard
libraries:
- Far-left Activity Rail + collapsible Sidebar (Explorer, Engine, Rulebook, GitHub)
- Center Tabbed Code Studio with syntax highlighting, line numbers, and Console
- Right Multi-Turn Agent Chat pane with clickable file chips & context-smart
  iterative generation tuned for local 4096-context hardware and free cloud APIs.
"""

from __future__ import annotations

import ctypes
from datetime import datetime
import json
import os
import re
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk
import urllib.error
import urllib.parse
import urllib.request
import zipfile


APP_VERSION = "1.2.0"
ENGINE_LOCAL = "Local Offline - KoboldCpp (No Caps)"
ENGINE_CLOUD = "Google AI Studio (Free Cloud API)"

DEFAULT_LOCAL_URL = "http://localhost:5001/v1"
DEFAULT_CLOUD_URL = (
    "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
)
DEFAULT_LOCAL_MODEL = "Qwen2.5-Coder-3B-Instruct"
DEFAULT_CLOUD_MODEL = "gemini-2.5-flash"
DEFAULT_SLUG = "my-custom-plugin"
GITHUB_ACCOUNT_URL = "https://github.com/website4uza"
DEFAULT_REPO_NAME = "ai-plugin-builder"

DEFAULT_RULEBOOK = """# Software & WordPress Plugin Security Rulebook
1. Direct Access Protection:
   - Every PHP file must begin with: if ( ! defined( 'ABSPATH' ) ) { exit; }
2. Capability & Authorization Checks:
   - Always verify current_user_can() before performing privileged actions, saving settings, or exposing admin endpoints.
3. CSRF & Nonce Verification:
   - Include wp_nonce_field() / wp_create_nonce() on all forms and AJAX/REST actions, and verify with check_admin_referer() or wp_verify_nonce().
4. Input Sanitization & Validation:
   - Sanitize every $_GET, $_POST, $_REQUEST, and JSON input using sanitize_text_field(), absint(), sanitize_email(), esc_url_raw(), etc.
   - Use $wpdb->prepare() for all custom SQL queries.
5. Output Escaping:
   - Escape all dynamic output at render time using esc_html(), esc_attr(), esc_url(), and wp_kses_post().
6. Clean Architecture:
   - Prefix all functions, classes, constants, options, and hooks with the project slug.
   - Keep code modular, well-documented, PHP 8+ compatible, and free of syntax errors.
"""

# Antigravity-inspired Dark IDE Palette
THEME = {
    "bg_root": "#0a0d14",
    "bg_rail": "#0e121b",
    "bg_surface": "#121722",
    "bg_card": "#171e2c",
    "bg_elevated": "#1d2638",
    "bg_input": "#0d111a",
    "bg_editor": "#0b0f17",
    "bg_gutter": "#0f141f",
    "bg_user_msg": "#1c2538",
    "bg_ai_msg": "#141a27",
    "border": "#242e42",
    "border_subtle": "#1c2436",
    "border_focus": "#3b82f6",
    "text_primary": "#e6edf3",
    "text_secondary": "#94a3b8",
    "text_muted": "#64748b",
    "accent": "#3b82f6",
    "accent_hover": "#2563eb",
    "accent_soft": "#172554",
    "accent_text": "#93c5fd",
    "emerald": "#10b981",
    "emerald_hover": "#059669",
    "success_fg": "#4ade80",
    "success_bg": "#0f291a",
    "warn_fg": "#fbbf24",
    "warn_bg": "#2b200c",
    "error_fg": "#f87171",
    "error_bg": "#2e1418",
    "idle_fg": "#94a3b8",
    "idle_bg": "#1b2333",
    "select_bg": "#264f78",
    # Syntax colors
    "syn_kw": "#c084fc",
    "syn_str": "#86efac",
    "syn_num": "#fbbf24",
    "syn_cmt": "#64748b",
    "syn_tag": "#60a5fa",
    "syn_var": "#f472b6",
}


def enable_windows_dpi_awareness() -> None:
    """Enable sharp Per-Monitor DPI rendering and taskbar AppID on Windows."""
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            "Website4u.AIPluginBuilder.1"
        )
    except Exception:
        pass
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def resolve_icon_path(workspace_dir: str) -> str | None:
    """Locate app_icon.ico in PyInstaller bundle, script dir, or workspace."""
    candidates: list[str] = []
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        candidates.append(os.path.join(meipass, "app_icon.ico"))
    if getattr(sys, "frozen", False):
        candidates.append(
            os.path.join(os.path.dirname(os.path.abspath(sys.executable)), "app_icon.ico")
        )
    candidates.append(
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "app_icon.ico")
    )
    candidates.append(os.path.join(workspace_dir, "app_icon.ico"))
    for path in candidates:
        if os.path.isfile(path):
            return path
    return None


def resolve_workspace_dir() -> str:
    """Resolve the workspace root directory even when launched from dist/."""
    cwd = os.path.abspath(os.getcwd())
    if getattr(sys, "frozen", False):
        exe_dir = os.path.dirname(os.path.abspath(sys.executable))
        parent = os.path.dirname(exe_dir)
        grandparent = os.path.dirname(parent)
        if os.path.basename(parent).lower() == "dist" and (
            os.path.isfile(os.path.join(grandparent, "ai_plugin_builder.py"))
            or os.path.isfile(os.path.join(grandparent, "START_AI_BUILDER.bat"))
            or os.path.isdir(os.path.join(grandparent, ".git"))
        ):
            return grandparent
    if (
        os.path.basename(cwd).lower() == "aipluginbuilder"
        and os.path.basename(os.path.dirname(cwd)).lower() == "dist"
    ):
        return os.path.dirname(os.path.dirname(cwd))
    return cwd


def sanitize_slug(raw_slug: str) -> str:
    """Normalize a project or plugin slug into a safe directory name."""
    cleaned = re.sub(r"[^a-zA-Z0-9._-]+", "-", (raw_slug or "").strip())
    cleaned = cleaned.strip("-._")
    return cleaned or DEFAULT_SLUG


def sanitize_relative_path(raw_path: str) -> str:
    """Sanitize a relative file path to prevent directory traversal."""
    normalized = (raw_path or "").replace("\\", "/").strip()
    normalized = re.sub(r"^[a-zA-Z]:", "", normalized)
    parts = [
        part
        for part in normalized.split("/")
        if part and part not in (".", "..")
    ]
    return "/".join(parts)


def build_chat_completions_url(base_or_full_url: str) -> str:
    """Normalize a base URL or full endpoint URL to .../chat/completions."""
    url = (base_or_full_url or "").strip().rstrip("/")
    if not url:
        return ""
    if url.endswith("/chat/completions"):
        return url
    if url.endswith("/v1") or url.endswith("/openai"):
        return f"{url}/chat/completions"
    return f"{url}/v1/chat/completions"


def build_models_url(base_or_full_url: str) -> str:
    """Normalize an OpenAI-compatible URL to its .../models endpoint."""
    url = (base_or_full_url or "").strip().rstrip("/")
    if not url:
        return ""
    if url.endswith("/chat/completions"):
        return url[: -len("/chat/completions")] + "/models"
    if url.endswith("/models"):
        return url
    if url.endswith("/v1") or url.endswith("/openai"):
        return f"{url}/models"
    return f"{url}/v1/models"


def extract_ai_files(raw_text: str) -> tuple[list[dict[str, str]], bool]:
    """Parse strict JSON file list from AI output, with markdown-fence fallback.

    Returns (files_list, used_raw_fallback).
    """
    text = (raw_text or "").strip()
    if not text:
        return [{"path": "raw-output.txt", "content": ""}], True

    candidates: list[str] = [text]

    fenced = re.findall(
        r"```(?:json|JSON)?\s*\n?(.*?)```", text, flags=re.DOTALL
    )
    for block in fenced:
        stripped = block.strip()
        if stripped:
            candidates.append(stripped)

    first_brace = text.find("{")
    last_brace = text.rfind("}")
    if first_brace != -1 and last_brace > first_brace:
        candidates.append(text[first_brace : last_brace + 1])

    for candidate in candidates:
        try:
            parsed = json.loads(candidate)
        except json.JSONDecodeError:
            continue

        raw_files = None
        if isinstance(parsed, dict) and isinstance(parsed.get("files"), list):
            raw_files = parsed["files"]
        elif isinstance(parsed, list):
            raw_files = parsed

        if raw_files is not None:
            cleaned_files: list[dict[str, str]] = []
            seen_paths: set[str] = set()
            for idx, entry in enumerate(raw_files, start=1):
                if not isinstance(entry, dict):
                    continue
                rel_path = sanitize_relative_path(str(entry.get("path", "")))
                if not rel_path:
                    rel_path = f"file-{idx}.txt"
                unique_path = rel_path
                suffix = 2
                while unique_path in seen_paths:
                    stem, ext = os.path.splitext(rel_path)
                    unique_path = f"{stem}-{suffix}{ext}"
                    suffix += 1
                seen_paths.add(unique_path)
                content = entry.get("content", "")
                if not isinstance(content, str):
                    content = json.dumps(content, indent=2)
                cleaned_files.append({"path": unique_path, "content": content})

            if cleaned_files:
                return cleaned_files, False

    cleaned_raw = re.sub(
        r"^```[a-zA-Z0-9_-]*\s*\n?|\n?```$", "", text, flags=re.DOTALL
    ).strip()
    return [{"path": "raw-output.txt", "content": cleaned_raw or text}], True


class ModernButton(tk.Button):
    """Flat modern button with hover highlight and disabled state."""

    def __init__(
        self,
        parent: tk.Widget,
        text: str,
        command,
        bg: str = THEME["bg_elevated"],
        fg: str = THEME["text_primary"],
        hover_bg: str = "#263248",
        font: tuple = ("Segoe UI", 9, "bold"),
        padx: int = 10,
        pady: int = 5,
        border_color: str | None = THEME["border"],
        **kwargs,
    ) -> None:
        self._normal_bg = bg
        self._hover_bg = hover_bg
        super().__init__(
            parent,
            text=text,
            command=command,
            bg=bg,
            fg=fg,
            activebackground=hover_bg,
            activeforeground=fg,
            disabledforeground=THEME["text_muted"],
            font=font,
            relief=tk.FLAT,
            bd=0,
            padx=padx,
            pady=pady,
            cursor="hand2",
            highlightthickness=1 if border_color else 0,
            highlightbackground=border_color or bg,
            highlightcolor=THEME["border_focus"],
            **kwargs,
        )
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)

    def _on_enter(self, _event=None) -> None:
        if str(self["state"]) != tk.DISABLED:
            self.configure(bg=self._hover_bg)

    def _on_leave(self, _event=None) -> None:
        self.configure(bg=self._normal_bg)


class AIPluginBuilderApp:
    """Antigravity-style 3-pane agentic IDE desktop application."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("AI Plugin & App Builder (Unlimited Local + Free Cloud)")
        self.root.geometry("1420x880")
        self.root.minsize(1100, 700)
        self.root.configure(bg=THEME["bg_root"])

        self.workspace_dir = resolve_workspace_dir()
        icon_path = resolve_icon_path(self.workspace_dir)
        if icon_path:
            try:
                self.root.iconbitmap(default=icon_path)
            except Exception:
                pass

        # Application State
        self.engine_var = tk.StringVar(value=ENGINE_LOCAL)
        self.server_url_var = tk.StringVar(value=DEFAULT_LOCAL_URL)
        self.api_key_var = tk.StringVar(value="")
        self.show_key_var = tk.BooleanVar(value=False)
        self.model_var = tk.StringVar(value=DEFAULT_LOCAL_MODEL)
        self.slug_var = tk.StringVar(value=DEFAULT_SLUG)
        self.iterative_var = tk.BooleanVar(value=True)

        self.conn_status_var = tk.StringVar(value="Not tested")
        self.status_bar_var = tk.StringVar(value="Ready")
        self.cursor_info_var = tk.StringVar(value="Ln 1, Col 1  |  UTF-8")
        self.breadcrumb_var = tk.StringVar(value=f"{DEFAULT_SLUG}  ›  welcome")
        self.file_count_var = tk.StringVar(value="0 files")
        self.active_file_var = tk.StringVar(value="")

        # File & Tab State
        self.generated_files: dict[str, str] = {}
        self.open_tabs: list[str] = []
        self.current_file_path: str | None = None
        self.chat_history: list[dict[str, str]] = []
        self.is_busy = False
        self.active_sidebar: str = "explorer"
        self.sidebar_visible: bool = True
        self.console_visible: bool = False
        self._highlight_after_id: str | None = None

        self._configure_styles()
        self._build_ui()
        self._on_engine_change()
        self._switch_sidebar("explorer", force_open=True)
        self._append_welcome_card()
        self._update_line_numbers()
        self._log_console(f"IDE ready (v{APP_VERSION}) | Workspace: {self.workspace_dir}")

    def _configure_styles(self) -> None:
        style = ttk.Style()
        style.theme_use("clam")

        style.configure(
            "Dark.TCombobox",
            fieldbackground=THEME["bg_input"],
            background=THEME["bg_elevated"],
            foreground=THEME["text_primary"],
            arrowcolor=THEME["text_secondary"],
            bordercolor=THEME["border"],
            lightcolor=THEME["border"],
            darkcolor=THEME["border"],
            padding=(8, 4),
        )
        style.map(
            "Dark.TCombobox",
            fieldbackground=[("readonly", THEME["bg_input"])],
            selectbackground=[("readonly", THEME["bg_input"])],
            selectforeground=[("readonly", THEME["text_primary"])],
            background=[("active", THEME["border"])],
        )

        style.configure(
            "Dark.Vertical.TScrollbar",
            background=THEME["bg_elevated"],
            troughcolor=THEME["bg_input"],
            bordercolor=THEME["bg_input"],
            arrowcolor=THEME["text_muted"],
            relief="flat",
            width=10,
        )
        style.map(
            "Dark.Vertical.TScrollbar",
            background=[("active", THEME["border"]), ("pressed", THEME["accent"])],
        )
        style.configure(
            "Dark.Horizontal.TScrollbar",
            background=THEME["bg_elevated"],
            troughcolor=THEME["bg_input"],
            bordercolor=THEME["bg_input"],
            arrowcolor=THEME["text_muted"],
            relief="flat",
            height=10,
        )
        style.map(
            "Dark.Horizontal.TScrollbar",
            background=[("active", THEME["border"]), ("pressed", THEME["accent"])],
        )

        style.configure(
            "Dark.Treeview",
            background=THEME["bg_surface"],
            foreground=THEME["text_primary"],
            fieldbackground=THEME["bg_surface"],
            borderwidth=0,
            rowheight=24,
            font=("Segoe UI", 9),
        )
        style.map(
            "Dark.Treeview",
            background=[("selected", THEME["accent_soft"])],
            foreground=[("selected", THEME["accent_text"])],
        )

        style.configure(
            "Accent.Horizontal.TProgressbar",
            troughcolor=THEME["bg_input"],
            background=THEME["accent"],
            bordercolor=THEME["bg_input"],
            lightcolor=THEME["accent"],
            darkcolor=THEME["accent"],
            thickness=3,
        )

        self.root.option_add("*TCombobox*Listbox.background", THEME["bg_elevated"])
        self.root.option_add("*TCombobox*Listbox.foreground", THEME["text_primary"])
        self.root.option_add("*TCombobox*Listbox.selectBackground", THEME["accent"])
        self.root.option_add("*TCombobox*Listbox.selectForeground", "#ffffff")
        self.root.option_add("*TCombobox*Listbox.font", ("Segoe UI", 9))

    def _make_entry(
        self, parent: tk.Widget, textvariable: tk.StringVar, show: str = ""
    ) -> tk.Entry:
        return tk.Entry(
            parent,
            textvariable=textvariable,
            show=show,
            bg=THEME["bg_input"],
            fg=THEME["text_primary"],
            insertbackground=THEME["text_primary"],
            selectbackground=THEME["select_bg"],
            selectforeground="#ffffff",
            relief=tk.FLAT,
            font=("Segoe UI", 9),
            highlightthickness=1,
            highlightbackground=THEME["border"],
            highlightcolor=THEME["border_focus"],
            bd=4,
        )

    def _build_ui(self) -> None:
        # 1. Top Command Header Bar
        header = tk.Frame(self.root, bg=THEME["bg_surface"], padx=12, pady=7)
        header.pack(fill=tk.X, side=tk.TOP)

        left_hdr = tk.Frame(header, bg=THEME["bg_surface"])
        left_hdr.pack(side=tk.LEFT)

        tk.Label(
            left_hdr,
            text="⚡ Antigravity Studio",
            bg=THEME["bg_surface"],
            fg=THEME["text_primary"],
            font=("Segoe UI", 11, "bold"),
        ).pack(side=tk.LEFT)

        tk.Label(
            left_hdr,
            text=f" AI Builder v{APP_VERSION} ",
            bg=THEME["accent_soft"],
            fg=THEME["accent_text"],
            font=("Segoe UI", 8, "bold"),
            padx=6,
            pady=2,
        ).pack(side=tk.LEFT, padx=(8, 8))

        self.slug_pill = tk.Label(
            left_hdr,
            textvariable=self.slug_var,
            bg=THEME["bg_elevated"],
            fg=THEME["text_secondary"],
            font=("Consolas", 8),
            padx=8,
            pady=2,
        )
        self.slug_pill.pack(side=tk.LEFT)

        right_hdr = tk.Frame(header, bg=THEME["bg_surface"])
        right_hdr.pack(side=tk.RIGHT)

        self.conn_status_label = tk.Label(
            right_hdr,
            textvariable=self.conn_status_var,
            bg=THEME["idle_bg"],
            fg=THEME["idle_fg"],
            font=("Segoe UI", 8, "bold"),
            padx=10,
            pady=4,
            cursor="hand2",
        )
        self.conn_status_label.pack(side=tk.LEFT, padx=(0, 8))
        self.conn_status_label.bind(
            "<Button-1>", lambda _e: self._switch_sidebar("engine", force_open=True)
        )

        ModernButton(
            right_hdr,
            text="Save All",
            command=self._save_all_to_folder,
            padx=10,
            pady=4,
            font=("Segoe UI", 8, "bold"),
        ).pack(side=tk.LEFT, padx=(0, 6))

        self.export_zip_btn = ModernButton(
            right_hdr,
            text="📦 Export .ZIP",
            command=self._export_zip,
            bg=THEME["emerald"],
            fg="#ffffff",
            hover_bg=THEME["emerald_hover"],
            border_color=None,
            padx=10,
            pady=4,
            font=("Segoe UI", 8, "bold"),
        )
        self.export_zip_btn.pack(side=tk.LEFT, padx=(0, 6))

        self.console_toggle_btn = ModernButton(
            right_hdr,
            text="Terminal",
            command=self._toggle_console,
            padx=9,
            pady=4,
            font=("Segoe UI", 8),
        )
        self.console_toggle_btn.pack(side=tk.LEFT)

        tk.Frame(self.root, bg=THEME["border"], height=1).pack(fill=tk.X)

        # 2. Main IDE Body (Activity Rail + 3-Pane PanedWindow)
        body = tk.Frame(self.root, bg=THEME["bg_root"])
        body.pack(fill=tk.BOTH, expand=True)

        self._build_activity_rail(body)
        tk.Frame(body, bg=THEME["border"], width=1).pack(side=tk.LEFT, fill=tk.Y)

        self.main_paned = tk.PanedWindow(
            body,
            orient=tk.HORIZONTAL,
            bg=THEME["border_subtle"],
            sashwidth=4,
            sashrelief=tk.FLAT,
            bd=0,
        )
        self.main_paned.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Pane 1: Collapsible Sidebar
        self.sidebar_container = tk.Frame(
            self.main_paned, bg=THEME["bg_surface"], width=275
        )
        self._build_sidebar_views(self.sidebar_container)

        # Pane 2: Center Editor + Console
        self.center_container = tk.Frame(self.main_paned, bg=THEME["bg_editor"])
        self._build_center_workspace(self.center_container)

        # Pane 3: Right Agent Chat Panel
        self.agent_container = tk.Frame(
            self.main_paned, bg=THEME["bg_surface"], width=390
        )
        self._build_agent_panel(self.agent_container)

        self.main_paned.add(self.sidebar_container, minsize=220, width=275)
        self.main_paned.add(self.center_container, minsize=430)
        self.main_paned.add(self.agent_container, minsize=320, width=390)

        # 3. Bottom Status Bar
        tk.Frame(self.root, bg=THEME["border"], height=1).pack(
            fill=tk.X, side=tk.BOTTOM
        )
        status_bar = tk.Frame(self.root, bg=THEME["bg_surface"], padx=12, pady=4)
        status_bar.pack(fill=tk.X, side=tk.BOTTOM)

        tk.Label(
            status_bar,
            textvariable=self.status_bar_var,
            bg=THEME["bg_surface"],
            fg=THEME["text_secondary"],
            font=("Segoe UI", 8),
            anchor=tk.W,
        ).pack(side=tk.LEFT, fill=tk.X, expand=True)

        tk.Label(
            status_bar,
            textvariable=self.cursor_info_var,
            bg=THEME["bg_surface"],
            fg=THEME["text_muted"],
            font=("Consolas", 8),
            anchor=tk.E,
        ).pack(side=tk.RIGHT)

    def _build_activity_rail(self, parent: tk.Frame) -> None:
        rail = tk.Frame(parent, bg=THEME["bg_rail"], width=48)
        rail.pack(side=tk.LEFT, fill=tk.Y)
        rail.pack_propagate(False)

        self.rail_buttons: dict[str, tuple[tk.Frame, tk.Button]] = {}
        items = [
            ("explorer", "📁", "Project Explorer"),
            ("engine", "⚙", "AI Engine & Model"),
            ("rulebook", "📜", "System Rulebook"),
            ("github", "🔀", "GitHub Sync"),
        ]
        for key, icon, tip in items:
            row = tk.Frame(rail, bg=THEME["bg_rail"])
            row.pack(fill=tk.X, pady=(6, 2))

            indicator = tk.Frame(row, bg=THEME["bg_rail"], width=3, height=34)
            indicator.pack(side=tk.LEFT, fill=tk.Y)

            btn = tk.Button(
                row,
                text=icon,
                command=lambda k=key: self._switch_sidebar(k),
                bg=THEME["bg_rail"],
                fg=THEME["text_muted"],
                activebackground=THEME["bg_elevated"],
                activeforeground=THEME["text_primary"],
                font=("Segoe UI Emoji", 13),
                relief=tk.FLAT,
                bd=0,
                pady=6,
                cursor="hand2",
            )
            btn.pack(side=tk.LEFT, fill=tk.X, expand=True)
            self._bind_tooltip(btn, tip)
            self.rail_buttons[key] = (indicator, btn)

    def _bind_tooltip(self, widget: tk.Widget, text: str) -> None:
        widget.bind("<Enter>", lambda _e: self._set_status_bar(text))

    def _switch_sidebar(self, key: str, force_open: bool = False) -> None:
        if not force_open and self.sidebar_visible and self.active_sidebar == key:
            self.main_paned.forget(self.sidebar_container)
            self.sidebar_visible = False
        else:
            if not self.sidebar_visible:
                panes = self.main_paned.panes()
                if panes:
                    self.main_paned.add(
                        self.sidebar_container,
                        before=self.center_container,
                        minsize=220,
                        width=275,
                    )
                else:
                    self.main_paned.add(self.sidebar_container, minsize=220, width=275)
                self.sidebar_visible = True
            self.active_sidebar = key
            for name, frame in self.sidebar_views.items():
                frame.pack_forget()
                if name == key:
                    frame.pack(fill=tk.BOTH, expand=True)

        for name, (ind, btn) in self.rail_buttons.items():
            active = self.sidebar_visible and name == self.active_sidebar
            ind.configure(bg=THEME["accent"] if active else THEME["bg_rail"])
            btn.configure(
                fg=THEME["text_primary"] if active else THEME["text_muted"],
                bg=THEME["bg_surface"] if active else THEME["bg_rail"],
            )

    def _build_sidebar_views(self, parent: tk.Frame) -> None:
        self.sidebar_views: dict[str, tk.Frame] = {}

        # --- View 1: Explorer ---
        exp = tk.Frame(parent, bg=THEME["bg_surface"])
        self.sidebar_views["explorer"] = exp

        exp_hdr = tk.Frame(exp, bg=THEME["bg_surface"], padx=10, pady=8)
        exp_hdr.pack(fill=tk.X)
        tk.Label(
            exp_hdr,
            text="EXPLORER",
            bg=THEME["bg_surface"],
            fg=THEME["text_secondary"],
            font=("Segoe UI", 8, "bold"),
        ).pack(side=tk.LEFT)
        tk.Label(
            exp_hdr,
            textvariable=self.file_count_var,
            bg=THEME["bg_elevated"],
            fg=THEME["accent_text"],
            font=("Segoe UI", 8, "bold"),
            padx=6,
            pady=1,
        ).pack(side=tk.RIGHT)

        tree_wrap = tk.Frame(exp, bg=THEME["bg_surface"])
        tree_wrap.pack(fill=tk.BOTH, expand=True, padx=4, pady=(0, 6))

        self.file_tree = ttk.Treeview(
            tree_wrap, show="tree", style="Dark.Treeview", selectmode="browse"
        )
        tree_scroll = ttk.Scrollbar(
            tree_wrap,
            orient=tk.VERTICAL,
            command=self.file_tree.yview,
            style="Dark.Vertical.TScrollbar",
        )
        self.file_tree.configure(yscrollcommand=tree_scroll.set)
        self.file_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        tree_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.file_tree.bind("<<TreeviewSelect>>", self._on_tree_selected)

        # Quick sidebar footer actions
        exp_foot = tk.Frame(exp, bg=THEME["bg_surface"], padx=10, pady=8)
        exp_foot.pack(fill=tk.X)
        ModernButton(
            exp_foot,
            text="⚙ Engine Settings",
            command=lambda: self._switch_sidebar("engine", force_open=True),
            pady=4,
            font=("Segoe UI", 8),
        ).pack(fill=tk.X, pady=(0, 4))
        ModernButton(
            exp_foot,
            text="🔀 GitHub Pull / Push",
            command=lambda: self._switch_sidebar("github", force_open=True),
            pady=4,
            font=("Segoe UI", 8),
        ).pack(fill=tk.X)

        # --- View 2: Engine & Connection ---
        eng = tk.Frame(parent, bg=THEME["bg_surface"], padx=10, pady=8)
        self.sidebar_views["engine"] = eng

        tk.Label(
            eng,
            text="AI ENGINE & PROJECT",
            bg=THEME["bg_surface"],
            fg=THEME["text_secondary"],
            font=("Segoe UI", 8, "bold"),
            anchor=tk.W,
        ).pack(fill=tk.X, pady=(0, 10))

        tk.Label(
            eng,
            text="Engine Mode",
            bg=THEME["bg_surface"],
            fg=THEME["text_secondary"],
            font=("Segoe UI", 8),
            anchor=tk.W,
        ).pack(fill=tk.X, pady=(0, 3))
        self.engine_combo = ttk.Combobox(
            eng,
            textvariable=self.engine_var,
            values=[ENGINE_LOCAL, ENGINE_CLOUD],
            state="readonly",
            style="Dark.TCombobox",
            font=("Segoe UI", 8),
        )
        self.engine_combo.pack(fill=tk.X, pady=(0, 8))
        self.engine_combo.bind(
            "<<ComboboxSelected>>", lambda _e: self._on_engine_change()
        )

        self.endpoint_label = tk.Label(
            eng,
            text="Server URL",
            bg=THEME["bg_surface"],
            fg=THEME["text_secondary"],
            font=("Segoe UI", 8),
            anchor=tk.W,
        )
        self.endpoint_label.pack(fill=tk.X, pady=(0, 3))

        self.endpoint_holder = tk.Frame(eng, bg=THEME["bg_surface"])
        self.endpoint_holder.pack(fill=tk.X, pady=(0, 8))

        self.server_url_entry = self._make_entry(
            self.endpoint_holder, self.server_url_var
        )

        self.api_key_wrap = tk.Frame(self.endpoint_holder, bg=THEME["bg_surface"])
        self.api_key_wrap.columnconfigure(0, weight=1)
        self.api_key_entry = self._make_entry(
            self.api_key_wrap, self.api_key_var, show="•"
        )
        self.api_key_entry.grid(row=0, column=0, sticky=tk.EW)
        self.toggle_key_btn = ModernButton(
            self.api_key_wrap,
            text="Show",
            command=self._toggle_api_key_visibility,
            padx=8,
            pady=3,
            font=("Segoe UI", 8),
        )
        self.toggle_key_btn.grid(row=0, column=1, padx=(4, 0))

        self.test_conn_btn = ModernButton(
            eng,
            text="Test Connection",
            command=self._test_connection,
            bg=THEME["accent"],
            fg="#ffffff",
            hover_bg=THEME["accent_hover"],
            border_color=None,
            pady=5,
            font=("Segoe UI", 8, "bold"),
        )
        self.test_conn_btn.pack(fill=tk.X, pady=(0, 10))

        tk.Label(
            eng,
            text="Model Name",
            bg=THEME["bg_surface"],
            fg=THEME["text_secondary"],
            font=("Segoe UI", 8),
            anchor=tk.W,
        ).pack(fill=tk.X, pady=(0, 3))
        self._make_entry(eng, self.model_var).pack(fill=tk.X, pady=(0, 8))

        tk.Label(
            eng,
            text="Plugin / Project Slug",
            bg=THEME["bg_surface"],
            fg=THEME["text_secondary"],
            font=("Segoe UI", 8),
            anchor=tk.W,
        ).pack(fill=tk.X, pady=(0, 3))
        self._make_entry(eng, self.slug_var).pack(fill=tk.X, pady=(0, 10))

        tk.Checkbutton(
            eng,
            text="Iterative updates (keep existing files)",
            variable=self.iterative_var,
            bg=THEME["bg_surface"],
            fg=THEME["text_secondary"],
            selectcolor=THEME["bg_input"],
            activebackground=THEME["bg_surface"],
            activeforeground=THEME["text_primary"],
            font=("Segoe UI", 8),
        ).pack(anchor=tk.W)

        # --- View 3: System Rulebook ---
        rule = tk.Frame(parent, bg=THEME["bg_surface"], padx=10, pady=8)
        self.sidebar_views["rulebook"] = rule

        tk.Label(
            rule,
            text="SYSTEM RULEBOOK",
            bg=THEME["bg_surface"],
            fg=THEME["text_secondary"],
            font=("Segoe UI", 8, "bold"),
            anchor=tk.W,
        ).pack(fill=tk.X, pady=(0, 8))
        self.rulebook_text = self._create_scrolled_text(
            rule, height=16, font=("Consolas", 9)
        )
        self.rulebook_text.insert("1.0", DEFAULT_RULEBOOK.strip())

        # --- View 4: GitHub Sync ---
        git = tk.Frame(parent, bg=THEME["bg_surface"], padx=10, pady=8)
        self.sidebar_views["github"] = git

        tk.Label(
            git,
            text="GITHUB SYNC",
            bg=THEME["bg_surface"],
            fg=THEME["text_secondary"],
            font=("Segoe UI", 8, "bold"),
            anchor=tk.W,
        ).pack(fill=tk.X, pady=(0, 4))

        tk.Label(
            git,
            text=f"Account:\n{GITHUB_ACCOUNT_URL}\n\nWorkspace:\n{self.workspace_dir}",
            bg=THEME["bg_card"],
            fg=THEME["text_secondary"],
            font=("Consolas", 8),
            justify=tk.LEFT,
            anchor=tk.W,
            padx=8,
            pady=8,
        ).pack(fill=tk.X, pady=(4, 10))

        self.pull_btn = ModernButton(
            git,
            text="↓  Pull from GitHub",
            command=self._github_pull,
            pady=6,
        )
        self.pull_btn.pack(fill=tk.X, pady=(0, 6))

        self.push_btn = ModernButton(
            git,
            text="↑  Push to GitHub",
            command=self._github_push,
            bg=THEME["accent"],
            fg="#ffffff",
            hover_bg=THEME["accent_hover"],
            border_color=None,
            pady=6,
        )
        self.push_btn.pack(fill=tk.X)

    def _build_center_workspace(self, parent: tk.Frame) -> None:
        self.center_paned = tk.PanedWindow(
            parent,
            orient=tk.VERTICAL,
            bg=THEME["border_subtle"],
            sashwidth=4,
            sashrelief=tk.FLAT,
            bd=0,
        )
        self.center_paned.pack(fill=tk.BOTH, expand=True)

        # Top: Editor Area
        editor_area = tk.Frame(self.center_paned, bg=THEME["bg_editor"])

        # Tab Strip + Copy Action
        tab_strip = tk.Frame(editor_area, bg=THEME["bg_surface"], height=34)
        tab_strip.pack(fill=tk.X)

        self.tabs_holder = tk.Frame(tab_strip, bg=THEME["bg_surface"])
        self.tabs_holder.pack(side=tk.LEFT, fill=tk.X, expand=True)

        # Keep dropdown selector in toolbar for quick jump across many files
        tab_actions = tk.Frame(tab_strip, bg=THEME["bg_surface"], padx=6)
        tab_actions.pack(side=tk.RIGHT)

        self.file_combo = ttk.Combobox(
            tab_actions,
            textvariable=self.active_file_var,
            state="readonly",
            style="Dark.TCombobox",
            width=22,
            font=("Consolas", 8),
        )
        self.file_combo.pack(side=tk.LEFT, padx=(0, 6), pady=3)
        self.file_combo.bind(
            "<<ComboboxSelected>>", lambda _e: self._on_file_selected()
        )

        ModernButton(
            tab_actions,
            text="Copy",
            command=self._copy_active_file,
            padx=8,
            pady=2,
            font=("Segoe UI", 8),
        ).pack(side=tk.LEFT, pady=3)

        tk.Frame(editor_area, bg=THEME["border"], height=1).pack(fill=tk.X)

        # Breadcrumb Bar
        crumb = tk.Frame(editor_area, bg=THEME["bg_editor"], padx=12, pady=4)
        crumb.pack(fill=tk.X)
        tk.Label(
            crumb,
            textvariable=self.breadcrumb_var,
            bg=THEME["bg_editor"],
            fg=THEME["text_muted"],
            font=("Consolas", 8),
            anchor=tk.W,
        ).pack(fill=tk.X)

        # Code Text + Gutter
        code_wrap = tk.Frame(editor_area, bg=THEME["bg_editor"])
        code_wrap.pack(fill=tk.BOTH, expand=True)
        code_wrap.rowconfigure(0, weight=1)
        code_wrap.columnconfigure(1, weight=1)

        self.line_numbers = tk.Text(
            code_wrap,
            width=5,
            padx=6,
            pady=8,
            takefocus=0,
            border=0,
            background=THEME["bg_gutter"],
            foreground=THEME["text_muted"],
            font=("Consolas", 10),
            state=tk.DISABLED,
            wrap=tk.NONE,
            highlightthickness=0,
        )
        self.line_numbers.grid(row=0, column=0, sticky=tk.NS)

        self.code_editor = tk.Text(
            code_wrap,
            wrap=tk.NONE,
            font=("Consolas", 10),
            undo=True,
            bg=THEME["bg_editor"],
            fg=THEME["text_primary"],
            insertbackground="#58a6ff",
            selectbackground=THEME["select_bg"],
            selectforeground="#ffffff",
            relief=tk.FLAT,
            bd=0,
            padx=10,
            pady=8,
            tabs=("4c",),
        )
        self.code_editor.grid(row=0, column=1, sticky=tk.NSEW)
        self._configure_syntax_tags()

        y_scroll = ttk.Scrollbar(
            code_wrap,
            orient=tk.VERTICAL,
            command=self._on_editor_yscroll,
            style="Dark.Vertical.TScrollbar",
        )
        x_scroll = ttk.Scrollbar(
            code_wrap,
            orient=tk.HORIZONTAL,
            command=self.code_editor.xview,
            style="Dark.Horizontal.TScrollbar",
        )
        self.code_editor.configure(
            yscrollcommand=lambda *args: self._sync_yscroll(y_scroll, *args),
            xscrollcommand=x_scroll.set,
        )
        y_scroll.grid(row=0, column=2, sticky=tk.NS)
        x_scroll.grid(row=1, column=0, columnspan=2, sticky=tk.EW)

        self.code_editor.bind("<KeyRelease>", self._on_editor_activity)
        self.code_editor.bind("<ButtonRelease-1>", self._on_editor_activity)
        self.code_editor.bind(
            "<MouseWheel>", lambda _e: self.root.after(10, self._sync_gutter_scroll)
        )

        self.code_editor.insert(
            "1.0",
            "// Welcome to AI Plugin & App Builder (Antigravity Studio v1.2.0)\n"
            "// 1. Open Engine Settings (⚙) on the left rail or switch engine below the Agent chat.\n"
            "// 2. Describe your plugin or app in the right-hand Agent pane and press Generate.\n"
            "// 3. Ask follow-up questions in the Agent chat to iterate on existing files.\n",
        )

        # Bottom: Collapsible Console Drawer
        self.console_frame = tk.Frame(
            self.center_paned, bg=THEME["bg_input"], height=160
        )
        con_hdr = tk.Frame(self.console_frame, bg=THEME["bg_surface"], padx=10, pady=4)
        con_hdr.pack(fill=tk.X)
        tk.Label(
            con_hdr,
            text="OUTPUT & GIT CONSOLE",
            bg=THEME["bg_surface"],
            fg=THEME["text_secondary"],
            font=("Segoe UI", 8, "bold"),
        ).pack(side=tk.LEFT)
        ModernButton(
            con_hdr,
            text="Clear",
            command=self._clear_console,
            padx=8,
            pady=1,
            font=("Segoe UI", 8),
        ).pack(side=tk.RIGHT)

        self.console_text = tk.Text(
            self.console_frame,
            height=7,
            wrap=tk.WORD,
            bg=THEME["bg_input"],
            fg=THEME["text_secondary"],
            font=("Consolas", 9),
            relief=tk.FLAT,
            bd=6,
            state=tk.DISABLED,
        )
        con_scroll = ttk.Scrollbar(
            self.console_frame,
            orient=tk.VERTICAL,
            command=self.console_text.yview,
            style="Dark.Vertical.TScrollbar",
        )
        self.console_text.configure(yscrollcommand=con_scroll.set)
        self.console_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        con_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self.center_paned.add(editor_area, minsize=300)

    def _build_agent_panel(self, parent: tk.Frame) -> None:
        # Agent Header
        hdr = tk.Frame(parent, bg=THEME["bg_surface"], padx=12, pady=8)
        hdr.pack(fill=tk.X)

        tk.Label(
            hdr,
            text="✦  AGENT",
            bg=THEME["bg_surface"],
            fg=THEME["text_primary"],
            font=("Segoe UI", 9, "bold"),
        ).pack(side=tk.LEFT)

        ModernButton(
            hdr,
            text="+ New Chat",
            command=self._reset_chat_session,
            padx=8,
            pady=3,
            font=("Segoe UI", 8, "bold"),
        ).pack(side=tk.RIGHT)

        tk.Frame(parent, bg=THEME["border"], height=1).pack(fill=tk.X)

        # Scrollable Chat Feed
        feed_wrap = tk.Frame(parent, bg=THEME["bg_surface"])
        feed_wrap.pack(fill=tk.BOTH, expand=True)

        self.chat_canvas = tk.Canvas(
            feed_wrap,
            bg=THEME["bg_surface"],
            highlightthickness=0,
            bd=0,
        )
        chat_scroll = ttk.Scrollbar(
            feed_wrap,
            orient=tk.VERTICAL,
            command=self.chat_canvas.yview,
            style="Dark.Vertical.TScrollbar",
        )
        self.chat_canvas.configure(yscrollcommand=chat_scroll.set)
        self.chat_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        chat_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self.chat_inner = tk.Frame(self.chat_canvas, bg=THEME["bg_surface"])
        self.chat_window_id = self.chat_canvas.create_window(
            (0, 0), window=self.chat_inner, anchor=tk.NW
        )
        self.chat_inner.bind(
            "<Configure>",
            lambda _e: self.chat_canvas.configure(
                scrollregion=self.chat_canvas.bbox("all")
            ),
        )
        self.chat_canvas.bind("<Configure>", self._on_chat_canvas_resize)
        self.chat_canvas.bind_all("<MouseWheel>", self._on_global_mousewheel)

        # Bottom Prompt Composer Card
        composer_outer = tk.Frame(parent, bg=THEME["bg_surface"], padx=10, pady=10)
        composer_outer.pack(fill=tk.X, side=tk.BOTTOM)

        composer_card = tk.Frame(
            composer_outer,
            bg=THEME["bg_input"],
            highlightthickness=1,
            highlightbackground=THEME["border"],
            highlightcolor=THEME["border_focus"],
            padx=8,
            pady=8,
        )
        composer_card.pack(fill=tk.X)

        self.prompt_text = tk.Text(
            composer_card,
            height=4,
            wrap=tk.WORD,
            font=("Segoe UI", 9),
            undo=True,
            bg=THEME["bg_input"],
            fg=THEME["text_primary"],
            insertbackground=THEME["text_primary"],
            selectbackground=THEME["select_bg"],
            selectforeground="#ffffff",
            relief=tk.FLAT,
            bd=2,
        )
        self.prompt_text.pack(fill=tk.X, pady=(0, 6))
        self.prompt_text.insert(
            "1.0",
            "Build a clean WordPress plugin with an admin settings page, shortcode output, and proper security checks.",
        )
        self.prompt_text.bind("<Control-Return>", lambda _e: self._on_ctrl_enter())

        self.progress_bar = ttk.Progressbar(
            composer_card,
            mode="indeterminate",
            style="Accent.Horizontal.TProgressbar",
        )

        # Composer Bottom Controls (Engine pill + Model pill + Send)
        ctrl_row = tk.Frame(composer_card, bg=THEME["bg_input"])
        ctrl_row.pack(fill=tk.X)

        self.quick_engine_combo = ttk.Combobox(
            ctrl_row,
            textvariable=self.engine_var,
            values=[ENGINE_LOCAL, ENGINE_CLOUD],
            state="readonly",
            style="Dark.TCombobox",
            width=22,
            font=("Segoe UI", 8),
        )
        self.quick_engine_combo.pack(side=tk.LEFT, padx=(0, 6))
        self.quick_engine_combo.bind(
            "<<ComboboxSelected>>", lambda _e: self._on_engine_change()
        )

        self.generate_btn = ModernButton(
            ctrl_row,
            text="✦ Generate",
            command=self._start_generation,
            bg=THEME["accent"],
            fg="#ffffff",
            hover_bg=THEME["accent_hover"],
            border_color=None,
            padx=12,
            pady=4,
            font=("Segoe UI", 8, "bold"),
        )
        self.generate_btn.pack(side=tk.RIGHT)

    def _on_ctrl_enter(self) -> str:
        self._start_generation()
        return "break"

    def _on_chat_canvas_resize(self, event) -> None:
        self.chat_canvas.itemconfigure(self.chat_window_id, width=event.width)

    def _on_global_mousewheel(self, event) -> None:
        # Scroll chat canvas only when pointer is over it.
        widget = self.root.winfo_containing(event.x_root, event.y_root)
        cur = widget
        while cur is not None:
            if cur == self.chat_canvas:
                self.chat_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
                return
            cur = cur.master

    def _append_welcome_card(self) -> None:
        self._add_chat_card(
            role="assistant",
            title="ANTIGRAVITY BUILDER",
            body=(
                "Describe what you want to create below (Ctrl+Enter to send).\n"
                "• Local Offline mode runs uncapped via KoboldCpp on port 5001.\n"
                "• Google AI Studio mode uses Gemini 2.5 Flash.\n"
                "• Follow-up prompts iteratively update your generated files."
            ),
            files=[],
        )

    def _add_chat_card(
        self,
        role: str,
        title: str,
        body: str,
        files: list[str] | None = None,
    ) -> tk.Frame:
        is_user = role == "user"
        card_bg = THEME["bg_user_msg"] if is_user else THEME["bg_ai_msg"]
        accent_lbl = THEME["accent_text"] if is_user else THEME["success_fg"]

        outer = tk.Frame(self.chat_inner, bg=THEME["bg_surface"], padx=10, pady=5)
        outer.pack(fill=tk.X)

        card = tk.Frame(
            outer,
            bg=card_bg,
            highlightthickness=1,
            highlightbackground=THEME["border"],
            padx=10,
            pady=8,
        )
        card.pack(fill=tk.X)

        tk.Label(
            card,
            text=title,
            bg=card_bg,
            fg=accent_lbl,
            font=("Segoe UI", 7, "bold"),
            anchor=tk.W,
        ).pack(fill=tk.X, pady=(0, 3))

        lbl = tk.Label(
            card,
            text=body,
            bg=card_bg,
            fg=THEME["text_primary"],
            font=("Segoe UI", 9),
            justify=tk.LEFT,
            anchor=tk.W,
            wraplength=310,
        )
        lbl.pack(fill=tk.X)
        card.bind(
            "<Configure>",
            lambda e, label=lbl: label.configure(wraplength=max(180, e.width - 24)),
        )

        if files:
            chips_wrap = tk.Frame(card, bg=card_bg)
            chips_wrap.pack(fill=tk.X, pady=(8, 0))
            for idx, path in enumerate(files[:10]):
                chip = ModernButton(
                    chips_wrap,
                    text=f"📄 {path}",
                    command=lambda p=path: self._open_file(p),
                    bg=THEME["bg_elevated"],
                    fg=THEME["accent_text"],
                    hover_bg=THEME["accent_soft"],
                    padx=7,
                    pady=2,
                    font=("Consolas", 8),
                )
                chip.pack(anchor=tk.W, pady=2)
            if len(files) > 10:
                tk.Label(
                    chips_wrap,
                    text=f"+ {len(files) - 10} more file(s) in Explorer",
                    bg=card_bg,
                    fg=THEME["text_muted"],
                    font=("Segoe UI", 8),
                ).pack(anchor=tk.W, pady=(2, 0))

        self.root.after(
            30, lambda: self.chat_canvas.yview_moveto(1.0)
        )
        return card

    def _reset_chat_session(self) -> None:
        if self.is_busy:
            return
        self.chat_history.clear()
        for child in self.chat_inner.winfo_children():
            child.destroy()
        self._append_welcome_card()
        self._set_status_bar("Started a fresh chat session.")

    def _create_scrolled_text(
        self, parent: tk.Widget, height: int, font: tuple[str, int]
    ) -> tk.Text:
        container = tk.Frame(
            parent,
            bg=THEME["bg_input"],
            highlightthickness=1,
            highlightbackground=THEME["border"],
            highlightcolor=THEME["border_focus"],
        )
        container.pack(fill=tk.BOTH, expand=True)
        txt = tk.Text(
            container,
            height=height,
            wrap=tk.WORD,
            font=font,
            undo=True,
            bg=THEME["bg_input"],
            fg=THEME["text_primary"],
            insertbackground=THEME["text_primary"],
            selectbackground=THEME["select_bg"],
            selectforeground="#ffffff",
            relief=tk.FLAT,
            bd=6,
        )
        scroll = ttk.Scrollbar(
            container,
            orient=tk.VERTICAL,
            command=txt.yview,
            style="Dark.Vertical.TScrollbar",
        )
        txt.configure(yscrollcommand=scroll.set)
        txt.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        return txt

    def _toggle_console(self) -> None:
        if self.console_visible:
            self.center_paned.forget(self.console_frame)
            self.console_visible = False
        else:
            self.center_paned.add(self.console_frame, minsize=100, height=160)
            self.console_visible = True

    def _log_console(self, message: str) -> None:
        stamp = datetime.now().strftime("%H:%M:%S")
        self.console_text.configure(state=tk.NORMAL)
        self.console_text.insert(tk.END, f"[{stamp}] {message}\n")
        self.console_text.see(tk.END)
        self.console_text.configure(state=tk.DISABLED)

    def _clear_console(self) -> None:
        self.console_text.configure(state=tk.NORMAL)
        self.console_text.delete("1.0", tk.END)
        self.console_text.configure(state=tk.DISABLED)

    def _configure_syntax_tags(self) -> None:
        self.code_editor.tag_configure("kw", foreground=THEME["syn_kw"])
        self.code_editor.tag_configure("str", foreground=THEME["syn_str"])
        self.code_editor.tag_configure("num", foreground=THEME["syn_num"])
        self.code_editor.tag_configure("cmt", foreground=THEME["syn_cmt"])
        self.code_editor.tag_configure("tag", foreground=THEME["syn_tag"])
        self.code_editor.tag_configure("var", foreground=THEME["syn_var"])

    def _schedule_syntax_highlight(self) -> None:
        if self._highlight_after_id is not None:
            self.root.after_cancel(self._highlight_after_id)
        self._highlight_after_id = self.root.after(110, self._apply_syntax_highlighting)

    def _apply_syntax_highlighting(self) -> None:
        self._highlight_after_id = None
        content = self.code_editor.get("1.0", "end-1c")
        for tag in ("kw", "str", "num", "cmt", "tag", "var"):
            self.code_editor.tag_remove(tag, "1.0", tk.END)

        # Skip heavy highlighting on very large files (>60 KB) for responsiveness.
        if len(content) > 60_000:
            return

        patterns = [
            (
                "kw",
                r"\b(?:function|class|public|private|protected|static|return|if|else|elseif|endif|foreach|for|while|switch|case|break|continue|new|namespace|use|defined|exit|echo|import|from|def|async|await|const|let|var|try|catch|throw|true|false|null|None|True|False)\b",
            ),
            ("tag", r"</?[a-zA-Z0-9_-]+|\?>|<\?php|<\?="),
            ("var", r"\$[a-zA-Z_][a-zA-Z0-9_]*"),
            ("num", r"\b\d+(?:\.\d+)?\b"),
            ("str", r"'(?:\\.|[^'\\])*'|\"(?:\\.|[^\"\\])*\""),
            ("cmt", r"//[^\n]*|#[^\n]*|/\*[\s\S]*?\*/"),
        ]
        for tag, regex in patterns:
            for m in re.finditer(regex, content):
                start = f"1.0+{m.start()}c"
                end = f"1.0+{m.end()}c"
                self.code_editor.tag_add(tag, start, end)

    def _on_editor_yscroll(self, *args) -> None:
        self.code_editor.yview(*args)
        self.line_numbers.yview(*args)

    def _sync_yscroll(self, scrollbar: ttk.Scrollbar, first: str, last: str) -> None:
        scrollbar.set(first, last)
        self.line_numbers.yview_moveto(first)

    def _sync_gutter_scroll(self) -> None:
        first, _ = self.code_editor.yview()
        self.line_numbers.yview_moveto(first)

    def _on_editor_activity(self, _event=None) -> None:
        self._update_line_numbers()
        self._schedule_syntax_highlight()
        idx = self.code_editor.index(tk.INSERT)
        line, col = idx.split(".")
        chars = len(self.code_editor.get("1.0", "end-1c"))
        self.cursor_info_var.set(
            f"Ln {line}, Col {int(col) + 1}  |  {chars:,} chars  |  UTF-8"
        )

    def _update_line_numbers(self) -> None:
        total_lines = int(self.code_editor.index("end-1c").split(".")[0])
        numbers = "\n".join(str(i) for i in range(1, total_lines + 1))
        self.line_numbers.configure(state=tk.NORMAL)
        self.line_numbers.delete("1.0", tk.END)
        self.line_numbers.insert("1.0", numbers)
        self.line_numbers.configure(state=tk.DISABLED)
        self._sync_gutter_scroll()

    def _toggle_api_key_visibility(self) -> None:
        showing = not self.show_key_var.get()
        self.show_key_var.set(showing)
        self.api_key_entry.configure(show="" if showing else "•")
        self.toggle_key_btn.configure(text="Hide" if showing else "Show")

    def _on_engine_change(self) -> None:
        mode = self.engine_var.get()
        self.server_url_entry.pack_forget()
        self.api_key_wrap.pack_forget()

        if mode == ENGINE_LOCAL:
            self.endpoint_label.configure(text="Server URL")
            self.server_url_entry.pack(fill=tk.X)
            if not self.server_url_var.get().strip():
                self.server_url_var.set(DEFAULT_LOCAL_URL)
            if (
                not self.model_var.get().strip()
                or self.model_var.get().strip() == DEFAULT_CLOUD_MODEL
            ):
                self.model_var.set(DEFAULT_LOCAL_MODEL)
        else:
            self.endpoint_label.configure(text="API Key")
            self.api_key_wrap.pack(fill=tk.X)
            if (
                not self.model_var.get().strip()
                or self.model_var.get().strip() == DEFAULT_LOCAL_MODEL
            ):
                self.model_var.set(DEFAULT_CLOUD_MODEL)

        self._set_conn_status("Not tested", "idle")

    def _set_conn_status(self, text: str, level: str = "idle") -> None:
        palette = {
            "success": (THEME["success_fg"], THEME["success_bg"]),
            "warn": (THEME["warn_fg"], THEME["warn_bg"]),
            "error": (THEME["error_fg"], THEME["error_bg"]),
            "idle": (THEME["idle_fg"], THEME["idle_bg"]),
        }
        fg, bg = palette.get(level, palette["idle"])
        self.conn_status_var.set(f"● {text}")
        self.conn_status_label.configure(fg=fg, bg=bg)

    def _set_status_bar(self, text: str) -> None:
        self.status_bar_var.set(text)

    def _set_busy(self, busy: bool, message: str | None = None) -> None:
        self.is_busy = busy
        state = tk.DISABLED if busy else tk.NORMAL
        self.generate_btn.configure(state=state)
        self.test_conn_btn.configure(state=state)
        if busy:
            self.progress_bar.pack(fill=tk.X, pady=(0, 6))
            self.progress_bar.start(12)
        else:
            self.progress_bar.stop()
            self.progress_bar.pack_forget()
        if message:
            self._set_status_bar(message)

    def _test_connection(self) -> None:
        mode = self.engine_var.get()
        local_url = self.server_url_var.get().strip()
        api_key = self.api_key_var.get().strip()

        if mode == ENGINE_LOCAL and not local_url:
            self._set_conn_status("Enter a Server URL", "error")
            return
        if mode == ENGINE_CLOUD and not api_key:
            self._set_conn_status("Enter a Google AI Studio API Key", "error")
            return

        self._set_conn_status("Testing...", "warn")
        self.test_conn_btn.configure(state=tk.DISABLED)
        self._log_console(f"Testing connection for {mode}...")

        def worker() -> None:
            try:
                if mode == ENGINE_LOCAL:
                    models_url = build_models_url(local_url)
                    req = urllib.request.Request(
                        models_url,
                        headers={"Accept": "application/json"},
                        method="GET",
                    )
                    with urllib.request.urlopen(req, timeout=8) as resp:
                        body = resp.read().decode("utf-8", errors="replace")
                        status_code = resp.status
                    if 200 <= status_code < 300:
                        model_hint = ""
                        try:
                            payload = json.loads(body)
                            data = payload.get("data") or []
                            if data and isinstance(data, list):
                                first_id = data[0].get("id")
                                if first_id:
                                    model_hint = f" ({first_id})"
                        except json.JSONDecodeError:
                            pass
                        msg = f"KoboldCpp ready{model_hint}"
                        self.root.after(0, lambda: self._on_conn_result(msg, "success"))
                    else:
                        self.root.after(
                            0,
                            lambda: self._on_conn_result(
                                f"HTTP {status_code} from server", "error"
                            ),
                        )
                else:
                    models_url = (
                        "https://generativelanguage.googleapis.com/v1beta/openai/models"
                    )
                    req = urllib.request.Request(
                        models_url,
                        headers={
                            "Authorization": f"Bearer {api_key}",
                            "Accept": "application/json",
                        },
                        method="GET",
                    )
                    with urllib.request.urlopen(req, timeout=10) as resp:
                        status_code = resp.status
                    if 200 <= status_code < 300:
                        self.root.after(
                            0,
                            lambda: self._on_conn_result(
                                "Google AI Studio API ready", "success"
                            ),
                        )
                    else:
                        self.root.after(
                            0,
                            lambda: self._on_conn_result(
                                f"Cloud HTTP {status_code}", "error"
                            ),
                        )
            except urllib.error.HTTPError as exc:
                detail = exc.read().decode("utf-8", errors="replace")[:120]
                self.root.after(
                    0,
                    lambda: self._on_conn_result(
                        f"HTTP {exc.code}: {detail or exc.reason}", "error"
                    ),
                )
            except Exception as exc:
                self.root.after(
                    0,
                    lambda: self._on_conn_result(f"Failed: {exc}", "error"),
                )
            finally:
                self.root.after(
                    0, lambda: self.test_conn_btn.configure(state=tk.NORMAL)
                )

        threading.Thread(target=worker, daemon=True).start()

    def _on_conn_result(self, msg: str, level: str) -> None:
        self._set_conn_status(msg, level)
        self._log_console(f"Connection check [{level}]: {msg}")

    def _build_context_note(self, mode: str) -> str:
        """Build a hardware-friendly existing-project context summary for iterative prompts."""
        if not (self.iterative_var.get() and self.generated_files):
            return ""

        self._sync_current_editor_to_store()
        paths = list(self.generated_files.keys())
        lines = [
            "Existing project files:",
            *[f"- {p}" for p in paths],
        ]

        # Keep local 4096-context prompts compact: include active file (or first 2 small files).
        if mode == ENGINE_LOCAL:
            focus_paths = (
                [self.current_file_path]
                if self.current_file_path in self.generated_files
                else paths[:1]
            )
            budget = 3500
        else:
            focus_paths = paths[:8]
            budget = 24000

        used = 0
        for p in focus_paths:
            snippet = self.generated_files.get(p, "")
            if used + len(snippet) > budget:
                snippet = snippet[: max(400, budget - used)] + "\n/* ...truncated... */"
            lines.append(f"\n--- Current {p} ---\n{snippet}")
            used += len(snippet)
            if used >= budget:
                break

        lines.append(
            "\nReturn JSON containing every file you created or modified."
        )
        return "\n".join(lines)

    def _start_generation(self) -> None:
        if self.is_busy:
            return

        mode = self.engine_var.get()
        slug = sanitize_slug(self.slug_var.get())
        self.slug_var.set(slug)
        model = self.model_var.get().strip()
        rulebook = self.rulebook_text.get("1.0", tk.END).strip()
        user_prompt = self.prompt_text.get("1.0", tk.END).strip()

        if not user_prompt:
            messagebox.showwarning(
                "Missing Prompt", "Please enter what you would like to build."
            )
            return

        if mode == ENGINE_LOCAL:
            endpoint_url = build_chat_completions_url(self.server_url_var.get())
            if not endpoint_url:
                self._switch_sidebar("engine", force_open=True)
                messagebox.showwarning(
                    "Missing Server URL", "Please enter your local KoboldCpp server URL."
                )
                return
            api_key = "koboldcpp"
            model = model or DEFAULT_LOCAL_MODEL
        else:
            endpoint_url = DEFAULT_CLOUD_URL
            api_key = self.api_key_var.get().strip()
            if not api_key:
                self._switch_sidebar("engine", force_open=True)
                messagebox.showwarning(
                    "Missing API Key",
                    "Please enter your Google AI Studio API Key in Engine Settings.",
                )
                return
            model = model or DEFAULT_CLOUD_MODEL

        context_note = self._build_context_note(mode)
        full_user_content = (
            f"{context_note}\n\nUser Request:\n{user_prompt}"
            if context_note
            else user_prompt
        )

        system_prompt = (
            "You are an expert senior software and WordPress plugin architect.\n"
            f"Project/Plugin Slug: {slug}\n\n"
            "Follow these System Rulebook rules strictly:\n"
            f"{rulebook}\n\n"
            "CRITICAL OUTPUT FORMAT:\n"
            "Return ONLY a single valid JSON object with NO surrounding markdown, "
            "NO explanations, and NO extra text, matching this exact schema:\n"
            '{"files": [{"path": "relative/path/file.php", "content": "..."}]}\n'
            "Use relative paths only (e.g. readme.txt, main.php, includes/class-core.php). "
            "Escape all newlines and quotes properly inside JSON strings."
        )

        self._add_chat_card("user", "YOU", user_prompt)
        self.prompt_text.delete("1.0", tk.END)

        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": full_user_content},
            ],
            "temperature": 0.2,
        }

        self._set_busy(True, f"Generating via {mode} ({model})...")
        self._log_console(f"Sending prompt to {model} ({mode})...")

        def worker() -> None:
            try:
                data = json.dumps(payload).encode("utf-8")
                headers = {
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                    "Authorization": f"Bearer {api_key}",
                }
                req = urllib.request.Request(
                    endpoint_url, data=data, headers=headers, method="POST"
                )
                with urllib.request.urlopen(req, timeout=300) as resp:
                    raw_body = resp.read().decode("utf-8", errors="replace")

                response_json = json.loads(raw_body)
                choices = response_json.get("choices") or []
                if not choices:
                    raise ValueError(f"Unexpected API response: {raw_body[:400]}")

                content_text = (
                    choices[0].get("message", {}).get("content", "") or ""
                )
                parsed_files, used_fallback = extract_ai_files(content_text)
                self.root.after(
                    0,
                    lambda: self._on_generation_success(
                        parsed_files, used_fallback, model
                    ),
                )
            except urllib.error.HTTPError as exc:
                err_body = exc.read().decode("utf-8", errors="replace")
                msg = f"HTTP {exc.code} {exc.reason}: {err_body[:400]}"
                self.root.after(0, lambda: self._on_generation_error(msg))
            except Exception as exc:
                msg = str(exc)
                self.root.after(0, lambda: self._on_generation_error(msg))

        threading.Thread(target=worker, daemon=True).start()

    def _on_generation_success(
        self, files_list: list[dict[str, str]], used_fallback: bool, model: str
    ) -> None:
        self._set_busy(False)
        self._sync_current_editor_to_store()

        incoming = {item["path"]: item["content"] for item in files_list}
        if self.iterative_var.get() and self.generated_files and not used_fallback:
            self.generated_files.update(incoming)
        else:
            self.generated_files = incoming
            self.open_tabs = []

        updated_paths = list(incoming.keys())
        self._refresh_explorer_tree()

        if updated_paths:
            self._open_file(updated_paths[0])

        if used_fallback:
            self._set_status_bar("Non-JSON output saved to raw-output.txt")
            self._log_console("Model returned non-JSON; saved raw-output.txt")
            self._add_chat_card(
                role="assistant",
                title=f"✦ {model}",
                body="The model returned plain text instead of JSON, so I saved the raw output to raw-output.txt.",
                files=updated_paths,
            )
        else:
            msg = f"Updated {len(updated_paths)} file(s) ({len(self.generated_files)} total in project '{self.slug_var.get()}')."
            self._set_status_bar(msg)
            self._log_console(msg)
            self._add_chat_card(
                role="assistant",
                title=f"✦ {model}",
                body=f"Generated {len(updated_paths)} file(s). Click any file below to open it in the editor:",
                files=updated_paths,
            )

    def _on_generation_error(self, error_message: str) -> None:
        self._set_busy(False, f"Generation failed: {error_message[:120]}")
        self._log_console(f"ERROR: {error_message}")
        self._add_chat_card(
            role="assistant",
            title="⚠ GENERATION ERROR",
            body=error_message,
            files=[],
        )

    def _refresh_explorer_tree(self) -> None:
        for item in self.file_tree.get_children():
            self.file_tree.delete(item)

        paths = list(self.generated_files.keys())
        self.file_combo["values"] = paths
        label = "1 file" if len(paths) == 1 else f"{len(paths)} files"
        self.file_count_var.set(label)

        folder_nodes: dict[str, str] = {}
        for rel_path in paths:
            parts = rel_path.split("/")
            parent_id = ""
            accum = ""
            for folder in parts[:-1]:
                accum = f"{accum}/{folder}" if accum else folder
                if accum not in folder_nodes:
                    folder_nodes[accum] = self.file_tree.insert(
                        parent_id, tk.END, text=f"📂 {folder}", open=True
                    )
                parent_id = folder_nodes[accum]
            self.file_tree.insert(
                parent_id,
                tk.END,
                iid=rel_path,
                text=f"📄 {parts[-1]}",
            )

    def _rebuild_tabs(self) -> None:
        for child in self.tabs_holder.winfo_children():
            child.destroy()

        for path in self.open_tabs:
            if path not in self.generated_files:
                continue
            is_active = path == self.current_file_path
            bg = THEME["bg_editor"] if is_active else THEME["bg_surface"]
            fg = THEME["text_primary"] if is_active else THEME["text_secondary"]

            tab = tk.Frame(
                self.tabs_holder,
                bg=bg,
                highlightthickness=1,
                highlightbackground=THEME["accent"] if is_active else THEME["border"],
            )
            tab.pack(side=tk.LEFT, padx=(0, 2), pady=(2, 0))

            short_name = os.path.basename(path)
            lbl = tk.Button(
                tab,
                text=short_name,
                command=lambda p=path: self._open_file(p),
                bg=bg,
                fg=fg,
                activebackground=THEME["bg_elevated"],
                activeforeground=THEME["text_primary"],
                relief=tk.FLAT,
                bd=0,
                padx=8,
                pady=4,
                font=("Segoe UI", 8, "bold" if is_active else "normal"),
                cursor="hand2",
            )
            lbl.pack(side=tk.LEFT)

            close_btn = tk.Button(
                tab,
                text="×",
                command=lambda p=path: self._close_tab(p),
                bg=bg,
                fg=THEME["text_muted"],
                activebackground=THEME["error_bg"],
                activeforeground=THEME["error_fg"],
                relief=tk.FLAT,
                bd=0,
                padx=5,
                pady=4,
                font=("Segoe UI", 9),
                cursor="hand2",
            )
            close_btn.pack(side=tk.LEFT)

    def _close_tab(self, path: str) -> None:
        self._sync_current_editor_to_store()
        if path in self.open_tabs:
            idx = self.open_tabs.index(path)
            self.open_tabs.remove(path)
            if self.current_file_path == path:
                if self.open_tabs:
                    next_path = self.open_tabs[min(idx, len(self.open_tabs) - 1)]
                    self._open_file(next_path)
                    return
                self.current_file_path = None
                self.active_file_var.set("")
                self.breadcrumb_var.set(f"{self.slug_var.get()}  ›  no file open")
                self.code_editor.delete("1.0", tk.END)
                self._on_editor_activity()
        self._rebuild_tabs()

    def _open_file(self, path: str) -> None:
        if path not in self.generated_files:
            return
        self._sync_current_editor_to_store()
        if path not in self.open_tabs:
            self.open_tabs.append(path)
        self.current_file_path = path
        self.active_file_var.set(path)
        self.breadcrumb_var.set(
            f"{self.slug_var.get()}  ›  " + path.replace("/", "  ›  ")
        )
        self.code_editor.delete("1.0", tk.END)
        self.code_editor.insert("1.0", self.generated_files.get(path, ""))
        self._on_editor_activity()
        self._rebuild_tabs()
        if self.file_tree.exists(path):
            self.file_tree.selection_set(path)
            self.file_tree.see(path)

    def _sync_current_editor_to_store(self) -> None:
        if self.current_file_path and self.current_file_path in self.generated_files:
            self.generated_files[self.current_file_path] = self.code_editor.get(
                "1.0", "end-1c"
            )

    def _on_file_selected(self) -> None:
        selected = self.active_file_var.get()
        if selected in self.generated_files:
            self._open_file(selected)

    def _on_tree_selected(self, _event=None) -> None:
        sel = self.file_tree.selection()
        if not sel:
            return
        item_id = sel[0]
        if item_id in self.generated_files:
            self._open_file(item_id)

    def _copy_active_file(self) -> None:
        self._sync_current_editor_to_store()
        selected = self.active_file_var.get()
        if not selected or selected not in self.generated_files:
            messagebox.showinfo("No File", "No generated file is currently selected.")
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(self.generated_files[selected])
        self._set_status_bar(f"Copied '{selected}' to clipboard.")

    def _save_all_to_folder(self) -> None:
        self._sync_current_editor_to_store()
        if not self.generated_files:
            messagebox.showinfo("Nothing to Save", "Generate files first.")
            return

        target_root = filedialog.askdirectory(
            title="Select Destination Folder",
            initialdir=self.workspace_dir,
        )
        if not target_root:
            return

        slug = sanitize_slug(self.slug_var.get())
        project_dir = os.path.join(target_root, slug)
        try:
            for rel_path, content in self.generated_files.items():
                safe_rel = sanitize_relative_path(rel_path)
                if not safe_rel:
                    continue
                dest_path = os.path.abspath(os.path.join(project_dir, safe_rel))
                if not dest_path.startswith(os.path.abspath(project_dir) + os.sep):
                    continue
                os.makedirs(os.path.dirname(dest_path), exist_ok=True)
                with open(dest_path, "w", encoding="utf-8", newline="\n") as fh:
                    fh.write(content)
            msg = f"Saved {len(self.generated_files)} file(s) to {project_dir}"
            self._set_status_bar(msg)
            self._log_console(msg)
            messagebox.showinfo("Saved", f"All files saved to:\n{project_dir}")
        except Exception as exc:
            messagebox.showerror("Save Error", f"Failed to save files:\n{exc}")

    def _export_zip(self) -> None:
        self._sync_current_editor_to_store()
        if not self.generated_files:
            messagebox.showinfo(
                "Nothing to Export", "Generate files first before exporting."
            )
            return

        slug = sanitize_slug(self.slug_var.get())
        zip_path = filedialog.asksaveasfilename(
            title="Export Project .ZIP",
            initialdir=self.workspace_dir,
            initialfile=f"{slug}.zip",
            defaultextension=".zip",
            filetypes=[("ZIP Archive", "*.zip"), ("All Files", "*.*")],
        )
        if not zip_path:
            return

        try:
            with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                for rel_path, content in self.generated_files.items():
                    safe_rel = sanitize_relative_path(rel_path)
                    if not safe_rel:
                        continue
                    arcname = f"{slug}/{safe_rel}"
                    zf.writestr(arcname, content.encode("utf-8"))
            msg = f"Exported ZIP archive: {zip_path}"
            self._set_status_bar(msg)
            self._log_console(msg)
            messagebox.showinfo("Export Complete", f"ZIP archive created:\n{zip_path}")
        except Exception as exc:
            messagebox.showerror("Export Error", f"Failed to export ZIP:\n{exc}")

    def _run_git(self, args: list[str]) -> tuple[int, str]:
        creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        proc = subprocess.run(
            ["git", *args],
            cwd=self.workspace_dir,
            capture_output=True,
            text=True,
            stdin=subprocess.DEVNULL,
            creationflags=creation_flags,
        )
        output = (proc.stdout or "") + ("\n" + proc.stderr if proc.stderr else "")
        return proc.returncode, output.strip()

    def _github_pull(self) -> None:
        if not os.path.isdir(os.path.join(self.workspace_dir, ".git")):
            messagebox.showwarning(
                "Git Not Initialized",
                "This workspace is not yet linked to a Git repository.\n"
                "Click 'Push to GitHub' first to initialize and link it.",
            )
            return

        self._set_status_bar("Running git pull...")
        self.pull_btn.configure(state=tk.DISABLED)
        if not self.console_visible:
            self._toggle_console()
        self._log_console("Running: git pull")

        def worker() -> None:
            try:
                code, out = self._run_git(["pull"])
                self.root.after(0, lambda: self._on_git_done("Git Pull", code, out))
            except Exception as exc:
                self.root.after(0, lambda: self._on_git_done("Git Pull", 1, str(exc)))
            finally:
                self.root.after(0, lambda: self.pull_btn.configure(state=tk.NORMAL))

        threading.Thread(target=worker, daemon=True).start()

    def _github_push(self) -> None:
        git_dir = os.path.join(self.workspace_dir, ".git")
        needs_init = not os.path.isdir(git_dir)
        repo_name: str | None = None

        if needs_init:
            repo_name = simpledialog.askstring(
                "Link GitHub Repository",
                f"Enter GitHub repository name under {GITHUB_ACCOUNT_URL}:",
                initialvalue=DEFAULT_REPO_NAME,
                parent=self.root,
            )
            if repo_name is None:
                return
            repo_name = re.sub(r"[^a-zA-Z0-9._-]+", "-", repo_name.strip()).strip("-")
            if not repo_name:
                repo_name = DEFAULT_REPO_NAME

        commit_msg = simpledialog.askstring(
            "Commit Message",
            "Enter a short commit message:",
            initialvalue="Update project files",
            parent=self.root,
        )
        if commit_msg is None:
            return
        commit_msg = commit_msg.strip() or "Update project files"

        self._set_status_bar("Syncing with GitHub...")
        self.push_btn.configure(state=tk.DISABLED)
        if not self.console_visible:
            self._toggle_console()
        self._log_console(f'Running GitHub Push ("{commit_msg}")...')

        def worker() -> None:
            logs: list[str] = []
            try:
                if needs_init and repo_name:
                    remote_url = f"{GITHUB_ACCOUNT_URL}/{repo_name}.git"
                    for cmd in (
                        ["init"],
                        ["branch", "-M", "main"],
                        ["remote", "add", "origin", remote_url],
                    ):
                        code, out = self._run_git(cmd)
                        logs.append(f"> git {' '.join(cmd)}\n{out}".strip())
                        if code != 0 and "remote origin already exists" not in out:
                            self.root.after(
                                0,
                                lambda: self._on_git_done(
                                    "GitHub Push", code, "\n\n".join(logs)
                                ),
                            )
                            return

                code_add, out_add = self._run_git(["add", "."])
                logs.append(f"> git add .\n{out_add}".strip())
                if code_add != 0:
                    self.root.after(
                        0,
                        lambda: self._on_git_done(
                            "GitHub Push", code_add, "\n\n".join(logs)
                        ),
                    )
                    return

                code_commit, out_commit = self._run_git(["commit", "-m", commit_msg])
                logs.append(f'> git commit -m "{commit_msg}"\n{out_commit}'.strip())
                if code_commit != 0 and "nothing to commit" not in out_commit.lower():
                    self.root.after(
                        0,
                        lambda: self._on_git_done(
                            "GitHub Push", code_commit, "\n\n".join(logs)
                        ),
                    )
                    return

                push_args = ["push", "-u", "origin", "main"] if needs_init else ["push"]
                code_push, out_push = self._run_git(push_args)
                if (
                    code_push != 0
                    and not needs_init
                    and "no upstream branch" in out_push.lower()
                ):
                    code_push, out_push = self._run_git(["push", "-u", "origin", "HEAD"])
                logs.append(f"> git {' '.join(push_args)}\n{out_push}".strip())

                self.root.after(
                    0,
                    lambda: self._on_git_done(
                        "GitHub Push", code_push, "\n\n".join(logs)
                    ),
                )
            except Exception as exc:
                self.root.after(0, lambda: self._on_git_done("GitHub Push", 1, str(exc)))
            finally:
                self.root.after(0, lambda: self.push_btn.configure(state=tk.NORMAL))

        threading.Thread(target=worker, daemon=True).start()

    def _on_git_done(self, title: str, returncode: int, output: str) -> None:
        summary = (output.splitlines()[-1] if output else "Done")[:100]
        self._log_console(f"{title} (exit {returncode}):\n{output}")
        if returncode == 0:
            self._set_status_bar(f"{title} succeeded: {summary}")
            messagebox.showinfo(title, output or "Completed successfully.")
        else:
            self._set_status_bar(f"{title} failed (exit {returncode})")
            messagebox.showerror(title, output or f"Git exited with code {returncode}.")


def main() -> None:
    enable_windows_dpi_awareness()
    root = tk.Tk()
    AIPluginBuilderApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
