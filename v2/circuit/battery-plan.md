# ব্যাটারি — সিদ্ধান্ত, ডেটা ও সেটআপ গাইড

**সিদ্ধান্ত: 4S1P 32140 LiFePO₄ — 12.8 V, 15 Ah, 192 Wh।**
⚠️ **নতুন cell লাগতেও পারে, নাও লাগতে পারে** — পুরোনো pack কম চার্জে চলছিল,
নষ্ট হয়নি। **আগে পরীক্ষা করো** (§১)।

এই ফাইলে আছে **যা কিনতে হবে, কীভাবে জুড়তে হবে, আর কোন সংখ্যাগুলো মানতে
হবে**। Vendor-কে পাঠানোর pack brief আলাদা ফাইলে:
[battery-pack-spec.md](battery-pack-spec.md)। বোর্ডের দিকের ডিজাইন:
[board-design.md](board-design.md)।

---

## ১. ⚠️ পুরোনো pack কেন ৩০ মিনিট দেয় — এবং কেন cell সম্ভবত ঠিকই আছে

**যা ব্যবহার করা হয়েছিল:** LTE bench supply (AC in, **DC 3–24 V 5 A**),
**13 V বা 13.5 V**-এ সেট করে। Pack-এ BMS ছিল — HBJ 4S 12V 30A LiFePO₄
balance BMS।

**সমস্যাটা অতিরিক্ত চার্জ নয়, বরং উল্টো — pack কখনো পুরো চার্জই হয়নি।**

| Supply সেট | প্রতি cell | কতটুকু ভরত |
|---|---|---|
| **13.0 V** | 3.250 V | **~২০%** |
| 13.5 V | 3.375 V | ~৯৯% *(যদি current taper হওয়া পর্যন্ত অপেক্ষা করা হয়)* |
| **14.6 V ← যেটা দরকার** | **3.650 V** | **১০০%** |

### সংখ্যাটা ঠিক মিলে যায়

192 Wh-এর **২০% = 38 Wh**:

| Load | চলার কথা |
|---|---|
| ঘুরছে + PC ব্যস্ত (92.7 W) | **২৫ মিনিট** |
| সোজা চলছে (67.5 W) | ৩৪ মিনিট |

**লক্ষণ ছিল "৩০ মিনিট"।** অর্থাৎ ব্যাটারি নষ্ট হয়নি — **কখনো ভরানোই হয়নি**।

### কেন এটা চোখে পড়ে না

LiFePO₄-এর curve **অস্বাভাবিক রকম সমতল**। 3.25 V আর 3.375 V-এর মধ্যে
পার্থক্য মাত্র **0.125 V**, কিন্তু ওইটুকুতেই **২০% থেকে ৯৯%** — পুরো
ব্যাটারিটা। Multimeter-এ দুটোই "১৩ ভোল্টের মতো" দেখায়। এই সমতল curve-ই
LiFePO₄-এর সুবিধা (মোটর সমান শক্তি পায়), আর এটাই এখানে ফাঁদ।

### দ্বিতীয় কারণ — BMS-এর balancer কখনো চালুই হয়নি

Passive balance BMS **cell 3.4–3.6 V-এ পৌঁছলে** তবেই balancing শুরু করে।
13.0–13.5 V-এ cell কখনো **3.375 V**-এর উপরে ওঠেনি — তাই **HBJ BMS-এর
balancer একবারও চলেনি**। BMS লাগানো ছিল, কিন্তু তার balance করার কাজটা
করার সুযোগই পায়নি। বহু cycle পরে cell গুলো আলাদা হয়ে যায়, আর তখন সবচেয়ে
দুর্বল cell-টাই পুরো pack-কে আগে কেটে দেয়।

---

## 🟢 ভালো খবর — সম্ভবত নতুন cell কিনতে হবে না

**কম চার্জ করায় LiFePO₄-এর কোনো স্থায়ী ক্ষতি হয় না** — বরং কম ভোল্টে রাখা
cell-এর জন্য বেশি আরামদায়ক। Imbalance-ও ঠিক করা যায়। অতিরিক্ত চার্জ
(4.2 V) হলে ক্ষতি স্থায়ী হতো, কিন্তু এখানে সেটা ঘটেনি।

