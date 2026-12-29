//! Phoenician Levant: Players start in the eastern part of the map while a great sea is located to the west.
use super::common::*;

pub fn generate(map: &RandomMap) {
    let city = "medit_city_pavement";
    let city_plaza = "medit_city_pavement";
    let hill = mix![
        "medit_dirt", "medit_dirt_b", "medit_dirt_c", "medit_rocks_grass", "medit_rocks_grass"
    ];
    let main_dirt = "medit_dirt";
    let cliff = "medit_cliff_aegean";
    let forest_floor = "medit_rocks_shrubs";
    let grass = "medit_rocks_grass";
    let rocks_shrubs = "medit_rocks_shrubs";
    let rocks_grass = "medit_rocks_grass";
    let dirt = "medit_dirt_b";
    let dirt_b = "medit_dirt_c";
    let shore = "medit_sand";
    let water = "medit_sand_wet";
    let grape_bush = "gaia/fruit/grapes";
    let deer = "gaia/fauna_deer";
    let fish = "gaia/fish/generic";
    let sheep = "gaia/fauna_sheep";
    let goat = "gaia/fauna_goat";
    let stone_large = "gaia/rock/mediterranean_large";
    let stone_small = "gaia/rock/mediterranean_small";
    let metal_large = "gaia/ore/mediterranean_large";
    let date_palm = "gaia/tree/cretan_date_palm_short";
    let s_date_palm = "gaia/tree/cretan_date_palm_tall";
    let carob = "gaia/tree/carob";
    let fan_palm = "gaia/tree/medit_fan_palm";
    let poplar = "gaia/tree/poplar_lombardy";
    let cypress = "gaia/tree/cypress";
    let bush1 = "actor|props/flora/bush_medit_sm.xml";
    let bush2 = "actor|props/flora/bush_medit_me.xml";
    let bush3 = "actor|props/flora/bush_medit_la.xml";
    let bush4 = "actor|props/flora/bush_medit_me.xml";
    let decorative_rock = "actor|geology/stone_granite_med.xml";

    let forest = mix![
        grown(forest_floor, date_palm),
        grown(forest_floor, s_date_palm),
        grown(forest_floor, carob),
        forest_floor,
        forest_floor
    ];

    let height_sea_ground = -3.0;
    let height_shore = -1.5;
    let height_land = 1.0;
    let height_island = 6.0;
    let height_hill = 15.0;
    let height_offset_bump = 2.0;
    map.start(height_land, hill);
    let player_count = map.player_count();
    let center = map.center();
    let player = map.new_class();
    let forest_class = map.new_class();
    let water_class = map.new_class();
    let dirt_class = map.new_class();
    let rock = map.new_class();
    let metal = map.new_class();
    let food = map.new_class();
    let base_resource = map.new_class();
    let grass_class = map.new_class();
    let hill_class = map.new_class();
    let island = map.new_class();
    let start_angle = map.random.whole(0, 3) * PI / 2.0;

    map.place_bases(
        &Placement::new(
            map.players_by_team(),
            map.places_on_lines(PI / 2.0, vec2(map.tiles(0.76), center.y), map.tiles(0.2))
                .iter()
                .map(|pos| pos.rotate_around(start_angle, center))
                .collect::<Vec<_>>(),
        ),
        &Base {
            city: Some(City::new(city_plaza, city)),
            animals: Some(Animals::chicken()),
            berries: Some(Berries::new(grape_bush)),
            mines: Some(Mines::new([metal_large, stone_large])),
            trees: Some(Trees::new(carob, 2)),
            decoration: Some(Decoration::new(bush1)),
            ..Base::new(player, base_resource)
        },
    );
    map.progress(30);

    map.create_river(&River {
        parallel: true,
        start: vec2(0, map.size()).rotate_around(start_angle, center),
        end: vec2(0, 0).rotate_around(start_angle, center),
        width: map.size(),
        fade: map.scale(6, 25),
        bed: height_sea_ground,
        land: height_land,
        meander_short: 20.0,
        ..River::default()
    });
    map.progress(40);
    map.mark_heights(f64::NEG_INFINITY, height_land, Limits::Neither, water_class);
    map.cover_heights(f64::NEG_INFINITY, height_shore, Limits::Neither, water);
    map.cover_heights(height_shore, height_land, Limits::Neither, shore);
    map.log("Creating bumps");
    map.create_areas(
        clump(map.scale(20, 50), 0.3, 0.06, f64::INFINITY),
        raise(height_offset_bump, 2),
        avoid![water_class, 2, player, 20],
        map.scale(100, 200),
    );

    map.log("Creating hills");
    map.create_areas(
        chain(1, map.scale(4, 6).floor(), map.scale(16, 40).floor(), 0.5),
        (layered(terrains![cliff, hill], &[2.0]), level(height_hill, 2), mark(hill_class)),
        avoid![player, 20, forest_class, 1, hill_class, 15, water_class, 0],
        map.scale(1, 4) * player_count as f64 * 3.0,
    );

    map.log("Creating forests");
    let (forest_trees, straggler_trees) = map.tree_counts(500, 2500, 0.5);
    let num = map.scale(10, 42);
    map.create_areas(
        chain(1, map.scale(3, 5).floor(), forest_trees / (num * map.scale(2, 5).floor()), 0.5),
        (cover(mix![forest_floor, forest]), mark(forest_class)),
        avoid![player, 20, forest_class, 10, water_class, 1, hill_class, 1, base_resource, 3],
        (num, 50),
    );
    map.progress(50);
    map.log("Creating grass patches");
    for size in [map.scale(3, 6), map.scale(5, 10), map.scale(8, 21)] {
        map.create_areas(
            chain(1, map.scale(3, 5).floor(), size, 0.5),
            (
                layered(
                    terrains![mix![grass, rocks_shrubs], mix![rocks_shrubs, rocks_grass], mix![rocks_grass, grass]],
                    &[1.0, 1.0],
                ),
                mark(dirt_class),
            ),
            avoid![
                forest_class, 0, grass_class, 5, player, 10, water_class, 4, dirt_class, 5, hill_class, 1
            ],
            map.scale(15, 45),
        );
    }
    map.progress(55);
    map.log("Creating dirt patches");
    for size in [map.scale(3, 6), map.scale(5, 10), map.scale(8, 21)] {
        map.create_areas(
            chain(1, map.scale(3, 5).floor(), size, 0.5),
            (
                layered(
                    terrains![mix![dirt, dirt_b], mix![dirt, main_dirt], mix![dirt_b, main_dirt]],
                    &[1.0, 1.0],
                ),
                mark(dirt_class),
            ),
            avoid![
                forest_class, 0, dirt_class, 5, player, 10, water_class, 4, grass_class, 5, hill_class, 1
            ],
            map.scale(15, 45),
        );
    }
    map.progress(60);
    map.log("Creating cyprus");
    map.create_areas(
        clump(disk_area(map.tiles(0.08)), 0.2, 0.1, 0.01),
        (
            layered(terrains![shore, hill], &[12.0]),
            level(height_island, 8),
            mark(island),
            unmark(water_class),
        ),
        stay![water_class, 8],
        (1, 100),
    );

    map.log("Creating cyprus mines");
    let mines = [
        group([
            item(stone_small, 0, 2, 0, 4).turned(0, 2.0 * PI).apart(1),
            item(stone_large, 1, 1, 0, 4).turned(0, 2.0 * PI).apart(4),
        ])
        .marking(rock),
        group([item(metal_large, 1, 1, 0, 4)]).marking(metal),
        group([item(stone_small, 2, 5, 1, 3)]).marking(rock),
    ];
    for mine in &mines {
        map.place_groups(
            mine,
            stay![island, 9] & avoid![forest_class, 1, rock, 8, metal, 8],
            map.scale(4, 16),
        );
    }

    map.log("Creating stone mines");
    map.scatter(
        &group([
            item(stone_small, 0, 2, 0, 4).turned(0, 2.0 * PI).apart(1),
            item(stone_large, 1, 1, 0, 4).turned(0, 2.0 * PI).apart(4),
        ])
        .marking(rock),
        avoid![forest_class, 1, player, 20, rock, 10, water_class, 3, hill_class, 1],
        map.scale(4, 16),
    );

    map.log("Creating small stone quarries");
    map.scatter(
        &group([item(stone_small, 2, 5, 1, 3)]).marking(rock),
        avoid![forest_class, 1, player, 20, rock, 10, water_class, 3, hill_class, 1],
        map.scale(4, 16),
    );

    map.log("Creating metal mines");
    map.scatter(
        &group([item(metal_large, 1, 1, 0, 4)]).marking(metal),
        avoid![forest_class, 1, player, 20, metal, 10, rock, 5, water_class, 3, hill_class, 1],
        map.scale(4, 16),
    );

    map.progress(65);
    map.log("Creating small decorative rocks");
    map.scatter(
        &group([item(decorative_rock, 1, 3, 0, 1)]),
        avoid![water_class, 1, forest_class, 0, player, 0, hill_class, 1],
        map.scale(16, 262),
    );
    map.log("Creating shrubs");
    map.scatter(
        &group([
            item(bush2, 1, 2, 0, 1),
            item(bush1, 1, 3, 0, 2),
            item(bush4, 1, 2, 0, 1),
            item(bush3, 1, 3, 0, 2),
        ]),
        avoid![water_class, 3, player, 0, hill_class, 1],
        map.scale(40, 360),
    );
    map.progress(70);
    map.log("Creating fish");
    map.scatter(
        &group([item(fish, 1, 3, 2, 6)]).marking(food),
        avoid![island, 2, food, 10] & stay![water_class, 5],
        20.0 * map.scale(15, 20),
    );
    map.log("Creating sheeps");
    map.scatter(
        &group([item(sheep, 5, 7, 0, 4)]).marking(food),
        avoid![forest_class, 0, player, 7, water_class, 3, food, 10, hill_class, 1],
        map.scale(5, 20),
    );

    map.log("Creating goats");
    map.scatter(
        &group([item(goat, 2, 4, 0, 3)]).marking(food),
        avoid![forest_class, 0, player, 7, water_class, 3, food, 10, hill_class, 1],
        map.scale(5, 20),
    );

    map.log("Creating deers");
    map.scatter(
        &group([item(deer, 2, 4, 0, 2)]).marking(food),
        avoid![forest_class, 0, player, 7, water_class, 3, food, 10, hill_class, 1],
        map.scale(5, 20),
    );

    map.log("Creating grape bushes");
    map.scatter(
        &group([item(grape_bush, 5, 7, 0, 4)]).marking(food),
        avoid![water_class, 3, forest_class, 0, player, 15, hill_class, 1, food, 7],
        map.random.whole(1, 4) * player_count as f64 + 2.0,
    );
    map.progress(90);

    let straggler_tree_config = [
        (1.0, avoid![forest_class, 0, water_class, 4, player, 8, metal, 6, hill_class, 1]),
        (3.0, stay![island, 9] & avoid![rock, 4, metal, 4]),
    ];

    for (amount, constraint) in straggler_tree_config {
        map.create_straggler_trees(
            &[date_palm, s_date_palm, carob, fan_palm, poplar, cypress],
            constraint,
            forest_class,
            amount * straggler_trees,
        );
    }

    map.set_sky("sunny");
    map.set_sun_color(0.917, 0.828, 0.734);
    map.set_water_color(0.263, 0.314, 0.631);
    map.set_water_tint(0.133, 0.725, 0.855);
    map.set_water_waviness(2);
    map.set_water_type("ocean");
    map.set_water_murkiness(0.8);
    map.set_ambient_color(0.447059, 0.509804, 0.54902);
    map.set_sun_elevation(0.671884);
    map.set_sun_rotation(-0.582913);
    map.set_fog_factor(0.2);
    map.set_fog_thickness(0.15);
    map.set_fog_color(0.8, 0.7, 0.6);
    map.set_effect("hdr");
    map.set_contrast(0.53);
    map.set_saturation(0.47);
    map.set_bloom(0.52);
    map.place_nomads(
        player,
        avoid![water_class, 4, forest_class, 1, metal, 4, rock, 4, hill_class, 4, food, 2],
    );
}
