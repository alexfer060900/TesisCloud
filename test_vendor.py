import sys
import os

# Agregar vendor directory al path
vendor_dir = os.path.join(os.path.dirname(__file__), 'backend', 'vendor')
sys.path.insert(0, vendor_dir)

print(f"Vendor directory: {vendor_dir}")
print(f"Python path entries related to vendor: {[p for p in sys.path if 'vendor' in p]}")

# Test 1: pyannote pipeline
print("\n--- Test 1: pyannote pipeline ---")
try:
    from pyannote.audio.core.pipeline import Pipeline
    print("✓ pyannote.audio.core.pipeline.Pipeline importado exitosamente")
    # Verificar que el parche está aplicado revisando la firma
    import inspect
    sig = inspect.signature(Pipeline.from_pretrained)
    params = list(sig.parameters.keys())
    print(f"  Parámetros: {params}")
    has_token = 'token' in params
    has_use_auth = 'use_auth_token' in params
    print(f"  Tiene 'token': {has_token}")
    print(f"  Tiene 'use_auth_token': {has_use_auth}")
    if has_token:
        print("✓ Parche use_auth_token -> token aplicado correctamente")
except ImportError as e:
    print(f"✗ Error importando pyannote pipeline: {e}")
except Exception as e:
    print(f"✗ Error inesperado: {type(e).__name__}: {e}")

# Test 2: pyannote model
print("\n--- Test 2: pyannote model ---")
try:
    from pyannote.audio.core.model import BaseModel
    print("✓ pyannote.audio.core.model.BaseModel importado exitosamente")
except ImportError as e:
    print(f"✗ Error importando pyannote model: {e}")
except Exception as e:
    print(f"✗ Error inesperado: {type(e).__name__}: {e}")

# Test 3: speechbrain k2_fsa
print("\n--- Test 3: speechbrain k2_fsa ---")
try:
    from speechbrain.integrations.k2_fsa import k2_fsa
    print("✓ speechbrain.integrations.k2_fsa importado exitosamente")
except ImportError as e:
    print(f"✗ Error importando speechbrain k2_fsa: {e}")
except Exception as e:
    print(f"✗ Error inesperado: {type(e).__name__}: {e}")

# Test 4: speechbrain importutils
print("\n--- Test 4: speechbrain importutils ---")
try:
    from speechbrain.utils import importutils
    print("✓ speechbrain.utils.importutils importado exitosamente")
except ImportError as e:
    print(f"✗ Error importando speechbrain importutils: {e}")
except Exception as e:
    print(f"✗ Error inesperado: {type(e).__name__}: {e}")

print("\n--- Fin de pruebas ---")