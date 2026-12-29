//! Syria: Players start in a plains with slightly rolling highlands.
use super::common::*;

pub fn generate(map: &RandomMap) {
    let main_dirt = mix!["desert_dirt_rocks_1", "desert_dirt_cracks"];
    let forest_floor1 = "forestfloor_dirty";
    let forest_floor2 = "desert_forestfloor_palms";
    let grass_sands = "desert_grass_a_sand";
    let grass = "desert_grass_a";
    let secondary_dirt = "medit_dirt_dry";
    let cliff = mix!["desert_cliff_persia_1", "desert_cliff_persia_2"];
    let hill = mix!["desert_dirt_rocks_1", "desert_dirt_rocks_2", "desert_dirt_rocks_3"];
    let dirt = mix!["desert_dirt_rough", "desert_dirt_rough_2"];
    let road = "desert_shore_stones";
    let road_wild = "desert_grass_a_stones";
    let tamarix = "gaia/tree/tamarix";
    let palm = "gaia/tree/date_palm";
    let pine = "gaia/tree/aleppo_pine";
    let bush = "gaia/fruit/grapes";
    let camel = "gaia/fauna_camel";
    let gazelle = "gaia/fauna_gazelle";
    let lion = "gaia/fauna_lion";
    let stone_large = "gaia/rock/desert_large";
    let stone_small = "gaia/rock/desert_small";
    let metal_large = "gaia/ore/desert_large";
    let rock = "actor|geology/stone_desert_med.xml";
    let bush_a = "actor|props/flora/bush_desert_dry_a.xml";
    let bush_b = "actor|props/flora/bush_desert_dry_a.xml";
    let bushes = [bush_a, bush_b];
    let forest_p = mix![grown(forest_floor2, palm), forest_floor2];
    let forest_t = mix![grown(forest_floor1, tamarix), forest_floor2];
    let height_land = 1.0;
    let height_hill = 22.0;
    let height_offset_bump = 2.0;
    map.start(height_land, main_dirt);
    let player_count = map.player_count();
    let player = map.new_class();
    let hill_class = map.new_class();
    let forest = map.new_class();
    let rock_class = map.new_class();
    let metal = map.new_class();
    let food = map.new_class();
    let base_resource = map.new_class();
    let grass_class = map.new_class();
    let players = map.place_by_pattern(map.tiles(0.35), map.tiles(0.1), map.random.angle());
    map.log("Creating big grass patches around the playerbases");
    for &position in &players.positions {
        if !map.settings.nomad {
            map.create_area(
                clump(disk_area(map.base_radius()), 0.9, 0.5, f64::INFINITY).at(position),
                mark(player),
                ANYWHERE,
            );
        }

        map.create_area(
            chain(
                2,
                map.scale(5, 12).floor(),
                map.scale(25, 60).floor() / (if map.settings.nomad { 2.0 } else { 1.0 }),
                f64::INFINITY,
            )
            .starting_with(&[map.scale(16, 30).floor()])
            .at(position),
            (layered(terrains![grass_sands, grass], &[3.0]), mark(grass_class)),
            ANYWHERE,
        );
    }
    map.progress(10);

    // PlayerTileClass marked above
    // No decoratives
    map.place_bases(
        &players,
        &Base {
            class: None,
            city: Some(City {
                border: 3.0,
                radius: Some(10.0),
                ..City::new(road_wild, road)
            }),
            animals: Some(Animals::chicken()),
            berries: Some(Berries::new(bush)),
            mines: Some(Mines {
                around: vec![any_item(&bushes, 2, 4, 2, 3)],
                ..Mines::new([metal_large, stone_large])
            }),
            trees: Some(Trees::new(map.random.pick(&[palm, tamarix]), 3)),
            ..Base::new(base_resource, base_resource)
        },
    );
    map.progress(20);
    map.log("Creating bumps");
    map.create_areas(
        clump(map.scale(20, 50), 0.3, 0.06, f64::INFINITY),
        raise(height_offset_bump, 2),
        avoid![player, 13],
        map.scale(300, 800),
    );

    map.log("Creating hills");
    map.create_areas(
        chain(1, map.scale(4, 6).floor(), map.scale(16, 40).floor(), 0.5),
        (layered(terrains![cliff, hill], &[2.0]), level(height_hill, 2), mark(hill_class)),
        avoid![player, 3, grass_class, 1, hill_class, 10],
        map.scale(1, 3) * player_count as f64 * 3.0,
    );

    map.progress(25);
    map.log("Creating forests");
    let (forest_trees, straggler_trees) = map.tree_counts(400, 2000, 0.7);
    let kinds = [
        terrains![mix![main_dirt, forest_floor2, forest_p], mix![forest_floor2, forest_p]],
        terrains![mix![main_dirt, forest_floor1, forest_t], mix![forest_floor1, forest_t]],
    ];
    let forest_size = forest_trees / (map.scale(3, 6) * player_count as f64);
    let num = (forest_size / kinds.len() as f64).floor();
    for &kind in &kinds {
        map.create_areas(
            chain(1, map.scale(3, 5).floor(), forest_trees / (num * map.scale(2, 4).floor()), 0.5),
            (layered(kind, &[2.0]), mark(forest)),
            avoid![player, 1, grass_class, 1, forest, 10, hill_class, 1],
            num,
        );
    }

    map.progress(40);
    map.log("Creating dirt patches");
    for size in [map.scale(3, 6), map.scale(5, 10), map.scale(8, 21)] {
        map.create_areas(
            chain(1, map.scale(3, 5).floor(), size, 0.5),
            layered(terrains![secondary_dirt, dirt], &[1.0]),
            avoid![hill_class, 0, forest, 0, player, 8, grass_class, 1],
            map.scale(50, 90),
        );
    }
    map.progress(60);
    map.log("Creating big patches");
    for size in [map.scale(6, 30), map.scale(10, 50), map.scale(16, 70)] {
        map.create_areas(
            chain(1, map.scale(3, 5).floor(), size, 0.5),
            layered(terrains![secondary_dirt, dirt], &[1.0]),
            avoid![hill_class, 0, forest, 0, player, 8, grass_class, 1],
            map.scale(30, 90),
        );
    }
    map.progress(70);
    map.log("Creating stone mines");
    map.scatter(
        &group([
            item(stone_small, 0, 2, 0, 4).turned(0, 2.0 * PI).apart(1),
            item(stone_large, 1, 1, 0, 4).turned(0, 2.0 * PI).apart(4),
            any_item(&bushes, 2, 4, 0, 2),
        ])
        .marking(rock_class),
        avoid![forest, 1, player, 10, rock_class, 10, hill_class, 1, grass_class, 1],
        map.scale(2, 8),
    );

    map.log("Creating small stone quarries");
    map.scatter(
        &group([item(stone_small, 2, 5, 1, 3), any_item(&bushes, 2, 4, 0, 2)]).marking(rock_class),
        avoid![forest, 1, player, 10, rock_class, 10, hill_class, 1, grass_class, 1],
        map.scale(2, 8),
    );

    map.log("Creating metal mines");
    map.scatter(
        &group([item(metal_large, 1, 1, 0, 4), any_item(&bushes, 2, 4, 0, 2)]).marking(metal),
        avoid![forest, 1, player, 10, metal, 10, rock_class, 5, hill_class, 1, grass_class, 1],
        map.scale(2, 8),
    );

    map.log("Creating small decorative rocks");
    map.scatter(
        &group([item(rock, 1, 3, 0, 1)]),
        avoid![forest, 0, player, 0, hill_class, 0],
        map.scale(16, 262),
    );
    map.log("Creating bushes");
    map.scatter(
        &group([item(bush_b, 1, 2, 0, 1), item(bush_a, 1, 3, 0, 2)]),
        avoid![forest, 0, player, 0, hill_class, 0],
        map.scale(50, 500),
    );
    map.progress(80);
    map.log("Creating gazelle");
    map.scatter(
        &group([item(gazelle, 5, 7, 0, 4)]).marking(food),
        avoid![forest, 0, player, 1, hill_class, 1, food, 20, grass_class, 2],
        3 * player_count,
    );

    map.log("Creating lions");
    map.scatter(
        &group([item(lion, 2, 3, 0, 2)]).marking(food),
        avoid![forest, 0, player, 1, hill_class, 1, food, 20, grass_class, 2],
        3 * player_count,
    );

    map.log("Creating camels");
    map.scatter(
        &group([item(camel, 2, 3, 0, 2)]).marking(food),
        avoid![forest, 0, player, 1, hill_class, 1, food, 20, grass_class, 2],
        3 * player_count,
    );
    map.progress(85);

    map.create_straggler_trees(
        &[palm, tamarix, pine],
        avoid![forest, 1, hill_class, 1, player, 1, metal, 6, rock_class, 6],
        forest,
        straggler_trees,
    );

    map.create_straggler_trees(
        &[palm, tamarix, pine],
        avoid![forest, 1, hill_class, 1, player, 1, metal, 6, rock_class, 6] & stay![grass_class, 3],
        forest,
        straggler_trees * (if map.settings.nomad { 3.0 } else { 1.0 }),
    );

    map.place_nomads(player, avoid![forest, 1, metal, 4, rock_class, 4, hill_class, 4, food, 2]);
    map.set_sky("sunny");
    map.set_sun_elevation(PI / 8.0);
    map.set_sun_rotation(map.random.angle());
    map.set_sun_color(0.746, 0.718, 0.539);
    map.set_water_color(0.292, 0.347, 0.691);
    map.set_water_tint(0.550, 0.543, 0.437);
    map.set_water_murkiness(0.83);
    map.set_fog_color(0.8, 0.76, 0.61);
    map.set_fog_thickness(0.2);
    map.set_fog_factor(0.4);
    map.set_effect("hdr");
    map.set_contrast(0.65);
    map.set_saturation(0.42);
    map.set_bloom(0.6);
}
