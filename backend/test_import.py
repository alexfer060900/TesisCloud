import sys
sys.path.insert(0, '.')

from pyannote.audio.core.pipeline import Pipeline
import inspect

sig = inspect.signature(Pipeline.from_pretrained)
params = list(sig.parameters.keys())
print('Parámetros:', params)
print('Tiene token:', 'token' in params)
print('Tiene use_auth_token:', 'use_auth_token' in params)
print()
if 'token' in params and 'use_auth_token' in params:
    print('✓ Parche aplicado correctamente: ambos parámetros disponibles')
elif 'token' in params:
    print('✓ Parche aplicado: parámetro token disponible (recomendado)')
else:
    print('⚠ Revisar parche: ninguno de los parámetros esperados')