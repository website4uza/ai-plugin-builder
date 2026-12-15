================================================================================
AI Plugin & App Builder (Unlimited Local + Free Cloud)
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


USING THE DESKTOP APP
---------------------
1. Engine Mode:
   - Local Offline - KoboldCpp (No Caps):
     Defaults to http://localhost:5001/v1 (unlimited offline generation).
   - Google AI Studio (Free Cloud API):
     Defaults to https://generativelanguage.googleapis.com/v1beta/openai/chat/completions
     and model gemini-2.5-flash. Enter your Google AI Studio API Key.
2. Click "Test Connection" to confirm the local server or cloud API responds.
3. Set your Plugin/Project Slug (e.g., my-custom-plugin) and adjust the
   System Rulebook if needed (pre-filled with WordPress security best practices:
   ABSPATH, capability checks, nonces, sanitization, escaping).
4. Describe what to build under "What should we build?" and click "Generate Files".
5. Review or edit any generated file in the right-hand Code Viewer & Editor,
   copy individual files, save all files to a folder, or click "Export .ZIP"
   to package everything cleanly inside <slug>/.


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
