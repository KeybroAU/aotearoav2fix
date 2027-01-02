"""New Zealand map events: where each can happen, what stands there and what it drops.

    python tools/nz_events.py                     write mission/dayzOffline.aotearoa/aotearoa/nz_events.json
    python tools/nz_events.py --map PICTURE.png   the same, and draw the sites on a map
    python tools/nz_events.py --heli MISSION      leave only the Iroquois in MISSION/db/events.xml's helicopter crashes

scripts/5_Mission/AotearoaNZEvents.c (in the mod) reads the file when the server starts, keeps ACTIVE of each kind going
and moves them about through the day. Delete the file, or set a kind's "active" to 0, to turn them off.
Sites keep away from the convoys, roadblocks, wrecks and other events in cfgeventspawns.xml, from buildings, and traders. Two kinds
may list the same spot; the mod never runs two events close together. Items from Kiwi Kai and Kiwi QOL are used when the server runs those mods and skipped when it doesn't.
"""
from __future__ import annotations

import csv
import json
import math
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.spatial import cKDTree

import food_stashes as fs
import generate_terrain as g
import highways

OUT = fs.MISSION / "aotearoa" / "nz_events.json"
ROAD_GAP, TRADER_GAP = 160.0, 450.0  # metres from other events and the traders
POLICE, CONE = "Land_nz_police_car_DE", "StaticObj_RoadCone"
CARS = ["Land_Wreck_sed01_aban1_black", "Land_Wreck_hb02_aban1_black", "Land_Wreck_sed02_aban1_red", "Land_Wreck_hb02_aban1_blue",
        "Land_Wreck_sed01_aban2_white", "Land_Wreck_sed02_aban1_grey", "Land_Wreck_hb02_aban1_red", "Land_Wreck_sed02_aban2_yellow"]
DARK = ["Land_Wreck_sed01_aban1_black", "Land_Wreck_hb02_aban1_black", "Land_Wreck_sed01_aban2_black", "Land_Wreck_hb02_aban2_black"]
CARAVANS = ["Land_Wreck_Caravan_WGreen", "Land_Wreck_Caravan_WBrown", "Land_Wreck_Caravan_MGreen"]

# Half width and half length on the ground. From data/prop_sizes.txt (measured in game) where it has the model; the rest,
# marked ~, are estimates to check in game.
HALF = {"sed0": (1.1, 2.5), "hb0": (1.0, 2.1), "offroad02": (1.3, 2.5), "police": (1.1, 2.5), "ikarus": (1.75, 5.5), "caravan": (1.35, 4.8),
        "truck01": (1.6, 4.1), "trailer_closed": (1.0, 2.6), "trailer_flat": (1.1, 4.2), "trailer_double": (1.4, 5.0),  # ~ double
        "log": (0.4, 4.0), "timbers1": (1.2, 2.5), "uh1y": (1.6, 6.5), "tent_big": (3.5, 5.5), "boat_small": (2.5, 1.3),  # ~ log, uh1y, tent
        "tirepile": (0.9, 0.8), "haybale": (0.8, 0.8), "sunshade": (1.8, 1.7), "toilet": (0.8, 0.8), "table_camp": (1.0, 0.4),
        "firebarrel": (0.4, 0.4), "crate": (0.8, 0.8), "pallets": (0.8, 0.9), "powergenerator": (1.0, 1.5), "chair": (0.3, 0.3),
        "woodpile": (0.3, 1.0), "boxwooden": (0.5, 0.5), "roadblock_arrow": (1.0, 0.4), "roadblock_stop": (0.5, 0.4), "roadcone": (0.25, 0.25),
        "fishinggear": (0.6, 0.6), "stretcher": (0.4, 1.0), "windbreak": (2.1, 0.6)}
LEAN = ("wreck_", "trailer", "police_car")

KAI_CANS = ["Keybro_SodaCan_LnP", "Keybro_SodaCan_V", "Keybro_SodaCan_FoxtonCreamingSoda", "Keybro_SodaCan_LiftPlus"]
KAI_BEER = ["Keybro_SodaCan_Tui", "Keybro_SodaCan_Speights", "Keybro_SodaCan_ExportGold", "Keybro_SodaCan_Steinlager", "Keybro_SodaCan_Codys",
            "Keybro_SodaCan_BillyMavBlack"]
KAI_SNACKS = ["Keybro_Chips_BluebirdReadySalted", "Keybro_Crackers_PineappleLumps", "Keybro_Zagorky_PS", "Keybro_Crackers_Shapes",
              "Keybro_Crackers_ToffeePops"]
KAI_TINS = ["Keybro_Can_WattiesBeans", "Keybro_Can_WattiesSpaghetti", "Keybro_Can_SealordTuna", "Keybro_Can_WattiesPeaches", "Keybro_Cereal_Weetbix"]
MEDICAL = ["BandageDressing", "BandageDressing", "Morphine", "Epinephrine", "TetracyclineAntibiotics", "SalineBagIV", "DisinfectantSpray",
           "PainkillerTablets", "Splint", "BloodBagIV"]
CAR_PARTS = ["CarBattery", "SparkPlug", "CarRadiator", "TireRepairKit", "EngineOil", "CanisterGasoline", "LugWrench", "HeadlightH7"]

