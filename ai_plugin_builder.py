"""AI Plugin & App Builder (Unlimited Local + Free Cloud).

Self-contained Windows desktop GUI built purely with Python standard libraries
for generating multi-file plugins and applications via local KoboldCpp or
Google AI Studio, editing generated files, exporting ZIP archives, and syncing
the workspace with GitHub.
"""

from __future__ import annotations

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

    # Strip markdown code fences if present.
    fenced = re.findall(
        r"```(?:json|JSON)?\s*\n?(.*?)```", text, flags=re.DOTALL
    )
    for block in fenced:
        stripped = block.strip()
        if stripped:
            candidates.append(stripped)

    # Extract outermost JSON object or array if surrounded by prose.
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
                # Deduplicate identical paths cleanly.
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

    # Fallback: strip outer markdown fences if entire response was one block.
    cleaned_raw = re.sub(
        r"^```[a-zA-Z0-9_-]*\s*\n?|\n?```$", "", text, flags=re.DOTALL
    ).strip()
    return [{"path": "raw-output.txt", "content": cleaned_raw or text}], True


class AIPluginBuilderApp:
    """Main Tkinter desktop application for local/cloud AI code generation."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("AI Plugin & App Builder (Unlimited Local + Free Cloud)")
        self.root.geometry("1260x820")
        self.root.minsize(1000, 680)

        self.workspace_dir = resolve_workspace_dir()

        # State variables
        self.engine_var = tk.StringVar(value=ENGINE_LOCAL)
        self.server_url_var = tk.StringVar(value=DEFAULT_LOCAL_URL)
        self.api_key_var = tk.StringVar(value="")
        self.model_var = tk.StringVar(value=DEFAULT_LOCAL_MODEL)
        self.slug_var = tk.StringVar(value=DEFAULT_SLUG)

        self.conn_status_var = tk.StringVar(value="Not tested")
        self.status_bar_var = tk.StringVar(
            value=f"Ready | Workspace: {self.workspace_dir}"
        )
        self.active_file_var = tk.StringVar(value="")

        # File store: ordered dict path -> content
        self.generated_files: dict[str, str] = {}
        self.current_file_path: str | None = None
        self.is_busy = False

        self._configure_styles()
        self._build_ui()
        self._on_engine_change()

    def _configure_styles(self) -> None:
        style = ttk.Style()
        available = style.theme_names()
        if "vista" in available:
            style.theme_use("vista")
        elif "clam" in available:
            style.theme_use("clam")

    def _build_ui(self) -> None:
        # Top-level split pane
        main_paned = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        main_paned.pack(fill=tk.BOTH, expand=True, padx=8, pady=(8, 4))

        left_frame = ttk.Frame(main_paned, padding=8)
        right_frame = ttk.Frame(main_paned, padding=8)
        main_paned.add(left_frame, weight=45)
        main_paned.add(right_frame, weight=55)

        self._build_left_panel(left_frame)
        self._build_right_panel(right_frame)

        # Bottom status bar
        status_frame = ttk.Frame(self.root, relief=tk.SUNKEN, padding=(8, 4))
        status_frame.pack(fill=tk.X, side=tk.BOTTOM)
        ttk.Label(
            status_frame,
            textvariable=self.status_bar_var,
            anchor=tk.W,
        ).pack(fill=tk.X)

    def _build_left_panel(self, parent: ttk.Frame) -> None:
        # Engine & Connection Config
        cfg_box = ttk.LabelFrame(parent, text="AI Engine Configuration", padding=8)
        cfg_box.pack(fill=tk.X, pady=(0, 8))
        cfg_box.columnconfigure(1, weight=1)

        ttk.Label(cfg_box, text="Engine Mode:").grid(
            row=0, column=0, sticky=tk.W, pady=3, padx=(0, 6)
        )
        self.engine_combo = ttk.Combobox(
            cfg_box,
            textvariable=self.engine_var,
            values=[ENGINE_LOCAL, ENGINE_CLOUD],
            state="readonly",
        )
        self.engine_combo.grid(row=0, column=1, columnspan=2, sticky=tk.EW, pady=3)
        self.engine_combo.bind("<<ComboboxSelected>>", lambda _e: self._on_engine_change())

        # Dynamic credential/endpoint row (Server URL for Local, API Key for Cloud)
        self.endpoint_label = ttk.Label(cfg_box, text="Server URL:")
        self.endpoint_label.grid(row=1, column=0, sticky=tk.W, pady=3, padx=(0, 6))

        self.server_url_entry = ttk.Entry(cfg_box, textvariable=self.server_url_var)
        self.api_key_entry = ttk.Entry(
            cfg_box, textvariable=self.api_key_var, show="*"
        )

        # Test connection button + status
        conn_row = ttk.Frame(cfg_box)
        conn_row.grid(row=2, column=0, columnspan=3, sticky=tk.EW, pady=(4, 4))
        self.test_conn_btn = ttk.Button(
            conn_row, text="Test Connection", command=self._test_connection
        )
        self.test_conn_btn.pack(side=tk.LEFT)
        self.conn_status_label = tk.Label(
            conn_row,
            textvariable=self.conn_status_var,
            fg="#555555",
            anchor=tk.W,
            padx=8,
        )
        self.conn_status_label.pack(side=tk.LEFT, fill=tk.X, expand=True)

        ttk.Label(cfg_box, text="Model Name:").grid(
            row=3, column=0, sticky=tk.W, pady=3, padx=(0, 6)
        )
        ttk.Entry(cfg_box, textvariable=self.model_var).grid(
            row=3, column=1, columnspan=2, sticky=tk.EW, pady=3
        )

        ttk.Label(cfg_box, text="Plugin/Project Slug:").grid(
            row=4, column=0, sticky=tk.W, pady=3, padx=(0, 6)
        )
        ttk.Entry(cfg_box, textvariable=self.slug_var).grid(
            row=4, column=1, columnspan=2, sticky=tk.EW, pady=3
        )

        # System Rulebook
        rule_box = ttk.LabelFrame(parent, text="System Rulebook", padding=6)
        rule_box.pack(fill=tk.BOTH, expand=True, pady=(0, 8))
        self.rulebook_text = self._create_scrolled_text(
            rule_box, height=9, font=("Consolas", 9)
        )
        self.rulebook_text.insert("1.0", DEFAULT_RULEBOOK.strip())

        # User Prompt
        prompt_box = ttk.LabelFrame(parent, text="What should we build?", padding=6)
        prompt_box.pack(fill=tk.BOTH, expand=True, pady=(0, 8))
        self.prompt_text = self._create_scrolled_text(
            prompt_box, height=7, font=("Segoe UI", 10)
        )
        self.prompt_text.insert(
            "1.0",
            "Build a clean WordPress plugin with an admin settings page, shortcode output, and proper security checks.",
        )

        # Action Buttons Row
        action_row = ttk.Frame(parent)
        action_row.pack(fill=tk.X, pady=(0, 8))
        self.generate_btn = ttk.Button(
            action_row, text="Generate Files", command=self._start_generation
        )
        self.generate_btn.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))

        self.export_zip_btn = ttk.Button(
            action_row, text="Export .ZIP", command=self._export_zip
        )
        self.export_zip_btn.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(4, 0))

        # Built-in GitHub Sync Bar
        git_box = ttk.LabelFrame(
            parent, text=f"GitHub Sync ({GITHUB_ACCOUNT_URL})", padding=6
        )
        git_box.pack(fill=tk.X)

        self.pull_btn = ttk.Button(
            git_box, text="Pull from GitHub", command=self._github_pull
        )
        self.pull_btn.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))

        self.push_btn = ttk.Button(
            git_box, text="Push to GitHub", command=self._github_push
        )
        self.push_btn.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(4, 0))

    def _build_right_panel(self, parent: ttk.Frame) -> None:
        toolbar = ttk.LabelFrame(parent, text="Code Viewer & Editor", padding=6)
        toolbar.pack(fill=tk.X, pady=(0, 6))

        ttk.Label(toolbar, text="File:").pack(side=tk.LEFT, padx=(0, 6))
        self.file_combo = ttk.Combobox(
            toolbar,
            textvariable=self.active_file_var,
            state="readonly",
            width=36,
        )
        self.file_combo.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))
        self.file_combo.bind("<<ComboboxSelected>>", lambda _e: self._on_file_selected())

        ttk.Button(
            toolbar, text="Copy Active File", command=self._copy_active_file
        ).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(
            toolbar, text="Save All to Folder", command=self._save_all_to_folder
        ).pack(side=tk.LEFT)

        editor_frame = ttk.Frame(parent)
        editor_frame.pack(fill=tk.BOTH, expand=True)

        self.code_editor = tk.Text(
            editor_frame,
            wrap=tk.NONE,
            font=("Consolas", 10),
            undo=True,
            bg="#1e1e1e",
            fg="#d4d4d4",
            insertbackground="#ffffff",
            selectbackground="#264f78",
            padx=8,
            pady=8,
        )
        y_scroll = ttk.Scrollbar(
            editor_frame, orient=tk.VERTICAL, command=self.code_editor.yview
        )
        x_scroll = ttk.Scrollbar(
            editor_frame, orient=tk.HORIZONTAL, command=self.code_editor.xview
        )
        self.code_editor.configure(
            yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set
        )

        self.code_editor.grid(row=0, column=0, sticky=tk.NSEW)
        y_scroll.grid(row=0, column=1, sticky=tk.NS)
        x_scroll.grid(row=1, column=0, sticky=tk.EW)
        editor_frame.rowconfigure(0, weight=1)
        editor_frame.columnconfigure(0, weight=1)

        self.code_editor.insert(
            "1.0",
            "// Generated files will appear here.\n"
            "// Select a file from the dropdown above to inspect or edit before exporting.\n",
        )

    def _create_scrolled_text(
        self, parent: ttk.Widget, height: int, font: tuple[str, int]
    ) -> tk.Text:
        container = ttk.Frame(parent)
        container.pack(fill=tk.BOTH, expand=True)
        txt = tk.Text(container, height=height, wrap=tk.WORD, font=font, undo=True)
        scroll = ttk.Scrollbar(container, orient=tk.VERTICAL, command=txt.yview)
        txt.configure(yscrollcommand=scroll.set)
        txt.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        return txt

    def _on_engine_change(self) -> None:
        mode = self.engine_var.get()
        self.server_url_entry.grid_forget()
        self.api_key_entry.grid_forget()

        if mode == ENGINE_LOCAL:
            self.endpoint_label.configure(text="Server URL:")
            self.server_url_entry.grid(
                row=1, column=1, columnspan=2, sticky=tk.EW, pady=3
            )
            if not self.server_url_var.get().strip():
                self.server_url_var.set(DEFAULT_LOCAL_URL)
            if (
                not self.model_var.get().strip()
                or self.model_var.get().strip() == DEFAULT_CLOUD_MODEL
            ):
                self.model_var.set(DEFAULT_LOCAL_MODEL)
        else:
            self.endpoint_label.configure(text="API Key:")
            self.api_key_entry.grid(
                row=1, column=1, columnspan=2, sticky=tk.EW, pady=3
            )
            if (
                not self.model_var.get().strip()
                or self.model_var.get().strip() == DEFAULT_LOCAL_MODEL
            ):
                self.model_var.set(DEFAULT_CLOUD_MODEL)

        self._set_conn_status("Not tested", "#555555")

    def _set_conn_status(self, text: str, color: str) -> None:
        self.conn_status_var.set(text)
        self.conn_status_label.configure(fg=color)

    def _set_status_bar(self, text: str) -> None:
        self.status_bar_var.set(text)

    def _set_busy(self, busy: bool, message: str | None = None) -> None:
        self.is_busy = busy
        state = tk.DISABLED if busy else tk.NORMAL
        self.generate_btn.configure(state=state)
        self.test_conn_btn.configure(state=state)
        if message:
            self._set_status_bar(message)

    def _test_connection(self) -> None:
        mode = self.engine_var.get()
        local_url = self.server_url_var.get().strip()
        api_key = self.api_key_var.get().strip()

        if mode == ENGINE_LOCAL and not local_url:
            self._set_conn_status("Enter a Server URL", "#b91c1c")
            return
        if mode == ENGINE_CLOUD and not api_key:
            self._set_conn_status("Enter a Google AI Studio API Key", "#b91c1c")
            return

        self._set_conn_status("Testing...", "#b45309")
        self.test_conn_btn.configure(state=tk.DISABLED)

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
                        msg = f"Connected: KoboldCpp ready{model_hint}"
                        self.root.after(0, lambda: self._set_conn_status(msg, "#15803d"))
                    else:
                        self.root.after(
                            0,
                            lambda: self._set_conn_status(
                                f"HTTP {status_code} from server", "#b91c1c"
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
                            lambda: self._set_conn_status(
                                "Connected: Google AI Studio API ready", "#15803d"
                            ),
                        )
                    else:
                        self.root.after(
                            0,
                            lambda: self._set_conn_status(
                                f"Cloud HTTP {status_code}", "#b91c1c"
                            ),
                        )
            except urllib.error.HTTPError as exc:
                detail = exc.read().decode("utf-8", errors="replace")[:160]
                self.root.after(
                    0,
                    lambda: self._set_conn_status(
                        f"Failed (HTTP {exc.code}): {detail or exc.reason}", "#b91c1c"
                    ),
                )
            except Exception as exc:
                self.root.after(
                    0,
                    lambda: self._set_conn_status(f"Failed: {exc}", "#b91c1c"),
                )
            finally:
                self.root.after(
                    0, lambda: self.test_conn_btn.configure(state=tk.NORMAL)
                )

        threading.Thread(target=worker, daemon=True).start()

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
                messagebox.showwarning(
                    "Missing API Key",
                    "Please enter your Google AI Studio API Key.",
                )
                return
            model = model or DEFAULT_CLOUD_MODEL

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

        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.2,
        }

        self._set_busy(True, f"Generating files via {mode} ({model})...")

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
                    lambda: self._on_generation_success(parsed_files, used_fallback),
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
        self, files_list: list[dict[str, str]], used_fallback: bool
    ) -> None:
        self._set_busy(False)
        self.generated_files = {item["path"]: item["content"] for item in files_list}
        self.current_file_path = None
        paths = list(self.generated_files.keys())
        self.file_combo["values"] = paths
        if paths:
            self.active_file_var.set(paths[0])
            self._load_file_into_editor(paths[0])

        if used_fallback:
            self._set_status_bar(
                "Generation finished (non-JSON output saved to raw-output.txt)"
            )
            messagebox.showinfo(
                "Raw Output Saved",
                "The model did not return valid JSON, so the raw output was placed in raw-output.txt.",
            )
        else:
            self._set_status_bar(
                f"Generated {len(paths)} file(s) for '{self.slug_var.get()}'."
            )

    def _on_generation_error(self, error_message: str) -> None:
        self._set_busy(False, f"Generation failed: {error_message[:120]}")
        messagebox.showerror("Generation Error", error_message)

    def _sync_current_editor_to_store(self) -> None:
        if self.current_file_path and self.current_file_path in self.generated_files:
            # Remove trailing single newline added by tk.Text("end-1c")
            self.generated_files[self.current_file_path] = self.code_editor.get(
                "1.0", "end-1c"
            )

    def _load_file_into_editor(self, path: str) -> None:
        self.current_file_path = path
        self.code_editor.delete("1.0", tk.END)
        self.code_editor.insert("1.0", self.generated_files.get(path, ""))

    def _on_file_selected(self) -> None:
        self._sync_current_editor_to_store()
        selected = self.active_file_var.get()
        if selected in self.generated_files:
            self._load_file_into_editor(selected)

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
            self._set_status_bar(f"Saved {len(self.generated_files)} file(s) to {project_dir}")
            messagebox.showinfo("Saved", f"All files saved to:\n{project_dir}")
        except Exception as exc:
            messagebox.showerror("Save Error", f"Failed to save files:\n{exc}")

    def _export_zip(self) -> None:
        self._sync_current_editor_to_store()
        if not self.generated_files:
            messagebox.showinfo("Nothing to Export", "Generate files first before exporting.")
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
            self._set_status_bar(f"Exported ZIP archive: {zip_path}")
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
                if code_push != 0 and not needs_init and "no upstream branch" in out_push.lower():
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
        if returncode == 0:
            self._set_status_bar(f"{title} succeeded: {summary}")
            messagebox.showinfo(title, output or "Completed successfully.")
        else:
            self._set_status_bar(f"{title} failed (exit {returncode})")
            messagebox.showerror(title, output or f"Git exited with code {returncode}.")


def main() -> None:
    root = tk.Tk()
    AIPluginBuilderApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
