//! The Nile: A calm wide river, representing the Nile River in Egypt, divides the map into western and eastern parts.
use super::common::*;

pub fn generate(map: &RandomMap) {
    let primary = "desert_sand_dunes_100";
    let city = "desert_city_tile";
    let city_plaza = "desert_city_tile_plaza";
    let fine_sand = "desert_sand_smooth";
    let forest_floor = "desert_forestfloor_palms";
    let grass = "desert_dirt_rough_2";
    let grass_sand50 = "desert_sand_dunes_50";
    let grass_sand25 = "desert_dirt_rough";
    let dirt = "desert_dirt_rough";
    let dirt_cracks = "desert_dirt_cracks";
    let shore = "desert_sand_wet";
    let lush = "desert_grass_a";
    let s_lush = "desert_grass_a_sand";
    let s_dry = "desert_plants_b";
    let berry_bush = "gaia/fruit/berry_01";
    let camel = "gaia/fauna_camel";
    let gazelle = "gaia/fauna_gazelle";
    let goat = "gaia/fauna_goat";
    let fish = "gaia/fish/tilapia";
    let stone_large = "gaia/rock/badlands_large";
    let stone_small = "gaia/rock/desert_small";
    let metal_large = "gaia/ore/desert_large";
    let date_palm = "gaia/tree/date_palm";
    let s_date_palm = "gaia/tree/cretan_date_palm_short";
    let obelisk = "structures/obelisk";
    let pyramid = "gaia/ruins/pyramid_minor";
    let wood_treasure = "gaia/treasure/wood";
    let food_treasure = "gaia/treasure/food_bin";
    let bush1 = "actor|props/flora/bush_desert_a.xml";
    let bush2 = "actor|props/flora/bush_desert_dry_a.xml";
    let bush3 = "actor|props/flora/bush_medit_sm_dry.xml";
    let bush4 = "actor|props/flora/plant_desert_a.xml";
    let decorative_rock = "actor|geology/stone_desert_med.xml";
    let reeds = "actor|props/flora/reeds_pond_lush_a.xml";
    let lillies = "actor|props/flora/water_lillies.xml";
    let forest = mix![grown(forest_floor, date_palm), grown(forest_floor, s_date_palm), forest_floor];
    let height_land = 1.0;
    let height_shore = 2.0;
    let height_ponds = -7.0;
    let height_sea_ground = -3.0;
    let height_offset_bump = 2.0;
    map.start(height_land, primary);
    let center = map.center();

    let plants = if map.size() < 256.0 {
        "actor|props/flora/grass_tropical.xml"
    } else {
        "actor|props/flora/grass_tropic_field_tall.xml"
    };

    let player_count = map.player_count();
    let player = map.new_class();
    let forest_class = map.new_class();
    let water = map.new_class();
    let dirt_class = map.new_class();
    let rock = map.new_class();
    let metal = map.new_class();
    let food = map.new_class();
    let base_resource = map.new_class();
    let grass_class = map.new_class();
    let desert = map.new_class();
    let pond = map.new_class();
    let shore_class = map.new_class();
    let treasure = map.new_class();
    let start_angle = map.random.angle();

    map.place_bases(
        &map.place_beside_river(start_angle, map.tiles(0.4)),
        &Base {
            city: Some(City::new(city_plaza, city)),
            animals: Some(Animals::chicken()),
            berries: Some(Berries::new(berry_bush)),
            mines: Some(Mines::new([metal_large, stone_large])),
            trees: Some(Trees::new(date_palm, 2)),
            decoration: Some(Decoration::new(bush1)),
            ..Base::new(player, base_resource)
        },
    );
    map.progress(30);

    // Distances from the shore and what is there
    let river_textures = [
        (map.tiles(0), map.tiles(0.04), Some(lush), shore_class),
        (map.tiles(0.04), map.tiles(0.06), Some(s_lush), shore_class),
        (map.tiles(0.06), map.tiles(0.09), Some(s_dry), shore_class),
        (map.tiles(0.25), map.tiles(0.5), None, desert),
    ];

    let plant_frequency = 2.0;
    let plant_id = std::cell::Cell::new(0.0);

    map.create_river(&River {
        parallel: true,
        start: vec2(center.x, map.size()).rotate_around(start_angle, center),
        end: vec2(center.x, 0).rotate_around(start_angle, center),
        width: map.tiles(0.1),
        fade: map.scale(3, 12),
        deviation: 0.5,
        bed: height_sea_ground,
        land: height_shore,
        meander_short: 12.0,
        meander_long: 50.0,
        in_water: Some(&|position, height, _| {
            map.mark(water, position);
            map.cover(position, shore.into());

            // Place river bushes
            if height <= -0.2 || height >= 0.1 {
                return;
            }

            if plant_id.get() % plant_frequency == 0.0 {
                map.place_anywhere(plants, 0, position, map.random.angle());
            }
            plant_id.set(plant_id.get() + 1.0);
        }),
        on_land: Some(&|position, shore_dist1, shore_dist2| {
            for (from, to, terrain, class) in river_textures {
                if from < shore_dist1 && shore_dist1 < to || from < -shore_dist2 && -shore_dist2 < to {
                    map.mark(class, position);
                    if let Some(terrain) = terrain {
                        map.cover(position, terrain.into());
                    }
                }
            }
        }),
        ..River::default()
    });
    map.progress(40);
    map.log("Creating bumps");
    map.create_areas(
        clump(map.scale(20, 50), 0.3, 0.06, f64::INFINITY),
        raise(height_offset_bump, 2),
        avoid![water, 2, player, 6],
        map.scale(100, 200),
    );

    map.log("Creating ponds");
    let num_lakes = round(map.scale(1, 4) * player_count as f64 / 2.0);
    let water_areas = map.create_areas(
        clump(map.scale(2, 5) * 50.0, 0.8, 0.1, f64::INFINITY),
        (cover(shore), level(height_ponds, 4), mark(pond)),
        avoid![player, 25, water, 20, pond, 10],
        num_lakes,
    );

    map.log("Creating reeds");
    map.scatter_in(&water_areas, &group([item(reeds, 1, 3, 0, 1)]), stay![pond, 1], num_lakes);
    map.log("Creating lillies");
    map.scatter_in(&water_areas, &group([item(lillies, 1, 3, 0, 1)]), stay![pond, 1], num_lakes);
    map.log("Creating forests");
    let (forest_trees, straggler_trees) = map.tree_counts(700, 3500, 0.5);
    let num = map.scale(10, 30);
    map.create_areas(
        clump(forest_trees / num, 0.15, 0.1, 0.5),
        (cover(mix![forest, forest_floor]), mark(forest_class)),
        avoid![player, 19, forest_class, 4, water, 1, desert, 5, pond, 2, base_resource, 3],
        (num, 50),
    );

    map.progress(50);
    map.log("Creating grass patches");
    for size in [map.scale(3, 48), map.scale(5, 84), map.scale(8, 128)] {
        map.create_areas(
            clump(size, 0.3, 0.06, 0.5),
            (
                layered(
                    terrains![
                        mix![grass, grass_sand50],
                        mix![grass_sand50, grass_sand25],
                        mix![grass_sand25, grass]
                    ],
                    &[1.0, 1.0],
                ),
                mark(dirt_class),
            ),
            avoid![
                forest_class, 0, grass_class, 5, player, 10, water, 1, dirt_class, 5, shore_class, 1, pond, 1
            ],
            map.scale(15, 45),
        );
    }
    map.progress(55);
    map.log("Creating dirt patches");
    for size in [map.scale(3, 48), map.scale(5, 84), map.scale(8, 128)] {
        map.create_areas(
            clump(size, 0.3, 0.06, 0.5),
            (
                layered(
                    terrains![mix![dirt, dirt_cracks], mix![dirt, fine_sand], mix![dirt_cracks, fine_sand]],
                    &[1.0, 1.0],
                ),
                mark(dirt_class),
            ),
            avoid![
                forest_class, 0, dirt_class, 5, player, 10, water, 1, grass_class, 5, shore_class, 1, pond, 1
            ],
            map.scale(15, 45),
        );
    }

    map.progress(60);
    map.log("Creating stone mines");
    map.scatter(
        &group([
            item(stone_small, 0, 2, 0, 4).turned(0, 2.0 * PI).apart(1),
            item(stone_large, 1, 1, 0, 4).turned(0, 2.0 * PI).apart(4),
        ])
        .marking(rock),
        avoid![forest_class, 1, player, 20, rock, 10, water, 1, pond, 1],
        map.scale(4, 16),
    );
    map.log("Creating small stone quarries");
    map.scatter(
        &group([item(stone_small, 2, 5, 1, 3)]).marking(rock),
        avoid![forest_class, 1, player, 20, rock, 10, water, 1, pond, 1],
        map.scale(4, 16),
    );
    map.log("Creating metal mines");
    map.scatter(
        &group([item(metal_large, 1, 1, 0, 4)]).marking(metal),
        avoid![forest_class, 1, player, 20, metal, 10, rock, 5, water, 1, pond, 1],
        map.scale(4, 16),
    );

    map.log("Creating stone mines");
    map.scatter(
        &group([
            item(stone_small, 0, 2, 0, 4).turned(0, 2.0 * PI).apart(1),
            item(stone_large, 1, 1, 0, 4).turned(0, 2.0 * PI).apart(4),
        ])
        .marking(rock),
        avoid![forest_class, 1, player, 20, rock, 10, water, 1, pond, 1] & stay![desert, 3],
        map.scale(6, 20),
    );

    map.log("Creating small stone quarries");
    map.scatter(
        &group([item(stone_small, 2, 5, 1, 3)]).marking(rock),
        avoid![forest_class, 1, player, 20, rock, 10, water, 1, pond, 1] & stay![desert, 3],
        map.scale(6, 20),
    );

    map.log("Creating metal mines");
    map.scatter(
        &group([item(metal_large, 1, 1, 0, 4)]).marking(metal),
        avoid![forest_class, 1, player, 20, metal, 10, rock, 5, water, 1, pond, 1] & stay![desert, 3],
        map.scale(6, 20),
    );

    map.progress(65);
    map.log("Creating small decorative rocks");
    map.scatter(
        &group([item(decorative_rock, 1, 3, 0, 1)]),
        avoid![water, 1, forest_class, 0, player, 0, pond, 1],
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
        avoid![water, 1, player, 0, pond, 1],
        map.scale(20, 180),
    );
    map.progress(70);
    map.log("Creating gazelles");
    map.scatter(
        &group([item(gazelle, 5, 7, 0, 4)]).marking(food),
        avoid![forest_class, 0, player, 20, water, 1, food, 10, desert, 5, pond, 1],
        3.0 * map.scale(5, 20),
    );

    map.log("Creating goats");
    map.scatter(
        &group([item(goat, 2, 4, 0, 3)]).marking(food),
        avoid![forest_class, 0, player, 20, water, 1, food, 10, desert, 5, pond, 1],
        3.0 * map.scale(5, 20),
    );

    map.log("Creating treasures");
    map.scatter(
        &group([item(food_treasure, 1, 1, 0, 2)]).marking(treasure),
        avoid![forest_class, 0, player, 20, water, 1, food, 2, desert, 5, treasure, 6, pond, 1],
        3.0 * map.scale(5, 20),
    );

    map.scatter(
        &group([item(wood_treasure, 1, 1, 0, 2)]).marking(treasure),
        avoid![forest_class, 0, player, 20, water, 1, food, 2, desert, 5, treasure, 6, pond, 1],
        3.0 * map.scale(5, 20),
    );

    map.log("Creating camels");
    map.scatter(
        &group([item(camel, 2, 4, 0, 2)]).marking(food),
        avoid![forest_class, 0, player, 20, water, 1, food, 10, desert, 5, treasure, 2, pond, 1],
        3.0 * map.scale(5, 20),
    );

    map.progress(90);

    map.create_straggler_trees(
        &[date_palm, s_date_palm],
        avoid![forest_class, 0, water, 1, player, 20, metal, 6, desert, 1, treasure, 2, pond, 1],
        forest_class,
        straggler_trees / 2.0,
    );

    map.create_straggler_trees(
        &[date_palm, s_date_palm],
        avoid![forest_class, 0, water, 1, player, 20, metal, 6, treasure, 2],
        forest_class,
        straggler_trees / 10.0,
    );

    map.create_straggler_trees(&[date_palm, s_date_palm], border(pond, 1, 4), forest_class, straggler_trees);
    map.log("Creating obelisks");
    map.scatter(
        &group([item(obelisk, 1, 1, 0, 1)]),
        avoid![water, 4, forest_class, 3, player, 20, metal, 6, rock, 6, pond, 4, treasure, 2] & stay![desert, 3],
        map.scale(5, 30),
    );

    map.log("Creating pyramids");
    map.scatter(
        &group([item(pyramid, 1, 1, 0, 1)]),
        avoid![water, 7, forest_class, 6, player, 20, metal, 5, rock, 5, pond, 7, treasure, 2] & stay![desert, 3],
        map.scale(2, 6),
    );

    map.log("Creating fish");
    map.place_groups(
        &group([item(fish, 1, 2, 0, 1)]).marking(food),
        stay![water, 4] & avoid![food, 12],
        (map.scale(60, 80), 100),
    );

    map.log("Creating pond fish");
    map.place_groups(
        &group([item(fish, 1, 2, 0, 1)]).marking(food),
        stay![pond, 3] & avoid![food, 4],
        (map.scale(30, 30), 50),
    );

    map.place_nomads(player, avoid![water, 4, forest_class, 1, metal, 4, rock, 4, food, 2]);
    map.set_sky("sunny");
    map.set_sun_color(0.711, 0.746, 0.574);
    map.set_water_color(0.541, 0.506, 0.416);
    map.set_water_tint(0.694, 0.592, 0.522);
    map.set_water_murkiness(1);
    map.set_water_waviness(3);
    map.set_water_type("lake");
}