# kind: label, how many at once, minutes, clear radius, infected (min, max, classes), loot groups (min, max, classes)
KINDS = {
    "milktanker": ("Milk tanker rollover", 2, 70, 0, (2, 4, ["ZmbM_FarmerFat_Green", "ZmbM_HandymanNormal_Blue", "ZmbF_MilkMaidOld_Green"]),
                   [(4, 6, ["PowderedMilk", "PowderedMilk", "Keybro_PowderedMilk_Anchor", "Keybro_SwappaCrate", "Keybro_Crackers_Milkshakes"]),
                    (1, 2, ["Hoodie_fonterra", "BeanieHat_fonterra", "Wellies_Black", "WorkingGloves_Yellow"]), (1, 2, CAR_PARTS)]),
    "logging": ("Logging truck spill", 2, 70, 0, (2, 4, ["ZmbM_HeavyIndustryWorker", "ZmbM_ConstrWorkerNormal_Green", "ZmbM_HandymanNormal_Green"]),
                [(2, 3, ["WoodAxe", "Hatchet", "HandSaw", "Hacksaw", "Rope", "MetalWire", "NailBox"]),
                 (2, 3, ["ConstructionHelmet_Orange", "ConstructionHelmet_Yellow", "WorkingBoots_Brown", "WorkingGloves_Brown", "ReflexVest"]),
                 (1, 2, CAR_PARTS + KAI_CANS)]),
    "stocktruck": ("Stock truck crash, sheep on the road", 2, 70, 0, (1, 3, ["ZmbM_FarmerFat_Brown", "ZmbM_FarmerFat_Blue", "ZmbF_VillagerOld_Green"]),
                   [(2, 3, ["Rope", "HuntingKnife", "Wellies_Green", "Sweater_Green", "Raincoat_Green", "Canteen"]),
                    (1, 2, ["Ammo_22", "Ammo_12gaPellets", "DogFoodCan", "Keybro_Can_Tux"]), (0, 1, ["Izh18", "Izh43Shotgun", "Ruger1022"]),
                    (1, 1, CAR_PARTS)]),
    "roadworks": ("Road works that never end", 3, 90, 0, (2, 5, ["ZmbM_ConstrWorkerNormal_Beige", "ZmbM_ConstrWorkerNormal_Grey", "ZmbF_BlueCollarFat_Blue"]),
                  [(3, 5, ["Shovel", "Pickaxe", "SledgeHammer", "NailBox", "DuctTape", "Crowbar", "Pliers", "Wrench", "Hammer", "FieldShovel",
                           "Keybro_TradieToolbox_HammerSnag", "Keybro_SiteWorklight_Keybrobi", "Keybro_JobsiteRadio_TradieRed"]),
                   (2, 3, ["ConstructionHelmet_Orange", "ConstructionHelmet_White", "ReflexVest", "WorkingBoots_Yellow"]), (1, 2, KAI_CANS + ["Canteen"])]),
    "boozebus": ("Booze bus checkpoint", 2, 70, 0, (3, 5, ["ZmbM_PolicemanFat", "ZmbF_PoliceWomanNormal", "ZmbM_ClerkFat_Grey", "ZmbM_JoggerSkinny_Blue"]),
                 [(2, 3, ["PoliceVest", "PoliceCap", "PoliceJacket", "Handcuffs", "HandcuffKeys", "ReflexVest"]),
                  (1, 2, ["Mag_Glock_15Rnd", "Ammo_9x19", "Ammo_12gaPellets"]), (0, 1, ["Glock19"]), (2, 4, KAI_BEER + ["Roadflare", "PersonalRadio", "BandageDressing"])]),
    "gangrun": ("Gang run pulled over", 2, 70, 0, (4, 7, ["ZmbM_MotobikerFat_Black", "ZmbM_MotobikerFat_Blue", "ZmbM_MotobikerFat_Beige", "ZmbM_PolicemanFat"]),
                [(1, 2, ["Izh43Shotgun", "SawedoffIzh43Shotgun", "MakarovIJ70", "Colt1911"]), (2, 3, ["Ammo_12gaPellets", "Ammo_12gaPellets", "Ammo_45ACP", "Ammo_380"]),
                 (2, 3, ["LeatherJacket_Black", "RidersJacket_Black", "BalaclavaMask_Black", "DirtBikeHelmet_Black", "BaseballBat", "Crowbar"]),
                 (1, 3, KAI_BEER + ["CannabisSeedsPack", "PoliceVest"])]),
    "burnouts": ("Boy racers' burnout", 2, 60, 0, (2, 4, ["ZmbM_SkaterYoung_Grey", "ZmbM_SkaterYoung_Blue", "ZmbF_SkaterYoung_Striped", "ZmbM_MechanicSkinny_Blue"]),
                 [(3, 5, CAR_PARTS), (1, 2, ["BaseballCap_Black", "Hoodie_Black", "TShirt_Black", "AthleticShoes_Black", "Hoodie_kiwi_dusk"]),
                  (1, 3, KAI_BEER + KAI_CANS + ["SodaCan_Cola"])]),
    "freedomcampers": ("Freedom campers", 3, 90, 9, (2, 4, ["ZmbM_HikerSkinny_Blue", "ZmbF_HikerSkinny_Green", "ZmbF_JoggerSkinny_Red", "ZmbM_JoggerSkinny_Green"]),
                       [(2, 4, ["MountainBag_Blue", "MountainBag_Red", "MediumTent", "PortableGasStove", "SmallGasCanister", "Pot", "Compass", "Matchbox",
                                "Keybro_CampChair_Tradie", "Keybro_ChillyBin_Blue", "Keybro_GasBBQ_Black", "Keybro_BushSwag_Kit_Khaki"]),
                        (2, 4, KAI_SNACKS + KAI_TINS + ["SpaghettiCan", "BakedBeansCan", "Rice"]), (0, 1, ["Raincoat_Yellow", "SandalsShoes_Black", "ShortJeans_Darkblue"])]),
    "civildefence": ("Civil Defence welfare centre", 1, 110, 20, (4, 7, ["ZmbF_NurseFat", "ZmbM_ParamedicNormal_Green", "ZmbF_ParamedicNormal_Green", "ZmbM_PatientSkinny",
                                                                       "ZmbF_CitizenANormal_Blue"]),
                     [(5, 8, MEDICAL), (1, 2, ["FirstAidKit", "BloodTestKit", "SurgicalMask", "SurgicalGloves_Blue", "ParamedicJacket_Green"]),
                      (3, 5, ["WaterBottle", "Canteen", "PurificationTablets", "Rice", "Heatpack"] + KAI_TINS)]),
    "hunterscamp": ("Pig hunters' camp", 3, 90, 7, (1, 3, ["ZmbM_HunterOld_Summer", "ZmbM_HunterOld_Autumn", "ZmbM_HunterOld_Spring"]),
                    [(1, 1, ["CZ527", "Winchester70", "Mosin9130", "Repeater", "Ruger1022", "Izh18"]), (2, 3, ["Ammo_308Win", "Ammo_556x45", "Ammo_762x54", "Ammo_357", "Ammo_22"]),
                     (2, 4, ["HuntingKnife", "HuntingBag", "HunterPants_Brown", "HuntingJacket_Brown", "Aotearoa_Swanndri_BushShirt", "Hoodie_NZHF_BushOlive",
                             "HuntingOptic", "Binoculars", "CombatKnife", "Rope"]), (1, 2, ["BoarSteakMeat", "Matchbox", "Keybro_BushBilly", "Keybro_CampOven"] + KAI_TINS)]),
    "pauapoachers": ("Paua poachers", 3, 70, 7, (1, 3, ["ZmbM_FishermanOld_Blue", "ZmbM_FishermanOld_Green", "ZmbM_FishermanOld_Grey"]),
                     [(3, 5, ["Sardines", "Mackerel", "FishingRod", "Hook", "Rope", "HuntingKnife", "BurlapSack"]),
                      (2, 3, ["Wellies_Black", "Raincoat_Yellow", "Keybro_ChillyBin_Blue", "Keybro_UtilityBucket_Green", "SeaChest", "Flaregun"]),
                      (1, 2, KAI_BEER + ["TunaCan", "SardinesCan"])]),
    "rescueheli": ("Search and rescue helicopter crash", 2, 80, 11, (3, 5, ["ZmbM_ParamedicNormal_Red", "ZmbF_ParamedicNormal_Red", "ZmbM_CommercialPilotOld_Blue", "ZmbM_usSoldier_normal_Woodland"]),
                   [(4, 7, MEDICAL), (1, 2, ["FirstAidKit", "ParamedicJacket_Crimson", "ParamedicPants_Crimson", "HighCapacityVest_Olive"]),
                    (2, 3, ["Flaregun", "Ammo_Flare", "Roadflare", "GPSReceiver", "Rope", "Heatpack", "Binoculars", "PersonalRadio"])]),
}
ANIMALS = {"stocktruck": (4, 7, ["Animal_OvisAriesF", "Animal_OvisAriesF", "Animal_OvisAries"]), "hunterscamp": (0, 1, ["Animal_SusScrofa"])}
WHERE = {  # road events: sites wanted, towns (None = anywhere), nearest and furthest metres from the town's edge
    "milktanker": (14, ("Hamilton", "Te Awamutu", "Cambridge", "Matamata", "Huntly", "Hāwera", "Stratford", "Eltham", "Ōpunake", "Gore", "Invercargill",
                        "Ashburton", "Whakatāne", "Rakaia"), 250, 3000),
    "logging": (14, ("Rotorua", "Taupō", "Whakatāne", "Gisborne", "Nelson", "Kaitāia", "Tauranga", "Taumarunui", "Whangārei", "Blenheim", "Hokitika"), 250, 3500),
    "stocktruck": (14, ("Gore", "Masterton", "Gisborne", "Timaru", "Ōamaru", "Ashburton", "Waiouru Army Camp", "Blenheim", "Twizel", "Hastings", "Taumarunui"), 250, 4000),
    "gangrun": (12, ("Hastings", "Gisborne", "Wellington", "Whakatāne", "Auckland", "Whangārei", "Rotorua", "Hamilton", "Timaru", "Christchurch"), 200, 2500),
    "boozebus": (14, ("Auckland", "Wellington", "Christchurch", "Hamilton", "Tauranga", "Dunedin", "Palmerston North", "Napier", "Nelson", "New Plymouth",
                      "Whangārei", "Invercargill", "Queenstown", "Rotorua"), 230, 1400),
    "burnouts": (12, ("Auckland", "Christchurch", "Hamilton", "Invercargill", "Palmerston North", "Wellington", "Whanganui", "Hastings", "Timaru", "Ashburton"), 200, 3000),
    "roadworks": (20, None, 200, 99999),
}


