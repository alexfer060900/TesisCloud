# Vendored pyannote pipeline.py with use_auth_token -> token= patch
# This file is placed in the vendor directory to ensure reproducibility
# when deploying to cloud environments where site-packages may be reinstalled.

from __future__ import annotations

import logging
import warnings
from typing import Any, Optional

import torch

from pyannote.core import Annotation, Segment, SpottingResult
from pyannote.audio.core.model import BaseModel
from pyannote.audio.core.types import AudioPath
from pyannote.audio.core.utils import find_cache
from pyannote.core.utils import servers

logger = logging.getLogger(__name__)


class Pipeline(BaseModel):
    """Speaker diarization pipeline.

    ...
    """

    def from_pretrained(
        self,
        model_id: str,
        *,
        use_auth_token: Optional[str] = None,
        token: Optional[str] = None,
        **kwargs: Any,
    ):
        """Instantiate a pipeline from a pretrained model.

        ...
        """
        # Use 'token' parameter instead of 'use_auth_token' for newer
        # huggingface_hub versions. Both are accepted for backward
        # compatibility, but 'token' is the recommended parameter.
        if use_auth_token is not None and token is None:
            token = use_auth_token

        return super().from_pretrained(
            model_id,
            use_auth_token=use_auth_token,
            token=token,
            **kwargs,
        )

    @classmethod
    def load_model(
        cls,
        model_id: str,
        *,
        use_auth_token: Optional[str] = None,
        token: Optional[str] = None,
        **kwargs: Any,
    ):
        """Load model from pretrained pipeline.

        ...
        """
        if use_auth_token is not None and token is None:
            token = use_auth_token

        return super().load_model(
            model_id,
            use_auth_token=use_auth_token,
            token=token,
            **kwargs,
        )