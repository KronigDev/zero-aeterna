//! Caledonian Meadows: Fertile lands surrounded by harsh terrain.
use super::common::*;
use crate::map::{MAX_HEIGHT, MIN_HEIGHT};
use crate::wilderness::{Farm, FirstResources, Layer, Wilderness, ground};

pub fn generate(map: &RandomMap) {
    map.start(0, "whiteness");
    map.biome_named("generic/alpine");
    map.set_fog_color(0.8, 0.8, 0.8);
    map.set_water_murkiness(0.4);

    let bushes = [
        "actor|props/flora/bush.xml",
        "actor|props/flora/bush_dry_a.xml",
        "actor|props/flora/bush_highlands.xml",
        "actor|props/flora/bush_tempe_a.xml",
        "actor|props/flora/bush_tempe_b.xml",
        "actor|props/flora/ferns.xml",
    ];
    let rocks = [
        "actor|geology/gray1.xml",
        "actor|geology/gray_rock1.xml",
        "actor|geology/highland1.xml",
        "actor|geology/highland2.xml",
        "actor|geology/highland3.xml",
        "actor|geology/highland_c.xml",
        "actor|geology/highland_d.xml",
        "actor|geology/highland_e.xml",
    ];
    let wilderness = Wilderness {
        mine_decoration: [&rocks[..], &bushes].concat(),
        grove_centers: vec!["structures/gaul/outpost", "gaia/tree/oak_new"],
        trees: vec!["gaia/tree/bush_temperate", "gaia/tree/euro_beech"],
        undergrowth: [
            &["actor|geology/highland1_moss.xml", "actor|geology/highland2_moss.xml"][..],
            &bushes,
        ]
        .concat(),
        grove_ground: "temp_grass_plants".into(),
        camp: vec![
            "gaia/treasure/metal",
            "gaia/treasure/standing_stone",
            "units/brit/infantry_slinger_b",
            "units/brit/infantry_javelineer_b",
            "units/gaul/infantry_slinger_b",
            "units/gaul/infantry_javelineer_b",
            "units/gaul/champion_fanatic",
            "actor|props/special/common/waypoint_flag_factions.xml",
            "actor|props/special/eyecandy/barrel_a.xml",
            "actor|props/special/eyecandy/basket_celt_a.xml",
            "actor|props/special/eyecandy/crate_a.xml",
            "actor|props/special/eyecandy/dummy_a.xml",
            "actor|props/special/eyecandy/handcart_1.xml",
            "actor|props/special/eyecandy/handcart_1_broken.xml",
            "actor|props/special/eyecandy/sack_1.xml",
            "actor|props/special/eyecandy/sack_1_rough.xml",
        ],
        farm: Farm::new(map, "structures/brit/farmstead", "gaia/fauna_sheep"),
    };
    let first_resources = FirstResources {
        stone: "gaia/rock/temperate_large",
        stone_distance: 12.0,
        metal: "gaia/ore/temperate_large",
        metal_distance: 13.0,
        food: vec!["gaia/fruit/berry_01", "gaia/fauna_chicken", "gaia/fauna_chicken"],
        distance: (10.0, 15.0),
    };

    let steepness = (map.size() + 256.0) / 768.0 / 4.0;
    let (lowest, highest) = (MIN_HEIGHT * steepness, MAX_HEIGHT * steepness);
    // How much water there is differs a lot from map to map
    let average_water_coverage = 1.0 / 5.0;
    let sea = lowest + average_water_coverage * (highest - lowest);
    map.set_water_height(sea - MIN_HEIGHT);

    let middle = (lowest + highest) / 2.0;
    map.shape_by_grid(lowest, highest, [[middle; 2]; 2], 0.8);
    map.log("Apply erosion");
    for _ in 0..5 {
        map.erode(0.1);
    }
    map.rescale_heights(lowest, highest);
    map.progress(25);

    let below_sea = |share: f64| lowest + share * (sea - lowest);
    let above_sea = |share: f64| sea + share * (highest - sea);
    let shore_height = above_sea(1.0 / 8.0);
    let low_height = above_sea(2.0 / 8.0);
    let player_height = above_sea(3.0 / 8.0);
    let high_height = above_sea(4.0 / 8.0);
    let layers = [
        // Deep water
        Layer {
            highest: below_sea(1.0 / 3.0),
            flat: ground(
                ["shoreline_stoney_a"],
                ["gaia/fish/generic", "actor|geology/stone_granite_boulder.xml"],
                0.02,
            ),
            steep: ground(["alpine_mountainside"], ["gaia/fish/generic"], 0.1),
        },
        // Medium water
        Layer {
            highest: below_sea(2.0 / 3.0),
            flat: ground(
                ["shoreline_stoney_a", "alpine_shore_rocks"],
                ["actor|geology/stone_granite_boulder.xml", "actor|geology/stone_granite_med.xml"],
                0.03,
            ),
            steep: ground(["alpine_mountainside"], [], 0.0),
        },
        // Shallow water
        Layer {
            highest: sea,
            flat: ground(
                ["alpine_shore_rocks"],
                [
                    "actor|props/flora/reeds_pond_dry.xml",
                    "actor|geology/stone_granite_large.xml",
                    "actor|geology/stone_granite_med.xml",
                    "actor|props/flora/reeds_pond_lush_b.xml",
                ],
                0.2,
            ),
            steep: ground(
                ["alpine_mountainside"],
                ["actor|props/flora/reeds_pond_dry.xml", "actor|geology/stone_granite_med.xml"],
                0.1,
            ),
        },
        // Shore
        Layer {
            highest: shore_height,
            flat: ground(
                ["alpine_shore_rocks_grass_50", "alpine_grass_rocky"],
                [
                    "gaia/tree/pine",
                    "gaia/tree/bush_badlands",
                    "actor|geology/highland1_moss.xml",
                    "actor|props/flora/grass_soft_tuft_a.xml",
                    "actor|props/flora/bush.xml",
                ],
                0.3,
            ),
            steep: ground(["alpine_mountainside"], ["actor|props/flora/grass_soft_tuft_a.xml"], 0.1),
        },
        // Low ground
        Layer {
            highest: low_height,
            flat: ground(
                ["alpine_dirt_grass_50", "alpine_grass_rocky"],
                [
                    "actor|geology/stone_granite_med.xml",
                    "actor|props/flora/grass_soft_tuft_a.xml",
                    "actor|props/flora/bush.xml",
                    "actor|props/flora/grass_medit_flowering_tall.xml",
                ],
                0.2,
            ),
            steep: ground(
                ["alpine_grass_rocky"],
                ["actor|geology/stone_granite_med.xml", "actor|props/flora/grass_soft_tuft_a.xml"],
                0.1,
            ),
        },
        // Players and paths
        Layer {
            highest: player_height,
            flat: ground(
                ["new_alpine_grass_c", "new_alpine_grass_b", "new_alpine_grass_d"],
                [
                    "actor|geology/stone_granite_small.xml",
                    "actor|props/flora/grass_soft_small.xml",
                    "actor|props/flora/grass_medit_flowering_tall.xml",
                ],
                0.2,
            ),
            steep: ground(
                ["alpine_grass_rocky"],
                ["actor|geology/stone_granite_small.xml", "actor|props/flora/grass_soft_small.xml"],
                0.1,
            ),
        },
        // High ground
        Layer {
            highest: high_height,
            flat: ground(
                ["new_alpine_grass_a", "alpine_grass_rocky"],
                [
                    "actor|geology/stone_granite_med.xml",
                    "actor|props/flora/grass_tufts_a.xml",
                    "actor|props/flora/bush_highlands.xml",
                    "actor|props/flora/grass_medit_flowering_tall.xml",
                ],
                0.2,
            ),
            steep: ground(
                ["alpine_grass_rocky"],
                ["actor|geology/stone_granite_med.xml", "actor|props/flora/grass_tufts_a.xml"],
                0.1,
            ),
        },
        // Lower forest border
        Layer {
            highest: above_sea(5.0 / 8.0),
            flat: ground(
                ["new_alpine_grass_mossy", "alpine_grass_rocky"],
                [
                    "gaia/tree/pine",
                    "gaia/tree/oak",
                    "actor|props/flora/grass_tufts_a.xml",
                    "gaia/fruit/berry_01",
                    "actor|geology/highland2_moss.xml",
                    "gaia/fauna_goat",
                    "actor|props/flora/bush_tempe_underbrush.xml",
                ],
                0.3,
            ),
            steep: ground(
                ["alpine_cliff_c"],
                ["actor|props/flora/grass_tufts_a.xml", "actor|geology/highland2_moss.xml"],
                0.1,
            ),
        },
        // Forest
        Layer {
            highest: above_sea(6.0 / 8.0),
            flat: ground(
                ["alpine_forrestfloor"],
                [
                    "gaia/tree/pine",
                    "gaia/tree/pine",
                    "gaia/tree/pine",
                    "gaia/tree/pine",
                    "actor|geology/highland2_moss.xml",
                    "actor|props/flora/bush_highlands.xml",
                ],
                0.5,
            ),
            steep: ground(
                ["alpine_cliff_c"],
                ["actor|geology/highland2_moss.xml", "actor|geology/stone_granite_med.xml"],
                0.1,
            ),
        },
        // Upper forest border
        Layer {
            highest: above_sea(7.0 / 8.0),
            flat: ground(
                ["alpine_forrestfloor_snow", "new_alpine_grass_dirt_a"],
                ["gaia/tree/pine", "actor|geology/snow1.xml"],
                0.3,
            ),
            steep: ground(
                ["alpine_cliff_b"],
                ["actor|geology/stone_granite_med.xml", "actor|geology/snow1.xml"],
                0.1,
            ),
        },
        // Hilltop
        Layer {
            highest: above_sea(1.0),
            flat: ground(["alpine_cliff_a", "alpine_cliff_snow"], ["actor|geology/highland1.xml"], 0.05),
            steep: ground(["alpine_cliff_c"], [], 0.0),
        },
    ];

    let players = map.place_on_round_trip(&map.start_places_by_height(low_height, player_height, 30.0));
    let places = &players.positions;
    map.progress(30);

    map.log("Smoothing player locations");
    for &position in places {
        map.create_area(disk(35).at(position), level(map.height(position), 35), ANYWHERE);
    }

    map.log("Creating paths between players");
    let path = map.new_class();
    for i in 0..places.len() {
        map.create_area(
            RandomPath {
                start: places[i],
                end: places[(i + 1) % places.len()],
                width: 4.0,
                gap: 2.0,
                blended: false,
            },
            (
                cover("road_rome_a"),
                Blend {
                    height: (low_height + player_height) / 2.0,
                    share: 0.4,
                },
                mark(path),
            ),
            ANYWHERE,
        );
    }
    map.log("Smoothing paths");
    map.create_area(Everywhere, smooth(5, 1.0, 1), near(path, 5));
    map.progress(45);

    map.log("Determining resource locations");
    let taken: Vec<_> = places.iter().map(|place| (*place, 30.0)).collect();
    let resource_places = map.places_by_height((shore_height + low_height) / 2.0, (player_height + high_height) / 2.0, &taken);
    map.progress(55);

    map.paint_layers(lowest, &layers, 0.4, avoid![path, 0]);
    map.progress(80);

    map.log("Placing players");
    if map.settings.nomad {
        map.place_nomads(map.new_class(), height(low_height, player_height));
    } else {
        for (&player, &position) in players.ids.iter().zip(places) {
            map.place_starting_entities(position, player, Defence::Walls);
            map.place_first_resources(&wilderness, &first_resources, position);
        }
    }

    map.log("Placing resources, farmsteads, groves and camps");
    for (i, &place) in resource_places.iter().enumerate() {
        match i % if map.settings.nomad { 4 } else { 5 } {
            0 => map.place_wild_mine(&wilderness, place, "gaia/rock/temperate_large_02"),
            1 => map.place_wild_mine(&wilderness, place, "gaia/ore/temperate_large"),
            2 => map.place_farm(&wilderness, place),
            3 => map.place_grove(&wilderness, place),
            _ => map.place_camp(&wilderness, place),
        }
    }
}
