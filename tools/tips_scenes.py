# The scenes for tools/tips.py.
A = "scenarios/sandbox_"
see("barracks", A + "athenians", "structures/athen/barracks", 78, 32, 35)
see("cavalry_stable", A + "persians", "structures/pers/stable", 78, 32, 35)
see("civic_center", A + "athenians", "structures/athen/civil_centre", 100, 32, 35)
see("defense_tower", A + "romans", "structures/rome/defense_tower", 66, 26, 35)
see("dock", A + "athenians", "structures/athen/dock", 90, 30, 35)
see("forge_iber", A + "iberians", "structures/iber/forge", 62, 32, 35)
see("forge_maur", A + "mauryas", "structures/maur/forge", 62, 32, 35)
see("forge_rome", A + "romans", "structures/rome/forge", 62, 32, 35)
see("fortress_han", A + "han", "structures/han/fortress", 105, 32, 35)
see("fortress_iber", A + "iberians", "structures/iber/fortress", 105, 32, 35)
see("fortress_maur", A + "mauryas", "structures/maur/fortress", 105, 32, 35)
see("outposts", A + "gauls", "structures/gaul/outpost", 62, 24, 35)
see("palisades", "scenarios/third_macedonian_war", "structures/palisades_long", 66, 26, 35)
see("storehouse_2", A + "gauls", "structures/gaul/storehouse", 52, 32, 35)
see("temple_gaul", A + "gauls", "structures/gaul/temple", 78, 30, 35)
see("temple_greek", A + "athenians", "structures/athen/temple", 84, 28, 35)
see("temple_pers", A + "persians", "structures/pers/temple", 84, 30, 35)
see("theater", A + "athenians", "structures/athen/theater", 105, 34, 35)
see("trading", "scenarios/demo_trading", "units/athen/support_trader", 48, 26, 35)
see("city_walls", A + "carthaginians", "structures/cart/wall_gate", 84, 28, 35)
see("elephant_stable", "skirmishes/egypt_3pv3p", "structures/maur/elephant_stable", 84, 32, 35)
see("embassies", A + "carthaginians", "structures/cart/embassy_celtic", 74, 32, 35)
see("wonder_han", A + "han", "structures/han/wonder", 125, 28, 35)
see("army_camp", A + "romans", "structures/rome/army_camp", 105, 34, 35)
see("carth_shipyard", A + "carthaginians", "structures/cart/super_dock", 140, 34, 35)
see("lighthouse", A + "ptolemies", "structures/ptol/lighthouse", 120, 22, 35)
see("meroe_pyramids", A + "kushites", "structures/kush/pyramid_large", 95, 28, 35)
see("persian_architecture", A + "persians", "structures/pers/civil_centre", 105, 30, 35)
see("celtic_war_barge", A + "gauls", "units/gaul/ship_arrow", 62, 24, 35)
see("mauryan_worker_elephant", A + "mauryas", "units/maur/support_elephant", 34, 22, 35)
see("whales", "scenarios/azure_coast_4p", "gaia/fauna_whale_humpback", 48, 28, 35)
see("bananas", "skirmishes/deccan_plateau_2p", "gaia/fruit/banana", 38, 26, 35)
see("savanna_biome", "scenarios/serengeti", "gaia/fauna_elephant_african_bush", 100, 24, 35)
see("treasure", "scenarios/azure_coast_4p", "gaia/treasure/metal", 34, 28, 35)
see("siege_ship", "scenarios/ship_combat_demo", "units/ptol/ship_siege", 84, 26, 35)
see("arrow_ship", "scenarios/ship_combat_demo", "units/mace/ship_arrow", 78, 26, 35)
see("ramming_ship", "scenarios/ship_combat_demo", "units/athen/ship_ram", 74, 24, 35)


# Scenes with a map of their own. Places are given as seen by the camera: to the right and away from it, in units of the world.
TURN = 35
CLOSER = 0.8
GRASS = ("skirmishes/gallic_highlands_2p", (608, 668))
MEADOW = ("skirmishes/farmland_2p", (428, 168))
GREECE = ("skirmishes/greek_acropolis_2p", (428, 548))
DESERT = ("skirmishes/median_oasis_2p", (648, 348))
PERSIA = ("skirmishes/persian_highlands_4p", (988, 468))
INDIA = ("skirmishes/magadha_2p", (548, 388))
EGYPT = ("skirmishes/nile_river_4p", (808, 628))
SAVANNA = ("skirmishes/north_african_savanna_2p", (508, 808))
KUSH = ("skirmishes/butana_steppe_2p", (448, 848))
MACEDON = ("skirmishes/isthmus_of_corinth_2p", (688, 148))
CHINA = ("skirmishes/deccan_plateau_2p", (448, 508))


