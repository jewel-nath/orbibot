"""Regression checks for source-aware build recording, the sim's recordings,
the figure reading the guards share and the rules each guard holds a
document to; no CAD is rebuilt, no sim test is run and no recording of the
repo is written."""

import ast
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location(
    "record_build", Path(__file__).with_name("record-build.py"))
rec = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rec)


class CitationTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(rec.paths.WORKSPACE)
        self.source = ("build", "build-layout")
        self.cache = {("studies", "regen"): ("energy 28.7 J", 0)}

    def claims(self, text, value, before="", name="probe.md"):
        path = self.root / name
        with patch.object(rec.io, "open", return_value=io.StringIO(text)):
            return rec.quoted_in(value, [os.fspath(path)], self.source,
                                 self.cache, before)

    def test_identifiers_and_coordinates(self):
        self.assertFalse(self.claims("CANopen CiA301 / CiA402.", 301))
        for text in ("CG 301 mm.", "CG 301mm.", "CG Z301."):
            self.assertTrue(self.claims(text, 301), text)
        self.assertTrue(self.claims("tip 28.7deg.", 28.7))

    def test_other_source_must_still_print_the_value(self):
        link = "[Regen](chassis/studies/regen.md): "
        self.assertFalse(self.claims(link + "28.7 J.", 28.7))
        self.assertTrue(self.claims(link + "28.6 J.", 28.6))
        self.cache[("studies", "regen")] = ("energy 28.7 J", 1)
        self.assertTrue(self.claims(link + "28.7 J.", 28.7))

    def test_explicit_build_source_wins(self):
        text = ("[Layout](chassis/build/build-layout.md) and "
                "[Regen](chassis/studies/regen.md): 28.7 mm.")
        self.assertTrue(self.claims(text, 28.7))

    def test_units_and_untyped_cells(self):
        before = "CG 301 mm; mass 27.0 kg; bolt tension 318 N"
        self.assertFalse(self.claims("target 27deg", 27, before))
        self.assertFalse(self.claims("seat 318 cm2", 318, before))
        self.assertTrue(self.claims("| CG | 301 |", 301, before))
        self.assertTrue(self.claims("mass 27 kg", 27, before))

    def test_exact_history_clause_does_not_hide_a_live_claim(self):
        name = "chassis/studies/print-plan.md"
        self.cache[("studies", "print-plan")] = ("change 25.5 mm", 0)
        old = "That was 3.1 mm until the earlier migration."
        self.assertFalse(self.claims(old, 3.1, name=name))
        self.assertTrue(self.claims(old + " Current CG change is 3.1 mm.",
                                    3.1, name=name))

    def test_currency_does_not_hide_another_quantity(self):
        self.assertFalse(self.claims("price $35", 35, "mass 35 kg"))
        self.assertTrue(self.claims("price $35; mass 35 kg", 35,
                                    "mass 35 kg"))


def loads(path):
    """(modules a script imports, source of each path it loads by spec)."""
    src = Path(path).read_text(encoding="utf-8")
    names, specs = set(), []
    for node in ast.walk(ast.parse(src)):
        if isinstance(node, ast.Import):
            names.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module)
        elif (isinstance(node, ast.Call)
              and getattr(node.func, "attr", "") == "spec_from_file_location"):
            specs.append(ast.get_source_segment(src, node.args[1]))
    return names, specs


class FrozenV1Tests(unittest.TestCase):
    LIVE = {"params", "part_mass", "decisions"}

    def test_v1_builds_import_only_their_snapshots(self):
        # What the scripts import, not what DEPENDS says they read.
        build, v1 = Path(rec.paths.BUILD), Path(rec.paths.V1)
        need = {"build-layout.py": {"params_v1", "part_mass_v1"},
                "build-spine.py": {"params_v1"}}
        for path in [build / n for n in need] + sorted(v1.glob("*.py")):
            names, specs = loads(path)
            self.assertFalse(names & self.LIVE, (path.name, names & self.LIVE))
            self.assertTrue(need.get(path.name, set()) <= names, path.name)
            for where in specs:
                self.assertIn("paths.V1", where, (path.name, where))

    def test_v1_reads_only_its_snapshot(self):
        for name in ("build-layout.py", "build-spine.py"):
            got = rec.inputs(name)
            self.assertIn("build/v1/params_v1.py", got, name)
            live = [k for k in got if k in ("params.py", "part_mass.py")
                    or k.startswith("studies/")]
            self.assertEqual(live, [], name)

    def test_a_run_with_no_names_leaves_v1_alone(self):
        self.assertTrue(set(rec.FROZEN).isdisjoint(rec.selected([])))
        self.assertTrue(set(rec.FROZEN).isdisjoint(rec.selected(["--record"])))
        self.assertEqual(rec.selected(["build-spine.py", "--record"]),
                         ["build-spine.py"])


def guard():
    spec = importlib.util.spec_from_file_location(
        "check_build_scripts",
        Path(__file__).with_name("check-build-scripts.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def first_line(tree, test):
    """The first line of a node the test accepts, or None."""
    lines = [n.lineno for n in ast.walk(tree) if test(n)]
    return min(lines) if lines else None


def first_read(tree):
    """The first line that imports a snapshot module or v2's part modules,
    or None."""
    snap = set(rec.paths.SNAPSHOT_MODULES)
    return first_line(tree, lambda n: (
        isinstance(n, ast.Import)
        and any(a.name.split(".")[0] in snap for a in n.names))
        or (isinstance(n, ast.ImportFrom)
            and (n.module or "").split(".")[0] in snap | {"v2"}))


def parsed(rel):
    return ast.parse((Path(rec.paths.ROOT) / rel).read_text(encoding="utf-8"))


class FrozenV2Tests(unittest.TestCase):
    # Every script that reads v2: its build, its FEAs, and the sim's chooser,
    # which freezes a sim process told v2.
    READERS = ("build/build-layout-v2.py", "build/fea-base-v2.py",
               "build/fea-skirt-v2.py", "sim/sim_layout.py")
    # The sim's model and export, which read the layout the chooser picks.
    SIM_READERS = ("sim/sim_model.py", "sim/export-sim-model.py")

    def test_v2_freezes_before_it_reads(self):
        # A snapshot module or a v2 part module imported before the freeze
        # would be the live one.
        for rel in self.READERS:
            tree = parsed(rel)
            freeze = first_line(tree, lambda n: (
                isinstance(n, ast.Call)
                and getattr(n.func, "attr", "") == "freeze"
                and [getattr(a, "value", None) for a in n.args] == ["v2"]))
            self.assertIsNotNone(freeze, rel)
            reads = first_read(tree)
            if reads is not None:
                self.assertLess(freeze, reads, rel)

    def test_the_sim_chooses_before_it_reads(self):
        # The choice is what freezes; a module read before it would be live
        # in a process told v2. SimLayoutTests runs the choice itself.
        for rel in self.SIM_READERS:
            tree = parsed(rel)
            choose = first_line(tree, lambda n: (
                isinstance(n, ast.Call)
                and getattr(n.func, "attr", "") == "choose"
                and getattr(n.func.value, "id", "") == "sim_layout"))
            self.assertIsNotNone(choose, rel)
            reads = first_read(tree)
            if reads is not None:
                self.assertLess(choose, reads, rel)

    def test_v2_reads_only_its_snapshot(self):
        for name in ("build-layout-v2.py", "fea-base-v2.py",
                     "fea-skirt-v2.py"):
            got = rec.inputs(name)
            self.assertIn("build/v2/frozen/params.py", got, name)
            live = [k for k in got
                    if k in ("params.py", "part_mass.py", "decisions.py",
                             "vendor_specs.py", "fea.py")
                    or k.startswith("studies/")]
            self.assertEqual(live, [], name)

    def test_a_run_with_no_names_leaves_v2_alone(self):
        self.assertNotIn("build-layout-v2.py", rec.selected([]))
        self.assertEqual(rec.selected(["build-layout-v2.py"]),
                         ["build-layout-v2.py"])



def fresh(code):
    """Run code in a new interpreter that has imported paths, as a build does."""
    prelude = ("import os, sys\nsys.path.insert(0, %r)\nsys.path.insert(0, %r)\n"
               "import paths\n" % (rec.paths.ROOT, rec.paths.BUILD))
    return subprocess.run([sys.executable, "-c", prelude + code],
                          capture_output=True, text=True,
                          env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))


class FreezeTests(unittest.TestCase):
    # Each in a fresh interpreter: a freeze changes the process for good.

    def test_a_frozen_process_reads_the_snapshot(self):
        done = fresh(
            "paths.freeze('v2')\npaths.freeze('v2')\n"
            "import params, decisions, part_mass, vendor_specs\n"
            "for m in (params, decisions, part_mass, vendor_specs):\n"
            "    assert m.__file__.startswith(paths.snapshot('v2')), m.__file__\n"
            "assert paths.study('drive-check.py').startswith(paths.snapshot('v2'))\n"
            "assert paths.PRINT_GEOMETRY.startswith(os.path.join(paths.OUT, 'v2'))\n"
            "for p in (paths.SIM_OUT, paths.SIM_PARTS, paths.SIM_MESHES):\n"
            "    assert p.startswith(os.path.join(paths.OUT, 'v2', 'sim')), p\n"
            "print('ok')\n")
        self.assertEqual(done.stdout.strip(), "ok", done.stderr)

    def test_the_freeze_refuses_what_would_mix(self):
        for code, why in (
                ("import params\npaths.freeze('v2')", "imported live"),
                ("paths.freeze('v2')\npaths.freeze('v3')", "frozen to 'v2'"),
                ("paths.freeze('v2')\npaths.study('tilt-yoke.py')",
                 "no copy of studies/tilt-yoke.py"),
                ("import v2", 'call paths.freeze("v2")'),
                ("paths.freeze('v2')\nimport v3", "reads the live files")):
            done = fresh(code)
            self.assertNotEqual(done.returncode, 0, code)
            self.assertIn(why, done.stderr, code)

    def test_a_snapshot_missing_a_module_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copytree(rec.paths.snapshot("v2"), tmp, dirs_exist_ok=True)
            os.remove(os.path.join(tmp, "decisions.py"))
            done = fresh("paths.snapshot = lambda version: %r\n"
                         "paths.freeze('v2')" % tmp)
        self.assertIn("no decisions.py", done.stderr)


def sim_process(code, *argv, layout=None):
    """Run code in a new interpreter as a sim script runs, sim/ on its path:
    argv is its command line, and layout ORBIBOT_SIM_LAYOUT, unset if None."""
    env = {k: v for k, v in os.environ.items() if k != "ORBIBOT_SIM_LAYOUT"}
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    if layout is not None:
        env["ORBIBOT_SIM_LAYOUT"] = layout
    prelude = "import json, os, sys\nsys.path.insert(0, %r)\n" % rec.paths.SIM
    return subprocess.run([sys.executable, "-c", prelude + code] + list(argv),
                          capture_output=True, text=True, env=env)


class SimLayoutTests(unittest.TestCase):
    # Each in a fresh interpreter, since a sim process holds one layout.
    CHOSEN = (
        "import sim_layout, paths\n"
        "layout = sim_layout.choose()\n"
        "import params\n"
        "print(json.dumps(dict(layout=layout, frozen=paths.frozen(),\n"
        "    sim=[os.path.relpath(p, paths.OUT).replace(os.sep, '/') for p in\n"
        "         (paths.SIM_OUT, paths.SIM_PARTS, paths.SIM_MESHES)],\n"
        "    params=os.path.relpath(params.__file__, paths.ROOT).replace(os.sep, '/'),\n"
        "    argv=sys.argv[1:], told=os.environ['ORBIBOT_SIM_LAYOUT'])))\n")

    def chosen(self, *argv, layout=None):
        done = sim_process(self.CHOSEN, *argv, layout=layout)
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout)

    def assertOn(self, got, layout):
        self.assertEqual(got["layout"], layout)
        self.assertEqual(got["told"], layout)
        self.assertEqual(got["sim"], [layout + "/sim", layout + "/sim/parts.json",
                                      layout + "/sim/meshes"])

    def test_v3_by_default_and_unfrozen(self):
        got = self.chosen("--view", "180")
        self.assertOn(got, "v3")
        self.assertIsNone(got["frozen"])
        self.assertEqual(got["params"], "params.py")
        self.assertEqual(got["argv"], ["--view", "180"])

    def test_v2_by_flag_or_variable_and_frozen(self):
        for argv, layout in ((("--view", "180", "--layout", "v2"), None),
                             (("--layout=v2", "--view", "180"), None),
                             (("--view", "180"), "v2")):
            got = self.chosen(*argv, layout=layout)
            self.assertOn(got, "v2")
            self.assertEqual(got["frozen"], "v2")
            self.assertEqual(got["params"], "build/v2/frozen/params.py")
            # The flag is gone before the script's own parser reads argv.
            self.assertEqual(got["argv"], ["--view", "180"], argv)

    def test_the_flag_wins_over_the_variable(self):
        self.assertOn(self.chosen("--layout", "v3", layout="v2"), "v3")

    def test_an_unknown_layout_is_refused(self):
        for argv, layout, why in ((("--layout", "v4"), None, "no sim layout 'v4'"),
                                  ((), "B", "no sim layout 'B'"),
                                  (("--view", "180", "--layout"), None,
                                   "--layout needs a layout")):
            done = sim_process(self.CHOSEN, *argv, layout=layout)
            self.assertNotEqual(done.returncode, 0, argv)
            self.assertIn(why, done.stderr, argv)

    def test_a_script_that_read_params_first_is_refused(self):
        for layout in ("v2", "v3"):
            done = sim_process("import sim_layout, params\nsim_layout.choose()",
                               layout=layout)
            self.assertNotEqual(done.returncode, 0, layout)
            self.assertIn("params was imported first", done.stderr, layout)


