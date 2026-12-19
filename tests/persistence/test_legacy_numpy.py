import pickle

import numpy as np


def test_load_numpy_1_scalar() -> None:
    # Serialized with NumPy 1.26.2, not with the current NumPy version.
    # The module path in the pickle must remain numpy.core.multiarray.
    payload = (
        b"\x80\x04\x95i\x00\x00\x00\x00\x00\x00\x00"
        b"\x8c\x15numpy.core.multiarray\x94\x8c\x06scalar\x94\x93\x94"
        b"\x8c\x05numpy\x94\x8c\x05dtype\x94\x93\x94\x8c\x02f8\x94"
        b"\x89\x88\x87\x94R\x94(K\x03\x8c\x01<\x94NNNJ\xff\xff\xff\xff"
        b"J\xff\xff\xff\xffK\x00t\x94bC\x08\x00\x00\x00\x00\x00@E@\x94\x86\x94R\x94."
    )
    value = pickle.loads(payload)
    assert isinstance(value, np.float64)
    assert value == 42.5
