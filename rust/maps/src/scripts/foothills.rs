//! Foothills: A land map with rolling hills and no obstructions.
use super::common::*;

pub fn generate(map: &RandomMap) {
    let biome = map.biome();

    let forest1 = mix![
        grown(biome.forest_floor2, biome.tree1),
        grown(biome.forest_floor2, biome.tree2),
        biome.forest_floor2
    ];
    let forest2 = mix![
        grown(biome.forest_floor1, biome.tree4),
        grown(biome.forest_floor1, biome.tree5),
        biome.forest_floor1
    ];

    let height_land = 3.0;
    map.start(height_land, biome.main_terrain);
    let player_count = map.player_count();
    let player = map.new_class();
    let hill = map.new_class();
    let forest = map.new_class();
    let dirt = map.new_class();
    let rock = map.new_class();
    let metal = map.new_class();
    let food = map.new_class();
    let base_resource = map.new_class();
    let circle_dist = map.random.float(0.33, 0.42);
    let team_dist = match map.settings.player_placement {
        "circle" => circle_dist,
        "river" => 0.47,
        _ => 0.33,
    };
    let players = map.place_by_pattern(map.tiles(team_dist), map.tiles(0.1), map.random.angle());

    // No decoratives
    map.place_bases(
        &players,
        &Base {
            city: Some(City::new(biome.road_wild, biome.road)),
            animals: Some(Animals::chicken()),
            berries: Some(Berries::new(biome.fruit_bush)),
            mines: Some(Mines::new([biome.metal_large, biome.stone_large])),
            trees: Some(Trees::new(biome.tree1, 5)),
            ..Base::new(player, base_resource)
        },
    );
    map.progress(20);

    for _ in map.random.counts(40, 90) {
        let elev_rand = map.random.whole(6, 12);
        map.create_area(
            chain(12, 28, map.scale(5, 30).floor(), f64::INFINITY)
                .starting_with(&[map.tiles(0.01).floor()])
                .at(vec2(map.tiles(map.random.float(0, 1)), map.tiles(map.random.float(0, 1)))),
            (
                layered(
                    terrains![biome.hill, biome.main_terrain, biome.cliff],
                    &[(elev_rand / 5.0).floor(), 40.0],
                ),
                level(elev_rand, map.random.whole(18, 35)),
                mark(hill),
            ),
            avoid![player, 34, hill, 8],
        );
    }
    for _ in map.random.counts(60, 100) {
        let elev_rand = map.random.whole(14, 36);
        map.create_area(
            chain(10, 20, map.scale(8, 15).floor(), f64::INFINITY)
                .starting_with(&[map.tiles(0.01).floor()])
                .at(vec2(map.tiles(map.random.float(0, 1)), map.tiles(map.random.float(0, 1)))),
            (
                layered(
                    terrains![biome.cliff, biome.hill, biome.main_terrain],
                    &[(elev_rand / 8.0).floor(), 40.0],
                ),
                level(elev_rand, map.random.whole(18, 25)),
                mark(hill),
            ),
            avoid![base_resource, 2, player, 30] & stay![hill, 1],
        );
    }

    let (forest_trees, straggler_trees) = biome.tree_counts(map, 1);
    map.create_default_forests(
        Forest::new(biome.main_terrain, biome.forest_floor1, biome.forest_floor2, forest1, forest2),
        avoid![player, 20, forest, 18],
        forest,
        forest_trees,
    );

    map.progress(50);
    map.log("Creating dirt patches");
    map.create_layered_patches(
        [map.scale(3, 6), map.scale(5, 10), map.scale(8, 21)],
        terrains![
            mix![biome.main_terrain, biome.tier1_terrain],
            mix![biome.tier1_terrain, biome.tier2_terrain],
            mix![biome.tier2_terrain, biome.tier3_terrain]
        ],
        &[1.0, 1.0],
        avoid![forest, 0, dirt, 5, player, 12],
        map.scale(15, 45),
        dirt,
    );

    map.log("Creating grass patches");
    map.create_patches(
        [map.scale(2, 4), map.scale(3, 7), map.scale(5, 15)],
        biome.tier4_terrain,
        avoid![forest, 0, dirt, 5, player, 12],
        map.scale(15, 45),
        dirt,
    );
    map.progress(55);
    map.log("Creating metal mines");
    map.create_metal_mines(
        biome.metal_small,
        biome.metal_large,
        metal,
        avoid![forest, 1, player, map.scale(20, 35)],
        1,
    );

    map.log("Creating stone mines");
    map.create_stone_mines(
        biome.stone_small,
        biome.stone_large,
        rock,
        avoid![forest, 1, player, map.scale(20, 35), metal, 10],
        1,
    );

    map.progress(65);
    let mut planetm = 1.0;

    if biome.id == "generic/india" {
        planetm = 8.0;
    }

    map.create_decoration(
        [
            (vec![item(biome.rock_medium, 1, 3, 0, 1)], map.scale_area(16)),
            (
                vec![item(biome.rock_large, 1, 2, 0, 1), item(biome.rock_medium, 1, 3, 0, 2)],
                map.scale_area(8),
            ),
            (vec![item(biome.grass_short, 1, 2, 0, 1)], planetm * map.scale_area(13)),
            (
                vec![item(biome.grass, 2, 4, 0, 1.8), item(biome.grass_short, 3, 6, 1.2, 2.5)],
                planetm * map.scale_area(13),
            ),
            (
                vec![item(biome.bush_medium, 1, 2, 0, 2), item(biome.bush_small, 2, 4, 0, 2)],
                planetm * map.scale_area(13),
            ),
        ],
        avoid![forest, 0, player, 10],
    );

    map.progress(70);

    map.create_food(
        [
            (vec![item(biome.main_huntable_animal, 5, 7, 0, 4)], 3 * player_count),
            (vec![item(biome.secondary_huntable_animal, 2, 3, 0, 2)], 3 * player_count),
        ],
        avoid![forest, 0, player, 20, metal, 4, rock, 4, food, 20],
        food,
    );

    map.progress(75);

    map.create_food(
        [(vec![item(biome.fruit_bush, 5, 7, 0, 4)], 3 * player_count)],
        avoid![forest, 0, player, 20, metal, 4, rock, 4, food, 10],
        food,
    );

    map.progress(85);

    map.create_straggler_trees(
        &[biome.tree1, biome.tree2, biome.tree4, biome.tree3],
        avoid![forest, 8, player, 12, metal, 6, rock, 6, food, 1],
        forest,
        straggler_trees,
    );

    map.place_nomads(player, avoid![forest, 1, metal, 4, rock, 4, food, 2]);
}
