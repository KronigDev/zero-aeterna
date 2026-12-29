//! Open land with forests and hills.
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
    map.start(3, biome.main_terrain);

    let players = map.player_count();
    let player = map.new_class();
    let hill = map.new_class();
    let forests = map.new_class();
    let dirt = map.new_class();
    let rock = map.new_class();
    let metal = map.new_class();
    let food = map.new_class();
    let base_resource = map.new_class();

    let placement = map.place_by_pattern(map.tiles(0.35), map.tiles(0.1), map.random.angle());
    map.place_bases(
        &placement,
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

    map.create_bumps(avoid![player, 20]);
    let away = avoid![player, 20, hill, 15];
    if map.random.coin() {
        map.create_hills([biome.cliff, biome.cliff, biome.hill], away, hill, map.scale(3, 15));
    } else {
        map.create_mountains(biome.cliff, away, hill, map.scale(3, 15));
    }

    let (forest_trees, straggler_trees) = biome.tree_counts(map, 1);
    map.create_default_forests(
        Forest::new(biome.main_terrain, biome.forest_floor1, biome.forest_floor2, forest1, forest2),
        avoid![player, 20, forests, 18, hill, 0],
        forests,
        forest_trees,
    );
    map.progress(50);

    map.log("Creating dirt patches");
    map.create_layered_patches(
        [map.scale(3, 6), map.scale(5, 10), map.scale(8, 21)],
        terrains![
            [biome.main_terrain, biome.tier1_terrain],
            [biome.tier1_terrain, biome.tier2_terrain],
            [biome.tier2_terrain, biome.tier3_terrain]
        ],
        &[1.0, 1.0],
        avoid![forests, 0, hill, 0, dirt, 5, player, 12],
        map.scale(15, 45),
        dirt,
    );
    map.log("Creating grass patches");
    map.create_patches(
        [map.scale(2, 4), map.scale(3, 7), map.scale(5, 15)],
        biome.tier4_terrain,
        avoid![forests, 0, hill, 0, dirt, 5, player, 12],
        map.scale(15, 45),
        dirt,
    );
    map.progress(55);

    map.log("Creating metal mines");
    map.create_metal_mines(
        biome.metal_small,
        biome.metal_large,
        metal,
        avoid![forests, 1, player, map.scale(20, 35), hill, 1],
        1,
    );
    map.log("Creating stone mines");
    let away = avoid![forests, 1, player, map.scale(20, 35), hill, 1, metal, 10];
    map.create_stone_mines(biome.stone_small, biome.stone_large, rock, away, 1);
    map.progress(65);

    let plants = if biome.id == "generic/india" { 8.0 } else { 1.0 };
    map.create_decoration(
        [
            (vec![item(biome.rock_medium, 1, 3, 0, 1)], map.scale_area(16)),
            (
                vec![item(biome.rock_large, 1, 2, 0, 1), item(biome.rock_medium, 1, 3, 0, 2)],
                map.scale_area(8),
            ),
            (vec![item(biome.grass_short, 1, 2, 0, 1)], plants * map.scale_area(13)),
            (
                vec![item(biome.grass, 2, 4, 0, 1.8), item(biome.grass_short, 3, 6, 1.2, 2.5)],
                plants * map.scale_area(13),
            ),
            (
                vec![item(biome.bush_medium, 1, 2, 0, 2), item(biome.bush_small, 2, 4, 0, 2)],
                plants * map.scale_area(13),
            ),
        ],
        avoid![forests, 0, player, 10, hill, 0],
    );
    map.progress(70);

    map.create_food(
        [
            (vec![item(biome.main_huntable_animal, 5, 7, 0, 4)], 3 * players),
            (vec![item(biome.secondary_huntable_animal, 2, 3, 0, 2)], 3 * players),
        ],
        avoid![forests, 0, player, 20, hill, 1, metal, 4, rock, 4, food, 20],
        food,
    );
    map.progress(75);
    map.create_food(
        [(vec![item(biome.fruit_bush, 5, 7, 0, 4)], 3 * players)],
        avoid![forests, 0, player, 20, hill, 1, metal, 4, rock, 4, food, 10],
        food,
    );
    map.progress(85);

    map.create_straggler_trees(
        &[biome.tree1, biome.tree2, biome.tree4, biome.tree3],
        avoid![forests, 8, hill, 1, player, 12, metal, 6, rock, 6, food, 1],
        forests,
        straggler_trees,
    );
    map.place_nomads(player, avoid![forests, 1, metal, 4, rock, 4, hill, 4, food, 2]);
}