> **নতুন cell কেনার আগে পুরোনোগুলো পরীক্ষা করো।** ঠিক থাকলে ~2 680 ৳ বেঁচে যায়।

### পরীক্ষা ও উদ্ধারের ধাপ

1. **প্রতিটা cell আলাদা করে মাপো।** পার্থক্য 0.05 V-এর বেশি হলে drift
   হয়েছে (উপরের দ্বিতীয় কারণ)।
2. ⚠️ **Supply আসলে কত ভোল্ট দিচ্ছে multimeter দিয়ে যাচাই করো।** সস্তা
   supply-র display প্রায়ই ভুল বলে — display 13.5 দেখিয়ে আসলে 13.0 দিলে
   সেটাই পুরো ঘটনার ব্যাখ্যা।
3. **ঠিকভাবে চার্জ দাও:** supply **14.6 V**, current limit **5 A**।
   **Current 0.75 A-এর নিচে না নামা পর্যন্ত খুলবে না** — ওটাই "ভরে গেছে"-র
   আসল চিহ্ন, ভোল্টেজ নয়।
4. Cell গুলো বেশি drift করলে supply **3.65 V**-এ সেট করে **প্রতিটা cell
   আলাদা করে** চার্জ দাও। Passive balancer-এর অপেক্ষায় দিনের পর দিন বসে
   থাকার চেয়ে অনেক দ্রুত।
5. **Capacity মাপো** — একটা জানা load-এ discharge করে Wh হিসাব করো।
   ১৫০ Wh-এর উপরে এলে cell ঠিক আছে, শুধু charger-ই সমস্যা ছিল।

---

## ১.১ Charger — নতুন কিছু কিনতে হবে না

**ওই bench supply-টাই একদম ঠিক charger**, শুধু ঠিক সংখ্যায় সেট করতে হবে:

| | সেট করো |
|---|---|
| **Voltage** | **14.6 V** — 13, 13.5 বা 14.4 নয় |
| **Current limit** | **5 A** (0.33C) → ~3.8 ঘণ্টা |
| **কখন খুলবে** | current **0.75 A**-এর নিচে নামলে |

CC/CV ঠিক এভাবেই কাজ করে: প্রথমে 5 A-তে ধ্রুব current, pack 14.6 V ছুঁলে
ভোল্টেজ ধরে রেখে current কমতে থাকে। **যতক্ষণ current কমছে, ততক্ষণ চার্জ
ঢুকছে** — তাড়াতাড়ি খুলে ফেললে pack অর্ধেক ভরা থেকে যায়।

⚠️ **Bench supply ব্যবহারের সতর্কতা**

- ব্যাটারি লাগানোর **আগে** ভোল্টেজ সেট করো — চালু করার সময় কিছু supply
  overshoot করে
- Auto-cutoff নেই, তাই দিনের পর দিন লাগিয়ে রাখা যাবে না। বেশিক্ষণ রাখতে
  হলে **13.6 V float**-এ নামিয়ে দাও
- Display-কে বিশ্বাস কোরো না, **multimeter দিয়ে মেপে নাও**

> 🔴 **যে নিয়মটা মনে রাখতে হবে: 4S LiFePO₄ = 14.6 V, ব্যতিক্রম নেই।**
> 16.8 V (Li-ion) দিলে cell স্থায়ীভাবে নষ্ট। 13 V দিলে pack কখনো ভরবে না
> **এবং BMS-এর balancer চালু হবে না** — এবারের সমস্যাটা এটাই ছিল।

---

## ২. যে cell কিনতে হবে — 32140 LiFePO₄

| | Value |
|---|---|
| Chemistry | LiFePO₄ (LFP) |
| Nominal / full / cutoff | **3.2 / 3.65 / 2.5 V** |
| Capacity | 15 Ah = **48.0 Wh** প্রতি cell *(কিছু grade 15.5 Ah = 49.6 Wh)* |
| মাপ | Ø32.2 × 140.5 mm |
| ওজন | 300 g |
| Max continuous | **30 A (2C)** — দরকার 12 A, অর্থাৎ 0.8C |
| Internal resistance | DC ≤8 mΩ |
| Cycle life | **3000+** (A-grade), রোজ চার্জ দিলে ~১২ বছর |
| দাম | ~670 ৳ → 13.96 ৳/Wh |

