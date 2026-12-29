//! Rivers: Rivers flow between players and join each other in the center of the map.
use super::common::*;

pub fn generate(map: &RandomMap) {
    let biome = map.biome();
    let mut shore = biome.shore;
    let mut water = biome.water;
    if biome.id == "generic/india" {
        shore = "tropic_dirt_b_plants".into();
        water = "tropic_dirt_b".into();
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

    let height_sea_ground = -3.0;
    let height_shallows = -1.0;
    let height_land = 1.0;
    map.start(height_land, biome.main_terrain);
    let player_count = map.player_count();
    let center = map.center();
    let player = map.new_class();
    let hill = map.new_class();
    let forest = map.new_class();
    let water_class = map.new_class();
    let dirt = map.new_class();
    let rock = map.new_class();
    let metal = map.new_class();
    let food = map.new_class();
    let base_resource = map.new_class();
    let shallow = map.new_class();
    let players = map.place_in_any_circle(map.tiles(0.35));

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

    map.log("Creating central lake");
    map.create_area(
        clump(disk_area(map.tiles(0.075)), 0.7, 0.1, f64::INFINITY).at(center),
        (
            layered(terrains![shore, water], &[1.0]),
            level(height_sea_ground, 4),
            mark(water_class),
        ),
        ANYWHERE,
    );

    map.log("Creating rivers between opponents");
    let num_rivers = if map.settings.nomad {
        map.random.whole(4, 8)
    } else {
        player_count as f64
    };
    let rivers = points_on_circle(num_rivers, players.start_angle + PI / num_rivers, map.tiles(0.5), center).0;
    for i in times(num_rivers) {
        if if map.settings.nomad {
            map.random.coin()
        } else {
            map.are_allies(players.ids[i], players.ids[(i + 1) % player_count])
        } {
            continue;
        }

        let shallow_location = map.random.float(0.2, 0.7);
        let shallow_width = map.random.float(0.12, 0.21);

        map.create_river(&River {
            parallel: true,
            start: rivers[i],
            end: center,
            width: map.scale(10, 30),
            fade: 5.0,
            land: height_land,
            bed: height_sea_ground,
            below: height_sea_ground,
            meander_short: 10.0,
            in_water: Some(&|position, height, river_fraction| {
                map.mark(water_class, position);

                let is_shallow =
                    height < height_shallows && river_fraction > shallow_location && river_fraction < shallow_location + shallow_width;

                let new_height = if is_shallow {
                    height_shallows
                } else {
                    height.max(height_sea_ground)
                };

                if map.height(position) < new_height {
                    return;
                }

                map.set_height(position, new_height);
                map.cover(position, if height >= 0.0 { shore } else { water });

                if is_shallow {
                    map.mark(shallow, position);
                }
            }),
            ..River::default()
        });
    }
    map.progress(40);
    map.create_bumps(avoid![water_class, 2, player, 20]);

    if map.random.coin() {
        map.create_hills(
            terrains![biome.main_terrain, biome.cliff, biome.hill],
            avoid![player, 20, hill, 15, water_class, 2],
            hill,
            map.scale(3, 15),
        );
    } else {
        map.create_mountains(biome.cliff, avoid![player, 20, hill, 15, water_class, 2], hill, map.scale(3, 15));
    }

    let (forest_trees, straggler_trees) = biome.tree_counts(map, 1);
    map.create_default_forests(
        Forest::new(biome.main_terrain, biome.forest_floor1, biome.forest_floor2, forest1, forest2),
        avoid![player, 20, forest, 17, hill, 0, water_class, 2],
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
        avoid![water_class, 3, forest, 0, hill, 0, dirt, 5, player, 12],
        map.scale(15, 45),
        dirt,
    );

    map.log("Creating grass patches");
    map.create_patches(
        [map.scale(2, 4), map.scale(3, 7), map.scale(5, 15)],
        biome.tier4_terrain,
        avoid![water_class, 3, forest, 0, hill, 0, dirt, 5, player, 12],
        map.scale(15, 45),
        dirt,
    );
    map.progress(55);
    map.log("Creating metal mines");
    map.create_metal_mines(
        biome.metal_small,
        biome.metal_large,
        metal,
        avoid![water_class, 3, forest, 1, player, map.scale(20, 35), hill, 1],
        1,
    );

    map.log("Creating stone mines");
    map.create_stone_mines(
        biome.stone_small,
        biome.stone_large,
        rock,
        avoid![water_class, 3, forest, 1, player, map.scale(20, 35), hill, 1, metal, 10],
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
        avoid![water_class, 0, forest, 0, player, 0, hill, 0],
    );

    map.create_decoration(
        [
            (vec![item(biome.reeds, 1, 3, 0, 1)], map.scale_area(800)),
            (vec![item(biome.lilies, 1, 2, 0, 1)], map.scale_area(800)),
        ],
        stay![shallow, 0],
    );

    map.progress(70);

    map.create_food(
        [
            (vec![item(biome.main_huntable_animal, 5, 7, 0, 4)], 3 * player_count),
            (vec![item(biome.secondary_huntable_animal, 2, 3, 0, 2)], 3 * player_count),
        ],
        avoid![water_class, 3, forest, 0, player, 20, hill, 1, food, 20],
        food,
    );

    map.create_food(
        [(vec![item(biome.fruit_bush, 5, 7, 0, 4)], 3 * player_count)],
        avoid![water_class, 3, forest, 0, player, 20, hill, 1, food, 10],
        food,
    );

    map.create_food(
        [(vec![item(biome.fish, 2, 3, 0, 2)], 35 * player_count)],
        avoid![food, 8] & stay![water_class, 6],
        food,
    );

    map.progress(85);

    map.create_straggler_trees(
        &[biome.tree1, biome.tree2, biome.tree4, biome.tree3],
        avoid![water_class, 5, forest, 7, hill, 1, player, 12, metal, 6, rock, 6],
        forest,
        straggler_trees,
    );

    map.place_nomads(player, avoid![water_class, 4, forest, 1, metal, 4, rock, 4, food, 2, hill, 4]);
    map.set_water_waviness(3);
    map.set_water_type("lake");
}
