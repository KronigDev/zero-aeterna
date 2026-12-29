//! Kerala: Players start in the southwestern shores of India between a sea and mountains.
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
    let palm = "gaia/tree/palm_tropic";
    let stone_large = "gaia/rock/tropical_large";
    let stone_small = "gaia/rock/tropical_small";
    let metal_large = "gaia/ore/tropical_large";
    let fish = "gaia/fish/generic";
    let deer = "gaia/fauna_deer";
    let sheep = "gaia/fauna_tiger";
    let bush = "gaia/fruit/berry_01";
    let rock_large = "actor|geology/stone_granite_large.xml";
    let rock_medium = "actor|geology/stone_granite_med.xml";
    let bush1 = "actor|props/flora/plant_tropic_a.xml";
    let bush2 = "actor|props/flora/plant_lg.xml";
    let bush3 = "actor|props/flora/plant_tropic_large.xml";
    let forest_d = mix![grown(forest_floor, tree), forest_floor];
    let forest_p = mix![grown(forest_floor, palm), forest_floor];
    let height_sea_ground = -5.0;
    let height_land = 3.0;
    let height_hill = 25.0;
    map.start(height_land, grass);
    let player_count = map.player_count();
    let center = map.center();
    let player = map.new_class();
    let hill = map.new_class();
    let forest = map.new_class();
    let water_class = map.new_class();
    let dirt = map.new_class();
    let rock = map.new_class();
    let metal = map.new_class();
    let food = map.new_class();
    let base_resource = map.new_class();
    let water_position = map.tiles(0.31);
    let player_position = map.tiles(0.55);
    let mountain_position = map.tiles(0.69);
    let start_angle = map.random.angle();

    map.place_bases(
        &Placement::new(
            map.players_by_team(),
            map.places_on_lines(0.0, vec2(center.x, player_position), map.tiles(0.2))
                .iter()
                .map(|pos| pos.rotate_around(start_angle, center))
                .collect::<Vec<_>>(),
        ),
        &Base {
            city: Some(City::new(road_wild, road)),
            animals: Some(Animals::chicken()),
            berries: Some(Berries::new(bush)),
            mines: Some(Mines::new([metal_large, stone_large])),
            trees: Some(Trees {
                distance: (12.0, 14.0),
                spread: (1.0, 3.0),
                ..Trees::new(tree, map.scale(12, 30))
            }),
            ..Base::new(player, base_resource)
        },
    );
    // No decoratives
    map.progress(15);

    map.create_river(&River {
        parallel: true,
        start: vec2(0, map.size()).rotate_around(start_angle - PI / 2.0, center),
        end: vec2(0, 0).rotate_around(start_angle - PI / 2.0, center),
        width: 2.0 * water_position,
        fade: 8.0,
        bed: height_sea_ground,
        land: height_land,
        meander_short: 20.0,
        in_water: Some(&|position, _, _| {
            map.mark(water_class, position);
        }),
        ..River::default()
    });

    map.log("Marking mountain area");
    let area_mountains = map.create_area(
        polygon(
            &[
                vec2(mountain_position, map.size()),
                vec2(mountain_position, 0),
                vec2(map.size(), map.size()),
                vec2(map.size(), 0),
            ]
            .iter()
            .map(|pos| pos.rotate_around(start_angle - PI / 2.0, center))
            .collect::<Vec<_>>(),
            f64::INFINITY,
        ),
        (),
        ANYWHERE,
    );

    map.log("Creating shores");
    for _ in times(map.scale(20, 120)) {
        let position = vec2(map.tiles(map.random.float(0.28, 0.34)), map.tiles(map.random.float(0.1, 0.9)))
            .rotate_around(start_angle - PI / 2.0, center)
            .round();
        map.create_area(
            chain(1, map.scale(4, 6).floor(), map.scale(16, 30).floor(), f64::INFINITY).at(position),
            (layered(terrains![grass, grass], &[2.0]), level(height_land, 3), unmark(water_class)),
            ANYWHERE,
        );
    }

    map.cover_heights(-6, 1, Limits::Lowest, water);
    map.cover_heights(1, 2.8, Limits::Lowest, shore_blend);
    map.cover_heights(0, 1, Limits::Lowest, shore);
    map.mark_heights(-6, 0.5, Limits::Lowest, water_class);
    map.progress(45);
    map.log("Creating hills");
    map.create_areas_in(
        &[area_mountains],
        chain(1, map.scale(4, 6).floor(), map.scale(16, 40).floor(), 0.1),
        (layered(terrains![cliff, grass], &[3.0]), level(height_hill, 3), mark(hill)),
        avoid![player, 20, hill, 5, water_class, 2, base_resource, 2],
        (map.scale(5, 100), 3),
    );

    map.log("Creating forests");
    let (forest_trees, straggler_trees) = map.tree_counts(1000, 6000, 0.7);
    let kinds = [
        terrains![mix![grass, grass, grass, grass, forest_d], mix![grass, grass, grass, forest_d]],
        terrains![mix![grass, grass, grass, grass, forest_p], mix![grass, grass, grass, forest_p]],
    ];
    let forest_size = forest_trees / (map.scale(3, 6) * player_count as f64);
    let num = (forest_size / kinds.len() as f64).floor();
    for &kind in &kinds {
        map.create_areas(
            chain(1, map.scale(3, 5).floor(), forest_trees / (num * map.scale(2, 4).floor()), 0.5),
            (layered(kind, &[2.0]), mark(forest)),
            avoid![player, 20, forest, 10, hill, 0, water_class, 8],
            num,
        );
    }

    map.progress(70);
    map.log("Creating grass patches");
    for size in [map.scale(3, 6), map.scale(5, 10), map.scale(8, 21)] {
        map.create_areas(
            chain(1, map.scale(3, 5).floor(), size, 0.5),
            (layered(terrains![grass_c, grass_a, grass_b], &[2.0, 1.0]), mark(dirt)),
            avoid![water_class, 8, forest, 0, hill, 0, player, 12, dirt, 16],
            map.scale(20, 80),
        );
    }

    for size in [map.scale(2, 4), map.scale(3, 7), map.scale(5, 15)] {
        map.create_areas(
            chain(1, map.scale(3, 5).floor(), size, 0.5),
            (cover(plants), mark(dirt)),
            avoid![water_class, 8, forest, 0, hill, 0, player, 12, dirt, 16],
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
        map.scale(4, 16),
    );
    map.log("Creating small stone quarries");
    map.scatter(
        &group([item(stone_small, 2, 5, 1, 3)]).marking(rock),
        avoid![water_class, 3, forest, 1, player, 20, rock, 10, hill, 1],
        map.scale(4, 16),
    );
    map.log("Creating metal mines");
    map.scatter(
        &group([item(metal_large, 1, 1, 0, 4)]).marking(metal),
        avoid![water_class, 3, forest, 1, player, 20, metal, 10, rock, 5, hill, 1],
        map.scale(4, 16),
    );

    map.log("Creating small decorative rocks");
    map.scatter(
        &group([item(rock_medium, 1, 3, 0, 1)]),
        avoid![water_class, 0, forest, 0, player, 0, hill, 0],
        3.0 * map.scale(16, 262),
    );
    map.log("Creating large decorative rocks");
    map.scatter(
        &group([item(rock_large, 1, 2, 0, 1), item(rock_medium, 1, 3, 0, 2)]),
        avoid![water_class, 0, forest, 0, player, 0, hill, 0],
        3.0 * map.scale(8, 131),
    );
    map.log("Creating small grass tufts");
    map.scatter(
        &group([item(bush1, 1, 2, 0, 1).turned(-PI / 8.0, PI / 8.0)]).overlapping(),
        avoid![water_class, 2, hill, 2, player, 2, dirt, 0],
        8.0 * map.scale(13, 200),
    );
    map.progress(90);
    map.log("Creating large grass tufts");
    map.scatter(
        &group([
            item(bush2, 2, 4, 0, 1.8).turned(-PI / 8.0, PI / 8.0),
            item(bush1, 3, 6, 1.2, 2.5).turned(-PI / 8.0, PI / 8.0),
        ])
        .overlapping(),
        avoid![water_class, 3, hill, 2, player, 2, dirt, 1, forest, 0],
        8.0 * map.scale(13, 200),
    );

    map.progress(95);
    map.log("Creating bushes");
    map.scatter(
        &group([item(bush3, 1, 2, 0, 2), item(bush2, 2, 4, 0, 2)]).overlapping(),
        avoid![water_class, 1, hill, 1, player, 1, dirt, 1],
        8.0 * map.scale(13, 200),
    );
    map.progress(96);

    map.create_straggler_trees(
        &[tree, palm],
        avoid![water_class, 5, forest, 1, hill, 1, player, 12, metal, 6, rock, 6],
        forest,
        straggler_trees,
    );

    map.log("Creating deer");
    map.scatter(
        &group([item(deer, 5, 7, 0, 4)]).marking(food),
        avoid![water_class, 3, forest, 0, player, 10, hill, 1, food, 20],
        3 * player_count,
    );
    map.progress(97);
    map.log("Creating berry bush");
    map.scatter(
        &group([item(bush, 5, 7, 0, 4)]).marking(food),
        avoid![water_class, 6, forest, 0, player, 20, hill, 1, food, 10],
        map.random.whole(1, 4) * player_count as f64 + 2.0,
    );

    map.log("Creating sheep");
    map.scatter(
        &group([item(sheep, 2, 3, 0, 2)]).marking(food),
        avoid![water_class, 3, forest, 0, player, 22, hill, 1, food, 20],
        3 * player_count,
    );
    map.log("Creating fish");
    map.scatter(
        &group([item(fish, 2, 3, 0, 2)]).marking(food),
        avoid![food, 14] & stay![water_class, 6],
        50 * player_count,
    );
    map.place_nomads(player, avoid![water_class, 4, hill, 2, forest, 1, metal, 4, rock, 4, food, 2]);
    map.set_sun_color(0.6, 0.6, 0.6);
    map.set_sun_elevation(PI / 3.0);
    map.set_water_color(0.524, 0.734, 0.839);
    map.set_water_tint(0.369, 0.765, 0.745);
    map.set_water_waviness(1);
    map.set_water_type("ocean");
    map.set_water_murkiness(0.35);
    map.set_fog_factor(0.4);
    map.set_fog_thickness(0.2);
    map.set_effect("hdr");
    map.set_contrast(0.7);
    map.set_saturation(0.65);
    map.set_bloom(0.6);
    map.set_sky("cirrus");
}
