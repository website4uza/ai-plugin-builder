================================================================================
AI Plugin & App Builder (Unlimited Local + Free Cloud) v1.2.0
================================================================================

OVERVIEW
--------
This self-contained Windows application suite lets you generate multi-file
WordPress plugins and software projects locally with zero usage caps, optionally
use Google AI Studio's free cloud API, edit generated code in a built-in
editor, export ready-to-install .ZIP archives, and sync your project files
with GitHub (https://github.com/website4uza).

Tuned for:
- Windows x64, AMD FX-8120 (no AVX2) -> uses koboldcpp-oldpc.exe
- AMD Radeon RX 460 (3 GB VRAM) -> Vulkan acceleration (--usevulkan --gpulayers 20)
- Compact ~2 GB coding model -> Qwen2.5-Coder-3B-Instruct-Q4_K_M.gguf


QUICK START (DOUBLE-CLICK)
--------------------------
1. Double-click START_AI_BUILDER.bat.
2. On first run, START_AI_BUILDER.bat automatically checks for KoboldCpp and the
   GGUF coding model. If missing, it runs setup_offline_engine.py to download:
     - koboldcpp-oldpc.exe (or koboldcpp-nocuda.exe fallback)
     - models\Qwen2.5-Coder-3B-Instruct-Q4_K_M.gguf
3. KoboldCpp starts minimized in the background on port 5001 with Vulkan
   offloading (--usevulkan --gpulayers 20 --contextsize 4096 --port 5001 --skiplauncher).
4. The desktop GUI launches automatically from dist\AIPluginBuilder\AIPluginBuilder.exe
   (or falls back to ai_plugin_builder.py if the compiled .exe is removed).


USING THE DESKTOP APP (3-PANE ANTIGRAVITY STUDIO)
-------------------------------------------------
1. Left Activity Rail & Sidebar:
   - Explorer: Nested folder/file tree of all generated project files.
   - Engine Settings: Switch between Local Offline (KoboldCpp,
     http://localhost:5001/v1) and Google AI Studio (gemini-2.5-flash), set
     Server URL or masked API Key, Test Connection, Model Name, and Project Slug.
   - System Rulebook: Pre-filled with WordPress security best practices
     (ABSPATH, capability checks, nonces, sanitization, escaping).
   - GitHub Sync: One-click Pull from GitHub / Push to GitHub.
2. Center Tabbed Code Studio & Terminal:
   - Open multiple files in tabs with breadcrumb navigation, syntax
     highlighting, line numbers, Copy, Save All, and Export .ZIP (<slug>/).
   - Toggle "Terminal" in the header to inspect live generation & Git logs.
3. Right Agent Chat Pane:
   - Describe what to build (Ctrl+Enter to generate) and iterate across turns;
     click any file chip in the Agent response to jump directly to its tab.


GITHUB SYNC (https://github.com/website4uza)
--------------------------------------------
Option A: Built-in GUI Buttons
- Pull from GitHub:
  Downloads the latest changes (`git pull`) into the workspace folder.
- Push to GitHub:
  If `.git` is not yet initialized in the workspace, the app prompts for a
  repository name (default: ai-plugin-builder), links
  https://github.com/website4uza/<repo_name>.git, asks for a commit message
  (default: "Update project files"), and runs git add, commit, and push.

Option B: One-Click CLI Backup Script
- Double-click GITHUB_SYNC.bat for a numbered menu:
    [1] PULL - git pull
    [2] PUSH - stage, commit, and push
    [3] LINK - first-time setup with https://github.com/website4uza/<repo_name>.git
    [4] EXIT

Note: .gitignore automatically excludes models/, dist/, build/, __pycache__/,
*.gguf, *.exe, and *.spec so multi-gigabyte models and binaries are never
pushed to GitHub.
