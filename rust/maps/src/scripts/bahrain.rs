//! Bahrain: Bahrain, center of the Dilmun civilization which fell in 800 BC, was in turn controlled by Sumerians, Assyrians, Babylonians,
//! Persians and other later peoples.
use super::common::*;
use crate::scenery::*;

pub fn generate(map: &RandomMap) {
    let mut biome = map.biome_named("generic/sahara");

    set_land_biome(&mut biome);

    biome.road_wild = "desert_city_tile_pers_dirt".into();
    biome.road = "desert_city_tile_pers".into();
    biome.main_huntable_animal = "gaia/fauna_camel";
    biome.secondary_huntable_animal = "gaia/fauna_gazelle";
    biome.fish = "gaia/fish/generic";
    biome.tree1 = "gaia/tree/cretan_date_palm_tall";
    biome.tree2 = "gaia/tree/cretan_date_palm_short";
    biome.tree3 = "gaia/tree/cretan_date_palm_patch";
    biome.tree4 = "gaia/tree/cretan_date_palm_tall";
    biome.tree5 = "gaia/tree/cretan_date_palm_short";
    biome.fruit_bush = "gaia/fruit/grapes";
    let wood_treasure = "gaia/treasure/wood";
    let food_treasure = "gaia/treasure/food_bin";
    let ship_wreck = "gaia/treasure/shipwreck_sail_boat_cut";
    biome.grass = "actor|props/flora/grass_field_parched_short.xml";
    biome.grass_short = "actor|props/flora/grass_field_parched_short.xml";
    biome.rock_large = "actor|geology/stone_savanna_med.xml";
    biome.rock_medium = "actor|geology/stone_granite_greek_small.xml";
    biome.bush_medium = "actor|props/flora/bush_desert_dry_a.xml";
    biome.bush_small = "actor|props/flora/bush_medit_la_dry";
    let height_scale = |num| num * map.size() / 320.0;
    let height_sea_ground = height_scale(-6.0);
    let height_water_level = height_scale(0.0);
    let height_shoreline = height_scale(0.5);
    map.start(0, biome.main_terrain);
    let center = map.center();
    let player_count = map.player_count();
    map.shape_from_picture("bahrain", 0, 15);
    map.progress(15);

    let mut scenery = Scenery::new(map, biome.clone());
    let c = scenery.classes;
    let island = map.new_class();
    let shoreline = map.new_class();

    map.log("Lowering sea ground");
    map.create_area(
        Everywhere,
        level(height_sea_ground, 2),
        height(f64::NEG_INFINITY, height_water_level),
    );
    map.progress(20);
    map.log("Smoothing heightmap");
    map.create_area(Everywhere, smooth(1, map.scale(0.1, 0.5), 1), ANYWHERE);
    map.progress(25);
    map.log("Marking water");
    map.create_area(Everywhere, mark(c.water), height(f64::NEG_INFINITY, height_water_level));
    map.progress(30);
    map.log("Marking land");
    map.create_area(Everywhere, mark(c.land), avoid![c.water, 0]);
    map.progress(35);
    map.log("Marking island");
    let areas_island = &[map.create_area(
        rect(vec2(map.tiles(0.4), map.size()), vec2(map.tiles(0.6), center.y), f64::INFINITY),
        mark(island),
        avoid![c.water, 0],
    )];
    map.progress(37);
    map.log("Painting shoreline");
    map.create_area(
        Everywhere,
        (cover(biome.water), mark(shoreline)),
        height(f64::NEG_INFINITY, height_shoreline),
    );
    map.progress(40);
    map.log("Painting cliffs");
    map.create_area(
        Everywhere,
        (cover(biome.cliff), mark(c.mountain)),
        avoid![c.water, 2] & slope(2, f64::INFINITY),
    );
    map.progress(45);

    if !map.settings.nomad {
        map.log("Placing players");
        let players = map.place_at_random(&map.players_by_team(), avoid![island, 5] & stay![c.land, map.base_radius() / 2.0]);
        scenery.place_bases(&players, Defence::Towers);

        map.log("Flatten the initial CC area");
        for &position in &players.positions {
            map.create_area(
                clump(disk_area(map.base_radius() * 0.8), 0.95, 0.6, f64::INFINITY).at(position),
                level(map.height(position), 6),
                ANYWHERE,
            );
        }
    }

    scenery.add(&[
        element(
            patches,
            avoid![c.dirt, 5, c.forest, 2, c.mountain, 2, c.player, 12, c.water, 3, island, 2],
            &[size::NORMAL],
            &[mix::NORMAL],
            &[amount::MANY],
        ),
        element(
            plants,
            avoid![c.forest, 2, c.mountain, 2, c.player, 12, c.water, 3, island, 2],
            &[size::SMALL],
            &[mix::SAME],
            &[amount::MANY],
        ),
    ]);

    scenery.add_shuffled(&[
        element(
            metal,
            avoid![
                c.berries, 5, c.forest, 3, c.mountain, 2, c.player, 30, c.rock, 20, c.metal, 30, c.water, 3, island, 2
            ],
            &[size::NORMAL],
            &[mix::SAME],
            &[amount::NORMAL],
        ),
        element(
            stone,
            avoid![
                c.berries, 5, c.forest, 3, c.player, 30, c.rock, 30, c.metal, 20, c.water, 3, island, 2
            ],
            &[size::NORMAL],
            &[mix::SAME],
            &[amount::NORMAL],
        ),
    ]);

    scenery.add(&[
        element(
            forests,
            avoid![
                c.berries, 5, c.forest, 35, c.metal, 3, c.player, 20, c.rock, 3, c.water, 2, island, 2
            ],
            &[size::BIG],
            &[mix::SIMILAR],
            &[amount::FEW],
        ),
        element(
            forests,
            avoid![
                c.berries, 5, c.forest, 18, c.metal, 3, c.player, 20, c.rock, 3, c.water, 2, island, 2
            ],
            &[size::NORMAL],
            &[mix::SIMILAR],
            &[amount::MANY],
        ),
    ]);

    scenery.add_shuffled(&[
        element(
            fruits,
            avoid![
                c.berries, 30, c.forest, 5, c.metal, 10, c.player, 20, c.rock, 10, c.water, 3, island, 2
            ],
            &[size::NORMAL],
            &[mix::SAME],
            &[amount::FEW],
        ),
        element(
            game,
            avoid![
                c.animals, 20, c.forest, 2, c.metal, 2, c.mountain, 1, c.player, 20, c.rock, 2, c.water, 3, island, 2
            ],
            &[size::NORMAL],
            &[mix::SAME],
            &[amount::TONS],
        ),
        element(
            fish,
            avoid![c.fish, 18, c.player, 8] & stay![c.water, 4],
            &[size::NORMAL],
            &[mix::SAME],
            &[amount::TONS],
        ),
        element(
            straggler_trees,
            avoid![
                c.berries, 5, c.forest, 7, c.metal, 2, c.player, 12, c.rock, 2, c.water, 5, island, 2
            ],
            &[size::SMALL],
            &[mix::SAME],
            &[amount::NORMAL],
        ),
    ]);
    map.progress(65);
    map.log("Painting island");
    set_island_biome(&mut scenery.biome);

    scenery.add(&[
        element(
            patches,
            avoid![c.dirt, 5, c.forest, 2, c.player, 12, c.water, 3] & stay![island, 2],
            &[size::NORMAL],
            &[mix::NORMAL],
            &[amount::FEW],
        ),
        element(
            plants,
            avoid![c.forest, 2, c.player, 12, c.water, 3] & stay![island, 2],
            &[size::TINY],
            &[mix::SAME],
            &[amount::SCARCE],
        ),
    ]);

    map.log("Creating island mines");
    for _ in times(map.scale(4, 10)) {
        map.place_groups_in(
            areas_island,
            &if map.random.coin() {
                group([item(biome.metal_large, 1, 1, 0, 4)]).marking(c.metal)
            } else {
                group([item(biome.stone_large, 1, 1, 0, 4)]).marking(c.rock)
            },
            avoid![c.rock, 8, c.metal, 8] & stay![island, 4],
            (1, 40),
        );
    }

    scenery.add_shuffled(&[
        element(
            forests,
            avoid![c.berries, 5, c.forest, 10, c.metal, 3, c.player, 20, c.rock, 3, c.water, 2] & stay![island, 2],
            &[size::NORMAL],
            &[mix::SIMILAR],
            &[amount::NORMAL],
        ),
        element(
            straggler_trees,
            avoid![c.berries, 5, c.forest, 7, c.metal, 2, c.player, 12, c.rock, 2, c.water, 5] & stay![island, 2],
            &[size::NORMAL],
            &[mix::SAME],
            &[amount::MANY],
        ),
    ]);

    map.progress(80);
    map.log("Adding more decoratives");
    map.place_groups(
        &group([
            item("actor|props/special/eyecandy/awning_wood_small.xml", 1, 1, 1, 7),
            item("actor|props/special/eyecandy/barrels_buried.xml", 1, 2, 1, 7),
        ])
        .marking(c.dirt),
        avoid![c.water, 2, c.player, 10, c.mountain, 2, c.forest, 2],
        (2.0 * map.scale(1, 4), 20),
    );
    map.progress(85);
    map.log("Creating treasures");
    for treasure in [wood_treasure, food_treasure] {
        map.place_groups(
            &group([item(treasure, 1, 1, 0, 2)]),
            avoid![c.water, 2, c.player, 25, c.forest, 2],
            (map.random.whole(1, player_count), 20),
        );
    }
    map.progress(90);
    map.log("Creating shipwrecks");
    map.place_groups(
        &group([item(ship_wreck, 1, 1, 0, 1)]),
        stay![c.water, 2],
        (map.random.whole(0, 1), 20),
    );
    map.progress(95);

    map.place_nomads(
        map.new_class(),
        stay![c.land, 5] & avoid![island, 0, c.forest, 2, c.rock, 4, c.metal, 4, c.berries, 1, c.animals, 1],
    );

    map.set_sun_color(0.733, 0.746, 0.574);
    map.set_sky("cloudless");

    // Prevent the water from disappearing on the tiny mapsize while
    // maximizing land on greater sizes
    map.set_water_height(map.scale(20, 18));
    map.set_water_tint(0.37, 0.67, 0.73);
    map.set_water_color(0.24, 0.44, 0.56);
    map.set_water_waviness(9);
    map.set_water_murkiness(0.8);
    map.set_water_type("lake");
    map.set_ambient_color(0.521, 0.475, 0.322);
    map.set_sun_rotation(PI);
    map.set_sun_elevation(PI / 6.25);
    map.set_fog_factor(0);
    map.set_fog_thickness(0);
    map.set_fog_color(0.69, 0.616, 0.541);
    map.set_effect("hdr");
    map.set_contrast(0.67);
    map.set_saturation(0.42);
    map.set_bloom(0.23);
}

/// Rough and stony ground of the land.
fn set_land_biome(biome: &mut Biome) {
    biome.main_terrain = mix![
        "desert_dirt_rough_2", "desert_dirt_rough_2", "desert_dirt_rough_2", "desert_dirt_rocks_3", "desert_sand_stones"
    ];
    biome.forest_floor1 = "grass_dead";
    biome.forest_floor2 = "desert_dirt_persia_1";
    biome.tier1_terrain = "desert_sand_dunes_stones".into();
    biome.tier2_terrain = "desert_sand_scrub".into();
    biome.tier3_terrain = "desert_plants_b".into();
    biome.tier4_terrain = "medit_dirt_dry".into();
}

/// Sand of the island.
fn set_island_biome(biome: &mut Biome) {
    biome.main_terrain = "sand".into();
    biome.forest_floor1 = "desert_wave";
    biome.forest_floor2 = "desert_sahara";
    biome.tier1_terrain = "sand_scrub_25".into();
    biome.tier2_terrain = "sand_scrub_75".into();
    biome.tier3_terrain = "sand_scrub_50".into();
    biome.tier4_terrain = "sand".into();
}
