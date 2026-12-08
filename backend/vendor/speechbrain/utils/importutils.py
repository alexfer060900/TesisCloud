# Vendored speechbrain importutils.py with lazy import patch
# This file is placed in the vendor directory to ensure reproducibility
# when deploying to cloud environments where site-packages may be reinstalled.

import sys
from typing import Any, Optional


def __getattr__(name: str) -> Any:
    """Lazy import of speechbrain utils.

    ...
    """
    # Avoid triggering lazy import for dunder attributes
    if name.startswith("__") and name.endswith("__"):
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

    # Import lazily to avoid circular imports and slow startup
    if name == "Alias":
        from . import alias  # type: ignore
        return Alias
    elif name == "Heartbeat":
        from . import heartbeat  # type: ignore
        return Heartbeat
    elif name == "aisquare":
        from . import aisquare  # type: ignore
        return aisquare
    elif name == "compute_tensor":
        from . import compute_tensor  # type: ignore
        return compute_tensor
    elif name == "download":
        from . import download  # type: ignore
        return download
    elif name == "evaluate":
        from . import evaluate  # type: ignore
        return evaluate
    elif name == "get_settings":
        from . import _settings  # type: ignore
        return get_settings
    elif name == "hparam":
        from . import hparam  # type: ignore
        return hparam
    elif name == "initialize":
        from . import initialize  # type: ignore
        return initialize
    elif name == "mir":
        from . import mir  # type: ignore
        return mir
    elif name == "io":
        from . import io  # type: ignore
        return io
    elif name == "optim":
        from . import optim  # type: ignore
        return optim
    elif name == "core":
        from . import core  # type: ignore
        return core
    elif name == "legacy":
        from . import legacy  # type: ignore
        return legacy
    elif name == "metrics":
        from . import metrics  # type: ignore
        return metrics
    elif name == "setup":
        from . import setup  # type: ignore
        return setup
    elif name == "print_tensor":
        from . import print_tensor  # type: ignore
        return print_tensor
    elif name == "saving":
        from . import saving  # type: ignore
        return saving
    elif name == "suchthat":
        from . import suchthat  # type: ignore
        return suchthat
    elif name == "syntax":
        from . import syntax  # type: ignore
        return syntax
    elif name == "table":
        from . import table  # type: ignore
        return table
    elif name == "tablecell":
        from . import tablecell  # type: ignore
        return tablecell
    elif name == "tempfile":
        from . import tempfile  # type: ignore
        return tempfile
    elif name == "tensor":
        from . import tensor  # type: ignore
        return tensor
    elif name == "usage":
        from . import usage  # type: ignore
        return usage
    elif name == "visualize":
        from . import visualize  # type: ignore
        return visualize
    else:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


# Explicitly defined names (not lazy)
# These are imported at module load time to avoid __getattr__ overhead
Alias = None
Heartbeat = None
aisquare = None
compute_tensor = None
download = None
evaluate = None
get_settings = None
hparam = None
initialize = None
mir = None
io = None
optim = None
core = None
legacy = None
metrics = None
setup = None
print_tensor = None
saving = None
suchthat = None
syntax = None
table = None
tablecell = None
tempfile = None
tensor = None
usage = None
visualize = None