⚠️ **3000 cycle শুধু A-grade-এর।** বাজারে "15 Ah 32140" নামে B-grade প্রচুর,
আসলে 8–10 Ah। **capacity-matched A-grade** চাও, আর ৪টা কেনার আগে একটার
capacity মেপে দেখো।

### Pack: 4S1P

| | |
|---|---|
| Cell | ৪টা, সিরিজে |
| ভোল্টেজ | **12.8 V nominal**, 14.6 full, 10.0 cutoff |
| Energy | **192 Wh** — রক্ষণশীল 15 Ah ধরে। Repo-র বাকি ডকে **198 Wh** (15.5 Ah grade); ডিজাইন 192-এর বিরুদ্ধে করাই নিরাপদ |
| ওজন | 1200 g (cell), + BMS ও তার ≈1350 g |
| মাপ | 140.5 × 128.8 × 32.2 mm — **bottom deck-এর envelope ঠিক এই মাপেই আঁকা** |

Envelope-এ ঠিক ৪টা 32140 আঁটে, একটাও বেশি নয়। ক্ষমতা বাড়াতে হলে envelope
বড় করতে হবে, cell যোগ করে নয়।

---

## ৩. কেনার তালিকা

| জিনিস | Spec | কেন এই সংখ্যা |
|---|---|---|
| **32140 cell ×4** | A-grade, capacity-matched, ≥2C | §২ — ⚠️ **পুরোনোগুলো পরীক্ষা করার আগে কিনো না**, §১ |
| **4S BMS** | **Daly ≥40 A**, smart/Bluetooth সহ | §৪ — দরকার 30 A, Daly-র rating heatsink ধরে বলা |
| **Active balancer** | 4S, **1–2 A** | §৩.১ — Daly-র নিজের passive balance খুব ধীর |
| ~~Charger~~ | **কিনতে হবে না** — হাতের LTE bench supply 14.6 V / 5 A-তে সেট করলেই হবে | §১.১ |
| **XT60** ×2 | main + charge port | DC jack এত current বইবে না |
| তার | **12 AWG** main, **14 AWG** branch | 20 A-এর জন্য |
| Fuse | 30 A main, 20 A motor branch, 10 A boost branch | §৫ |

### ৩.১ Daly BMS + আলাদা balancer — কেন দুটোই

**Daly ভালো পছন্দ**, বিশেষ করে **smart / Bluetooth** সংস্করণটা: অ্যাপে
**প্রতিটা cell-এর ভোল্ট আলাদা করে দেখা যায়** — গতবার ঠিক এই তথ্যটাই
অদৃশ্য ছিল বলে drift ধরা পড়েনি।

| | কেন |
|---|---|
| **Daly ≥40 A** | দরকার 30 A (§৪)। Daly-র rating ভালো heatsink ধরে বলা, তাই margin রাখো |
| **Smart/Bluetooth** | per-cell ভোল্ট দেখা যায় — এবারের সমস্যাটা এতেই ধরা পড়ত |
| **Balance start ~3.4 V/cell** | অ্যাপে যাচাই করে নাও |
| **Active balancer আলাদা** | নিচে |

⚠️ **Daly-র নিজস্ব balancing passive এবং ধীর — ৩০–৫০ mA**, আর সেটা শুধু
চার্জের একদম উপরের দিকে চলে। 15 Ah cell-এ 1 Ah পার্থক্য মেটাতে **২০+
ঘণ্টা** balancing সময় লাগে, অর্থাৎ বহু full charge cycle।

**একটা 4S active balancer (1–2 A)** এই কাজটা ঘণ্টাখানেকে করে, আর পুরো
ভোল্টেজ range জুড়ে চলে — শুধু উপরে নয়। Pack একবার drift করেছে, তাই
এটা সস্তা বিমা। **তোমার পরিকল্পনাটাই ঠিক।**

> **Balancing-টাই আসল "charging system"।** Charger শুধু pack-এর দুই মাথা
> দেখে; ভেতরের cell গুলো সমান রাখে **BMS + balancer**।

