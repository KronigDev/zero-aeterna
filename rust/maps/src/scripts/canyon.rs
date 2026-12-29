//! Canyon: Players start around the map in deep canyons.
use super::common::*;

pub fn generate(map: &RandomMap) {
    let biome = map.biome();
    let wood_treasure = "gaia/treasure/wood";
    let food_treasure = "gaia/treasure/food_bin";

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
    let height_hill = 30.0;
    map.start(height_hill, biome.main_terrain);
    let player_count = map.player_count();
    let center = map.center();
    let player = map.new_class();
    let hill = map.new_class();
    let hill2 = map.new_class();
    let forest = map.new_class();
    let dirt = map.new_class();
    let rock = map.new_class();
    let metal = map.new_class();
    let food = map.new_class();
    let base_resource = map.new_class();
    let land = map.new_class();
    let player_canyon_radius = map.scale(18, 32);
    let players = map.place_in_any_circle(map.tiles(0.35));

    map.log("Reserving space for the players, their initial forests and some less space therein without trees");
    for &position in &players.positions {
        for j in 1..=2 {
            map.create_area(
                clump(disk_area(player_canyon_radius / j as f64), 0.65, 0.1, f64::INFINITY).at(position),
                (
                    cover(biome.main_terrain),
                    level(height_land, 2),
                    mark(if j == 1 || map.settings.nomad { land } else { player }),
                ),
                ANYWHERE,
            );
        }
    }

    map.log("Creating center area");
    map.create_area(
        clump(disk_area(map.tiles(0.16)), 0.7, 0.1, f64::INFINITY).at(center),
        (cover(biome.main_terrain), level(height_land, 3), mark(land)),
        ANYWHERE,
    );

    map.create_area(clump(150, 0.6, 0.3, f64::INFINITY).at(center), mark(hill), ANYWHERE);
    map.log("Creating hills");
    for _ in times(map.scale(9, 16)) {
        map.create_area(
            path(
                vec2(map.random.below(1, map.size()), map.random.below(1, map.size())),
                vec2(map.random.below(1, map.size()), map.random.below(1, map.size())),
                map.scale(11, 16),
                0.4,
                3.0 * map.scale(1, 4),
                0.1,
                0,
                0,
            ),
            (level(height_hill, 3), mark(hill2)),
            avoid![player, 6, hill2, 3, hill, 2],
        );
    }

    for _ in times(map.scale(5, 30)) {
        let position = vec2(map.random.whole(1, map.size() - 1.0), map.random.whole(1, map.size() - 1.0));

        map.create_area(
            clump(disk_area(map.tiles(0.06)), 0.7, 0.1, f64::INFINITY).at(position),
            (cover(biome.main_terrain), level(height_land, 3), mark(land)),
            avoid![land, 6],
        );

        let mut nearest: Vec<Vec2> = players.positions.iter().rev().copied().collect();
        nearest.sort_by(|a, b| position.distance_to(*a).total_cmp(&position.distance_to(*b)));
        for player_position in nearest.into_iter().take(2) {
            map.create_area(
                path(position, player_position, map.scale(11, 17), 0.4, map.scale(3, 12), 0.1, 0.1, 0),
                (cover(biome.main_terrain), level(height_land, 3), mark(land)),
                ANYWHERE,
            );
        }
    }

    map.log("Creating paths from players to neighbor and center");
    for i in 0..player_count {
        let neighbor = if i + 1 < player_count { i + 1 } else { 0 };
        for position in [players.positions[neighbor], center] {
            map.create_area(
                path(
                    players.positions[i],
                    position,
                    map.scale(8, 13),
                    0.4,
                    3.0 * map.scale(1, 4),
                    0.1,
                    0,
                    0,
                ),
                (
                    layered(terrains![biome.road_wild, biome.road], &[1.0]),
                    level(height_land, 2),
                    mark(land),
                    mark(hill),
                ),
                ANYWHERE,
            );
        }
    }

    map.log("Painting center place");
    map.create_area(clump(150, 0.6, 0.3, f64::INFINITY).at(center), cover(biome.road), ANYWHERE);

    // PlayerTileClass already marked above
    map.place_bases(
        &players,
        &Base {
            class: None,
            city: Some(City {
                radius: Some(player_canyon_radius / 3.0),
                ..City::new(biome.road, biome.road)
            }),
            animals: Some(Animals::chicken()),
            berries: Some(Berries::new(biome.fruit_bush)),
            mines: Some(Mines {
                distance: 11.0,
                ..Mines::new([biome.metal_large, biome.stone_large])
            }),
            trees: Some(Trees::usual(biome.tree1)),
            decoration: Some(Decoration::new(biome.grass_short)),
            ..Base::new(base_resource, base_resource)
        },
    );
    map.progress(20);
    map.cover_heights(3.1, 29, Limits::Neither, biome.cliff);
    map.mark_heights(3.1, 32, Limits::Neither, hill2);
    map.create_bumps(avoid![player, 2] & stay![land, 2]);

    map.create_hills(
        terrains![biome.cliff, biome.cliff, biome.hill],
        avoid![player, 2, hill, 8, hill2, 8] & stay![land, 5],
        hill,
        map.scale(10, 40),
    );

    // create hills outside the canyon
    map.create_shaped_hills(
        terrains![biome.cliff, biome.cliff, biome.main_terrain],
        avoid![land, 1, hill, 1],
        hill,
        map.scale(20, 150),
        Shape::default(),
        0.5,
        40,
        2,
    );

    let (forest_trees, straggler_trees) = biome.tree_counts(map, 1);
    map.create_forests(
        Forest::new(biome.main_terrain, biome.forest_floor1, biome.forest_floor2, forest1, forest2),
        avoid![player, 1, forest, 15, hill, 1, hill2, 0] & stay![land, 4],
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
        avoid![forest, 0, hill, 0, dirt, 5, player, 4, hill2, 0] & stay![land, 3],
        map.scale(15, 45),
        dirt,
    );

    map.log("Creating grass patches");
    map.create_patches(
        [map.scale(2, 4), map.scale(3, 7), map.scale(5, 15)],
        biome.tier4_terrain,
        avoid![forest, 0, hill, 0, dirt, 5, player, 4, hill2, 0] & stay![land, 3],
        map.scale(15, 45),
        dirt,
    );

    map.log("Creating stone mines");
    map.create_mines(
        [
            vec![
                item(biome.stone_small, 0, 2, 0, 4).turned(0, 2.0 * PI).apart(1),
                item(biome.stone_large, 1, 1, 0, 4).turned(0, 2.0 * PI).apart(4),
            ],
            vec![item(biome.stone_small, 2, 5, 1, 3)],
        ],
        avoid![forest, 1, player, 3, rock, 10, hill, 1, hill2, 1] & stay![land, 2],
        rock,
    );

    map.log("Creating metal mines");
    map.create_mines(
        [vec![item(biome.metal_large, 1, 1, 0, 4)]],
        avoid![forest, 1, player, 3, metal, 10, rock, 5, hill, 1, hill2, 1] & stay![land, 2],
        metal,
    );

    map.progress(65);
    let mut planetm = 1.0;

    if biome.id == "generic/india" {
        planetm = 8.0;
    }

    map.create_decoration(
        [
            (vec![item(biome.rock_medium, 1, 3, 0, 1)], 3.0 * map.scale_area(16)),
            (
                vec![item(biome.rock_large, 1, 2, 0, 1), item(biome.rock_medium, 1, 3, 0, 2)],
                3.0 * map.scale_area(8),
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
        avoid![forest, 0, player, 0, hill, 0],
    );

    map.log("Creating actor trees");
    map.scatter(&group([item(biome.dead_tree, 1, 1, 0, 1)]), avoid![land, 5], map.scale(200, 800));
    map.progress(70);

    map.create_food(
        [
            (vec![item(biome.main_huntable_animal, 5, 7, 0, 4)], 3 * player_count),
            (vec![item(biome.secondary_huntable_animal, 2, 3, 0, 2)], 3 * player_count),
        ],
        avoid![forest, 0, player, 4, hill, 1, food, 20, hill2, 1] & stay![land, 3],
        food,
    );

    map.create_food(
        [(vec![item(biome.fruit_bush, 5, 7, 0, 4)], 3 * player_count)],
        avoid![forest, 0, player, 4, hill, 1, food, 10, hill2, 1] & stay![land, 3],
        food,
    );

    map.progress(85);

    map.create_straggler_trees(
        &[biome.tree1, biome.tree2, biome.tree4, biome.tree3],
        avoid![forest, 1, hill, 1, player, 9, metal, 6, rock, 6, hill2, 1] & stay![land, 3],
        forest,
        straggler_trees,
    );

    map.log("Creating treasures");
    for _ in map.random.counts(3, 8) {
        for template in [food_treasure, wood_treasure] {
            map.place(
                template,
                0,
                center + vec2(map.random.float(0, 7), 0).rotate(map.random.angle()),
                map.random.angle(),
            );
        }
    }

    map.place_nomads(
        player,
        stay![land, 4] & avoid![forest, 1, metal, 4, rock, 4, hill, 4, hill2, 4, food, 2],
    );
}