class Site:
    """Objects laid out round a middle point, facing heading. Along is forwards, across is to the right; NZ drives on the left.
    With a road (points a metre apart, and which one is the middle) everything follows its bends."""

    def __init__(self, x, y, heading, rng, road=None):
        self.x, self.y, self.hd, self.rng, self.road, self.objects, self.boxes = x, y, heading, rng, road, [], []

    def at(self, along, across):
        x, y, hd = self.x, self.y, self.hd
        if self.road:
            line, mid = self.road
            k = min(max(mid + int(round(along)), 3), len(line) - 4)
            (x, y), (a, b) = line[k], line[k + 3] - line[k - 3]
            hd, along = math.degrees(math.atan2(a, b)), 0.0
        dx, dy = fs._local(hd, along, across)
        return x + dx, y + dy, hd

    def put(self, cls, along, across, turn=0.0, wobble=6.0, solid=True):
        x, y, hd = self.at(along, across)
        yaw = (hd + turn + float(self.rng.uniform(-wobble, wobble))) % 360
        self.objects.append({"cls": cls, "x": round(x, 2), "z": round(y, 2), "yaw": round(yaw, 1), "lean": int(any(k in cls.lower() for k in LEAN))})
        half = next((v for k, v in HALF.items() if k in cls.lower()), None)
        if solid:
            if half is None:
                raise KeyError(f"no size for {cls}")
            self.boxes.append((x, y, yaw, *half, cls))

    def pick(self, names):
        return names[int(self.rng.integers(len(names)))]

    def free(self, x, y, room=0.35):
        for bx, by, yaw, hw, hl, _ in self.boxes:
            s, c = math.sin(math.radians(yaw)), math.cos(math.radians(yaw))
            dx, dy = x - bx, y - by
            if abs(dx * c - dy * s) < hw + room and abs(dx * s + dy * c) < hl + room:
                return False
        return True

    def spots(self, count, along, across):
        out = []
        for _ in range(4000):
            x, y, _ = self.at(float(self.rng.uniform(*along)), float(self.rng.uniform(*across)))
            if self.free(x, y) and all(math.hypot(x - a, y - b) > 0.9 for a, b in out):
                out.append((x, y))
                if len(out) == count:
                    return out
        raise RuntimeError("no room for the loot")


