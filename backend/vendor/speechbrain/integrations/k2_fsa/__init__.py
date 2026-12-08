# Vendored speechbrain k2_fsa __init__.py with k2 ImportError patch
# This file is placed in the vendor directory to ensure reproducibility
# when deploying to cloud environments where site-packages may be reinstalled.

import sys

# Silence the k2 ImportError that occurs when k2 is not installed
# This prevents crashes during lazy imports in speechbrain
try:
    import k2
except ImportError:
    # k2 is optional; if not available, we just skip it
    k2 = None

# Re-export whatever was available (likely nothing if k2 is missing)
# This maintains backward compatibility with code that does:
#   from speechbrain.k2_fsa import some_function
if k2 is not None:
    from . import k2_fsa as k2_fsa_module
else:
    # Define minimal stubs so import doesn't fail
    class _k2_stub:
        pass
    k2_fsa = _k2_stub()