@unittest.skipUnless(importlib.util.find_spec("numpy"), "the sim needs numpy")
class SimModelTests(unittest.TestCase):
    # sim_model chooses as it is imported, so each runs in its own process.

    def test_v3s_model_without_its_dump_stops_and_says_why(self):
        done = sim_process(
            "import sim_model, paths\n"
            "assert sim_model.LAYOUT == 'v3'\n"
            "paths.SIM_PARTS = os.path.join(paths.OUT, 'v3', 'sim', 'none',"
            " 'parts.json')\n"
            "sim_model.dump()\n")
        self.assertEqual(done.returncode, 1, done.stderr)
        self.assertIn("no CAD dump of v3 at chassis/out/v3/sim/none/parts.json"
                      " - run export-sim-model.py with ORBIBOT_SIM_LAYOUT=v3",
                      done.stderr)

    def test_v3s_casters_and_wheels_are_the_drawn_ones(self):
        # The names and stations sim_model takes from params, against v3's
        # build, then a model built from a small dump of stand-in parts.
        done = sim_process(r"""
import numpy as np
import sim_model, paths
from sim_model import P
drawn = json.load(open(paths.PRINT_GEOMETRY))["parts"]
assert sim_model.CORNERS == ("FL", "FR"), sim_model.CORNERS
assert sorted(n for n in drawn if n.startswith("Caster")) == sorted(
    k + c for k in ("CasterSwivel_", "CasterWheel_") for c in sim_model.CORNERS)
for c in sim_model.CORNERS:
    x = drawn["CasterWheel_" + c]["x"]
    assert abs(sim_model.STEM_X[c] - P.CASTER_TRAIL - x) < 0.01, (c, x)
assert sim_model.WHEEL == ("Tyre_", "MotorCan_", "MotorCap_")
assert all(n + s in drawn for n in sim_model.WHEEL for s in "LR")
assert abs(drawn["Tyre_L"]["x"] - sim_model.AXLE_X) < 0.01

def part(at, kg=1.0):
    return {"kg": kg, "mesh": None, "rgba": None,
            "solids": [{"m": kg, "c": list(at), "I": (1e-3 * np.eye(3)).tolist()}] if kg else [],
            "bbox": [a - 1.0 for a in at] + [a + 1.0 for a in at]}

parts = {"Deck1": part((0.0, 0.0, P.DECK_Z))}
parts.update((n, part((0.0, 0.0, P.HEAD_Z))) for n in sim_model.HEAD)
for side, sy in (("L", 1), ("R", -1)):
    for n in sim_model.WHEEL:
        parts[n + side] = part((P.AXLE_X, sy * P.TRACK / 2, P.AXLE_Z), float(n == "Tyre_"))
    for tag, x, y in P.CASTER_PAIRS:
        parts["CasterWheel_" + tag + side] = part((x - P.CASTER_TRAIL, sy * y, P.CASTER_D / 2))
        parts["CasterSwivel_" + tag + side] = part((x, sy * y, P.DECK_Z - 20.0))
frames = sim_model._frames(parts)
assert frames["wheel_L"]["parts"] == ["Tyre_L", "MotorCan_L", "MotorCap_L"]
assert sorted(f for f in frames if f.startswith(("swivel_", "caster_"))) == [
    "caster_FL", "caster_FR", "swivel_FL", "swivel_FR"]
assert abs(frames["swivel_FL"]["origin"][0] - P.CASTER_F) < 1e-9
text = sim_model.xml(parts)
assert '<mujoco model="orbibot-v3">' in text
try:
    import mujoco
except ImportError:
    mujoco = None
if mujoco is not None:
    model = mujoco.MjModel.from_xml_string(text)
    assert abs(sum(model.body_mass) - sum(p["kg"] for p in parts.values())) < 1e-9
print("ok")
""")
        self.assertEqual(done.stdout.strip(), "ok", done.stderr)

    def test_v2s_model_keeps_its_six_wheels(self):
        done = sim_process(
            "import sim_model\n"
            "assert sim_model.LAYOUT == 'v2'\n"
            "assert sim_model.CORNERS == ('FL', 'FR', 'RL', 'RR')\n"
            "assert sim_model.WHEEL == ('Tyre_', 'MotorCan_')\n"
            "assert sim_model.AXLE_X == 0.0\n"
            "assert sim_model.STEM_X['RL'] == sim_model.P.CASTER_R\n"
            "print('ok')\n", "--layout", "v2")
        self.assertEqual(done.stdout.strip(), "ok", done.stderr)


class SnapshotGuardTests(unittest.TestCase):
    # On a copy of v2's snapshot, with the guard pointed at it.

    def setUp(self):
        self.g = guard()
        self.tmp = tempfile.mkdtemp()
        shutil.copytree(rec.paths.snapshot("v2"), self.tmp, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns("__pycache__"))
        self.pointed = patch.object(self.g.paths, "snapshot",
                                    return_value=self.tmp)
        self.pointed.start()

    def tearDown(self):
        self.pointed.stop()
        shutil.rmtree(self.tmp)

    def caught(self, words):
        return any(words in f for f in self.g.snapshot_faults("v2"))

    def test_the_snapshot_is_its_commit(self):
        self.assertEqual(self.g.snapshot_faults("v2"), [])

    def test_an_edit_with_its_hash_restamped_is_caught(self):
        path = os.path.join(self.tmp, "studies", "caster-stability.py")
        with open(path, encoding="utf-8", newline="") as f:
            text = f.read().replace("RAMP_SLOPE = 1 / 12.0",
                                    "RAMP_SLOPE = 1 / 11.0", 1)
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        text = re.sub(r"code_hash=[0-9a-f]{12}",
                      "code_hash=" + rec.paths.code_hash(path), text)
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        self.assertTrue(self.caught("studies/caster-stability.py differs"))

    def test_a_deleted_copy_is_caught(self):
        os.remove(os.path.join(self.tmp, "vendor_specs.py"))
        self.assertTrue(self.caught("vendor_specs.py is missing"))

    def test_an_added_file_is_caught(self):
        with open(os.path.join(self.tmp, "extra.py"), "w") as f:
            f.write("X = 1\n")
        self.assertTrue(self.caught("extra.py is no part of the snapshot"))

    def test_a_stale_fea_is_told_why(self):
        def told(name):
            return [n for n in self.g.recording_faults() if n.startswith(name)]
        self.assertIn("predates the freeze", told("fea-skirt-v2.py")[0])
        os.remove(os.path.join(self.tmp, "vendor_specs.py"))
        self.assertIn("put back what changed", told("fea-skirt-v2.py")[0])

    def test_an_edited_fea_script_is_caught(self):
        with patch.dict(self.g.FROZEN_SCRIPTS,
                        {"v2": {"fea-base-v2.py": "0" * 12}}):
            self.assertTrue(self.caught("fea-base-v2.py was edited"))


class LiveV3Tests(unittest.TestCase):
    def test_v3_reads_the_live_files(self):
        got = rec.inputs("build-layout-v3.py")
        for name in ("params.py", "part_mass.py", "decisions.py"):
            self.assertIn(name, got)
        self.assertIn("build/v3/fixings.py", got)
        self.assertFalse([k for k in got if "frozen" in k or "/v2/" in k])

    def test_v3_never_freezes(self):
        src = (Path(rec.paths.BUILD) / "build-layout-v3.py").read_text(
            encoding="utf-8")
        self.assertNotIn("paths.freeze", src)
        self.assertIn("build-layout-v3.py", rec.selected([]))

    def test_v2s_documents_are_no_claim_on_v3(self):
        self.assertTrue(rec.reads_live("build-layout-v3.py"))
        for name in ("build-layout-v2.py", "fea-skirt-v2.py", "build-spine.py"):
            self.assertFalse(rec.reads_live(name), name)
        self.assertEqual(rec.paths.frozen_doc("chassis/sim/rear-drive.md"), "v2")
        self.assertEqual(
            rec.paths.frozen_doc("chassis/build/build-layout-v2.md"), "v2")
        self.assertIsNone(
            rec.paths.frozen_doc("chassis/build/build-layout-v3.md"))


def studies_loaded(path):
    """Each study a script loads by name, as "NAME.py": by _study("NAME"),
    the helper the builds share, or by paths.study("NAME.py")."""
    out = set()
    for node in ast.walk(ast.parse(Path(path).read_text(encoding="utf-8"))):
        if not (isinstance(node, ast.Call) and node.args
                and isinstance(node.args[0], ast.Constant)
                and isinstance(node.args[0].value, str)):
            continue
        func, name = node.func, node.args[0].value
        if isinstance(func, ast.Name) and func.id == "_study":
            out.add(name + ".py")
        elif (isinstance(func, ast.Attribute) and func.attr == "study"
              and getattr(func.value, "id", "") == "paths"):
            out.add(name)
    return out


def frozen_to(path):
    """The version a script freezes to with paths.freeze("vN"), or None."""
    for node in ast.walk(ast.parse(Path(path).read_text(encoding="utf-8"))):
        if (isinstance(node, ast.Call)
                and getattr(node.func, "attr", "") == "freeze"
                and node.args and isinstance(node.args[0], ast.Constant)):
            return node.args[0].value
    return None


def unhashed_studies(depends):
    """(build script, the path DEPENDS should list) for each study a build
    loads that its recording's inputs leave out.

    A layout's assembly runs its part modules, so a study one of them loads
    is the assembly's. A frozen build loads its snapshot's copy. Direct
    loads only: whether a study a study loads in turn reaches the build's
    output is a judgement - live mast-foot-fixing reads deck-load only
    inside a function the build never calls.
    """
    build, out = Path(rec.paths.BUILD), []
    for path in sorted(build.glob("*.py")):
        loaded = studies_loaded(path)
        layout = re.match(r"build-layout-(v\d+)\.py$", path.name)
        if layout and (build / layout.group(1)).is_dir():
            for part in sorted((build / layout.group(1)).glob("*.py")):
                loaded |= studies_loaded(part)
        version = frozen_to(path)
        where = (os.path.relpath(rec.paths.snapshot(version), rec.paths.ROOT)
                 .replace("\\", "/") + "/" if version else "")
        code = depends.get(path.name, {}).get("code", ())
        out += [(path.name, where + "studies/" + name)
                for name in sorted(loaded)
                if where + "studies/" + name not in code]
    return out


