# Vendored pyannote model.py with use_auth_token -> token= patch
# This file is placed in the vendor directory to ensure reproducibility
# when deploying to cloud environments where site-packages may be reinstalled.

from __future__ import annotations

import warnings
from typing import Any, Optional, Union

from pyannote.audio.core.types import AudioPath
from pyannote.core import Annotation, Segment
from pyannote.core.utils import servers

warnings.filterwarnings("ignore", category=UserWarning, module="urllib3")

from pyannote.audio import utils as audio_utils
from pyannote.audio.core.model import BaseModel
from pyannote.audio.core.download import hf_hub_download


class BaseModel:
    """Base class for pyannote models."""

    def from_pretrained(
        self,
        *,
        use_auth_token: Optional[str] = None,
        token: Optional[str] = None,
        **kwargs: Any,
    ):
        """Instantiate a model from a pretrained checkpoint.

        ...
        """
        # Use 'token' parameter instead of 'use_auth_token' for newer
        # huggingface_hub versions. Both are accepted for backward
        # compatibility, but 'token' is the recommended parameter.
        if use_auth_token is not None and token is None:
            token = use_auth_token

        return hf_hub_download(
            *args,  # type: ignore[arg-type]
            token=token,
            **kwargs,
        )

    def load_model(self, *args, **kwargs):
        """Load model weights.

        ...
        """
        pass