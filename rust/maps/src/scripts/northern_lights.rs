//! Northern Lights: Players start in a tough map to play with scarce wood and dangerous polar animals.
use super::common::*;

pub fn generate(map: &RandomMap) {
    let snow_a = mix!["polar_snow_b"];
    let snow_b = "polar_ice_snow";
    let snow_c = "polar_ice";
    let snow_d = "polar_snow_a";
    let forest_floor = "polar_tundra_snow";
    let cliff = "polar_snow_rocks";
    let snow_e = mix!["polar_snow_glacial"];
    let road = "new_alpine_citytile";
    let road_wild = "new_alpine_citytile";
    let shore_blend = "alpine_shore_rocks_icy";
    let shore = "alpine_shore_rocks";
    let water = "alpine_shore_rocks";
    let pine = "gaia/tree/pine_w";
    let stone_large = "gaia/rock/alpine_large";
    let stone_small = "gaia/rock/alpine_small";
    let metal_large = "gaia/ore/alpine_large";
    let fish = "gaia/fish/generic";
    let walrus = "gaia/fauna_walrus";
    let arctic_wolf = "gaia/fauna_wolf_arctic";
    let iceberg = "actor|props/special/eyecandy/iceberg.xml";
    let forest_d = mix![grown(forest_floor, pine), forest_floor, forest_floor];
    let forest_s = mix![grown(forest_floor, pine), forest_floor, forest_floor, forest_floor];
    let height_sea_ground = -5.0;
    let height_lake = -4.0;
    let height_land = 3.0;
    let height_hill = 25.0;
    map.start(height_land, snow_a);
    let player_count = map.player_count();
    let center = map.center();
    let player = map.new_class();
    let hill = map.new_class();
    let forest = map.new_class();
    let water_class = map.new_class();
    let island = map.new_class();
    let dirt = map.new_class();
    let rock = map.new_class();
    let metal = map.new_class();
    let food = map.new_class();
    let base_resource = map.new_class();
    let start_angle = map.random.angle();

    map.place_bases(
        &Placement::new(
            map.players_by_team(),
            map.places_on_lines(0.0, vec2(center.x, map.tiles(0.45)), map.tiles(0.2))
                .iter()
                .map(|pos| pos.rotate_around(start_angle, center))
                .collect::<Vec<_>>(),
        ),
        &Base {
            city: Some(City::new(road_wild, road)),
            mines: Some(Mines::new([metal_large, stone_large])),
            trees: Some(Trees::new(pine, map.scale(12, 30))),
            ..Base::new(player, base_resource)
        },
    );
    // No chicken, no berries
    // No decoratives
    map.progress(15);

    map.create_river(&River {
        parallel: true,
        start: vec2(0, map.size()).rotate_around(start_angle, center),
        end: vec2(map.size(), map.size()).rotate_around(start_angle, center),
        width: 2.0 * map.tiles(0.31),
        fade: 8.0,
        bed: height_sea_ground,
        land: height_land,
        ..River::default()
    });

    map.mark_heights(f64::NEG_INFINITY, 0.5, Limits::Neither, water_class);
    map.log("Creating shores");
    for _ in times(map.scale(20, 120)) {
        let position = vec2(map.tiles(map.random.float(0.1, 0.9)), map.tiles(map.random.float(0.67, 0.74)))
            .rotate_around(start_angle, center)
            .round();
        map.create_area(
            chain(1, map.scale(4, 6).floor(), map.scale(16, 30).floor(), f64::INFINITY).at(position),
            (cover(snow_a), level(height_land, 3), unmark(water_class)),
            ANYWHERE,
        );
    }

    map.log("Creating islands");
    map.create_areas(
        chain(1, map.scale(4, 6).floor(), map.scale(16, 40).floor(), 0.1),
        (cover(snow_a), level(height_land, 3), mark(island), unmark(water_class)),
        stay![water_class, 7],
        map.scale(10, 80),
    );

    map.cover_heights(-6, 1, Limits::Lowest, water);
    map.log("Creating lakes");
    map.create_areas(
        chain(1, map.scale(5, 7).floor(), map.scale(20, 50).floor(), 0.1),
        (
            layered(terrains![shore_blend, shore, water], &[1.0, 1.0]),
            level(height_lake, 3),
            mark(water_class),
        ),
        avoid![player, 20, water_class, 20],
        round(map.scale(1, 4) * player_count as f64),
    );

    map.cover_heights(1, 2.8, Limits::Lowest, shore_blend);
    map.mark_heights(-6, 0.5, Limits::Lowest, water_class);
    map.progress(45);
    map.log("Creating hills");
    map.create_areas(
        chain(1, map.scale(4, 6).floor(), map.scale(16, 40).floor(), 0.1),
        (layered(terrains![cliff, snow_a], &[3.0]), level(height_hill, 3), mark(hill)),
        avoid![player, 20, hill, 15, water_class, 2, base_resource, 2],
        map.scale(1, 4) * player_count as f64,
    );

    map.log("Creating forests");
    let (forest_trees, straggler_trees) = map.tree_counts(100, 625, 0.7);
    let kinds = [
        terrains![
            mix![snow_a, snow_a, snow_a, snow_a, forest_d],
            mix![snow_a, snow_a, snow_a, forest_d]
        ],
        terrains![
            mix![snow_a, snow_a, snow_a, snow_a, forest_s],
            mix![snow_a, snow_a, snow_a, forest_s]
        ],
    ];

    let forest_size = forest_trees / (map.scale(3, 6) * player_count as f64);
    let num = (forest_size / kinds.len() as f64).floor();
    for &kind in &kinds {
        map.create_areas(
            chain(
                1,
                map.scale(3, 5).floor(),
                forest_trees / (num * map.scale(2, 4).floor()),
                f64::INFINITY,
            ),
            (layered(kind, &[2.0]), mark(forest)),
            avoid![player, 20, forest, 20, hill, 0, water_class, 8],
            num,
        );
    }

    map.log("Creating iceberg");
    map.scatter(
        &group([item(iceberg, 0, 2, 0, 4)]).marking(rock),
        avoid![rock, 6] & stay![water_class, 4],
        map.scale(4, 16),
    );
    map.progress(70);
    map.log("Creating dirt patches");
    for size in [map.scale(3, 6), map.scale(5, 10), map.scale(8, 21)] {
        map.create_areas(
            chain(1, map.scale(3, 5).floor(), size, 0.5),
            (layered(terrains![snow_d, snow_b, snow_c], &[2.0, 1.0]), mark(dirt)),
            avoid![water_class, 8, forest, 0, hill, 0, player, 20, dirt, 16],
            map.scale(20, 80),
        );
    }

    for size in [map.scale(2, 4), map.scale(3, 7), map.scale(5, 15)] {
        map.create_areas(
            chain(1, map.scale(3, 5).floor(), size, 0.5),
            (cover(snow_e), mark(dirt)),
            avoid![water_class, 8, forest, 0, hill, 0, player, 20, dirt, 16],
            map.scale(20, 80),
        );
    }

    map.log("Creating stone mines");
    map.scatter(
        &group([
            item(stone_small, 0, 2, 0, 4).turned(0, 2.0 * PI).apart(1),
            item(stone_large, 1, 1, 0, 4).turned(0, 2.0 * PI).apart(4),
        ])
        .marking(rock),
        avoid![water_class, 3, forest, 1, player, 20, rock, 10, hill, 1],
        map.scale(8, 32),
    );
    map.log("Creating small stone quarries");
    map.scatter(
        &group([item(stone_small, 2, 5, 1, 3)]).marking(rock),
        avoid![water_class, 3, forest, 1, player, 20, rock, 10, hill, 1],
        map.scale(8, 32),
    );
    map.log("Creating metal mines");
    map.scatter(
        &group([item(metal_large, 1, 1, 0, 4)]).marking(metal),
        avoid![water_class, 3, forest, 1, player, 20, metal, 10, rock, 5, hill, 1],
        map.scale(8, 32),
    );
    map.progress(80);

    map.create_straggler_trees(
        &[pine],
        avoid![water_class, 5, forest, 1, hill, 1, player, 12, metal, 6, rock, 6],
        forest,
        straggler_trees,
    );

    map.log("Creating deer");
    map.scatter(
        &group([item(walrus, 5, 7, 0, 4)]).marking(food),
        avoid![water_class, 3, forest, 0, player, 20, hill, 1, food, 20],
        3 * player_count,
    );
    map.progress(90);
    map.log("Creating sheep");
    map.scatter(
        &group([item(arctic_wolf, 2, 3, 0, 2)]).marking(food),
        avoid![water_class, 3, forest, 0, player, 20, hill, 1, food, 20],
        3 * player_count,
    );
    map.log("Creating fish");
    map.scatter(
        &group([item(fish, 2, 3, 0, 2)]).marking(food),
        avoid![food, 20] & stay![water_class, 6],
        25 * player_count,
    );
    map.place_nomads(
        player,
        avoid![water_class, 4, forest, 1, metal, 4, rock, 4, hill, 4, food, 2, island, 4],
    );
    map.set_sun_color(0.6, 0.6, 0.6);
    map.set_sun_elevation(PI / 6.0);
    map.set_water_color(0.02, 0.17, 0.52);
    map.set_water_tint(0.494, 0.682, 0.808);
    map.set_water_murkiness(0.82);
    map.set_water_waviness(0.5);
    map.set_water_type("ocean");
    map.set_fog_factor(0.95);
    map.set_fog_thickness(0.09);
    map.set_saturation(0.28);
    map.set_effect("hdr");
    map.set_sky("fog");
}