def milktanker(s):
    s.put("Land_Wreck_Truck01_Aban1_Cistern", 9.5, 4.5, 35)
    s.put("Land_Wreck_Trailer_Double_Tanker_White", -2.5, -0.5, 68)
    s.put("StaticObj_Decal_oilstain2", 4, 0, solid=False)
    for a, c in ((-13, -3), (-13, 0), (-13, 3), (17, -3), (17, 0.5)):
        s.put(CONE, a, c, 0, 90)
    s.put("StaticObj_Misc_Pallets1", 3, -5.5, 20)
    return (-10, 14), (-7, 7)


def logging(s):
    s.put("Land_wreck_truck01_aban2_green", 11, -5.2, -28)
    s.put("StaticObj_Wreck_Trailer_Flat", 2, -2.4, 14)
    for k, (a, c, t) in enumerate(((-5, 1.5, 70), (-7.5, -1, 82), (-10.5, 2, 58), (-14, -1.5, 96), (3, 4.5, 15))):
        s.put(f"StaticObj_Misc_Timbers_Log{k + 1}", a, c, t, 4)
    s.put("StaticObj_Misc_Timbers1", -18.5, -4.5, 10)
    s.put(CONE, -22, 0, 0, 90)
    s.put(CONE, 17, 1.5, 0, 90)
    return (-17, 14), (-7, 8)


def stocktruck(s):
    s.put("Land_wreck_truck01_aban1_blue", 8, 4.2, 28)
    s.put("Land_Wreck_Trailer_Closed", 0, -0.8, 60)
    s.put("Land_Wreck_Trailer_Closed", -6.5, 2.2, 15)
    for a, c in ((-3.5, -4.5), (3, -4.5), (-10, -2.5)):
        s.put("StaticObj_Misc_HayBale_Packed", a, c, 0, 90)
    s.put("StaticObj_Decal_oilstain3", 4, 1, solid=False)
    return (-11, 12), (-7, 7)


