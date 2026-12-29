//! Gulf of Bothnia: Players start around a gulf dotted with small islands.
use super::common::*;

pub fn generate(map: &RandomMap) {
    let biome = map.biome();
    let is_lake_frozen = biome.is_frozen();
    let height_sea_ground = biome.height("seaGround");
    let height_shore = biome.height("shore");
    let height_land = biome.height("land");
    let fish = biome.amounts("fish");
    let hunt = biome.amounts("hunt");
    let berries = biome.amounts("berries");
    let bush = biome.amounts("bush");

    let forest1 = mix![
        grown(biome.forest_floor1, biome.tree1),
        grown(biome.forest_floor1, biome.tree2),
        biome.forest_floor1
    ];

    let forest2 = mix![
        grown(biome.forest_floor1, biome.tree4),
        grown(biome.forest_floor1, biome.tree5),
        biome.forest_floor1
    ];

    map.start_tile_centered(height_land, biome.main_terrain);
    let player_count = map.player_count();
    let center = map.center();
    let player = map.new_class();
    let hill = map.new_class();
    let forest = map.new_class();
    let lake = map.new_class();
    let water = if is_lake_frozen { map.new_class() } else { lake };
    let dirt = map.new_class();
    let rock = map.new_class();
    let metal = map.new_class();
    let food = map.new_class();
    let base_resource = map.new_class();
    let start_angle = map.random.angle();

    map.place_bases(
        &Placement::new(
            map.players_by_team(),
            map.places_with_angles(map.tiles(0.35), center, |i| {
                let share = if player_count == 1 {
                    1.0
                } else {
                    2.0 * i / (player_count as f64 - 1.0)
                };
                start_angle + 1.0 / 3.0 * PI * (1.0 + 2.0 * share)
            })
            .0,
        ),
        &Base {
            city: Some(City::new(biome.road_wild, biome.road)),
            animals: Some(Animals::chicken()),
            berries: Some(Berries::new(biome.fruit_bush)),
            mines: Some(Mines::new([biome.metal_large, biome.stone_large])),
            trees: Some(Trees::new(biome.tree1, 2)),
            decoration: Some(Decoration::new(biome.rock_medium)),
            ..Base::new(player, base_resource)
        },
    );
    map.progress(20);
    map.log("Creating the gulf");
    let gulf_lake_positions = [
        (200.0, map.tiles(0), map.tiles(0.175)),
        (120.0, map.tiles(0.3), map.tiles(0.2)),
        (100.0, map.tiles(0.5), map.tiles(0.225)),
    ];

    for (num_circles, x, radius) in gulf_lake_positions {
        let position = around(center, x, start_angle).round();

        map.create_area(
            chain(2, map.scale(5, 16).floor(), map.scale(35, num_circles).floor(), f64::INFINITY)
                .starting_with(&[radius.floor()])
                .at(position),
            (cover(biome.main_terrain), level(height_sea_ground, 4), mark(lake)),
            avoid![player, map.scale(20, 28)],
        );
    }

    if is_lake_frozen {
        let areas = map.create_areas(
            chain(1, 4, map.scale(16, 40), 0.3),
            (flat(-6), mark(water)),
            stay![lake, 2],
            map.scale(10, 40),
        );

        map.place_groups_in(
            &areas,
            &group([item(biome.fish, 1, 2, 0, 2)]).marking(food),
            stay![water, 1],
            (2.0 * map.scale(fish.0, fish.1), 20),
        );
    }

    map.cover_heights(height_shore, height_land, Limits::Neither, biome.shore);
    map.cover_heights(f64::NEG_INFINITY, height_shore, Limits::Highest, biome.water);
    map.create_bumps(avoid![lake, 2, player, 10]);

    if map.random.coin() {
        map.create_shaped_hills(
            terrains![biome.main_terrain, biome.cliff, biome.cliff],
            avoid![player, 20, hill, 15, lake, 0],
            hill,
            map.scale(1, 4) * player_count as f64,
            Shape::default(),
            0.5,
            18,
            4,
        );
    } else {
        let mountain = Mountain {
            height: map.scale(20, 40).floor(),
            ..Mountain::usual(map, biome.cliff, hill)
        };
        map.create_mountains_like(
            &mountain,
            avoid![player, 20, hill, 15, lake, 0],
            map.scale(1, 4) * player_count as f64,
        );
    }

    let (forest_trees, straggler_trees) = map.tree_counts(500, 3000, 0.7);
    map.create_default_forests(
        Forest::new(biome.forest_floor1, biome.forest_floor1, biome.forest_floor1, forest1, forest2),
        avoid![player, 20, forest, 16, hill, 0, lake, 2],
        forest,
        forest_trees,
    );

    map.progress(60);
    map.log("Creating dirt patches");
    map.create_layered_patches(
        [map.scale(3, 6), map.scale(5, 10), map.scale(8, 21)],
        terrains![
            mix![biome.main_terrain, biome.tier1_terrain],
            mix![biome.tier1_terrain, biome.tier2_terrain],
            mix![biome.tier2_terrain, biome.tier3_terrain]
        ],
        &[1.0, 1.0],
        avoid![lake, 6, forest, 0, hill, 0, dirt, 5, player, 12],
        map.scale(15, 45),
        dirt,
    );

    map.log("Creating grass patches");
    map.create_patches(
        [map.scale(2, 4), map.scale(3, 7), map.scale(5, 15)],
        biome.tier2_terrain,
        avoid![lake, 6, forest, 0, hill, 0, dirt, 5, player, 12],
        map.scale(15, 45),
        dirt,
    );
    map.progress(65);
    map.log("Creating metal mines");
    map.create_metal_mines(
        biome.metal_small,
        biome.metal_large,
        metal,
        avoid![lake, 2, forest, 0, player, map.scale(15, 25), hill, 1],
        0.9,
    );

    map.log("Creating stone mines");
    map.create_stone_mines(
        biome.stone_small,
        biome.stone_large,
        rock,
        avoid![lake, 2, forest, 0, player, map.scale(15, 25), hill, 1, metal, 10],
        0.9,
    );
    map.progress(70);

    map.create_decoration(
        [
            (vec![item(biome.rock_medium, 1, 3, 0, 1)], map.scale_area(16)),
            (
                vec![item(biome.rock_large, 1, 2, 0, 1), item(biome.rock_medium, 1, 3, 0, 2)],
                map.scale_area(8),
            ),
            (vec![item(biome.grass_short, 1, 2, 0, 1)], map.scale(bush.0, bush.1)),
            (
                vec![item(biome.grass, 2, 4, 0, 1.8), item(biome.grass_short, 3, 6, 1.2, 2.5)],
                map.scale(bush.0, bush.1),
            ),
            (
                vec![item(biome.bush_medium, 1, 2, 0, 2), item(biome.bush_small, 2, 4, 0, 2)],
                map.scale(bush.0, bush.1),
            ),
        ],
        avoid![lake, 0, forest, 0, player, 5, hill, 0, base_resource, 5],
    );
    map.progress(75);

    map.create_food(
        [
            (
                vec![item(biome.main_huntable_animal, 5, 7, 0, 4)],
                map.scale(hunt.0 / 2.0, hunt.1 / 2.0),
            ),
            (
                vec![item(biome.secondary_huntable_animal, 2, 3, 0, 2)],
                map.scale(hunt.0 / 2.0, hunt.1 / 2.0),
            ),
        ],
        avoid![lake, 3, forest, 0, player, 20, hill, 1, food, 20],
        food,
    );

    map.create_food(
        [(vec![item(biome.fruit_bush, 5, 7, 0, 4)], map.scale(berries.0, berries.1))],
        avoid![lake, 3, forest, 0, player, 20, hill, 1, food, 10],
        food,
    );

    if !is_lake_frozen {
        // actually it would work without an error without this if statement
        // but since this placer would fail most of the time on the frozen
        // lake -> save some time by just skipping it
        // fish are already placed when creating the holes in the ice
        map.create_food(
            [(vec![item(biome.fish, 2, 3, 0, 2)], 4.0 * map.scale(fish.0, fish.1))],
            avoid![food, 12] & stay![water, 2],
            food,
        );
    }

    map.progress(85);

    map.create_straggler_trees(
        &[biome.tree3],
        avoid![lake, 3, forest, 1, hill, 1, player, 12, metal, 6, rock, 6],
        forest,
        straggler_trees,
    );

    // Avoid the lake, even if frozen
    map.place_nomads(player, avoid![lake, 4, forest, 1, metal, 4, rock, 4, hill, 4, food, 2]);
}
