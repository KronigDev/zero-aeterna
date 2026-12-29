//! Lake: Players start around a lake in the center of the map.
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

    let height_sea_ground = -3.0;
    let height_land = 3.0;
    map.start(height_land, biome.main_terrain);
    let player_count = map.player_count();
    let center = map.center();
    let player = map.new_class();
    let hill = map.new_class();
    let forest = map.new_class();
    let water = map.new_class();
    let dirt = map.new_class();
    let rock = map.new_class();
    let metal = map.new_class();
    let food = map.new_class();
    let base_resource = map.new_class();
    let pattern = map.settings.player_placement;
    let team_dist = if pattern == "river" { 0.55 } else { 0.35 };
    let players = map.place_by_pattern(map.tiles(team_dist), map.tiles(0.1), map.random.angle());
    map.log("Preventing water in player territory");
    for &position in &players.positions {
        map.mark_civic_centre(position, player);
    }

    map.log("Creating the lake...");
    map.create_area(
        chain(2, map.scale(5, 16).floor(), map.scale(35, 200).floor(), f64::INFINITY)
            .starting_with(&[map.tiles(0.2).floor()])
            .at(center),
        (level(height_sea_ground, 4), mark(water)),
        avoid![player, 20],
    );

    map.log("Creating more shore jaggedness");
    map.create_areas(
        chain(2, map.scale(4, 6).floor(), 3, f64::INFINITY),
        (layered(terrains![biome.cliff, biome.hill], &[2.0]), unmark(water)),
        border(water, 4, 7),
        (map.scale(12, 130) * 2.0, 150),
    );

    map.cover_heights(2.4, 3.4, Limits::Both, biome.main_terrain);
    map.cover_heights(1, 2.4, Limits::Neither, biome.shore);
    map.cover_heights(-8, 1, Limits::Highest, biome.water);
    map.mark_heights(-6, 0, Limits::Lowest, water);

    // PlayerTileClass marked above
    map.place_bases(
        &players,
        &Base {
            class: None,
            city: Some(City::new(biome.road_wild, biome.road)),
            animals: Some(Animals::chicken()),
            berries: Some(Berries::new(biome.fruit_bush)),
            mines: Some(Mines::new([biome.metal_large, biome.stone_large])),
            trees: Some(Trees::new(biome.tree1, 5)),
            decoration: Some(Decoration::new(biome.grass_short)),
            ..Base::new(base_resource, base_resource)
        },
    );
    map.progress(20);
    map.create_bumps(avoid![water, 2, player, 20]);

    if map.random.coin() {
        map.create_hills(
            terrains![biome.main_terrain, biome.cliff, biome.hill],
            avoid![player, 20, hill, 15, water, 2],
            hill,
            map.scale(1, 4) * player_count as f64,
        );
    } else {
        map.create_mountains(
            biome.cliff,
            avoid![player, 20, hill, 15, water, 2],
            hill,
            map.scale(1, 4) * player_count as f64,
        );
    }

    let (forest_trees, straggler_trees) = biome.tree_counts(map, 1);
    map.create_default_forests(
        Forest::new(biome.main_terrain, biome.forest_floor1, biome.forest_floor2, forest1, forest2),
        avoid![player, 20, forest, 17, hill, 0, water, 2],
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
        avoid![water, 3, forest, 0, hill, 0, dirt, 5, player, 12],
        map.scale(15, 45),
        dirt,
    );

    map.log("Creating grass patches");
    map.create_patches(
        [map.scale(2, 4), map.scale(3, 7), map.scale(5, 15)],
        biome.tier4_terrain,
        avoid![water, 3, forest, 0, hill, 0, dirt, 5, player, 12],
        map.scale(15, 45),
        dirt,
    );
    map.progress(55);
    map.log("Creating metal mines");
    map.create_metal_mines(
        biome.metal_small,
        biome.metal_large,
        metal,
        avoid![water, 3, forest, 1, player, map.scale(20, 35), hill, 1],
        1,
    );

    map.log("Creating stone mines");
    map.create_stone_mines(
        biome.stone_small,
        biome.stone_large,
        rock,
        avoid![water, 3, forest, 1, player, map.scale(20, 35), hill, 1, metal, 10],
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
        avoid![water, 0, forest, 0, player, 0, hill, 0],
    );

    map.progress(70);

    map.create_food(
        [
            (vec![item(biome.main_huntable_animal, 5, 7, 0, 4)], 3 * player_count),
            (vec![item(biome.secondary_huntable_animal, 2, 3, 0, 2)], 3 * player_count),
        ],
        avoid![water, 3, forest, 0, player, 20, hill, 1, food, 20],
        food,
    );

    map.create_food(
        [(vec![item(biome.fruit_bush, 5, 7, 0, 4)], 3 * player_count)],
        avoid![water, 3, forest, 0, player, 20, hill, 1, food, 10],
        food,
    );

    map.create_food(
        [(vec![item(biome.fish, 2, 3, 0, 2)], 65 * player_count)],
        avoid![food, 12] & stay![water, 4],
        food,
    );

    map.progress(85);

    map.create_straggler_trees(
        &[biome.tree1, biome.tree2, biome.tree4, biome.tree3],
        avoid![water, 5, forest, 7, hill, 1, player, 12, metal, 6, rock, 6],
        forest,
        straggler_trees,
    );

    map.place_nomads(player, avoid![water, 4, hill, 2, forest, 1, metal, 4, rock, 4, food, 2]);
    map.set_water_waviness(4);
    map.set_water_type("lake");
}
