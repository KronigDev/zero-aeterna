//! Flood: A great flood moves across the valley.
use super::common::*;

pub fn generate(map: &RandomMap) {
    let biome = map.biome();
    let mut hill = biome.hill;
    let mut dirt = biome.dirt;
    if biome.id == "generic/temperate" {
        dirt = ["medit_shrubs_a", "grass_field"].into();
        hill = ["grass_field", "peat_temp"].into();
    }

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

    let height_sea_ground = -2.0;
    let height_land = 6.0;
    let height_starting_islands = 2.0;
    let shore_radius = 6.0;
    map.start(height_sea_ground, biome.water);
    let player = map.new_class();
    let hill_class = map.new_class();
    let mountain = map.new_class();
    let forest = map.new_class();
    let dirt_class = map.new_class();
    let rock = map.new_class();
    let metal = map.new_class();
    let food = map.new_class();
    let base_resource = map.new_class();
    let player_count = map.player_count();
    let center = map.center();
    map.log("Creating player islands...");
    let players = map.place_in_any_circle(map.tiles(0.38));

    for &position in &players.positions {
        map.create_area(
            clump(disk_area(1.4 * map.base_radius()), 0.8, 0.1, f64::INFINITY).at(position),
            (
                layered(terrains![biome.shore, biome.main_terrain], &[shore_radius]),
                level(height_starting_islands, shore_radius),
                mark(hill_class),
            ),
            ANYWHERE,
        );
    }

    map.place_bases(
        &players,
        &Base {
            defence: Defence::None,
            city: Some(City::new(biome.road_wild, biome.road)),
            animals: Some(Animals::chicken()),
            berries: Some(Berries::new(biome.fruit_bush)),
            mines: Some(Mines::new([biome.metal_large, biome.stone_large])),
            trees: Some(Trees {
                distance: (11.0, 16.0),
                spread: (0.0, 7.0),
                ..Trees::new(biome.tree2, 50)
            }),
            decoration: Some(Decoration::new(biome.grass_short)),
            ..Base::new(player, base_resource)
        },
    );
    map.progress(40);
    map.log("Creating central island");
    map.create_area(
        chain(6, map.scale(10, 15).floor(), map.scale(200, 300).floor(), f64::INFINITY)
            .starting_with(&[map.tiles(0.01).floor()])
            .at(center),
        (
            layered(terrains![biome.shore, biome.main_terrain], &[shore_radius, 100.0]),
            level(height_land, shore_radius),
            mark(hill_class),
        ),
        avoid![player, 40],
    );

    for _ in map.random.counts(20, 34) {
        let elev_rand = map.random.whole(6, 20);
        map.create_area(
            chain(7, 15, map.scale(15, 20).floor(), f64::INFINITY)
                .starting_with(&[map.tiles(0.01).floor()])
                .at(vec2(map.tiles(map.random.float(0, 1)), map.tiles(map.random.float(0, 1)))),
            (
                layered(terrains![dirt, hill], &[(elev_rand / 3.0).floor(), 40.0]),
                level(elev_rand, (elev_rand / 3.0).floor()),
                mark(hill_class),
            ),
            avoid![base_resource, 2, player, 40] & stay![hill_class, 6],
        );
    }

    for _ in map.random.counts(8, 17) {
        let elev_rand = map.random.whole(15, 29);
        map.create_area(
            chain(5, 8, map.scale(15, 20).floor(), f64::INFINITY)
                .starting_with(&[map.tiles(0.01).floor()])
                .at(vec2(map.random.below(0, map.size()), map.random.below(0, map.size()))),
            (
                layered(terrains![biome.cliff, biome.forest_floor2], &[(elev_rand / 3.0).floor(), 40.0]),
                raise(elev_rand, (elev_rand / 3.0).floor()),
                mark(mountain),
            ),
            avoid![base_resource, 2, player, 40] & stay![hill_class, 6],
        );
    }

    map.log("Creating center bounty");
    map.place_group(
        &group([item(biome.metal_large, 3, 6, 25, map.tiles(0.25).floor())]).marking(base_resource),
        center,
        avoid![base_resource, 20, player, 40, mountain, 4] & stay![hill_class, 10],
    );

    map.place_group(
        &group([item(biome.stone_large, 3, 6, 25, map.tiles(0.25).floor())]).marking(base_resource),
        center,
        avoid![base_resource, 20, player, 40, mountain, 4] & stay![hill_class, 10],
    );

    map.log("Creating fish");
    map.scatter(
        &group([item(biome.fish, 2, 3, 0, 2)]).marking(food),
        avoid![hill_class, 10, food, 20],
        10 * player_count,
    );

    let (forest_trees_main_island, straggler_trees_main_island) = biome.tree_counts(map, 0.7);
    map.create_forests(
        Forest::new(biome.main_terrain, biome.forest_floor1, biome.forest_floor2, forest1, forest2),
        avoid![player, 25, forest, 10, base_resource, 3, metal, 6, rock, 6, mountain, 2] & stay![hill_class, 6],
        forest,
        forest_trees_main_island,
    );

    let kinds = [biome.tree1, biome.tree2, biome.tree4, biome.tree3];
    map.create_straggler_trees(
        &kinds,
        avoid![base_resource, 2, metal, 6, rock, 6, mountain, 2, player, 25] & stay![hill_class, 6],
        forest,
        straggler_trees_main_island,
    );
    map.progress(65);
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
                mark(dirt_class),
            ),
            avoid![forest, 0, mountain, 0, dirt_class, 5, player, 10],
            numb * map.scale(15, 45),
        );
    }

    map.log("Painting shorelines");
    map.cover_heights(1, height_starting_islands, Limits::Neither, biome.main_terrain);
    map.cover_heights(height_sea_ground, 1, Limits::Both, biome.tier1_terrain);
    map.log("Creating grass patches");
    for size in [map.scale(2, 4), map.scale(3, 7), map.scale(5, 15)] {
        map.create_areas(
            chain(1, map.scale(3, 5).floor(), size, 0.5),
            cover(biome.tier4_terrain),
            avoid![forest, 0, mountain, 0, dirt_class, 5, player, 10],
            numb * map.scale(15, 45),
        );
    }

    map.create_food(
        [
            (vec![item(biome.main_huntable_animal, 5, 7, 0, 4)], 3 * player_count),
            (vec![item(biome.secondary_huntable_animal, 2, 3, 0, 2)], 3 * player_count),
        ],
        avoid![forest, 0, player, 20, mountain, 1, food, 4, rock, 6, metal, 6] & stay![hill_class, 6],
        food,
    );

    map.progress(75);

    map.create_food(
        [(vec![item(biome.fruit_bush, 5, 7, 0, 4)], 3 * player_count)],
        avoid![forest, 0, player, 15, mountain, 1, food, 4, rock, 6, metal, 6] & stay![hill_class, 6],
        food,
    );

    map.progress(85);
    let planetm = if biome.id == "generic/india" { 8.0 } else { 1.0 };
    map.create_decoration(
        [
            (vec![item(biome.rock_medium, 1, 3, 0, 1)], map.scale_area(16)),
            (
                vec![item(biome.rock_large, 1, 2, 0, 1), item(biome.rock_medium, 1, 3, 0, 2)],
                map.scale_area(8),
            ),
            (vec![item(biome.grass_short, 2, 15, 0, 1)], planetm * map.scale_area(13)),
            (
                vec![item(biome.grass, 2, 10, 0, 1.8), item(biome.grass_short, 3, 10, 1.2, 2.5)],
                planetm * map.scale_area(13),
            ),
            (
                vec![item(biome.bush_medium, 1, 5, 0, 2), item(biome.bush_small, 2, 4, 0, 2)],
                planetm * map.scale_area(13),
            ),
        ],
        avoid![forest, 2, player, 20, mountain, 5, food, 1, base_resource, 2],
    );

    let (forest_trees_surrounding, _) = biome.tree_counts(map, 0.1);
    map.create_forests(
        Forest::new(biome.main_terrain, biome.forest_floor1, biome.forest_floor2, forest1, forest2),
        avoid![player, 30, hill_class, 10, food, 5],
        forest,
        forest_trees_surrounding,
    );

    map.log("Creating small grass tufts");
    map.scatter(
        &group([item(biome.grass_short, 1, 2, 0, 1)]).overlapping(),
        avoid![mountain, 2, player, 2, dirt_class, 0] & stay![hill_class, 8],
        planetm * map.scale(13, 200),
    );

    map.place_nomads(
        player,
        stay![hill_class, 2] & avoid![mountain, 2, forest, 1, metal, 4, rock, 4, food, 2],
    );
    map.set_sky(map.random.pick(&["cloudless", "cumulus", "overcast"]));
    map.set_water_murkiness(0.4);
}
