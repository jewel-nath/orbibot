"""v3's part modules, one per family of parts.

build/build-layout-v3.py imports them and builds the model. Each module draws
its parts from params.py and returns them as (name, shape, kg) in the order
the assembly adds them, where kg is the literal a part carries when the mass
rule in part_mass.py has none for it. No module adds to a document, applies
the mass rule or prints: the assembly does all three, so a part cannot be
drawn one way and weighed another.

They read the live params.py, so importing them in a process frozen to an
earlier layout is refused: there `import params` finds that layout's
snapshot. v2's modules, which these began as, are frozen in build/v2/.
"""
import paths

if paths.frozen() is not None:
    raise ImportError("build/v3 reads the live files, and this process froze "
                      "to %s" % paths.frozen())