class StudyInputTests(unittest.TestCase):
    # A study a build loads is code it runs. Left out of DEPENDS, it can
    # change what the build prints while the recording reads as current:
    # v3's build took PETG's strength from mast-foot-fixing for a step
    # before anything listed it.

    def test_every_study_a_build_loads_is_hashed(self):
        self.assertEqual(unhashed_studies(rec.DEPENDS), [])

    def test_a_study_left_out_is_caught(self):
        # Each (build, study) the scan finds, dropped from DEPENDS in turn.
        # fea-base-v2 is frozen, so its two loads stay and prove the scan
        # sees a load at all.
        found = [(path.name, where) for path in Path(rec.paths.BUILD).glob(
            "*.py") for where in rec.DEPENDS.get(path.name, {}).get(
                "code", ()) if "studies/" in where
            and where.rsplit("/", 1)[1] in studies_loaded(path)]
        self.assertIn(("fea-base-v2.py",
                       rec.V2_SNAPSHOT + "studies/restrained-push.py"), found)
        for name, where in found:
            depends = {k: dict(v) for k, v in rec.DEPENDS.items()}
            depends[name]["code"] = tuple(
                c for c in depends[name]["code"] if c != where)
            self.assertEqual(unhashed_studies(depends), [(name, where)],
                             (name, where))

    def test_a_frozen_build_must_hash_its_snapshots_copy(self):
        depends = {k: dict(v) for k, v in rec.DEPENDS.items()}
        depends["fea-base-v2.py"]["code"] = tuple(
            c.replace(rec.V2_SNAPSHOT, "")
            for c in depends["fea-base-v2.py"]["code"])
        self.assertIn(("fea-base-v2.py",
                       rec.V2_SNAPSHOT + "studies/mast-foot-fixing.py"),
                      unhashed_studies(depends))


class MainRunTests(unittest.TestCase):
    # main() end to end on scratch copies: the build's run, its recording
    # and the documents are stand-ins, and nothing is rebuilt.
    NAME = "build-layout-v3.py"
    WAS = "  total mass         28.4 kg\n"
    NOW = "  total mass         28.5 kg\n"

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.recording = os.path.join(self.tmp, "recording.txt")
        with open(self.recording, "w", encoding="utf-8") as f:
            f.write("# a recording\n# inputs x=y\n" + self.WAS)
        self.live = os.path.join(self.tmp, "live.md")
        self.frozen = os.path.join(self.tmp, "frozen.md")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def main(self, run, live_text, frozen_text, *flags):
        for path, text in ((self.live, live_text),
                           (self.frozen, frozen_text)):
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
        out = io.StringIO()
        with patch.object(rec, "run", return_value=run), \
                patch.object(rec, "inputs", return_value={"x": "y"}), \
                patch.object(rec, "record_path",
                             return_value=self.recording), \
                patch.object(rec, "documents",
                             return_value=[self.live, self.frozen]), \
                patch.object(rec.paths, "frozen_doc", side_effect=lambda rel: (
                    "v2" if rel.endswith("frozen.md") else None)), \
                patch("sys.stdout", out):
            code = rec.main([self.NAME] + list(flags))
        return code, out.getvalue()

    def test_a_live_build_is_no_claim_on_a_frozen_document(self):
        quote = "The robot weighs 28.4 kg.\n"
        code, out = self.main((self.NOW, None), "Nothing.\n", quote)
        self.assertEqual(code, 0, out)
        # and the same quote in a live document is still caught
        code, out = self.main((self.NOW, None), quote, "Nothing.\n")
        self.assertEqual(code, 1, out)
        self.assertIn("STALE", out)

    def test_a_failed_build_is_never_recorded(self):
        code, out = self.main((None, "raised: Exception while processing"),
                              "Nothing.\n", "Nothing.\n", "--record",
                              "--force")
        self.assertEqual(code, 1, out)
        self.assertIn("FAILED", out)
        with open(self.recording, encoding="utf-8") as f:
            self.assertIn(self.WAS, f.read())


class FailureTests(unittest.TestCase):
    def test_freecadcmd_raising_with_exit_zero_is_a_failure(self):
        err = ("Exception while processing file: chassis/build/"
               "build-layout-v3.py [a drive wheel meets Deck1]\n")
        self.assertIn("a drive wheel meets Deck1",
                      rec.failure(0, "  lid plate  2363.86 cm2\n", err))
        self.assertTrue(rec.failure(0, err, ""))

    def test_a_clean_run_and_an_exit_code(self):
        self.assertIsNone(rec.failure(0, "  objects  229 parts\n", ""))
        self.assertIn("exit 2", rec.failure(2, "", "Traceback"))


class FigureReadingTests(unittest.TestCase):
    # check-doc-figures.figures(), which every figure guard reads through,
    # and the near-miss rule it feeds.
    cdf = rec.drift.figs

    def read(self, text):
        return {(v, u) for v, u, _p in self.cdf.figures(text)}

    def test_a_range_or_a_list_carries_its_unit_back(self):
        dash = chr(0x2013)
        for text, value, unit in (
                ("from 138 to 250 mm", 138.0, "mm"),
                ("real 5-8 mm busbar ends", 5.0, "mm"),
                ("real 5" + dash + "8 mm busbar ends", 5.0, "mm"),
                ("394.8 / 418.5 mm", 394.8, "mm"),
                ("0.20 / 0.61 / 0.97 mm", 0.2, "mm"),
                ("bars at 55 and 85 mm", 55.0, "mm"),
                ("22.4, 28.5 or 40.3 kg", 22.4, "kg"),
                ("22.4, 28.5 or 40.3 kg", 28.5, "kg"),
                ("the 859 to 1197 A it breaks", 859.0, "A"),
                ("0.6 to 1.2 kN", 600.0, "N")):
            self.assertIn((value, unit), self.read(text), text)

    def test_a_name_or_a_factor_takes_no_unit(self):
        for text, figure in (
                ("ADR-0031 to 12.9 A", (31.0, "A")),
                ("[ADR-0006](0006-8s-pack.md)", (6.0, "s")),
                ("which took deck 1 to 6 mm", (1.0, "mm")),
                ("the M16 x 1.5 / 12 mm flats", (1.5, "mm")),
                ("4 x 13.5, 12 x 12.6 and 35 x 6.6", (12.6, "x")),
                ("the cap 29.98 - 0.5 mm", (29.98, "mm"))):
            self.assertNotIn(figure, self.read(text), text)
        # a figure with its own unit is read once, with that unit
        self.assertEqual(self.cdf.figures("at 285 mm to 251 mm"),
                         [(285.0, "mm", 0), (251.0, "mm", 0)])

    def test_the_low_end_of_a_range_is_held(self):
        # Before, only the figure beside the unit was read, so this passed.
        out = "  the window   12.0 to 15.9 mm\n"
        self.assertEqual(self.cdf.near_misses(out, "It is 12.0 to 15.9 mm."),
                         [])
        self.assertEqual(self.cdf.near_misses(out, "It is 12.5 to 15.9 mm."),
                         [(12.5, "mm", 12.0)])

    def test_a_small_margin_is_held_to_one_step(self):
        out = "  spare   0.9 mm\n"
        miss = self.cdf.near_misses
        self.assertEqual(miss(out, "0.9 mm to spare"), [])
        # 11 % off, past the tolerance, and one step of its last digit
        self.assertEqual(miss(out, "0.8 mm to spare"), [(0.8, "mm", 0.9)])
        # two decimals, or past the step, stay with the tolerance alone
        self.assertEqual(miss("  spare   0.95 mm\n", "0.85 mm to spare"), [])
        self.assertEqual(miss("  spare   1.5 mm\n", "1.8 mm to spare"), [])

    def test_a_coordinate_is_read_on_its_axis(self):
        self.assertEqual(self.read("pivot X 290, Y +-89, Z 124, 6 mm under"),
                         {(290.0, "X"), (89.0, "Y"), (124.0, "Z"),
                          (6.0, "mm")})
        plus_minus = chr(0x00b1)
        self.assertEqual(self.read("Y " + plus_minus + "60.2" + chr(0x2026)
                                   + "117.8"), {(60.2, "Y"), (117.8, "Y")})
        # written with its unit, it is a length too
        self.assertIn((36.5, "mm"), self.read("CG X -36.5 mm"))
        self.assertIn((36.5, "X"), self.read("CG X -36.5 mm"))
        # not a name, nor a link's target
        self.assertEqual(self.read("an XY 290 plane, the X1C, [ADR-0028]"
                                   "(0028-on-the-owners-p2s.md)"), set())

    def test_a_coordinate_is_held_to_its_axis(self):
        out = "  pivot X 290, Y +-89, Z 124\n  deck top 130.5 mm\n"
        miss = self.cdf.near_misses
        self.assertEqual(miss(out, "at X 290, Y +-89"), [])
        # 3 mm off: past 3 %, inside the 3 mm floor
        self.assertEqual(miss(out, "at X 290, Y +-86"), [(86.0, "Y", 89.0)])
        # a position is not held to a length
        self.assertEqual(miss(out, "the deck's foot at Z 131"), [])

    def test_times_is_a_ratio(self):
        self.assertEqual(self.read("3.1 to 6.5 times a head-on push"),
                         {(3.1, "x"), (6.5, "x")})

    def test_a_columns_unit_is_read_from_its_header(self):
        out = ("   aim deg   warning mm   at 5.0 m/s2\n"
               "    15.0       148.2        1.12 m/s\n"
               "  Times a head-on push it takes:\n"
               "   phi deg   mu 0.2\n"
               "    60.0       3.4\n")
        got = {(v, u) for v, u, _p in self.cdf.header_figures(out)}
        # phi's 60.0 stands under both "deg" and the ratio's title, so it
        # is read as neither
        self.assertEqual(got, {(15.0, "deg"), (148.2, "mm"), (3.4, "x")})
        miss = self.cdf.near_misses
        self.assertEqual(miss(out, "it meets the floor 148.2 mm ahead"), [])
        self.assertEqual(miss(out, "it meets the floor 152.2 mm ahead"),
                         [(152.2, "mm", 148.2)])

    def test_a_number_in_a_name_is_not_a_quote(self):
        # what the drift checks call still quoted in a document
        lines = rec.drift._lines_with
        doc = ("as [ADR-0033](0033-driver-across.md) set, the ZLLG65ASM250 "
               "motor on CiA301\n")
        for value in (33, 250, 301):
            self.assertEqual(lines(doc, value), [], value)
        doc = "the tyre at Z86.5 on M16 flats, 33 mm off, 250 N\n"
        for value in (86.5, 16, 33, 250):
            self.assertTrue(lines(doc, value), value)

    def test_a_count_is_read_with_its_noun(self):
        def counts(text):
            return [(n, noun) for _at, n, noun in self.cdf.counts(text)]
        self.assertEqual(counts("27 joints hold 161 fasteners"),
                         [(27, "joint"), (161, "fastener")])
        self.assertEqual(counts("Eight parts are held by no joint"),
                         [(8, "part")])
        self.assertEqual(counts("54 M4 holes tapped through, 16 tapped holes"),
                         [(54, "tap"), (16, "tap")])
        self.assertEqual(counts("26 mm holes in deck 1, 6061 sleeves"), [])
        self.assertEqual(counts("  joints             27 recorded\n"
                                "  plug cross joint   8 M4 x 8\n"),
                         [(27, "joint")])


