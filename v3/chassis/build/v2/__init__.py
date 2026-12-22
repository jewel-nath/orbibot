"""v2's part modules, one per family of parts.

build/build-layout-v2.py imports them and builds the model. Each module draws
its parts from params.py and returns them as (name, shape, kg) in the order
the assembly adds them, where kg is the literal a part carries when the mass
rule in part_mass.py has none for it. No module adds to a document, applies
the mass rule or prints: the assembly does all three, so a part cannot be
drawn one way and weighed another.

v2 is frozen, so the params.py these read is v2's snapshot of it: `import
params` finds build/v2/frozen/params.py only in a process that called
paths.freeze("v2") first. Anywhere else it would quietly read the live file,
so importing this package there is refused. See build/v2/README.md.
"""
import paths

if paths.frozen() != "v2":
    raise ImportError('build/v2 reads v2\'s snapshot: call paths.freeze("v2") '
                      "before importing it")
