//! Latium: The Italian peninsula Latium is the region of central western Italy in which the city of Rome was founded and grew to be the
//! capital city of the Roman Empire.
use super::common::*;

pub fn generate(map: &RandomMap) {
    let ocean_depths = "medit_sea_depths";
    let ocean_rock_deep = "medit_sea_coral_deep";
    let ocean_rock_shallow = "medit_rocks_wet";
    let ocean_coral = "medit_sea_coral_plants";
    let beach_wet = "medit_sand_wet";
    let beach_dry = "medit_sand";
    let beach_grass = "medit_rocks_grass";
    let beach_cliff = "medit_dirt";
    let city = "medit_city_tile";
    let grass_dry = mix!["medit_grass_field_brown", "medit_grass_field_dry", "medit_grass_field_b"];
    let grass = mix!["medit_grass_field_dry", "medit_grass_field_brown", "medit_grass_field_b"];
    let grass_shrubs = mix!["medit_grass_shrubs", "medit_grass_flowers"];
    let grass_rock = mix!["medit_rocks_grass"];
    let dirt = "medit_dirt";
    let dirt_cliff = "medit_cliff_italia";
    let grass_cliff = "medit_cliff_italia_grass";
    let cliff = mix!["medit_cliff_italia", "medit_cliff_italia", "medit_cliff_italia_grass"];
    let forest_floor = "medit_grass_wild";
    let beech = "gaia/tree/euro_beech";
    let berry_bush = "gaia/fruit/berry_01";
    let carob = "gaia/tree/carob";
    let cypress1 = "gaia/tree/cypress";
    let cypress2 = "gaia/tree/cypress";
    let lombardy_poplar = "gaia/tree/poplar_lombardy";
    let palm = "gaia/tree/medit_fan_palm";
    let pine = "gaia/tree/aleppo_pine";
    let deer = "gaia/fauna_deer";
    let fish = "gaia/fish/generic";
    let sheep = "gaia/fauna_sheep";
    let stone_large = "gaia/rock/mediterranean_large";
    let stone_small = "gaia/rock/mediterranean_small";
    let metal_large = "gaia/ore/mediterranean_large";
    let bush_med_dry = "actor|props/flora/bush_medit_me_dry.xml";
    let bush_med = "actor|props/flora/bush_medit_me.xml";
    let bush_small = "actor|props/flora/bush_medit_sm.xml";
    let bush_small_dry = "actor|props/flora/bush_medit_sm_dry.xml";
    let grass_actor = "actor|props/flora/grass_soft_large_tall.xml";
    let grass_dry_actor = "actor|props/flora/grass_soft_dry_large_tall.xml";
    let rock_large = "actor|geology/stone_granite_large.xml";
    let rock_med = "actor|geology/stone_granite_med.xml";
    let rock_small = "actor|geology/stone_granite_small.xml";
    let palm_forest = mix![grown(forest_floor, palm), grass];
    let pine_forest = mix![grown(forest_floor, pine), grass];
    let poplar_forest = mix![grown(forest_floor, lombardy_poplar), grass];
    let main_forest = mix![grown(forest_floor, carob), grown(forest_floor, beech), grass, grass];
    let height_sea_ground = -16.0;
    let height_land = 0.0;
    let height_player = 5.0;
    let height_hill = 12.0;
    map.start(height_land, grass);
    let player_count = map.player_count();
    let center = map.center();
    let water = map.new_class();
    let cliff_class = map.new_class();
    let forest = map.new_class();
    let metal = map.new_class();
    let rock = map.new_class();
    let food = map.new_class();
    let player = map.new_class();
    let base_resource = map.new_class();
    let water_width = 0.1;
    map.log("Creating players");
    let start_angle = if map.random.coin() { 0.0 } else { PI / 2.0 };
    let player_position = map.places_on_lines(start_angle + PI / 2.0, center, map.tiles(map.random.float(0.42, 0.46)));

    let distance_to_players = |x, z| {
        let mut r = f64::INFINITY;
        for &position in &player_position {
            let dx = x - map.share(position.x);
            let dz = z - map.share(position.y);
            r = r.min(dx * dx + dz * dz);
        }
        r.sqrt()
    };

    let player_nearness = |x, z| {
        let d = map.tiles(distance_to_players(x, z));

        if d < 13.0 {
            return 0.0;
        }

        if d < 19.0 {
            return (d - 13.0) / (19.0 - 13.0);
        }

        1.0
    };

    for x in [0.0, map.size()] {
        map.create_river(&River {
            parallel: true,
            start: vec2(x, map.size()).rotate_around(start_angle, center),
            end: vec2(x, 0).rotate_around(start_angle, center),
            width: 2.0 * map.tiles(water_width),
            fade: 16.0,
            bed: height_sea_ground,
            land: height_land,
            in_water: Some(&|position, _, _| {
                map.mark(water, position);
            }),
            ..River::default()
        });
    }
    map.progress(10);
    map.log("Painting elevation");
    let noise0 = Noise::new(&map.random, map.scale(4, 16));
    let noise1 = Noise::new(&map.random, map.scale(8, 32));
    let noise2 = Noise::new(&map.random, map.scale(15, 60));
    let noise2a = Noise::new(&map.random, map.scale(20, 80));
    let noise2b = Noise::new(&map.random, map.scale(35, 140));
    let noise3 = Noise::new(&map.random, map.scale(4, 16));
    let noise4 = Noise::new(&map.random, map.scale(6, 24));
    let noise5 = Noise::new(&map.random, map.scale(11, 44));

    for ix in 0..=map.size().ceil() as usize {
        for iz in 0..=map.size().ceil() as usize {
            let position = vec2(ix, iz);
            let x = ix as f64 / (map.size() + 1.0);
            let z = iz as f64 / (map.size() + 1.0);
            let pn = player_nearness(x, z);
            let c = if start_angle != 0.0 { z } else { x };
            let dist_to_water = if map.is_marked(water, position) {
                0.0
            } else {
                0.5 - water_width - (c - 0.5).abs()
            };
            let mut h = if dist_to_water != 0.0 {
                height_hill * (1.0 - (c - 0.5).abs() / (0.5 - water_width))
            } else {
                map.height(position)
            };

            // add some base noise
            let mut base_noise = 16.0 * noise0.at(x, z) + 8.0 * noise1.at(x, z) + 4.0 * noise2.at(x, z) - (16.0 + 8.0 + 4.0) / 2.0;
            if base_noise < 0.0 {
                base_noise *= pn;
                base_noise *= (dist_to_water / (0.5 - water_width)).max(0.1);
            }
            let old_h = h;
            h += base_noise;

            // add some higher-frequency noise on land
            if old_h > 0.0 {
                h += (0.4 * noise2a.at(x, z) + 0.2 * noise2b.at(x, z)) * (old_h / 10.0).min(1.0);
            }

            // create cliff noise
            if h > -10.0 {
                let mut cliff_noise = (noise3.at(x, z) + 0.5 * noise4.at(x, z)) / 1.5;
                if h < 1.0 {
                    let u = 1.0 - 0.3 * ((h - 1.0) / -10.0);
                    cliff_noise *= u;
                }
                cliff_noise += 0.05 * dist_to_water / (0.5 - water_width);
                if cliff_noise > 0.6 {
                    let u = 0.8 * (cliff_noise - 0.6);
                    cliff_noise += u * noise5.at(x, z);
                    cliff_noise /= 1.0 + u;
                }
                cliff_noise -= 0.59;
                cliff_noise *= pn;
                if cliff_noise > 0.0 {
                    h += 19.0 * cliff_noise.min(0.045) / 0.045;
                }
            }
            map.set_height(position, h);
        }
    }
    map.progress(20);
    map.log("Painting terrain");
    let noise6 = Noise::new(&map.random, map.scale(10, 40));
    let noise7 = Noise::new(&map.random, map.scale(20, 80));
    let noise8 = Noise::new(&map.random, map.scale(13, 52));
    let noise9 = Noise::new(&map.random, map.scale(26, 104));
    let noise10 = Noise::new(&map.random, map.scale(50, 200));

    for ix in times(map.size()) {
        for iz in times(map.size()) {
            let position = vec2(ix, iz);
            let x = ix as f64 / (map.size() + 1.0);
            let z = iz as f64 / (map.size() + 1.0);
            let pn = player_nearness(x, z);

            // Compute height difference
            let mut min_h = f64::INFINITY;
            let mut max_h = f64::NEG_INFINITY;
            for corner in [vec2(0, 0), vec2(1, 0), vec2(0, 1), vec2(1, 1)] {
                let corner_height = map.height(position + corner);
                min_h = min_h.min(corner_height);
                max_h = max_h.max(corner_height);
            }
            let diff_h = max_h - min_h;

            // figure out if we're at the top of a cliff using min
            // adjacent height
            let mut min_adj_height = min_h;
            if max_h > 15.0 {
                let max_nx = (ix as f64 + 2.0).min(map.size());
                let max_nz = (iz as f64 + 2.0).min(map.size());
                let mut nx = (ix as f64 - 1.0).max(0.0);
                while nx <= max_nx {
                    let mut nz = (iz as f64 - 1.0).max(0.0);
                    while nz <= max_nz {
                        min_adj_height = min_adj_height.min(map.height(vec2(nx, nz)));
                        nz += 1.0;
                    }
                    nx += 1.0;
                }
            }

            // choose a terrain based on elevation
            let mut t = grass;

            // water
            if max_h < -12.0 {
                t = ocean_depths.into();
            } else if max_h < -8.8 {
                t = ocean_rock_deep.into();
            } else if max_h < -4.7 {
                t = ocean_coral.into();
            } else if max_h < -2.8 {
                t = ocean_rock_shallow.into();
            } else if max_h < 0.9 && min_h < 0.35 {
                t = beach_wet.into();
            } else if max_h < 1.5 && min_h < 0.9 {
                t = beach_dry.into();
            } else if max_h < 2.3 && min_h < 1.3 {
                t = beach_grass.into();
            }

            if min_h < 0.0 {
                map.mark(water, position);
            }

            // cliffs
            if diff_h > 2.9 && min_h > -7.0 {
                t = cliff;
                map.mark(cliff_class, position);
            } else if diff_h > 2.5 && min_h > -5.0 || max_h - min_adj_height > 2.9 && min_h > 0.0 {
                if min_h < -1.0 {
                    t = cliff;
                } else if min_h < 0.5 {
                    t = beach_cliff.into();
                } else {
                    t = mix![dirt_cliff, grass_cliff, grass_cliff, grass_rock, cliff];
                }

                map.mark(cliff_class, position);
            }

            // Don't place resources onto potentially impassable mountains
            if min_h >= 20.0 {
                map.mark(cliff_class, position);
            }

            // forests
            if map.height(position) < 11.0 && diff_h < 2.0 && min_h > 1.0 {
                let forest_noise = (noise6.at(x, z) + 0.5 * noise7.at(x, z)) / 1.5 * pn - 0.59;

                // Thin out trees a bit
                if forest_noise > 0.0 && map.random.coin() {
                    if (4.0..11.0).contains(&min_h) {
                        let type_noise = noise10.at(x, z);

                        if type_noise < 0.43 && forest_noise < 0.05 {
                            t = poplar_forest;
                        } else if type_noise < 0.63 {
                            t = main_forest;
                        } else {
                            t = pine_forest;
                        }

                        map.mark(forest, position);
                    } else if min_h < 4.0 {
                        t = palm_forest;
                        map.mark(forest, position);
                    }
                }
            }

            // grass variations
            if t == grass {
                let grass_noise = (noise8.at(x, z) + 0.6 * noise9.at(x, z)) / 1.6;
                if grass_noise < 0.3 {
                    t = if diff_h > 1.2 { dirt_cliff.into() } else { dirt.into() };
                } else if grass_noise < 0.34 {
                    t = if diff_h > 1.2 { grass_cliff.into() } else { grass_dry };
                    if diff_h < 0.5 && map.random.chance(0.02) {
                        map.place_anywhere(
                            grass_dry_actor,
                            0,
                            position + vec2(map.random.float(0, 1), map.random.float(0, 1)),
                            map.random.angle(),
                        );
                    }
                } else if grass_noise > 0.61 {
                    t = if diff_h > 1.2 { grass_rock } else { grass_shrubs };
                } else if diff_h < 0.5 && map.random.chance(0.02) {
                    map.place_anywhere(
                        grass_actor,
                        0,
                        position + vec2(map.random.float(0, 1), map.random.float(0, 1)),
                        map.random.angle(),
                    );
                }
            }

            map.cover(position, t);
        }
    }

    map.progress(30);

    // No decoratives
    map.place_bases(
        &Placement::new(map.players_alternating(), player_position),
        &Base {
            constraint: avoid![cliff_class, 4],
            city: Some(City {
                border: 4.0,
                radius: Some(11.0),
                ..City::new(grass, city).with(level(height_player, 2))
            }),
            animals: Some(Animals::chicken()),
            berries: Some(Berries {
                distance: 9.0,
                ..Berries::new(berry_bush)
            }),
            mines: Some(Mines::new([metal_large, stone_large])),
            trees: Some(Trees {
                distance: (10.0, 11.0),
                ..Trees::new(palm, 5)
            }),
            ..Base::new(player, base_resource)
        },
    );
    map.progress(40);
    map.log("Creating bushes");
    map.scatter(
        &group([
            item(bush_small, 0, 2, 0, 2),
            item(bush_small_dry, 0, 2, 0, 2),
            item(bush_med, 0, 1, 0, 2),
            item(bush_med_dry, 0, 1, 0, 2),
        ])
        .overlapping(),
        avoid![water, 4, cliff_class, 2],
        map.scale(9, 146),
    );
    map.progress(45);
    map.log("Creating rocks");
    map.scatter(
        &group([
            item(rock_small, 0, 3, 0, 2),
            item(rock_med, 0, 2, 0, 2),
            item(rock_large, 0, 1, 0, 2),
        ])
        .overlapping(),
        avoid![water, 2, cliff_class, 1],
        map.scale(9, 146),
    );
    map.progress(50);
    map.log("Creating large stone mines");
    map.scatter(
        &group([
            item(stone_small, 0, 2, 0, 4).turned(0, 2.0 * PI).apart(1),
            item(stone_large, 1, 1, 0, 4).turned(0, 2.0 * PI).apart(4),
        ])
        .marking(rock),
        avoid![water, 1, forest, 4, player, 40, rock, 60, metal, 10, cliff_class, 3],
        map.scale(4, 16),
    );

    map.log("Creating small stone mines");
    map.place_groups(
        &group([item(stone_small, 2, 5, 1, 3)]).marking(rock),
        avoid![forest, 4, water, 1, player, 40, rock, 30, metal, 10, cliff_class, 3],
        (map.scale(4, 16), 100),
    );
    map.log("Creating metal mines");
    map.place_groups(
        &group([item(metal_large, 1, 1, 0, 2)]).marking(metal),
        avoid![forest, 4, water, 1, player, 40, metal, 50, cliff_class, 3],
        (map.scale(4, 16), 100),
    );
    map.progress(60);

    map.create_straggler_trees(
        &[carob, beech, lombardy_poplar, lombardy_poplar, pine],
        avoid![water, 5, cliff_class, 4, forest, 2, player, 15, metal, 6, rock, 6],
        forest,
        map.scale(10, 190),
    );

    map.progress(70);
    map.log("Creating straggler cypresses");
    map.scatter(
        &group([item(cypress2, 1, 3, 0, 3), item(cypress1, 0, 2, 0, 2)]),
        avoid![water, 5, cliff_class, 4, forest, 2, player, 15, metal, 6, rock, 6],
        map.scale(5, 75),
    );
    map.progress(80);
    map.log("Creating sheep");
    map.scatter(
        &group([item(sheep, 2, 4, 0, 2)]).marking(food),
        avoid![water, 5, forest, 2, cliff_class, 1, player, 20, metal, 6, rock, 6, food, 8],
        3 * player_count,
    );
    map.progress(85);
    map.log("Creating fish");
    map.place_groups(
        &group([item(fish, 1, 1, 0, 1)]).marking(food),
        avoid![food, 10] & stay![water, 4] & height(f64::NEG_INFINITY, height_land),
        map.scale(45, 65),
    );

    map.progress(90);
    map.log("Creating deer");
    map.scatter(
        &group([item(deer, 5, 7, 0, 4)]).marking(food),
        avoid![water, 5, forest, 2, cliff_class, 1, player, 20, metal, 6, rock, 6, food, 8],
        3 * player_count,
    );
    map.progress(95);
    map.log("Creating berry bushes");
    map.scatter(
        &group([item(berry_bush, 5, 7, 0, 3)]).marking(food),
        avoid![water, 5, forest, 2, cliff_class, 1, player, 20, metal, 6, rock, 6, food, 8],
        1.5 * player_count as f64,
    );

    map.place_nomads(player, avoid![water, 4, cliff_class, 2, forest, 1, metal, 4, rock, 4, food, 2]);
    map.set_sky("sunny");
    map.set_water_color(0.024, 0.262, 0.224);
    map.set_water_tint(0.133, 0.325, 0.255);
    map.set_water_waviness(2.5);
    map.set_water_type("ocean");
    map.set_water_murkiness(0.8);
}
