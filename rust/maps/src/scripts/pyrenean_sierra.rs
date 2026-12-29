//! Pyrenean Sierra: High mountains separating the enemies.
use super::common::*;

pub fn generate(map: &RandomMap) {
    let grass_specific = mix!["new_alpine_grass_d", "new_alpine_grass_d", "new_alpine_grass_e"];
    let grass = mix!["new_alpine_grass_d", "new_alpine_grass_b", "new_alpine_grass_e"];
    let grass_mid_range = mix!["new_alpine_grass_b", "alpine_grass_a"];
    let grass_high_range = mix!["new_alpine_grass_a", "alpine_grass_a", "alpine_grass_rocky"];
    let high_rocks = mix!["alpine_cliff_b", "alpine_cliff_c", "alpine_cliff_c", "alpine_grass_rocky"];
    let snowed_rocks = mix!["alpine_cliff_b", "alpine_cliff_snow"];
    let top_snow = mix!["alpine_snow_rocky", "alpine_snow_a"];
    let top_snow_only = mix!["alpine_snow_a"];
    let dirty_grass = mix!["new_alpine_grass_d", "alpine_grass_d", "alpine_grass_c", "alpine_grass_b"];
    let lush_grass = mix!["new_alpine_grass_a", "new_alpine_grass_d"];
    let mid_range_cliffs = mix!["alpine_cliff_b", "alpine_cliff_c"];
    let high_range_cliffs = mix!["alpine_mountainside", "alpine_cliff_snow"];
    let sand = mix!["beach_c", "beach_d"];
    let sand_transition = mix!["beach_scrub_50_"];
    let water = mix!["sand_wet_a", "sand_wet_b", "sand_wet_b", "sand_wet_b"];
    let grass_land_forest = "alpine_forrestfloor";
    let grass_land_forest2 = "alpine_grass_d";
    let forest_transition = mix!["new_alpine_grass_d", "new_alpine_grass_b", "alpine_grass_d"];
    let road = "new_alpine_citytile";
    let road_wild = "new_alpine_citytile";
    let beech = "gaia/tree/euro_beech";
    let pine = "gaia/tree/aleppo_pine";
    let berry_bush = "gaia/fruit/berry_01";
    let deer = "gaia/fauna_deer";
    let fish = "gaia/fish/generic";
    let rabbit = "gaia/fauna_rabbit";
    let stone_large = "gaia/rock/alpine_large";
    let stone_small = "gaia/rock/alpine_small";
    let metal_large = "gaia/ore/alpine_large";
    let metal_small = "gaia/ore/alpine_small";
    let grass_actor = "actor|props/flora/grass_soft_small_tall.xml";
    let grass_short = "actor|props/flora/grass_soft_large.xml";
    let rock_large = "actor|geology/stone_granite_med.xml";
    let rock_medium = "actor|geology/stone_granite_med.xml";
    let bush_medium = "actor|props/flora/bush_medit_me.xml";
    let bush_small = "actor|props/flora/bush_medit_sm.xml";

    let forest_land = mix![
        grown(grass_land_forest, pine),
        grown(grass_land_forest, beech),
        grown(grass_land_forest2, pine),
        grown(grass_land_forest2, beech),
        grass_land_forest,
        grass_land_forest2,
        grass_land_forest2,
        grass_land_forest2
    ];
    let forest_land_light = mix![
        grown(grass_land_forest, pine),
        grown(grass_land_forest, beech),
        grown(grass_land_forest2, pine),
        grown(grass_land_forest2, beech),
        grass_land_forest,
        grass_land_forest2,
        forest_transition,
        grass_land_forest2,
        grass_land_forest,
        forest_transition,
        grass_land_forest2,
        forest_transition,
        grass_land_forest2,
        grass_land_forest2,
        grass_land_forest2,
        grass_land_forest2
    ];
    let forest_land_very_light = mix![
        grown(grass_land_forest2, pine),
        grown(grass_land_forest2, beech),
        forest_transition,
        grass_land_forest2,
        forest_transition,
        forest_transition,
        forest_transition,
        grass_land_forest,
        forest_transition,
        grass_land_forest2,
        forest_transition,
        grass_land_forest2,
        grass_land_forest2,
        grass_land_forest2,
        grass_land_forest2
    ];

    let height_init = -100.0;
    let height_ocean = -22.0;
    let height_water_terrain = -14.0;
    let height_base = -6.0;
    let height_sand = -2.0;
    let height_sand_transition = 0.0;
    let height_grass = 6.0;
    let height_water_level = 8.0;
    let height_pyreneans = 15.0;
    let height_grass_mid_range = 18.0;
    let height_grass_high_range = 30.0;
    let height_passage = map.scale(25, 40);
    let height_high_rocks = height_passage + 5.0;
    let height_snowed_rocks = height_high_rocks + 10.0;
    let height_mountain = height_high_rocks + 20.0;
    let height_offset_hill = 7.0;
    let height_offset_hill_random = 2.0;
    map.start_tile_centered(height_init, grass);
    let player_count = map.player_count();
    let center = map.center();
    let dirt = map.new_class();
    let rock = map.new_class();
    let metal = map.new_class();
    let food = map.new_class();
    let base_resource = map.new_class();
    let pass = map.new_class();
    let pyrenneans = map.new_class();
    let player = map.new_class();
    let hill = map.new_class();
    let forest = map.new_class();
    let water_class = map.new_class();
    let start_angle = map.random.angle();
    let ocean_angle = start_angle + map.random.float(-1, 1) * PI / 12.0;
    let mountain_length = map.tiles(0.68);
    let mountain_width = map.scale(15, 55);
    let mountain_peaks = 100.0 * map.scale(1, 10);
    let mountain_offset = map.random.float(-1, 1) * map.scale(1, 12);
    let passage_length = map.scale(8, 50);

    let terrain_per_height = [
        (height_grass, 5.0, grass, mid_range_cliffs),
        (height_grass_mid_range, 8.0, grass_mid_range, mid_range_cliffs),
        (height_grass_high_range, 8.0, grass_high_range, mid_range_cliffs),
        (height_high_rocks, 8.0, high_rocks, high_range_cliffs),
        (height_snowed_rocks, 7.0, snowed_rocks, high_range_cliffs),
        (f64::INFINITY, 6.0, top_snow_only, top_snow),
    ];

    map.log("Creating initial sinusoidal noise");
    let wave = map.scale(5, 30);
    let base_heights = Heights::new(map.size() as usize, |x, z| {
        if !map.is_tile(vec2(x, z)) {
            return height_init;
        }
        let waves = libm::cos(x as f64 / wave) + libm::sin(z as f64 / wave);
        let height = height_base + map.random.float(-1, 1) + map.scale(1, 3) * waves;
        map.set_height(vec2(x, z), height);
        height
    });

    let player_ids = map.players_by_team();
    let player_position = map.places_on_arcs(&player_ids, center, map.tiles(0.35), ocean_angle, 0.1 * PI, 0.9 * PI);

    map.place_bases(
        &Placement::new(player_ids, player_position),
        &Base {
            city: Some(City::new(road_wild, road)),
            animals: Some(Animals::chicken()),
            berries: Some(Berries::new(berry_bush)),
            mines: Some(Mines::new([metal_large, stone_large])),
            trees: Some(Trees::usual(pine)),
            decoration: Some(Decoration::new(grass_short)),
            ..Base::new(player, base_resource)
        },
    );
    map.progress(30);
    map.log("Creating the pyreneans");
    let mountain_vec = vec2(mountain_length, 0).rotate(-start_angle);
    let mountain_start = center - (mountain_vec / 2.0);
    let mountain_direction = mountain_vec.normalize();

    for peak in times(mountain_peaks) {
        let share = peak as f64 / mountain_peaks;
        let peak_height = map.random.float(0, 10);
        // Lower at both ends
        let strength = (0.2 - ((0.5 - share).abs() - 0.3).max(0.0)) * 5.0;

        let mut distance = 0.0;
        while distance < mountain_width {
            let rest = 2.0 * (1.0 - distance / mountain_width);
            let near_one = || rest - map.random.float(0.9, 1.1);
            let steepness = -(rest - 1.9) - 4.0 * near_one() * near_one() * near_one();

            for side in [-1.0, 1.0] {
                let place = (mountain_start
                    + mountain_direction * (share * mountain_length)
                    + vec2(mountain_offset, 0).rotate(-share * PI * 4.0)
                    + vec2(distance, 0).rotate(-start_angle - side * PI / 2.0))
                .round();
                let height = (height_mountain + peak_height + map.random.float(-9, 9)) * strength / (1.0 + libm::exp(steepness));
                map.set_height(place, base_heights.at(place.x as usize, place.y as usize) + height);
            }
            distance += 1.0 / 3.0;
        }
    }
    map.mark_heights(height_pyreneans, f64::INFINITY, Limits::Neither, pyrenneans);
    map.progress(40);
    map.log("Creating passages");
    let passage_location = 0.35;
    let passage_vec = mountain_direction.perpendicular() * passage_length;

    for pass_loc in [passage_location, 1.0 - passage_location] {
        for direction in [1.0, -1.0] {
            let passage_start = mountain_start + mountain_vec * pass_loc;
            let passage_end = passage_start + passage_vec * direction;

            map.create_passage(&Passage {
                start: passage_start,
                end: passage_end,
                start_height: Some(height_passage),
                start_width: 7.0,
                end_width: 7.0,
                smooth_width: 2.0,
                class: Some(pass),
                ..Passage::default()
            });
        }
    }
    map.progress(50);
    map.log("Smoothing the pyreneans");
    map.create_area(Everywhere, smooth(1, 0.3, 1), near(pyrenneans, 1));
    map.log("Creating oceans");
    for &ocean in &points_on_circle(2, ocean_angle, map.tiles(0.48), center).0 {
        map.create_area(
            clump(disk_area(map.tiles(0.18)), 0.9, 0.05, f64::INFINITY).at(ocean),
            (flat(height_ocean), mark(water_class)),
            ANYWHERE,
        );
    }

    map.log("Smoothing around the water");
    map.create_area(Everywhere, smooth(5, 0.9, 1), near(water_class, 5));
    map.progress(55);
    map.log("Creating hills");
    map.create_areas(
        clump(map.scale(60, 120), 0.3, 0.06, f64::INFINITY),
        (
            raise(height_offset_hill, 4).rough(height_offset_hill_random),
            cover(grass_specific),
            mark(hill),
        ),
        avoid![water_class, 5, player, 20, base_resource, 6, pyrenneans, 2],
        map.scale(5, 35),
    );

    map.log("Creating forests");
    map.create_areas(
        clump(map.scale(40, 115) * PI, 0.2, 0.1, f64::INFINITY),
        (
            layered(
                terrains![forest_transition, forest_land_very_light, forest_land_light, forest_land],
                &[map.scale(1, 2), map.scale(3, 6), map.scale(3, 6)],
            ),
            mark(forest),
        ),
        avoid![player, 20, pyrenneans, 0, forest, 7, water_class, 2],
        map.scale(8, 40).floor(),
    );
    map.progress(60);
    map.log("Creating lone trees");
    let lone_trees = group([item(pine, 1, 2, 1, 3), item(beech, 1, 2, 1, 3)]).marking(forest);
    map.scatter(
        &lone_trees,
        avoid![water_class, 3, forest, 1, player, 8, pyrenneans, 1],
        map.scale(80, 400),
    );

    map.log("Painting terrain by height and slope");
    let mut lowest = f64::NEG_INFINITY;
    for (highest, steepness, ground, cliffs) in terrain_per_height {
        let place = near(pyrenneans, 2) & height(lowest, highest);
        map.create_area(Everywhere, cover(ground), &place & slope(f64::NEG_INFINITY, steepness));
        map.create_area(Everywhere, cover(cliffs), &place & slope(steepness, f64::INFINITY));
        lowest = highest;
    }

    let shore_terrain = |position| {
        let gentle = |terrain: Terrain| Some(if map.slope(position) < 2.5 { terrain } else { mid_range_cliffs });
        match map.height(position) {
            height if height <= height_water_terrain => Some(water),
            height if height <= height_sand && near(water_class, 2).allows(map, position) => gentle(sand),
            height if height <= height_sand_transition && near(water_class, 3).allows(map, position) => gentle(sand_transition),
            _ => None,
        }
    };
    for x in times(map.size()) {
        for z in times(map.size()) {
            if let Some(terrain) = shore_terrain(vec2(x, z)) {
                map.cover(vec2(x, z), terrain);
            }
        }
    }

    map.log("Creating dirt patches");
    for size in [map.scale(3, 20), map.scale(5, 40), map.scale(8, 60)] {
        map.create_areas(
            clump(size, 0.3, 0.06, 0.5),
            (cover(dirty_grass), mark(dirt)),
            avoid![water_class, 3, forest, 0, pyrenneans, 5, hill, 0, dirt, 5, player, 6],
            map.scale(15, 45),
        );
    }

    map.log("Creating grass patches");
    for size in [map.scale(2, 32), map.scale(3, 48), map.scale(5, 80)] {
        map.create_areas(
            clump(size, 0.3, 0.06, 0.5),
            cover(lush_grass),
            avoid![water_class, 3, forest, 0, pyrenneans, 5, hill, 0, dirt, 5, player, 6],
            map.scale(15, 45),
        );
    }

    map.progress(70);

    // making more in dirt areas so as to appear different
    map.log("Creating small grass tufts");
    let things = group([item(grass_short, 1, 2, 0, 1).turned(-PI / 8.0, PI / 8.0)]).overlapping();
    map.scatter(
        &things,
        avoid![water_class, 2, hill, 2, player, 5, dirt, 0, pyrenneans, 2],
        map.scale(13, 200),
    );
    map.scatter(&things, stay![dirt, 1], map.scale(13, 200));
    map.log("Creating large grass tufts");
    let things = group([
        item(grass_actor, 2, 4, 0, 1.8).turned(-PI / 8.0, PI / 8.0),
        item(grass_short, 3, 6, 1.2, 2.5).turned(-PI / 8.0, PI / 8.0),
    ])
    .overlapping();
    map.scatter(
        &things,
        avoid![water_class, 3, hill, 2, player, 5, dirt, 1, forest, 0, pyrenneans, 2],
        map.scale(13, 200),
    );
    map.scatter(&things, stay![dirt, 1], map.scale(13, 200));
    map.progress(75);
    map.log("Creating bushes");
    map.scatter(
        &group([item(bush_medium, 1, 2, 0, 2), item(bush_small, 2, 4, 0, 2)]).overlapping(),
        avoid![water_class, 2, player, 1, pyrenneans, 1],
        map.scale(13, 200),
    );
    map.progress(80);
    map.log("Creating metal mines");
    map.create_metal_mines(
        metal_small,
        metal_large,
        metal,
        avoid![water_class, 2, forest, 0, player, map.scale(15, 25), pyrenneans, 3],
        1,
    );

    map.log("Creating stone mines");
    map.create_stone_mines(
        stone_small,
        stone_large,
        rock,
        avoid![water_class, 2, forest, 0, player, map.scale(15, 25), pyrenneans, 3, metal, 10],
        1,
    );

    map.progress(85);
    map.log("Creating small decorative rocks");
    map.scatter(
        &group([item(rock_medium, 1, 3, 0, 1)]),
        avoid![water_class, 0, forest, 0, player, 0],
        map.scale(16, 262),
    );
    map.log("Creating large decorative rocks");
    map.scatter(
        &group([item(rock_large, 1, 2, 0, 1), item(rock_medium, 1, 3, 0, 2)]),
        avoid![water_class, 0, forest, 0, player, 0],
        map.scale(8, 131),
    );
    map.progress(90);
    map.log("Creating deer");
    map.scatter(
        &group([item(deer, 5, 7, 0, 4)]).marking(food),
        avoid![water_class, 3, forest, 0, player, 20, pyrenneans, 1, food, 15],
        3 * player_count,
    );

    map.log("Creating rabbit");
    map.scatter(
        &group([item(rabbit, 2, 3, 0, 2)]).marking(food),
        avoid![water_class, 3, forest, 0, player, 20, pyrenneans, 1, food, 15],
        3 * player_count,
    );

    map.log("Creating berry bush");
    map.scatter(
        &group([item(berry_bush, 5, 7, 0, 4)]).marking(food),
        avoid![water_class, 3, forest, 0, player, 20, pyrenneans, 1, food, 10],
        map.random.whole(1, 4) * player_count as f64 + 2.0,
    );

    map.log("Creating fish");
    map.scatter(
        &group([item(fish, 2, 3, 0, 2)]).marking(food),
        avoid![food, 10] & stay![water_class, 2],
        50 * player_count,
    );
    map.place_nomads(player, avoid![water_class, 4, pyrenneans, 4, forest, 1, metal, 4, rock, 4, food, 2]);
    map.set_sun_elevation(PI * map.random.float(1.0 / 5.0, 1.0 / 3.0));
    map.set_sun_rotation(map.random.angle());
    map.set_sky("cumulus");
    map.set_sun_color(0.73, 0.73, 0.65);
    map.set_ambient_color(0.45, 0.45, 0.50);
    map.set_water_color(0.263, 0.353, 0.616);
    map.set_water_tint(0.104, 0.172, 0.563);
    map.set_water_waviness(5);
    map.set_water_type("ocean");
    map.set_water_murkiness(0.83);
    map.set_water_height(height_water_level);
}
