# Printing — on the owner's P2S, and what to settle before a part is kept

Every printed part is printed on the owner's own **Bambu Lab P2S**
([ADR-0028](docs/adr/0028-every-printed-part-on-the-owners-p2s.md)):
selected, not bought. Its published specification gives a **256 × 256 × 256
mm** build volume, a 0.4 mm hardened-steel nozzle to 300 °C, a bed to
110 °C, and an enclosed chamber that is not actively heated. Confirm these on
the delivered machine. PETG is the process, not proof that every structural
part is safe.

Print from v3 only, and only from its print outputs, the
[chassis plan](chassis/design-plan.md)'s Phase 7: nothing is printed from
v1's or v2's layout. Each printed part must fit
the machine's actual usable bed with process margins;
[print-plan.md](chassis/studies/print-plan.md) holds every part to the
bed. A printed PETG clearance fit is designed to 0.2 mm per side. Metal
parts go to a fiber-laser service, not engaged, and the motor's
torque-reaction mounts stay metal.

Before a part is printed for keeps, settle: the filament's brand and its
data, the nozzle and layer settings, the wall and infill plan, each part's
orientation, the dimensional tolerances the machine holds, how inserts are
set, and the coupons that test them. The print plan prints the tilt fork
solid, and the two rear guards at 30 % infill, deck 2's rule, since they only
locate. Accept a structural part by its load path and its test, not by its
infill percentage alone.
