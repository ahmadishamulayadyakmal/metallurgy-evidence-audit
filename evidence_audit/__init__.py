"""Cross-repository evidence auditor for the C03-C12 metallurgy case portfolio.

The auditor reads local repository files only. It never invents results: every
label is derived from text or files that exist at scan time. Network checks are
opt-in and time-limited; when they are off the label is UNVERIFIED, not PASS.
"""

from .model import PASS, FAIL, UNVERIFIED, LABELS

__version__ = "0.1.0"
__all__ = ["PASS", "FAIL", "UNVERIFIED", "LABELS", "__version__"]
