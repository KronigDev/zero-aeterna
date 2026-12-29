//! Cycladic Archipelago: Each player starts on an island surrounded by water.
use super::common::*;

pub fn generate(map: &RandomMap) {
    let ocean_rock_deep = "medit_sea_coral_deep";
    let ocean_coral = "medit_sea_coral_plants";
    let beach_wet = "medit_sand_wet";
    let beach_dry = "medit_sand";
    let beach = mix!["medit_rocks_grass", "medit_sand", "medit_rocks_grass_shrubs"];
    let beach_blend = mix!["medit_rocks_grass", "medit_rocks_grass_shrubs"];
    let city = "medit_city_tile";
    let grass_dry = mix!["medit_grass_field_dry", "medit_grass_field_b"];
    let grass = mix!["medit_rocks_grass", "medit_rocks_grass", "medit_dirt", "medit_rocks_grass_shrubs"];
    let grass_shrubs = "medit_shrubs";
    let cliff_shrubs = mix!["medit_cliff_aegean_shrubs", "medit_cliff_italia_grass", "medit_cliff_italia"];
    let cliff = mix!["medit_cliff_italia", "medit_cliff_italia", "medit_cliff_italia_grass"];
    let forest_floor = "medit_forestfloor_a";
    let water = "medit_sea_depths";
    let beech = "gaia/tree/euro_beech";
    let berry_bush = "gaia/fruit/berry_01";
    let carob = "gaia/tree/carob";
    let cypress1 = "gaia/tree/cypress";
    let cypress2 = "gaia/tree/cypress";
    let lombardy_poplar = "gaia/tree/poplar_lombardy";
    let palm = "gaia/tree/medit_fan_palm";
    let pine = "gaia/tree/aleppo_pine";
    let date_t = "gaia/tree/cretan_date_palm_tall";
    let date_s = "gaia/tree/cretan_date_palm_short";
    let deer = "gaia/fauna_deer";
    let fish = "gaia/fish/generic";
    let whale = "gaia/fauna_whale_humpback";
    let stone_large = "gaia/rock/mediterranean_large";
    let stone_small = "gaia/rock/mediterranean_small";
    let metal_large = "gaia/ore/mediterranean_large";
    let shipwreck = "gaia/treasure/shipwreck";
    let ship_debris = "gaia/treasure/shipwreck_debris";
    let rock_large = "actor|geology/stone_granite_large.xml";
    let rock_med = "actor|geology/stone_granite_med.xml";
    let rock_small = "actor|geology/stone_granite_small.xml";
    let palm_forest = mix![grown(forest_floor, palm), grass];
    let pine_forest = mix![grown(forest_floor, pine), grass];
    let poplar_forest = mix![grown(forest_floor, lombardy_poplar), grass];
    let main_forest = mix![grown(forest_floor, carob), grown(forest_floor, beech), grass, grass];
    let height_sea_ground = -5.0;
    let height_land = 3.0;
    let height_hill = 12.0;
    let height_offset_bump = 2.0;
    map.start(height_sea_ground, water);
    let player_count = map.player_count();
    let center = map.center();
    let coral = map.new_class();
    let player = map.new_class();
    let island = map.new_class();
    let city_class = map.new_class();
    let dirt = map.new_class();
    let hill = map.new_class();
    let forest = map.new_class();
    let water_class = map.new_class();
    let rock = map.new_class();
    let metal = map.new_class();
    let food = map.new_class();
    let base_resource = map.new_class();

    // array holding starting islands based on number of players
    let starting_places: [&[usize]; 6] = [&[0], &[0, 3], &[0, 2, 4], &[0, 1, 3, 4], &[0, 1, 2, 3, 4], &[0, 1, 2, 3, 4, 5]];

    let start_angle = map.random.angle();
    let island_radius = map.scale(15, 40);
    let island_count = (player_count as f64).max(6.0);
    let island_position = points_on_circle(island_count, start_angle, map.tiles(0.39), center)
        .0
        .iter()
        .map(|position| position.round())
        .collect::<Vec<_>>();

    let central_island_radius = map.scale(15, 30);
    let central_island_count = map.scale(1, 4).floor();
    let central_island_position = (0..player_count)
        .map(|i| {
            center
                + vec2(map.tiles(map.random.float(0.1, 0.16)), 0)
                    .rotate(-start_angle - PI * (i as f64 * 2.0 / central_island_count + map.random.float(-1, 1) / 8.0))
                    .round()
        })
        .collect::<Vec<_>>();

    let mut areas = Vec::new();
    let mut player_position = Vec::new();

    let mut create_cycladic_archipelago_island = |position: Vec2, class, radius: f64, coral_radius: f64| {
        // Deep ocean rocks
        map.create_area(
            clump(disk_area(radius + coral_radius), 0.7, 0.1, f64::INFINITY).at(position),
            (layered(terrains![ocean_rock_deep, ocean_coral], &[5.0]), mark(coral)),
            avoid![coral, 0, player, 0],
        );

        // Island
        areas.push(map.create_area(
            clump(disk_area(radius), 0.7, 0.1, f64::INFINITY).at(position),
            (
                layered(
                    terrains![ocean_coral, beach_wet, beach_dry, beach, beach_blend, grass],
                    &[1.0, 3.0, 1.0, 1.0, 2.0],
                ),
                level(height_land, 5),
                mark(class),
            ),
            avoid![player, 0],
        ));
    };

    map.log("Creating player islands");
    for i in times(island_count) {
        let is_player_island = player_count >= 6 || starting_places[player_count - 1].contains(&i);
        if is_player_island {
            player_position.push(island_position[i]);
        }
        create_cycladic_archipelago_island(
            island_position[i],
            if is_player_island { player } else { island },
            island_radius,
            map.scale(1, 5),
        );
    }

    map.log("Creating central islands");
    for &position in &central_island_position {
        create_cycladic_archipelago_island(position, island, central_island_radius, 2.0);
    }

    // PlayerTileClass is clCity here and painted below
    // No decoratives
    map.place_bases(
        &Placement::new(map.players_by_team(), player_position),
        &Base {
            class: None,
            defence: Defence::Towers,
            city: Some(City {
                radius: Some(6.0),
                ..City::new(grass, city).with(mark(city_class))
            }),
            animals: Some(Animals::chicken()),
            berries: Some(Berries::new(berry_bush)),
            mines: Some(Mines::new([metal_large, stone_large])),
            trees: Some(Trees::new(palm, 2)),
            ..Base::new(base_resource, base_resource)
        },
    );
    map.progress(20);
    map.log("Creating bumps");
    map.create_areas_in(
        &areas,
        clump(map.scale(20, 60), 0.3, 0.06, f64::INFINITY),
        raise(height_offset_bump, 3),
        avoid![city_class, 0],
        (map.scale(25, 75), 15),
    );

    map.progress(34);
    map.log("Creating hills");
    map.create_areas_in(
        &areas,
        clump(map.scale(20, 150), 0.2, 0.1, f64::INFINITY),
        (layered(terrains![cliff, cliff_shrubs], &[2.0]), level(height_hill, 2), mark(hill)),
        avoid![city_class, 15, hill, 15],
        (map.scale(5, 30), 15),
    );

    map.progress(38);
    map.mark_heights(f64::NEG_INFINITY, 0, Limits::Neither, water_class);
    map.log("Creating forests");
    let forest_types = [
        terrains![mix![forest_floor, grass, palm_forest], mix![forest_floor, palm_forest]],
        terrains![mix![forest_floor, grass, pine_forest], mix![forest_floor, pine_forest]],
        terrains![mix![forest_floor, grass, poplar_forest], mix![forest_floor, poplar_forest]],
        terrains![mix![forest_floor, grass, main_forest], mix![forest_floor, main_forest]],
    ];

    for &kind in &forest_types {
        map.create_areas_in(
            &areas,
            clump(map.random.whole(6, 17), 0.1, 0.1, f64::INFINITY),
            (layered(kind, &[2.0]), mark(forest)),
            avoid![city_class, 1, water_class, 3, forest, 3, hill, 1, base_resource, 4],
            (map.scale(10, 64), 20),
        );
    }
    map.progress(42);
    map.log("Creating stone mines");
    map.scatter_in(
        &areas,
        &group([
            item(stone_small, 0, 2, 0, 4).turned(0, 2.0 * PI).apart(1),
            item(stone_large, 1, 1, 0, 4).turned(0, 2.0 * PI).apart(4),
        ])
        .marking(rock),
        avoid![water_class, 1, forest, 1, hill, 1, player, 5, rock, 6],
        map.scale(4, 16),
    );
    map.progress(46);
    map.log("Creating small stone mines");
    map.scatter_in(
        &areas,
        &group([item(stone_small, 2, 5, 1, 3)]).marking(rock),
        avoid![water_class, 1, forest, 1, hill, 1, player, 5, rock, 6],
        map.scale(4, 16),
    );
    map.progress(50);
    map.log("Creating metal mines");
    map.scatter_in(
        &areas,
        &group([item(metal_large, 1, 1, 0, 4)]).marking(metal),
        avoid![water_class, 1, forest, 1, hill, 1, player, 5, metal, 6, rock, 6],
        map.scale(4, 16),
    );
    map.progress(54);
    map.log("Creating shrub patches");
    for size in [map.scale(2, 32), map.scale(3, 48), map.scale(5, 80)] {
        map.create_areas_in(
            &areas,
            clump(size, 0.3, 0.06, 0.5),
            (layered(terrains![beach_blend, grass_shrubs], &[1.0]), mark(dirt)),
            avoid![water_class, 3, hill, 0, dirt, 6, city_class, 0, base_resource, 4],
            (map.scale(4, 16), 20),
        );
    }
    map.progress(58);
    map.log("Creating grass patches");
    for size in [map.scale(2, 32), map.scale(3, 48), map.scale(5, 80)] {
        map.create_areas_in(
            &areas,
            clump(size, 0.3, 0.06, 0.5),
            (layered(terrains![grass_dry], &[]), mark(dirt)),
            avoid![water_class, 3, hill, 0, dirt, 6, city_class, 0, base_resource, 4],
            (map.scale(4, 16), 20),
        );
    }
    map.progress(62);
    map.log("Creating straggler trees");
    for tree in [carob, beech, lombardy_poplar, lombardy_poplar, pine] {
        map.scatter_in(
            &areas,
            &group([item(tree, 1, 1, 0, 1)]).marking(forest),
            avoid![
                water_class, 2, forest, 2, city_class, 3, base_resource, 4, rock, 6, metal, 6, player, 1, hill, 1
            ],
            map.scale(2, 38),
        );
    }
    map.progress(66);
    map.log("Create straggler cypresses");
    map.scatter_in(
        &areas,
        &group([item(cypress2, 1, 3, 0, 3), item(cypress1, 0, 2, 0, 2)]),
        avoid![
            water_class, 2, forest, 2, city_class, 3, base_resource, 4, rock, 6, metal, 6, player, 1, hill, 1
        ],
        map.scale(5, 75),
    );
    map.progress(70);
    map.log("Create straggler date palms");
    map.scatter_in(
        &areas,
        &group([item(date_s, 1, 3, 0, 3), item(date_t, 0, 2, 0, 2)]),
        avoid![
            water_class, 2, forest, 1, city_class, 0, base_resource, 4, rock, 6, metal, 6, player, 1, hill, 1
        ],
        map.scale(5, 75),
    );
    map.progress(74);
    map.log("Creating rocks");
    map.scatter(
        &group([
            item(rock_small, 0, 3, 0, 2),
            item(rock_med, 0, 2, 0, 2),
            item(rock_large, 0, 1, 0, 2),
        ])
        .overlapping(),
        avoid![water_class, 0, city_class, 0],
        map.scale(30, 180),
    );
    map.progress(78);
    map.log("Creating deer");
    map.scatter(
        &group([item(deer, 5, 7, 0, 4)]).marking(food),
        avoid![water_class, 5, forest, 1, hill, 1, city_class, 10, metal, 6, rock, 4, food, 8],
        3 * player_count,
    );
    map.progress(82);
    map.log("Creating berry bushes");
    map.scatter(
        &group([item(berry_bush, 5, 7, 0, 3)]).marking(food),
        avoid![water_class, 2, forest, 1, hill, 1, city_class, 10, metal, 6, rock, 4, food, 8],
        1.5 * player_count as f64,
    );
    map.progress(86);
    map.log("Creating Fish");
    map.scatter(
        &group([item(fish, 1, 1, 0, 3)]).marking(food),
        stay![water_class, 1] & avoid![food, 8],
        map.scale(100, 250),
    );
    map.progress(90);
    map.log("Creating Whales");
    map.scatter(
        &group([item(whale, 1, 1, 0, 3)]).marking(food),
        stay![water_class, 1] & avoid![food, 8, player, 4, island, 4],
        map.scale(10, 40),
    );
    map.progress(94);
    map.log("Creating shipwrecks");
    map.scatter(
        &group([item(shipwreck, 1, 1, 0, 3)]).marking(food),
        stay![water_class, 1] & avoid![food, 8],
        map.scale(6, 16),
    );
    map.progress(98);
    map.log("Creating shipwreck debris");
    map.scatter(
        &group([item(ship_debris, 1, 2, 0, 4)]).marking(food),
        stay![water_class, 1] & avoid![food, 8],
        map.scale(10, 20),
    );
    map.progress(99);

    map.place_nomads(
        player,
        avoid![water_class, 4, forest, 1, base_resource, 4, hill, 4, metal, 4, rock, 4, food, 1],
    );

    map.set_sky("sunny");
    map.set_water_color(0.2, 0.294, 0.49);
    map.set_water_tint(0.208, 0.659, 0.925);
    map.set_water_murkiness(0.72);
    map.set_water_waviness(3);
    map.set_water_type("ocean");
}
