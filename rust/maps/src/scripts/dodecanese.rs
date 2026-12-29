//! Dodecanese: Controlling access to the Aegean Sea from the east, the Dodecanese have been subject to numerous yet short-lived
//! invasions.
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
    let forest_floor = "medit_grass_wild";
    let primary = mix![
        "medit_grass_shrubs",
        "medit_grass_wild",
        "medit_rocks_grass_shrubs",
        "medit_dirt_b",
        "medit_plants_dirt",
        "medit_grass_flowers"
    ];
    let dirt = "medit_dirt_b";
    let dirt2 = "medit_rocks_grass";
    let dirt3 = "medit_rocks_shrubs";
    let dirt_cracks = "medit_dirt_c";
    let shore_lower = "medit_sand_wet";
    let shore_upper = "medit_sand";
    let corals_lower = "medit_sea_coral_deep";
    let corals_upper = "medit_sea_coral_plants";
    let water = "medit_sea_depths";
    let lava_outer = "LavaTest06";
    let lava_inner = "LavaTest05";
    let berry_bush = "gaia/fruit/berry_01";
    let deer = "gaia/fauna_deer";
    let fish = "gaia/fish/generic";
    let sheep = "gaia/fauna_sheep";
    let goat = "gaia/fauna_goat";
    let rabbit = "gaia/fauna_rabbit";
    let stone_large = "gaia/rock/mediterranean_large";
    let stone_small = "gaia/rock/mediterranean_small";
    let metal_large = "gaia/ore/mediterranean_large";
    let metal_small = "gaia/ore/mediterranean_small";
    let date_palm = "gaia/tree/cretan_date_palm_short";
    let s_date_palm = "gaia/tree/cretan_date_palm_tall";
    let carob = "gaia/tree/carob";
    let fan_palm = "gaia/tree/medit_fan_palm";
    let poplar = "gaia/tree/poplar_lombardy";
    let cypress = "gaia/tree/cypress";
    let bush = "gaia/tree/bush_temperate";
    let bush1 = "actor|props/flora/bush_medit_sm.xml";
    let bush2 = "actor|props/flora/bush_medit_me.xml";
    let bush3 = "actor|props/flora/bush_medit_la.xml";
    let bush4 = "actor|props/flora/bush_medit_me.xml";
    let decorative_rock = "actor|geology/stone_granite_med.xml";
    let bridge = "actor|props/special/eyecandy/bridge_edge_wooden.xml";
    let smoke_big = "actor|particle/smoke_volcano.xml";
    let smoke_small = "actor|particle/smoke_curved.xml";

    let forest1 = mix![
        forest_floor,
        grown(forest_floor, carob),
        grown(forest_floor, date_palm),
        grown(forest_floor, s_date_palm),
        forest_floor
    ];

    let forest2 = mix![
        forest_floor,
        grown(forest_floor, fan_palm),
        grown(forest_floor, poplar),
        grown(forest_floor, cypress)
    ];

    let height_sea_ground = -8.0;
    let height_corals_lower = -6.0;
    let height_corals_upper = -4.0;
    let height_sea_bump = -2.5;
    let height_shore_lower = -2.0;
    let height_bridge = -0.5;
    let height_shore_upper = 1.0;
    let height_land = 3.0;
    let height_offset_bump = 2.0;
    let height_hill = 8.0;
    let height_volano = 25.0;
    map.start_tile_centered(height_sea_ground, water);
    let player_count = map.player_count();
    let island = map.new_class();
    let water_class = map.new_class();
    let player = map.new_class();
    let player_island = map.new_class();
    let shore = map.new_class();
    let forest = map.new_class();
    let dirt_class = map.new_class();
    let rock = map.new_class();
    let metal = map.new_class();
    let food = map.new_class();
    let base_resource = map.new_class();
    let grass = map.new_class();
    let hill_class = map.new_class();
    let volcano = map.new_class();
    let bridge_class = map.new_class();
    let player_island_radius = map.scale(20, 29);
    let bridge_length = 16.0;
    let max_bridges = map.scale(2, 12);
    let players = map.place_at_random(&map.players_by_team(), ANYWHERE);
    map.log("Creating player islands");
    for &position in &players.positions {
        map.create_area(
            chain(2, 6, map.scale(15, 50), f64::INFINITY)
                .starting_with(&[player_island_radius])
                .at(position),
            (
                cover(primary),
                level(height_land, 4),
                mark(island),
                (!map.settings.nomad).then(|| mark(player_island)),
            ),
            ANYWHERE,
        );
    }
    map.progress(10);
    map.log("Creating islands");
    map.create_areas(
        chain(6, map.scale(8, 10).floor(), map.scale(10, 35).floor(), 0.2),
        (cover(primary), level(height_land, 4), mark(island)),
        avoid![island, 6],
        map.scale(25, 80),
    );
    map.progress(20);

    // Notice that the Constraints become much shorter when avoiding water
    // rather than staying on islands
    map.log("Marking water");
    map.create_area(Everywhere, mark(water_class), height(f64::NEG_INFINITY, height_shore_lower));
    map.progress(30);
    map.log("Creating undersea bumps");
    map.create_areas(
        chain(1, map.scale(4, 6).floor(), map.scale(16, 40).floor(), 0.5),
        level(height_sea_bump, 3),
        avoid![island, 2],
        map.scale(10, 50),
    );
    map.progress(35);
    map.log("Creating volcano");
    let areas_volcano = map.create_areas(
        clump(disk_area(map.scale(4, 8)), 0.5, 0.5, 0.1),
        (
            layered(terrains![lava_outer, lava_inner], &[4.0]),
            level(height_volano, 6),
            mark(volcano),
        ),
        near(island, 8) & avoid![hill_class, 5, player_island, 0],
        (1, 200),
    );

    map.create_bumps(avoid![water_class, 0, player, 10, volcano, 0]);
    map.progress(40);
    map.log("Creating large bumps");
    map.create_areas(
        clump(map.scale(20, 50), 0.3, 0.06, 1),
        raise(height_offset_bump, 3),
        avoid![water_class, 2, volcano, 0, player, 10],
        map.scale(20, 200),
    );
    map.progress(45);
    map.log("Creating hills");
    map.create_areas(
        chain(1, map.scale(4, 6).floor(), map.scale(16, 40).floor(), 0.5),
        (layered(terrains![cliff, hill], &[2.0]), level(height_hill, 2), mark(hill_class)),
        avoid![water_class, 1, player, 12, volcano, 0, hill_class, 15],
        map.scale(4, 13),
    );
    map.progress(50);
    map.log("Painting corals");
    map.cover_heights(f64::NEG_INFINITY, height_corals_lower, Limits::Lowest, water);
    map.cover_heights(height_corals_lower, height_corals_upper, Limits::Lowest, corals_lower);
    map.cover_heights(height_corals_upper, height_shore_lower, Limits::Lowest, corals_upper);
    map.log("Painting shoreline");
    let area_shoreline = map.create_area(
        by_height(height_shore_lower, height_shore_upper, Limits::Lowest),
        (cover(shore_lower), mark(shore)),
        avoid![volcano, 0],
    );

    map.create_area(
        by_height(height_shore_upper, height_land, Limits::Lowest),
        cover(shore_upper),
        avoid![volcano, 0],
    );
    map.progress(60);
    map.log("Creating dirt patches");
    map.create_layered_patches(
        [map.scale(3, 6), map.scale(5, 10), map.scale(8, 21)],
        terrains![dirt3, dirt2, mix![dirt, main_dirt], mix![dirt_cracks, main_dirt]],
        &[1.0, 1.0, 1.0],
        avoid![water_class, 4, volcano, 2, forest, 1, dirt_class, 2, grass, 2, hill_class, 1],
        map.scale(15, 45),
        dirt_class,
    );
    map.progress(65);

    // sufficient trees around
    map.place_bases(
        &players,
        &Base {
            defence: Defence::Towers,
            city: Some(City {
                radius: Some(player_island_radius / 4.0),
                ..City::new(city_plaza, city)
            }),
            animals: Some(Animals::chicken()),
            berries: Some(Berries::new(berry_bush)),
            mines: Some(Mines::new([metal_large, stone_large])),
            decoration: Some(Decoration::new(bush1)),
            ..Base::new(player, base_resource)
        },
    );
    map.progress(70);
    map.log("Creating stone mines");
    map.create_some_mines(
        [
            vec![
                item(stone_small, 0, 2, 0, 4).turned(0, 2.0 * PI).apart(1),
                item(stone_large, 1, 1, 0, 4).turned(0, 2.0 * PI).apart(4),
            ],
            vec![item(stone_small, 2, 5, 1, 3)],
        ],
        avoid![
            water_class, 4, volcano, 4, player_island, 0, base_resource, 4, forest, 3, metal, 4, rock, 4
        ],
        rock,
        map.scale(4, 16),
    );
    map.progress(75);
    map.log("Creating metal mines");
    map.create_some_mines(
        [
            vec![item(metal_small, 0, 1, 0, 4), item(metal_large, 1, 1, 0, 4)],
            vec![item(metal_small, 2, 5, 1, 3)],
        ],
        avoid![
            water_class, 4, player_island, 0, volcano, 4, base_resource, 4, forest, 3, metal, 4, rock, 4
        ],
        metal,
        map.scale(4, 16),
    );
    map.progress(80);
    map.place_nomads(player, avoid![water_class, 12, volcano, 4, metal, 4, rock, 4, hill_class, 4]);
    let (forest_trees, straggler_trees) = map.tree_counts(800, 4000, 0.7);
    map.create_forests_stubbornly(
        Forest::new(forest_floor, forest_floor, forest_floor, forest1, forest2),
        avoid![
            water_class, 2, player, 4, volcano, 2, forest, 1, base_resource, 4, metal, 4, rock, 4
        ],
        forest,
        forest_trees,
        200,
    );
    map.progress(85);

    map.create_food(
        [
            (vec![item(sheep, 5, 7, 0, 4)], map.scale(5, 20)),
            (vec![item(goat, 2, 4, 0, 3)], map.scale(5, 20)),
            (vec![item(deer, 2, 4, 0, 2)], map.scale(5, 20)),
            (vec![item(rabbit, 3, 9, 0, 4)], map.scale(5, 20)),
            (vec![item(berry_bush, 3, 5, 0, 4)], 3.0 * player_count as f64),
        ],
        avoid![
            water_class, 1, player, 15, volcano, 4, base_resource, 4, hill_class, 2, metal, 4, rock, 4
        ],
        food,
    );

    map.progress(87);

    map.create_food(
        [(vec![item(fish, 2, 3, 0, 2)], 35 * player_count)],
        avoid![island, 2, food, 8, volcano, 2],
        food,
    );

    map.create_straggler_trees(
        &[poplar, cypress, fan_palm, date_palm, s_date_palm],
        avoid![water_class, 1, volcano, 4, player, 12, forest, 1, metal, 4, rock, 4],
        forest,
        straggler_trees,
    );

    map.log("Creating bushes");
    map.scatter(
        &group([item(bush, 3, 5, 0, 4)]),
        avoid![
            water_class, 1, volcano, 4, player, 5, forest, 1, base_resource, 4, metal, 4, rock, 4
        ],
        map.scale(20, 50),
    );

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
        avoid![
            water_class, 4, player, 5, volcano, 4, forest, 1, base_resource, 4, rock, 4, metal, 4, hill_class, 1
        ],
    );

    map.log("Creating bridges");
    let mut bridges = 0.0;
    for &bridge_start in &map.random.shuffled(area_shoreline.points()) {
        if near(bridge_class, bridge_length * 8.0).allows(map, bridge_start) {
            continue;
        }

        for direction in 0..4 {
            let bridge_angle = direction as f64 * PI / 2.0;
            let bridge_direction = vec2(1, 0).rotate(bridge_angle);
            let area_offset = vec2(1, 1);

            let bridge_offset = vec2(
                if direction % 2 != 0 { 2.0 } else { 0.0 },
                if direction % 2 != 0 { 0.0 } else { 2.0 },
            );
            let bridge_center1 = bridge_start + bridge_direction * (bridge_length / 2.0);
            let bridge_center2 = bridge_center1 + bridge_offset;
            if avoid![water_class, 0].allows(map, bridge_center1) && avoid![water_class, 0].allows(map, bridge_center2) {
                continue;
            }

            let bridge_end1 = bridge_start + bridge_direction * bridge_length;
            let bridge_end2 = bridge_end1 + bridge_offset;
            if avoid![shore, 0].allows(map, bridge_end1) && avoid![shore, 0].allows(map, bridge_end2) {
                continue;
            }

            let bridge_perpendicular = bridge_direction.perpendicular();
            let bridge_p = (bridge_perpendicular * (bridge_length / 2.0)).round();
            if avoid![water_class, 0].allows(map, bridge_center1 + bridge_p)
                || avoid![water_class, 0].allows(map, bridge_center2 - bridge_p)
            {
                continue;
            }

            bridges += 1.0;

            // This bridge model is not centered on the horizontal plane,
            // so the angle is messy TILE_CENTERED_HEIGHT_MAP also
            // influences the outcome of the placement.
            let bridge_orientation = if direction % 2 != 0 { 0.0 } else { PI / 2.0 };
            let shift = if direction % 2 != 0 { vec2(0, 0.25) } else { vec2(0.25, 0) };
            map.place_anywhere(bridge, 0, bridge_center1 + shift, bridge_orientation);
            map.place_anywhere(bridge, 0, bridge_center2 - shift, bridge_orientation + PI);

            map.create_area(
                rect(bridge_start - area_offset, bridge_end1 + area_offset, f64::INFINITY),
                (flat(height_bridge), mark(bridge_class)),
                ANYWHERE,
            );

            for center in [bridge_start, bridge_end2] {
                map.create_area(disk(2).at(center), smooth(1, 1.0, 1), ANYWHERE);
            }

            break;
        }

        if bridges >= max_bridges {
            break;
        }
    }

    map.log("Creating smoke");
    if !areas_volcano.is_empty() {
        map.place_groups_in(
            &areas_volcano,
            &group([item(smoke_big, 1, 1, 0, 4)]).overlapping(),
            stay![volcano, 6],
            (map.scale(4, 12), 20),
        );

        map.place_groups_in(
            &areas_volcano,
            &group([item(smoke_small, 2, 2, 0, 4)]).overlapping(),
            stay![volcano, 4],
            (map.scale(4, 12), 20),
        );
    }
    map.progress(90);
    map.set_sky("cumulus");
    map.set_sun_color(0.87, 0.78, 0.49);
    map.set_water_color(0, 0.501961, 1);
    map.set_water_tint(0.5, 1, 1);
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
