"""Shared optional NumPy layout for numerical model inference and training."""
from dataclasses import fields
from math import prod
import numpy as np

from .action_codec import ACTION_SPACE_SIZE
from .observation_codec import EncodedObservation,SHAPES

FLAT_FIELDS=tuple(f.name for f in fields(EncodedObservation) if f.name!="action_mask")
FLAT_OBSERVATION_SIZE=sum(prod(SHAPES[name]) for name in FLAT_FIELDS)
FLAT_OFFSETS={}
_offset=0
for _name in FLAT_FIELDS:
    _size=prod(SHAPES[_name])
    FLAT_OFFSETS[_name]=(_offset,_offset+_size)
    _offset+=_size


def as_arrays(encoded):
    """Flatten numeric features in documented schema order, keeping the mask."""
    vector=np.concatenate([np.asarray(getattr(encoded,name),dtype=np.int32).reshape(-1) for name in FLAT_FIELDS])
    return {"observation":vector,"action_mask":np.asarray(encoded.action_mask,dtype=np.int8)}