def roadworks(s):
    for k in range(7):                      # the cones close the left lane, then run on and on
        s.put(CONE, -34 + 3 * k, -4.0 + 0.62 * k, 0, 90)
    for k in range(13):
        s.put(CONE, -10 + 4 * k, 0.1, 0, 90)
    for k in range(5):
        s.put(CONE, 42 + 2 * k, -0.6 - 0.8 * k, 0, 90)
    s.put("StaticObj_Sign_Roadblock_Arrow", -36, -4.6, 180)
    s.put("StaticObj_Sign_Roadblock_Stop", -40, -5.2, 180)
    s.put("StaticObj_Sign_Roadblock_Stop", 54, 5.2, 0)
    s.put("Land_wreck_truck01_aban1_orange", 24, -2.3, 2, 2)
    s.put("StaticObj_Misc_Pallets1", 12, -3.0)
    s.put("StaticObj_Misc_Pallets3", 8, -2.4, 30)
    s.put("Land_Misc_Toilet_Mobile", 4, -6.6, 90, 3)
    s.put("StaticObj_Misc_Chair_Camp1", 0, -6.0, 90)
    s.put("StaticObj_Misc_Chair_Camp2", 1.5, -6.4, 70)
    return (-4, 20), (-7, -0.8)


def boozebus(s):
    s.put("Land_Wreck_Ikarus", 0, -6.6, 0, 2)
    s.put(POLICE, 11, -5.8, 0, 8)
    s.put(POLICE, -14, 5.8, 180, 8)
    for k in range(9):
        s.put(CONE, -20 + 5 * k, 0, 0, 90)
    for k in range(4):
        s.put(CONE, -24 - 3 * k, -0.8 - 0.9 * k, 0, 90)
    s.put("StaticObj_Sign_Roadblock_Stop", -38, -5.0, 180)
    s.put("StaticObj_Misc_Table_Camp", -2, -2.9, 90, 3)
    s.put(s.pick(CARS), -11, -2.2, 0, 3)
    s.put(s.pick(CARS), -19, -2.3, 0, 3)
    return (-16, 12), (-4.2, 4)


def gangrun(s):
    s.put(POLICE, 13, -1.5, 35, 5)
    s.put(POLICE, 13.5, 4.3, 145, 5)
    s.put(s.pick(DARK), 4, -2.1, 0, 7)
    s.put("Land_Wreck_offroad02_aban1", -4, -2.4, 0, 7)
    s.put(s.pick(DARK), -4.5, 2.4, 10, 7)
    s.put(s.pick(DARK), -12, -4.6, -30, 7)
    s.put(s.pick(DARK), 4, 5.2, 24, 5)
    s.put("Land_Misc_FireBarrel_Red", -9, 5.5)
    return (-15, 10), (-6.5, 7)


def burnouts(s):
    s.put(s.pick(CARS), 0, 0.4, 72, 8)
    s.put("StaticObj_Decal_Runway_Skidmarks", -5, 0, 20, solid=False)
    s.put("StaticObj_Decal_Runway_Skidmarks_End", 6, 1, 160, solid=False)
    for a, c, t in ((-10, -5.8, 20), (-3, -6.4, 95), (8, -5.8, -15), (10, 5.8, 190)):
        s.put(s.pick(CARS), a, c, t, 8)
    s.put("Misc_TirePile_Burning_DE", -7, 5.6)
    s.put("StaticObj_Misc_TirePile", 3, 6.2)
    return (-13, 13), (-8, 8)


def freedomcampers(s):
    for k, (a, c, t) in enumerate(((0, -7.5, 5), (8.5, 1.5, 88), (0.5, 8, 172))):
        s.put(CARAVANS[k], a, c, t)
    s.put("Land_Misc_FireBarrel_Blue", 0, 0)
    s.put("StaticObj_Misc_Sunshade", -4, -3.0)
    s.put("StaticObj_Misc_Table_Camp", -3.5, 1.5, 20)
    for k in range(5):
        a = math.radians(40 + 62 * k)
        s.put(f"StaticObj_Misc_Chair_Camp{k % 2 + 1}", 2.1 * math.cos(a), 2.1 * math.sin(a), 180 + math.degrees(a), 12)
    return (-7, 6), (-5.5, 5.5)


def civildefence(s):
    s.put("Land_Medical_Tent_Big", 0, 0, 0, 0)
    s.put("Land_Refugee_Tent_Big1_1", 1, -14, 4, 2)
    s.put("Land_Refugee_Tent_Big1_2", 1, 14, -4, 2)
    for c in (-7, -5, 5, 7):
        s.put("Land_Misc_Toilet_Mobile", -10.5, c, 0, 3)
    s.put("StaticObj_Mil_PowerGenerator", -9.5, 0, 90)
    for a, c in ((9, -7.5), (9.5, 7), (8.5, -5.0)):
        s.put("StaticObj_Misc_Pallets1", a, c, 0, 40)
    for c in (-2.2, 0, 2.2):
        s.put("StaticObj_Stretcher_Red", 8.3, c, 0, 15)
    s.put("StaticObj_Misc_WoodenCrate", 9.5, 4.3, 10)
    return (-7, 12), (-9.5, 9.5)


