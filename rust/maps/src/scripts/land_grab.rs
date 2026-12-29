//! Land Grab: Players start in small islands in the eastern part of the map.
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
    let height_hill = 18.0;
    let height_offset_bump = 2.0;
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
    let island = map.new_class();
    let start_angle = map.random.angle();
    let player_ids = map.players_by_team();
    let (player_position, player_angle) = map.places_with_angles(map.tiles(0.35), center, |i| {
        start_angle - PI * (i + 1.0) / (player_count as f64 + 1.0)
    });

    map.log("Creating player islands and docks");
    for i in 0..player_count {
        map.create_area(
            clump(disk_area(map.base_radius()), 0.8, 0.1, f64::INFINITY).at(player_position[i]),
            (
                layered(terrains![biome.water, biome.shore, biome.main_terrain], &[1.0, 4.0]),
                level(height_land, 4),
                mark(island),
                mark(if map.settings.nomad { land } else { player }),
            ),
            ANYWHERE,
        );

        if map.settings.nomad {
            continue;
        }

        if let Some(dock_location) = map.find_height(player_position[i], center, -3, 2.6, 3) {
            map.place(dock, player_ids[i], dock_location, player_angle[i] + PI);
        }
    }
    map.progress(10);

    // No city patch
    map.place_bases(
        &Placement::new(player_ids, player_position),
        &Base {
            defence: Defence::None,
            animals: Some(Animals::chicken()),
            berries: Some(Berries::new(biome.fruit_bush)),
            mines: Some(Mines::new([biome.metal_large, biome.stone_large])),
            treasures: vec![(wood_treasure, 14.0)],
            trees: Some(Trees::new(biome.tree1, map.scale(12, 30))),
            decoration: Some(Decoration::new(biome.grass_short)),
            ..Base::new(player, base_resource)
        },
    );
    map.progress(15);
    map.log("Create the continent body");
    let continent_position = (center + vec2(0, map.tiles(0.38)).rotate(-start_angle)).round();
    map.create_area(
        clump(disk_area(map.tiles(0.4)), 0.8, 0.08, f64::INFINITY).at(continent_position),
        (
            layered(terrains![biome.water, biome.shore, biome.main_terrain], &[4.0, 2.0]),
            level(height_land, 4),
            mark(land),
        ),
        avoid![island, 8],
    );
    map.progress(20);
    map.log("Creating shore jaggedness");
    map.create_areas(
        clump(map.scale(15, 80), 0.2, 0.1, f64::INFINITY),
        (
            layered(terrains![biome.main_terrain, biome.main_terrain], &[2.0]),
            level(height_land, 4),
            mark(land),
        ),
        border(land, 6, 3) & avoid![island, 8],
        (map.scale(2, 15) * 20.0, 150),
    );

    map.cover_heights(1, 3, Limits::Neither, biome.shore);
    map.cover_heights(-8, 1, Limits::Highest, biome.water);
    map.progress(25);
    map.log("Creating bumps");
    map.create_areas(
        clump(map.scale(20, 50), 0.3, 0.06, f64::INFINITY),
        raise(height_offset_bump, 2),
        avoid![island, 10] & stay![land, 3],
        map.scale(100, 200),
    );
    map.progress(30);
    map.log("Creating hills");
    map.create_areas(
        clump(map.scale(20, 150), 0.2, 0.1, f64::INFINITY),
        (
            layered(terrains![biome.cliff, biome.hill], &[2.0]),
            level(height_hill, 2),
            mark(hill),
        ),
        avoid![island, 10, hill, 15] & stay![land, 7],
        map.scale(1, 4) * player_count as f64,
    );
    map.progress(34);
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

    let forest_size = forest_trees / (map.scale(2, 8) * player_count as f64) * (if biome.id == "generic/savanna" { 2.0 } else { 1.0 });

    let num = (forest_size / kinds.len() as f64).floor();
    for &kind in &kinds {
        map.create_areas(
            clump(forest_trees / num, 0.1, 0.1, f64::INFINITY),
            (layered(kind, &[2.0]), mark(forest)),
            avoid![player, 6, forest, 10, hill, 0] & stay![land, 7],
            num,
        );
    }
    map.progress(38);
    map.log("Creating dirt patches");
    for size in [map.scale(3, 48), map.scale(5, 84), map.scale(8, 128)] {
        map.create_areas(
            clump(size, 0.3, 0.06, 0.5),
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
            avoid![forest, 0, hill, 0, dirt, 5, island, 0] & stay![land, 7],
            map.scale(15, 45),
        );
    }

    map.progress(42);
    map.log("Creating grass patches");
    for size in [map.scale(2, 32), map.scale(3, 48), map.scale(5, 80)] {
        map.create_areas(
            clump(size, 0.3, 0.06, 0.5),
            cover(biome.tier4_terrain),
            avoid![forest, 0, hill, 0, dirt, 5, island, 0] & stay![land, 7],
            map.scale(15, 45),
        );
    }
    map.progress(46);
    map.log("Creating stone mines");
    map.scatter(
        &group([
            item(biome.stone_small, 0, 2, 0, 4).turned(0, 2.0 * PI).apart(1),
            item(biome.stone_large, 1, 1, 0, 4).turned(0, 2.0 * PI).apart(4),
        ])
        .marking(rock),
        avoid![forest, 1, player, 10, rock, 10, hill, 1] & stay![land, 7],
        map.scale(4, 16),
    );
    map.progress(50);
    map.log("Creating small stone quarries");
    map.scatter(
        &group([item(biome.stone_small, 2, 5, 1, 3)]).marking(rock),
        avoid![forest, 1, player, 10, rock, 10, hill, 1] & stay![land, 7],
        map.scale(4, 16),
    );
    map.progress(54);
    map.log("Creating metal mines");
    map.scatter(
        &group([item(biome.metal_large, 1, 1, 0, 4)]).marking(metal),
        avoid![forest, 1, player, 10, metal, 10, rock, 5, hill, 1] & stay![land, 7],
        map.scale(4, 16),
    );
    map.progress(58);
    map.log("Creating small decorative rocks");
    map.scatter(
        &group([item(biome.rock_medium, 1, 3, 0, 1)]),
        avoid![forest, 0, player, 0, hill, 0] & stay![land, 6],
        map.scale(16, 262),
    );
    map.progress(62);
    map.log("Creating large decorative rocks");
    map.scatter(
        &group([item(biome.rock_large, 1, 2, 0, 1), item(biome.rock_medium, 1, 3, 0, 2)]),
        avoid![forest, 0, player, 0, hill, 0] & stay![land, 6],
        map.scale(8, 131),
    );
    map.progress(66);
    map.log("Creating deer");
    map.scatter(
        &group([item(biome.main_huntable_animal, 5, 7, 0, 4)]).marking(food),
        avoid![forest, 0, player, 10, hill, 1, food, 20] & stay![land, 7],
        3 * player_count,
    );
    map.progress(70);
    map.log("Creating sheep");
    map.scatter(
        &group([item(biome.secondary_huntable_animal, 2, 3, 0, 2)]).marking(food),
        avoid![forest, 0, player, 10, hill, 1, food, 20] & stay![land, 7],
        3 * player_count,
    );
    map.progress(74);
    map.log("Creating fruit bush");
    map.scatter(
        &group([item(biome.fruit_bush, 5, 7, 0, 4)]).marking(food),
        avoid![forest, 0, player, 8, hill, 1, food, 20] & stay![land, 7],
        map.random.whole(1, 4) * player_count as f64 + 2.0,
    );
    map.progress(78);
    map.log("Creating fish");
    map.scatter(
        &group([item(biome.fish, 2, 3, 0, 2)]).marking(food),
        avoid![land, 2, player, 2, hill, 0, food, 14],
        60 * player_count,
    );
    map.progress(82);

    map.create_straggler_trees(
        &[biome.tree1, biome.tree2, biome.tree4, biome.tree3],
        avoid![forest, 1, hill, 1, player, 9, metal, 6, rock, 6] & stay![land, 9],
        forest,
        straggler_trees,
    );

    map.progress(86);
    let planetm = if biome.id == "generic/india" { 8.0 } else { 1.0 };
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
        avoid![hill, 2, player, 2, dirt, 1, forest, 0] & stay![land, 6],
        planetm * map.scale(13, 200),
    );
    map.progress(94);
    map.log("Creating bushes");
    map.scatter(
        &group([item(biome.bush_medium, 1, 2, 0, 2), item(biome.bush_small, 2, 4, 0, 2)]).overlapping(),
        avoid![hill, 1, player, 1, dirt, 1] & stay![land, 6],
        planetm * map.scale(13, 200),
    );
    map.progress(98);
    map.set_sky(map.random.pick(&["cirrus", "cumulus", "sunny"]));
    map.set_sun_rotation(map.random.angle());
    map.set_sun_elevation(map.random.float(1.0 / 5.0, 1.0 / 3.0) * PI);
    map.set_water_waviness(2);
    map.place_nomads(player, stay![island, 4] & avoid![forest, 1, metal, 4, rock, 4, hill, 4, food, 2]);
}
