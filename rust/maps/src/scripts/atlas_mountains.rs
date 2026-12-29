//! Atlas Mountains: A rugged land with small room for buildings with scarce wood.
use super::common::*;

pub fn generate(map: &RandomMap) {
    let primary = mix![
        "medit_rocks_grass",
        "medit_rocks_grass",
        "medit_rocks_grass",
        "medit_rocks_grass",
        "medit_rocks_grass_shrubs",
        "medit_rocks_shrubs"
    ];
    let grass = mix!["medit_rocks_grass_shrubs", "medit_rocks_shrubs"];
    let forest_floor = "medit_grass_field_dry";
    let cliff = "medit_cliff_italia";
    let grass_dirt = "medit_rocks_grass";
    let dirt = "medit_dirt";
    let road = "medit_city_tile";
    let road_wild = "medit_city_tile";
    let grass2 = "medit_rocks_grass_shrubs";
    let grass_patch = "medit_grass_wild";
    let carob = "gaia/tree/carob";
    let aleppo_pine = "gaia/tree/aleppo_pine";
    let berry_bush = "gaia/fruit/berry_01";
    let deer = "gaia/fauna_deer";
    let sheep = "gaia/fauna_sheep";
    let stone_large = "gaia/rock/mediterranean_large";
    let stone_small = "gaia/rock/mediterranean_small";
    let metal_large = "gaia/ore/mediterranean_large";
    let wood_treasure = "gaia/treasure/wood";
    let food_treasure = "gaia/treasure/food_bin";
    let grass_actor = "actor|props/flora/grass_soft_large_tall.xml";
    let grass_short = "actor|props/flora/grass_soft_large.xml";
    let rock_large = "actor|geology/stone_granite_large.xml";
    let rock_medium = "actor|geology/stone_granite_med.xml";
    let bush_medium = "actor|props/flora/bush_medit_me.xml";
    let bush_small = "actor|props/flora/bush_medit_sm.xml";
    let carob_actor = "actor|flora/trees/carob.xml";
    let aleppo_pine_actor = "actor|flora/trees/aleppo_pine.xml";
    let forest1 = mix![grown(forest_floor, carob), forest_floor];
    let forest2 = mix![grown(forest_floor, aleppo_pine), forest_floor];
    let height_land = 3.0;
    map.start(height_land, primary);
    let player_count = map.player_count();
    let player = map.new_class();
    let hill = map.new_class();
    let forest = map.new_class();
    let dirt_class = map.new_class();
    let rock = map.new_class();
    let metal = map.new_class();
    let food = map.new_class();
    let base_resource = map.new_class();
    let treasure = map.new_class();
    let players = map.place_by_pattern(map.tiles(0.35), map.tiles(0.1), map.random.angle());

    map.place_bases(
        &players,
        &Base {
            city: Some(City::new(road_wild, road)),
            animals: Some(Animals::chicken()),
            berries: Some(Berries::new(berry_bush)),
            mines: Some(Mines::new([metal_large, stone_large])),
            trees: Some(Trees::new(carob, map.scale(2, 8))),
            decoration: Some(Decoration::new(grass_short)),
            ..Base::new(player, base_resource)
        },
    );
    map.progress(10);
    map.create_bumps(avoid![player, 9]);
    map.create_mountains(cliff, avoid![player, 20, hill, 8], hill, map.scale(20, 120));
    map.progress(25);
    let (forest_trees, straggler_trees) = map.tree_counts(500, 3000, 0.7);
    map.create_forests(
        Forest::new(grass, forest_floor, forest_floor, forest1, forest2),
        avoid![player, 20, forest, 14, hill, 1],
        forest,
        forest_trees,
    );

    map.progress(40);
    map.log("Creating dirt patches");
    map.create_layered_patches(
        [map.scale(3, 6), map.scale(5, 10), map.scale(8, 21)],
        terrains![grass_dirt, dirt],
        &[2.0],
        avoid![forest, 0, hill, 0, dirt_class, 3, player, 10],
        map.scale(15, 45),
        dirt_class,
    );

    map.log("Creating grass patches");
    map.create_layered_patches(
        [map.scale(2, 4), map.scale(3, 7), map.scale(5, 15)],
        terrains![grass2, grass_patch],
        &[1.0],
        avoid![forest, 0, hill, 0, dirt_class, 3, player, 10],
        map.scale(15, 45),
        dirt_class,
    );

    map.progress(50);
    map.log("Creating stone mines");
    map.create_mines(
        [
            vec![
                item(stone_small, 0, 2, 0, 4).turned(0, 2.0 * PI).apart(1),
                item(stone_large, 1, 1, 0, 4).turned(0, 2.0 * PI).apart(4),
            ],
            vec![item(stone_small, 2, 5, 1, 3)],
        ],
        avoid![forest, 1, player, 20, metal, 10, rock, 5, hill, 2],
        rock,
    );

    map.log("Creating metal mines");
    map.create_mines(
        [vec![item(metal_large, 1, 1, 0, 4)]],
        avoid![forest, 1, player, 20, metal, 10, rock, 5, hill, 2],
        metal,
    );

    map.progress(60);

    map.create_decoration(
        [
            (vec![item(rock_medium, 1, 3, 0, 1)], map.scale_area(16)),
            (vec![item(rock_large, 1, 2, 0, 1), item(rock_medium, 1, 3, 0, 2)], map.scale_area(8)),
            (vec![item(grass_short, 1, 2, 0, 1)], map.scale_area(13)),
            (
                vec![item(grass_actor, 2, 4, 0, 1.8), item(grass_short, 3, 6, 1.2, 2.5)],
                map.scale_area(13),
            ),
            (
                vec![item(bush_medium, 1, 2, 0, 2), item(bush_small, 2, 4, 0, 2)],
                map.scale_area(13),
            ),
        ],
        avoid![forest, 0, player, 0, hill, 0],
    );

    map.progress(75);

    map.create_food(
        [
            (vec![item(sheep, 5, 7, 0, 4)], 3 * player_count),
            (vec![item(deer, 2, 3, 0, 2)], 3 * player_count),
        ],
        avoid![forest, 0, player, 20, hill, 1, food, 20],
        food,
    );

    map.create_food(
        [(
            vec![item(berry_bush, 5, 7, 0, 4)],
            map.random.whole(3, 12) * player_count as f64 + 2.0,
        )],
        avoid![forest, 0, player, 20, hill, 1, food, 10],
        food,
    );

    map.log("Creating food treasures");
    map.scatter(
        &group([item(food_treasure, 2, 3, 0, 2)]).marking(treasure),
        avoid![forest, 0, player, 18, hill, 1, food, 5],
        3 * player_count,
    );
    map.log("Creating food treasures");
    map.scatter(
        &group([item(wood_treasure, 2, 3, 0, 2)]).marking(treasure),
        avoid![forest, 0, player, 18, hill, 1],
        3 * player_count,
    );
    map.progress(80);

    map.create_straggler_trees(
        &[carob, aleppo_pine],
        avoid![forest, 1, hill, 1, player, 10, metal, 6, rock, 6, treasure, 4],
        forest,
        straggler_trees,
    );

    map.create_straggler_trees(&[carob_actor, aleppo_pine_actor], stay![hill, 2], forest, straggler_trees / 5.0);
    map.place_nomads(player, avoid![forest, 1, metal, 4, rock, 4, hill, 4, food, 2]);
    map.set_fog_factor(0.2);
    map.set_fog_thickness(0.14);
    map.set_effect("hdr");
    map.set_contrast(0.45);
    map.set_saturation(0.56);
    map.set_bloom(0.1);
}