def hunterscamp(s):
    s.put("Land_Wreck_offroad02_aban2", -5.5, 0, 60)
    s.put("Land_Misc_FireBarrel_Green", 0, 0)
    s.put("StaticObj_Misc_Table_Camp_Small", 2.5, -2.5, 30)
    s.put("StaticObj_Misc_WoodPile1", 1, 3.6, 80)
    s.put("StaticObj_Misc_Windbreak", 4.5, 1, 90)
    s.put("StaticObj_Misc_Chair_Camp1", 1.7, 0.9, 240)
    s.put("StaticObj_Misc_Chair_Camp2", -0.6, 1.9, 160)
    s.put("StaticObj_Misc_BoxWooden", 3.5, -4.3, 10)
    return (-4, 5), (-5.5, 5.5)


def pauapoachers(s):                        # heading points at the sea
    s.put("StaticObj_Wreck_Boat_Small1", 4.5, 0.5, 90, 12)
    s.put("Land_Wreck_offroad02_aban1", -5.5, 2.5, 15)
    s.put("StaticObj_Misc_FishingGear1", 0, -2.5)
    s.put("StaticObj_Misc_FishingGear2", 1, 3.2)
    s.put("StaticObj_Misc_BoxWooden", -1.5, 0.5, 20)
    s.put("StaticObj_Crates_Small", -2, -3.5, 50)
    return (-5, 3), (-5, 5)


def rescueheli(s):
    s.put("StaticObj_Wreck_UH1Y", 0, 0, 0, 180)
    s.put("StaticObj_Decal_ScorchMark_01_large_f", 0, 0, solid=False)
    hd, s.hd = s.hd, s.objects[0]["yaw"]
    s.put("StaticObj_Stretcher_Red", 1, 4.2, 25)
    s.put("StaticObj_Stretcher_Red_Folded", -3, -3.6, 80)
    s.put("StaticObj_Misc_BoxWooden", 3.5, -3.8, 30)
    s.put("StaticObj_Misc_BoxWooden", -4.5, 4.4, 70)
    s.objects[0]["lean"] = 1
    return (-9, 9), (-7, 7)


class Land:
    def __init__(self):
        self.ground = fs.Ground(fs.load_height())
        self.net = json.loads((g.SOURCE_DIR / "roads.json").read_text(encoding="utf-8"))
        with (g.SOURCE_DIR / "towns.csv").open(encoding="utf-8") as f:
            self.towns = {t["name"]: (float(t["x"]), float(t["y"]), float(t["radius"])) for t in csv.DictReader(f)}
        self.pois = json.loads((g.SOURCE_DIR / "pois.json").read_text(encoding="utf-8"))
        self.ways = [(c["ref"], np.asarray(c["p"])) for c in highways.lines(self.net)]
        self.highway = cKDTree(np.vstack([p for _, p in self.ways]))
        every = []
        for r in self.net["roads"]:
            if len(r["points"]) > 1:
                every.append(highways.resample(np.array([a[:2] for a in r["points"]], float)))
        self.road = cKDTree(np.vstack(every + [p for _, p in self.ways]))
        self.minor = cKDTree(np.vstack([e for e, r in zip(every, [r for r in self.net["roads"] if len(r["points"]) > 1]) if r["kind"] != "highway"]))
        self.rail = cKDTree(np.vstack([p for p, _ in highways.rail_plan(self.net)]))
        self.bridge = cKDTree([(b["x"], b["y"]) for b in self.net["bridges"]])
        loot = ET.parse(fs.MISSION / "mapgrouppos.xml").getroot()
        self.house = cKDTree([(float(p[0]), float(p[2])) for p in (o.get("pos").split() for o in loot)])
        taken = [(float(p.get("x")), float(p.get("z"))) for e in ET.parse(fs.MISSION / "cfgeventspawns.xml").getroot()
                 if e.get("name").startswith("Static") and e.get("name") not in ("StaticContaminatedArea", "StaticPoliceCar") for p in e.iter("pos")]
        for e in json.loads((fs.MISSION / "aotearoa" / "dynamic_events.json").read_text(encoding="utf-8"))["events"]:
            taken += [(q["x"], q["z"]) for q in e["sites"]]
        taken += [(q["x"], q["z"]) for q in json.loads((fs.MISSION / "aotearoa" / "food_stashes.json").read_text(encoding="utf-8"))["stashes"] if q["kind"] == "countdown"]
        self.taken = cKDTree(taken)
        cars = [(float(p.get("x")), float(p.get("z"))) for e in ET.parse(fs.MISSION / "cfgeventspawns.xml").getroot()
                if e.get("name").startswith("Vehicle") for p in e.iter("pos")]
        self.cars = cKDTree(cars)
        traders = json.loads((fs.MISSION / "aotearoa" / "traders_spawner.json").read_text(encoding="utf-8"))["Objects"]
        self.trader = cKDTree([(o["pos"][0], o["pos"][2]) for o in traders])
        gas = [p for p in ET.parse(fs.MISSION / "cfgeventspawns.xml").getroot().find("event[@name='StaticContaminatedArea']").iter("pos")]
        self.gas = cKDTree([(float(p.get("x")), float(p.get("z"))) for p in gas])
        lakes = json.loads((g.SOURCE_DIR / "lakes.json").read_text(encoding="utf-8"))
        mask = Image.new("1", (g.GRID, g.GRID))
        for lake in lakes:
            for ring in lake["outlines"]:
                ImageDraw.Draw(mask).polygon([(x / g.CELL, (g.SIZE_M - y) / g.CELL) for x, y in ring], fill=1)
        self.wet = ndimage.distance_transform_edt(~(np.asarray(mask) | (self.ground.h < 0.4))) * g.CELL
        self.sea = ndimage.distance_transform_edt(self.ground.h > 0) * g.CELL

    def cell(self, x, y):
        return min(max(int((g.SIZE_M - y) / g.CELL), 0), g.GRID - 1), min(max(int(x / g.CELL), 0), g.GRID - 1)

    def z(self, x, y):
        return self.ground.z(x, y)

    def relief(self, x, y, r):
        zs = [self.z(x + r * math.sin(a), y + r * math.cos(a)) for a in np.linspace(0, 2 * math.pi, 12, endpoint=False)] + [self.z(x, y)]
        return max(zs) - min(zs)

    def edge(self, x, y):
        """Metres outside the nearest town's edge, negative inside one."""
        return min(math.hypot(x - a, y - b) - r for a, b, r in self.towns.values())

    def clear(self, x, y, house):
        return (self.taken.query((x, y))[0] > ROAD_GAP and self.trader.query((x, y))[0] > TRADER_GAP and self.gas.query((x, y))[0] > 250
                and self.house.query((x, y))[0] > house
                and not any(math.hypot(x - p["x"], y - p["y"]) < 260 for p in self.pois if p["kind"] in ("whakaari", "hobbiton")))


