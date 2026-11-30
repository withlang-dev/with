from __future__ import annotations
import re
import shutil
import subprocess
import sublime
from LSP.plugin import LspPlugin, OnPreStartContext, PluginStartError

TESTED_VERSION = (0, 17)

class LspWith(LspPlugin):

    @classmethod
    def on_pre_start_async(cls, context: OnPreStartContext) -> None:
        # Zero-config: automatically find 'with' in the system PATH
        binary = shutil.which("with")
        if not binary:
            raise PluginStartError(
                "LSP-with: the `with` binary was not found on your system PATH.\n"
                "Please install the With toolchain to use this package.")
        
        context.variables.update({"with_binary": binary})

        # Version handshake: warn on mismatch, never fail silently.
        try:
            out = subprocess.run([binary, "--version"],
                                 capture_output=True, text=True, timeout=10).stdout
        except Exception as ex:
            raise PluginStartError("LSP-with: `{} --version` failed: {}".format(binary, ex))
            
        m = re.search(r"(\d+)\.(\d+)\.(\d+)", out)
        if not m:
            raise PluginStartError("LSP-with: unparseable version output: " + out.strip())
            
        if (int(m[1]), int(m[2])) != TESTED_VERSION:
            msg = "LSP-with: driving With {} (tested against {}.{}) - features may differ".format(
                m[0], TESTED_VERSION[0], TESTED_VERSION[1])
            sublime.set_timeout(lambda: sublime.status_message(msg))
            print(msg)

        if context.workspace_folders:
            context.working_directory = context.workspace_folders[0].path

def plugin_loaded() -> None:
    LspWith.register()

def plugin_unloaded() -> None:
    LspWith.unregister()
