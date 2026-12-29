//! Scythian Rivulet: Carpeted in snow, the land slumbers in repose, but this fragile peace is destined to be shattered - and not by
//! spring.
use super::common::*;

pub fn generate(map: &RandomMap) {
    let main_terrain = "alpine_snow_a";
    let tier1_terrain = "snow rough";
    let tier2_terrain = "snow_01";
    let tier3_terrain = "snow rocks";
    let forest_floor1 = "alpine_forrestfloor_snow";
    let forest_floor2 = "polar_snow_rocks";
    let cliff = mix!["alpine_cliff_a", "alpine_cliff_b"];
    let hill = "alpine_snow_glacial";
    let road = "new_alpine_citytile";
    let road_wild = "alpine_snow_rocky";
    let shore = "alpine_shore_rocks_icy";
    let water = "polar_ice_b";
    let tree_dead = "gaia/tree/dead";
    let oak = "gaia/tree/oak_dead";
    let pine = "gaia/tree/pine";
    let grapes = "gaia/fruit/grapes";
    let bush = "gaia/tree/bush_badlands";
    let deer = "gaia/fauna_deer";
    let rabbit = "gaia/fauna_rabbit";
    let wolf1 = "gaia/fauna_wolf";
    let wolf2 = "gaia/fauna_wolf_arctic";
    let hawk = "birds/buzzard";
    let fish = "gaia/fish/generic";
    let stone_large = "gaia/rock/alpine_large";
    let stone_small = "gaia/rock/alpine_small";
    let metal_large = "gaia/ore/alpine_large";
    let rock_large = "actor|geology/stone_granite_large.xml";
    let rock_medium = "actor|geology/stone_granite_med.xml";
    let bush_medium = "actor|props/flora/plant_desert_a.xml";
    let bush_small = "actor|props/flora/bush_desert_a.xml";
    let reeds = "actor|props/flora/reeds_pond_lush_a.xml";
    let outpost_palisade = "actor|props/structures/britons/outpost_palisade.xml";
    let workshop_chariot = "actor|props/structures/britons/workshop_chariot_01.xml";
    let forest1 = mix![grown(forest_floor2, tree_dead), grown(forest_floor2, oak), forest_floor2];
    let forest2 = mix![grown(forest_floor1, tree_dead), forest_floor1];
    let height_sea_ground = -2.0;
    let height_shore_lower = 0.7;
    let height_shore_upper = 1.0;
    let height_land = 2.0;
    let height_snowline = 12.0;
    let height_offset_large_bumps = 4.0;
    map.start(height_shore_upper, main_terrain);
    let player_count = map.player_count();
    let center = map.center();
    let player = map.new_class();
    let forest = map.new_class();
    let rock = map.new_class();
    let metal = map.new_class();
    let food = map.new_class();
    let base_resource = map.new_class();
    let hill_class = map.new_class();
    let dirt = map.new_class();
    let river = map.new_class();
    let water_class = map.new_class();
    let shallows_flora = map.new_class();
    let river_width = map.tiles(0.1);
    let start_angle = map.random.angle();
    let players = map.place_beside_river(start_angle, map.tiles(0.6));

    if !map.settings.nomad {
        for &position in &players.positions {
            map.mark_civic_centre(position, player);
        }
    }

    map.create_river(&River {
        start: vec2(center.x, map.size()).rotate_around(start_angle, center),
        end: vec2(center.x, 0).rotate_around(start_angle, center),
        width: river_width,
        fade: map.scale(3, 14),
        deviation: 6.0,
        bed: height_sea_ground,
        land: height_land,
        meander_short: 40.0,
        meander_long: 20.0,
        ..River::default()
    });
    map.progress(10);
    map.mark_heights(f64::NEG_INFINITY, height_shore_upper, Limits::Neither, river);
    map.progress(15);

    map.create_tributaries(
        &Tributaries {
            angle: start_angle + PI / 2.0,
            count: 4.0,
            width: 10.0,
            bed: height_sea_ground,
            heights: (f64::NEG_INFINITY, height_sea_ground),
            max_angle: PI / 5.0,
            class: water_class,
            shallows: None,
        },
        avoid![player, 4],
    );

    map.progress(25);

    map.place_bases(
        &players,
        &Base {
            constraint: avoid![water_class, 4],
            city: Some(City::new(road_wild, road)),
            animals: Some(Animals {
                count: Some((2.0, 3.0)),
                distance: 18.0,
                spread: (2.0, 4.0),
                ..Animals::new(deer)
            }),
            berries: Some(Berries {
                count: (3.0, 3.0),
                ..Berries::new(grapes)
            }),
            mines: Some(Mines::new([metal_large, stone_large])),
            trees: Some(Trees::new(tree_dead, 10)),
            decoration: Some(Decoration {
                distance: (10.0, 12.0),
                ..Decoration::new(bush_small)
            }),
            ..Base::new(player, base_resource)
        },
    );
    map.progress(30);
    map.log("Creating pools");
    map.create_areas(
        chain(1, map.scale(2, 5).floor(), map.scale(15, 60).floor(), 0.8),
        level(height_sea_ground, 3),
        avoid![player, 20],
        map.scale(6, 20),
    );

    map.progress(40);
    map.create_bumps(avoid![player, 2]);

    if map.random.coin() {
        map.create_hills(
            terrains![cliff, cliff, hill],
            avoid![player, 20, water_class, 1, hill_class, 15, river, 10],
            hill_class,
            map.scale(3, 15),
        );
    } else {
        map.create_mountains(
            cliff,
            avoid![player, 20, water_class, 1, hill_class, 15, river, 10],
            hill_class,
            map.scale(3, 15),
        );
    }

    map.log("Creating large bumps");
    map.create_areas(
        clump(map.scale(20, 50), 0.3, 0.06, f64::INFINITY),
        raise(height_offset_large_bumps, 3),
        avoid![player, 2],
        map.scale(100, 800),
    );

    map.create_bumps(avoid![player, 20]);
    map.mark_heights(f64::NEG_INFINITY, height_shore_upper, Limits::Neither, water_class);
    map.cover_heights(f64::NEG_INFINITY, height_shore_upper, Limits::Neither, water);
    map.cover_heights(height_shore_upper, height_shore_lower, Limits::Neither, shore);
    map.cover_heights(height_snowline, f64::INFINITY, Limits::Neither, main_terrain);
    map.progress(50);
    map.log("Creating dirt patches");
    map.create_layered_patches(
        [map.scale(3, 6), map.scale(5, 10), map.scale(8, 21)],
        terrains![
            mix![main_terrain, tier1_terrain],
            mix![tier1_terrain, tier2_terrain],
            mix![tier2_terrain, tier3_terrain]
        ],
        &[1.0, 1.0],
        avoid![hill_class, 2, dirt, 5, player, 12, water_class, 5, forest, 4],
        map.scale(25, 55),
        dirt,
    );

    let (forest_trees, straggler_trees) = map.tree_counts(200, 1200, 0.7);
    map.create_forests(
        Forest::new(forest_floor1, forest_floor2, forest_floor1, forest1, forest2),
        avoid![player, 20, water_class, 2, hill_class, 2, forest, 12],
        forest,
        forest_trees,
    );

    map.create_straggler_trees(
        &[tree_dead, oak, pine, bush],
        avoid![player, 17, water_class, 2, hill_class, 2, forest, 1, river, 4],
        forest,
        straggler_trees,
    );

    map.progress(55);
    map.log("Creating stone mines");
    // Allow mines on the bumps at the river
    map.create_mines(
        [
            vec![
                item(stone_small, 0, 2, 0, 4).turned(0, 2.0 * PI).apart(1),
                item(stone_large, 1, 1, 0, 4).turned(0, 2.0 * PI).apart(4),
            ],
            vec![item(stone_small, 2, 5, 1, 3)],
        ],
        avoid![forest, 4, water_class, 1, player, 20, rock, 15, hill_class, 1],
        rock,
    );

    map.log("Creating metal mines");
    map.create_mines(
        [vec![item(metal_large, 1, 1, 0, 4)]],
        avoid![forest, 4, water_class, 1, player, 20, metal, 15, rock, 5, hill_class, 1],
        metal,
    );

    map.progress(65);

    map.create_decoration(
        [
            (vec![item(rock_medium, 1, 3, 0, 1)], map.scale_area(16)),
            (
                vec![
                    item(bush_small, 1, 2, 0, 1),
                    item(bush_medium, 1, 3, 0, 2),
                    item(rock_large, 1, 2, 0, 1),
                ],
                map.scale(40, 360),
            ),
        ],
        avoid![water_class, 2, forest, 0, player, 20, hill_class, 1],
    );

    map.progress(70);

    map.create_food(
        [
            (vec![item(hawk, 1, 1, 0, 3)], map.scale(3, 10)),
            (vec![item(wolf1, 4, 6, 0, 4)], map.scale(3, 10)),
            (vec![item(wolf2, 4, 8, 0, 4)], map.scale(3, 10)),
            (vec![item(deer, 4, 6, 0, 2)], map.scale(5, 20)),
            (vec![item(rabbit, 1, 3, 4, 6)], map.scale(5, 20)),
        ],
        avoid![water_class, 3, player, 20, hill_class, 1, food, 10],
        None,
    );

    map.progress(75);

    map.create_food(
        [(vec![item(fish, 1, 2, 0, 2)], 12 * player_count)],
        avoid![player, 8, forest, 1, hill_class, 4] & stay![water_class, 2],
        food,
    );

    map.log("Creating shallow flora");
    map.scatter(
        &group([item(reeds, 6, 14, 1, 5)]).overlapping().marking(shallows_flora),
        height(-1, 0) & avoid![shallows_flora, 25],
        20.0 * map.scale(13, 200),
    );

    map.log("Creating gallic decoratives");
    map.create_decoration(
        [
            (vec![item(outpost_palisade, 1, 1, 0, 1)], map.scale(2, 7)),
            (vec![item(workshop_chariot, 1, 1, 0, 1)], map.scale(2, 7)),
        ],
        avoid![
            forest, 1, player, 20, base_resource, 5, hill_class, 4, food, 4, water_class, 5, rock, 9, metal, 9
        ],
    );

    map.place_nomads(
        player,
        avoid![forest, 1, metal, 4, rock, 4, hill_class, 4, food, 10, water_class, 5],
    );
    map.set_sky(map.random.pick(&["fog", "stormy", "sunset"]));
    map.set_sun_elevation(0.27);
    map.set_sun_rotation(map.random.angle());
    map.set_sun_color(0.746, 0.718, 0.539);
    map.set_water_color(0.292, 0.347, 0.691);
    map.set_water_tint(0.550, 0.543, 0.437);
    map.set_water_murkiness(0.83);
    map.set_water_type("clap");
    map.set_wind_angle(start_angle);
    map.set_fog_color(0.8, 0.76, 0.61);
    map.set_fog_thickness(2);
    map.set_fog_factor(1.2);
    map.set_effect("hdr");
    map.set_contrast(0.65);
    map.set_saturation(0.42);
    map.set_bloom(0.6);
}
