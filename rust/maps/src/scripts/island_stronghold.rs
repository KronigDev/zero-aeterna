//! Island Stronghold: Teams start off with nearly adjacent civic centers on a small island, offering a fortified base from which to
//! expand.
use super::common::*;

pub fn generate(map: &RandomMap) {
    let biome = map.biome();
    let whale = "gaia/fauna_whale_humpback";
    let shipwreck = "gaia/treasure/shipwreck";
    let ship_debris = "gaia/treasure/shipwreck_debris";
    let obelisk = "structures/obelisk";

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

    let height_sea_ground = -10.0;
    let height_land = 3.0;
    let height_hill = 18.0;
    map.start(height_sea_ground, biome.water);
    let player_count = map.player_count();
    let center = map.center();
    let player = map.new_class();
    let hill = map.new_class();
    let forest = map.new_class();
    let dirt = map.new_class();
    let rock = map.new_class();
    let metal = map.new_class();
    let food = map.new_class();
    let base_resource = map.new_class();
    let land = map.new_class();
    let start_angle = map.random.angle();
    let teams = map.teams();
    let num_teams = teams.len();
    let team_position = points_on_circle(num_teams, start_angle, map.tiles(0.3), center).0;
    let team_radius = map.tiles(0.05);
    map.log("Creating player islands and bases");

    for (i, team) in teams.iter().enumerate() {
        if map.settings.nomad {
            continue;
        }

        let (player_position, player_angle) = points_on_circle(
            team.len(),
            start_angle + 2.0 * PI / team.len() as f64,
            team_radius,
            team_position[i],
        );
        let player_position: Vec<Vec2> = player_position.into_iter().map(Vec2::round).collect();

        for p in 0..team.len() {
            map.mark_civic_centre(player_position[p], player);

            map.create_area(
                chain(2, map.scale(5, 11).floor(), map.scale(60, 250).floor(), f64::INFINITY)
                    .within(f64::INFINITY)
                    .starting_with(&[map.base_radius() * 3.0 / 4.0])
                    .at(player_position[p]),
                (cover(biome.main_terrain), level(height_land, 2), mark(land)),
                ANYWHERE,
            );

            map.place_starting_entities(player_position[p], team[p], Defence::None);
        }

        let mine_angle = map.random.float(-1, 1) * PI / team.len() as f64;
        let mines = [(biome.metal_large, mine_angle), (biome.stone_large, mine_angle + PI / 4.0)];

        // Mines
        for p in 0..team.len() {
            for (template, angle) in mines {
                let position = player_position[p] + vec2(14, 0).rotate(-player_angle[p] - angle);
                map.place_group(
                    &group([item(template, 1, 1, 0, 4)]).marking(base_resource),
                    position,
                    avoid![base_resource, 4, player, 4] & stay![land, 5],
                );
            }
        }

        // Trees
        for p in 0..team.len() {
            for _ in 0..10 {
                let angle = player_angle[p] + map.random.float(-1, 1) * 2.0 * PI / team.len() as f64;
                let tree_position = around(player_position[p], 16, angle).round();
                if map
                    .place_group(
                        &group([item(biome.tree2, 50, 50, 0, 7)]).marking(base_resource),
                        tree_position,
                        avoid![base_resource, 4, player, 4] & stay![land, 4],
                    )
                    .is_some()
                {
                    break;
                }
            }
        }

        for &position in &player_position {
            map.place_base_berries(position, &Berries::new(biome.fruit_bush), base_resource);
        }
        for &position in &player_position {
            map.place_base_animals(position, &Animals::chicken(), base_resource);
        }

        // Huntable animals
        for _ in 0..team.len() {
            map.place_group(
                &group([item(
                    biome.main_huntable_animal,
                    2.0 * player_count as f64 / num_teams as f64,
                    2.0 * player_count as f64 / num_teams as f64,
                    0,
                    map.tiles(0.2).floor(),
                )])
                .marking(base_resource),
                team_position[i],
                avoid![base_resource, 2, player, 10] & stay![land, 5],
            );

            map.place_group(
                &group([item(
                    biome.secondary_huntable_animal,
                    4.0 * player_count as f64 / num_teams as f64,
                    4.0 * player_count as f64 / num_teams as f64,
                    0,
                    map.tiles(0.2).floor(),
                )])
                .marking(base_resource),
                team_position[i],
                avoid![base_resource, 2, player, 10] & stay![land, 5],
            );
        }
    }

    map.progress(40);
    map.log("Creating big islands");
    map.create_areas(
        chain(
            (map.scale(4, 8) * (if map.settings.nomad { 2.0 } else { 1.0 })).floor(),
            (map.scale(8, 16) * (if map.settings.nomad { 2.0 } else { 1.0 })).floor(),
            map.scale(25, 60).floor(),
            0.07,
        )
        .within(map.scale(30, 70)),
        (cover(biome.main_terrain), level(height_land, 6), mark(land)),
        avoid![land, 3, player, 3],
        (map.scale(4, 14) * (if map.settings.nomad { 2.0 } else { 1.0 }), 1),
    );

    map.log("Creating small islands");
    map.create_areas(
        chain(map.scale(4, 7).floor(), map.scale(7, 10).floor(), map.scale(16, 40).floor(), 0.07).within(map.scale(22, 40)),
        (
            layered(terrains![biome.main_terrain, biome.main_terrain], &[2.0]),
            level(height_land, 6),
            mark(land),
        ),
        avoid![land, 3, player, 3],
        (map.scale(6, 55), 1),
    );

    map.progress(70);
    map.log("Smoothing heightmap");
    map.create_area(Everywhere, smooth(1, 0.8, 5), ANYWHERE);

    // repaint clLand to compensate for smoothing
    map.unmark_heights(-10, 10, Limits::Both, land);
    map.mark_heights(0, 5, Limits::Both, land);
    map.progress(85);
    map.create_bumps(avoid![player, 20]);

    map.create_mines(
        [vec![item(biome.metal_large, 1, 1, 0, 4)]],
        avoid![forest, 1, player, 40, rock, 20] & stay![land, 4],
        metal,
    );

    map.create_mines(
        [vec![
            item(biome.stone_small, 0, 2, 0, 4).turned(0, 2.0 * PI).apart(1),
            item(biome.stone_large, 1, 1, 0, 4).turned(0, 2.0 * PI).apart(4),
        ]],
        avoid![forest, 1, player, 40, metal, 20] & stay![land, 4],
        rock,
    );

    let (forest_trees, straggler_trees) = biome.tree_counts(map, 1);
    map.create_forests(
        Forest::new(biome.main_terrain, biome.forest_floor1, biome.forest_floor2, forest1, forest2),
        avoid![player, 10, forest, 20, base_resource, 5, rock, 6, metal, 6] & stay![land, 3],
        forest,
        forest_trees,
    );

    map.log("Creating hills");
    map.create_areas(
        chain(1, map.scale(4, 6).floor(), map.scale(16, 40).floor(), 0.5),
        (
            layered(terrains![biome.cliff, biome.hill], &[2.0]),
            level(height_hill, 2),
            mark(hill),
        ),
        avoid![base_resource, 20, hill, 15, rock, 6, metal, 6] & stay![land, 0],
        map.scale(4, 13),
    );

    map.log("Smoothing heightmap");
    map.create_area(Everywhere, smooth(1, 0.8, 3), ANYWHERE);

    map.create_straggler_trees(
        &[biome.tree1, biome.tree2, biome.tree4, biome.tree3],
        avoid![forest, 10, player, 20, metal, 6, rock, 6, hill, 1] & stay![land, 4],
        forest,
        straggler_trees,
    );

    map.create_food(
        [
            (vec![item(biome.main_huntable_animal, 5, 7, 0, 4)], 3 * player_count),
            (vec![item(biome.secondary_huntable_animal, 2, 3, 0, 2)], 3 * player_count),
        ],
        avoid![forest, 0, player, 20, hill, 1, rock, 6, metal, 6] & stay![land, 2],
        food,
    );

    map.create_food(
        [(vec![item(biome.fruit_bush, 5, 7, 0, 4)], 3 * player_count)],
        avoid![forest, 0, player, 15, hill, 1, food, 4, rock, 6, metal, 6] & stay![land, 2],
        food,
    );

    if biome.id == "generic/sahara" {
        map.log("Creating obelisks");
        map.scatter(
            &group([item(obelisk, 1, 1, 0, 1)]),
            avoid![base_resource, 0, hill, 0, rock, 0, metal, 0, food, 0] & stay![land, 1],
            map.scale(3, 8),
        );
    }

    map.log("Creating dirt patches");
    let numb = if biome.id == "generic/savanna" { 3.0 } else { 1.0 };
    for size in [map.scale(3, 6), map.scale(5, 10), map.scale(8, 21)] {
        map.create_areas(
            chain(1, map.scale(3, 5).floor(), size, 0.5),
            (
                layered(
                    terrains![
                        mix![biome.main_terrain, biome.tier1_terrain],
                        mix![biome.tier1_terrain, biome.tier2_terrain],
                        mix![biome.tier2_terrain, biome.tier3_terrain]
                    ],
                    &[1.0, 1.0],
                ),
                mark(dirt),
            ),
            avoid![forest, 0, hill, 0, dirt, 5, player, 0] & stay![land, 4],
            numb * map.scale(15, 45),
        );
    }

    map.log("Creating grass patches");
    for size in [map.scale(2, 4), map.scale(3, 7), map.scale(5, 15)] {
        map.create_areas(
            chain(1, map.scale(3, 5).floor(), size, 0.5),
            cover(biome.tier4_terrain),
            avoid![forest, 0, hill, 0, dirt, 5, player, 0] & stay![land, 4],
            numb * map.scale(15, 45),
        );
    }

    map.log("Creating small decorative rocks");
    map.scatter(
        &group([item(biome.rock_medium, 1, 3, 0, 1)]),
        avoid![forest, 0, hill, 0] & stay![land, 2],
        map.scale(16, 262),
    );
    map.log("Creating large decorative rocks");
    map.scatter(
        &group([item(biome.rock_large, 1, 2, 0, 1), item(biome.rock_medium, 1, 3, 0, 2)]),
        avoid![forest, 0, hill, 0] & stay![land, 2],
        map.scale(8, 131),
    );
    map.log("Creating fish");
    map.scatter(
        &group([item(biome.fish, 2, 3, 0, 2)]).marking(food),
        avoid![land, 4, food, 20],
        25 * player_count,
    );
    map.log("Creating Whales");
    map.scatter(
        &group([item(whale, 1, 1, 0, 3)]).marking(food),
        avoid![land, 4] & avoid![food, 8],
        map.scale(5, 20),
    );
    map.log("Creating shipwrecks");
    map.scatter(
        &group([item(shipwreck, 1, 1, 0, 1)]).marking(food),
        avoid![land, 4] & avoid![food, 8],
        map.scale(12, 16),
    );
    map.log("Creating shipwreck debris");
    map.scatter(
        &group([item(ship_debris, 1, 1, 0, 1)]).marking(food),
        avoid![land, 4] & avoid![food, 8],
        map.scale(10, 20),
    );
    map.log("Creating small grass tufts");
    let planetm = if biome.id == "generic/india" { 8.0 } else { 1.0 };
    map.scatter(
        &group([item(biome.grass_short, 1, 2, 0, 1).turned(-PI / 8.0, PI / 8.0)]).overlapping(),
        avoid![hill, 2, player, 2, dirt, 0] & stay![land, 3],
        planetm * map.scale(13, 200),
    );
    map.progress(95);
    map.log("Creating large grass tufts");
    map.scatter(
        &group([
            item(biome.grass, 2, 4, 0, 1.8).turned(-PI / 8.0, PI / 8.0),
            item(biome.grass_short, 3, 6, 1.2, 2.5).turned(-PI / 8.0, PI / 8.0),
        ])
        .overlapping(),
        avoid![hill, 2, player, 2, dirt, 1, forest, 0] & stay![land, 5],
        planetm * map.scale(13, 200),
    );

    map.cover_heights(1, 2, Limits::Neither, biome.shore);
    map.cover_heights(height_sea_ground, 1, Limits::Both, biome.water);
    map.place_nomads(player, stay![land, 4] & avoid![hill, 2, forest, 1, metal, 4, rock, 4, food, 2]);
    map.set_sky(map.random.pick(&["cloudless", "cumulus", "overcast"]));
    map.set_sun_rotation(map.random.angle());
    map.set_sun_elevation(map.random.float(1.0 / 5.0, 1.0 / 3.0) * PI);
    map.set_water_waviness(2);
    map.progress(100);
}
