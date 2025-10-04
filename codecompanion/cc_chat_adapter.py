from codecompanion.chat_router import parse_and_execute
from importlib import import_module
import os, sys

def chat_once(text: str) -> str:
    backend = os.getenv("CC_CHAT_BACKEND", "local").lower()
    if backend in {"provider", "cloud"}:
        # Try orchestrator gateway first, then any provider-backed function you expose.
        try:
            gw = import_module("codecompanion.orchestrator_gateway")
            if hasattr(gw, "run_task"):
                if os.getenv("CC_TRACE","0").lower() in {"1","true","yes"}:
                    print("[CC_TRACE] cc_chat_adapter.chat_once -> orchestrator_gateway.run_task", file=sys.stderr)
                res = gw.run_task(text)
                msg = getattr(res, "message_md", None) or str(res)
                patch = getattr(res, "patch_unified", None)
                if patch:
                    from codecompanion.chat_router import _write_artifact
                    p = _write_artifact("PATCH.diff", patch)
                    msg += f"\n\n> Saved orchestrator patch to `{p}`. Use /apply to apply."
                return msg
        except Exception as e:
            return f"### Provider error\n\n{e}"
    # Local default
    if os.getenv("CC_TRACE","0").lower() in {"1","true","yes"}:
        print("[CC_TRACE] cc_chat_adapter.chat_once -> chat_router.parse_and_execute", file=sys.stderr)
    return parse_and_execute(text)