---

## ৪. BMS কেন ৩০ A — ২০ A নয়

Pack থেকে দুই দিকে current যায়: mini PC-র boost, আর motor। **দুটো যোগ হয়।**

| অবস্থা | Boost (PC) | Motors | **মোট** |
|---|---|---|---|
| Idle | 1.1 A | 0.3 A | 1.4 A |
| Cruising | 3.3 A | 2.2 A | 5.5 A |
| ঘুরছে + PC ব্যস্ত | 7.2 A | 4.0 A | **11.3 A** |
| **Fault: চাকা আটকে + PC max** | 7.2 A | 12.0 A | **19.2 A** |

*(10.0 V cutoff-এ হিসাব, boost efficiency 90%। সবচেয়ে খারাপ অবস্থা,
কারণ ভোল্ট যত কম, একই ওয়াটের জন্য current তত বেশি।)*

20 A BMS ওই fault-এ **ঠিক সীমানায়** — trip করলে **মাঝপথে mini PC মরে যাবে**।
30 A নিলে ৫০% margin থাকে।

**30 A হলো ন্যূনতম, লক্ষ্য নয়।** [battery-pack-spec.md](battery-pack-spec.md)-এ
vendor-কে **100 A** BMS-এর কথা বলা আছে — সেটা এই শর্ত সহজেই পার করে, শুধু
অপ্রয়োজনীয়ভাবে বড় ও দামি। **30 A-র নিচে কিছু নেওয়া যাবে না**, উপরে যা খুশি।

---

## ৫. এক pack থেকে mini PC + motor — কীভাবে ভাগ করবে

> **একটাই নিয়ম যেটা সব সমস্যা আটকায়:
> ভাগটা pack-এর টার্মিনালে হবে, পরে কোথাও নয়।**

```
        4S LiFePO4  15Ah / 192Wh
        [ BMS 30A + balancing ]
              P+          P-
              |            |
         [XT60 main]   * star ground -- সব return এখানে মেশে
              |            |
      [ fuse 30A + precharge + main switch ]
              |
      +-------+-------------------+
      |                           |
  [fuse 10A]                  [fuse 20A]
      |                           |
  19V BOOST >=100W            CONTROL BOARD
  Vin must reach 8.7V         (TVS -> NMOS -> LTC2954)
      |                           |
   mini PC 19V              VM -> 4x DRV8874 -> motors
                            5V buck -> logic
```

**কেন pack-এই ভাগ করতে হবে:** motor-এর 12–20 A যদি PC-র তারের ভেতর দিয়ে
ফেরে, ওই তারের resistance-এ ভোল্টেজ পড়ে — **motor টান দিলেই PC-র supply
নড়বে**। আলাদা করলে motor-এর current PC-র পথে কখনোই ঢোকে না।

### ⚠️ Boost-এর input range 8.7 V পর্যন্ত নামতে হবে

Pack-এর ভেতরের resistance **47 mΩ** (cell 32 + BMS 5 + তার 10)। Motor টান
দিলে ভোল্ট পড়ে:

| Pack | শান্ত 5 A | Stall 20 A | Worst 27 A |
|---|---|---|---|
| Full 14.6 V | 14.37 | 13.66 | 13.33 |
| Nominal 12.8 V | 12.57 | 11.86 | 11.53 |
| **Cutoff 10.0 V** | 9.77 | 9.06 | **8.73** |

ব্যাটারি প্রায় খালি অবস্থায় চাকা আটকে গেলে pack ক্ষণিকের জন্য **8.7 V**-এ
নামে। Boost ওখানে drop out করলে **PC হঠাৎ রিবুট করবে** — আর সেটাই সবচেয়ে
বিরক্তিকর bug, কারণ কদাচিৎ ঘটে।

> **"Vin 8–15 V" লেখা boost কিনতে হবে, "12 V input" নয়।**

### প্রতিটা সমস্যা কী দিয়ে আটকানো হচ্ছে

