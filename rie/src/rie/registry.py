# SPDX-License-Identifier: AGPL-3.0-or-later
import json
from importlib.resources import files
def registry():
    return json.loads(files("rie").joinpath("research_registry.json").read_text(encoding="utf-8"))
