//! Aegean Sea: Players start on two sides of a sea with scattered islands.
use super::common::*;

pub fn generate(map: &RandomMap) {
    let city = "medit_city_pavement";
    let city_plaza = "medit_city_pavement";
    let hill = mix![
        "medit_grass_shrubs",
        "medit_rocks_grass_shrubs",
        "medit_rocks_shrubs",
        "medit_rocks_grass",
        "medit_shrubs"
    ];
    let main_dirt = "medit_dirt";
    let cliff = "medit_cliff_aegean";
    let forest_floor = "medit_grass_shrubs";
    let grass = "medit_grass_field";
    let grass_sand50 = "medit_grass_field_a";
    let grass_sand25 = "medit_grass_field_b";
    let dirt = "medit_dirt_b";
    let dirt2 = "medit_rocks_grass";
    let dirt3 = "medit_rocks_shrubs";
    let dirt_cracks = "medit_dirt_c";
    let shore_upper = "medit_sand";
    let shore_lower = "medit_sand_wet";
    let corals_upper = "medit_sea_coral_plants";
    let corals_lower = "medit_sea_coral_deep";
    let sea_depths = "medit_sea_depths";
    let berry_bush = "gaia/fruit/berry_01";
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
        forest_floor,
        grown(forest_floor, carob),
        grown(forest_floor, date_palm),
        grown(forest_floor, s_date_palm),
        forest_floor
    ];

    let height_sea_ground = -3.0;
    let height_sea_bump = -2.5;
    let height_corrals_lower = -2.0;
    let height_corrals_upper = -1.5;
    let height_shore = 1.0;
    let height_land = 2.0;
    let height_island = 6.0;
    map.start_tile_centered(height_shore, hill);
    let player_count = map.player_count();
    let center = map.center();
    let player = map.new_class();
    let forest_class = map.new_class();
    let water = map.new_class();
    let dirt_class = map.new_class();
    let rock = map.new_class();
    let metal = map.new_class();
    let food = map.new_class();
    let base_resource = map.new_class();
    let grass_class = map.new_class();
    let hill_class = map.new_class();
    let island = map.new_class();
    let start_angle = map.random.angle();

    map.place_bases(
        &map.place_beside_river(start_angle, map.tiles(0.6)),
        &Base {
            city: Some(City::new(city_plaza, city)),
            animals: Some(Animals::chicken()),
            berries: Some(Berries::new(berry_bush)),
            mines: Some(Mines::new([metal_large, stone_large])),
            trees: Some(Trees::new(carob, 2)),
            decoration: Some(Decoration::new(bush1)),
            ..Base::new(player, base_resource)
        },
    );
    map.progress(30);

    map.create_river(&River {
        start: vec2(center.x, map.size()).rotate_around(start_angle, center),
        end: vec2(center.x, 0).rotate_around(start_angle, center),
        width: map.tiles(0.35),
        fade: map.scale(6, 25),
        bed: height_sea_ground,
        land: height_land,
        meander_short: 20.0,
        ..River::default()
    });

    map.mark_heights(f64::NEG_INFINITY, 0.7, Limits::Neither, water);
    map.cover_heights(f64::NEG_INFINITY, height_shore, Limits::Neither, shore_lower);
    map.cover_heights(height_shore, height_land, Limits::Neither, shore_upper);
    map.progress(40);
    map.create_bumps(avoid![water, 2, player, 20]);
    let (forest_trees, straggler_trees) = map.tree_counts(500, 3000, 0.7);
    map.create_forests(
        Forest::new(forest_floor, forest_floor, forest_floor, forest, forest),
        avoid![player, 20, forest_class, 17, water, 2, base_resource, 3],
        forest_class,
        forest_trees,
    );

    map.progress(50);

    if map.random.coin() {
        map.create_hills(
            terrains![grass, cliff, hill],
            avoid![player, 20, forest_class, 1, hill_class, 15, water, 3],
            hill_class,
            map.scale(3, 15),
        );
    } else {
        map.create_mountains(
            cliff,
            avoid![player, 20, forest_class, 1, hill_class, 15, water, 3],
            hill_class,
            map.scale(3, 15),
        );
    }

    map.log("Creating grass patches");
    map.create_layered_patches(
        [map.scale(3, 6), map.scale(5, 10), map.scale(8, 21)],
        terrains![
            mix![grass, grass_sand50],
            mix![grass_sand50, grass_sand25],
            mix![grass_sand25, grass]
        ],
        &[1.0, 1.0],
        avoid![forest_class, 0, grass_class, 2, player, 10, water, 2, dirt_class, 2, hill_class, 1],
        map.scale(15, 45),
        dirt_class,
    );

    map.progress(55);
    map.log("Creating dirt patches");
    map.create_layered_patches(
        [map.scale(3, 6), map.scale(5, 10), map.scale(8, 21)],
        terrains![dirt3, dirt2, mix![dirt, main_dirt], mix![dirt_cracks, main_dirt]],
        &[1.0, 1.0, 1.0],
        avoid![forest_class, 0, dirt_class, 2, player, 10, water, 2, grass_class, 2, hill_class, 1],
        map.scale(15, 45),
        dirt_class,
    );

    map.progress(60);
    map.log("Creating undersea bumps");
    map.create_areas(
        chain(1, map.scale(4, 6).floor(), map.scale(16, 40).floor(), 0.5),
        level(height_sea_bump, 3),
        stay![water, 6],
        map.scale(10, 50),
    );

    map.log("Creating islands");
    map.create_areas(
        chain(1, map.scale(4, 6).floor(), map.scale(30, 80).floor(), 0.5),
        (
            layered(terrains![shore_lower, shore_upper, hill], &[2.0, 1.0]),
            level(height_island, 4),
            mark(island),
        ),
        avoid![player, 8, forest_class, 1, island, 15] & stay![water, 6],
        map.scale(1, 4) * player_count as f64,
    );

    map.cover_heights(f64::NEG_INFINITY, height_sea_ground, Limits::Both, sea_depths);
    map.cover_heights(height_sea_ground, height_corrals_lower, Limits::Highest, corals_lower);
    map.cover_heights(height_corrals_lower, height_corrals_upper, Limits::Highest, corals_upper);
    map.log("Creating island stone mines");
    map.create_mines(
        [
            vec![
                item(stone_small, 0, 2, 0, 4).turned(0, 2.0 * PI).apart(1),
                item(stone_large, 1, 1, 0, 4).turned(0, 2.0 * PI).apart(4),
            ],
            vec![item(stone_small, 2, 5, 1, 3)],
        ],
        stay![island, 4],
        rock,
    );

    map.log("Creating island metal mines");
    map.create_mines([vec![item(metal_large, 1, 1, 0, 4)]], stay![island, 4], metal);
    map.log("Creating stone mines");
    map.create_mines(
        [
            vec![
                item(stone_small, 0, 2, 0, 4).turned(0, 2.0 * PI).apart(1),
                item(stone_large, 1, 1, 0, 4).turned(0, 2.0 * PI).apart(4),
            ],
            vec![item(stone_small, 2, 5, 1, 3)],
        ],
        avoid![forest_class, 1, player, 20, rock, 10, water, 1, hill_class, 1],
        rock,
    );

    map.log("Creating metal mines");
    map.create_mines(
        [vec![item(metal_large, 1, 1, 0, 4)]],
        avoid![forest_class, 1, player, 20, metal, 10, rock, 5, water, 1, hill_class, 1],
        metal,
    );

    map.progress(65);

    map.create_decoration(
        [
            (vec![item(decorative_rock, 1, 3, 0, 1)], map.scale_area(16)),
            (
                vec![
                    item(bush2, 1, 2, 0, 1),
                    item(bush1, 1, 3, 0, 2),
                    item(bush4, 1, 2, 0, 1),
                    item(bush3, 1, 3, 0, 2),
                ],
                map.scale(40, 360),
            ),
        ],
        avoid![water, 2, forest_class, 0, player, 0, hill_class, 1],
    );

    map.progress(70);

    map.create_food(
        [(vec![item(fish, 2, 3, 0, 2)], 25.0 * map.scale(15, 20))],
        avoid![island, 2, food, 10] & stay![water, 5],
        food,
    );

    map.create_food(
        [
            (vec![item(sheep, 5, 7, 0, 4)], map.scale(5, 20)),
            (vec![item(goat, 2, 4, 0, 3)], map.scale(5, 20)),
            (vec![item(deer, 2, 4, 0, 2)], map.scale(5, 20)),
        ],
        avoid![forest_class, 0, player, 8, base_resource, 4, water, 1, food, 10, hill_class, 1],
        food,
    );

    map.create_food(
        [(vec![item(berry_bush, 5, 7, 0, 4)], 3 * player_count)],
        avoid![water, 3, forest_class, 0, player, 20, hill_class, 1, food, 10],
        food,
    );

    map.progress(90);
    let kinds = [date_palm, s_date_palm, carob, fan_palm, poplar, cypress];
    map.create_straggler_trees(
        &kinds,
        avoid![forest_class, 1, water, 2, player, 12, metal, 6, hill_class, 1],
        forest_class,
        straggler_trees,
    );

    map.create_straggler_trees(&kinds, stay![island, 4], forest_class, straggler_trees * 10.0);

    map.place_nomads(
        player,
        avoid![water, 4, island, 10, forest_class, 1, metal, 4, rock, 4, hill_class, 4, food, 2],
    );

    map.set_sky("cumulus");
    map.set_sun_color(0.866667, 0.776471, 0.486275);
    map.set_water_color(0, 0.501961, 1);
    map.set_water_tint(0.501961, 1, 1);
    map.set_water_waviness(4);
    map.set_water_type("ocean");
    map.set_water_murkiness(0.49);
    map.set_fog_factor(0.3);
    map.set_fog_thickness(0.25);
    map.set_effect("hdr");
    map.set_contrast(0.62);
    map.set_saturation(0.51);
    map.set_bloom(0.12);
}