def sibling(name):
    """A check by its hyphenated filename."""
    spec = importlib.util.spec_from_file_location(
        name.replace("-", "_"), Path(__file__).with_name(name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class CitedFigureTests(unittest.TestCase):
    # check-cited-figures.held() on an item and stand-in outputs.
    ccf = rec.cites
    BUILD = ("build", "build-layout-v3")
    LINK = "([build layout](chassis/build/build-layout-v3.md))"

    def printed(self, source, text):
        return self.ccf.Printed([source], text)

    def flags(self, item, *pool, counters=()):
        return [(name, value, unit) for name, value, unit, _p
                in self.ccf.held(item, list(pool), counters)[0]]

    def test_a_figure_its_link_vouches_for_is_printed(self):
        build = self.printed(self.BUILD, "  its block   printed PETG, 4.6 g "
                                         "each, 5.2 % of the deck\n")
        right = "Printed at 30 % infill, 4.6 g each, computed " + self.LINK
        self.assertEqual(self.flags(right, build), [])
        # 13 % off, past the near-miss band; and "5.2 %" vouches for no 5.2 g
        for wrong in ("5.2", "4.1"):
            item = right.replace("4.6 g", wrong + " g")
            self.assertEqual(self.flags(item, build),
                             [("build-layout-v3", float(wrong), "g")], item)

    def test_a_stack_of_links_vouches_together(self):
        hold = self.printed(("studies", "hold-downs"), "  slides at 294 g\n")
        plan = self.printed(("studies", "print-plan"), "  rule 30 %\n")
        item = ("its slide on deck 1 at 294 g ([hold-downs](chassis/studies/"
                "hold-downs.md), [print plan](chassis/studies/print-plan.md))")
        self.assertEqual(self.flags(item, hold, plan), [])

    def test_a_figure_is_held_to_the_source_its_words_name(self):
        # validation-plan.md's 1.2 mm of lead, slipped onto a clearance
        # another source prints
        stab = self.printed(("studies", "caster-stability"),
                            "  the binding margin is 1.2 mm of lead\n")
        build = self.printed(self.BUILD, "  a guard clears by 1.3 mm\n")
        item = ("[caster stability](chassis/studies/caster-stability.md) "
                "and the [build](chassis/build/build-layout-v3.md): the nose "
                "rule binds, its binding lead, which leaves it %s mm; then")
        self.assertEqual(self.flags(item % "1.2", stab, build), [])
        self.assertEqual(self.flags(item % "1.3", stab, build),
                         [("caster-stability", 1.3, "mm")])

    def test_a_count_is_held_to_the_counters(self):
        scheme = self.printed(("studies", "fastener-scheme"),
                              "  the model's joints         27, 161 fasteners\n")
        build = self.printed(self.BUILD, "  held by no joint   10 parts:\n")
        mass = self.printed(("studies", "mass-audit"), "  total 28.61 kg\n")
        item = ("The [mass audit](chassis/studies/mass-audit.md) counts "
                "%s joints and 161 fasteners. Ten parts are held by no joint.")
        self.assertEqual(self.flags(item % "27", mass,
                                    counters=[scheme, build]), [])
        self.assertEqual(self.flags(item % "28", mass,
                                    counters=[scheme, build]),
                         [("fastener-scheme", 28.0, "joint")])
        eight = (item % "27").replace("Ten", "Eight")
        self.assertEqual(self.flags(eight, mass, counters=[scheme, build]),
                         [("build-layout-v3", 8.0, "part")])

    def test_an_adr_status_line_carries_no_figure(self):
        text = ("# ADR-0099 - a probe\n\n**Status: decided by the owner, "
                "2026-10-09. Drawn at\nstep v3.7** ([ADR-0006](0006-8s-pack"
                ".md)), so its warning is 148 mm\n([cliff view](../../chassis/"
                "studies/cliff-view.md)).\n\n## Context\n\nIt is 150 mm.\n")
        self.assertEqual(self.ccf.status_figures(text), [(4, 148.0, "mm")])
        # held on the lines changed since the last commit only
        self.assertEqual(self.ccf.status_figures(text, {4, 5}),
                         [(4, 148.0, "mm")])
        self.assertEqual(self.ccf.status_figures(text, {3, 5}), [])

    def test_an_adr_is_held_where_it_changed(self):
        diff = ("@@ -5,6 +5,9 @@ text\n@@ -60 +66,2 @@ text\n"
                "@@ -72,4 +79,0 @@ text\n")
        runs = [subprocess.CompletedProcess([], 0, b"", b""),
                subprocess.CompletedProcess([], 0, diff, "")]
        with patch.object(self.ccf.subprocess, "run", side_effect=runs):
            got = self.ccf.changed_lines("docs/adr/0013-sprung-bumper-band.md")
        self.assertEqual(got, set(range(5, 14)) | {66, 67})


class HeadlineTests(unittest.TestCase):
    # check-shared-figures.headline_misses() against the live params.
    shared = sibling("check-shared-figures")

    def flags(self, text):
        return [(v, name) for v, _u, _b, name, _l in
                self.shared.headline_misses(text, self.shared.headlines())]

    def test_a_headline_is_held_beside_its_words(self):
        passage = round(self.shared.P.passage_width()[0])
        self.assertEqual(self.flags("so the robot is %d mm wide" % passage), [])
        self.assertEqual(self.flags("so the robot is %d mm wide"
                                    % (passage + 5)),
                         [(passage + 5, "passage_width()")])
        # the 600 mm target it is held under, and a length with no word
        self.assertEqual(self.flags("inside the 600 mm target, a 590 mm gap"),
                         [])
        self.assertEqual(self.flags("a cone no wider than 12 deg either side"),
                         [(12.0, "CLIFF_CONE_MAX")])
        self.assertEqual(self.flags("up to a cone 21.4 deg either side"), [])

    def test_a_list_writes_its_unit_once(self):
        warn = self.shared.P.cliff_warning
        text = ("each meets the floor %.1f mm ahead of the front contact "
                "patch, %.1f at 20 deg" % (warn(15.0), warn(20.0) + 1.0))
        self.assertEqual(self.flags(text),
                         [(round(warn(20.0) + 1.0, 1), "cliff_warning()")])


class ActiveDocumentTests(unittest.TestCase):
    # A git worktree under .claude/worktrees/ is a second copy of the repo,
    # not an active document. The rule must hold whatever glob makes of a
    # hidden folder, so the listing is handed to it.
    shared = sibling("check-shared-figures")

    def test_a_document_under_claude_is_not_read(self):
        found = [".claude/worktrees/lane/docs/current-baseline.md",
                 ".claude/rules/docs-sync.md", "docs/current-baseline.md"]
        with patch.object(self.shared.glob, "glob", return_value=found):
            docs = self.shared.documents()
        self.assertEqual(docs, ["docs/current-baseline.md"])
        # record-build.py's own listing keeps it out the same way
        found = [os.path.join(rec.paths.WORKSPACE, p) for p in found]
        with patch.object(rec.glob, "glob", return_value=found):
            docs = rec.documents()
        self.assertEqual([os.path.relpath(p, rec.paths.WORKSPACE)
                          .replace("\\", "/") for p in docs],
                         ["docs/current-baseline.md"])


class BuildDocumentTests(unittest.TestCase):
    cdf = rec.drift.figs

    def test_a_coordinate_in_prose_is_printed(self):
        out = "  each notch   the room's bottom stands at Z 109.84\n"
        doc = "the room's bottom stands at **Z %s**.\n| row | Z 1 |\n"
        self.assertEqual(list(self.cdf.unprinted_coordinates(
            out, doc % "109.84")), [])
        self.assertEqual(list(self.cdf.unprinted_coordinates(
            out, doc % "119.84")), [(1, 119.84, "Z")])


class ModelDataTests(unittest.TestCase):
    # robot-frames.json is a build output the studies read: the staleness
    # check must open it with the other two.

    def test_robot_frames_is_held_to_what_it_was_built_from(self):
        g = guard()
        self.assertIn(rec.paths.ROBOT_FRAMES, rec.paths.model_data("v3"))
        with tempfile.TemporaryDirectory() as tmp:
            files = []
            for name, inputs in (("print-geometry.json", {"a": "1"}),
                                 ("model-volumes.json", {"a": "1"}),
                                 ("robot-frames.json", {"a": "2"})):
                files.append(os.path.join(tmp, name))
                with open(files[-1], "w", encoding="utf-8") as f:
                    f.write('{"_inputs": %s}' % json.dumps(inputs))
            with patch.object(g.paths, "model_data", return_value=files):
                notes = g.data_faults("v3", {"a": "1"})
        self.assertEqual(len(notes), 1, notes)
        self.assertIn("v3/robot-frames.json was built from a different a",
                      notes[0])


class ValueHashTests(unittest.TestCase):
    # On scratch copies of params.py; the real file is only read. A route is
    # a function, so a recording must go stale when one changes even though
    # every value stays put.

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.text = (Path(rec.paths.ROOT) / "params.py").read_text(
            encoding="utf-8")
        self.loaded = 0

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def load(self, text):
        # A folder each: the hash reads the module's file, not its import.
        self.loaded += 1
        folder = os.path.join(self.tmp, str(self.loaded))
        os.mkdir(folder)
        path = os.path.join(folder, "params.py")
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        spec = importlib.util.spec_from_file_location(
            "_scratch_params_%d" % self.loaded, path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    def edited(self, old, new):
        self.assertEqual(self.text.count(old), 1, old)
        return self.text.replace(old, new)

    def route(self, mod):
        return mod.route_length(mod.motor_lead_route(1)[0])

    def test_one_more_waypoint_in_the_leads_route_is_seen(self):
        # The reviewer's case: one waypoint more moved the route by
        # millimetres and the values-only hash stayed the same.
        was = self.load(self.text)
        now = self.load(self.edited(
            "    run = [(AXLE_X, shaft, AXLE_Z),",
            "    run = [(AXLE_X, shaft + 2.0, AXLE_Z + 2.0),"
            " (AXLE_X, shaft, AXLE_Z),"))
        self.assertGreater(abs(self.route(now) - self.route(was)), 1.0)
        self.assertNotEqual(rec.paths.value_hash(now),
                            rec.paths.value_hash(was))
        # and the guard calls the build's recording stale on it
        g, read = guard(), rec._module
        with patch.object(g, "recorder", return_value=rec), \
                patch.object(rec, "_module", side_effect=lambda rel: (
                    now if rel == "params.py" else read(rel))):
            stale = [n for n in g.recording_faults()
                     if n.startswith("build-layout-v3.py")]
        self.assertTrue(stale and "params.py" in stale[0], stale)

    def test_a_comment_in_a_function_is_not_a_change(self):
        was = self.load(self.text)
        now = self.load(self.edited(
            "def motor_lead_route(sy):",
            "def motor_lead_route(sy):  # a comment changes nothing"))
        self.assertEqual(rec.paths.value_hash(now),
                         rec.paths.value_hash(was))

    def test_a_frozen_copy_keeps_the_values_only_rule(self):
        # Under build/, as v1's and v2's snapshot copies are: its recordings
        # were made under that rule, and a frozen copy is never edited.
        with patch.object(rec.paths, "BUILD", self.tmp):
            was = rec.paths.value_hash(self.load(self.text))
            now = rec.paths.value_hash(self.load(self.edited(
                "    run = [(AXLE_X, shaft, AXLE_Z),",
                "    run = [(AXLE_X, shaft + 2.0, AXLE_Z + 2.0),"
                " (AXLE_X, shaft, AXLE_Z),")))
        self.assertEqual(now, was)


class OnDemandTests(unittest.TestCase):
    def test_a_run_with_no_names_leaves_the_fea_alone(self):
        self.assertTrue(set(rec.ON_DEMAND).isdisjoint(rec.selected([])))
        self.assertEqual(rec.selected(["fea-base-v2.py"]), ["fea-base-v2.py"])

    def test_its_stale_recording_is_said_and_not_counted(self):
        g = guard()
        self.assertTrue(g.on_demand(
            "fea-base-v2.py was recorded from a different params.py"))
        self.assertFalse(g.on_demand(
            "build-layout-v2.py was recorded from a different params.py"))

    def test_the_fea_is_hashed_on_the_model_it_meshes(self):
        got = rec.inputs("fea-base-v2.py")
        self.assertIn("build/v2/frozen/params.py", got)
        self.assertIn("build/v2/drive.py", got)
        self.assertIn("build/v2/decks.py", got)
        self.assertIn("build/v2/frozen/decisions.py", got)
        self.assertNotIn("build/v2/palette.py", got)


# ---------------------------------------------------------------------------
# THE SIM'S RECORDINGS, all on scratch files: no recording of the repo is
# read or written, and no sim test runs but the stand-ins written here.

class SimScratch(unittest.TestCase):
    """A scratch chassis/ for the sim's recordings - a test, a module it
    imports and a params.py - with paths pointed at it, the model's
    fingerprint a dict the test can change, and MuJoCo 3.14.0 installed."""
    sim = sibling("sim_recordings")
    TEST = ("import helper\nprint('tips at 30.2 deg')\n")

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.root = os.path.join(self.tmp, "chassis")
        self.put("sim/tilt-table.py", self.TEST)
        self.put("sim/helper.py", "LEAN = 1.0\n")
        self.put("params.py", "TIP = 30.2\n")
        self.model = {"params.py": "a" * 12, "build/v3/drive.py": "b" * 12}
        paths_ = self.sim.paths
        self.patches = [
            patch.object(paths_, "WORKSPACE", self.tmp),
            patch.object(paths_, "ROOT", self.root),
            patch.object(paths_, "SIM", os.path.join(self.root, "sim")),
            patch.object(paths_, "OUT", os.path.join(self.root, "out")),
            patch.object(paths_, "RECORDED_SIM", os.path.join(
                self.root, "checks", "recorded", "sim")),
            patch.object(self.sim, "fingerprint",
                         side_effect=lambda layout: dict(self.model)),
            patch.object(self.sim, "installed_mujoco",
                         return_value="3.14.0")]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in reversed(self.patches):
            p.stop()
        shutil.rmtree(self.tmp)

    def put(self, rel, text):
        path = os.path.join(self.root, *rel.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(text)

    def record(self, layout="v3", output="tips at 30.2 deg\n",
               test="tilt-table"):
        keys = ("sim/tilt-table.py", "sim/helper.py", "params.py")
        self.sim.write(test, layout, output, {
            "inputs": dict((k, self.sim.hash_of(k)) for k in keys),
            "models": {layout: dict(self.model)}, "mujoco": "3.14.0"})


class SimStalenessTests(SimScratch):
    # A recording against what it was made from, with nothing run.

    def faults(self, layout="v3"):
        return self.sim.faults("tilt-table", layout)

    def test_a_fresh_recording_passes(self):
        self.record()
        self.assertEqual(self.faults(), [])
        self.assertEqual(self.sim.all_faults(), [("sim/tilt-table", [])])

    def test_no_recording_is_no_fault(self):
        self.assertEqual(self.sim.all_faults(), [])
        self.assertEqual(self.faults(), [])

    def test_a_comment_is_no_change(self):
        self.record()
        self.put("sim/helper.py", "LEAN = 1.0  # leaning\n")
        self.put("sim/tilt-table.py", "# the tilt\n" + self.TEST)
        self.assertEqual(self.faults(), [])

    def test_a_stale_script_module_or_value_fails(self):
        self.record()
        for rel, text in (
                ("sim/tilt-table.py", self.TEST.replace("30.2", "30.3")),
                ("sim/helper.py", "LEAN = 2.0\n"),
                ("params.py", "TIP = 30.3\n")):
            with open(os.path.join(self.root, *rel.split("/")),
                      encoding="utf-8", newline="") as f:
                was = f.read()
            self.put(rel, text)
            notes = self.faults()
            self.put(rel, was)
            with self.subTest(rel):
                self.assertEqual(len(notes), 1, notes)
                self.assertIn("recorded from a different %s" % rel, notes[0])
                self.assertIn("check-figure-drift.py --record sim/tilt-table",
                              notes[0])
        self.assertEqual(self.faults(), [])

    def test_a_stale_dump_fails(self):
        self.record()
        self.model["build/v3/drive.py"] = "c" * 12
        notes = self.faults()
        self.assertEqual(len(notes), 1, notes)
        self.assertIn("v3's dump made from a different build/v3/drive.py",
                      notes[0])
        self.assertIn("re-export its dump", notes[0])

    def test_a_gone_input_or_test_fails(self):
        self.record()
        os.remove(os.path.join(self.root, "sim", "helper.py"))
        self.assertIn("read sim/helper.py, which is gone", self.faults()[0])
        os.remove(os.path.join(self.root, "sim", "tilt-table.py"))
        self.assertIn("is gone - delete the recording", self.faults()[0])

    def test_a_v2_recording_must_print_the_same(self):
        self.record("v2")
        self.assertEqual(self.faults("v2"), [])
        self.put("sim/helper.py", "LEAN = 2.0\n")
        notes = self.faults("v2")
        self.assertIn("--record sim/v2/tilt-table", notes[0])
        self.assertIn("must print the same", notes[-1])

    def test_another_mujoco_fails_where_one_is_installed(self):
        self.record()
        with patch.object(self.sim, "installed_mujoco", return_value="3.15.0"):
            self.assertIn("recorded with MuJoCo 3.14.0 and this machine has "
                          "3.15.0", self.faults()[0])
        with patch.object(self.sim, "installed_mujoco", return_value=None):
            self.assertEqual(self.faults(), [])

    def test_a_recording_with_no_header_or_no_test_fails(self):
        os.makedirs(os.path.dirname(self.sim.record_path("tilt-table", "v3")))
        for test in ("tilt-table", "tilt-dance"):
            with open(self.sim.record_path(test, "v3"), "w") as f:
                f.write("tips at 30.2 deg\n")
        self.assertIn("predates the header", self.faults()[0])
        self.assertIn("no recording the recorder makes",
                      self.sim.faults("tilt-dance", "v3")[0])

    def test_names_and_the_header(self):
        self.assertEqual(self.sim.parse_name("sim/v2/rear-drive"),
                         ("rear-drive", "v2"))
        self.assertEqual(self.sim.parse_name("sim/rear-drive"),
                         ("rear-drive", "v3"))
        self.assertIsNone(self.sim.parse_name("deck-load"))
        self.assertEqual(self.sim.expand("sim/v2"), [("tilt-table", "v2")])
        self.record()
        text = Path(self.sim.record_path("tilt-table", "v3")).read_text(
            encoding="utf-8")
        self.assertEqual(self.sim.body(text), "tips at 30.2 deg\n")
        self.assertEqual(self.sim.made_from(text)["models"],
                         {"v3": self.model})
        self.assertEqual(self.sim.mask("  speed     72 x real time\n"),
                         "  speed     ~ x real time\n")


class SimRunTests(SimScratch):
    # run() on a stand-in test in the scratch chassis/, as its own process.
    # The real chooser, read by where paths keeps it before a test moves it.
    CHOOSER = os.path.join(rec.paths.SIM, "sim_layout.py")

    def setUp(self):
        super().setUp()
        self.put("sim/sim_layout.py",
                 Path(self.CHOOSER).read_text(encoding="utf-8"))
        self.put("sim/export-sim-model.py", "MADE = 1\n")
        self.put("out/v3/sim/parts.json",
                 json.dumps({"_inputs": {"params.py": "d" * 12}}))

    def test_a_run_names_every_file_it_read(self):
        self.put("sim/tilt-table.py", (
            "import json, os, sys\nimport helper\n"
            "here = os.path.dirname(os.path.abspath(__file__))\n"
            "json.load(open(os.path.join(here, '..', 'out', 'v3', 'sim',"
            " 'parts.json')))\n"
            "print('tips at 30.2 deg', sys.argv[1:],"
            " os.environ.get('ORBIBOT_SIM_LAYOUT'))\n"
            "print('  speed   72 x real time')\n"))
        with patch.dict(os.environ, {"ORBIBOT_SIM_LAYOUT": "v2"}):
            output, made = self.sim.run("tilt-table", "v3")
            self.assertEqual(output, "tips at 30.2 deg [] None\n"
                                     "  speed   ~ x real time\n", made)
            self.assertEqual(sorted(made["inputs"]), [
                "sim/export-sim-model.py", "sim/helper.py",
                "sim/tilt-table.py"])
            self.assertEqual(made["models"], {"v3": {"params.py": "d" * 12}})
            output, made = self.sim.run("tilt-table", "v2")
        self.assertTrue(output.startswith(
            "tips at 30.2 deg ['--layout', 'v2'] None\n"), output)

    def test_a_file_changed_while_it_ran_is_not_recorded(self):
        self.put("sim/tilt-table.py", (
            "import os\nimport helper\n"
            "os.utime(helper.__file__)\nprint('tips')\n"))
        output, why = self.sim.run("tilt-table", "v3")
        self.assertIsNone(output)
        self.assertIn("sim/helper.py changed while it ran", why)

    def test_a_failed_run_is_not_recorded(self):
        self.put("sim/tilt-table.py", "raise SystemExit(3)\n")
        self.assertEqual(self.sim.run("tilt-table", "v3"), (None, "exit 3: "))


class SimDriftTests(SimScratch):
    # check-figure-drift.py on the sim, its run a stand-in.
    drift = sibling("check-figure-drift")
    sim = drift.sim
    MADE = {"inputs": {}, "models": {}, "mujoco": ""}

    def main(self, *argv, output="tips at 30.2 deg\n"):
        out = io.StringIO()
        with patch.object(self.sim, "run", return_value=(output, self.MADE)), \
                patch("sys.stdout", out):
            code = self.drift.main(list(argv))
        return code, out.getvalue()

    def test_a_v2_rerecord_that_changes_is_refused_without_force(self):
        self.record("v2")
        now = "tips at 30.3 deg\n"
        code, out = self.main("--record", "sim/v2/tilt-table", output=now)
        self.assertEqual(code, 1, out)
        self.assertIn("CHANGED", out)
        self.assertIn("refusing to record over sim/v2/tilt-table", out)
        self.assertEqual(self.sim.recorded("tilt-table", "v2"),
                         "tips at 30.2 deg\n")
        code, out = self.main("--record", "--force", "sim/v2/tilt-table",
                              output=now)
        self.assertEqual(code, 0, out)
        self.assertEqual(self.sim.recorded("tilt-table", "v2"), now)

    def test_a_v2_rerecord_that_prints_the_same_says_so(self):
        self.record("v2")
        code, out = self.main("--record", "sim/v2/tilt-table")
        self.assertEqual(code, 0, out)
        self.assertIn("prints exactly what it printed", out)

    def test_a_v3_rerecord_dropping_a_quoted_figure_is_refused(self):
        self.record()
        now = "tips at 30.4 deg\n"
        for quotes, code_ in ((["v3 tips at 30.2 deg."], 1), ([], 0)):
            with patch.object(self.drift, "sim_quotes", return_value=quotes):
                code, out = self.main("--record", "sim/tilt-table", output=now)
            self.assertEqual(code, code_, out)
        self.assertEqual(self.sim.recorded("tilt-table", "v3"), now)

    def test_the_plain_pass_runs_nothing_and_fails_a_stale_recording(self):
        self.record()
        out = io.StringIO()
        with patch.object(self.sim, "run", side_effect=AssertionError), \
                patch("sys.stdout", out):
            self.assertEqual(self.drift.sim_staleness(), 0)
            self.put("sim/helper.py", "LEAN = 2.0\n")
            self.assertEqual(self.drift.sim_staleness(), 1)
        self.assertRegex(out.getvalue(), r"sim/tilt-table +STALE")
        self.assertIn("--record sim/tilt-table", out.getvalue())

    def test_an_unknown_sim_test_is_refused(self):
        code, out = self.main("sim/tilt-dance")
        self.assertEqual((code, out.strip()), (1, "no such sim test: "
                                                  "sim/tilt-dance"))


class SimCitedScratch(SimScratch):
    # check-cited-figures.check() on scratch documents and recordings.
    ccf = sibling("check-cited-figures")
    sim = ccf.sim
    TILT = ("  tips backward   paper 30.62 deg   sim 30.21 deg\n"
            "  the dump holds 251 parts\n")
    REAR = ("  at 0.2 m/s: over, nose up 8 deg\n"
            "  at 0.8 m/s: over, nose up 11 deg\n"
            "  a steady push at the head tips it at 33.6 N\n")
    B = "  B tips backward at 30.5 deg\n  B's push at the head 33.7 N\n"

    def setUp(self):
        super().setUp()
        self.put("sim/rear-drive.py", "print()\n")
        self.put("sim/overhang.py", "print()\n")
        self.patches += [patch.object(self.sim, "TESTS", {
            "tilt-table": (), "rear-drive": (), "overhang": ()}),
            patch.object(self.sim, "V2_TESTS", ("tilt-table", "rear-drive"))]
        for p in self.patches[-2:]:
            p.start()
        for test, layout, text in (("tilt-table", "v3", self.TILT),
                                   ("rear-drive", "v3", self.REAR),
                                   ("overhang", "v3", "  edge 715 mm up\n"),
                                   ("rear-drive", "v2", self.B)):
            self.sim.write(test, layout, text,
                           {"inputs": {}, "models": {}, "mujoco": ""})

    def check(self, text, doc="chassis/sim/v3-in-the-sim.md"):
        path = os.path.join(self.tmp, *doc.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        cache = dict((s, ("", 0)) for s in self.ccf.COUNTERS)
        loud, _n, _got, _t, _w, _u, _used, failed = self.ccf.check(
            doc, cache, {})
        return [(name, value, unit) for name, value, unit, _p, _i in loud], \
            failed


class SimCitedTests(SimCitedScratch):
    GOOD = (
        "# v3 in the sim\n\n"
        "- v3 tips backward at 30.21°, against the paper's 30.62°.\n"
        "- It crosses from 0.2 to 0.8 m/s, and a steady push of 33.6 N at "
        "the head tips it.\n"
        "- The dump holds 251 parts.\n"
        "- B tipped at 30.5° ([rear drive](rear-drive.md)); a review put "
        "B over at an overhang of 550 mm ([ADR-0031](../../docs/adr/"
        "0031-x.md)).\n"
        "\n"
        "| | v3 | B | difference |\n"
        "|---|---|---|---|\n"
        "| backward tip | 30.21° | 30.5° | -1.0 % |\n"
        "| push at the head | 33.6 N | 33.7 N | -0.3 % |\n")

    def slip(self, old, new):
        self.assertEqual(self.GOOD.count(old), 1, old)
        return self.check(self.GOOD.replace(old, new))[0]

    def test_every_figure_printed_passes(self):
        # 550 mm is ADR-0031's, by the link beside it, and no run's.
        self.assertEqual(self.check(self.GOOD), ([], []))

    def test_a_figure_no_v3_recording_prints_fails(self):
        self.assertEqual(self.slip("30.21°, against", "30.41°, against"),
                         [("sim (v3-in-the-sim)", 30.41, "deg")])
        # one far from anything printed too, which a near miss would not see
        self.assertEqual(self.slip("251 parts.", "251 parts, 99.9 kg."),
                         [("sim (v3-in-the-sim)", 99.9, "kg")])

    def test_each_planted_slip_is_caught(self):
        for old, new, flag in (
                ("from 0.2 to", "from 0.3 to", [(0.3, "m/s")]),
                ("251 parts", "253 parts", [(253.0, "part")]),
                ("33.6 N at", "33.6 N.m at", [(33.6, "N.m")]),
                # B's cell, and the difference worked from it
                ("| 30.21° | 30.5° |", "| 30.21° | 30.21° |",
                 [(30.21, "deg"), (-1.0, "%")]),
                ("30.5° ([rear", "30.7° ([rear", [(30.7, "deg")])):
            got = [(value, unit) for _name, value, unit in self.slip(old, new)]
            self.assertEqual(got, flag, (old, new))

    def test_what_it_cannot_see_passes(self):
        # A figure moved onto another the recordings print is no figure any
        # run prints wrong.
        self.assertEqual(self.slip("30.21°, against", "30.62°, against"),
                         [])

    def test_the_records_figures_are_held_only_once_recorded(self):
        os.remove(self.sim.record_path("rear-drive", "v2"))
        self.assertEqual(self.slip("30.5° ([rear", "30.7° ([rear"), [])
        self.assertEqual(self.slip("| 30.21° | 30.5° | -1.0 % |",
                                   "| 30.21° | 30.9° | -2.2 % |"), [])

    def test_a_cited_sim_document_without_its_recordings_fails(self):
        os.remove(self.sim.record_path("rear-drive", "v3"))
        flags, failed = self.check(self.GOOD)
        self.assertEqual(len(failed), 1, failed)
        self.assertIn("sim/rear-drive, not recorded - record "
                      "python chassis/checks/check-figure-drift.py --record "
                      "sim/rear-drive", failed[0])

    def test_a_figure_beside_a_link_to_a_sim_document_is_held(self):
        self.check(self.GOOD)
        self.put("sim/overhang.md", "# Overhang\n")
        for link in ("../chassis/sim/v3-in-the-sim.md", "../chassis/sim/"
                     "overhang.md"):
            item = ("- v3 tips backward at 30.21° and meets the edge 715 "
                    "mm up ([v3 in the sim](%s)).\n" % link)
            flags, failed = self.check(item, "docs/probe.md")
            self.assertEqual((flags, failed), ([], []), link)
            flags, _failed = self.check(item.replace("715", "725"),
                                        "docs/probe.md")
            self.assertEqual([(v, u) for _n, v, u in flags], [(725.0, "mm")])

    def test_the_sim_document_is_read_once_it_is_written(self):
        sim_doc = "chassis/sim/v3-in-the-sim.md"
        self.assertNotIn(sim_doc, self.ccf.documents())
        self.check(self.GOOD)
        self.assertIn(sim_doc, self.ccf.documents())

    def test_a_columns_header_says_whose_figures_it_holds(self):
        record = self.ccf.RECORD
        # each layout's own column, and a linked record whole
        self.assertEqual(self.ccf.columns(
            "| | v3 | B | v2 | [as recorded](rear-drive.md) | v3 against B |"),
            [None, None, (record, "rear-drive:B"), (record, "*:v2"),
             (record, "rear-drive"), "difference"])
        self.assertEqual(self.ccf.columns("| | B, [as recorded](rear-drive"
                                          ".md) |"),
                         [None, (record, "rear-drive:B")])

    def test_a_rows_label_says_whose_figures_it_holds(self):
        table = ("| layout | backward tip | push at the head |\n|---|---|---|\n"
                 "| v3 | 30.21° | 33.6 N |\n| B | %s° | 33.7 N |\n")
        self.assertEqual(self.check(table % "30.5"), ([], []))
        self.assertEqual(self.check(table % "30.21")[0],
                         [("sim/v2/rear-drive (B)", 30.21, "deg")])

    def test_links_name_their_sources(self):
        linked = self.ccf.linked
        self.assertEqual(linked("[o](overhang.md) [v](../sim/v3-in-the-sim.md"
                                "#tilt)"), {("sim", "overhang"),
                                            ("sim", "v3-in-the-sim")})
        self.assertEqual(linked("[r](rear-drive.md) [s](../studies/"
                                "deck-load.md)"), {("studies", "deck-load")})
        vouches = self.ccf._vouches
        self.assertEqual(vouches("../../chassis/sim/rear-drive.md"),
                         (self.ccf.RECORD, "rear-drive"))
        self.assertEqual(vouches("../../docs/adr/0031-x.md"), self.ccf.OTHER)
        self.assertEqual(vouches("../build/v2/README.md"), self.ccf.ELSEWHERE)


class SimDocFigureTests(SimScratch):
    # check-doc-figures.py holding overhang.md to its recording.
    cdf = sibling("check-doc-figures")

    def main(self, doc=None, recording=None):
        self.put("sim/overhang.py", "print()\n")
        if doc is not None:
            self.put("sim/overhang.md", doc)
        if recording is not None:
            self.sim.write("overhang", "v3", recording,
                           {"inputs": {}, "models": {}, "mujoco": ""})
        out = io.StringIO()
        with patch("sys.stdout", out):
            code = self.cdf.main(["sim/overhang"])
        return code, out.getvalue()

    def test_no_document_holds_nothing(self):
        code, out = self.main()
        self.assertEqual(code, 0, out)
        self.assertNotIn("overhang.md", out)

    def test_a_document_with_no_recording_fails(self):
        code, out = self.main("It goes over at 15.2 deg.\n")
        self.assertEqual(code, 1, out)
        self.assertRegex(out, r"overhang\.md +NO RECORDING - chassis/sim/"
                              r"overhang\.md is held to sim/overhang")

    def test_the_document_is_held_to_its_recording(self):
        recording = "  goes over from a pitch of 15.2 deg\n"
        code, out = self.main("It goes over at 15.2°.\n", recording)
        self.assertEqual(code, 0, out)
        code, out = self.main("It goes over at 15.8°.\n", recording)
        self.assertEqual(code, 1, out)
        self.assertRegex(out, r"overhang\.md +1 SUSPECT")


class SimSharedFigureTests(unittest.TestCase):
    # check-shared-figures.py leaves the frozen record's figures alone.
    shared = sibling("check-shared-figures")

    def flags(self, text, sim_doc=False):
        headers = self.shared._ccf.table_headers(text) if sim_doc else None
        return self.shared.near_misses(text, self.shared.pool(), headers)

    def test_the_records_mass_and_cg_are_not_held_to_todays(self):
        P = self.shared.P
        b = (round(P.ROBOT_KG * 0.97, 2), round(P.CG_MM * 1.01, 1))
        line = "B weighed %.2f kg with its CG %.1f mm up%s.\n"
        self.assertEqual(len(self.flags(line % (b + ("",)))), 2)
        link = " ([rear drive](rear-drive.md))"
        self.assertEqual(self.flags((line % (b + (link,))).replace(
            " kg", " kg" + link)), [])
        table = ("| | v3 | B |\n|---|---|---|\n"
                 "| mass, CG | %.2f kg, %.2f mm | %.2f kg, %.1f mm |\n"
                 % ((P.ROBOT_KG, P.CG_MM) + b))
        self.assertEqual(len(self.flags(table)), 2)
        self.assertEqual(self.flags(table, sim_doc=True), [])


class SimDocumentListTests(unittest.TestCase):
    # Which sim documents are frozen v2 records and which are v3's, live.
    sim = sibling("sim_recordings")

    def test_v3s_sim_documents_are_live_and_v2s_records_frozen(self):
        frozen = rec.paths.frozen_doc
        for doc in ["chassis/sim/README.md"] + [
                "chassis/sim/%s.md" % d for d in self.sim.DOCS]:
            self.assertIsNone(frozen(doc), doc)
        records = [d for d in rec.paths.FROZEN_DOCS["v2"]
                   if d.startswith("chassis/sim/")]
        self.assertEqual(sorted(d[len("chassis/sim/"):-3] for d in records),
                         sorted(t for t in self.sim.V2_TESTS
                                if t != "view-model"))

    def test_every_test_with_a_document_is_recorded(self):
        # A sim document's figures are held to its test's recording, so a
        # test the recorder does not know would leave its document unheld.
        for doc in self.sim.STUDY_DOCS:
            self.assertIn(doc, self.sim.TESTS)
        for doc in self.sim.CITED_DOCS + self.sim.STUDY_DOCS:
            self.assertIn(doc, self.sim.DOCS)


def padded_row(label, cells, width=26):
    """A row as rear-drive.py prints one: its label and each cell padded."""
    return "  %-34s%s\n" % (label, "".join("%-*s" % (width, c) for c in cells))


# v2's rear-drive recording in miniature: a row of layout names over padded
# columns, a label and a first cell that run over their columns, a block of
# one-cell rows a line names, and lines naming their layout.
LAYOUTS = (
    "Rear drive: against v2\n"
    "  B   B: drive axle at X -180\n"
    "\n"
    + padded_row("", ["v2", "A", "B"])
    + padded_row("mass", ["28.59 kg", "27.29 kg", "27.89 kg"])
    + padded_row("forward-left, casters trailing back",
                 ["42.1° (42.6°)", "42.3° (43.5°)", "43.2° (44.1°)"])
    + padded_row("least", ["32.2° backward, rear pair swung in",
                           "19.0° backward", "30.5° backward"])
    + padded_row("most the tyres stop it at", [
        "3.21 m/s², in 100 mm", "2.78 m/s², in 115 mm",
        "2.75 m/s², in 116 mm"])
    + padded_row("turning circle", ["731 mm", "876 mm", "1043 mm"])
    + padded_row("the turn's centre wanders", ["12 mm", "2 mm", "2 mm"])
    + "\n"
    + "A 20 mm step and a cable protector\n"
    + padded_row("protector, forward, 0.8 m/s", [
        "held, 18.0 N.m", "goes over, +45/-0°, 18.0 N.m",
        "over, +11/-6°, 18.0 N.m"], 38)
    + "  B with the driver capped, 10.55 N.m a motor:\n"
    + padded_row("protector, forward, 0.8 m/s",
                 ["over, +10/-12°, 10.5 N.m"], 38)
    + "\n"
    + "  B: the CG 148.3 mm ahead of the axle\n"
    + "     its nose lifts above 5.81 m/s²\n"
    + "  ASSUMED: everything\n")


class SimLayoutColumnTests(unittest.TestCase):
    # sim_recordings.layout_cells(): a recording read a layout at a time.
    sim = sibling("sim_recordings")

    def test_each_layouts_cells_and_lines_are_its_own(self):
        own, shared = self.sim.layout_cells(LAYOUTS)
        self.assertEqual(own["B"], [
            "  B   B: drive axle at X -180", "  mass  27.89 kg",
            "  forward-left, casters trailing back  43.2° (44.1°)",
            "  least  30.5° backward",
            "  most the tyres stop it at  2.75 m/s², in 116 mm",
            "  turning circle  1043 mm", "  the turn's centre wanders  2 mm",
            "  protector, forward, 0.8 m/s  over, +11/-6°, 18.0 N.m",
            "  B with the driver capped, 10.55 N.m a motor:",
            "  protector, forward, 0.8 m/s  over, +10/-12°, 10.5 N.m",
            "  B: the CG 148.3 mm ahead of the axle",
            "     its nose lifts above 5.81 m/s²"])
        # a label and a first cell run over their columns
        self.assertIn("  forward-left, casters trailing back  42.1° (42.6°)",
                      own["v2"])
        self.assertIn("  least  32.2° backward, rear pair swung in", own["v2"])
        self.assertIn("  least  19.0° backward", own["A"])
        # a title at the margin names no layout, "A 20 mm step" among them
        self.assertEqual(shared, ["Rear drive: against v2",
                                  "A 20 mm step and a cable protector",
                                  "  ASSUMED: everything"])

    def test_a_recording_of_one_layout_has_no_columns(self):
        self.assertIsNone(self.sim.layout_cells(
            "  tips    paper    sim\n  forward  40.52°  40.40°\n"))


class SimLayoutRecordTests(SimScratch):
    # record_cells() and record_output() on a scratch v2 recording.

    def test_a_layout_is_its_own_cells_and_the_shared_lines(self):
        self.sim.write("rear-drive", "v2", LAYOUTS,
                       {"inputs": {}, "models": {}, "mujoco": ""})
        got = self.sim.record_cells("rear-drive:A")
        self.assertIn("  most the tyres stop it at  2.78 m/s², in 115 mm", got)
        self.assertNotIn("  mass  27.89 kg", got)
        self.assertIn("  ASSUMED: everything", got)
        self.assertEqual(self.sim.record_cells("rear-drive"), [LAYOUTS])
        self.assertEqual(self.sim.record_output("rear-drive"), LAYOUTS)
        self.assertIsNone(self.sim.record_output("tilt-table:B"))


class SimLayoutCitedTests(SimCitedScratch):
    # check-cited-figures.check(): a figure for B held to B's own column.
    V3_REAR = ("  the hardest stop 2.85 m/s², in 112 mm\n"
               "  turning circle 1043 mm, its centre wanders 6 mm\n"
               "  each motor capped to 10.55 N.m\n")
    DOC = (
        "# v3 in the sim\n\n"
        "| | v3 | B | difference |\n|---|---|---|---|\n"
        "| the hardest the tyres stop it | 2.85 m/s², in 112 mm | "
        "2.75 m/s², in 116 mm | +3.6 % |\n"
        "| turning circle | 1043 mm | 1043 mm | none |\n"
        "| the turn's centre wanders | 6 mm | 2 mm | +4 mm |\n"
        "\n"
        "| | B, at the peak | B, held to 10.55 N·m |\n|---|---|---|\n"
        "| protector, forward, 0.8 m/s | over, +11/-6°, 18.0 N.m | "
        "over, +10/-12°, 10.5 N.m |\n"
        "\n"
        "- Past the crest the nose falls, as B's fell 12° "
        "([rear drive](rear-drive.md)).\n")

    def setUp(self):
        super().setUp()
        for test, layout, text in (("rear-drive", "v2", LAYOUTS),
                                   ("rear-drive", "v3",
                                    self.REAR + self.V3_REAR)):
            self.sim.write(test, layout, text,
                           {"inputs": {}, "models": {}, "mujoco": ""})

    def flags(self, old=None, new=None):
        text = self.DOC
        if old is not None:
            self.assertEqual(text.count(old), 1, old)
            text = text.replace(old, new)
        return [(name, value, unit) for name, value, unit
                in self.check(text)[0]]

    def test_every_cell_of_bs_column_passes(self):
        self.assertEqual(self.flags(), [])

    def test_bs_figure_written_as_as_fails(self):
        # A's 2.78 / 115 passed while B's cell was held to every column
        got = self.flags("2.75 m/s², in 116 mm | +3.6", "2.78 m/s², in 115 "
                         "mm | +2.5")
        self.assertEqual(got, [("sim/v2/rear-drive (B)", 2.78, "m/s2"),
                               ("sim/v2/rear-drive (B)", 115.0, "mm")])

    def test_a_figure_named_bs_in_prose_is_held_to_b(self):
        # A's +45 is printed bare in the whole recording
        self.assertEqual(self.flags("B's fell 12°", "B's fell 45°"),
                         [("sim/v2/rear-drive (B)", 45.0, "deg")])

    def test_a_cells_figures_are_held_to_one_cell_together(self):
        # the capped fall, written with the uncapped one: each figure is B's
        got = self.flags("over, +10/-12°, 10.5 N.m", "over, +11/-6°, 10.5 N.m")
        self.assertEqual(got, [("sim/v2/rear-drive (B)", 10.5, "N.m")])

    def test_a_difference_is_worked_from_its_row(self):
        for old, new, flag in (
                ("+3.6 %", "+9.6 %", (9.6, "%")),
                ("| none |", "| +40 % |", (40.0, "%")),
                ("+4 mm", "+5 mm", (5.0, "mm"))):
            self.assertEqual(self.flags(old, new),
                             [(self.ccf.DIFFERENCE,) + flag], (old, new))
        # at the precision it is written, and "none" for two cells the same
        self.assertEqual(self.flags("+3.6 %", "+4 %"), [])
        self.assertEqual(self.ccf.difference_flags(
            "| pulling away | stays flat | stays flat | none |",
            "| | v3 | B | difference |"), [])


class SimBodyTests(SimScratch):
    # A recording's body against the hash its header carries.

    def test_a_body_edited_by_hand_fails(self):
        self.record("v2")
        path = Path(self.sim.record_path("tilt-table", "v2"))
        path.write_text(path.read_text(encoding="utf-8").replace(
            "30.2", "30.3"), encoding="utf-8")
        notes = self.sim.faults("tilt-table", "v2")
        self.assertIn("sim/v2/tilt-table's body is not what its run printed",
                      notes[0])
        self.assertIn("must print the same", notes[-1])

    def test_a_recording_without_its_bodys_hash_fails(self):
        self.record()
        path = Path(self.sim.record_path("tilt-table", "v3"))
        text = path.read_text(encoding="utf-8")
        self.assertIn("# body %s\n" % self.sim.body_hash("tips at 30.2 deg\n"),
                      text)
        path.write_text("".join(line for line in text.splitlines(True)
                                if not line.startswith("# body")),
                        encoding="utf-8")
        self.assertIn("predates the hash of its body",
                      self.sim.faults("tilt-table", "v3")[0])


class SimInputTests(SimScratch):
    # What a run is held to: hashes by kind, and the dump's fingerprint.

    def test_a_snapshot_module_is_hashed_by_its_values(self):
        hash_of = self.sim.hash_of
        self.put("build/v2/frozen/params.py", "TIP = 30.2\n")
        was = hash_of("build/v2/frozen/params.py")
        self.put("build/v2/frozen/params.py", "# the tip\nTIP = 30.2\n")
        self.assertEqual(hash_of("build/v2/frozen/params.py"), was)
        self.put("build/v2/frozen/params.py", "TIP = 30.3\n")
        self.assertNotEqual(hash_of("build/v2/frozen/params.py"), was)

    def test_a_recording_read_is_hashed_by_its_body(self):
        hash_of = self.sim.hash_of
        self.put("checks/recorded/drive-check.txt", "# made today\nstep 8.3\n")
        was = hash_of("checks/recorded/drive-check.txt")
        self.put("checks/recorded/drive-check.txt", "# made again\nstep 8.3\n")
        self.assertEqual(hash_of("checks/recorded/drive-check.txt"), was)
        self.put("checks/recorded/drive-check.txt", "# made again\nstep 8.4\n")
        self.assertNotEqual(hash_of("checks/recorded/drive-check.txt"), was)

    def test_the_fingerprint_is_the_dumps_else_the_layouts(self):
        out = os.path.join(self.root, "out", "v3")
        for name, data in (("print-geometry.json", {"a": 1}),
                           ("model-volumes.json", {"_inputs": {"m": "1"}}),
                           ("sim/parts.json", {"_inputs": {"p": "2"}})):
            self.put("out/v3/" + name, json.dumps(data))
        files = [os.path.join(out, n) for n in (
            "print-geometry.json", "model-volumes.json", "sim/parts.json")]
        read = self.sim._fingerprint_read
        self.assertEqual(read(files), {"p": "2"})
        self.assertEqual(read(files[:2]), {"m": "1"})
        self.assertIsNone(read(files[:1]))
        # none carries one: the layout's own, from its params
        made, why = self.sim.trace_made(["3.14.0", files[0]], float("inf"))
        self.assertEqual((made["models"], why), ({"v3": self.model}, None))

    def test_a_cited_document_that_is_missing_fails(self):
        self.assertEqual(self.sim.doc_output("v3-in-the-sim"), (
            "", "chassis/sim/v3-in-the-sim.md is cited and does not exist"))


class SimQuoteTests(SimScratch):
    # check-figure-drift.sim_quotes(): what a v3 re-record is held against.
    drift = sibling("check-figure-drift")
    sim = drift.sim

    def test_the_sim_document_and_each_item_citing_it(self):
        sim_doc = "v3 tips at 30.2°.\n"
        item = ("- It tips at 30.2° ([v3 in the sim](../chassis/sim/"
                "v3-in-the-sim.md)).")
        self.put("sim/v3-in-the-sim.md", sim_doc)
        os.makedirs(os.path.join(self.tmp, "docs"))
        with open(os.path.join(self.tmp, "docs", "current-baseline.md"), "w",
                  encoding="utf-8") as f:
            f.write(item + "\n\n## Elsewhere\n\n- Nothing cited, 31 mm.\n")
        quotes = self.drift.sim_quotes("tilt-table")
        self.assertEqual(quotes[:2], [sim_doc, item])
        self.assertNotIn("- Nothing cited, 31 mm.", quotes)

    def test_a_failed_run_is_said_and_not_recorded(self):
        out = io.StringIO()
        with patch.object(self.sim, "run", return_value=(None, "exit 3: x")), \
                patch("sys.stdout", out):
            code = self.drift.main(["--record", "sim/tilt-table"])
            self.assertEqual(self.drift.main(["sim/tilt-table"]), 1)
        self.assertEqual(code, 1, out.getvalue())
        self.assertIn("SIM RUN FAILED - exit 3: x", out.getvalue())
        self.assertIn("1 sim test(s) failed and are not recorded",
                      out.getvalue())
        self.assertIsNone(self.sim.recorded("tilt-table", "v3"))


class RecordFigureTests(unittest.TestCase):
    # check-cited-figures.record_figures(): the record's figures, which
    # check-shared-figures.py does not hold to today's params.
    ccf = sibling("check-cited-figures")

    def starts(self, text, header=None):
        text = self.ccf.cdf._normalise(text)
        found = self.ccf.cdf.figures_at(text)
        return sorted(text[at:at + 4] for at in self.ccf.record_figures(
            text, found, header))

    def test_beside_a_records_link_or_in_its_column(self):
        self.assertEqual(self.starts("v3 tips at 30.2 deg; B tipped at 30.5 "
                                     "deg ([rear drive](rear-drive.md))."),
                         ["30.5"])
        self.assertEqual(self.starts("| tip | 30.2 deg | 30.5 deg |",
                                     "| | v3 | B |"), ["30.5"])
        self.assertEqual(self.starts("v3 tips at 30.2 deg."), [])


class SimDocRecordTests(SimScratch):
    # check-doc-figures.py holding v2's frozen sim records to v2's runs.
    cdf = sibling("check-doc-figures")

    def record_main(self, doc=None, recording=None):
        if doc is not None:
            self.put("sim/tilt-table.md", doc)
        if recording is not None:
            self.sim.write("tilt-table", "v2", recording,
                           {"inputs": {}, "models": {}, "mujoco": ""})
        out = io.StringIO()
        with patch("sys.stdout", out):
            code = self.cdf.main(["sim/v2/tilt-table"])
        return code, out.getvalue()

    def test_a_record_is_held_to_its_v2_recording(self):
        recording = "  backward, rear casters swung in   32.2 deg\n"
        code, out = self.record_main("v2 tips back at 32.2°.\n", recording)
        self.assertEqual(code, 0, out)
        code, out = self.record_main("v2 tips back at 33.2°.\n", recording)
        self.assertEqual(code, 1, out)
        self.assertRegex(out, r"tilt-table\.md +1 SUSPECT")

    def test_a_record_without_its_recording_fails(self):
        code, out = self.record_main("v2 tips back at 32.2°.\n")
        self.assertEqual(code, 1, out)
        self.assertIn("NO RECORDING - chassis/sim/tilt-table.md is held to "
                      "sim/v2/tilt-table, not recorded", out)


class SimGateTests(unittest.TestCase):
    # check-shared-figures.gate_misses(): the sim's gates held by their words.
    shared = sibling("check-shared-figures")
    STOP = {"stop": (("m/s2", "mm"), {2.85: 2, 112.0: 0}, r"\bhardest\b",
                     70, None)}
    TILT = {"tilt": (("deg", "s"), {38.3: 1, 32.0: 1, 0.51: 2},
                     r"\bacts? by\b", 140, 0.08)}
    CLIFF = {"cliff": (("m/s",), {0.86: 2}, r"\bends? inside\b", 60, 0.08)}

    def flags(self, text, gates):
        return [(v, u) for v, u, _b, _n, _l in
                self.shared.gate_misses(text, gates)]

    def test_the_first_figure_after_its_words_is_one_it_takes(self):
        text = ("the hardest stop is %s m/s² in %s mm against the paper's "
                "3.00 m/s².")
        self.assertEqual(self.flags(text % ("2.85", "112"), self.STOP), [])
        # moved onto another figure, or far: either is held
        self.assertEqual(self.flags(text % ("2.88", "112"), self.STOP),
                         [(2.88, "m/s2")])
        self.assertEqual(self.flags(text % ("2.85", "150"), self.STOP),
                         [(150.0, "mm")])

    def test_a_later_figure_is_held_to_a_near_miss(self):
        text = ("a braking stop must act by %s°, 0.51 s after first contact, "
                "and a release by %s°, with an ASSUMED 1.0° margin.")
        self.assertEqual(self.flags(text % ("38.3", "32.0"), self.TILT), [])
        self.assertEqual(self.flags(text % ("47.0", "32.0"), self.TILT),
                         [(47.0, "deg")])
        self.assertEqual(self.flags(text % ("38.3", "33.0"), self.TILT),
                         [(33.0, "deg")])
        # history between the words and the figure is not held
        self.assertEqual(self.flags("it had to act by, it was, 47.0°.",
                                    self.TILT), [])

    def test_a_cell_under_its_words_is_held(self):
        table = ("| casters | a stop ends inside it from |\n|---|---|\n"
                 "| trailing | %s m/s |\n")
        self.assertEqual(self.flags(table % "0.86", self.CLIFF), [])
        self.assertEqual(self.flags(table % "0.89", self.CLIFF),
                         [(0.89, "m/s")])

    def test_the_records_figure_is_not_held(self):
        table = ("| | v3 | B |\n|---|---|---|\n"
                 "| the hardest the tyres stop it | 2.85 m/s² | %s m/s² |\n")
        self.assertEqual(self.flags(table % "2.75", self.STOP), [])

    def test_a_gate_reads_what_its_recording_prints(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = os.path.join(tmp, "sim")
            os.makedirs(folder)
            with open(os.path.join(folder, "accel-brake.txt"), "w",
                      encoding="utf-8") as f:
                f.write("# body x\n  the sim's hardest stop from 0.80 m/s: "
                        "2.85 m/s² in 112 mm (build-layout-v3.py)\n")
            gates = {"stop": ("accel-brake", r"hardest stop from", ("mm",),
                              r"\bhardest\b", 70, None),
                     "gone": ("accel-brake", r"must act by", ("deg",),
                              r"\bact by\b", 70, None)}
            with patch.object(self.shared._ccf.sim.paths, "RECORDED_SIM",
                              folder), \
                    patch.object(self.shared, "SIM_GATES", gates):
                held, faults = self.shared.sim_gates()
        # a number in a name is none it takes
        self.assertEqual(sorted(held["stop"][1]), [0.8, 2.85, 112.0])
        self.assertEqual(len(faults), 1, faults)
        self.assertIn("gone: sim/accel-brake's recording prints no line with",
                      faults[0])


class MillisecondTests(unittest.TestCase):
    # A latency or a path budget in ms, which no unit read before.
    cdf = rec.drift.figs

    def test_a_figure_in_ms_is_read_and_held(self):
        self.assertEqual(self.cdf.figures("after 20 ms of latency, 66 ms in "
                                          "hand, in 3.0 s"),
                         [(20.0, "ms", 0), (66.0, "ms", 0), (3.0, "s", 1)])
        out = "  latency budget at 0.75 m/s   66 ms\n"
        self.assertEqual(self.cdf.near_misses(out, "a 66 ms budget"), [])
        self.assertEqual(self.cdf.near_misses(out, "a 61 ms budget"),
                         [(61.0, "ms", 66.0)])


class ListReadingTests(unittest.TestCase):
    # A unit written once after a list: a "none" may end it, and three
    # figures with commas are one.
    cdf = rec.drift.figs

    def read(self, text):
        return {(v, u) for v, u, _p in self.cdf.figures(text)}

    def test_a_list_ending_in_none_takes_its_unit(self):
        self.assertEqual(self.read("the stop path 56 / 2 / none ms of latency"),
                         {(56.0, "ms"), (2.0, "ms")})
        self.assertEqual(self.read("from 0.86 / 0.73 / 0.57 m/s"),
                         {(0.86, "m/s"), (0.73, "m/s"), (0.57, "m/s")})
        out = "  the path's budget   56 / 2 / none ms\n"
        self.assertEqual(self.cdf.near_misses(out, "56 / 2 / none ms"), [])
        self.assertEqual(self.cdf.near_misses(out, "58 / 2 / none ms"),
                         [(58.0, "ms", 56.0)])

    def test_three_figures_with_commas_are_a_list(self):
        self.assertEqual(self.read("all wheels up at 5, 10, 15 mm"),
                         {(5.0, "mm"), (10.0, "mm"), (15.0, "mm")})
        # two are two clauses as often, and a coordinate is no member
        for text, figure in (("machined 6061, 0.644 kg", (6061.0, "kg")),
                             ("v3's is 0.578, 1.8 mm of lead", (0.578, "mm")),
                             ("its underside, Z 130, and 5.97 mm at its foot",
                              (130.0, "mm"))):
            self.assertNotIn(figure, self.read(text), text)
        self.assertIn((130.0, "Z"),
                      self.read("its underside, Z 130, and 5.97 mm"))


class SimEachRecordingTests(SimCitedScratch):
    # Printed.holds(): of a document's several recordings, each answers for
    # itself whether a number is printed with no unit.
    DOC = "# v3 in the sim\n\n- At a grip of 1.2 the tyres stop it at 3.56 m/s².\n"
    TABLE = "  grip   stop\n  1.2     3.56\n"
    MADE = {"inputs": {}, "models": {}, "mujoco": ""}

    def test_another_recordings_unit_does_not_undo_a_bare_figure(self):
        self.sim.write("tilt-table", "v3", self.TILT + self.TABLE, self.MADE)
        self.sim.write("overhang", "v3", "  edge 715 mm up, over in 3.56 s\n",
                       self.MADE)
        self.assertEqual(self.check(self.DOC), ([], []))
        # but one recording printing it only with another unit still does
        self.sim.write("tilt-table", "v3", self.TILT + self.TABLE
                       + "  over in 3.56 s\n", self.MADE)
        self.assertEqual(self.check(self.DOC)[0],
                         [("sim (v3-in-the-sim)", 3.56, "m/s2")])


class SimProseTests(unittest.TestCase):
    # check-shared-figures.py reads a document held to its own recording for
    # its prose, not for the output it pastes.
    shared = sibling("check-shared-figures")
    TEXT = ("It must act by 38.3°.\n\n```text\n"
            "  a braking stop must act by 39.0°, past its balance for h 559\n"
            "    head free, 1212 mm\n```\n")
    GATES = {"tilt": (("deg",), {38.3: 1}, r"\bacts? by\b", 140, 0.08)}

    def misses(self, text):
        return [f[0] for f in self.shared.gate_misses(text, self.GATES)]

    def test_its_pasted_output_is_not_read(self):
        # each line kept, so a line's number is the same
        self.assertEqual(self.shared.prose(self.TEXT).split("\n"),
                         ["It must act by 38.3°.", "", "", "", "", ""])
        self.assertEqual(self.misses(self.TEXT), [39.0])
        self.assertEqual(self.misses(self.shared.prose(self.TEXT)), [])
        # its prose is still held
        self.assertEqual(self.misses(self.shared.prose(
            self.TEXT.replace("38.3", "47.0"))), [47.0])

    def test_only_a_document_held_to_a_recording_loses_its_blocks(self):
        self.assertIn("chassis/sim/overhang.md", self.shared.recorded_docs())
        self.assertIn("chassis/sim/rear-drive.md", self.shared.recorded_docs())
        with tempfile.TemporaryDirectory() as tmp:
            for doc in ("chassis/sim/overhang.md", "docs/current-baseline.md"):
                path = os.path.join(tmp, *doc.split("/"))
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "w", encoding="utf-8") as f:
                    f.write(self.TEXT)
            with patch.object(self.shared.paths, "WORKSPACE", tmp):
                self.assertEqual(self.shared.held_text(
                    "chassis/sim/overhang.md"), self.shared.prose(self.TEXT))
                self.assertEqual(self.shared.held_text(
                    "docs/current-baseline.md"), self.TEXT)


if __name__ == "__main__":
    unittest.main()
