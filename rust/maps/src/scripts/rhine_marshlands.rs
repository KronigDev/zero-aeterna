//! Rhine Marshlands: Shallow, passable wetlands with little room for building.
use super::common::*;

pub fn generate(map: &RandomMap) {
    let grass = mix!["temp_grass", "temp_grass", "temp_grass_d"];
    let forest_floor = "temp_plants_bog";
    let grass_a = "temp_grass_plants";
    let grass_b = "temp_plants_bog";
    let mud = "temp_mud_a";
    let road = "temp_road";
    let road_wild = "temp_road_overgrown";
    let shore_blend = "temp_grass_plants";
    let shore = "temp_plants_bog";
    let water = "temp_mud_a";
    let beech = "gaia/tree/euro_beech";
    let oak = "gaia/tree/oak";
    let berry_bush = "gaia/fruit/berry_01";
    let deer = "gaia/fauna_deer";
    let horse = "gaia/fauna_horse";
    let wolf = "gaia/fauna_wolf";
    let rabbit = "gaia/fauna_rabbit";
    let stone_large = "gaia/rock/temperate_large";
    let stone_small = "gaia/rock/temperate_small";
    let metal_large = "gaia/ore/temperate_large";
    let grass_actor = "actor|props/flora/grass_soft_small_tall.xml";
    let grass_short = "actor|props/flora/grass_soft_large.xml";
    let rock_large = "actor|geology/stone_granite_med.xml";
    let rock_medium = "actor|geology/stone_granite_med.xml";
    let reeds = "actor|props/flora/reeds_pond_lush_a.xml";
    let lillies = "actor|props/flora/water_lillies.xml";
    let bush_medium = "actor|props/flora/bush_medit_me.xml";
    let bush_small = "actor|props/flora/bush_medit_sm.xml";
    let forest_d = mix![grown(forest_floor, beech), forest_floor];
    let forest_p = mix![grown(forest_floor, oak), forest_floor];
    let height_marsh = -2.0;
    let height_land = 1.0;
    let height_offset_bump_water = 1.0;
    let height_offset_bump_land = 2.0;
    map.start(height_land, grass);
    let player_count = map.player_count();
    let player = map.new_class();
    let forest = map.new_class();
    let water_class = map.new_class();
    let dirt = map.new_class();
    let rock = map.new_class();
    let metal = map.new_class();
    let food = map.new_class();
    let base_resource = map.new_class();
    let players = map.place_by_pattern(map.tiles(0.35), map.tiles(0.1), map.random.angle());

    map.place_bases(
        &players,
        &Base {
            city: Some(City::new(road_wild, road)),
            animals: Some(Animals::chicken()),
            berries: Some(Berries::new(berry_bush)),
            mines: Some(Mines::new([metal_large, stone_large])),
            trees: Some(Trees::usual(beech)),
            decoration: Some(Decoration::new(grass_short)),
            ..Base::new(player, base_resource)
        },
    );
    map.progress(15);
    map.log("Creating bumps");
    map.create_areas(
        clump(map.scale(20, 50), 0.3, 0.06, f64::INFINITY),
        raise(height_offset_bump_land, 2),
        avoid![player, 13],
        map.scale(300, 800),
    );

    map.log("Creating marshes");
    for _ in 0..7 {
        map.create_areas(
            chain(1, map.scale(6, 12).floor(), map.scale(15, 60).floor(), 0.8),
            (
                layered(terrains![shore_blend, shore, water], &[1.0, 1.0]),
                level(height_marsh, 3),
                mark(water_class),
            ),
            avoid![player, 20, water_class, round(map.scale(7, 16) * map.random.float(0.8, 1.35))],
            map.scale(4, 20),
        );
    }

    map.log("Creating reeds");
    map.scatter(
        &group([item(reeds, 5, 10, 0, 4), item(lillies, 5, 10, 0, 4)]),
        stay![water_class, 1],
        map.scale(400, 2000),
    );
    map.progress(40);
    map.log("Creating bumps");
    map.create_areas(
        clump(map.scale(20, 50), 0.3, 0.06, f64::INFINITY),
        raise(height_offset_bump_water, 2),
        stay![water_class, 2],
        map.scale(50, 100),
    );

    map.log("Creating forests");
    let (forest_trees, straggler_trees) = map.tree_counts(500, 2500, 0.7);
    let kinds = [
        terrains![mix![forest_floor, grass, forest_d], mix![forest_floor, forest_d]],
        terrains![mix![forest_floor, grass, forest_p], mix![forest_floor, forest_p]],
    ];
    let forest_size = forest_trees / (map.scale(3, 6) * player_count as f64);
    let num = (forest_size / kinds.len() as f64).floor();
    for &kind in &kinds {
        map.create_areas(
            chain(
                1,
                map.scale(3, 5).floor(),
                forest_trees / (num * map.scale(2, 4).floor()),
                f64::INFINITY,
            ),
            (layered(kind, &[2.0]), mark(forest)),
            avoid![player, 20, water_class, 0, forest, 10],
            num,
        );
    }
    map.progress(50);
    map.log("Creating mud patches");
    for size in [map.scale(3, 6), map.scale(5, 10), map.scale(8, 21)] {
        map.create_areas(
            chain(1, map.scale(3, 5).floor(), size, f64::INFINITY),
            (layered(terrains![grass_a, grass_b, mud], &[1.0, 1.0]), mark(dirt)),
            avoid![water_class, 1, forest, 0, dirt, 5, player, 8],
            map.scale(15, 45),
        );
    }

    map.log("Creating stone mines");
    map.scatter(
        &group([
            item(stone_small, 0, 2, 0, 4).turned(0, 2.0 * PI).apart(1),
            item(stone_large, 1, 1, 0, 4).turned(0, 2.0 * PI).apart(4),
        ])
        .marking(rock),
        avoid![water_class, 0, forest, 1, player, 20, rock, 10],
        map.scale(4, 16),
    );
    map.log("Creating small stone quarries");
    map.scatter(
        &group([item(stone_small, 2, 5, 1, 3)]).marking(rock),
        avoid![water_class, 0, forest, 1, player, 20, rock, 10],
        map.scale(4, 16),
    );
    map.log("Creating metal mines");
    map.scatter(
        &group([item(metal_large, 1, 1, 0, 4)]).marking(metal),
        avoid![water_class, 0, forest, 1, player, 20, metal, 10, rock, 5],
        map.scale(4, 16),
    );
    map.progress(60);
    map.log("Creating small decorative rocks");
    map.scatter(
        &group([item(rock_medium, 1, 3, 0, 1)]),
        avoid![water_class, 0, forest, 0, player, 0],
        map.scale(16, 262),
    );
    map.progress(65);
    map.log("Creating large decorative rocks");
    map.scatter(
        &group([item(rock_large, 1, 2, 0, 1), item(rock_medium, 1, 3, 0, 2)]),
        avoid![water_class, 0, forest, 0, player, 0],
        map.scale(8, 131),
    );
    map.progress(70);
    map.log("Creating deer");
    map.scatter(
        &group([item(deer, 5, 7, 0, 4)]).marking(food),
        avoid![water_class, 0, forest, 0, player, 20, food, 13],
        6 * player_count,
    );
    map.log("Creating horse");
    map.scatter(
        &group([item(horse, 1, 3, 0, 4)]).marking(food),
        avoid![water_class, 0, forest, 0, player, 20, food, 13],
        3 * player_count,
    );
    map.progress(75);
    map.log("Creating rabbit");
    map.scatter(
        &group([item(rabbit, 5, 7, 0, 2)]).marking(food),
        avoid![water_class, 0, forest, 0, player, 20, food, 13],
        6 * player_count,
    );
    map.log("Creating wolf");
    map.scatter(
        &group([item(wolf, 1, 3, 0, 4)]).marking(food),
        avoid![water_class, 0, forest, 0, player, 20, food, 13],
        3 * player_count,
    );
    map.log("Creating berry bush");
    map.scatter(
        &group([item(berry_bush, 5, 7, 0, 4)]).marking(food),
        avoid![water_class, 3, forest, 0, player, 20, food, 10],
        map.random.whole(1, 4) * player_count as f64 + 2.0,
    );

    map.progress(80);

    map.create_straggler_trees(
        &[oak, beech],
        avoid![forest, 1, player, 13, metal, 6, rock, 6, water_class, 0],
        forest,
        straggler_trees,
    );

    map.progress(85);
    map.log("Creating small grass tufts");
    map.scatter(
        &group([item(grass_short, 1, 2, 0, 1)]).overlapping(),
        avoid![water_class, 2, player, 13, dirt, 0],
        map.scale(13, 200),
    );

    map.progress(90);
    map.log("Creating large grass tufts");
    map.scatter(
        &group([item(grass_actor, 2, 4, 0, 1.8), item(grass_short, 3, 6, 1.2, 2.5)]).overlapping(),
        avoid![water_class, 3, player, 13, dirt, 1, forest, 0],
        map.scale(13, 200),
    );

    map.progress(95);
    map.log("Creating bushes");
    map.scatter(
        &group([item(bush_medium, 1, 2, 0, 2), item(bush_small, 2, 4, 0, 2)]).overlapping(),
        avoid![water_class, 1, player, 13, dirt, 1],
        map.scale(13, 200),
    );

    map.place_nomads(player, avoid![water_class, 4, forest, 1, metal, 4, rock, 4, food, 2]);
    map.set_sky("cirrus");
    // muddy brown
    map.set_water_color(0.753, 0.635, 0.345);
    // clear blue for blueness
    map.set_water_tint(0.161, 0.514, 0.635);
    map.set_water_murkiness(0.8);
    map.set_water_waviness(1);
    map.set_water_type("clap");
    map.set_fog_thickness(0.25);
    map.set_fog_factor(0.6);
    map.set_effect("hdr");
    map.set_saturation(0.44);
    map.set_bloom(0.3);
}
