//! Wild Lake: A lake surrounded by hills.
use super::common::*;
use crate::map::{MAX_HEIGHT, MIN_HEIGHT};
use crate::wilderness::{Farm, FirstResources, Layer, Wilderness, ground};

pub fn generate(map: &RandomMap) {
    map.start(0, "whiteness");
    let biome = map.biome();
    let (farmstead, farm_animal, mercenary_camp, guards) = match biome.id {
        "generic/aegean" => (
            "structures/iber/farmstead",
            "gaia/fauna_pig",
            "structures/merc_camp_egyptian",
            [
                "units/iber/infantry_javelineer_b",
                "units/iber/cavalry_spearman_e",
                "units/iber/infantry_slinger_a",
                "units/iber/champion_infantry_swordsman",
            ],
        ),
        "generic/alpine" => (
            "structures/rome/farmstead",
            "gaia/fauna_goat",
            "structures/ptol/mercenary_camp",
            [
                "units/rome/infantry_swordsman_b",
                "units/rome/cavalry_spearman_e",
                "units/rome/infantry_javelineer_a",
                "units/rome/champion_infantry_swordsman",
            ],
        ),
        "generic/arctic" => (
            "structures/brit/farmstead",
            "gaia/fauna_sheep",
            "structures/ptol/mercenary_camp",
            [
                "units/brit/infantry_javelineer_b",
                "units/brit/cavalry_swordsman_e",
                "units/brit/infantry_slinger_a",
                "units/brit/champion_infantry_swordsman",
            ],
        ),
        "generic/autumn" => (
            "structures/gaul/farmstead",
            "gaia/fauna_horse",
            "structures/ptol/mercenary_camp",
            [
                "units/gaul/infantry_javelineer_b",
                "units/gaul/cavalry_swordsman_e",
                "units/gaul/infantry_slinger_a",
                "units/gaul/champion_infantry_swordsman",
            ],
        ),
        "generic/india" => (
            "structures/ptol/farmstead",
            "gaia/fauna_camel",
            "structures/merc_camp_egyptian",
            [
                "units/ptol/infantry_javelineer_b",
                "units/ptol/cavalry_archer_e",
                "units/ptol/infantry_slinger_a",
                "units/ptol/champion_infantry_pikeman",
            ],
        ),
        "generic/nubia" => (
            "structures/kush/farmstead",
            "gaia/fauna_camel",
            "structures/ptol/mercenary_camp",
            [
                "units/kush/infantry_javelineer_merc_b",
                "units/kush/cavalry_javelineer_merc_b",
                "units/kush/infantry_maceman_merc_a",
                "units/kush/champion_infantry_amun",
            ],
        ),
        "generic/sahara" => (
            "structures/pers/farmstead",
            "gaia/fauna_camel",
            "structures/ptol/mercenary_camp",
            [
                "units/pers/infantry_javelineer_b",
                "units/pers/cavalry_axeman_e",
                "units/pers/infantry_archer_a",
                "units/pers/champion_infantry",
            ],
        ),
        "generic/savanna" => (
            "structures/sele/farmstead",
            "gaia/fauna_horse",
            "structures/merc_camp_egyptian",
            [
                "units/sele/infantry_javelineer_b",
                "units/sele/cavalry_spearman_merc_e",
                "units/sele/infantry_spearman_a",
                "units/sele/champion_infantry_swordsman",
            ],
        ),
        "generic/steppe" => (
            "structures/sele/farmstead",
            "gaia/fauna_horse",
            "structures/ptol/mercenary_camp",
            [
                "units/sele/infantry_javelineer_b",
                "units/sele/cavalry_spearman_merc_e",
                "units/sele/infantry_spearman_a",
                "units/sele/champion_infantry_swordsman",
            ],
        ),
        _ => (
            "structures/mace/farmstead",
            "gaia/fauna_pig",
            "structures/merc_camp_egyptian",
            [
                "units/mace/infantry_javelineer_b",
                "units/mace/cavalry_spearman_e",
                "units/mace/infantry_archer_a",
                "units/mace/champion_infantry_spearman",
            ],
        ),
    };
    let mercenaries = [(mercenary_camp, 1), (guards[0], 4), (guards[1], 3), (guards[2], 4), (guards[3], 3)];
    let camp_treasures = [
        "gaia/treasure/metal",
        "gaia/treasure/standing_stone",
        "actor|props/special/common/waypoint_flag_factions.xml",
        "actor|props/special/eyecandy/barrel_a.xml",
        "actor|props/special/eyecandy/basket_celt_a.xml",
        "actor|props/special/eyecandy/crate_a.xml",
        "actor|props/special/eyecandy/dummy_a.xml",
        "actor|props/special/eyecandy/handcart_1.xml",
        "actor|props/special/eyecandy/handcart_1_broken.xml",
        "actor|props/special/eyecandy/sack_1.xml",
        "actor|props/special/eyecandy/sack_1_rough.xml",
    ];
    let plants = [
        biome.grass, biome.grass_short, biome.rock_large, biome.rock_medium, biome.bush_medium, biome.bush_small,
    ];
    let small_plants = [biome.grass_short, biome.rock_medium, biome.bush_small];
    let wilderness = Wilderness {
        mine_decoration: plants.to_vec(),
        grove_centers: vec!["structures/gaul/outpost", biome.tree1],
        trees: [
            vec![biome.tree1; 5],
            vec![biome.tree2; 4],
            vec![biome.tree3; 3],
            vec![biome.tree4; 2],
            vec![biome.tree5],
        ]
        .concat(),
        undergrowth: vec![biome.grass, biome.rock_medium, biome.bush_medium],
        grove_ground: biome.forest_floor1.into(),
        camp: [&camp_treasures[..], &guards].concat(),
        farm: Farm::new(map, farmstead, farm_animal),
    };
    let first_resources = FirstResources {
        stone: biome.stone_large,
        stone_distance: 10.0,
        metal: biome.metal_large,
        metal_distance: 10.0,
        food: vec![biome.fruit_bush, biome.starting_animal],
        distance: (8.0, 12.0),
    };
    let camp_class = map.new_class();

    let steepness = (map.size() + 512.0) / 1024.0 / 5.0;
    let (lowest, highest) = (MIN_HEIGHT * steepness, MAX_HEIGHT * steepness);
    // How much water there is differs a lot from map to map
    let average_water_coverage = 1.0 / 5.0;
    let sea = lowest + average_water_coverage * (highest - lowest);
    map.set_water_height(sea - MIN_HEIGHT);

    // A lake in the middle
    let middle = (lowest + highest) / 2.0;
    if map.size() < 256.0 {
        map.shape_by_grid(lowest, highest, lake_grid::<5>(lowest, middle), 0.8);
    } else if map.size() < 384.0 {
        map.shape_by_grid(lowest, highest, lake_grid::<6>(lowest, middle), 0.8);
    } else {
        map.shape_by_grid(lowest, highest, lake_grid::<8>(lowest, middle), 0.8);
    }
    map.log("Eroding map");
    for _ in 0..5 {
        map.erode(0.1);
    }
    map.log("Smoothing map");
    map.create_area(Everywhere, smooth(1, 0.5, map.side().div_ceil(128) + 1), ANYWHERE);
    map.log("Rescaling map");
    map.rescale_heights(lowest, highest);
    map.progress(25);

    let above_sea = |share: f64| sea + share * (highest - sea);
    let shore_height = above_sea(2.0 / 8.0);
    let low_height = above_sea(3.0 / 8.0);
    let player_height = above_sea(4.0 / 8.0);
    let high_height = above_sea(6.0 / 8.0);
    let cliff = |density: f64| ground(biome.cliff.textures(), small_plants, density);
    let forest_edge = [
        vec![biome.tree1; 15],
        vec![biome.tree2; 15],
        vec![biome.main_huntable_animal],
        vec![biome.grass; 2],
        vec![biome.rock_medium; 8],
        vec![biome.bush_medium; 8],
    ];
    let layers = [
        // Deep water
        Layer {
            highest: lowest + 3.0 / 4.0 * (sea - lowest),
            flat: ground(biome.water.textures(), [biome.fish], 0.005),
            steep: ground(biome.water.textures(), [biome.fish], 0.01),
        },
        // Shallow water
        Layer {
            highest: sea,
            flat: ground(biome.water.textures(), [biome.lilies, biome.reeds], 0.3),
            steep: ground(biome.water.textures(), [biome.lilies], 0.1),
        },
        // Shore
        Layer {
            highest: shore_height,
            flat: ground(biome.shore.textures(), forest_edge.concat(), 0.3),
            steep: cliff(0.05),
        },
        // Low ground
        Layer {
            highest: low_height,
            flat: ground(biome.tier1_terrain.textures(), plants, 0.07),
            steep: cliff(0.05),
        },
        // Players and paths
        Layer {
            highest: player_height,
            flat: ground(biome.main_terrain.textures(), plants, 0.07),
            steep: cliff(0.05),
        },
        // High ground
        Layer {
            highest: high_height,
            flat: ground(biome.tier2_terrain.textures(), plants, 0.07),
            steep: cliff(0.05),
        },
        // Lower forest border
        Layer {
            highest: above_sea(7.0 / 8.0),
            flat: ground(
                biome.dirt.textures(),
                [
                    biome.tree1,
                    biome.tree1,
                    biome.tree3,
                    biome.tree3,
                    biome.fruit_bush,
                    biome.secondary_huntable_animal,
                    biome.grass,
                    biome.grass,
                    biome.rock_medium,
                    biome.rock_medium,
                    biome.bush_medium,
                    biome.bush_medium,
                ],
                0.25,
            ),
            steep: cliff(0.1),
        },
        // Forest
        Layer {
            highest,
            flat: ground(
                [biome.forest_floor1],
                [
                    biome.tree1, biome.tree2, biome.tree3, biome.tree4, biome.tree5, biome.dead_tree, biome.grass, biome.rock_medium,
                    biome.bush_medium,
                ],
                0.3,
            ),
            steep: cliff(0.1),
        },
    ];

    map.log("Chosing starting locations");
    let players = map.place_on_round_trip(&map.start_places_by_height(low_height, player_height, 30.0));
    map.log("Smoothing starting locations before height calculation");
    for &position in &players.positions {
        let area = clump(disk_area(20), 0.8, 0.8, f64::INFINITY).at(position);
        map.create_area(area, level(map.height(position), 20), ANYWHERE);
    }
    map.progress(30);
    map.paint_layers(lowest, &layers, 0.5, ANYWHERE);
    map.progress(40);

    map.log("Placing resources");
    let taken: Vec<_> = players.positions.iter().map(|place| (*place, 30.0)).collect();
    let resource_places = map.places_by_height((shore_height + low_height) / 2.0, (player_height + high_height) / 2.0, &taken);
    map.progress(55);

    map.log("Placing players");
    if map.settings.nomad {
        map.place_nomads(map.new_class(), height(low_height, player_height) & avoid![camp_class, 8]);
    } else {
        let defence = if map.size() > 192.0 { Defence::Walls } else { Defence::None };
        for (&player, &position) in players.ids.iter().zip(&players.positions) {
            map.place_starting_entities(position, player, defence);
            map.place_first_resources(&wilderness, &first_resources, position);
        }
    }

    let mut mercenary_camps = if map.settings.nomad { 0.0 } else { (map.size() / 256.0).ceil() };
    map.log(&format!("Placing at most {mercenary_camps} mercenary camps"));
    for (i, &place) in resource_places.iter().enumerate() {
        let radius = match i % if map.settings.nomad { 4 } else { 5 } {
            0 => {
                map.place_wild_mine(&wilderness, place, biome.stone_large);
                continue;
            }
            1 => {
                map.place_wild_mine(&wilderness, place, biome.metal_large);
                continue;
            }
            2 => {
                map.place_grove(&wilderness, place);
                continue;
            }
            3 => {
                map.place_camp(&wilderness, place);
                map.mark_civic_centre(place, camp_class);
                5.0
            }
            _ if mercenary_camps > 0.0 => {
                map.place_entities(place, 0, &mercenaries, 6);
                mercenary_camps -= 1.0;
                15.0
            }
            _ => {
                map.place_farm(&wilderness, place);
                10.0
            }
        };
        map.create_area(disk(radius).at(place), level(map.height(place), radius / 3.0), ANYWHERE);
    }
}

/// Heights with a low part in the middle.
fn lake_grid<const N: usize>(low: f64, high: f64) -> [[f64; N]; N] {
    let mut grid = [[high; N]; N];
    for row in &mut grid[(N - 1) / 2..=N / 2] {
        row[(N - 1) / 2..=N / 2].fill(low);
    }
    grid
}
