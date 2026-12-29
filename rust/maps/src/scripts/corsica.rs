//! Corsica vs Sardinia: The players start on two opposing islands, both with a very jagged relief that will make landing difficult.
use super::common::*;

pub fn generate(map: &RandomMap) {
    let grass = mix!["medit_grass_field", "medit_grass_field_b", "temp_grass_c"];
    let lush_grass = mix!["medit_grass_field", "medit_grass_field_a"];
    let steep_cliffs = mix!["temp_cliff_b", "temp_cliff_a"];
    let cliffs = mix!["temp_cliff_b", "medit_cliff_italia", "medit_cliff_italia_grass"];
    let hill = mix![
        "medit_cliff_italia_grass",
        "medit_cliff_italia_grass",
        "medit_grass_field",
        "medit_grass_field",
        "temp_grass"
    ];
    let mountain = mix!["medit_cliff_italia_grass", "medit_cliff_italia"];
    let road = mix!["medit_city_tile", "medit_rocks_grass", "medit_grass_field_b"];
    let road_wild = mix!["medit_rocks_grass", "medit_grass_field_b"];
    let shore_blend = mix!["medit_sand_wet", "medit_rocks_wet"];
    let shore = mix!["medit_rocks", "medit_sand", "medit_sand"];
    let sand_transition = mix!["medit_sand", "medit_rocks_grass", "medit_rocks_grass", "medit_rocks_grass"];
    let very_deep_water = mix!["medit_sea_depths", "medit_sea_coral_deep"];
    let deep_water = mix!["medit_sea_coral_deep", "tropic_ocean_coral"];
    let creek_water = "medit_sea_coral_plants";
    let pine = "gaia/tree/aleppo_pine";
    let palm_tall = "gaia/tree/cretan_date_palm_tall";
    let fan_palm = "gaia/tree/medit_fan_palm";
    let cypress = "gaia/tree/cypress";
    let bush = "gaia/fruit/berry_01";
    let fish = "gaia/fish/generic";
    let pig = "gaia/fauna_pig";
    let stone_mine = "gaia/rock/mediterranean_large";
    let metal_mine = "gaia/ore/mediterranean_large";
    let rock = "actor|geology/stone_granite_med.xml";
    let large_rock = "actor|geology/stone_granite_large.xml";
    let bush_a = "actor|props/flora/bush_medit_sm_lush.xml";
    let bush_b = "actor|props/flora/bush_medit_me_lush.xml";
    let plant_a = "actor|props/flora/plant_medit_artichoke.xml";
    let plant_b = "actor|props/flora/grass_tufts_a.xml";
    let plant_c = "actor|props/flora/grass_soft_tuft_a.xml";
    let standing_stone = "actor|props/special/eyecandy/standing_stones.xml";
    let height_sea_ground = -8.0;
    let height_creeks = -5.0;
    let height_beaches = -1.0;
    let height_main = 5.0;
    let height_offset_main_relief = 30.0;
    let height_offset_level1 = 9.0;
    let height_offset_level2 = 8.0;
    let height_offset_bumps = 2.0;
    let height_offset_anti_bumps = -5.0;
    map.start(height_sea_ground, very_deep_water);
    let player_count = map.player_count();
    let center = map.center();
    let island_class = map.new_class();
    let creek = map.new_class();
    let water = map.new_class();
    let cliffs_class = map.new_class();
    let fish_class = map.new_class();
    let forest = map.new_class();
    let shore_class = map.new_class();
    let player = map.new_class();
    let base_resource = map.new_class();
    let passage = map.new_class();
    let settlement = map.new_class();
    let radius_beach = map.tiles(0.65);
    let radius_creeks = map.tiles(0.60);
    let radius_island = map.tiles(0.46);
    let radius_level1 = map.tiles(0.40);
    let radius_player = map.tiles(0.29);
    let radius_level2 = map.tiles(0.20);

    let creeks_area = || {
        if map.random.coin() {
            map.random.float(10, 50)
        } else {
            map.scale(75, 100) + map.random.float(0, 20)
        }
    };

    let nb_creeks = map.scale(7, 9);
    let nb_sub_island = 5.0;
    let nb_beaches = map.scale(6, 10);
    let nb_passages_level1 = map.scale(6, 8);
    let nb_passages_level2 = map.scale(2, 4);
    map.log("Creating Corsica and Sardinia");
    let swap_angle = if map.random.coin() { PI / 2.0 } else { 0.0 };
    let island_locations = [vec2(0.05, 0.05), vec2(0.95, 0.95)].map(|share| (share * map.size()).rotate_around(-swap_angle, center));

    for (island, &middle) in island_locations.iter().enumerate() {
        map.log("Creating island area");
        map.create_area(
            clump(disk_area(radius_island), 1, 0.5, f64::INFINITY).at(middle),
            (layered(terrains![cliffs, grass], &[2.0]), level(height_main, 0), mark(island_class)),
            ANYWHERE,
        );

        map.log("Creating subislands");
        for i in times(nb_sub_island + 1.0) {
            let angle = PI * (island as f64 + i as f64 / (nb_sub_island * 2.0)) + swap_angle;
            let location = around(middle, radius_island, angle);
            map.create_area(
                clump(disk_area(map.tiles(0.09)), 0.6, 0.03, f64::INFINITY).at(location),
                (layered(terrains![cliffs, grass], &[2.0]), level(height_main, 1), mark(island_class)),
                ANYWHERE,
            );
        }

        map.log("Creating creeks");
        for i in times(nb_creeks + 1.0) {
            let angle = PI * (island as f64 + i as f64 * (1.0 / (nb_creeks * 2.0))) + swap_angle;
            let location = around(middle, radius_creeks, angle);
            map.create_area(
                clump(creeks_area(), 0.4, 0.01, f64::INFINITY).at(location),
                (cover(steep_cliffs), level(height_creeks, 0), mark(creek)),
                ANYWHERE,
            );
        }

        map.log("Creating beaches");
        for i in times(nb_beaches + 1.0) {
            let angle = PI
                * (island as f64 + i as f64 / (nb_beaches * 2.5) + 1.0 / (nb_beaches * 6.0) + map.random.float(-1, 1) / (nb_beaches * 7.0))
                + swap_angle;
            let start = around(middle, radius_island, angle);
            let end = around(middle, radius_beach, angle);

            map.create_area(
                clump(130, 0.7, 0.8, f64::INFINITY).at((start + end * 3.0) / 4.0),
                level(height_beaches, 5),
                ANYWHERE,
            );

            map.create_passage(&Passage {
                start,
                end,
                start_width: 18.0,
                end_width: 25.0,
                smooth_width: 4.0,
                class: Some(shore_class),
                ..Passage::default()
            });
        }

        map.log("Creating main relief");
        map.create_area(
            clump(disk_area(radius_island), 1, 0.2, f64::INFINITY).at(middle),
            raise(height_offset_main_relief, map.tiles(0.45)),
            ANYWHERE,
        );

        map.log("Creating first level plateau");
        map.create_area(
            clump(disk_area(radius_level1), 0.95, 0.02, f64::INFINITY).at(middle),
            raise(height_offset_level1, 1),
            ANYWHERE,
        );

        map.log("Creating first level passages");
        for i in 0..=nb_passages_level1.ceil() as usize {
            let angle = PI * (i as f64 / 7.0 + 1.0 / 9.0 + island as f64) + swap_angle;
            map.create_passage(&Passage {
                start: around(middle, radius_level1 + 10.0, angle),
                end: around(middle, radius_level1 - 4.0, angle),
                start_width: 20.0,
                end_width: 20.0,
                smooth_width: 2.0,
                class: Some(passage),
                ..Passage::default()
            });
        }

        if map.size() > 150.0 {
            map.log("Creating second level plateau");
            map.create_area(
                clump(disk_area(radius_level2), 0.98, 0.04, f64::INFINITY).at(middle),
                (layered(terrains![cliffs, grass], &[2.0]), raise(height_offset_level2, 1)),
                ANYWHERE,
            );

            map.log("Creating second level passages");
            for i in times(nb_passages_level2) {
                let angle = PI * (i as f64 / (2.0 * nb_passages_level2) + 1.0 / (4.0 * nb_passages_level2) + island as f64) + swap_angle;
                map.create_passage(&Passage {
                    start: around(middle, radius_level2 + 3.0, angle),
                    end: around(middle, radius_level2 - 6.0, angle),
                    start_width: 20.0,
                    end_width: 20.0,
                    smooth_width: 2.0,
                    class: Some(passage),
                    ..Passage::default()
                });
            }
        }
    }
    map.progress(30);
    map.log("Determining player locations");
    let mut player_position = Vec::new();
    let mut player_angle = Vec::new();
    for (island, players) in [player_count.div_ceil(2), player_count / 2].into_iter().enumerate() {
        for i in 0..players {
            let angle = PI * ((i as f64 + 0.5) / (2 * players) as f64 + island as f64) + swap_angle;
            let position = around(island_locations[island], radius_player, angle);
            map.mark_civic_centre(position, player);
            player_angle.push(angle);
            player_position.push(position);
        }
    }

    // Sufficient starting trees around, no decoratives
    map.place_bases(
        &Placement::new(map.players_by_team(), player_position),
        &Base {
            class: None,
            constraint: avoid![player, 2],
            defence: Defence::None,
            city: Some(City {
                radius: Some(6.0),
                coherence: 0.8,
                ..City::new(road_wild, road).with(mark(settlement))
            }),
            animals: Some(Animals::chicken()),
            berries: Some(Berries::new(bush)),
            mines: Some(Mines::new([metal_mine, stone_mine])),
            ..Base::new(base_resource, base_resource)
        },
    );
    map.progress(40);
    map.log("Creating bumps");
    map.create_areas(
        clump(70, 0.6, 0.1, f64::INFINITY),
        raise(height_offset_bumps, 3),
        stay![island_class, 2] & avoid![player, 6, passage, 2],
        (map.scale(20, 100), 5),
    );

    map.log("Creating anti bumps");
    map.create_areas(
        clump(120, 0.3, 0.1, f64::INFINITY),
        raise(height_offset_anti_bumps, 6),
        avoid![player, 6, passage, 2, island_class, 2],
        (map.scale(20, 100), 5),
    );

    map.log("Painting water");
    map.mark_heights(f64::NEG_INFINITY, 0, Limits::Neither, water);
    map.log("Painting land");

    let is_near = |class, position, radius: f64| map.count_marked(class, position, radius) != 0.0;
    let terrain_at = |position| {
        let height = map.height(position);
        let slope = map.slope(position);
        if is_near(settlement, position, 2.0) {
            return None;
        }
        if (0.5..1.5).contains(&height) && is_near(shore_class, position, 2.0) {
            return Some(sand_transition);
        }
        if height >= 1.0 && !is_near(water, position, 3.0) {
            return Some(match slope {
                _ if is_near(passage, position, 2.0) => grass,
                1.25.. if height > 25.0 => steep_cliffs,
                1.25.. => cliffs,
                _ if height < 17.0 => grass,
                ..0.625 => hill,
                _ => mountain,
            });
        }
        match height {
            _ if slope >= 1.125 => Some(cliffs),
            1.5.. => None,
            -0.75.. => Some(shore),
            -3.0.. => Some(shore_blend),
            -6.0.. => Some(creek_water.into()),
            _ if height > -10.0 && slope < 0.75 => Some(deep_water),
            _ => None,
        }
    };
    for x in times(map.size()) {
        for z in times(map.size()) {
            let position = vec2(x, z);
            if let Some(terrain) = terrain_at(position) {
                map.cover(position, terrain);
                if terrain == cliffs || terrain == steep_cliffs {
                    map.mark(cliffs_class, position);
                }
            }
        }
    }

    map.progress(65);
    map.log("Creating mines");
    for mine in [metal_mine, stone_mine] {
        map.scatter(
            &group([item(mine, 1, 1, 0, 0), item(bush_b, 1, 1, 2, 2), item(bush_a, 0, 2, 1, 3)]).marking(base_resource),
            stay![island_class, 1] & avoid![water, 3, player, 6, base_resource, 4, passage, 2, cliffs_class, 1],
            map.scale(6, 25),
        );
    }

    map.log("Creating grass patches");
    map.create_areas(
        clump(20, 0.3, 0.06, 0.5),
        (cover(lush_grass), mark(forest)),
        avoid![water, 1, player, 6, base_resource, 3, cliffs_class, 1],
        map.scale(10, 40),
    );

    map.log("Creating forests");
    map.scatter(
        &group([
            item(pine, 3, 6, 1, 3),
            item(palm_tall, 1, 3, 1, 3),
            item(fan_palm, 0, 2, 0, 2),
            item(cypress, 0, 1, 1, 2),
        ])
        .marking(forest),
        stay![island_class, 3] & avoid![water, 1, forest, 0, player, 3, base_resource, 4, passage, 2, cliffs_class, 2],
        map.scale(350, 2500),
    );

    map.progress(75);
    map.log("Creating small decorative rocks");
    map.scatter(
        &group([item(rock, 1, 3, 0, 1), item(standing_stone, 0, 2, 0, 3)]),
        avoid![water, 0, forest, 0, player, 6, base_resource, 4, passage, 2],
        map.scale(16, 262),
    );

    map.log("Creating large decorative rocks");
    let rocks_group = group([item(large_rock, 1, 2, 0, 1), item(rock, 1, 3, 0, 2)]);

    map.scatter(
        &rocks_group,
        avoid![water, 0, forest, 0, player, 6, base_resource, 4, passage, 2],
        map.scale(8, 131),
    );

    map.scatter(&rocks_group, border(water, 5, 10), map.scale(100, 800));
    map.log("Creating decorative plants");
    let plant_groups = [
        group([item(plant_a, 3, 7, 0, 3), item(plant_b, 3, 6, 0, 3), item(plant_c, 1, 4, 0, 4)]),
        group([item(plant_b, 5, 20, 0, 5), item(plant_c, 4, 10, 0, 4)]),
    ];
    for things in &plant_groups {
        map.scatter(things, avoid![water, 0, base_resource, 4, shore_class, 3], map.scale(100, 600));
    }

    map.progress(80);
    map.log("Creating animals");
    map.scatter(
        &group([item(pig, 2, 4, 0, 3)]).overlapping(),
        avoid![water, 3, base_resource, 4, player, 6],
        map.scale(20, 100),
    );

    map.log("Creating fish");

    map.create_food(
        [(vec![item(fish, 2, 3, 0, 2)], 50 * player_count)],
        avoid![creek, 2, shore_class, 3, fish_class, 8] & stay![water, 3],
        fish_class,
    );

    map.log("Creating shore fish");

    map.create_food(
        [(vec![item(fish, 2, 3, 0, 2)], 70 * player_count)],
        avoid![fish_class, 6] & stay![water, 3, shore_class, 0],
        fish_class,
    );

    map.progress(95);
    map.place_nomads(player, avoid![water, 4, forest, 1, base_resource, 4, cliffs_class, 4]);
    map.set_sky(map.random.pick(&["cumulus", "sunny"]));
    map.set_sun_color(0.8, 0.66, 0.48);
    map.set_sun_elevation(0.828932);
    map.set_sun_rotation((if swap_angle != 0.0 { 0.288 } else { 0.788 }) * PI);
    map.set_ambient_color(0.564706, 0.543726, 0.419608);
    map.set_water_color(0.2, 0.294, 0.49);
    map.set_water_tint(0.208, 0.659, 0.925);
    map.set_water_murkiness(0.72);
    map.set_water_waviness(2);
    map.set_water_type("ocean");
}
