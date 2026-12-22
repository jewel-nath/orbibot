# ADR-0025 — The mast cover's segments are closed sleeves, screwed through the channel into the column

**Status: accepted by the owner, 2026-09-28. In params.py and the v2 build**
(`decisions.MAST_COVER_CLOSED`, `MAST_CHANNEL_ON_COVER_SCREWS`);
[shell fixing](../../chassis/studies/shell-fixing.md) holds it. Computed, not
tested.

## Decision

| | |
|---|---|
| a segment | **one closed square sleeve**, as 04B draws it, with no seam down it |
| its fixing | **two M3 button-head screws** on its rear face, each through its piece of the cable channel, the cover's wall and a printed pad inside it, into an **M3 rivnut in the column's rear wall** |
| the channel | held by the segment's own screws; it has **no fixing of its own** |
| putting it on | before the top plug: the three segments slide down over the column's top to stand on deck 2, the plug and its cross bolts go in above them, and each segment then slides up to its place and is screwed |
| taking one off | the head, the fork and the top plug come off first |

## Why

**The plan had the channel on its own M3 inserts** (ADR-0015 names the
channel as a locating joint). Priced side by side:

| | the channel on the segment's screws | the channel on its own inserts |
|---|---|---|
| fasteners | 6 screws, 6 rivnuts | 12 screws, 6 rivnuts, 6 inserts |
| the channel's cable lane | at least 6 mm wide | pinched to 3.8 mm at each insert's boss |
| what shows | the screws' heads on the grey channel | the channel's screw heads on it, the segment's hidden under it |
| the channel off | loosens its segment | leaves the segment held |

The channel's 4 mm depth leaves no room for an insert in the cover's wall
without a boss inside the channel.

**04B calls the segments removable.** A closed sleeve cannot come off
sideways, so it goes on over the column's top, and the top plug's 100 mm
flange then stops it. A segment split front and back would come off without
the head, but it adds a seam down each side of every segment and its front
half's screws would show. No service needs a segment off: the cables run
inside the column and in the channel, which comes off from behind.

**The top plug's cross bolts stand under the top segment.** A socket head is
taller than the cover's 3.5 mm gap round the column, so those bolts take
ISO 7380 button heads, 2.2 mm high. With the segments lowered onto deck 2,
their stack's top stands 8.2 mm under the lower bolts' heads, so the bolts go
in above it.

## Consequences

- Each segment's screws stand 70 mm in from its ends, beside the channel's
  cable lane, and the lowest is 70 mm above the LiDAR band: nothing is
  fastened in the band.
- The pads inside a segment clear the column and the rivnuts' flanges by the
  printed fit, so a segment slides the column's length. Its screws draw that
  fit shut, onto the rivnuts' flanges and the column's front face.
- The screws clamp 11 mm of PETG, the channel and the cover, so their preload
  is what the plastic holds and it relaxes as the plastic creeps. Nothing in
  the joint needs it: the pads bear on the column.
- The head and its fork come off the top plug by the fork's four bolts, from
  above, without touching the cover. To reach the top plug's cross bolts, the segments' screws come out and the
  segments slide down onto deck 2, 62 to 64 mm.
