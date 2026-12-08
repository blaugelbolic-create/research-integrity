# SPDX-License-Identifier: AGPL-3.0-or-later
"""Research Integrity Engine: explicit, bounded evidence reasoning."""
__version__ = "0.2.0"
from .core import analyze, regression, plan, compare_observations, review

from .integrity import guarded_review, source_audit
