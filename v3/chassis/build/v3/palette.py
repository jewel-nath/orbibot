"""Display colours for the GUI document, after the 04B / Warm Simple exterior
(ADR-0002): sage skirt, warm ivory lid, mast cover and head. They are not
material or filament choices.

A key matches the object of that name, or NAME_suffix. A part with no colour
stops the build on purpose, so every new part is given one.
"""

PALETTE = {
    # exterior shell
    "BaseSkirt": "#8A9783", "BaseLid": "#E8E1D6", "MastCover": "#E8E1D6",
    "HeadShell": "#F2ECE3", "MastChannel": "#6F6A63", "TiltFork": "#B8B3AB",
    # sensors, bumper and screen
    "Lidar_A1M8": "#1D1D1B", "DepthCam_D435": "#1D1D1B",
    "HeadCamera": "#1D1D1B", "ToF": "#1D1D1B", "Cliff": "#1D1D1B",
    "Bumper": "#1D1D1B", "Display_7in": "#23272B",
    "LidarPedestal": "#3A3B3D", "HeadSpeaker": "#3A3B3D",
    "TiltServo": "#3A3B3D",
    # printed, inside the base; the rear guards in the skirt's colour
    "MastShroud": "#B8B3AB", "RearGuard": "#8A9783",
    "CliffBlock": "#B8B3AB",
    # drive and casters
    "Tyre": "#2A2A2A", "MotorCan": "#3C3D3F", "MotorCap": "#3C3D3F",
    "CasterWheel": "#505050", "CasterSwivel": "#BEBEBC",
    # 6061 structure
    "Deck1": "#A7ABAF", "Deck2": "#A7ABAF", "Spine": "#A7ABAF",
    "Dropout": "#A7ABAF", "TieBracket": "#A7ABAF", "Axle": "#A7ABAF",
    "Column": "#A7ABAF", "ColumnTopPlug": "#A7ABAF",
    "ColumnBasePlug": "#A7ABAF", "ForkSleeves": "#A7ABAF",
    "SkirtSleeves": "#A7ABAF", "LidSleeves": "#A7ABAF",
    "LidarAdapter": "#A7ABAF", "LidarSleeves": "#A7ABAF",
    "MastRivnuts": "#8E9195",
    "D435Bracket": "#A7ABAF", "D435Tongue": "#A7ABAF",
    "D435Sleeves": "#A7ABAF", "ShroudSleeves": "#A7ABAF",
    "ShroudInserts": "#B8963E", "RearGuardInserts": "#B8963E",
    "CliffSleeves": "#A7ABAF",
    "DriverBracket": "#A7ABAF", "PackBars": "#A7ABAF", "PackPosts": "#A7ABAF",
    "PowerTray": "#A7ABAF", "PowerSpacers": "#A7ABAF",
    "MiniPCTray": "#A7ABAF", "MiniPCSpacers": "#A7ABAF",
    "ShelfPlate": "#A7ABAF",
    # electronics on deck 1, and the printed parts that locate them
    "Battery_8S": "#4F6272", "Battery_Tray": "#B8B3AB",
    "PackPads": "#B8B3AB", "MiniPCFrame": "#B8B3AB", "MiniPCPads": "#B8B3AB",
    "Driver_ZLAC8015D": "#3F4246", "Driver_Terminals": "#C8893E",
    "MiniPC_SER5Pro": "#2F3236", "ControlShelf": "#8E9195",
    "PowerBlock": "#5C5F63",
    # CG reference markers
    "Ref_CGBall": "#D85A30", "Ref_CGPlane": "#F0997B",
    # fasteners
    "MastBolt": "#6E7074", "DeckBolt": "#6E7074", "AxleNut": "#6E7074",
    "StemBolt": "#6E7074", "SkirtBolt": "#6E7074", "LidBolt": "#6E7074",
    "LidarBolt": "#6E7074", "PedestalBolt": "#6E7074",
    "CoverScrew": "#6E7074", "D435Bolt": "#6E7074", "D435Pivot": "#6E7074",
    "DriverBolt": "#6E7074", "DriverFootBolt": "#6E7074",
    "PackBolt": "#6E7074", "PowerTrayBolt": "#6E7074", "ShelfBolt": "#6E7074",
    "TieBolt": "#6E7074", "PlugCrossBolt": "#6E7074",
    "ForkCrossBolt": "#6E7074", "ForkBolt": "#6E7074", "D435Screw": "#6E7074",
    "ShroudBolt": "#6E7074", "Deck2Screw": "#6E7074",
    "RearGuardScrew": "#6E7074", "CliffBolt": "#6E7074",
    "AxleSpacer": "#A7ABAF",
    # reserved room, not parts
    "Res_BandSpace": "#D9A441", "Res_BandSlides": "#D9A441",
    "Res_BandGuide": "#D9A441",
    "Res_Socket": "#5DA9E9",
    "Res_CliffRear": "#A77BC9", "Res_SideWindow": "#A77BC9",
    "Res_MotorLead": "#5FB87A", "Res_ColumnCables": "#5FB87A",
    "Res_DriverSupply": "#5FB87A", "Res_DriverRES": "#5FB87A",
}

# Drawn see-through: the plane the CG sits on, and every reserved volume, so
# the model shows through them.
TRANSPARENCY = {"Ref_CGPlane": 80, "Res_BandSpace": 70, "Res_BandSlides": 70,
                "Res_BandGuide": 70,
                "Res_Socket": 70, "Res_CliffRear": 70, "Res_SideWindow": 70,
                "Res_MotorLead": 70, "Res_ColumnCables": 70,
                "Res_DriverSupply": 70, "Res_DriverRES": 70}


def _match(table, name):
    for key, value in table.items():
        if name == key or name.startswith(key + "_"):
            return value
    return None


def colour(name):
    rgb = _match(PALETTE, name)
    if rgb is None:
        raise KeyError("no PALETTE colour for %s - add one" % name)
    return rgb


def transparency(name):
    """Percent, or None for an opaque part."""
    return _match(TRANSPARENCY, name)
