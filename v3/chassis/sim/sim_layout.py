"""Which layout a sim process runs on: v3, the drawn design, unless told v2.

    python chassis/sim/tilt-table.py                    # v3
    python chassis/sim/tilt-table.py --layout v2        # v2, on its snapshot
    ORBIBOT_SIM_LAYOUT=v2 python chassis/sim/tilt-table.py

A process holds one layout, chosen once and before params.py is imported:
--layout on the command line, else the variable ORBIBOT_SIM_LAYOUT, else v3.
v2 is frozen, so choosing it calls paths.freeze("v2"): the process reads v2's
snapshot and out/v2/sim/. v3 reads the live files and out/v3/sim/.

sim_model.py chooses as it is imported, so a script that imports it, or
sim_run, before it parses its own arguments needs nothing more. The flag is
taken out of sys.argv, so the script's own parser never sees it, and the
choice is put in the variable, so a process the script starts runs on the
same layout. freecadcmd does not hand a script its arguments, so the export
is told by the variable alone.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths

LAYOUTS = ("v2", "v3")
DEFAULT = "v3"
FLAG = "--layout"
VARIABLE = "ORBIBOT_SIM_LAYOUT"

_chosen = None


def _take_flag(argv):
    """The value --layout gives in argv, the last if it is given twice, with
    every one taken out of argv; None if it is not there."""
    value, kept, args = None, argv[:1], iter(argv[1:])
    for arg in args:
        if arg == FLAG:
            value = next(args, None)
            if value is None:
                raise SystemExit("%s needs a layout: %s" % (FLAG, " or ".join(LAYOUTS)))
        elif arg.startswith(FLAG + "="):
            value = arg[len(FLAG) + 1:]
        else:
            kept.append(arg)
    argv[:] = kept
    return value


def choose():
    """This process's layout: chosen the first time, the same ever after."""
    global _chosen
    if _chosen is not None:
        return _chosen
    # Read live before a v2 freeze, a module would mix the two layouts.
    live = [m for m in paths.SNAPSHOT_MODULES if m in sys.modules]
    if live:
        raise RuntimeError("the sim's layout is chosen before params.py is read,"
                           " and %s was imported first" % ", ".join(live))
    layout = _take_flag(sys.argv) or os.environ.get(VARIABLE) or DEFAULT
    if layout not in LAYOUTS:
        raise SystemExit("no sim layout %r: %s or %s takes %s"
                         % (layout, FLAG, VARIABLE, " or ".join(LAYOUTS)))
    if layout == "v2":
        paths.freeze("v2")
    elif paths.frozen() is not None:
        raise RuntimeError("the sim's %s reads the live files, and this process"
                           " froze to %s" % (layout, paths.frozen()))
    os.environ[VARIABLE] = layout
    _chosen = layout
    return layout
