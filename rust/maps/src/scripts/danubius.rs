//! Danubius: Players start along the banks of the river Danube in the period following the expansion into Pannonia by the Celtic Boii
//! tribe.
use super::common::*;
use crate::walls::{WallStyle, piece};

pub fn generate(map: &RandomMap) {
    let day = if map.settings.daytime.is_empty() {
        map.random.chance(2.0 / 3.0)
    } else {
        map.settings.daytime == "day"
    };

    // Spawn ships away from the shoreline, but patrol close to the shoreline
    let trigger_point_ship_spawn = "trigger/trigger_point_A";
    let trigger_point_ship_patrol = "trigger/trigger_point_B";
    let trigger_point_ship_unload_left = "trigger/trigger_point_C";
    let trigger_point_ship_unload_right = "trigger/trigger_point_D";
    let trigger_point_land_patrol_left = "trigger/trigger_point_E";
    let trigger_point_land_patrol_right = "trigger/trigger_point_F";
    let trigger_point_cc_attacker_patrol_left = "trigger/trigger_point_G";
    let trigger_point_cc_attacker_patrol_right = "trigger/trigger_point_H";
    let trigger_point_river_direction = "trigger/trigger_point_I";
    let primary = mix!["temp_grass_aut", "temp_grass_plants_aut", "temp_grass_c_aut", "temp_grass_d_aut"];
    let road = "steppe_river_rocks";
    let island = mix!["temp_grass_long_b_aut", "temp_grass_plants_aut", "temp_forestfloor_aut"];
    let cliff = "temp_cliff_a";
    let forest_floor = "temp_forestfloor_aut";
    let grass = "medit_shrubs_golden";
    let grass2 = "grass_mediterranean_dry_1024test";
    let grass3 = "medit_grass_field_b";
    let shore = "temp_dirt_gravel_b";
    let water = "steppe_river_rocks_wet";
    let sea_depths = "medit_sea_depths";
    let berry_bush = "gaia/fruit/berry_01";
    let deer = "gaia/fauna_deer";
    let fish = "gaia/fish/generic";
    let sheep = "gaia/fauna_sheep";
    let goat = "gaia/fauna_goat";
    let wolf = "gaia/fauna_wolf";
    let hawk = "birds/buzzard";
    let rabbit = "gaia/fauna_rabbit";
    let boar = "gaia/fauna_boar";
    let bear = "gaia/fauna_bear_brown";
    let stone_large = "gaia/rock/temperate_large";
    let stone_ruins = "gaia/ruins/standing_stone";
    let metal_large = "gaia/ore/mediterranean_large";
    let apple = "gaia/fruit/apple";
    let acacia = "gaia/tree/acacia";
    let oak = "gaia/tree/oak_aut";
    let oak2 = "gaia/tree/oak_aut_new";
    let oak3 = "gaia/tree/oak_dead";
    let oak4 = "gaia/tree/oak";
    let popolar = "gaia/tree/poplar_lombardy";
    let beech = "gaia/tree/euro_beech_aut";
    let beech2 = "gaia/tree/euro_beech";
    let treasures = [
        "gaia/treasure/food_barrel",
        "gaia/treasure/food_bin",
        "gaia/treasure/stone",
        "gaia/treasure/wood",
        "gaia/treasure/metal",
    ];

    // Disable capturing on all parts of the village except the
    // civic center and buildings occurring outside of the village
    let civic_center = "structures/gaul/civil_centre";
    let tower = "structures/gaul/defense_tower";
    let outpost = "structures/gaul/outpost";
    let temple = "uncapturable|structures/gaul/temple";
    let tavern = "uncapturable|structures/gaul/tavern";
    let house = "uncapturable|structures/gaul/house";
    let long_house = "uncapturable|structures/celt_longhouse";
    let hut = "uncapturable|structures/celt_hut";
    let sentry_tower = "uncapturable|structures/gaul/sentry_tower";
    let watch_tower = "uncapturable|structures/palisades_watchtower";
    let palisade_tall_spikes = "uncapturable|structures/palisades_spikes_tall";
    let palisade_angle_spikes = "uncapturable|structures/palisades_spike_angle";
    let palisade_curve = "uncapturable|structures/palisades_curve";
    let palisade_short = "uncapturable|structures/palisades_short";
    let palisade_medium = "uncapturable|structures/palisades_medium";
    let palisade_long = "uncapturable|structures/palisades_long";
    let palisade_gate = "uncapturable|structures/palisades_gate";
    let palisade_pillar = "uncapturable|structures/palisades_tower";
    let civilian = "units/gaul/support_civilian";
    let healer = "units/gaul/support_healer_b";
    let skirmisher = "units/gaul/infantry_javelineer_b";
    let naked_fanatic = "units/gaul/champion_fanatic";
    let bush1 = "actor|props/flora/bush_tempe_sm.xml";
    let bush2 = "actor|props/flora/bush_tempe_me.xml";
    let bush3 = "actor|props/flora/bush_tempe_la.xml";
    let bush4 = "actor|props/flora/bush_tempe_me.xml";
    let rock1 = "actor|geology/stone_granite_med.xml";
    let rock2 = "actor|geology/stone_granite_boulder.xml";
    let rock3 = "actor|geology/stone_granite_greek_boulder.xml";
    let rock4 = "actor|geology/stonemine_alpine_a.xml";
    let ferns = "actor|props/flora/ferns.xml";
    let bucket = "actor|props/structures/celts/blacksmith_bucket";
    let barrel = "actor|props/structures/gauls/storehouse_barrel_b";
    let tartan = "actor|props/structures/celts/tartan_a";
    let wheel = "actor|props/special/eyecandy/wheel_laying";
    let well = "actor|props/special/eyecandy/well_1_b";
    let woodcord = "actor|props/special/eyecandy/woodcord";
    let water_log = "actor|props/flora/water_log.xml";
    let campfire = "actor|props/special/eyecandy/campfire";
    let bench = "actor|props/special/eyecandy/bench_1";
    let rug = "actor|props/special/eyecandy/rug_stand_iber";
    let tree_types = [oak, oak2, oak3, oak4, beech, beech2, acacia];

    let forest1 = mix![
        forest_floor,
        grown(forest_floor, oak),
        grown(forest_floor, oak2),
        grown(forest_floor, oak3),
        grown(forest_floor, oak4),
        forest_floor
    ];

    let forest2 = mix![
        forest_floor,
        grown(forest_floor, popolar),
        grown(forest_floor, beech),
        grown(forest_floor, beech2),
        grown(forest_floor, acacia),
        forest_floor
    ];

    let small_map_size = 192.0;
    let medium_map_size = 256.0;
    let normal_map_size = 320.0;

    // Minimum distance from the map border to ship ungarrison points
    let shoreline_distance = 15.0;

    let height_sea_ground = -3.0;
    let height_shore = 1.0;
    let height_land = 3.0;
    let height_path = 1.5;
    let height_island = 6.0;
    map.start(height_land, primary);
    let player_count = map.player_count();
    let center = map.center();
    let player = map.new_class();
    let forest = map.new_class();
    let water_class = map.new_class();
    let land = [map.new_class(), map.new_class()];
    let patrol_point_siege_engine = [map.new_class(), map.new_class()];
    let patrol_point_soldier = [map.new_class(), map.new_class()];
    let shore_class = [map.new_class(), map.new_class()];
    let shore_ungarrison_point = [map.new_class(), map.new_class()];
    let ship = map.new_class();
    let ship_patrol = map.new_class();
    let dirt = map.new_class();
    let rock = map.new_class();
    let metal = map.new_class();
    let food = map.new_class();
    let base_resource = map.new_class();
    let hill = map.new_class();
    let island_class = map.new_class();
    let treasure = map.new_class();
    let water_log_class = map.new_class();
    let gauls = map.new_class();
    let tower_class = map.new_class();
    let outpost_class = map.new_class();
    let path_class = map.new_class();
    let ritual_place = map.new_class();
    let start_angle = map.random.angle();
    let water_width = map.tiles(0.3);

    // How many treasures will be placed near the gallic civic centers
    let gallic_cc_treasure_count = map.random.whole(8, 12);

    // How many treasures will be placed randomly on the map at most
    let random_treasure_count = map.random.whole(0, map.scale(0, 2));

    let ritual_participants: [(f64, &[Name], usize, f64); 5] = [
        (0.6, &[civilian], 9, PI),
        (0.8, &[skirmisher, healer, naked_fanatic], 15, PI),
        (1.0, &[bench], 10, PI / 2.0),
        (1.1, &[goat], 7, 0.0),
        (1.2, &[rug], 8, PI),
    ];

    let defense_tower = match map.size() >= normal_map_size {
        true if map.settings.nomad => sentry_tower,
        true => tower,
        false => watch_tower,
    };
    let village_style = WallStyle::new(
        0.05,
        [
            ("house", piece(house, PI, 0, 4)),
            ("hut", piece(hut, PI, 0, 4)),
            ("longhouse", piece(long_house, PI, 0, 4)),
            ("tavern", piece(tavern, PI * 1.5, 0, 4)),
            ("temple", piece(temple, PI * 1.5, 0, 4)),
            ("defense_tower", piece(defense_tower, PI / 2.0, 0, 4)),
            ("pillar", map.wall_piece(palisade_pillar)),
            ("gate", map.wall_piece(palisade_gate)),
            ("long", map.wall_piece(palisade_long)),
            ("medium", map.wall_piece(palisade_medium)),
            ("short", map.wall_piece(palisade_short)),
            ("cornerIn", map.wall_piece(palisade_curve)),
        ],
    );
    let village = [
        "gate", "pillar", "hut", "long", "long", "cornerIn", "defense_tower", "long", "temple", "long", "pillar", "house", "long", "short",
        "pillar", "gate", "pillar", "longhouse", "long", "long", "cornerIn", "defense_tower", "long", "tavern", "long", "pillar",
    ]
    .repeat(2);

    let spikes_style = WallStyle::new(
        0.0,
        [
            ("spikes_tall", map.wall_piece(palisade_tall_spikes)),
            ("spike_single", map.wall_piece(palisade_angle_spikes)),
        ],
    );
    let short_side = [
        "spike_single", "gap_3.6", "spike_single", "spikes_tall", "spikes_tall", "spikes_tall", "turn_0.25", "spike_single", "turn_0.25",
        "spikes_tall", "spikes_tall", "spikes_tall",
    ];
    let long_side = [&short_side[..], &["spikes_tall", "spikes_tall"]].concat();
    let spikes = [&long_side[..], &short_side].concat().repeat(2);

    // Place a gallic village on small maps and larger
    let gallic_cc = map.size() >= small_map_size;
    if gallic_cc {
        map.log("Creating gallic villages");
        let gaul_city_radius = 12.0;
        let gaul_city_border_distance = if map.size() < medium_map_size { 10.0 } else { 18.0 };

        // Whether to add a celtic ritual and a path from the gallic city
        // leading to it
        let add_celtic_ritual = map.random.chance(0.9);

        // One village left and right of the river
        for i in 0..2 {
            let civic_center_position = vec2(
                if i == 0 {
                    gaul_city_border_distance
                } else {
                    map.size() - gaul_city_border_distance
                },
                center.y,
            )
            .rotate_around(start_angle, center);

            if add_celtic_ritual {
                // Don't position the meeting place at the center of the
                // map
                let meeting_place_position = vec2(
                    if i == 0 { water_width } else { map.size() - water_width },
                    center.y + map.tiles(map.random.float(0.1, 0.4)) * (if map.random.coin() { 1.0 } else { -1.0 }),
                )
                .rotate_around(start_angle, center);

                // Radius of the meeting place
                let m_radius = map.scale(4, 6);

                // Create a path connecting the gallic city with a
                // meeting place at the shoreline. To avoid the path
                // going through the palisade wall, start it at the
                // gate, not at the city center.
                let path_start = civic_center_position + vec2(gaul_city_radius * (if i == 0 { 1.0 } else { -1.0 }), 0).rotate(start_angle);
                map.create_area(
                    path(path_start, meeting_place_position, 4, 0.4, 4, 0.2, 0.05, 0),
                    (layered(terrains![shore, road], &[1.0]), level(height_path, 4), mark(path_class)),
                    ANYWHERE,
                );

                // Create the meeting place near the shoreline at the
                // end of the path
                map.create_area(
                    clump(disk_area(m_radius), 0.6, 0.3, f64::INFINITY).at(meeting_place_position),
                    (cover(shore), mark(path_class), mark(ritual_place)),
                    ANYWHERE,
                );

                map.place_anywhere(campfire, 0, meeting_place_position, map.random.angle());

                for (radius, templates, count, angle) in ritual_participants {
                    let (positions, angles) = points_on_circle(count, start_angle, radius * m_radius, meeting_place_position);
                    for j in 0..positions.len() {
                        map.place(map.random.pick(templates), 0, positions[j], angles[j] + angle);
                    }
                }
            }

            map.place(
                civic_center,
                0,
                civic_center_position,
                start_angle + BUILDING_ANGLE + PI * 3.0 / 2.0 * i as f64,
            );

            // Create the city patch
            map.create_area(
                clump(disk_area(gaul_city_radius), 0.6, 0.3, f64::INFINITY).at(civic_center_position),
                (cover(shore), mark(gauls)),
                ANYWHERE,
            );

            // Place walls and buildings
            map.walls(&village_style)
                .fortress(civic_center_position, &village, start_angle + PI);
            map.walls(&spikes_style).fortress(civic_center_position, &spikes, start_angle + PI);

            // Place treasure, potentially inside buildings
            for _ in times(gallic_cc_treasure_count) {
                map.place(
                    map.random.pick(&treasures),
                    0,
                    civic_center_position + vec2(map.random.float(-0.8, 0.8) * gaul_city_radius, 0).rotate(map.random.angle()),
                    map.random.angle(),
                );
            }
        }
    }
    map.progress(10);

    map.place_bases(
        &map.place_beside_river(start_angle, map.tiles(0.6)),
        &Base {
            defence: Defence::None,
            city: Some(City::new(shore, road)),
            animals: Some(Animals::chicken()),
            berries: Some(Berries::new(berry_bush)),
            mines: Some(Mines {
                distance: map.scale(9, 14),
                ..Mines::new([metal_large, stone_large])
            }),
            trees: Some(Trees {
                distance: (10.0, 14.0),
                ..Trees::new(oak, 20)
            }),
            decoration: Some(Decoration::new(bush1)),
            ..Base::new(player, base_resource)
        },
    );
    map.progress(20);

    map.create_river(&River {
        parallel: true,
        start: vec2(center.x, map.size()).rotate_around(start_angle, center),
        end: vec2(center.x, 0).rotate_around(start_angle, center),
        width: water_width,
        fade: map.scale(6, 25),
        bed: height_sea_ground,
        land: height_land,
        meander_short: 30.0,
        in_water: Some(&|position, height, _| {
            let orig_pos = position.rotate_around(-start_angle, center);
            // Distinguish left and right shoreline
            if height > 0.0 && height < 1.0 && orig_pos.y > shoreline_distance && orig_pos.y < map.size() - shoreline_distance {
                map.mark(shore_class[(if orig_pos.x < center.x { 0.0 } else { 1.0 }) as usize], position);
            }
        }),
        on_land: Some(&|position, shore_dist1, shore_dist2| {
            if shore_dist1 > 0.0 {
                map.mark(land[0], position);
            }

            if shore_dist2 < 0.0 {
                map.mark(land[1], position);
            }
        }),
        ..River::default()
    });
    map.progress(30);
    map.mark_heights(f64::NEG_INFINITY, 0.7, Limits::Neither, water_class);

    let areas_land = land.map(|land| map.create_area(Everywhere, (), stay![land, 0]));

    let areas_water = [map.create_area(Everywhere, (), height(f64::NEG_INFINITY, height_land))];
    map.log("Creating shores");
    map.cover_heights(f64::NEG_INFINITY, height_shore, Limits::Neither, water);
    map.cover_heights(height_shore, height_land, Limits::Neither, shore);
    map.progress(35);

    map.create_shaped_bumps(
        avoid![player, 6, water_class, 2, path_class, 1, gauls, 1],
        map.scale(30, 300),
        Shape {
            min_radius: Some(1.0),
            max_radius: Some(8.0),
            circles: Some(4.0),
        },
        0.0,
        3,
    );
    map.progress(40);

    if map.random.coin() {
        map.create_hills(
            terrains![cliff, cliff, cliff],
            avoid![player, 18, hill, 20, water_class, 2, gauls, 5, path_class, 1],
            hill,
            map.scale(3, 15),
        );
    } else {
        map.create_mountains(
            cliff,
            avoid![player, 18, hill, 20, water_class, 2, gauls, 5, path_class, 1],
            hill,
            map.scale(3, 15),
        );
    }

    map.progress(45);
    let (forest_trees, straggler_trees) = map.tree_counts(500, 3000, 0.7);
    map.create_forests(
        Forest::new(forest_floor, forest_floor, forest_floor, forest1, forest2),
        avoid![player, 16, forest, 17, water_class, 5, hill, 2, gauls, 5, path_class, 1],
        forest,
        forest_trees,
    );

    map.progress(50);
    map.log("Creating grass patches");
    map.create_layered_patches(
        [map.scale(3, 6), map.scale(5, 10), map.scale(8, 21)],
        terrains![mix![grass, grass2], mix![grass2, grass3], mix![grass3, grass]],
        &[1.0, 1.0],
        avoid![forest, 0, player, 10, water_class, 2, dirt, 2, hill, 1, gauls, 5, path_class, 1],
        map.scale(15, 45),
        dirt,
    );

    map.progress(55);
    map.log("Creating islands");
    let area_islands = map.create_areas(
        chain(map.scale(3, 4).floor(), map.scale(4, 8).floor(), map.scale(50, 80).floor(), 0.5),
        (
            layered(terrains![water, shore, island], &[2.0, 1.0]),
            level(height_island, 4),
            mark(island_class),
        ),
        avoid![island_class, 30] & stay![water_class, 10],
        map.scale(1, 4) * player_count as f64,
    );

    map.progress(60);

    map.create_shaped_bumps(
        stay![island_class, 2],
        map.scale(50, 400),
        Shape {
            min_radius: Some(1.0),
            max_radius: Some(8.0),
            circles: Some(4.0),
        },
        0.0,
        3,
    );

    map.log("Painting seabed");
    map.cover_heights(-20, -3, Limits::Both, sea_depths);
    map.log("Creating island metal mines");
    map.place_groups_in(
        &area_islands,
        &group([item(metal_large, 1, 1, 0, 4)]).marking(metal),
        avoid![metal, 50, rock, 10] & stay![island_class, 5],
        (map.scale(3, 10), 20),
    );

    map.log("Creating island stone mines");
    map.place_groups_in(
        &area_islands,
        &group([item(stone_large, 1, 1, 0, 4)]).marking(rock),
        avoid![metal, 10, rock, 50] & stay![island_class, 5],
        (map.scale(3, 10), 20),
    );
    map.progress(65);
    map.log("Creating island towers");
    map.place_groups_in(
        &area_islands,
        &group([item(tower, 1, 1, 0, 4)]).marking(tower_class),
        avoid![metal, 4, rock, 4, tower_class, 20] & stay![island_class, 7],
        (map.scale(3, 10), 20),
    );

    map.log("Creating island outposts");
    map.place_groups_in(
        &area_islands,
        &group([item(outpost, 1, 1, 0, 4)]).marking(outpost_class),
        avoid![metal, 4, rock, 4, tower_class, 5, outpost_class, 20] & stay![island_class, 7],
        (map.scale(3, 10), 20),
    );

    map.log("Creating metal mines");
    map.place_groups_in(
        &areas_land,
        &group([item(metal_large, 1, 1, 0, 4)]).marking(metal),
        avoid![
            forest, 4, base_resource, 20, metal, 50, rock, 20, water_class, 4, hill, 4, gauls, 5, path_class, 5
        ],
        (map.scale(4, 20), 50),
    );

    map.log("Creating stone mines");
    map.place_groups_in(
        &areas_land,
        &group([item(stone_large, 1, 1, 0, 4)]).marking(rock),
        avoid![
            forest, 4, base_resource, 20, metal, 20, rock, 50, water_class, 4, hill, 4, gauls, 5, path_class, 5
        ],
        (map.scale(4, 20), 50),
    );

    map.log("Creating stone ruins");
    map.place_groups_in(
        &areas_land,
        &group([item(stone_ruins, 1, 1, 0, 4)]).marking(rock),
        avoid![
            forest, 2, player, 12, metal, 6, rock, 25, water_class, 4, hill, 4, gauls, 5, path_class, 1
        ],
        (map.scale(2, 10), 20),
    );
    map.progress(70);
    map.log("Creating decoratives");
    for i in 0..2 {
        map.create_decoration(
            [
                (vec![item(rock1, 1, 1, 0, 1)], map.scale_area(5)),
                (vec![item(rock2, 1, 1, 0, 1)], map.scale_area(5)),
                (vec![item(rock3, 1, 1, 0, 1)], map.scale_area(5)),
                (vec![item(rock4, 1, 1, 0, 1)], map.scale_area(5)),
                (vec![item(bush1, 1, 3, 0, 2)], map.scale_area(5)),
                (vec![item(bush2, 1, 2, 0, 1)], map.scale_area(5)),
                (vec![item(bush3, 1, 3, 0, 2)], map.scale_area(5)),
                (vec![item(bush4, 1, 2, 0, 1)], map.scale_area(5)),
                (vec![item(ferns, 2, 5, 2, 4)], map.scale(20, 80)),
            ],
            if i == 0 {
                avoid![
                    water_class, 4, forest, 1, player, 16, rock, 4, metal, 4, hill, 4, gauls, 5, path_class, 1
                ]
            } else {
                stay![island_class, 4] & avoid![forest, 1, rock, 4, metal, 4]
            },
        );
    }
    map.progress(75);
    map.log("Creating fish");
    map.create_food(
        [(vec![item(fish, 2, 3, 0, 2)], 20.0 * map.scale(5, 20))],
        avoid![island_class, 2, food, 10, path_class, 1] & stay![water_class, 5],
        food,
    );

    map.progress(80);
    map.log("Creating huntable animals");
    map.create_food(
        [
            (vec![item(sheep, 5, 5, 0, 4)], map.scale(5, 20)),
            (vec![item(goat, 5, 5, 0, 4)], map.scale(5, 20)),
            (vec![item(rabbit, 5, 8, 0, 4)], map.scale(5, 20)),
            (vec![item(deer, 4, 6, 0, 2)], map.scale(5, 20)),
            (vec![item(hawk, 1, 1, 0, 4)], map.scale(5, 10)),
        ],
        avoid![
            island_class, 2, food, 10, water_class, 5, player, 16, hill, 2, gauls, 5, path_class, 1
        ],
        food,
    );

    map.log("Creating violent animals");
    if !map.settings.nomad {
        map.create_food(
            [
                (vec![item(wolf, 1, 3, 0, 4)], map.scale(5, 20)),
                (vec![item(boar, 1, 1, 0, 4)], map.scale(5, 20)),
                (vec![item(bear, 1, 1, 0, 4)], map.scale(5, 20)),
            ],
            avoid![
                island_class, 2, food, 10, water_class, 5, player, 24, hill, 2, gauls, 5, path_class, 1
            ],
            food,
        );
    }

    map.progress(85);
    map.log("Creating fruits");
    map.create_food(
        [
            (vec![item(apple, 3, 5, 4, 7)], map.scale(5, 20)),
            (vec![item(berry_bush, 4, 6, 0, 4)], map.scale(5, 20)),
        ],
        avoid![
            water_class, 5, forest, 2, player, 16, hill, 4, food, 10, metal, 4, rock, 4, gauls, 5, path_class, 1
        ],
        food,
    );

    map.progress(90);

    map.create_straggler_trees(
        &tree_types,
        avoid![
            forest, 2, water_class, 8, player, 16, metal, 4, rock, 4, food, 1, hill, 2, gauls, 5, path_class, 5
        ],
        forest,
        straggler_trees,
    );

    map.create_straggler_trees(
        &tree_types,
        stay![island_class, 4] & avoid![metal, 4, rock, 4, tower_class, 4, outpost_class, 4],
        forest,
        straggler_trees * 7.0,
    );

    map.progress(95);
    map.log("Creating animals on islands");
    map.create_food(
        [
            (vec![item(sheep, 4, 6, 0, 4)], 10.0 * map.scale(5, 20)),
            (vec![item(goat, 4, 6, 0, 4)], 10.0 * map.scale(5, 20)),
            (vec![item(rabbit, 5, 8, 0, 4)], 10.0 * map.scale(5, 20)),
        ],
        avoid![rock, 4, metal, 4, food, 3, forest, 1, outpost_class, 2, tower_class, 2] & stay![island_class, 4],
        food,
    );

    map.progress(98);
    map.log("Creating treasures");
    map.place_groups_in(
        &areas_land,
        &group([item(map.random.pick(&treasures), 1, 1, 0, 2)]).marking(treasure),
        avoid![
            forest, 1, player, 15, hill, 1, water_class, 5, food, 1, rock, 4, metal, 4, treasure, 10, gauls, 5
        ],
        (random_treasure_count, 50),
    );

    map.log("Creating gallic decoratives");
    map.create_decoration(
        [
            (vec![item(bucket, 1, 1, 0, 1)], map.scale(2, 10)),
            (vec![item(barrel, 1, 1, 0, 1)], map.scale(2, 10)),
            (vec![item(tartan, 3, 3, 4, 4).turned(PI / 4.0, PI / 2.0)], map.scale(2, 10)),
            (vec![item(wheel, 2, 4, 1, 2)], map.scale(2, 10)),
            (vec![item(well, 1, 1, 0, 2)], map.scale(3, 4)),
            (vec![item(woodcord, 1, 2, 2, 2).turned(PI / 2.0, PI / 2.0)], map.scale(2, 10)),
        ],
        avoid![
            forest, 1, player, 10, base_resource, 5, hill, 1, food, 1, water_class, 5, rock, 4, metal, 4, gauls, 5, path_class, 1
        ],
    );

    map.log("Creating spawn points for ships");
    map.place_groups_in(
        &areas_water,
        &group([item(trigger_point_ship_spawn, 1, 1, 0, 0)]).marking(ship),
        avoid![ship, 5, island_class, 4] & stay![water_class, 10],
        map.scale(10, 75),
    );

    map.log("Creating patrol points for ships");
    map.place_groups_in(
        &areas_water,
        &group([item(trigger_point_ship_patrol, 1, 1, 0, 0)]).marking(ship_patrol),
        avoid![ship_patrol, 5, island_class, 3] & stay![water_class, 4],
        map.scale(20, 150),
    );

    map.log("Creating ungarrison points for ships");
    for i in 0..2 {
        let area_shore = [map.create_area(Everywhere, (), stay![shore_class[i], 0])];

        map.place_groups_in(
            &area_shore,
            &group([item(
                if i == 0 {
                    trigger_point_ship_unload_left
                } else {
                    trigger_point_ship_unload_right
                },
                1,
                1,
                0,
                0,
            )])
            .marking(shore_ungarrison_point[i]),
            avoid![shore_ungarrison_point[i], 4],
            (map.scale(60, 200), 20),
        );
    }

    map.log("Creating riverdirection triggerpoint");
    map.place_anywhere(
        trigger_point_river_direction,
        0,
        center + vec2(0, 1).rotate(start_angle),
        map.random.angle(),
    );

    map.log("Creating patrol points for siege engines");
    for i in 0..2 {
        // Patrol points for siege engines
        map.place_groups_in(
            &areas_land[i..=i],
            &group([item(
                if i == 0 {
                    trigger_point_land_patrol_left
                } else {
                    trigger_point_land_patrol_right
                },
                1,
                1,
                0,
                0,
            )])
            .marking(patrol_point_siege_engine[i]),
            avoid![
                water_class,
                5,
                forest,
                3,
                hill,
                3,
                food,
                1,
                rock,
                5,
                metal,
                5,
                player,
                10,
                gauls,
                5,
                patrol_point_siege_engine[i],
                5
            ],
            map.scale(20, 150),
        );
    }

    if gallic_cc {
        map.log("Creating patrol points for soldiers");
        for i in 0..2 {
            // Don't avoid the forest, so that as many places as
            // possible on the border are visited
            map.place_groups_in(
                &areas_land[i..=i],
                &group([item(
                    if i == 0 {
                        trigger_point_cc_attacker_patrol_left
                    } else {
                        trigger_point_cc_attacker_patrol_right
                    },
                    1,
                    1,
                    0,
                    0,
                )])
                .marking(patrol_point_soldier[i]),
                avoid![
                    water_class, 5, hill, 3, food, 1, rock, 4, metal, 4, player, 15, gauls, 0, patrol_point_soldier[i], 5
                ],
                (map.scale(20, 150), 20),
            );
        }
    }

    map.log("Creating water logs");
    map.place_groups_in(
        &areas_water,
        &group([item(water_log, 1, 1, 0, 0).turned(start_angle, start_angle)]).marking(water_log_class),
        avoid![ship, 3, island_class, 4] & stay![water_class, 4],
        map.scale(1, 4),
    );

    map.place_nomads(
        player,
        avoid![
            water_class, 4, metal, 4, rock, 4, island_class, 4, gauls, 20, ritual_place, 20, forest, 1, base_resource, 4, hill, 4, food, 2
        ],
    );

    if day {
        map.log("Setting day theme");
        map.set_sky("cumulus");
        map.set_sun_color(0.9, 0.8, 0.5);
        map.set_fog_factor(0.05);
        map.set_fog_thickness(0.25);
        map.set_water_color(0.317, 0.396, 0.294);
        map.set_water_tint(0.439, 0.403, 0.262);
        map.set_contrast(0.62);
        map.set_saturation(0.51);
        map.set_bloom(0.12);
    } else {
        map.log("Setting night theme");
        map.set_sky("dark");
        map.set_sun_color(0.4, 0.9, 1.2);
        map.set_sun_elevation(0.13499);
        map.set_sun_rotation(-2.5);
        map.set_ambient_color(0.25, 0.3, 0.45);
        map.set_fog_factor(0.004);
        map.set_fog_thickness(0.25);
        map.set_fog_color(0.35, 0.45, 0.5);
        map.set_water_color(0.074, 0.101, 0.090);
        map.set_water_tint(0.129, 0.160, 0.137);
    }

    map.set_effect("hdr");
    map.set_water_waviness(2);
    map.set_water_type("lake");
    map.set_water_murkiness(0.97);
    map.set_water_height(21);
}
