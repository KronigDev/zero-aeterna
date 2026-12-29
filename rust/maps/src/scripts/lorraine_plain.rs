//! Lorraine Plain: Players start in a nearly flat Gallic plain divided by a river and its tributaries.
use super::common::*;

pub fn generate(map: &RandomMap) {
    let primary = "temp_grass_long";
    let grass = mix!["temp_grass", "temp_grass", "temp_grass_d"];
    let grass_p_forest = "temp_plants_bog";
    let grass_d_forest = "temp_plants_bog";
    let grass_a = "temp_grass_plants";
    let grass_b = "temp_plants_bog";
    let grass_c = "temp_mud_a";
    let road = "temp_road";
    let road_wild = "temp_road_overgrown";
    let grass_patch_blend = "temp_grass_long_b";
    let grass_patch = mix!["temp_grass_d", "temp_grass_clovers"];
    let water = "temp_mud_a";
    let beech = "gaia/tree/euro_beech";
    let oak = "gaia/tree/oak";
    let berry_bush = "gaia/fruit/berry_01";
    let deer = "gaia/fauna_deer";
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
    let forest_b = mix![grown(grass_d_forest, beech), grass_d_forest];
    let forest_o = mix![grown(grass_p_forest, oak), grass_p_forest];
    let forest_r = mix![
        grown(grass_d_forest, beech),
        grass_d_forest,
        grown(grass_d_forest, oak),
        grass_d_forest,
        grass_d_forest,
        grass_d_forest
    ];

    let height_sea_ground = -4.0;
    let height_shallows = -2.0;
    let height_land = 3.0;
    let height_offset_bump = 2.0;
    map.start(height_land, primary);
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
    let shallow_width = map.scale(8, 12);
    let start_angle = map.random.angle();

    // PlayerTileClass marked below
    map.place_bases(
        &map.place_beside_river(start_angle + PI / 2.0, map.tiles(0.5)),
        &Base {
            class: None,
            defence: Defence::Towers,
            city: Some(City::new(road_wild, road).with(mark(player))),
            animals: Some(Animals::chicken()),
            berries: Some(Berries::new(berry_bush)),
            mines: Some(Mines::new([metal_large, stone_large])),
            trees: Some(Trees::new(oak, 3)),
            decoration: Some(Decoration::new(grass_short)),
            ..Base::new(base_resource, base_resource)
        },
    );
    map.progress(20);

    let river_positions = [vec2(1, center.y), vec2(map.size() - 1.0, center.y)]
        .iter()
        .map(|v| v.rotate_around(start_angle, center))
        .collect::<Vec<_>>();

    map.log("Creating the main river");
    map.create_area(
        path(
            river_positions[0],
            river_positions[1],
            map.scale(10, 20),
            0.5,
            map.scale(0.5, 2),
            0.1,
            0.01,
            0,
        ),
        level(height_sea_ground, 4),
        avoid![player, 4],
    );
    map.progress(25);
    map.log("Creating small puddles at the map border to ensure players being separated");
    for &river_position in &river_positions {
        map.create_area(
            clump(disk_area(map.scale(5, 10)), 0.95, 0.6, f64::INFINITY).at(river_position),
            level(height_sea_ground, 2),
            avoid![player, 8],
        );
    }
    map.progress(30);
    map.log("Creating the shallows of the main river");
    let mut i = 0.0;
    while i <= map.random.whole(3, map.scale(4, 6)) {
        let location = map.tiles(map.random.float(0.15, 0.85));
        map.create_passage(&Passage {
            start: vec2(location, map.size()).rotate_around(start_angle, center),
            end: vec2(location, 0).rotate_around(start_angle, center),
            start_width: shallow_width,
            end_width: shallow_width,
            smooth_width: 2.0,
            start_height: Some(height_shallows),
            end_height: Some(height_shallows),
            constraint: height(f64::NEG_INFINITY, height_shallows),
            class: Some(shallow),
            ..Passage::default()
        });
        i += 1.0;
    }
    map.progress(35);

    map.create_tributaries(
        &Tributaries {
            angle: start_angle,
            count: map.random.whole(9, map.scale(13, 21)),
            width: map.scale(10, 20),
            bed: height_sea_ground,
            heights: (-6.0, -1.5),
            max_angle: PI / 5.0,
            class: water_class,
            shallows: Some(shallow),
        },
        avoid![player, 3, base_resource, 4],
    );

    map.progress(40);
    map.cover_heights(-5, 1, Limits::Lowest, water);
    map.cover_heights(1, 2, Limits::Lowest, forest_r);
    map.mark_heights(-6, 0.5, Limits::Lowest, water_class);
    map.progress(50);
    map.log("Creating bumps");
    map.create_areas(
        clump(map.scale(20, 50), 0.3, 0.06, f64::INFINITY),
        raise(height_offset_bump, 2),
        avoid![water_class, 2, player, 15],
        map.scale(100, 200),
    );
    map.progress(55);
    let (forest_trees, straggler_trees) = map.tree_counts(500, 2500, 0.7);
    map.create_forests(
        Forest::new(grass, grass_d_forest, grass_p_forest, forest_b, forest_o),
        avoid![player, 15, water_class, 3, forest, 16, hill, 1],
        forest,
        forest_trees,
    );
    map.progress(70);
    map.log("Creating dirt patches");
    for size in [map.scale(3, 6), map.scale(5, 10), map.scale(8, 21)] {
        map.create_areas(
            chain(1, map.scale(3, 5).floor(), size, 0.5),
            (
                layered(terrains![mix![grass, grass_a], grass_b, mix![grass_b, grass_c]], &[1.0, 1.0]),
                mark(dirt),
            ),
            avoid![water_class, 1, forest, 0, hill, 0, dirt, 5, player, 6],
            map.scale(15, 45),
        );
    }

    map.log("Creating grass patches");
    for size in [map.scale(2, 4), map.scale(3, 7), map.scale(5, 15)] {
        map.create_areas(
            chain(1, map.scale(3, 5).floor(), size, 0.5),
            layered(terrains![grass_patch_blend, grass_patch], &[1.0]),
            avoid![water_class, 1, forest, 0, hill, 0, dirt, 5, player, 6],
            map.scale(15, 45),
        );
    }
    map.progress(80);
    map.log("Creating stone mines");
    map.scatter(
        &group([
            item(stone_small, 0, 2, 0, 4).turned(0, 2.0 * PI).apart(1),
            item(stone_large, 1, 1, 0, 4).turned(0, 2.0 * PI).apart(4),
        ])
        .marking(rock),
        avoid![water_class, 0, forest, 1, player, 15, rock, 10, hill, 1],
        map.scale(4, 16),
    );
    map.log("Creating small stone quarries");
    map.scatter(
        &group([item(stone_small, 2, 5, 1, 3)]).marking(rock),
        avoid![water_class, 0, forest, 1, player, 15, rock, 10, hill, 1],
        map.scale(4, 16),
    );
    map.log("Creating metal mines");
    map.scatter(
        &group([item(metal_large, 1, 1, 0, 4)]).marking(metal),
        avoid![water_class, 0, forest, 1, player, 15, metal, 10, rock, 5, hill, 1],
        map.scale(4, 16),
    );

    map.progress(86);
    map.log("Creating small decorative rocks");
    map.scatter(
        &group([item(rock_medium, 1, 3, 0, 1)]),
        avoid![water_class, 0, forest, 0, player, 0, hill, 0],
        map.scale(16, 262),
    );
    map.log("Creating large decorative rocks");
    map.scatter(
        &group([item(rock_large, 1, 2, 0, 1), item(rock_medium, 1, 3, 0, 2)]),
        avoid![water_class, 0, forest, 0, player, 0, hill, 0],
        map.scale(8, 131),
    );
    map.log("Creating deer");
    map.scatter(
        &group([item(deer, 5, 7, 0, 4)]).marking(food),
        avoid![water_class, 0, forest, 0, player, 15, hill, 1, food, 20],
        3 * player_count,
    );
    map.log("Creating rabbits");
    map.scatter(
        &group([item(rabbit, 2, 3, 0, 2)]).marking(food),
        avoid![water_class, 0, forest, 0, player, 15, hill, 1, food, 20],
        3 * player_count,
    );
    map.log("Creating berry bush");
    map.scatter(
        &group([item(berry_bush, 5, 7, 0, 4)]).marking(food),
        avoid![water_class, 3, forest, 0, player, 15, hill, 1, food, 10],
        map.random.whole(1, 4) * player_count as f64 + 2.0,
    );

    map.create_straggler_trees(
        &[oak, beech],
        avoid![water_class, 1, forest, 7, hill, 1, player, 5, metal, 6, rock, 6],
        forest,
        straggler_trees,
    );

    map.log("Creating small grass tufts");
    map.scatter(
        &group([item(grass_short, 1, 2, 0, 1).turned(-PI / 8.0, PI / 8.0)]).overlapping(),
        avoid![water_class, 2, hill, 2, player, 2, dirt, 0],
        map.scale(13, 200),
    );
    map.log("Creating large grass tufts");
    map.scatter(
        &group([
            item(grass_actor, 2, 4, 0, 1.8).turned(-PI / 8.0, PI / 8.0),
            item(grass_short, 3, 6, 1.2, 2.5).turned(-PI / 8.0, PI / 8.0),
        ])
        .overlapping(),
        avoid![water_class, 3, hill, 2, player, 2, dirt, 1, forest, 0],
        map.scale(13, 200),
    );
    map.log("Creating bushes");
    map.scatter(
        &group([item(bush_medium, 1, 2, 0, 2), item(bush_small, 2, 4, 0, 2)]).overlapping(),
        avoid![water_class, 1, hill, 1, player, 1, dirt, 1],
        map.scale(13, 200),
    );
    map.log("Creating shallow flora");
    map.scatter(
        &group([item(lillies, 1, 2, 0, 2), item(reeds, 2, 4, 0, 2)]).overlapping(),
        stay![shallow, 1],
        60.0 * map.scale(13, 200),
    );
    map.place_nomads(player, avoid![water_class, 4, forest, 1, metal, 4, rock, 4, hill, 4, food, 2]);
    map.set_sky("cirrus");
    map.set_water_color(0.1, 0.212, 0.422);
    map.set_water_tint(0.3, 0.1, 0.949);
    map.set_water_waviness(3);
    map.set_water_type("lake");
    map.set_water_murkiness(0.80);
}
