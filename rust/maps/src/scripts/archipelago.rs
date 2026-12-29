//! Archipelago: A maze of islands of different sizes and shapes.
use super::common::*;

pub fn generate(map: &RandomMap) {
    let biome = map.biome();
    let wood_treasure = "gaia/treasure/wood";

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

    let height_sea_ground = -5.0;
    let height_land = 3.0;
    let height_shore = 1.0;
    map.start_tile_centered(height_sea_ground, biome.water);
    let player_count = map.player_count();
    let player = map.new_class();
    let hill = map.new_class();
    let forest = map.new_class();
    let dirt = map.new_class();
    let rock = map.new_class();
    let metal = map.new_class();
    let food = map.new_class();
    let base_resource = map.new_class();
    let land = map.new_class();
    let island_radius = map.scale(22, 31);
    let players = map.place_by_pattern(map.tiles(0.35), map.tiles(0.1), map.random.angle());
    map.log("Creating player islands");
    for &position in &players.positions {
        map.create_area(
            chain(2, map.scale(5, 10).floor(), map.scale(25, 60).floor(), f64::INFINITY)
                .starting_with(&[island_radius.floor()])
                .at(position),
            (level(height_land, 4), mark(land)),
            ANYWHERE,
        );
    }

    map.log("Creating random islands");
    map.create_areas(
        chain(map.scale(4, 8).floor(), map.scale(8, 14).floor(), map.scale(25, 60).floor(), 0.07).within(map.scale(30, 70)),
        (level(height_land, 4), mark(land)),
        ANYWHERE,
        map.scale(1, 5) * map.random.whole(5, 10),
    );

    map.cover_heights(height_land - 0.6, height_land + 0.4, Limits::Both, biome.main_terrain);
    map.cover_heights(height_shore, height_land, Limits::Neither, biome.shore);
    map.cover_heights(height_sea_ground, height_shore, Limits::Highest, biome.water);

    // PlayerTileClass marked below
    map.place_bases(
        &players,
        &Base {
            class: None,
            defence: Defence::Towers,
            city: Some(City {
                radius: Some(island_radius / 3.0),
                ..City::new(biome.road_wild, biome.road).with(mark(player))
            }),
            animals: Some(Animals::chicken()),
            berries: Some(Berries::new(biome.fruit_bush)),
            mines: Some(Mines::new([biome.metal_large, biome.stone_large])),
            treasures: vec![(wood_treasure, 14.0)],
            trees: Some(Trees::new(biome.tree1, map.scale(15, 30))),
            decoration: Some(Decoration::new(biome.grass_short)),
            ..Base::new(base_resource, base_resource)
        },
    );

    map.create_bumps(avoid![player, 10] & stay![land, 5]);

    if map.random.coin() {
        map.create_hills(
            terrains![biome.main_terrain, biome.cliff, biome.hill],
            avoid![player, 2, hill, 15] & stay![land, 0],
            hill,
            map.scale(1, 4) * player_count as f64,
        );
    } else {
        map.create_mountains(
            biome.cliff,
            avoid![player, 2, hill, 15] & stay![land, 0],
            hill,
            map.scale(1, 4) * player_count as f64,
        );
    }

    // adjust biomes (especially wood)
    let (tree_amount, forest_spacing, player_spacing) = match biome.id {
        "generic/india" => (1.0, 20, 20),
        "generic/sahara" => (2.0, 13, 10),
        _ => (1.2, 13, 10),
    };

    let (forest_trees, straggler_trees) = biome.tree_counts(map, tree_amount);
    map.create_forests(
        Forest::new(biome.main_terrain, biome.forest_floor1, biome.forest_floor2, forest1, forest2),
        avoid![player, player_spacing, forest, forest_spacing, hill, 0] & stay![land, 3],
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
        avoid![forest, 0, hill, 0, dirt, 3, player, 12] & stay![land, 7],
        map.scale(15, 45),
        dirt,
    );

    map.log("Creating grass patches");
    map.create_patches(
        [map.scale(2, 4), map.scale(3, 7), map.scale(5, 15)],
        biome.dirt,
        avoid![forest, 0, hill, 0, dirt, 3, player, 12] & stay![land, 7],
        map.scale(15, 45),
        dirt,
    );
    map.progress(55);
    map.log("Creating stone mines");
    map.create_mines(
        [
            vec![
                item(biome.stone_small, 0, 2, 0, 4).turned(0, 2.0 * PI).apart(1),
                item(biome.stone_large, 1, 1, 0, 4),
            ],
            vec![item(biome.stone_small, 2, 5, 1, 3)],
        ],
        avoid![forest, 1, player, 7, rock, 10, hill, 1] & stay![land, 6],
        rock,
    );

    map.log("Creating metal mines");
    map.create_mines(
        [vec![item(biome.metal_large, 1, 1, 0, 4)]],
        avoid![forest, 1, player, 7, metal, 10, rock, 5, hill, 1] & stay![land, 6],
        metal,
    );
    map.progress(65);
    let planetm = if biome.id == "generic/india" { 8.0 } else { 1.0 };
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
        avoid![forest, 0, player, 0, hill, 0] & stay![land, 5],
    );
    map.progress(70);

    map.create_food(
        [
            (vec![item(biome.main_huntable_animal, 5, 7, 0, 4)], 3 * player_count),
            (vec![item(biome.secondary_huntable_animal, 2, 3, 0, 2)], 3 * player_count),
        ],
        avoid![forest, 0, player, 1, hill, 1, food, 20] & stay![land, 3],
        food,
    );

    map.progress(75);

    map.create_food(
        [(vec![item(biome.fruit_bush, 5, 7, 0, 4)], 3 * player_count)],
        avoid![forest, 0, player, 1, hill, 1, food, 10] & stay![land, 3],
        food,
    );

    map.progress(80);

    map.create_food(
        [(vec![item(biome.fish, 2, 3, 0, 2)], 35 * player_count)],
        avoid![land, 3, player, 2, food, 15],
        food,
    );

    map.progress(85);

    map.create_straggler_trees(
        &[biome.tree1, biome.tree2, biome.tree4, biome.tree3],
        avoid![forest, 7, hill, 1, player, 3, metal, 6, rock, 6] & stay![land, 7],
        forest,
        straggler_trees,
    );

    map.place_nomads(player, stay![land, 4] & avoid![forest, 1, metal, 4, rock, 4, hill, 4, food, 2]);
    map.set_water_waviness(4);
    map.set_water_type("ocean");
}