def put(kind, player, right, away, face=0):
    """One figure; it looks at the camera, with `face` degrees further to the right side of the picture."""
    t = math.radians(TURN)
    return (kind, player, right * math.cos(t) - away * math.sin(t), right * math.sin(t) + away * math.cos(t), math.pi - t - math.radians(face))


def block(kind, player, right, away, wide, deep, gap=2.6, face=0):
    """People in rows. They stand side by side as seen by themselves."""
    f = math.radians(face)
    found = []
    for i in range(wide):
        for j in range(deep):
            a, b = (i - (wide - 1) / 2) * gap, (j - (deep - 1) / 2) * gap
            jitter = ((i * 7 + j * 13) % 5 - 2) * .06
            found.append(put(kind, player, right + a * math.cos(f) + b * math.sin(f) + jitter, away - a * math.sin(f) * -1 + b * math.cos(f) + jitter, face))
    return found


def staged_scene(name, ground, things, distance=50, tilt=24, right=0, away=2, steps=(), clear=46, player=1, **more):
    map, at = ground
    t = math.radians(TURN)
    distance, tilt = distance * CLOSER, tilt - 2
    x, z = at[0] + right * math.cos(t) - away * math.sin(t), at[1] + right * math.sin(t) + away * math.cos(t)
    scene(name, map, f"look:{x:.1f},{z:.1f},{distance},{tilt},{TURN}", *steps, things=things, at=at, clear=clear, player=player, **more)


def house(kind, player, right, away, face=0):
    return [put(kind, player, right, away, face)]


