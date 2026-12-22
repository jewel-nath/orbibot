# The test that settles the preload ceiling, and why a short pull is not it

`python chassis/studies/insert-test.py`

[shell-fixing.md](shell-fixing.md) put a ceiling on every PETG joint above the
skirt: an insert strips before the bolt is tight, so the joint lives at
roughly a quarter of proof. [validation-plan.md](../../docs/validation-plan.md)
asks for **one insert to be pulled out of one printed boss**. This designs
that test — and designing it turned up two things that change what the test
should be, plus two the parent study missed.

⚠️ **Nothing here is a measurement.** Every figure is a *prediction* of what a
test would find, and the point of the test is that a prediction is not
evidence.

## 1. The ceiling is three assumptions deep

| input | value | comes from |
|---|---|---|
| PETG tensile strength | 45 MPa | **assumed**, low end of 45–53 |
| insert length | 5.7–12.7 mm | typical part, **not chosen** |
| nut factor K | 0.20 | **assumed**, dry steel |
| sustained stress | 15 MPa | **assumed** |

| bolt | holds | torque | of proof |
|---|---:|---:|---:|
| M3 | 697 N | 0.42 N·m | 24 % |
| M4 | 1321 N | 1.06 N·m | 26 % |
| M5 | 1937 N | 1.94 N·m | 24 % |
| M6 | 2447 N | 2.94 N·m | 21 % |

🔑 A **pull** test measures past the first two. Only a **torque** test measures
past all three — because the builder's number *is* a torque, and converting a
measured force into one needs K again.

## 2. The coupon, and the decision it forces

No part in the model has a boss for an insert or a sleeve, so the coupon's is
**assumed**: **2.0×** the insert's outside diameter, the usual rule for a
heat-set insert in a printed boss, with 2 mm left under a blind insert.

| bolt | insert od | length | boss od | boss deep |
|---:|---:|---:|---:|---:|
| M3 | 4.6 | 5.7 | 9.2 | 7.7 |
| M4 | 6.0 | 8.1 | 12.0 | 10.1 |
| M5 | 7.1 | 9.5 | 14.2 | 11.5 |
| M6 | 8.2 | 12.7 | 16.4 | 14.7 |

🔴 **The boss is the test's first problem.** No shell in this model has one.
The coupon cannot be cut from the robot — it has to be *designed*, and that
design is a decision nobody has made. So the test either **fixes** a boss size
or measures one the robot may not end up using.

**Print it in the orientation the real part is printed in.** A shell wall
stands up, so its layers are horizontal and the insert goes in sideways; a
coupon printed flat has its layers the other way round and is a different
test. **5 samples** per configuration — enough to see scatter, not enough to
set a design allowable. All of one size in **one** print job if the sizes are
being compared, **separate** jobs if job-to-job variation is the question; one
print cannot answer both.

## 3. Test A — tighten to failure

Bolt into the insert, wind it up until something gives, record the torque and
**which thing gave**: the insert spun, the insert pulled, the boss split, or
the head sank in. ⚠️ Four modes, and the arithmetic predicts only two.

| bolt | predicted | tool band |
|---|---:|---|
| M3 | 0.42 N·m | precision driver |
| M4 | 1.06 N·m | precision driver |
| M5 | 1.94 N·m | precision driver |
| M6 | 2.94 N·m | outside it |

A workshop torque wrench starts near 5 N·m and **cannot set any of these**. A
precision driver covers 0.1–2.0 N·m and 3 of the 4 sizes land inside it — so
the tool is the cheap part of this test, but it is not the tool most people
already own.

## 4. Test B — pull it straight out

This is the leg that checks the **arithmetic**, because what shell-fixing
computed is an axial force. The boss sits in a hole in a plate, the load goes
on the bolt, the plate holds the boss's shoulder.

| bolt | force | hung mass | on a 10:1 lever |
|---|---:|---:|---:|
| M3 | 697 N | 71.1 kg | 7.1 kg |
| M4 | 1321 N | 134.7 kg | 13.5 kg |
| M5 | 1937 N | 197.5 kg | 19.7 kg |
| M6 | 2447 N | 249.5 kg | 24.9 kg |

Hanging the mass is honest and needs no calibration — it is also **71 kg at
the smallest size** and out of reach at the largest. A lever divides it by its
ratio and costs a plank, a pivot and a measurement of the two arms.

⚠️ Driving the bolt with test A's torque driver is easier still and
**reintroduces K**, which is one of the things being measured — so that is the
one method which cannot close this.

## 5. 🔴 And neither of them measures creep

`mast-foot-fixing.py` carries `PETG_CREEP` = **15 MPa**, what a printed part
may sit under for years. The same von Mises factor this repo uses for a yield
gives **8.65 MPa** of sustained shear against **25.96** at first tightening.

| bolt | first hour | years | of proof | N·m |
|---|---:|---:|---:|---:|
| M3 | 697 N | **232 N** | 8.0 % | 0.14 |
| M4 | 1321 N | **440 N** | 8.6 % | 0.35 |
| M5 | 1937 N | **646 N** | 7.8 % | 0.65 |
| M6 | 2447 N | **816 N** | 7.0 % | 0.98 |

