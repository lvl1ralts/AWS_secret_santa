"""santa_engine: valid, fair Secret Santa draws with minimal dropout repair.

Pure Python, standard library only. No AWS code lives here.
"""

from .feasibility import check
from .model import Certificate, DrawResult, InfeasibleError, Problem, RepairResult
from .repair import add_member, remove_member
from .sampling import draw
from .verify import verify_certificate, verify_draw

__all__ = [
    "Certificate",
    "DrawResult",
    "InfeasibleError",
    "Problem",
    "RepairResult",
    "add_member",
    "check",
    "draw",
    "remove_member",
    "verify_certificate",
    "verify_draw",
]
