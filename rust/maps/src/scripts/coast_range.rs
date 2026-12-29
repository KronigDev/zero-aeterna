//! Coast Range: All players starts on a continent surrounded by water.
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

    let height_sea_ground = -5.0;
    let height_land = 3.0;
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
    let mountain = map.new_class();
    let not_mountain = map.new_class();
    // Everything else than a circle needs exactly two teams.
    let pattern = if map.teams().len() == 2 {
        map.settings.player_placement
    } else {
        "circle"
    };
    let start_angle = match pattern {
        "circle" => 2.600,
        _ => 1.600,
    };

    let continent_position = (center + vec2(0, map.tiles(0.10)).rotate(start_angle)).round();
    map.log("Creating continent");
    map.create_area(
        clump(disk_area(map.tiles(0.50)), 0.98, 0.15, f64::INFINITY).at(continent_position),
        (
            layered(terrains![biome.water, biome.shore, biome.main_terrain], &[4.0, 2.0]),
            level(height_land, 4),
            mark(land),
        ),
        ANYWHERE,
    );

    map.cover_heights(3, 4, Limits::Both, biome.main_terrain);
    map.cover_heights(1, 3, Limits::Neither, biome.shore);
    map.cover_heights(-8, 1, Limits::Highest, biome.water);
    let player_angle = if pattern == "circle" {
        2.435721 + 3.461476 / libm::pow(2.0, map.player_count() as f64 / 1.376771)
    } else {
        start_angle
    };
    // equation: curve fit angle vs player number. 2.500 works for 4v4, 2.600 works for 3v3, 2.900 works for 2v2, 3.700 works for 1v1
    let team_dist = match pattern {
        "circle" => 0.30,
        "river" => 0.35,
        _ => 0.30,
    };

    let player_dist = match pattern {
        "circle" => 0.13,
        "river" => 0.8,
        _ => 0.11,
    };
    let players = map.place_as(pattern, map.tiles(team_dist), map.tiles(player_dist), player_angle);

    map.place_bases(
        &players,
        &Base {
            city: Some(City::new(biome.road_wild, biome.road)),
            animals: Some(Animals::chicken()),
            berries: Some(Berries::new(biome.fruit_bush)),
            mines: Some(Mines::new([biome.metal_large, biome.stone_large])),
            trees: Some(Trees::new(biome.tree1, 2)),
            decoration: Some(Decoration::new(biome.grass_short)),
            ..Base::new(player, base_resource)
        },
    );

    map.progress(30);

    for _ in map.random.counts(20, 34) {
        let elev_rand = map.random.whole(4, 12);
        map.create_area(
            chain(7, 15, map.scale(15, 20).floor(), f64::INFINITY)
                .starting_with(&[map.tiles(0.01).floor()])
                .at(vec2(map.tiles(map.random.float(0, 1)), map.tiles(map.random.float(0, 1)))),
            (
                layered(terrains![biome.hill, biome.main_terrain], &[(elev_rand / 3.0).floor(), 40.0]),
                level(elev_rand, (elev_rand / 3.0).floor()),
                mark(hill),
            ),
            avoid![player, 16] & stay![land, 28],
        );
    }

    let non_mountain_position = (center + vec2(0, map.tiles(0.10)).rotate(start_angle).rotate(PI)).round();
    map.create_area(
        clump(disk_area(map.tiles(0.48)), 0.98, 0.15, f64::INFINITY).at(non_mountain_position),
        mark(not_mountain),
        ANYWHERE,
    );

    map.log("Creating Plateau");
    for _ in map.random.counts(120, 240) {
        let elev_rand = map.random.whole(18, 22);
        map.create_area(
            chain(24, 28, map.scale(5, 30).floor(), f64::INFINITY)
                .starting_with(&[map.tiles(0.01).floor()])
                .at(vec2(map.tiles(map.random.float(0, 1)), map.tiles(map.random.float(0, 1)))),
            (
                layered(
                    terrains![biome.hill, biome.main_terrain, biome.cliff],
                    &[(elev_rand / 3.0).floor(), 40.0],
                ),
                level(elev_rand, map.random.whole(18, 30)),
                mark(mountain),
            ),
            avoid![not_mountain, 2, mountain, 3],
        );
    }
    for _ in map.random.counts(100, 180) {
        let elev_rand = map.random.whole(24, 38);
        map.create_area(
            chain(6, 18, map.scale(8, 15).floor(), f64::INFINITY)
                .starting_with(&[map.tiles(0.01).floor()])
                .at(vec2(map.tiles(map.random.float(0, 1)), map.tiles(map.random.float(0, 1)))),
            (
                layered(
                    terrains![biome.cliff, biome.hill, biome.main_terrain],
                    &[(elev_rand / 3.0).floor(), 40.0],
                ),
                level(elev_rand, map.random.whole(30, 40)),
                mark(mountain),
            ),
            avoid![base_resource, 2] & stay![mountain, 2],
        );
    }

    map.create_bumps(avoid![player, 10] & stay![land, 5]);
    let (forest_trees, straggler_trees) = biome.tree_counts(map, 1);
    map.create_default_forests(
        Forest::new(biome.main_terrain, biome.forest_floor1, biome.forest_floor2, forest1, forest2),
        avoid![player, 20, forest, 17, mountain, 8, base_resource, 2] & stay![land, 4],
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
        avoid![forest, 0, dirt, 5, player, 12] & stay![land, 5],
        map.scale(15, 45),
        dirt,
    );

    map.log("Creating grass patches");
    map.create_patches(
        [map.scale(2, 4), map.scale(3, 7), map.scale(5, 15)],
        biome.tier4_terrain,
        avoid![forest, 0, dirt, 5, player, 12] & stay![land, 5],
        map.scale(15, 45),
        dirt,
    );
    map.progress(55);
    map.log("Creating plentiful mountain metal mines");
    map.create_metal_mines(
        biome.metal_small,
        biome.metal_large,
        metal,
        stay![mountain, 4] & avoid![forest, 1, player, 4, metal, 6, rock, 6],
        1,
    );

    map.log("Creating plentiful mountain stone mines");
    map.create_stone_mines(
        biome.stone_small,
        biome.stone_large,
        rock,
        stay![mountain, 4] & avoid![forest, 1, player, 4, metal, 6, rock, 6],
        1,
    );

    map.log("Creating sparse hills stone mines");
    map.create_stone_mines(
        biome.stone_small,
        biome.stone_small,
        rock,
        stay![land, 8] & avoid![forest, 1, player, 16, mountain, 8, rock, 10],
        1,
    );

    map.log("Creating sparse hills metal mines");
    map.create_stone_mines(
        biome.metal_small,
        biome.metal_small,
        metal,
        stay![land, 8] & avoid![forest, 1, player, 16, mountain, 8, metal, 10, rock, 10],
        1,
    );

    map.progress(60);

    // create decoration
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
        avoid![forest, 0, player, 0] & stay![land, 5],
    );

    map.progress(70);

    map.create_food(
        [
            (vec![item(biome.main_huntable_animal, 5, 7, 0, 4)], 4 * player_count),
            (vec![item(biome.secondary_huntable_animal, 2, 3, 0, 2)], 4 * player_count),
        ],
        avoid![forest, 0, player, 20, food, 20, mountain, 4] & stay![land, 5],
        food,
    );

    map.create_food(
        [(vec![item(biome.fruit_bush, 5, 7, 0, 4)], 5 * player_count)],
        avoid![forest, 0, player, 20, food, 10, mountain, 2] & stay![land, 5],
        food,
    );

    map.create_food(
        [(vec![item(biome.fish, 2, 3, 0, 2)], 70 * player_count)],
        avoid![land, 2, food, 7],
        food,
    );
    map.progress(85);

    map.create_straggler_trees(
        &[biome.tree1, biome.tree2, biome.tree4, biome.tree3],
        avoid![forest, 7, player, 9, metal, 6, rock, 6] & stay![land, 7],
        forest,
        straggler_trees,
    );

    map.place_nomads(player, stay![land, 4] & avoid![forest, 1, metal, 4, rock, 4, food, 2, mountain, 8]);
    map.set_water_waviness(1);
    map.set_water_type("ocean");
}