| যা ঘটতে পারে | আটকাচ্ছে |
|---|---|
| Motor-এর spike PC-র rail-এ | pack-এ আলাদা branch, আলাদা fuse |
| Boost-এর inrush switch পুড়িয়ে দেওয়া | **precharge resistor** + main switch |
| Motor short → পুরো রোবট বন্ধ | branch fuse — একটা গেলে অন্যটা বাঁচে |
| Ground loop / noise | **star ground** — সব return pack-এর `P−`-এ |
| Pack over-discharge | BMS cutoff + বোর্ডের INA226 |
| PC হঠাৎ মরে filesystem নষ্ট | §৬ |

---

## ৬. যেটা ছাড়া একদিন filesystem নষ্ট হবেই

BMS যখন cutoff-এ কাটে, **mini PC-র power এক মুহূর্তে চলে যায়** — unclean
shutdown। বারবার হলে disk corrupt।

**বোর্ডে এটার সব যন্ত্রই আছে**, শুধু firmware-এ জুড়তে হবে:

```
INA226 + BAT_SENSE  ->  MCU pack-এর ভোল্ট জানে
        |  11.0 V-এ নামলে
        v
MCU  ->  USB দিয়ে PC-কে বলে "এখন shutdown করো"
        |
        v
PC ঠিকভাবে বন্ধ হয়  ->  তারপর BMS কাটলেও ক্ষতি নেই
```

| | ভোল্ট | কেন |
|---|---|---|
| Warning | **11.0 V** | এখানে PC-কে বলা হয় |
| BMS cutoff | **10.0 V** | এখানে power চলে যায় |
| মাঝের সময় | **~২০ মিনিট** cruising-এ | গুছিয়ে বন্ধ করার জন্য যথেষ্ট |

**Firmware-এ যা লিখতে হবে** (ROS2 phase খুললে):

1. INA226 থেকে pack voltage পড়া, চলমান গড় নেওয়া — motor spike-এ যেন
   ভুল trigger না হয়
2. 11.0 V পার হলে USB serial-এ shutdown বার্তা
3. PC-তে একটা ছোট service সেটা শুনে `shutdown -h now` চালাবে
4. সতর্কতা হিসেবে buzzer বাজানো

---

## ৭. রোবট কতক্ষণ চলবে — 192 Wh

| অবস্থা | চলবে |
|---|---|
| দাঁড়িয়ে (idle, 16.7 W) | **11 ঘ 30 মি** |
| সোজা চলছে (67.5 W) | **2 ঘ 51 মি** |
| ঘুরছে + PC ব্যস্ত (92.7 W) | **2 ঘ 04 মি** |
| বাস্তব dev session (~52 W) | **3 ঘ 42 মি** |

Load-এর সংখ্যা [battery-pack-spec.md](battery-pack-spec.md) → *Measured
current budget* থেকে।

---

## ৮. চার্জিং

**14.6 V CC/CV LiFePO₄ charger।** 15 Ah pack-এ:

| Rate | Current | Charger | সময় |
|---|---|---|---|
| 0.2C | 3.0 A | 44 W | ~6.2 ঘ — সবচেয়ে ভালো cycle life, রাতভর |
| **0.33C** | **5.0 A** | **73 W** | **~3.8 ঘ — সুপারিশ** |
| 0.5C | 7.5 A | 110 W | ~2.5 ঘ |
| 1C | 15 A | 219 W | ~1.2 ঘ — cycle life কমে |

**BMS: common-port না separate-port?**

| | সুবিধা | অসুবিধা |
|---|---|---|
| **Common-port** | একটাই XT60, রোবট চলা অবস্থায়ও চার্জ দেওয়া যায় | ৩০ A-তে কম পাওয়া যায় |
| **Separate-port** | ৩০ A-তে সহজলভ্য ও মজবুত | আলাদা charge connector লাগে |

⚠️ **Charge port কোথায় বসবে সেটা এখনো TBD** — chassis-এ side panel নেই।
ঠিক না করলে প্রতিবার চার্জ দিতে top plate খুলতে হবে।

---

## ৯. খোলা সিদ্ধান্ত — PCB এখনো ফ্যাব হয়নি

§৫-এর setup-এ **main switch বন্ধ করলে PC-ও সাথে সাথে মরে**। এক বোতামে
সব বন্ধ করতে চাইলে MCU-কে boost branch-ও গেট করতে হবে:

- বোর্ডে **এখন ১টা spare pin আছে** — `PA15` ([pin-map.md](pin-map.md)).
  ⚠️ আগে এখানে ৩টা লেখা ছিল; `PC14` BMI088-এর gyro chip select-এ গেছে
  (2026-09-01), `PC15` physical e-stop-এ (2026-09-02)
- একটা pin + একটা high-side FET = MCU boost branch নিয়ন্ত্রণ করতে পারবে
- তখন: বোতাম চাপো → MCU PC-কে shutdown বলে → PC বন্ধ হয় → MCU **তারপর**
  সব power কাটে

**এখন যোগ করলে একটা FET আর একটা track। ফ্যাবের পরে করতে গেলে নতুন বোর্ড।**

---

## ১০. যা বিবেচনা করে বাদ দেওয়া হয়েছে

Bottom deck-এর envelope **140 × 128 × 32 mm**, দরকার **12 A continuous /
20 A peak**। ওই দুই শর্তে যা যা বসতে পারত:

| Option | Wh | ওজন | Cruise | কেন বাদ |
|---|---|---|---|---|
| **32140 4S1P** | **192** | 1200 g | **2 ঘ 51** | ✅ **বেছে নেওয়া** |
| 21700 3S4P | 218 | **828 g** | 3 ঘ 14 | 372 g হালকা, কিন্তু **500–1000 cycle** (32140-এর ⅓–⅙) আর ~5000 ৳। ২ বছরে pack বদলাতে হতো |
| 32700 4S2P | 154 | 1120 g | 2 ঘ 17 | প্রায় একই ওজনে **২০% কম energy**, ৮টা cell ঝালাই |
| 32700 4S1P | 77 | 560 g | 1 ঘ 08 | runtime খুব কম; 18 A < 20 A peak |
| Bigmax pouch 3S | 111 | 525 g | 1 ঘ 39 | **discharge rating publish করা নেই**, প্রতি cell-এ আলাদা PCM, pouch safety |

**Torque কোনো বাছাইয়ের কারণ ছিল না।** Mecanum-এ turn-in-place-এর চাহিদা
1.26 kg·cm, motor rated 3.3 — **২.৬× margin**। সবচেয়ে খালি Li-ion pack-এও
(7.5 V) 2.06 kg·cm পাওয়া যেত, যা চাহিদার চেয়ে বেশি। তাই সিদ্ধান্তটা
**cycle life, দাম আর safety**-তে হয়েছে, torque-এ নয়।

**6S করে 19 V সরাসরি পাওয়া যায় না** — কোনো S-count-ই ধ্রুব 19 V দেয় না, আর
buck করার মতো উঁচু pack বোর্ডের **LTC2954-এর 26.4 V ceiling** ছাড়িয়ে যায়।
তাই 19 V সবসময় boost, ব্যতিক্রম নেই।

---

## Sources

- [BatterySpace — LiFePO4 32140 3.2V 15Ah, 30A rate](https://www.batteryspace.com/LiFePO4-32140-Rechargeable-Cell-3.2V-15Ah-48Wh-30A-rate-1.aspx)
- [EVLithium — 32140 3.2V 15Ah LiFePO4 cell](https://www.evlithium.com/hot-lithium-battery/15ah-32140-lifepo4-battery-cell.html)
- [LithiumWerks AER32140m2A1 3.2V 15Ah cell](https://lithiumwerksbatteries.com/lithiumwerks-aer32140m2a1-3-2-v-15-ah-lithium-iron-phosphate-lifepo4-energy-cell/)
- [Keeppower — IFR32140 3.2V 15000mAh](https://keeppower.com/product/32140-3-2v-15000mah-lifepo4-rechargeable-lithium-ion-battery-cell-ifr32140/)
- [LiFePO4 voltage chart — SOC vs voltage](https://www.wevolver.com/article/lifepo4-voltage-chart-soc-voltages-for-32v12v24v48v-systems)
- [LiFePO4 vs NMC — discharge curve comparison](https://bigbattery.com/2022/05/31/lifepo4-batteries-vs-nmc-batteries-which-is-better/)
