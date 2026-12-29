//! Extinct Volcano: A once fertile valley, desolated by the eruption of the long-dormant volcano in the heart of the region.
use super::common::*;

pub fn generate(map: &RandomMap) {
    let hill_dark = "cliff volcanic light";
    let hill_medium1 = "ocean_rock_a";
    let hill_medium2 = "ocean_rock_b";
    let hill_very_dark = mix!["cliff volcanic coarse", "cave_walls"];
    let road = "road1";
    let road_wild = "road1";
    let forest_floor1 = hill_medium1;
    let forest_floor2 = hill_medium2;
    let grass_a = "cliff volcanic light";
    let grass_b = "ocean_rock_a";
    let grass_patch_blend = "temp_grass_long_b";
    let grass_patch = mix!["temp_grass_d", "temp_grass_clovers"];
    let shore_blend = "cliff volcanic light";
    let shore = "ocean_rock_a";
    let water = "ocean_rock_b";
    let tree = "gaia/tree/dead";
    let tree2 = "gaia/tree/euro_beech";
    let tree3 = "gaia/tree/oak";
    let tree4 = "gaia/tree/oak_dead";
    let bush = "gaia/tree/bush_temperate";
    let fruit_bush = "gaia/fruit/berry_01";
    let rabbit = "gaia/fauna_rabbit";
    let goat = "gaia/fauna_goat";
    let bear = "gaia/fauna_bear_brown";
    let stone_large = "gaia/rock/temperate_large";
    let stone_small = "gaia/rock/temperate_small";
    let metal_large = "gaia/ore/temperate_large";
    let tower = "structures/palisades_fort";
    let rock_large = "actor|geology/stone_granite_med.xml";
    let rock_medium = "actor|geology/stone_granite_med.xml";
    let bush_medium = "actor|props/flora/bush_tempe_me.xml";
    let bush_small = "actor|props/flora/bush_tempe_sm.xml";
    let grass = "actor|props/flora/grass_soft_large_tall.xml";
    let grass_short = "actor|props/flora/grass_soft_large.xml";
    let rain = "actor|particle/rain_shower.xml";
    let forest_d = mix![grown(forest_floor1, tree), grown(forest_floor2, tree2), forest_floor1];
    let forest_p = mix![grown(forest_floor1, tree3), grown(forest_floor2, tree4), forest_floor1];
    let height_sea_ground = -4.0;
    let height_land = 1.0;
    let height_hill = 18.0;
    let height_player_hill = 25.0;
    map.start(height_land, hill_medium1);
    let player_count = map.player_count();
    let center = map.center();
    let player = map.new_class();
    let hill = map.new_class();
    let food = map.new_class();
    let forest = map.new_class();
    let water_class = map.new_class();
    let dirt = map.new_class();
    let grass_class = map.new_class();
    let rock = map.new_class();
    let metal = map.new_class();
    let base_resource = map.new_class();
    let bumps = map.new_class();
    let tower_class = map.new_class();
    let rain_class = map.new_class();
    let player_mountain_size = map.base_radius();
    let players = map.place_by_pattern(map.tiles(0.35), map.tiles(0.1), map.random.angle());
    map.log("Creating CC mountains");
    if !map.settings.nomad {
        for &position in &players.positions {
            // This one consists of many bumps, creating an omnidirectional ramp
            map.create_mountain(
                &Mountain {
                    height: height_player_hill,
                    min_radius: player_mountain_size,
                    max_radius: player_mountain_size,
                    circles: map.scale(4, 10).floor(),
                    terrain: Some(hill_dark.into()),
                    class: player,
                    reach: 14.0,
                    first: Vec::new(),
                },
                &ANYWHERE,
                position,
            );

            // Flatten the initial CC area
            map.create_area(
                clump(disk_area(player_mountain_size), 0.95, 0.6, f64::INFINITY).at(position),
                (
                    layered(terrains![hill_very_dark, hill_medium1], &[player_mountain_size]),
                    level(height_player_hill, player_mountain_size),
                    mark(player),
                ),
                ANYWHERE,
            );
        }
    }

    map.progress(8);

    // PlayerTileClass already marked above
    // No decoratives
    map.place_bases(
        &players,
        &Base {
            class: None,
            defence: Defence::Towers,
            city: Some(City::new(road_wild, road)),
            animals: Some(Animals::chicken()),
            berries: Some(Berries::new(fruit_bush)),
            mines: Some(Mines::new([metal_large, stone_large])),
            trees: Some(Trees::usual(tree2)),
            ..Base::new(base_resource, base_resource)
        },
    );
    map.progress(15);
    map.create_volcano(center, hill, hill_very_dark, None, false, Rise::Fixed);
    map.progress(20);
    map.log("Creating lakes");
    map.create_areas(
        chain(5, 6, map.scale(10, 14).floor(), 0.1),
        (
            layered(terrains![shore_blend, shore, water], &[1.0, 1.0]),
            level(height_sea_ground, 3),
            mark(water_class),
        ),
        avoid![player, 0, hill, 2, water_class, 12],
        round(map.scale(6, 12)),
    );
    map.progress(25);

    map.create_shaped_bumps(
        avoid![player, 0, hill, 0],
        map.scale(50, 300),
        Shape {
            min_radius: Some(1.0),
            max_radius: Some(10.0),
            circles: Some(3.0),
        },
        0.0,
        map.scale(4, 10),
    );
    map.mark_heights(10, 100, Limits::Neither, bumps);
    map.progress(30);
    map.log("Creating hills");
    map.create_areas(
        clump(map.scale(20, 150), 0.2, 0.1, f64::INFINITY),
        (
            layered(terrains![hill_dark, hill_dark, hill_dark], &[2.0, 2.0]),
            level(height_hill, 2),
            mark(hill),
        ),
        avoid![player, 0, hill, 15, water_class, 2, base_resource, 2],
        map.scale(2, 8) * player_count as f64,
    );
    map.progress(35);
    map.log("Creating forests");
    let (forest_trees, straggler_trees) = map.tree_counts(1200, 3000, 0.7);
    let kinds = [
        terrains![mix![grass_b, grass_a, forest_d], mix![grass_b, forest_d]],
        terrains![mix![grass_b, grass_a, forest_p], mix![grass_b, forest_p]],
    ];
    let size = forest_trees / (map.scale(4, 12) * player_count as f64);
    let num = (size / kinds.len() as f64).floor();
    for &kind in &kinds {
        map.create_areas(
            clump(forest_trees / num, 0.1, 0.1, f64::INFINITY),
            (layered(kind, &[2.0]), mark(forest)),
            avoid![player, 4, forest, 10, hill, 0, water_class, 2],
            num,
        );
    }
    map.progress(40);
    map.log("Creating hill patches");
    for patch_size in [map.scale(3, 48), map.scale(5, 84), map.scale(8, 128)] {
        for kind in [
            terrains![hill_medium1, hill_dark],
            terrains![hill_dark, hill_medium2],
            terrains![hill_medium1, hill_medium2],
        ] {
            map.create_areas(
                clump(patch_size, 0.3, 0.06, 0.5),
                (layered(kind, &[1.0]), mark(grass_class)),
                avoid![water_class, 3, forest, 0, hill, 0, bumps, 0, player, 0],
                map.scale(20, 80),
            );
        }
    }
    map.progress(45);
    map.log("Creating grass patches");
    map.create_layered_patches(
        [map.scale(2, 4), map.scale(3, 7), map.scale(5, 15)],
        terrains![grass_patch_blend, grass_patch],
        &[1.0],
        avoid![water_class, 1, forest, 0, hill, 0, grass_class, 5, bumps, 0, player, 0],
        map.scale(3, 8),
        dirt,
    );
    map.progress(50);
    map.log("Creating stone mines");
    map.scatter(
        &group([item(stone_small, 0, 2, 0, 4), item(stone_large, 1, 1, 0, 4)]).marking(rock),
        stay![bumps, 1] & avoid![water_class, 3, forest, 1, player, 0, rock, 15, hill, 0],
        100,
    );
    map.progress(55);
    map.log("Creating small stone quarries");
    map.scatter(
        &group([item(stone_small, 2, 5, 1, 3)]).marking(rock),
        stay![bumps, 1] & avoid![water_class, 3, forest, 1, player, 0, rock, 15, hill, 0],
        100,
    );
    map.progress(60);
    map.log("Creating metal mines");
    map.scatter(
        &group([item(metal_large, 1, 1, 0, 4)]).marking(metal),
        stay![bumps, 1] & avoid![water_class, 3, forest, 1, player, 0, metal, 15, rock, 10, hill, 0],
        100,
    );
    map.progress(65);

    if !map.settings.nomad {
        map.log("Creating towers");
        map.scatter(
            &group([item(tower, 1, 1, 0, 4)]).marking(tower_class),
            stay![bumps, 3] & avoid![metal, 5, rock, 5, hill, 0, tower_class, 60, player, 10, forest, 2],
            500,
        );
    }
    map.progress(67);

    map.create_decoration(
        [
            (vec![item(grass_short, 1, 2, 0, 1)], map.scale_area(15)),
            (
                vec![item(grass, 2, 4, 0, 1.8), item(grass_short, 3, 6, 1.2, 2.5)],
                map.scale_area(15),
            ),
            (
                vec![item(bush_medium, 1, 2, 0, 2), item(bush_small, 2, 4, 0, 2)],
                map.scale_area(15),
            ),
        ],
        stay![grass_class, 0] & avoid![water_class, 0, forest, 0, player, 0, hill, 0],
    );
    map.progress(70);

    map.create_decoration(
        [
            (vec![item(rock_medium, 1, 3, 0, 1)], map.scale(15, 250)),
            (
                vec![item(rock_large, 1, 2, 0, 1), item(rock_medium, 1, 3, 0, 2)],
                map.scale(15, 150),
            ),
        ],
        avoid![water_class, 0, forest, 0, player, 0, hill, 0],
    );
    map.progress(75);

    map.create_food(
        [
            (vec![item(rabbit, 5, 7, 2, 4)], map.scale(1, 6) * player_count as f64),
            (vec![item(goat, 3, 5, 2, 4)], map.scale(3, 10) * player_count as f64),
        ],
        avoid![water_class, 1, forest, 0, player, 0, hill, 1, food, 20],
        food,
    );
    map.progress(78);

    map.create_food(
        [(vec![item(bear, 1, 1, 0, 2)], 3 * player_count)],
        avoid![water_class, 1, forest, 0, player, 0, hill, 1, food, 20] & stay![forest, 2],
        food,
    );
    map.progress(81);

    map.create_food(
        [(vec![item(fruit_bush, 1, 2, 0, 4)], 3 * player_count)],
        stay![grass_class, 1] & avoid![water_class, 1, forest, 0, player, 0, hill, 1, food, 10],
        food,
    );
    map.progress(85);

    map.create_straggler_trees(
        &[tree, tree2, tree3, tree4, bush],
        stay![grass_class, 1] & avoid![water_class, 5, forest, 1, hill, 1, player, 0, metal, 4, rock, 4],
        forest,
        straggler_trees,
    );

    map.progress(90);
    map.log("Creating straggler bushes");
    map.scatter(
        &group([item(bush, 1, 3, 0, 3)]).marking(forest),
        stay![grass_class, 3] & avoid![water_class, 1, forest, 1, player, 0, metal, 4, rock, 4],
        straggler_trees,
    );
    map.progress(95);
    map.log("Creating rain drops");
    map.scatter(
        &group([item(rain, 2, 2, 1, 4)]).marking(rain_class),
        avoid![rain_class, 5],
        map.scale(80, 250),
    );
    map.progress(98);
    map.place_nomads(
        player,
        avoid![water_class, 4, hill, 4, forest, 1, metal, 4, rock, 4, hill, 4, food, 2],
    );
    map.set_sky("rain");
    map.set_water_type("lake");
    map.set_water_waviness(2);
    map.set_water_color(0.1, 0.13, 0.15);
    map.set_water_tint(0.058, 0.05, 0.035);
    map.set_water_murkiness(0.9);
    map.set_effect("hdr");
}
