//! Anatolian Plateau: An indefensible open land with little wood and stone, representing the central basin of Asia Minor.
use super::common::*;

pub fn generate(map: &RandomMap) {
    let primary = mix!["steppe_grass_a", "steppe_grass_c", "steppe_grass_d"];
    let grass = mix!["steppe_grass_a", "steppe_grass_b", "steppe_grass_c", "steppe_grass_d"];
    let forest_floor = "steppe_grass_c";
    let grass_a = "steppe_grass_b";
    let grass_b = "steppe_grass_c";
    let grass_c = mix!["steppe_grass_b", "steppe_grass_c", "steppe_grass_d"];
    let grass_d = "steppe_grass_a";
    let dirt = mix!["steppe_dirt_a", "steppe_dirt_b"];
    let road = "road_stones";
    let road_wild = "road_stones";
    let poplar = "gaia/tree/poplar_lombardy";
    let bush = "gaia/tree/bush_temperate";
    let berry_bush = "gaia/fruit/berry_01";
    let rabbit = "gaia/fauna_rabbit";
    let animal = "gaia/fauna_sheep";
    let sheep = "gaia/fauna_sheep";
    let stone_large = "gaia/rock/mediterranean_large";
    let stone_small = "gaia/rock/mediterranean_small";
    let metal_large = "gaia/ore/mediterranean_large";
    let grass_actor = "actor|props/flora/grass_soft_small_tall.xml";
    let grass_short = "actor|props/flora/grass_soft_large.xml";
    let rock_large = "actor|geology/stone_granite_med.xml";
    let rock_medium = "actor|geology/stone_granite_med.xml";
    let bush_medium = "actor|props/flora/bush_medit_me.xml";
    let bush_small = "actor|props/flora/bush_medit_sm.xml";
    let forest = mix![grown(forest_floor, poplar), forest_floor];
    let height_land = 1.0;
    let height_offset_bump = 2.0;
    map.start(height_land, primary);
    let player_count = map.player_count();
    let player = map.new_class();
    let hill = map.new_class();
    let forest_class = map.new_class();
    let dirt_class = map.new_class();
    let rock = map.new_class();
    let metal = map.new_class();
    let food = map.new_class();
    let base_resource = map.new_class();
    let players = map.place_by_pattern(map.tiles(0.35), map.tiles(0.1), map.random.angle());

    map.place_bases(
        &players,
        &Base {
            city: Some(City::new(road_wild, road)),
            animals: Some(Animals::new(animal)),
            berries: Some(Berries::new(berry_bush)),
            mines: Some(Mines::new([metal_large, stone_large])),
            trees: Some(Trees::usual(poplar)),
            decoration: Some(Decoration::new(grass_short)),
            ..Base::new(player, base_resource)
        },
    );

    map.progress(20);
    map.log("Creating bumps");
    map.create_areas(
        chain(1, map.scale(4, 6).floor(), map.scale(2, 5).floor(), 0.5),
        raise(height_offset_bump, 2),
        avoid![player, 13],
        map.scale(300, 800),
    );

    map.log("Creating forests");
    let (forest_trees, straggler_trees) = map.tree_counts(220, 1000, 0.65);
    let kinds = [terrains![mix![forest_floor, grass, forest], mix![forest_floor, forest]]];
    let size = forest_trees / (map.scale(2, 8) * player_count as f64);
    let num = 4.0 * (size / kinds.len() as f64).floor();
    for &kind in &kinds {
        map.create_areas(
            chain(1, map.scale(2, 3).floor(), 4, f64::INFINITY),
            (layered(kind, &[2.0]), mark(forest_class)),
            avoid![player, 13, forest_class, 20, hill, 1],
            num,
        );
    }
    map.progress(50);
    map.log("Creating grass patches");
    map.create_layered_patches(
        [map.scale(5, 48), map.scale(6, 84), map.scale(8, 128)],
        terrains![
            mix![grass, grass_a, grass_c],
            mix![grass, grass_a, grass_c],
            mix![grass, grass_a, grass_c]
        ],
        &[1.0, 1.0],
        avoid![forest_class, 0, hill, 0, dirt_class, 2, player, 10],
        map.scale(50, 70),
        dirt_class,
    );

    map.log("Creating dirt patches");
    map.create_layered_patches(
        [map.scale(5, 32), map.scale(6, 48), map.scale(7, 80)],
        terrains![grass_d, dirt],
        &[1.0],
        avoid![forest_class, 0, hill, 0, dirt_class, 2, player, 10],
        map.scale(50, 90),
        dirt_class,
    );

    map.progress(55);
    map.log("Creating big patches");
    map.create_layered_patches(
        [map.scale(10, 60), map.scale(15, 90), map.scale(20, 120)],
        terrains![grass_b, grass_a],
        &[1.0],
        avoid![hill, 0, player, 8],
        map.scale(30, 90),
        dirt_class,
    );

    map.progress(60);
    map.log("Creating stone mines");
    map.scatter(
        &group([
            item(stone_small, 0, 2, 0, 4).turned(0, 2.0 * PI).apart(1),
            item(stone_large, 1, 1, 0, 4).turned(0, 2.0 * PI).apart(4),
        ])
        .marking(rock),
        avoid![forest_class, 1, player, 20, rock, 10, hill, 1],
        map.scale(1, 4),
    );
    map.log("Creating small stone quarries");
    map.scatter(
        &group([item(stone_small, 2, 5, 1, 3)]).marking(rock),
        avoid![forest_class, 1, player, 20, rock, 10, hill, 1],
        map.scale(1, 4),
    );
    map.log("Creating metal mines");
    map.scatter(
        &group([item(metal_large, 1, 1, 0, 4)]).marking(metal),
        avoid![forest_class, 1, player, 20, metal, 10, rock, 5, hill, 1],
        map.scale(2, 8),
    );
    map.progress(65);
    map.log("Creating small decorative rocks");
    map.scatter(
        &group([item(rock_medium, 1, 3, 0, 1)]),
        avoid![forest_class, 0, player, 10, hill, 0],
        map.scale(16, 262),
    );
    map.log("Creating large decorative rocks");
    map.scatter(
        &group([item(rock_large, 1, 2, 0, 1), item(rock_medium, 1, 3, 0, 2)]),
        avoid![forest_class, 0, player, 10, hill, 0],
        map.scale(8, 131),
    );
    map.progress(70);
    map.log("Creating rabbits");
    map.scatter(
        &group([item(rabbit, 5, 7, 0, 4)]).marking(food),
        avoid![forest_class, 0, player, 10, hill, 1, food, 20],
        6 * player_count,
    );
    map.log("Creating berry bush");
    map.scatter(
        &group([item(berry_bush, 5, 7, 0, 4)]).marking(food),
        avoid![forest_class, 0, player, 20, hill, 1, food, 20],
        map.random.whole(1, 4) * player_count as f64 + 2.0,
    );

    map.progress(75);
    map.log("Creating sheep");
    map.scatter(
        &group([item(sheep, 2, 3, 0, 2)]).marking(food),
        avoid![forest_class, 0, player, 10, hill, 1, food, 20],
        3 * player_count,
    );
    map.progress(85);

    map.create_straggler_trees(
        &[bush, poplar],
        avoid![forest_class, 1, hill, 1, player, 13, metal, 6, rock, 6],
        forest_class,
        straggler_trees,
    );

    map.log("Creating large grass tufts");
    map.scatter(
        &group([
            item(grass_actor, 2, 4, 0, 1.8).turned(-PI / 8.0, PI / 8.0),
            item(grass_short, 3, 6, 1.2, 2.5).turned(-PI / 8.0, PI / 8.0),
        ])
        .overlapping(),
        avoid![hill, 2, player, 10, dirt_class, 1, forest_class, 0],
        map.scale(13, 200),
    );
    map.progress(95);
    map.log("Creating bushes");
    map.scatter(
        &group([item(bush_medium, 1, 2, 0, 2), item(bush_small, 2, 4, 0, 2)]).overlapping(),
        avoid![hill, 1, player, 1, dirt_class, 1],
        map.scale(13, 200),
    );
    map.place_nomads(player, avoid![forest_class, 1, metal, 4, rock, 4, hill, 4, food, 2]);
    map.set_fog_thickness(0.1);
    map.set_fog_factor(0.2);
    map.set_effect("hdr");
    map.set_saturation(0.45);
    map.set_contrast(0.62);
    map.set_bloom(0.2);
}