🔴 **Sustained is 0.33 of short-term**, so the ceiling is nearer **8 %** of
proof than the 24 % shell-fixing printed — **and a five-minute pull cannot see
it.** Test C is the same coupon under a constant load for as long as there is
patience for, measuring how far the bolt relaxes. It is the cheapest test on
this page in money and the only expensive one in time.

⚠️ This is an assumption laid on an assumption: an assumed sustained stress
carried through an assumed shear factor. It says the effect is large enough to
go and look. It does not say how large.

## 6. What the low preload does and does not cost

shell-fixing counted bolts for a 515 N shove **on friction**. Redone at the
sustained preload, beside the other way a bolted joint takes shear — the shank
**bearing** on the hole, which needs no preload at all:

| bolt | on friction | on bearing | which wins |
|---|---:|---:|---|
| M3 | 12 bolts | 2 bolts | bearing |
| M4 | 6 bolts | 2 bolts | bearing |
| M5 | 4 bolts | 1 bolt | bearing |
| M6 | 4 bolts | 1 bolt | bearing |

🔑 **Friction is not the mechanism here, at any size.** It wants up to 12 bolts
where bearing wants 2, and **bearing does not decay**. That is the standard
answer for a plastic joint, and shell-fixing's friction count read worse than
the joint really is.

What the preload is still *for* is **tension** — prying lifts the plate off —
and keeping the joint from rattling. Neither of those goes away.

## 7. 🔑 And the option that would make all three tests moot

The tilt fork met this exact problem and did **not** reduce its preload.
`params.FORK_SLEEVE` is an 8 × 4.5 × 12 6061 tube through the fork's plate:
bolt head and washer on the sleeve, sleeve on metal, **PETG beside the load
path instead of in it**. Same proportions at the other sizes, at each bolt's
*full* preload:

| bolt | sleeve od | area | stress | vs 6061 yield |
|---|---:|---:|---:|---:|
| M3 | 6.0 | 19 mm² | 106 MPa | 2.59× |
| M4 | 8.0 | 34 mm² | 104 MPa | 2.66× |
| M5 | 10.0 | 55 mm² | 105 MPa | 2.62× |
| M6 | 12.0 | 79 mm² | 103 MPa | 2.67× |

✅ A sleeve carries a **full** preload at every size, so the ceiling, the creep
and all three tests stop applying to any joint that gets one.

⚠️ **It is not free.** It needs access to **both sides** to fit a nut, and it
puts a fastener head on the outside of a shell whose appearance
[ADR-0002](../../docs/adr/0002-warm-simple-exterior.md) approved. A blind
insert keeps the surface clean and costs the preload; a sleeve keeps the
preload and costs the surface. **That is an owner's choice between two things
this study can price and cannot rank.**

## 8. The owner took the sleeve

`decisions.py`, [ADR-0007](../../docs/adr/0007-sleeved-petg-joints-printed-yoke.md):
the scheme is a **6061 sleeve**. For every joint that gets one, §1's ceiling,
§5's creep and **tests A, B and C all stop applying** — the clamp path is
metal and the plastic carries no preload.

🔴 **That is not all of them.** A joint that only *locates* a part — a
sensor cover, say — takes an **M3 heat-set insert**
instead ([ADR-0015](../../docs/adr/0015-petg-fixings-by-what-they-carry.md)),
because a sleeve and a nut there buy a preload nothing asks for. Everything
above governs those joints, and their **0.2 N·m** torque is provisional until
this coupon, so the test is **narrowed, not retired**: the M3 insert, with its
creep leg, instead of a sweep over sizes.

⚠️ And the tests do not disappear even where the sleeve wins. Test C measured
a joint **relaxing**; a sleeved joint cannot relax, because the metal carries
the preload. But the plastic still **bears the bolt in shear** — and nothing
here or anywhere else in this repo has tested PETG in bearing under a steel
shank.

## What this does not do

- **It runs no test.** Every figure is a prediction. Nothing here is a
  measured result.
- It selects no insert, no bolt, no boss and no scheme. The coupon's boss is
  **assumed** at 2.0× the insert, not taken from a part anyone has bought —
  redraw it around the real one.
- **No temperature, and that is the gap most likely to matter.**
  [skirt-thermal.md](skirt-thermal.md) bounds the inside at **51–69 °C**
  with the lid sealing the top, and puts it at **60 °C** with the top open,
  by the stack alone through the 74 cm² its wells leave at the top of the
  axle's slot — a case neither built, since the lid is on, nor chosen, since
  [ADR-0014](../../docs/adr/0014-filtered-intake-fan.md)'s fan blows in. Each
  is one lumped air temperature, not the boss's own, against a PETG softening
  point of 80; the script imports those figures from `skirt-thermal.py`
  rather than typing them. Strength and creep both fall
  long before softening. Every figure here is at room temperature, no test
  above changes that, and a warm coupon is a different test from a cold one.
- No vibration, no thermal cycling, no repeated assembly. An insert that
  survives one tightening may not survive five.
