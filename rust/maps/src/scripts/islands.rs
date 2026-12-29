//! Islands: Players start in small islands while there are many others around.
use super::common::*;

pub fn generate(map: &RandomMap) {
    let biome = map.biome();
    let wood_treasure = "gaia/treasure/wood";
    let dock = "skirmish/structures/default_dock";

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
    let height_offset_bump = 2.0;
    let height_hill = 18.0;
    map.start_tile_centered(height_sea_ground, biome.water);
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
    let player_island_radius = map.scale(20, 29);
    let players = map.place_in_any_circle(map.tiles(0.35));

    if !map.settings.nomad {
        map.log("Creating player islands and docks");
        for i in 0..player_count {
            map.create_area(
                clump(disk_area(player_island_radius), 0.8, 0.1, f64::INFINITY).at(players.positions[i]),
                (
                    layered(terrains![biome.main_terrain, biome.main_terrain, biome.main_terrain], &[1.0, 6.0]),
                    level(height_land, 6),
                    mark(land),
                    mark(player),
                ),
                ANYWHERE,
            );

            if let Some(dock_location) = map.find_height(players.positions[i], center, -3, height_land - 0.5, height_land) {
                map.place(dock, players.ids[i], dock_location, players.angles[i] + PI);
            }
        }
    }

    map.log("Creating big islands");
    map.create_areas(
        chain(map.scale(4, 8).floor(), map.scale(8, 14).floor(), map.scale(25, 60).floor(), 0.07),
        (cover(biome.main_terrain), level(height_land, 6), mark(land)),
        avoid![land, map.scale(8, 12)],
        map.scale(4, 14),
    );

    map.log("Creating small islands");
    map.create_areas(
        chain(map.scale(4, 7).floor(), map.scale(7, 10).floor(), map.scale(16, 40).floor(), 0.07),
        (cover(biome.main_terrain), level(height_land, 6), mark(land)),
        avoid![land, map.scale(8, 12)],
        map.scale(6, 54),
    );

    map.cover_heights(1, 3, Limits::Neither, biome.shore);
    map.cover_heights(-8, 1, Limits::Highest, biome.water);

    // PlayerTileClass marked above
    map.place_bases(
        &players,
        &Base {
            class: None,
            defence: Defence::Towers,
            city: Some(City {
                radius: Some(player_island_radius / 3.0),
                ..City::new(biome.road_wild, biome.road)
            }),
            animals: Some(Animals::chicken()),
            berries: Some(Berries::new(biome.fruit_bush)),
            mines: Some(Mines::new([biome.metal_large, biome.stone_large])),
            treasures: vec![(wood_treasure, 14.0)],
            trees: Some(Trees::new(biome.tree1, 5)),
            decoration: Some(Decoration::new(biome.grass_short)),
            ..Base::new(base_resource, base_resource)
        },
    );

    map.log("Creating bumps");
    map.create_areas(
        clump(map.scale(20, 50), 0.3, 0.06, f64::INFINITY),
        raise(height_offset_bump, 2),
        avoid![player, 0] & stay![land, 3],
        map.scale(20, 100),
    );

    map.log("Creating hills");
    map.create_areas(
        chain(1, map.scale(4, 6).floor(), map.scale(16, 40).floor(), 0.5),
        (
            layered(terrains![biome.cliff, biome.hill], &[2.0]),
            level(height_hill, 2),
            mark(hill),
        ),
        avoid![player, 2, hill, 15] & stay![land, 0],
        map.scale(4, 13),
    );

    map.log("Creating forests");
    let (forest_trees, straggler_trees) = biome.tree_counts(map, 1);
    let kinds = [
        terrains![
            mix![biome.forest_floor2, biome.main_terrain, forest1],
            mix![biome.forest_floor2, forest1]
        ],
        terrains![
            mix![biome.forest_floor1, biome.main_terrain, forest2],
            mix![biome.forest_floor1, forest2]
        ],
    ];

    if biome.id != "generic/savanna" {
        let size = forest_trees / (map.scale(3, 6) * player_count as f64);
        let num = (size / kinds.len() as f64).floor();
        for &kind in &kinds {
            map.create_areas(
                chain(1, map.scale(3, 5).floor(), forest_trees / (num * map.scale(2, 5).floor()), 0.5),
                (layered(kind, &[2.0]), mark(forest)),
                avoid![player, 0, forest, 10, hill, 0] & stay![land, 6],
                num,
            );
        }
    }

    map.progress(50);
    map.log("Creating dirt patches");
    let number_of_patches = map.scale(15, 45) * (if biome.id == "generic/savanna" { 3.0 } else { 1.0 });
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
            avoid![forest, 0, hill, 0, dirt, 5, player, 0] & stay![land, 6],
            number_of_patches,
        );
    }

    map.log("Creating grass patches");
    for size in [map.scale(2, 4), map.scale(3, 7), map.scale(5, 15)] {
        map.create_areas(
            chain(1, map.scale(3, 5).floor(), size, 0.5),
            cover(biome.tier4_terrain),
            avoid![forest, 0, hill, 0, dirt, 5, player, 0] & stay![land, 6],
            number_of_patches,
        );
    }

    map.progress(55);
    map.log("Creating stone mines");
    map.scatter(
        &group([
            item(biome.stone_small, 0, 2, 0, 4).turned(0, 2.0 * PI).apart(1),
            item(biome.stone_large, 1, 1, 0, 4).turned(0, 2.0 * PI).apart(4),
        ])
        .marking(rock),
        avoid![forest, 1, player, 0, rock, 10, hill, 1] & stay![land, 5],
        map.scale(4, 16),
    );
    map.log("Creating small stone quarries");
    map.scatter(
        &group([item(biome.stone_small, 2, 5, 1, 3)]).marking(rock),
        avoid![forest, 1, player, 0, rock, 10, hill, 1] & stay![land, 5],
        map.scale(4, 16),
    );
    map.log("Creating metal mines");
    map.scatter(
        &group([item(biome.metal_large, 1, 1, 0, 4)]).marking(metal),
        avoid![forest, 1, player, 0, metal, 10, rock, 5, hill, 1] & stay![land, 5],
        map.scale(4, 16),
    );

    map.progress(65);
    map.log("Creating small decorative rocks");
    map.scatter(
        &group([item(biome.rock_medium, 1, 3, 0, 1)]),
        avoid![forest, 0, player, 0, hill, 0] & stay![land, 5],
        map.scale(16, 262),
    );
    map.log("Creating large decorative rocks");
    map.scatter(
        &group([item(biome.rock_large, 1, 2, 0, 1), item(biome.rock_medium, 1, 3, 0, 2)]),
        avoid![forest, 0, player, 0, hill, 0] & stay![land, 5],
        map.scale(8, 131),
    );
    map.progress(70);
    map.log("Creating deer");
    map.scatter(
        &group([item(biome.main_huntable_animal, 5, 7, 0, 4)]).marking(food),
        avoid![forest, 0, player, 0, hill, 1, food, 20] & stay![land, 5],
        3 * player_count,
    );
    map.progress(75);
    map.log("Creating sheep");
    map.scatter(
        &group([item(biome.secondary_huntable_animal, 2, 3, 0, 2)]).marking(food),
        avoid![forest, 0, player, 0, hill, 1, food, 20] & stay![land, 5],
        3 * player_count,
    );
    map.log("Creating fruit bush");
    map.scatter(
        &group([item(biome.fruit_bush, 5, 7, 0, 4)]).marking(food),
        avoid![forest, 0, player, 8, hill, 1, food, 20] & stay![land, 5],
        map.random.whole(1, 4) * player_count as f64 + 2.0,
    );

    map.log("Creating fish");
    map.scatter(
        &group([item(biome.fish, 2, 3, 0, 2)]).marking(food),
        avoid![land, 4, forest, 2, player, 2, hill, 2, food, 14],
        40 * player_count,
    );
    map.progress(85);

    map.create_straggler_trees(
        &[biome.tree1, biome.tree2, biome.tree4, biome.tree3],
        avoid![forest, 1, hill, 1, player, 0, metal, 6, rock, 6] & stay![land, 6],
        forest,
        straggler_trees,
    );

    let mut planetm = 1.0;
    if biome.id == "generic/india" {
        planetm = 8.0;
    }

    map.log("Creating small grass tufts");
    map.scatter(
        &group([item(biome.grass_short, 1, 2, 0, 1).turned(-PI / 8.0, PI / 8.0)]).overlapping(),
        avoid![hill, 2, player, 2, dirt, 0] & stay![land, 6],
        planetm * map.scale(13, 200),
    );
    map.progress(90);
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

    map.progress(95);
    map.log("Creating bushes");
    map.scatter(
        &group([item(biome.bush_medium, 1, 2, 0, 2), item(biome.bush_small, 2, 4, 0, 2)]).overlapping(),
        avoid![hill, 1, player, 1, dirt, 1] & stay![land, 6],
        planetm * map.scale(13, 200),
    );
    map.place_nomads(player, stay![land, 4] & avoid![hill, 2, forest, 1, metal, 4, rock, 4, food, 2]);
    map.set_sky(map.random.pick(&["cirrus", "cumulus", "sunny"]));
    map.set_sun_rotation(map.random.angle());
    map.set_sun_elevation(map.random.float(1.0 / 5.0, 1.0 / 3.0) * PI);
    map.set_water_waviness(2);
}
