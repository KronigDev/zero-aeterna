//! Gear: A land with waterways decorated in a manner similar to spider web.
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

    let height_sea_ground = -4.0;
    let height_shallow = -2.0;
    let height_land = 3.0;
    let height_ring = 4.0;
    let height_hill = 20.0;
    map.start_tile_centered(height_land, biome.main_terrain);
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
    let radius_players = map.tiles(0.35);
    let radius_central_lake = map.tiles(0.27);
    let radius_central_ring_land = map.tiles(0.21);
    let radius_central_water_ring = map.tiles(0.17);
    let radius_central_island = map.tiles(0.14);
    let radius_central_hill = map.tiles(0.12);
    let players = map.place_in_any_circle(radius_players);
    map.log("Determining number of rivers between players");
    // Most players that have so many rivers between each other, by the size of the map
    let limits: &[(usize, f64)] = match map.side() {
        128 => &[(2, 2.0)],
        192 => &[(3, 2.0)],
        256 | 320 => &[(3, 3.0), (4, 2.0)],
        384 => &[(3, 4.0), (4, 3.0), (5, 2.0)],
        448 => &[(2, 5.0), (4, 4.0), (5, 3.0), (6, 2.0)],
        _ => &[],
    };
    let split = limits
        .iter()
        .find(|(most, _)| player_count <= *most)
        .map_or(1.0, |(_, rivers)| *rivers);

    map.log("Creating big circular lake");
    map.create_area(disk(radius_central_lake).at(center), level(height_sea_ground, 4), ANYWHERE);
    map.log("Creating rivers between players");
    for m in times(player_count as f64 * split) {
        let angle = players.start_angle + (m as f64 + 0.5) * 2.0 * PI / (player_count as f64 * split);
        let position1 = around(center, map.tiles(0.15), angle);
        let position2 = around(center, map.tiles(0.6), angle);
        map.create_area(
            path(position1, position2, map.scale(14, 40), 0, map.scale(3, 9), 0.2, 0.05, 0),
            level(height_sea_ground, 4),
            avoid![player, 5],
        );
    }

    map.log("Create path from the island to the center");
    for m in times(player_count as f64 * split) {
        let angle = players.start_angle + m as f64 * 2.0 * PI / (player_count as f64 * split);
        let position1 = around(center, map.tiles(0.05), angle);
        let position2 = around(center, map.tiles(0.49), angle);
        map.create_area(
            path(position1, position2, map.scale(10, 40), 0, map.scale(3, 9), 0.2, 0.05, 0),
            level(height_land, 4),
            ANYWHERE,
        );
    }

    map.log("Creating ring of land connecting players");
    map.create_area(disk(radius_central_ring_land).at(center), level(height_ring, 4), ANYWHERE);
    map.log("Creating inner ring of water");
    map.create_area(disk(radius_central_water_ring).at(center), level(height_shallow, 3), ANYWHERE);
    map.log("Creating central island");
    map.create_area(disk(radius_central_island).at(center), level(height_ring, 3), ANYWHERE);
    map.log("Creating hill on the central island");
    map.create_area(disk(radius_central_hill).at(center), level(height_hill, 8), ANYWHERE);
    map.cover_heights(-6, 1, Limits::Lowest, biome.water);
    map.cover_heights(1, 2, Limits::Lowest, biome.shore);
    map.cover_heights(2, 21, Limits::Lowest, biome.main_terrain);
    map.mark_heights(-6, 0.5, Limits::Lowest, water);

    map.place_bases(
        &players,
        &Base {
            constraint: avoid![water, 2],
            defence: Defence::Towers,
            city: Some(City::new(biome.road_wild, biome.road)),
            animals: Some(Animals::chicken()),
            berries: Some(Berries::new(biome.fruit_bush)),
            mines: Some(Mines::new([biome.metal_large, biome.stone_large])),
            trees: Some(Trees::new(biome.tree1, 2)),
            decoration: Some(Decoration::new(biome.grass_short)),
            ..Base::new(player, base_resource)
        },
    );

    if map.random.coin() {
        map.create_hills(
            terrains![biome.main_terrain, biome.cliff, biome.main_terrain],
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
    map.create_forests(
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
    map.log("Creating stone mines");
    map.create_mines(
        [
            vec![
                item(biome.stone_small, 0, 2, 0, 4).turned(0, 2.0 * PI).apart(1),
                item(biome.stone_large, 1, 1, 0, 4).turned(0, 2.0 * PI).apart(4),
            ],
            vec![item(biome.stone_small, 2, 5, 1, 3)],
        ],
        avoid![water, 3, forest, 1, player, 20, rock, 10, hill, 1],
        rock,
    );

    map.log("Creating metal mines");
    map.create_mines(
        [vec![item(biome.metal_large, 1, 1, 0, 4)]],
        avoid![water, 3, forest, 1, player, 20, metal, 10, rock, 5, hill, 1],
        metal,
    );

    map.log("Creating fish");
    map.scatter(
        &group([item(biome.fish, 1, 1, 0, 3)]).marking(food),
        stay![water, 8] & avoid![food, 14],
        map.scale(400, 2000),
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

    map.create_straggler_trees(
        &[biome.tree1, biome.tree2, biome.tree4, biome.tree3],
        avoid![water, 5, forest, 7, hill, 1, player, 12, metal, 6, rock, 6],
        forest,
        straggler_trees,
    );

    map.place_nomads(player, avoid![water, 4, forest, 1, metal, 4, rock, 4, hill, 4, food, 2]);
}