# Buildings whose usual map has nothing but bare earth.
staged_scene("cavalry_stable", PERSIA, house("structures/pers/stable", 1, 0, 6) + block("units/pers/cavalry_javelineer_b", 1, -14, -16, 3, 1, 5, 50) + block("units/pers/cavalry_axeman_b", 1, 12, -17, 2, 1, 5, -30), 74, 30, settings={"civs": ["pers", "athen"]})
staged_scene("defense_tower", MACEDON, house("structures/rome/defense_tower", 1, 0, 0) + block("units/rome/infantry_swordsman_b", 1, -13, -8, 3, 2, 2.6, 20) + house("structures/rome/house", 1, 26, 14), 58, 22, away=5, settings={"civs": ["rome", "mace"]})
staged_scene("forge_maur", INDIA, house("structures/maur/forge", 1, 0, 4) + block("units/maur/infantry_swordsman_b", 1, -14, -9, 3, 1, 3, 30) + [put("units/maur/support_elephant", 1, 16, -9, -50)], 60, 30, settings={"civs": ["maur", "pers"]})
staged_scene("forge_rome", MACEDON, house("structures/rome/forge", 1, 0, 4) + block("units/rome/infantry_spearman_b", 1, -14, -9, 3, 2, 2.6, 40) + block("units/rome/infantry_swordsman_b", 1, 14, -10, 2, 2, 2.6, -40), 60, 30, settings={"civs": ["rome", "mace"]})
staged_scene("fortress_maur", INDIA, house("structures/maur/fortress", 1, 0, 8) + block("units/maur/champion_infantry_maceman", 1, -18, -20, 5, 2, 2.6, 0) + [put("units/maur/champion_elephant", 1, 17, -20, -20), put("units/maur/champion_elephant", 1, 28, -16, -20)], 100, 28, settings={"civs": ["maur", "pers"]}, clear=60)
staged_scene("temple_pers", PERSIA, house("structures/pers/temple", 1, 0, 6) + block("units/pers/support_healer_b", 1, -10, -20, 3, 1, 3.4, 10) + block("units/pers/infantry_spearman_b", 1, 12, -20, 3, 2, 2.6, -10), 82, 28, settings={"civs": ["pers", "athen"]}, clear=56)
staged_scene("army_camp", GRASS, house("structures/rome/army_camp", 1, 0, 10) + block("units/rome/infantry_swordsman_b", 1, -14, -26, 6, 3, 2.6, 0) + [put("units/rome/siege_ram", 1, 12, -26, -25), put("units/rome/hero_scipio", 1, 0, -28, 0)], 100, 32, settings={"civs": ["rome", "gaul"]}, clear=62)
staged_scene("persian_architecture", PERSIA, house("structures/pers/civil_centre", 1, 0, 10) + house("structures/pers/wonder", 1, -62, 46) + block("units/pers/champion_infantry", 1, 0, -26, 8, 2, 2.6, 0), 108, 28, settings={"civs": ["pers", "athen"]}, clear=70)
staged_scene("elephant_stable", INDIA, house("structures/maur/elephant_stable", 1, 0, 8) + [put("units/maur/champion_elephant", 1, -16, -16, 35), put("units/maur/elephant_archer_b", 1, 14, -18, -35), put("units/maur/elephant_archer_b", 1, 25, -12, -35)], 80, 30, settings={"civs": ["maur", "pers"]}, clear=56)
staged_scene("embassies", DESERT, house("structures/cart/embassy_celtic", 1, -24, 8) + house("structures/cart/embassy_italic", 1, 2, 8) + house("structures/cart/embassy_iberian", 1, 28, 8) + block("units/cart/infantry_swordsman_gaul_b", 1, -24, -14, 4, 2, 2.6, 0) + block("units/cart/infantry_spearman_ital_b", 1, 2, -14, 4, 2, 2.6, 0) + block("units/cart/infantry_slinger_iber_b", 1, 28, -14, 4, 2, 2.6, 0), 88, 30, right=2, settings={"civs": ["cart", "rome"]}, clear=64)
staged_scene("wonder_gaul", GRASS, house("structures/gaul/wonder", 1, 0, 14) + block("units/gaul/support_healer_b", 1, -8, -26, 3, 1, 3.4, 0) + block("units/gaul/champion_infantry_swordsman", 1, 12, -26, 5, 2, 2.8, 0), 125, 28, settings={"civs": ["gaul", "rome"]}, clear=74)
staged_scene("shrine", GREECE, house("structures/shrine_greek_01", 0, 0, 4) + block("units/athen/support_healer_b", 1, -8, -13, 2, 1, 3, 20) + block("units/athen/infantry_spearman_b", 1, 9, -13, 3, 1, 2.8, -20), 58, 26, clear=50)
staged_scene("city_walls", DESERT, [t for i in range(-2, 3) for t in (put("structures/cart/wall_tower", 1, i * 40, 8), put("structures/cart/wall_gate" if i == 0 else "structures/cart/wall_long", 1, i * 40 + 20, 8))] + block("units/cart/champion_infantry", 1, 20, -8, 6, 2, 2.6, 0) + house("structures/cart/apartment", 1, -18, 40) + house("structures/cart/temple", 1, 26, 48) + house("structures/cart/apartment", 1, 62, 42), 84, 24, right=16, away=8, settings={"civs": ["cart", "rome"]}, clear=70)
staged_scene("palisades", GRASS, [put("structures/palisades_tower" if i % 3 == 0 else "structures/palisades_medium", 1, i * 8.6 - 34, 3) for i in range(9)] + block("units/gaul/infantry_javelineer_b", 1, -10, 10, 5, 1, 3, 0) + block("units/gaul/infantry_spearman_b", 1, 10, -7, 5, 2, 2.8, 0) + house("structures/gaul/house", 1, -20, 26) + house("structures/gaul/house", 1, 14, 28), 52, 22, away=4, settings={"civs": ["gaul", "rome"]})

