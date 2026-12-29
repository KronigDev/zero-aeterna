//! River Archipelago: Narrow strips of lands are separated by waterways, leaving few and shallow landbridges between them.
use super::common::*;

pub fn generate(map: &RandomMap) {
    let grass = mix![
        "tropic_grass_c", "tropic_grass_c", "tropic_grass_c", "tropic_grass_c", "tropic_grass_plants", "tropic_plants", "tropic_plants_b"
    ];
    let grass_a = "tropic_plants_c";
    let grass_b = "tropic_plants_c";
    let grass_c = "tropic_grass_c";
    let forest_floor = "tropic_grass_plants";
    let cliff = mix!["tropic_cliff_a", "tropic_cliff_a", "tropic_cliff_a", "tropic_cliff_a_plants"];
    let plants = "tropic_plants";
    let road = "tropic_citytile_a";
    let road_wild = "tropic_citytile_plants";
    let shore_blend = "tropic_beach_dry_plants";
    let shore = "tropic_beach_dry";
    let water = "tropic_beach_wet";
    let tree = "gaia/tree/toona";
    let palm1 = "gaia/tree/palm_tropic";
    let palm2 = "gaia/tree/palm_tropical";
    let stone_large = "gaia/rock/tropical_large";
    let stone_small = "gaia/rock/tropical_small";
    let metal_large = "gaia/ore/tropical_large";
    let fish = "gaia/fish/generic";
    let deer = "gaia/fauna_deer";
    let tiger = "gaia/fauna_tiger";
    let boar = "gaia/fauna_boar";
    let peacock = "gaia/fauna_peacock";
    let bush = "gaia/fruit/berry_01";
    let spearman = "units/maur/infantry_spearman_b";
    let archer = "units/maur/infantry_archer_b";
    let archer_elephant = "units/maur/elephant_archer_b";
    let rock_large = "actor|geology/stone_granite_large.xml";
    let rock_medium = "actor|geology/stone_granite_med.xml";
    let bush1 = "actor|props/flora/plant_tropic_a.xml";
    let bush2 = "actor|props/flora/plant_lg.xml";
    let bush3 = "actor|props/flora/plant_tropic_large.xml";
    let forest_d = mix![grown(forest_floor, tree), forest_floor];
    let forest_p1 = mix![grown(forest_floor, palm1), forest_floor];
    let forest_p2 = mix![grown(forest_floor, palm2), forest_floor];
    let height_sea_ground = -8.0;
    let height_water_level = 0.0;
    let height_shore = 1.0;
    let height_shore_blend = 2.8;
    let height_land = 3.0;
    let height_hill = 25.0;
    map.start(height_sea_ground, grass);
    let player_count = map.player_count();
    let center = map.center();
    let player = map.new_class();
    let player_territory = map.new_class();
    let hill = map.new_class();
    let forest = map.new_class();
    let water_class = map.new_class();
    let dirt = map.new_class();
    let rock = map.new_class();
    let metal = map.new_class();
    let food = map.new_class();
    let base_resource = map.new_class();
    let gaia = map.new_class();
    let mut strips = Vec::new();
    let start_angle = map.random.angle();
    let connect_players = map.random.coin();

    // Map layout
    let strip_widths_left = if connect_players {
        [[0.03, 0.09], [0.14, 0.25], [0.36, 0.46]]
    } else {
        [[0.0, 0.06], [0.12, 0.23], [0.33, 0.43]]
    };

    // Mirror
    let [left, middle, right] = strip_widths_left;
    let mirrored = |strip: [f64; 2]| [1.0 - strip[1], 1.0 - strip[0]];
    let strip_widths = [left, middle, right, mirrored(right), mirrored(middle), mirrored(left)];
    map.log("Creating strips");
    for (i, [from, to]) in strip_widths.into_iter().enumerate() {
        strips.push(map.new_class());
        let is_player_strip = i == 2 || i == 3;
        for _ in times(map.scale(20, 100)) {
            let position = vec2(map.random.float(0, map.size()), map.tiles(map.random.float(from, to)))
                .rotate_around(start_angle, center)
                .round();

            map.create_area(
                chain(
                    1,
                    map.scale(3, if connect_players && is_player_strip { 8.0 } else { 7.0 }).floor(),
                    map.scale(30, 60).floor(),
                    f64::INFINITY,
                )
                .at(position),
                (cover(grass), level(height_land, 3), mark(strips[i])),
                ANYWHERE,
            );
        }
    }
    map.progress(20);

    let player_position = map.places_on_lines(start_angle, center, map.tiles(1.0 - right[0] - right[1]));

    // Either left vs right or top vs bottom
    let player_ids = if map.random.coin() {
        map.players_by_team()
    } else {
        map.players_alternating()
    };

    map.log("Ensuring player territory");
    let player_radius = map.scale(15, 20);
    for &position in &player_position {
        map.create_area(
            chain(1, 6, 40, 1).starting_with(&[player_radius.floor()]).at(position),
            (cover(grass), level(height_land, 4), mark(player_territory)),
            ANYWHERE,
        );
    }

    // No decoratives
    map.place_bases(
        &Placement::new(player_ids, player_position),
        &Base {
            constraint: stay![player_territory, 4],
            defence: Defence::Towers,
            city: Some(City {
                radius: Some(player_radius / 3.0),
                ..City::new(road_wild, road)
            }),
            animals: Some(Animals::new(peacock)),
            berries: Some(Berries::new(bush)),
            mines: Some(Mines::new([metal_large, stone_large])),
            trees: Some(Trees::new(tree, 40)),
            ..Base::new(player, base_resource)
        },
    );
    map.progress(35);

    let area_water = map.create_area(
        by_height(f64::NEG_INFINITY, height_water_level, Limits::Lowest),
        (cover(water), mark(water_class)),
        ANYWHERE,
    );

    map.create_area(by_height(height_water_level, height_shore, Limits::Lowest), cover(shore), ANYWHERE);
    map.create_area(
        by_height(height_shore, height_shore_blend, Limits::Lowest),
        cover(shore_blend),
        ANYWHERE,
    );
    map.progress(40);

    if !map.settings.nomad {
        map.log("Creating gaia");
        for i in 0..2 {
            for _ in times(map.scale(1, 8)) {
                map.place_groups(
                    &group([
                        item(spearman, 8, 12, 2, 3),
                        item(archer, 8, 12, 2, 3),
                        item(archer_elephant, 2, 3, 4, 5),
                    ])
                    .marking(gaia),
                    avoid![water_class, 2, forest, 1, player_territory, 0, hill, 1, gaia, 15]
                        & stay![strips[if i == 0 { 0 } else { strip_widths.len() - 1 }], 1],
                    (map.scale(5, 10), 50),
                );
            }
        }
    }

    map.log("Creating hills");
    map.create_areas(
        chain(1, map.scale(4, 6).floor(), map.scale(16, 40).floor(), 0.1),
        (layered(terrains![cliff, grass], &[3.0]), level(height_hill, 3), mark(hill)),
        avoid![player_territory, 0, hill, 5, gaia, 1, water_class, 2],
        map.scale(1, 5),
    );

    map.create_shaped_bumps(
        avoid![player, 8, water_class, 2],
        map.scale(20, 150),
        Shape {
            min_radius: Some(2.0),
            max_radius: Some(8.0),
            circles: Some(4.0),
        },
        1.0,
        4,
    );
    map.progress(50);
    map.log("Creating forests");
    let (forest_trees, straggler_trees) = map.tree_counts(1000, 4000, 0.7);
    let kinds = [
        terrains![mix![grass, grass, grass, grass, forest_d], mix![grass, grass, grass, forest_d]],
        terrains![mix![grass, grass, grass, grass, forest_p1], mix![grass, grass, grass, forest_p1]],
        terrains![mix![grass, grass, grass, grass, forest_p2], mix![grass, grass, grass, forest_p2]],
    ];
    let forest_size = forest_trees / (map.scale(3, 6) * player_count as f64);
    let num = (forest_size / kinds.len() as f64).floor();
    for &kind in &kinds {
        map.create_areas(
            chain(1, map.scale(3, 5).floor(), forest_trees / (num * map.scale(2, 4).floor()), 0.5),
            (layered(kind, &[2.0]), mark(forest)),
            avoid![player, 12, forest, 6, hill, 0, gaia, 1, water_class, 2],
            num,
        );
    }

    map.create_straggler_trees(
        &[tree, palm1, palm2],
        avoid![
            water_class, 5, forest, 1, hill, 1, player, 8, base_resource, 4, gaia, 1, metal, 4, rock, 4
        ],
        forest,
        straggler_trees,
    );

    map.progress(60);
    map.log("Creating grass patches");
    for size in [map.scale(3, 6), map.scale(5, 10), map.scale(8, 21)] {
        map.create_areas(
            chain(1, map.scale(3, 5).floor(), size, 0.5),
            (layered(terrains![grass_c, grass_a, grass_b], &[2.0, 1.0]), mark(dirt)),
            avoid![water_class, 8, forest, 0, hill, 0, gaia, 1, player_territory, 0, dirt, 16],
            map.scale(20, 80),
        );
    }

    map.log("Creating dirt patches");
    for size in [map.scale(2, 4), map.scale(3, 7), map.scale(5, 15)] {
        map.create_areas(
            chain(1, map.scale(3, 5).floor(), size, 0.5),
            (cover(plants), mark(dirt)),
            avoid![water_class, 8, forest, 0, hill, 0, gaia, 1, player_territory, 0, dirt, 16],
            map.scale(20, 80),
        );
    }

    map.log("Creating stone mines");
    map.place_groups(
        &group([item(stone_small, 0, 2, 0, 4), item(stone_large, 1, 1, 0, 4)]).marking(rock),
        avoid![water_class, 3, forest, 1, player_territory, 0, gaia, 1, rock, 10, hill, 1],
        (map.scale(4, 16), 50),
    );

    map.log("Creating small stone mines");
    map.place_groups(
        &group([item(stone_small, 2, 5, 1, 3)]).marking(rock),
        avoid![water_class, 4, forest, 1, player_territory, 0, gaia, 1, rock, 10, hill, 1],
        (map.scale(2, 8), 50),
    );

    map.log("Creating metal mines");
    map.place_groups(
        &group([item(metal_large, 1, 1, 0, 4)]).marking(metal),
        avoid![water_class, 4, forest, 1, player_territory, 0, gaia, 1, metal, 10, rock, 5, hill, 1],
        (map.scale(4, 16), 50),
    );

    map.log("Creating small decorative rocks");
    map.place_groups(
        &group([item(rock_medium, 1, 3, 0, 1)]),
        avoid![water_class, 2, forest, 1, gaia, 1, player, 8, base_resource, 4, hill, 0],
        (map.scale(50, 800), 20),
    );

    map.log("Creating large decorative rocks");
    map.place_groups(
        &group([item(rock_large, 1, 2, 0, 1), item(rock_medium, 1, 3, 0, 2)]),
        avoid![water_class, 2, forest, 1, gaia, 1, player, 8, base_resource, 4, hill, 0],
        (map.scale(25, 400), 50),
    );

    map.log("Creating small grass tufts");
    map.place_groups(
        &group([item(bush1, 1, 2, 0, 1)]).overlapping(),
        avoid![water_class, 4, hill, 2, player, 8, gaia, 1, base_resource, 4, dirt, 0],
        map.scale(100, 500),
    );
    map.progress(70);
    map.log("Creating large grass tufts");
    map.place_groups(
        &group([
            item(bush2, 2, 4, 0, 1.8).turned(-PI / 8.0, PI / 8.0),
            item(bush1, 3, 6, 1.2, 2.5).turned(-PI / 8.0, PI / 8.0),
        ])
        .overlapping(),
        avoid![water_class, 4, hill, 2, gaia, 1, player, 8, base_resource, 4, dirt, 1, forest, 0],
        map.scale(100, 500),
    );
    map.progress(85);
    map.log("Creating bushes");
    map.place_groups(
        &group([item(bush3, 1, 2, 0, 2), item(bush2, 2, 4, 0, 2)]).overlapping(),
        avoid![water_class, 4, hill, 1, player_territory, 0, gaia, 1, dirt, 1],
        map.scale(100, 500),
    );

    map.log("Creating deer");
    map.place_groups(
        &group([item(deer, 5, 7, 0, 4)]).marking(food),
        avoid![water_class, 4, forest, 0, player_territory, 0, gaia, 1, hill, 1, food, 20],
        (3 * player_count, 20),
    );

    map.log("Creating boar");
    map.place_groups(
        &group([item(boar, 2, 4, 0, 4)]).marking(food),
        avoid![
            water_class, 4, forest, 0, player_territory, 0, gaia, 1, hill, 1, rock, 4, metal, 4, food, 20
        ],
        (2 * player_count, 20),
    );

    map.log("Creating tigers");
    map.place_groups(
        &group([item(tiger, 1, 1, 0, 4)]).marking(food),
        avoid![
            water_class, 4, forest, 0, player_territory, 0, gaia, 1, hill, 1, rock, 4, metal, 4, food, 20
        ],
        (2 * player_count, 20),
    );
    map.progress(95);
    map.log("Creating berry bush");
    map.place_groups(
        &group([item(bush, 5, 7, 0, 4)]).marking(food),
        avoid![
            water_class, 4, forest, 0, player_territory, 0, gaia, 1, hill, 1, rock, 4, metal, 4, food, 10
        ],
        (map.random.whole(1, 4) * player_count as f64, 20),
    );

    map.log("Creating fish");
    map.place_groups_in(
        &[area_water],
        &group([item(fish, 2, 3, 0, 2)]).marking(food),
        avoid![food, 15] & stay![water_class, 4],
        (map.scale(20, 100), 20),
    );

    map.place_nomads(player, avoid![water_class, 4, forest, 1, metal, 4, rock, 4, food, 2, hill, 4]);
    map.set_sun_color(0.6, 0.6, 0.6);
    map.set_sun_elevation(PI / 3.0);
    map.set_water_color(0.424, 0.534, 0.639);
    map.set_water_tint(0.369, 0.765, 0.745);
    map.set_water_waviness(1);
    map.set_water_type("default");
    map.set_water_murkiness(0.35);
    map.set_fog_factor(0.03);
    map.set_fog_thickness(0.2);
    map.set_effect("hdr");
    map.set_contrast(0.7);
    map.set_saturation(0.65);
    map.set_bloom(0.6);
    map.set_sky("stratus");
}