def road_sites(land):
    """Open, fairly level highway, clear of bridges, level crossings, junctions and parked cars: [(x, y, heading, (line, middle))]."""
    out = []
    for i, (_, p) in enumerate(land.ways):
        others = cKDTree(np.vstack([q for j, (_, q) in enumerate(land.ways) if j != i]))
        for k in range(70, len(p) - 70, 25):
            (x, y), ahead, back = p[k], p[k + 45], p[k - 45]
            a, b = np.subtract(ahead, p[k]), np.subtract(p[k], back)
            turn = abs((math.degrees(math.atan2(a[0], a[1]) - math.atan2(b[0], b[1])) + 180) % 360 - 180)
            if turn > 25 or others.query((x, y))[0] < 90 or land.bridge.query((x, y))[0] < 130 or land.rail.query((x, y))[0] < 45:
                continue
            if land.minor.query((x, y))[0] < 40 or land.cars.query((x, y))[0] < 35:
                continue
            hd = math.degrees(math.atan2(p[k + 3][0] - p[k - 3][0], p[k + 3][1] - p[k - 3][1])) % 360
            zs = [land.z(*p[k + d]) for d in range(-45, 46, 10)]
            sides = [land.z(x + c * math.cos(math.radians(hd)) + d * math.sin(math.radians(hd)), y - c * math.sin(math.radians(hd)) + d * math.cos(math.radians(hd)))
                     - land.z(x, y) for c in (-8, 8) for d in (-12, 0, 12)]
            if min(zs) < 1.5 or max(zs) - min(zs) > 8 or max(map(abs, sides)) > 1.3 or land.wet[land.cell(x, y)] < 20:
                continue
            out.append((float(x), float(y), hd, (p, k)))
    return out


def open_sites(land, kind, rng):
    """Spots off the road. What grows there is only known in game, so the mod checks each again before using it."""
    out = []
    if kind == "freedomcampers":
        for p in land.pois:
            if p["kind"] in ("campground", "ramp", "surfclub", "bach", "ski", "landmark"):
                out += [(p["x"] + d * math.sin(a), p["y"] + d * math.cos(a), math.degrees(a) % 360) for d in (110, 160, 220, 300) for a in np.linspace(0, 6.0, 14)]
        return [q for q in out if land.relief(q[0], q[1], 12) < 1.6 and land.road.query(q[:2])[0] > 16 and land.wet[land.cell(*q[:2])] > 18]
    if kind == "civildefence":
        for x, y, r in land.towns.values():
            out += [(x + (r + d) * math.sin(a), y + (r + d) * math.cos(a), math.degrees(a) % 360) for d in (60, 110, 170, 240) for a in np.linspace(0, 6.1, 24)]
        return [q for q in out if land.relief(q[0], q[1], 20) < 1.3 and 24 < land.road.query(q[:2])[0] < 180 and land.wet[land.cell(*q[:2])] > 40
                and land.rail.query(q[:2])[0] > 30]
    for x in np.arange(200, g.SIZE_M - 200, 90 if kind != "pauapoachers" else 30):
        for y in np.arange(200, g.SIZE_M - 200, 90 if kind != "pauapoachers" else 30):
            c, z = land.cell(x, y), None
            if kind == "pauapoachers":
                if not 9 < land.sea[c] < 26 or not 0.7 < (z := land.z(x, y)) < 3.0 or land.relief(x, y, 7) > 1.8:
                    continue
                way = min(np.arange(0, 360, 15), key=lambda a: land.z(x + 35 * math.sin(math.radians(a)), y + 35 * math.cos(math.radians(a))))
                if land.z(x + 60 * math.sin(math.radians(way)), y + 60 * math.cos(math.radians(way))) > -0.5:
                    continue            # a puddle or lagoon, not open sea
                if land.road.query((x, y))[0] > 15 and land.edge(x, y) > 200:
                    out.append((float(x), float(y), float(way)))
                continue
            z, far = land.ground.h[c], land.road.query((x, y))[0]
            if land.wet[c] < 60 or land.edge(x, y) < 500:
                continue
            if kind == "hunterscamp" and 40 < z < 330 and far > 130 and land.relief(x, y, 7) < 1.3:
                out.append((float(x), float(y), float(rng.uniform(0, 360))))
            if kind == "rescueheli" and 50 < z < 420 and far > 220 and land.relief(x, y, 9) < 2.0:
                out.append((float(x), float(y), float(rng.uniform(0, 360))))
    return out


