//! Fields of Meroë: The “Island of Meroë”, a vast peninsula flanked by the Nile and Atbarah rivers, formed the heartland of ancient Kush.
use super::common::*;

pub fn generate(map: &RandomMap) {
    let biome = map.biome();
    let lush = "desert_grass_a";
    let s_lush = "desert_grass_a_sand";
    let farmland = "desert_farmland";
    let road = "savanna_tile_a";
    let road_wild = "desert_city_tile";
    let river_bank = "savanna_riparian_wet";
    let forest_floor = "savanna_forestfloor_b";
    let baobab = "gaia/tree/baobab";
    let acacia = "gaia/tree/acacia";
    let date_palm = "gaia/tree/date_palm";
    let s_date_palm = "gaia/tree/cretan_date_palm_short";
    let gazelle = "gaia/fauna_gazelle";
    let giraffe = "gaia/fauna_giraffe";
    let lion = "gaia/fauna_lion";
    let fish = "gaia/fish/generic";
    let hawk = "birds/buzzard";
    let stone_large = "gaia/rock/savanna_large";
    let stone_small = "gaia/rock/desert_small";
    let metal_large = "gaia/ore/savanna_large";
    let metal_small = "gaia/ore/desert_small";
    let house = "structures/kush/house";
    let farmstead = "structures/kush/farmstead";
    let field = "structures/kush/field";
    let pyramid = "structures/kush/pyramid_small";
    let pyramid_large = "structures/kush/pyramid_large";
    let kush_units = if map.settings.nomad {
        "units/kush/support_civilian"
    } else {
        "units/kush/infantry_javelineer_merc_e"
    };
    let bushes = [biome.actor("bushA"), biome.actor("bushB")];
    let reeds = "actor|props/flora/reeds_pond_lush_a.xml";
    let rock_b = "actor|geology/shoreline_large.xml";
    let rock_c = "actor|geology/shoreline_small.xml";
    let forest_p = mix![grown(forest_floor, acacia), forest_floor];
    let height_sea_ground = biome.height("seaGround");
    let height_reeds_depth = -2.5;
    let height_cataract = -1.0;
    let height_shore = 1.0;
    let height_land = 2.0;
    let height_dunes = 11.0;
    let height_offset_bump = 1.4;
    let height_offset_bump_passage = 4.0;
    map.start(height_land, biome.terrain("mainDirt"));
    let player_count = map.player_count();
    let center = map.center();
    let player = map.new_class();
    let kushite_villages = map.new_class();
    let river = map.new_class();
    let shore = map.new_class();
    let dunes = map.new_class();
    let forest = map.new_class();
    let rock = map.new_class();
    let metal = map.new_class();
    let food = map.new_class();
    let base_resource = map.new_class();
    let rain = map.new_class();
    let cataract = map.new_class();

    let village_buildings = [
        (house, vec2(5, 5)),
        (house, vec2(5, 0)),
        (house, vec2(5, -5)),
        (farmstead, vec2(-5, 0)),
        (field, vec2(-5, 5)),
        (field, vec2(-5, -5)),
        (pyramid, vec2(0, -5)),
    ];

    let river_textures = [
        (map.tiles(0), map.tiles(0.04), lush, shore),
        (map.tiles(0.04), map.tiles(0.06), s_lush, shore),
    ];

    let river_angle = PI / 5.0;

    map.create_river(&River {
        start: vec2(map.tiles(0.25), map.size()).rotate_around(river_angle, center),
        end: vec2(map.tiles(0.25), 0).rotate_around(river_angle, center),
        width: map.scale(12, 36),
        fade: map.scale(3, 12),
        deviation: 1.0,
        bed: height_sea_ground,
        land: height_shore,
        meander_short: 14.0,
        meander_long: 18.0,
        in_water: Some(&|position, _, _| {
            map.mark(river, position);
            map.cover(position, river_bank.into());
        }),
        on_land: Some(&|position, shore_dist1, shore_dist2| {
            for (left, right, terrain, tile_class) in river_textures {
                if left < shore_dist1 && shore_dist1 < right || left < -shore_dist2 && -shore_dist2 < right {
                    map.mark(tile_class, position);
                    map.cover(position, terrain.into());
                }
            }
        }),
        ..River::default()
    });
    map.progress(10);
    map.log("Creating cataracts");
    for x in [map.tiles(map.random.float(0.15, 0.25)), map.tiles(map.random.float(0.75, 0.85))] {
        let angle_passage = river_angle + PI / 2.0 * map.random.float(0.8, 1.2);

        let area_passage = &[map.create_area(
            path(
                vec2(x, 0).rotate_around(angle_passage, center),
                vec2(x, map.size()).rotate_around(angle_passage, center),
                map.scale(20, 30),
                0,
                1,
                0,
                0,
                f64::INFINITY,
            ),
            (level(height_cataract, 2), mark(cataract)),
            height(f64::NEG_INFINITY, 0),
        )];

        map.create_areas_in(
            area_passage,
            clump(4, 0.4, 0.6, 0.5),
            raise(height_offset_bump_passage, 2),
            ANYWHERE,
            (map.scale(15, 30), 20),
        );

        map.place_groups_in(area_passage, &group([item(reeds, 2, 4, 0, 1)]), ANYWHERE, (map.scale(20, 50), 20));
    }

    let players = map.place_at_random(&map.players_by_team(), avoid![river, 15, player, 30]);
    map.place_bases(
        &players,
        &Base {
            class: None,
            city: Some(City {
                border: 3.0,
                radius: Some(10.0),
                ..City::new(road_wild, road).with(mark(player))
            }),
            animals: Some(Animals::chicken()),
            berries: Some(Berries::new(biome.object("berry"))),
            mines: Some(Mines {
                around: vec![any_item(&bushes, 2, 4, 2, 3)],
                ..Mines::new([metal_large.into(), BaseMine::Formation(stone_small, biome.terrain("secondaryDirt"))])
            }),
            trees: Some(Trees::new(map.random.pick(&[baobab, acacia]), 3)),
            ..Base::new(base_resource, base_resource)
        },
    );
    map.progress(15);
    map.log("Getting random coordinates for Kushite settlements");
    let mut kushite_town_positions = Vec::new();
    for _ in times(map.scale(3, 10)) {
        let coordinate = map.random_place(true);
        if avoid![player, 40, forest, 5, kushite_villages, 50, river, 15].allows(map, coordinate) {
            kushite_town_positions.push(coordinate);
            map.create_area(
                clump(40, 0.6, 0.3, f64::INFINITY).at(coordinate),
                (cover(road), mark(kushite_villages)),
                ANYWHERE,
            );
        }
    }

    map.log("Placing the Kushite buildings");
    for &coordinate in &kushite_town_positions {
        for (building, offset) in village_buildings {
            map.place(building, 0, coordinate + offset, PI);
        }

        map.place_group(
            &group([item(kush_units, 5, 7, 1, 2)]).marking(kushite_villages),
            coordinate,
            ANYWHERE,
        );
    }

    map.log("Creating kushite pyramids");
    map.place_groups(
        &group([item(pyramid_large, 1, 1, 0, 1)]).marking(kushite_villages),
        avoid![player, 20, forest, 5, kushite_villages, 30, river, 10],
        (map.scale(1, 7), 200),
    );
    map.progress(20);
    map.log("Creating bumps");
    map.create_areas(
        clump(map.scale(20, 50), 0.3, 0.06, 1),
        raise(height_offset_bump, 2),
        avoid![player, 5, kushite_villages, 10, river, 20].remembered(map),
        map.scale(300, 800),
    );

    map.log("Creating dunes");
    map.create_areas(
        chain(1, map.scale(4, 6).floor(), map.scale(5, 15).floor(), 0.5),
        (level(height_dunes, 2), mark(dunes)),
        avoid![player, 3, river, 20, dunes, 10, kushite_villages, 10],
        map.scale(1, 3) * player_count as f64 * 3.0,
    );

    map.progress(25);
    let (forest_trees, straggler_trees) = map.tree_counts(400, 2000, 0.7);
    map.create_forests(
        Forest::new(biome.terrain("mainDirt").first(), forest_floor, forest_floor, forest_p, forest_p),
        avoid![player, 20, forest, 20, dunes, 2, river, 20, kushite_villages, 10],
        forest,
        forest_trees,
    );
    map.progress(40);
    map.log("Creating dirt patches");
    for size in [map.scale(3, 6), map.scale(5, 10), map.scale(8, 21)] {
        map.create_areas(
            chain(1, map.scale(3, 5).floor(), size, 0.5),
            layered(terrains![biome.terrain("secondaryDirt"), biome.dirt], &[1.0]),
            avoid![dunes, 0, forest, 0, player, 5, river, 10],
            map.scale(50, 90),
        );
    }

    map.log("Creating patches of farmland");
    for size in [map.scale(30, 40), map.scale(35, 50)] {
        map.create_areas(
            clump(size, 0.4, 0.6, 0),
            cover(farmland),
            avoid![dunes, 3, forest, 3, player, 5, kushite_villages, 5, river, 10],
            map.scale(1, 10),
        );
    }
    map.progress(60);
    map.log("Creating stone mines");
    map.place_groups(
        &group([
            item(stone_small, 0, 2, 0, 4).turned(0, 2.0 * PI).apart(1),
            item(stone_large, 1, 1, 0, 4).turned(0, 2.0 * PI).apart(4),
        ])
        .marking(rock),
        avoid![
            river, 4, cataract, 4, player, 20, rock, 15, kushite_villages, 5, dunes, 2, forest, 4
        ],
        (map.scale(2, 8), 50),
    );

    map.log("Creating small stone quarries");
    map.place_groups(
        &group([item(stone_small, 2, 5, 1, 3).turned(0, 2.0 * PI).apart(1)]).marking(rock),
        avoid![
            river, 4, cataract, 4, player, 20, rock, 15, kushite_villages, 5, dunes, 2, forest, 4
        ],
        (map.scale(2, 8), 50),
    );

    map.log("Creating metal mines");
    map.place_groups(
        &group([
            item(metal_small, 0, 2, 0, 4).turned(0, 2.0 * PI).apart(1),
            item(metal_large, 1, 1, 0, 4).turned(0, 2.0 * PI).apart(4),
        ])
        .marking(metal),
        avoid![
            river, 4, cataract, 4, player, 20, rock, 10, metal, 15, kushite_villages, 5, dunes, 2, forest, 4
        ],
        (map.scale(2, 8), 50),
    );

    map.log("Creating small metal quarries");
    map.place_groups(
        &group([item(metal_small, 2, 5, 1, 3).turned(0, 2.0 * PI).apart(1)]).marking(metal),
        avoid![
            river, 4, cataract, 4, player, 20, rock, 10, metal, 15, kushite_villages, 5, dunes, 2, forest, 4
        ],
        (map.scale(2, 8), 50),
    );
    map.progress(70);
    map.log("Creating gazelle");
    map.place_groups(
        &group([item(gazelle, 4, 6, 1, 4)]).marking(food),
        avoid![
            forest, 0, kushite_villages, 10, player, 5, dunes, 1, food, 25, river, 2, metal, 4, rock, 4
        ],
        (2 * player_count, 50),
    );

    map.log("Creating giraffe");
    map.place_groups(
        &group([item(giraffe, 4, 6, 1, 4)]).marking(food),
        avoid![
            forest, 0, kushite_villages, 10, player, 5, dunes, 1, food, 25, river, 2, metal, 4, rock, 4
        ],
        (2 * player_count, 50),
    );

    map.log("Creating lions");
    if !map.settings.nomad {
        map.place_groups(
            &group([item(lion, 2, 3, 0, 2)]).marking(food),
            avoid![
                forest, 0, kushite_villages, 10, player, 5, dunes, 1, food, 25, river, 2, metal, 4, rock, 4
            ],
            (3 * player_count, 50),
        );
    }

    map.log("Creating hawk");
    for _ in times(map.scale(1, 3)) {
        map.place_anywhere(hawk, 0, center, map.random.angle());
    }

    map.log("Creating fish");
    map.place_groups(
        &group([item(fish, 1, 2, 0, 1)]).marking(food),
        stay![river, 4] & avoid![food, 16, cataract, 10],
        (map.scale(15, 80), 50),
    );
    map.progress(80);

    map.create_straggler_trees(
        &[baobab, acacia],
        avoid![
            forest, 3, food, 1, dunes, 1, player, 1, metal, 6, rock, 6, river, 15, kushite_villages, 15
        ],
        forest,
        straggler_trees,
    );

    map.create_straggler_trees(
        &[baobab, acacia],
        avoid![
            forest, 1, food, 1, dunes, 3, player, 1, metal, 6, rock, 6, river, 15, kushite_villages, 15
        ],
        forest,
        straggler_trees * (if map.settings.nomad { 3.0 } else { 1.0 }),
    );

    map.create_straggler_trees(
        &[date_palm, s_date_palm],
        avoid![player, 5, food, 1] & stay![shore, 2],
        forest,
        straggler_trees * 10.0,
    );

    map.progress(90);
    map.log("Creating reeds on the shore");
    map.place_groups(
        &group([item(reeds, 3, 5, 0, 1)]),
        height(height_reeds_depth, height_shore) & avoid![cataract, 2],
        (map.scale(500, 1000), 50),
    );

    map.log("Creating small decorative rocks");
    map.place_groups(
        &group([item(biome.actor("rock"), 2, 4, 0, 1)]),
        avoid![forest, 0, player, 0, dunes, 0, river, 5, cataract, 5, metal, 4, rock, 4],
        (map.scale(16, 262), 50),
    );
    map.place_groups(
        &group([item(rock_b, 1, 2, 0, 1), item(rock_c, 1, 3, 0, 1)]),
        near(cataract, 5) & height(f64::NEG_INFINITY, height_shore),
        (map.scale(30, 50), 50),
    );

    map.log("Creating bushes");
    map.place_groups(
        &group([item(biome.actor("bushB"), 1, 2, 0, 1), item(biome.actor("bushA"), 1, 3, 0, 2)]),
        avoid![forest, 0, player, 0, dunes, 0, river, 15, metal, 4, rock, 4],
        (map.scale(50, 500), 50),
    );
    map.progress(95);
    map.log("Creating rain drops");
    if !biome.actor("rain").is_empty() {
        map.place_groups(
            &group([item(biome.actor("rain"), 1, 1, 1, 4)]).marking(rain),
            avoid![rain, 5],
            map.scale(60, 200),
        );
    }
    map.progress(98);

    map.place_nomads(
        player,
        avoid![forest, 1, kushite_villages, 18, metal, 4, rock, 4, dunes, 4, food, 2, river, 5],
    );

    map.set_sun_elevation(PI / 8.0);
    map.set_sun_rotation(map.random.angle());
    map.set_sun_color(0.746, 0.718, 0.539);
    map.set_water_color(0.292, 0.347, 0.691);
    map.set_water_tint(0.550, 0.543, 0.437);
    map.set_fog_color(0.8, 0.76, 0.61);
    map.set_fog_thickness(0.2);
    map.set_fog_factor(0.2);
    map.set_effect("hdr");
    map.set_contrast(0.65);
    map.set_saturation(0.42);
    map.set_bloom(0.6);
}
