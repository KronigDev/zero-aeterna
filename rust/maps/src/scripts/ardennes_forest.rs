//! Ardennes Forest: Each player starts deep in the forest.
use super::common::*;

pub fn generate(map: &RandomMap) {
    map.biome_named("generic/temperate");
    let primary = mix!["steppe_grass_03", "steppe_grass_03", "alpine_cliff_c", "temperate_grass_mud_01"];
    let grass = mix!["steppe_grass_04", "steppe_grass_04", "aegean_grass_dirt_03"];
    let pine_forest_floor = "steppe_grass_03";
    let forest_floor = mix![pine_forest_floor, pine_forest_floor, "temperate_grass_mud_01"];
    let cliff = mix!["alpine_cliff_c", "alpine_cliff_c", "temperate_cliff_01"];
    let city = mix!["new_alpine_citytile", "new_alpine_grass_dirt_a"];
    let grass_patch = mix!["alpine_grass_d"];
    let boar = "gaia/fauna_boar";
    let deer = "gaia/fauna_deer";
    let bear = "gaia/fauna_bear_brown";
    let pig = "gaia/fauna_pig";
    let berry_bush = "gaia/fruit/berry_01";
    let metal_small = "gaia/ore/alpine_small";
    let metal_large = "gaia/ore/temperate_large";
    let stone_small = "gaia/rock/alpine_small";
    let stone_large = "gaia/rock/temperate_large";
    let oak = "gaia/tree/oak";
    let oak_large = "gaia/tree/oak_large";
    let pine = "gaia/tree/pine";
    let aleppo_pine = "gaia/tree/fir";
    let tree_a = "actor|flora/trees/oak.xml";
    let tree_b = "actor|flora/trees/oak_large.xml";
    let tree_c = "actor|flora/trees/pine.xml";
    let tree_d = "actor|flora/trees/fir_tree.xml";
    let trees = [tree_a, tree_b, tree_c, tree_d];
    let grass_large = "actor|props/flora/grass_soft_large.xml";
    let wood_large = "actor|props/special/eyecandy/wood_pile_1_b.xml";
    let wood_a = "actor|props/special/eyecandy/wood_sm_pile_a.xml";
    let wood_b = "actor|props/special/eyecandy/wood_sm_pile_b.xml";
    let barrel = "actor|props/special/eyecandy/barrel_a.xml";
    let wheel = "actor|props/special/eyecandy/wheel_laying.xml";
    let celt_homestead = "actor|structures/celts/homestead.xml";
    let celt_house = "actor|structures/celts/house.xml";
    let celt_long_house = "actor|structures/celts/longhouse.xml";

    let forest = mix![
        grown(pine_forest_floor, oak),
        forest_floor,
        grown(pine_forest_floor, pine),
        forest_floor,
        grown(pine_forest_floor, aleppo_pine),
        forest_floor,
        forest_floor
    ];

    let height_ravine_valley = 2.0;
    let height_land = 30.0;
    let height_ravine_hill = 40.0;
    let height_hill = 50.0;
    let height_offset_ravine = 10.0;
    map.start(height_hill, primary);
    let player_count = map.player_count();
    let center = map.center();
    let player = map.new_class();
    let hill = map.new_class();
    let forest_class = map.new_class();
    let forest_join = map.new_class();
    let rock = map.new_class();
    let metal = map.new_class();
    let food = map.new_class();
    let base_resource = map.new_class();
    let hill_deco = map.new_class();
    let explorable = map.new_class();
    map.log("Creating the central dip");
    map.create_area(
        clump(disk_area(map.tiles(0.44)), 0.94, 0.05, 0.1).at(center),
        (layered(terrains![cliff, grass], &[3.0]), level(height_land, 3)),
        ANYWHERE,
    );
    map.progress(5);
    map.log("Finding hills");
    let noise0 = Noise::new(&map.random, 20);
    for ix in times(map.size()) {
        for iz in times(map.size()) {
            let position = vec2(ix, iz);
            let h = map.height(position);
            if h > height_ravine_hill {
                map.mark(hill, position);

                // Add hill noise
                let x = ix as f64 / (map.size() + 1.0);
                let z = iz as f64 / (map.size() + 1.0);
                let n = (noise0.at(x, z) - 0.5) * height_ravine_hill;
                map.set_height(position, h + n);
            }
        }
    }

    let players = map.place_by_pattern(map.tiles(0.35), map.tiles(0.1), map.random.angle());

    let distance_to_players = |x, z| {
        let mut r = 10000.0_f64;
        for &position in &players.positions {
            let dx = x - map.share(position.x);
            let dz = z - map.share(position.y);
            r = r.min(dx * dx + dz * dz);
        }
        r.sqrt()
    };

    let player_nearness = |x, z| {
        let d = map.tiles(distance_to_players(x, z));

        if d < 13.0 {
            return 0.0;
        }

        if d < 19.0 {
            return (d - 13.0) / (19.0 - 13.0);
        }

        1.0
    };

    map.progress(10);

    // Playerclass marked below
    // No decoratives
    map.place_bases(
        &players,
        &Base {
            class: None,
            city: Some(City {
                radius: Some(map.scale(5, 6)),
                smoothness: 0.05,
                ..City::new(city, city)
            }),
            animals: Some(Animals::new(pig)),
            berries: Some(Berries {
                count: (3.0, 3.0),
                ..Berries::new(berry_bush)
            }),
            mines: Some(Mines {
                distance: 16.0,
                ..Mines::new([metal_large, stone_large])
            }),
            trees: Some(Trees::new(oak, 2)),
            ..Base::new(base_resource, base_resource)
        },
    );

    map.log("Marking player territory");
    for &position in &players.positions {
        map.create_area(clump(250, 0.95, 0.3, 0.1).at(position), mark(player), ANYWHERE);
    }

    map.progress(30);
    map.log("Creating hills");
    for size in [map.scale(50, 800), map.scale(50, 400), map.scale(10, 30), map.scale(10, 30)] {
        let mountains = map.create_areas(
            clump(size, 0.1, 0.2, 0.1),
            (
                layered(terrains![cliff, mix![forest_floor, forest_floor, cliff]], &[2.0]),
                level(height_hill, if size < 50.0 { 2.0 } else { 4.0 }),
                mark(hill),
            ),
            avoid![player, 8, base_resource, 2, hill, 5],
            map.scale(1, 4),
        );

        if size > 100.0 && !mountains.is_empty() {
            map.create_areas_in(
                &mountains,
                clump(size * 0.3, 0.94, 0.05, 0.1),
                (layered(terrains![cliff, forest_floor], &[2.0]), raise(height_offset_ravine, 3)),
                stay![hill, 4],
                (mountains.len() * 2, 20),
            );
        }

        let ravine = map.create_areas(
            clump(size, 0.1, 0.2, 0.1),
            (
                layered(terrains![cliff, forest_floor], &[2.0]),
                level(height_ravine_valley, 2),
                mark(hill),
            ),
            avoid![player, 6, base_resource, 2, hill, 5],
            map.scale(1, 3),
        );

        if size > 150.0 && !ravine.is_empty() {
            map.log("Placing huts in ravines");
            map.scatter_in(
                &ravine,
                &group([map
                    .random
                    .pick(&[item(celt_house, 0, 1, 4, 5), item(celt_long_house, 1, 1, 4, 5)])
                    .clone()])
                .marking(hill_deco),
                avoid![hill_deco, 3] & stay![hill, 3],
                ravine.len() * 5,
            );

            map.scatter_in(
                &ravine,
                &group([map.random.pick(&[item(celt_homestead, 1, 1, 1, 1)]).clone()]).marking(hill_deco),
                avoid![hill_deco, 5] & stay![hill, 4],
                ravine.len() * 2,
            );

            // Place noise
            map.create_areas_in(
                &ravine,
                clump(size * 0.3, 0.94, 0.05, 0.1),
                (layered(terrains![cliff, forest_floor], &[2.0]), level(height_ravine_valley, 2)),
                avoid![hill_deco, 2] & stay![hill, 0],
                (ravine.len() * 2, 20),
            );

            map.create_areas_in(
                &ravine,
                clump(size * 0.1, 0.3, 0.05, 0.1),
                (
                    layered(terrains![cliff, forest_floor], &[2.0]),
                    level(height_ravine_hill, 2),
                    mark(hill),
                ),
                avoid![hill_deco, 2] & border(hill, 15, 1),
                (ravine.len() * 2, 50),
            );
        }
    }

    map.progress(50);

    for ix in times(map.size()) {
        for iz in times(map.size()) {
            let position = vec2(ix, iz);
            let h = map.height(position);

            if h > 35.0 && map.random.chance(0.1) || h < 15.0 && map.random.chance(0.05) && map.count_marked(hill_deco, position, 1) == 0.0
            {
                map.place_anywhere(
                    map.random.pick(&trees),
                    0,
                    position + vec2(map.random.float(0, 1), map.random.float(0, 1)),
                    map.random.angle(),
                );
            }
        }
    }

    let explorable_area = &[map.create_area(Everywhere, (), height(15, 45) & avoid![player, 1])];
    mark(explorable).paint(map, &explorable_area[0]);
    map.progress(55);

    // Add some general noise - after placing height dependant trees
    for ix in times(map.size()) {
        let x = ix as f64 / (map.size() + 1.0);
        for iz in times(map.size()) {
            let position = vec2(ix, iz);
            let z = iz as f64 / (map.size() + 1.0);
            let h = map.height(position);
            let pn = player_nearness(x, z);
            let n = (noise0.at(x, z) - 0.5) * 10.0;
            map.set_height(position, h + n * pn);
        }
    }

    map.progress(60);
    map.log("Creating forests");
    let (proto_porest_trees, straggler_trees) = map.tree_counts(1300, 8000, 0.8);
    let (forest_trees_join, forest_trees) = map.tree_counts(proto_porest_trees, proto_porest_trees, 0.25);
    let tree_num = forest_trees / map.scale(20, 70);
    map.create_areas_in(
        explorable_area,
        clump(forest_trees / tree_num, 0.1, 0.1, f64::INFINITY),
        (cover(forest), mark(forest_class)),
        avoid![player, 5, base_resource, 4, forest_class, 5, hill, 4],
        (tree_num, 100),
    );

    let join_num = forest_trees_join / (map.scale(4, 6) * player_count as f64);
    map.create_areas_in(
        explorable_area,
        clump(forest_trees_join / join_num, 0.1, 0.1, f64::INFINITY),
        (cover(forest), mark(forest_class), mark(forest_join)),
        avoid![player, 5, base_resource, 4, forest_join, 5, hill, 4] & border(forest_class, 1, 4),
        (join_num, 100),
    );

    map.progress(70);
    map.log("Creating grass patches");
    for size in [map.scale(3, 48), map.scale(5, 84), map.scale(8, 128)] {
        map.create_areas(
            clump(size, 0.3, 0.06, 0.5),
            cover(mix![grass, grass_patch]),
            avoid![forest_class, 0, hill, 2, player, 5],
            map.scale(15, 45),
        );
    }

    map.log("Creating chopped forest patches");
    {
        let size = map.scale(20, 120);
        map.create_areas(
            clump(size, 0.3, 0.06, 0.5),
            cover(forest_floor),
            avoid![forest_class, 1, hill, 2, player, 5],
            map.scale(4, 12),
        );
    }

    map.progress(75);
    map.log("Creating metal mines");
    map.create_metal_mines(
        metal_small,
        metal_large,
        metal,
        stay![explorable, 1] & avoid![forest_class, 0, player, map.scale(15, 25), hill, 1],
        1,
    );

    map.log("Creating stone mines");
    map.create_stone_mines(
        stone_small,
        stone_large,
        rock,
        stay![explorable, 1] & avoid![forest_class, 0, player, map.scale(15, 25), hill, 1, metal, 10],
        1,
    );

    map.progress(80);
    map.log("Creating wildlife");
    map.scatter_in(
        explorable_area,
        &group([item(deer, 5, 7, 0, 4)]).marking(food),
        avoid![hill, 4, forest_class, 0, player, 0, base_resource, 20],
        3 * player_count,
    );

    map.scatter_in(
        explorable_area,
        &group([item(boar, 2, 3, 0, 5)]).marking(food),
        avoid![hill, 4, forest_class, 0, player, 0, base_resource, 15],
        player_count,
    );

    map.scatter_in(
        explorable_area,
        &group([item(bear, 1, 1, 0, 4)]).overlapping().marking(food),
        avoid![hill, 4, forest_class, 0, player, 20],
        map.scale(3, 12),
    );
    map.progress(85);
    map.log("Creating berry bush");
    map.scatter(
        &group([item(berry_bush, 5, 7, 0, 4)]).marking(food),
        avoid![forest_class, 0, player, 20, hill, 4, food, 20],
        map.random.whole(3, 12) * player_count as f64 + 2.0,
    );

    map.log("Creating decorative props");
    map.scatter_in(
        explorable_area,
        &group([
            item(wood_a, 1, 2, 0, 1),
            item(wood_b, 1, 3, 0, 1),
            item(wheel, 0, 2, 0, 1),
            item(wood_large, 0, 1, 0, 1),
            item(barrel, 0, 2, 0, 1),
        ]),
        avoid![forest_class, 0],
        map.scale(5, 50),
    );
    map.progress(90);
    map.log("Creating straggler trees");
    let kinds = [oak, oak_large, pine, aleppo_pine];
    let straggler_num = (straggler_trees / kinds.len() as f64).floor();
    for &kind in &kinds {
        map.scatter_in(
            explorable_area,
            &group([item(kind, 1, 1, 0, 3)]).marking(forest_class),
            avoid![forest_class, 4, hill, 5, player, 10, base_resource, 2, metal, 5, rock, 5],
            straggler_num,
        );
    }

    map.progress(95);
    map.log("Creating grass tufts");
    map.scatter_in(
        explorable_area,
        &group([item(grass_large, 1, 2, 0, 1).turned(-PI / 8.0, PI / 8.0)]).overlapping(),
        avoid![hill, 2, player, 2],
        map.scale(50, 300),
    );
    map.place_nomads(player, avoid![forest_class, 1, metal, 4, rock, 4, hill, 4, food, 2]);
}
