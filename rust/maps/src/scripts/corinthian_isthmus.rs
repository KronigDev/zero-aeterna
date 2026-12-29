//! Corinthian Isthmus: Two land masses connected by a narrow spit of land, called an 'Isthmus', inspired by the eponymous area in Greece.
use super::common::*;

pub fn generate(map: &RandomMap) {
    let biome = map.biome();
    let goat = "gaia/fauna_goat";
    let cypress = *map.random.pick(&[biome.tree1, biome.tree2, biome.tree3, biome.tree4, biome.tree5]);

    let forest = mix![
        biome.forest_floor1,
        grown(biome.forest_floor1, biome.tree3),
        grown(biome.forest_floor1, biome.tree1),
        grown(biome.forest_floor1, biome.tree2),
        biome.forest_floor1
    ];

    let height_sea_ground = -7.0;
    let height_shallow = -0.8;
    let height_land = 3.0;
    map.start_tile_centered(height_land, biome.hill);
    let player_count = map.player_count();
    let center = map.center();
    let player = map.new_class();
    let forest_class = map.new_class();
    let mut water = map.new_class();
    let dirt = map.new_class();
    let rock = map.new_class();
    let metal = map.new_class();
    let food = map.new_class();
    let base_resource = map.new_class();
    let grass = map.new_class();
    let hill = map.new_class();
    let passageway = map.new_class();
    let shallow = map.new_class();
    map.log("Creating the main river");
    let river_angle = map.random.angle();
    let river_width = map.scale(20, 90);
    let river_start = vec2(center.x, 0).rotate_around(river_angle, center);
    let river_end = vec2(center.x, map.size()).rotate_around(river_angle, center);

    map.create_area(
        path(river_start, river_end, river_width, 0.2, map.scale(0.3, 1), 0.04, 0.01, 0),
        level(height_sea_ground, 4),
        ANYWHERE,
    );

    map.log("Creating small puddles at the map border to ensure players being separated");
    for point in [river_start, river_end] {
        map.create_area(
            clump(disk_area(river_width / 2.0), 0.95, 0.6, f64::INFINITY).at(point),
            level(height_sea_ground, 4),
            ANYWHERE,
        );
    }

    // Paint water so we now where to lay passageway.
    map.mark_heights(height_sea_ground - 1.0, 0.5, Limits::Lowest, water);

    map.log("Creating passage connecting the two riversides");
    // Add some leeway to make sure things are connected.
    let fraction = map.random.float(0.38, 0.62);
    let middle_point = river_start * fraction + river_end * (1.0 - fraction);
    let mut passage_start = vec2(middle_point.x, middle_point.y - river_width * 1.1).rotate_around(river_angle, middle_point);
    let mut passage_end = vec2(middle_point.x, middle_point.y + river_width * 1.1).rotate_around(river_angle, middle_point);
    passage_start = passage_start.rotate_around(PI / 2.0, middle_point);
    passage_end = passage_end.rotate_around(PI / 2.0, middle_point);
    // First create a shallow (walkable) area.
    let passage_width = map.scale(15, 40);
    map.create_area(
        path(
            passage_start,
            passage_end,
            passage_width * 2.0,
            0.2,
            map.scale(0.2, 0.4),
            0.1,
            0.01,
            100,
        ),
        (level(height_shallow, 3), mark(shallow)),
        stay![water, 0] | border(water, 0, 3),
    );

    // Then create the proper passageway.
    map.create_area(
        path(passage_start, passage_end, passage_width, 0.5, map.scale(0.2, 0.4), 0.1, 0.01, 0),
        (level(height_land, 3), mark(passageway)),
        ANYWHERE,
    );

    map.cover_heights(height_sea_ground - 1.0, 1, Limits::Lowest, biome.water);
    map.cover_heights(1, 2, Limits::Lowest, biome.shore);
    map.cover_heights(2, 5, Limits::Lowest, biome.main_terrain);

    // Reset water class.
    water = map.new_class();
    map.mark_heights(height_sea_ground - 1.0, 0.5, Limits::Lowest, water);

    map.place_bases(
        &map.place_beside_river(river_angle, map.tiles(0.6)),
        &Base {
            defence: Defence::Towers,
            city: Some(City::new(biome.road_wild, biome.road)),
            animals: Some(Animals::chicken()),
            berries: Some(Berries::new(biome.fruit_bush)),
            mines: Some(Mines::new([biome.metal_large, biome.stone_small, biome.stone_small])),
            trees: Some(Trees::new(biome.tree3, 2)),
            decoration: Some(Decoration::new(biome.bush_small)),
            ..Base::new(player, base_resource)
        },
    );
    map.progress(40);
    map.create_bumps(avoid![water, 2, player, 20]);
    let (forest_trees, straggler_trees) = map.tree_counts(500, 3000, 0.7);
    map.create_default_forests(
        Forest::new(biome.forest_floor1, biome.forest_floor1, forest, forest, forest),
        avoid![player, 20, passageway, 5, forest_class, 17, water, 2, base_resource, 3],
        forest_class,
        forest_trees,
    );

    map.progress(50);

    if map.random.coin() {
        map.create_hills(
            terrains![biome.main_terrain, biome.cliff, biome.hill],
            avoid![player, 20, passageway, 10, forest_class, 1, hill, 15, water, 3],
            hill,
            map.scale(3, 15),
        );
    } else {
        map.create_mountains(
            biome.cliff,
            avoid![player, 20, passageway, 10, forest_class, 1, hill, 15, water, 3],
            hill,
            map.scale(3, 15),
        );
    }

    map.log("Creating grass patches");
    map.create_layered_patches(
        [map.scale(3, 6), map.scale(5, 10), map.scale(8, 21)],
        terrains![
            mix![biome.main_terrain, biome.tier1_terrain],
            mix![biome.tier1_terrain, biome.tier3_terrain],
            mix![biome.tier3_terrain, biome.main_terrain]
        ],
        &[1.0, 1.0],
        avoid![forest_class, 0, grass, 2, player, 10, water, 2, dirt, 2, hill, 1],
        map.scale(15, 45),
        dirt,
    );

    map.progress(55);
    map.log("Creating dirt patches");
    map.create_layered_patches(
        [map.scale(3, 6), map.scale(5, 10), map.scale(8, 21)],
        terrains![
            biome.tier2_terrain,
            biome.dirt,
            mix![biome.dirt, biome.dirt],
            mix![biome.dirt, biome.dirt]
        ],
        &[1.0, 1.0, 1.0],
        avoid![forest_class, 0, dirt, 2, player, 10, water, 2, grass, 2, hill, 1],
        map.scale(15, 45),
        dirt,
    );

    map.progress(60);
    map.log("Creating stone mines in the middle");
    map.place_groups(
        &group([item(biome.stone_small, 1, 4, 0, 4)]).marking(rock),
        avoid![forest_class, 4, player, 15, rock, 6, water, 0, hill, 4] & stay![passageway, 2],
        (map.scale(4, 15), 80),
    );

    map.log("Creating metal mines");
    // less available area -> slightly less metal
    map.create_metal_mines(
        biome.metal_small,
        biome.metal_large,
        metal,
        avoid![
            passageway,
            1,
            water,
            0,
            forest_class,
            0,
            player,
            map.scale(15, 25),
            hill,
            1,
            rock,
            10
        ],
        0.9,
    );

    map.progress(65);

    map.create_decoration(
        [
            (vec![item(biome.rock_medium, 1, 3, 0, 1)], map.scale_area(16)),
            (
                vec![
                    item(biome.bush_medium, 1, 2, 0, 1),
                    item(biome.bush_small, 1, 3, 0, 2),
                    item(biome.dead_tree, 1, 2, 0, 1),
                    item(biome.grass_short, 1, 3, 0, 2),
                ],
                map.scale(40, 360),
            ),
        ],
        avoid![water, 2, forest_class, 0, player, 5, base_resource, 6, hill, 1, rock, 6, metal, 6],
    );

    map.progress(70);

    map.create_food(
        [(vec![item(biome.fish, 2, 3, 0, 2)], 25.0 * map.scale(15, 20))],
        avoid![food, 10, shallow, 2] & stay![water, 4],
        food,
    );

    map.create_food(
        [
            (vec![item(biome.secondary_huntable_animal, 5, 7, 0, 4)], map.scale(5, 20)),
            (vec![item(goat, 2, 4, 0, 3)], map.scale(5, 20)),
            (vec![item(biome.main_huntable_animal, 2, 4, 0, 2)], map.scale(5, 20)),
        ],
        avoid![
            forest_class, 0, player, 10, passageway, 0, base_resource, 6, water, 1, food, 10, hill, 1, rock, 6, metal, 6
        ],
        food,
    );

    map.create_food(
        [(vec![item(biome.fruit_bush, 5, 7, 0, 4)], 3 * player_count)],
        avoid![
            water, 3, forest_class, 0, passageway, 0, player, 20, hill, 1, food, 10, rock, 6, metal, 6
        ],
        food,
    );

    map.progress(90);

    map.create_straggler_trees(
        &[biome.tree1, biome.tree2, biome.tree3, biome.tree4, biome.tree5, cypress],
        avoid![forest_class, 1, water, 2, player, 8, base_resource, 6, metal, 6, rock, 6, hill, 1],
        forest_class,
        straggler_trees,
    );

    map.log("Placing decorations on shallows");

    map.place_groups(
        &group([item(biome.rock_medium, 1, 2, 0, 1), item(biome.reeds, 0, 4, 0, 1)]).marking(rock),
        stay![shallow, 2] & avoid![passageway, 0],
        (map.scale(30, 100), 50),
    );

    map.place_groups(
        &group([item(biome.lilies, 1, 2, 0, 1)]).marking(rock),
        stay![shallow, 2] & avoid![passageway, 0],
        (map.scale(6, 36), 50),
    );

    map.place_nomads(player, avoid![water, 4, forest_class, 1, metal, 4, rock, 4, hill, 4, food, 2]);
    map.set_water_waviness(2.5);
    map.set_water_type("ocean");
    map.set_water_murkiness(0.49);
}