WANT_OPEN = {"freedomcampers": (18, 35), "civildefence": (10, 45), "hunterscamp": (24, 60), "pauapoachers": (20, 50), "rescueheli": (20, 80)}


def build(land=None):
    land, rng, kinds = land or Land(), np.random.default_rng(g.SEED + 61), []
    roads = road_sites(land)
    picks: dict[str, list] = {}
    for kind, (want, towns, lo, hi) in WHERE.items():
        cand = [q for q in roads if land.edge(*q[:2]) > lo and (towns is None or any(
            math.hypot(q[0] - land.towns[t][0], q[1] - land.towns[t][1]) - land.towns[t][2] < hi for t in towns))]
        picks[kind] = (cand, want, 28)
    for kind, (want, house) in WANT_OPEN.items():
        picks[kind] = (open_sites(land, kind, rng), want, house)
    for kind in picks:
        cand, want, house = picks[kind]
        chosen: list = []
        gap = 450 if kind in WHERE else 700
        pool = [q for q in cand if land.clear(q[0], q[1], house)]
        while pool and len(chosen) < want:
            q = pool[int(rng.integers(len(pool)))] if not chosen else max(pool, key=lambda q: min(math.hypot(q[0] - a[0], q[1] - a[1]) for a in chosen))
            chosen.append(q)
            pool = [p for p in pool if math.hypot(p[0] - q[0], p[1] - q[1]) > gap]
        picks[kind] = (chosen, want, house)
    for kind, (label, active, minutes, radius, infected, loot) in KINDS.items():
        sites = []
        for x, y, hd, *road in picks[kind][0]:
            if road and rng.random() < 0.5:     # the other lane
                line, k = road[0]
                hd, road = (hd + 180) % 360, [(line[::-1], len(line) - 1 - k)]
            s = Site(x, y, hd, rng, *road)
            area = globals()[kind](s)
            spots = s.spots(max(10, sum(m for _, m, _ in loot)), *area)
            town = min(land.towns, key=lambda t: math.hypot(x - land.towns[t][0], y - land.towns[t][1]))
            sites.append({"name": f"{label} near {town}", "x": round(x, 2), "z": round(y, 2), "objects": s.objects,
                          "spots": [round(v, 2) for p in spots for v in p]})
        entry = {"kind": kind, "label": label, "active": active, "minutes": minutes, "clearRadius": radius,
                 "minInfected": infected[0], "maxInfected": infected[1], "infected": infected[2],
                 "minAnimals": 0, "maxAnimals": 0, "animals": [], "loot": [{"minItems": a, "maxItems": b, "items": c} for a, b, c in loot], "sites": sites}
        if kind in ANIMALS:
            entry["minAnimals"], entry["maxAnimals"], entry["animals"] = ANIMALS[kind]
        kinds.append(entry)
    return {"kinds": kinds}


def heli(mission: Path) -> None:
    """New Zealand flew the Iroquois until 2015 and never the Mi-8."""
    path = mission / "db" / "events.xml"
    tree = ET.parse(path, ET.XMLParser(target=ET.TreeBuilder(insert_comments=True)))
    event = tree.getroot().find("event[@name='StaticHeliCrash']")
    kids = event.find("children")
    gone = [c for c in kids if "mi8" in c.get("type", "").lower()]
    if not any("uh1y" in c.get("type", "").lower() for c in kids):
        sys.exit("No Iroquois in StaticHeliCrash, nothing changed")
    for c in gone:
        kids.remove(c)
    for c in kids:
        c.set("max", str(max(int(c.get("max", 0)), int(event.findtext("nominal") or 0))))
    tree.write(path, encoding="UTF-8", xml_declaration=True)
    print(f"StaticHeliCrash: {len(gone)} Mi-8 entries removed")


def main() -> None:
    if "--heli" in sys.argv:
        heli(Path(sys.argv[sys.argv.index("--heli") + 1]))
        return
    data = build()
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace('{"name"', '\n{"name"').replace('{"kind"', '\n{"kind"') + "\n", encoding="utf-8")
    for k in data["kinds"]:
        print(f"{k['label']}: {k['active']} of {len(k['sites'])}")
    if "--map" in sys.argv:
        from nz_events_map import draw
        draw(data, Path(sys.argv[sys.argv.index("--map") + 1]))


if __name__ == "__main__":
    main()