# People at work and in battle.
staged_scene("spearmen", GREECE, block("units/athen/infantry_spearman_b", 1, -4, 0, 9, 3, 2.4, 60) + block("units/pers/cavalry_axeman_b", 2, 15, 4, 5, 2, 5, -110), 36, 18, right=2, wait=2.2)
staged_scene("gathering", GRASS, house("structures/gaul/storehouse", 1, -9, 9) + house("structures/gaul/farmstead", 1, 16, 12) + [put("gaia/tree/oak", 0, -23 + 4 * (i % 4), 15 + 5 * (i // 4)) for i in range(8)] + [put("gaia/fruit/berry_01", 0, 8 + 3.4 * i, 1 + i % 2) for i in range(5)] + block("units/gaul/support_female_citizen", 1, 12, -4, 5, 1, 3, 180) + block("units/gaul/infantry_spearman_b", 1, -20, 6, 4, 1, 3, 180), 46, 26, right=-2, away=6, steps=("order:units/gaul/support_female_citizen,Gather,gaia/fruit/berry_01", "order:units/gaul/infantry_spearman_b,Gather,gaia/tree/oak"), wait=6, settings={"civs": ["gaul", "rome"]})
staged_scene("storehouse_1", GREECE, house("structures/athen/storehouse", 1, 0, 6) + [put("gaia/ore/mediterranean_large", 0, -17, 4), put("gaia/rock/greece_small", 0, 17, 4)] + block("units/athen/infantry_spearman_b", 1, -12, -5, 4, 1, 3, 180) + block("units/athen/infantry_slinger_b", 1, 13, -5, 4, 1, 3, 180), 44, 26, away=4, steps=("order:units/athen/infantry_spearman_b,Gather,gaia/ore/mediterranean_large", "order:units/athen/infantry_slinger_b,Gather,gaia/rock/mediterranean_large"), wait=5)
staged_scene("battering_rams_athen", PERSIA, house("structures/pers/barracks", 2, 10, 10) + [put("units/athen/siege_ram", 1, -8, 4, 90), put("units/athen/siege_ram", 1, -6, -6, 60), put("units/athen/siege_ram", 1, 8, -12, 0)] + block("units/athen/infantry_spearman_b", 1, -18, -6, 4, 2, 2.6, 60), 56, 24, right=2, steps=("order:units/athen/siege_ram,Attack,structures/pers/barracks",), wait=6)
staged_scene("battering_rams_kush", KUSH, house("structures/ptol/defense_tower", 2, 12, 6) + [put("units/kush/siege_ram", 1, -8, 4, 70), put("units/kush/siege_ram", 1, 0, -8, 40)] + block("units/kush/infantry_pikeman_b", 1, -18, -4, 4, 2, 2.6, 60), 46, 22, right=2, steps=("order:units/kush/siege_ram,Attack,structures/ptol/defense_tower",), wait=6, settings={"civs": ["kush", "ptol"]})
staged_scene("catapults", MACEDON, [put("units/mace/siege_lithobolos_unpacked", 1, -12, -2, 60), put("units/mace/siege_lithobolos_unpacked", 1, 0, 9, 60), put("units/mace/siege_lithobolos_unpacked", 1, 9, -8, 60)] + block("units/mace/infantry_pikeman_b", 1, 22, 2, 4, 3, 2.6, 60) + house("structures/pers/defense_tower", 2, 62, 30), 48, 22, right=4, steps=("order:units/mace/siege_lithobolos_unpacked,Attack,structures/pers/defense_tower",), wait=5, settings={"civs": ["mace", "pers"]})
staged_scene("ranks_pers", PERSIA, [put(f"units/pers/infantry_spearman_{'bae'[i]}", 1, -6 + 6 * i, 0, 0) for i in range(3)] + [put(f"units/pers/infantry_archer_{'bae'[i]}", 1, -3 + 6 * i, 5, 0) for i in range(3)], 20, 14, away=3, settings={"civs": ["pers", "athen"]})
staged_scene("ranks_han", CHINA, [put(f"units/han/infantry_spearman_{'bae'[i]}", 1, -6 + 6 * i, 0, 0) for i in range(3)] + [put(f"units/han/infantry_crossbowman_{'bae'[i]}", 1, -3 + 6 * i, 5, 0) for i in range(3)], 20, 14, away=3, settings={"civs": ["han", "pers"]})
staged_scene("formations", MACEDON, block("units/rome/infantry_swordsman_b", 1, 0, -2, 12, 4, 2.4, 30) + block("units/rome/infantry_javelineer_b", 1, -10, 14, 10, 2, 2.4, 30) + block("units/rome/cavalry_spearman_b", 1, 26, 10, 3, 3, 5, 30), 56, 26, right=3, away=4, settings={"civs": ["rome", "mace"]})
staged_scene("heroes", PERSIA, [put("units/pers/hero_xerxes_i_chariot", 1, 0, 0, 20)] + block("units/pers/champion_infantry", 1, -11, 2, 4, 3, 2.6, 20) + block("units/pers/champion_infantry", 1, 12, 5, 4, 3, 2.6, 20), 30, 18, away=2, settings={"civs": ["pers", "athen"]})
staged_scene("loot", GRASS, house("structures/gaul/house", 2, -8, 8) + house("structures/gaul/house", 2, 12, 10) + block("units/rome/infantry_swordsman_b", 1, 0, -6, 7, 2, 2.8, 180) + block("units/gaul/infantry_spearman_b", 2, 1, 0, 6, 1, 2.8, 0), 38, 22, away=3, steps=("order:units/rome/infantry_swordsman_b,Attack,units/gaul/infantry_spearman_b",), wait=7, settings={"civs": ["rome", "gaul"]})
staged_scene("pikemen", MACEDON, block("units/mace/infantry_pikeman_b", 1, -4, 0, 8, 4, 2.3, 60) + block("units/pers/cavalry_spearman_b", 2, 18, 0, 5, 2, 5, -70), 34, 18, right=2, wait=3, settings={"civs": ["mace", "pers"]})
staged_scene("war_elephants", SAVANNA, [put("units/cart/champion_elephant", 1, -14 + 9 * (i % 3), -4 + 9 * (i // 3), 65) for i in range(6)] + block("units/rome/infantry_swordsman_b", 2, 17, 2, 7, 3, 2.6, -75), 40, 18, right=2, steps=("order:units/cart/champion_elephant,Attack,units/rome/infantry_swordsman_b",), wait=3.5, settings={"civs": ["cart", "rome"]})
staged_scene("carth_sacred_band", DESERT, block("units/cart/champion_infantry", 1, -5, 0, 7, 3, 2.5, 20) + block("units/cart/champion_cavalry", 1, 14, 4, 3, 2, 5, 20), 32, 18, right=2, settings={"civs": ["cart", "rome"]})
staged_scene("spartan_hoplites", GREECE, block("units/spart/champion_infantry_spear", 1, 0, 0, 10, 4, 2.4, 25), 28, 16, away=1, settings={"civs": ["spart", "pers"]})
staged_scene("ramming_ship", ("scenarios/ship_combat_demo", (700, 800)), [put("units/athen/ship_ram", 1, -30, -4, 80), put("units/athen/ship_ram", 1, -30, 16, 80), put("units/rome/ship_siege", 2, 26, 4, 0)], 74, 24, steps=("order:units/athen/ship_ram,Attack,units/rome/ship_siege",), wait=5, settings={"civs": ["athen", "rome"]})
staged_scene("fire_ship", ("scenarios/ship_combat_demo", (700, 800)), [put("units/gaul/ship_fire_fire", 1, -22, -3, 80), put("units/gaul/ship_fire_fire", 1, -24, 17, 80), put("units/rome/ship_siege", 2, 22, 4, 0), put("units/rome/ship_arrow", 2, 34, 26, -10)], 74, 24, steps=("order:units/gaul/ship_fire_fire,Attack,units/rome/ship_siege",), wait=1.2, settings={"civs": ["gaul", "rome"]})
staged_scene("fishing", ("scenarios/ship_combat_demo", (700, 800)), [put("gaia/fish/generic", 0, -4, 2), put("gaia/fish/generic", 0, 8, 6), put("units/athen/ship_fishing", 1, -13, -5, 60), put("units/athen/ship_fishing", 1, 14, -4, -50), put("units/athen/ship_fishing", 1, 2, 16, 0)], 38, 24, away=3, steps=("order:units/athen/ship_fishing,Gather,gaia/fish/generic",), wait=6)
staged_scene("celtic_war_barge", ("scenarios/ship_combat_demo", (700, 800)), [put("units/gaul/ship_arrow", 1, -26, -6, 70), put("units/gaul/ship_arrow", 1, -22, 18, 70)], 62, 22, steps=("march:units/gaul/ship_arrow,56,22",), wait=2.6, settings={"civs": ["gaul", "rome"]})
staged_scene("nomad_mode", SAVANNA, block("units/kush/support_female_citizen", 1, -7, 0, 4, 1, 3.2, 60) + block("units/kush/infantry_spearman_b", 1, 1, 1, 4, 1, 3.2, 60) + [put("units/kush/cavalry_javelineer_b", 1, 10, -2, 60), put("gaia/treasure/food_jars", 0, 15, 7), put("gaia/treasure/wood", 0, -14, 7)], 34, 16, right=1, away=3, wait=1, settings={"civs": ["kush", "ptol"]})
staged_scene("mauryan_worker_elephant", INDIA, [put("units/maur/support_elephant", 1, -3, 0, 30), put("gaia/ore/india_01", 0, 11, 6)] + block("units/maur/infantry_spearman_b", 1, 6, -4, 3, 1, 3, -20) + block("units/maur/support_female_citizen", 1, -10, -3, 2, 1, 3, 30), 34, 18, away=2, right=1, steps=("order:units/maur/infantry_spearman_b,Gather,gaia/ore/india_01",), wait=4, settings={"civs": ["maur", "pers"]})
staged_scene("briton_war_dog", GRASS, [put("units/brit/war_dog", 1, -13 + 3 * (i % 4), -2 + 3 * (i // 4), 75) for i in range(10)] + block("units/rome/infantry_javelineer_b", 2, 8, 2, 5, 2, 2.8, -80), 27, 18, right=5, steps=("order:units/brit/war_dog,Attack,units/rome/infantry_javelineer_b",), wait=2, settings={"civs": ["brit", "rome"]})
staged_scene("syntagma", MACEDON, block("units/mace/infantry_pikeman_e", 1, 0, 0, 10, 8, 2.1, 40), 36, 20, right=-4, away=-1, steps=("march:units/mace/infantry_pikeman_e,7,-5,syntagma",), wait=5, settings={"civs": ["mace", "pers"]})
staged_scene("siege_tower", PERSIA, [put("units/mace/siege_tower", 1, -14, 0, 60), put("units/mace/siege_tower", 1, 8, 16, 60)] + block("units/mace/champion_infantry_spearman", 1, 8, -8, 6, 2, 2.6, 60), 92, 14, right=4, away=26, settings={"civs": ["mace", "pers"]}, wait=1)
staged_scene("polybolos", EGYPT, [put("units/ptol/siege_polybolos_unpacked", 1, -6, -3, 55), put("units/ptol/siege_polybolos_unpacked", 1, 2, 4, 55)] + block("units/ptol/infantry_pikeman_b", 1, 9, -1, 4, 2, 2.4, 60), 24, 16, right=1, away=1, settings={"civs": ["ptol", "sele"]})
staged_scene("scorpio", GRASS, [put("units/rome/siege_scorpio_unpacked", 1, -6, -3, 55), put("units/rome/siege_scorpio_unpacked", 1, 2, 4, 55)] + block("units/rome/infantry_swordsman_b", 1, 9, -1, 4, 2, 2.4, 60), 24, 16, right=1, away=1, settings={"civs": ["rome", "gaul"]})
staged_scene("give_them_a_volley", INDIA, block("units/maur/infantry_archer_b", 1, -8, 0, 9, 3, 2.7, 65) + block("units/pers/infantry_spearman_b", 2, 34, 12, 8, 3, 2.6, -100), 40, 17, right=1, away=3, steps=("order:units/maur/infantry_archer_b,Attack,units/pers/infantry_spearman_b",), wait=2.4, settings={"civs": ["maur", "pers"]})
staged_scene("meeting", GREECE, house("structures/athen/prytaneion", 1, 4, 20) + [put("units/athen/hero_pericles", 1, -1, -6, 70), put("units/athen/support_healer_b", 1, 3, -4, -80), put("units/athen/support_female_citizen", 1, 5, -8, -110), put("units/athen/infantry_spearman_b", 1, -4, -8, 120), put("units/athen/support_female_citizen", 1, -2, -10, 160), put("units/athen/support_trader", 1, 12, -7, -70)] + block("units/athen/support_female_citizen", 1, -14, -3, 2, 1, 2.4, 60), 34, 18, away=-1, clear=60)
staged_scene("on_the_line", DESERT, [put(kind, 1, -15 + 3.3 * i, 1.2 * (i % 2), 6 * (4 - i)) for i, kind in enumerate(["units/spart/infantry_spearman_b", "units/pers/infantry_spearman_b", "units/han/infantry_spearman_b", "units/kush/infantry_spearman_b", "units/rome/infantry_swordsman_b", "units/gaul/infantry_spearman_b", "units/maur/infantry_spearman_b", "units/cart/infantry_spearman_b", "units/ptol/infantry_pikeman_b", "units/iber/infantry_swordsman_b"])], 27, 13, away=2, settings={"civs": ["athen", "pers"]})
staged_scene("denial", GRASS, [t for i in range(-2, 2) for t in (put("structures/rome/wall_tower", 1, i * 36 + 18, 12), put("structures/rome/wall_gate" if i == -1 else "structures/rome/wall_long", 1, i * 36 + 36, 12))] + block("units/rome/champion_infantry_swordsman_03", 1, 0, 2, 5, 1, 2.8, 0) + [put("units/gaul/support_trader", 2, -3, -13, 175), put("units/gaul/support_trader", 2, 4, -16, 185)] + house("structures/rome/house", 1, -20, 40) + house("structures/rome/temple", 1, 18, 48), 58, 20, away=6, settings={"civs": ["rome", "gaul"]}, clear=70)
scene("go_climb_a_mountain", "skirmishes/alpine_mountains_3p", "look:300,400,170,26,20")


# How to play: with the panels.
PANEL = (.12, .39, .76)
A_ = "structures/athen/"
TOWN = house(A_ + "civil_centre", 1, 0, 14) + house(A_ + "barracks", 1, -42, 18) + house(A_ + "house", 1, 32, 30) + house(A_ + "house", 1, 50, 26) + house(A_ + "storehouse", 1, 40, 0) + house(A_ + "defense_tower", 1, -36, -22) + house(A_ + "market", 1, 0, 56) + block("units/athen/infantry_spearman_b", 1, -4, -18, 6, 3, 2.7, 0) + block("units/athen/infantry_javelineer_b", 1, 16, -18, 4, 2, 2.7, 0) + block("units/athen/cavalry_swordsman_b", 1, -24, -14, 3, 2, 5, 0) + block("units/athen/support_female_citizen", 1, 28, -14, 4, 2, 3, 0) + [put("gaia/tree/oak", 0, 54 + 4 * (i % 3), 2 + 5 * (i // 3)) for i in range(9)]


def lesson(name, *steps, things=TOWN, ground=GREECE, distance=72, tilt=32, right=0, away=2, crop=PANEL, wait=.8, civs=("athen", "pers", "spart"), clear=76, **more):
    staged_scene(name, ground, things, distance / CLOSER, tilt, right, away, steps, clear, hud=True, crop=crop, wait=wait, settings={"civs": list(civs), "Resources": 3000, "PopulationCap": 200, **more.pop("rules", {})}, **more)


CAMP = house(A_ + "barracks", 1, 0, 14) + house(A_ + "house", 1, -36, 26) + house(A_ + "civil_centre", 1, 46, 30) + block("units/athen/infantry_spearman_b", 1, -14, -12, 6, 3, 2.7, 0) + block("units/athen/cavalry_swordsman_b", 1, 20, -12, 3, 2, 5, 0)
lesson("autoqueue", "select:Barracks", "wait:.5", "print:session.toggle_auto_queue(session.game.own('Barracks',false))", "click:1168,1000", "wait:.3", "click:1280,1000", "wait:.3", "move:1500,300", things=CAMP, distance=66)
lesson("batch_training", "select:Barracks", "wait:.5", "hold:Shift", "click:1168,1000,Shift", "release:Shift", "wait:.5", things=CAMP, distance=66, crop=(.2, .36, .8))
lesson("snapping", "select:Infantry", "wait:.3", "print:session.quick.on_key('build.house')", "move:900,560", "hold:Ctrl", "wait:.3", "move:905,565", things=house(A_ + "house", 1, 14, 8) + house(A_ + "house", 1, 31, 8) + house(A_ + "house", 1, 48, 8) + house(A_ + "civil_centre", 1, 26, 52) + block("units/athen/infantry_spearman_b", 1, -14, -14, 4, 2, 2.7, 60), right=14, away=8, crop=(.14, .12, .8), distance=62)
lesson("building_control", "select:Tower", "wait:.3", "click:1250,640,right", things=house(A_ + "defense_tower", 1, -10, 4) + block("units/pers/infantry_spearman_b", 2, 26, 12, 4, 2, 2.8, -60) + house(A_ + "house", 1, -36, 24), distance=66, away=2, wait=1.2)
see("dates", "scenarios/gold_rush", "gaia/fruit/date", 46, 24, 35, 0, 6)
see("grapes", "scenarios/arcadia", "gaia/fruit/grapes", 24, 24, 35)
see("berries", A + "gauls", "gaia/fruit/berry_01", 26, 24, 35)
lesson("barter", "select:Market", "wait:.3", "open:trade", away=30, crop=(.18, .12, .64))
lesson("town_bell", "select:CivCentre", away=10)
lesson("idle_units", "order:units/athen/support_female_citizen,Gather,gaia/tree/oak", "wait:2", "hold:I", "drag:250,150,1700,900", "wait:.4", "release:I", crop=(.1, .37, .78))
lesson("control_groups", "select:Infantry", "key:Ctrl+1", "select:Cavalry", "key:Ctrl+2", "select:FemaleCitizen", "key:Ctrl+3", "select:Infantry", crop=(0, .2, 1), away=-4, distance=62)
lesson("tributes", "open:diplomacy", crop=(.18, .12, .64))
lesson("default_formation", "select:Infantry", away=-6, distance=60)
lesson("freehand_position", "select:Infantry", "hold:Shift", "release:Shift", "drag:560,860,1420,640,right", crop=(.12, .3, .76), wait=1.2, away=-10, distance=64)
lesson("order_one_unit", "select:Infantry", "hold:Alt", "click:1450,560,right", "wait:1.4", "release:Alt", crop=(.12, .3, .76), wait=.1, away=-10, distance=64)
lesson("diplomacy_colors", "key:Alt+X", things=house(A_ + "civil_centre", 1, -30, 20) + house("structures/pers/civil_centre", 2, 60, 30) + house("structures/spart/barracks", 3, -20, 70) + block("units/athen/infantry_spearman_b", 1, -20, -16, 6, 3, 2.7, 60) + block("units/pers/infantry_spearman_b", 2, 20, -10, 6, 3, 2.7, -60) + block("units/spart/infantry_spearman_b", 3, -28, -2, 6, 2, 2.7, 60), distance=92, crop=(0, .2, 1), clear=90, rules={"PlayerDataTeams": 1})
lesson("territory_extend", things=house(A_ + "civil_centre", 1, -30, 6) + house(A_ + "barracks", 1, 74, 10) + house(A_ + "house", 1, -4, 40) + [put("gaia/ore/mediterranean_large", 0, 104, 0), put("gaia/rock/mediterranean_large", 0, 100, 24)], distance=170, tilt=48, right=30, crop=(0, .1, 1), clear=100)
lesson("resource_lost", "order:units/athen/infantry_spearman_b,Gather,gaia/tree/oak", "wait:14", "order:units/athen/infantry_spearman_b,Return,structures/athen/storehouse", things=house(A_ + "storehouse", 1, 0, 8) + [put("gaia/tree/oak", 0, -20 - 4 * (i % 3), 2 + 5 * (i // 3)) for i in range(9)] + block("units/athen/infantry_spearman_b", 1, -14, -2, 6, 1, 2.7, 0), distance=36, tilt=24, crop=(0, .1, 1), wait=1.6)
lesson("select_wounded_units", "wait:3.5", "hold:O", "drag:250,150,1700,900", "wait:.3", "release:O", "print:session.stage.set('bar_mode',1)", things=block("units/athen/infantry_spearman_b", 1, -8, 0, 8, 3, 2.5, 60) + block("units/pers/cavalry_axeman_b", 2, 7, 6, 4, 1, 5, -110) + house(A_ + "house", 1, -26, 24), distance=44, tilt=26, right=-4, away=7, crop=(.12, .39, .76))
lesson("queue_orders", "select:Cavalry", "click:600,620,right", "wait:.1", "click:1000,780,right,Shift", "wait:.1", "click:1330,760,right,Shift", "wait:.1", "click:1520,300,right,Shift", crop=(.12, .1, .76), wait=.3)
lesson("resource_counter", "order:units/athen/support_female_citizen,Gather,gaia/tree/oak", crop=(0, 0, .44), wait=3, away=-6)
lesson("territory_decay", "select:Barracks", things=house("structures/pers/civil_centre", 2, 34, 30) + house(A_ + "barracks", 1, -26, 0) + house(A_ + "civil_centre", 1, -240, -20), distance=90, right=-6, away=-6, wait=14)
lesson("map_flare", "print:session.flare(session.stage.place_of(session.game.own('Storehouse',false)[0]))", crop=(0, .2, 1), right=10, away=10, wait=.45)


# The picture behind the name of the game while it starts, see tools/icons/splash.py. Not a tip.
EVENING = {"SkySet": "sunset", "SunColor": (1.0, .62, .34), "SunElevation": .24, "SunRotation": 1.0, "AmbientColor": (.40, .38, .48)}
ARMY = block("units/spart/champion_infantry_spear", 1, -9, 0, 8, 7, 2.3, 78) + block("units/spart/infantry_spearman_e", 1, -30, 6, 6, 8, 2.4, 78) + [put("units/spart/hero_leonidas", 1, 2.5, -3.5, 70)] + block("units/spart/cavalry_javelineer_e", 1, -20, 27, 5, 3, 5, 78)
FOES = block("units/pers/champion_infantry", 2, 34, 4, 7, 8, 2.4, -78) + block("units/pers/cavalry_axeman_e", 2, 42, 26, 6, 3, 5, -78) + [put("units/pers/champion_elephant", 2, 56, 12 + 11 * i, -78) for i in range(3)]
scene_town = house("structures/athen/temple", 1, -26, 78, 20) + house("structures/spart/civil_centre", 1, 34, 104, -10) + house("structures/spart/house", 1, -66, 84) + house("structures/spart/house", 1, 4, 100) + house("structures/athen/theater", 1, 76, 96)
staged_scene("splash", GREECE, ARMY + FOES + scene_town, 74 / CLOSER, 5.5, 9, 34, clear=130, light=EVENING, settings={"civs": ["spart", "pers"]}, wait=1.3)
staged_scene("splash_b", GREECE, ARMY + FOES + scene_town, 62 / CLOSER, 6.5, 7, 28, clear=130, light=EVENING, settings={"civs": ["spart", "pers"]}, wait=2)
