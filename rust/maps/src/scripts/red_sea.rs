//! Red Sea: Historically, the Red Sea was a sea of many nations.
use super::common::*;
use crate::scenery::*;

pub fn generate(map: &RandomMap) {
    let mut biome = map.biome_named("generic/sahara");

    biome.main_terrain = mix![
        "desert_sand_dunes_50",
        "desert_sand_dunes_50",
        "desert_sand_dunes_50",
        "desert_sand_dunes_50",
        "desert_sand_dunes_rocks",
        "desert_dirt_rough_2"
    ];
    biome.forest_floor1 = "desert_grass_a_sand";
    biome.cliff = "desert_cliff_3_dirty".into();
    biome.forest_floor2 = "desert_grass_a_sand";
    biome.tier1_terrain = "desert_dirt_rocks_2".into();
    biome.tier2_terrain = "desert_dirt_rough".into();
    biome.tier3_terrain = "desert_dirt_rough".into();
    biome.tier4_terrain = "desert_sand_stones".into();
    biome.road_wild = "road2".into();
    biome.road = "road2".into();
    let additional_dirt1 = "desert_plants_b";
    let additional_dirt2 = "desert_sand_scrub";
    biome.tree1 = "gaia/tree/date_palm";
    biome.tree2 = "gaia/tree/senegal_date_palm";
    biome.tree3 = "gaia/fruit/date";
    biome.tree4 = "gaia/tree/cretan_date_palm_tall";
    biome.tree5 = "gaia/tree/cretan_date_palm_short";
    biome.fruit_bush = "gaia/fruit/berry_05";
    biome.grass = "actor|props/flora/grass_field_dry_tall_b.xml";
    biome.grass_short = "actor|props/flora/grass_field_parched_short.xml";
    biome.rock_large = "actor|geology/stone_desert_med.xml";
    biome.rock_medium = "actor|geology/stone_savanna_med.xml";
    biome.bush_medium = "actor|props/flora/bush_desert_dry_a.xml";
    biome.bush_small = "actor|props/flora/bush_medit_sm_dry.xml";
    let dust = "actor|particle/dust_storm_reddish.xml";
    let height_scale = |num| num * map.size() / 320.0;
    let height_sea_ground = height_scale(-4.0);
    let height_reeds_min = height_scale(-2.0);
    let height_reeds_max = height_scale(-0.5);
    let height_water_level = height_scale(0.0);
    let height_shoreline = height_scale(0.5);
    map.start_tile_centered(0, biome.main_terrain);
    let center = map.center();

    let scenery = Scenery::new(map, biome.clone());
    let c = scenery.classes;
    let shoreline = map.new_class();

    map.shape_from_picture("red_sea", 0, 25);
    map.progress(15);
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
    map.create_area(disk(map.tiles(0.5)).at(center), mark(c.land), avoid![c.water, 0]);
    map.progress(35);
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
        let players = map.place_at_random(
            &map.players_by_team(),
            avoid![c.mountain, map.scale(5, 10)] & stay![c.land, map.base_radius()],
        );
        scenery.place_bases(&players, Defence::Walls);

        map.log("Flatten the initial CC area");
        for &position in &players.positions {
            map.create_area(
                clump(disk_area(map.base_radius() * 0.8), 0.95, 0.6, f64::INFINITY).at(position),
                level(map.height(position), 6),
                ANYWHERE,
            );
        }
    }

    scenery.add_shuffled(&[
        element(
            metal,
            avoid![
                c.berries, 5, c.forest, 3, c.mountain, 2, c.player, 30, c.rock, 10, c.metal, 20, c.water, 3
            ],
            &[size::NORMAL],
            &[mix::SAME],
            &[amount::NORMAL],
        ),
        element(
            stone,
            avoid![
                c.berries, 5, c.forest, 3, c.mountain, 2, c.player, 30, c.rock, 20, c.metal, 10, c.water, 3
            ],
            &[size::NORMAL],
            &[mix::SAME],
            &[amount::NORMAL],
        ),
        element(
            forests,
            avoid![
                c.berries, 3, c.forest, 20, c.metal, 4, c.mountain, 3, c.player, 20, c.rock, 4, c.water, 2
            ],
            &[size::BIG],
            &[mix::SIMILAR],
            &[amount::FEW],
        ),
    ]);
    map.progress(60);

    // Ensure initial forests
    scenery.add(&[element(
        forests,
        avoid![
            c.berries, 2, c.forest, 25, c.metal, 4, c.mountain, 5, c.player, 15, c.rock, 4, c.water, 2
        ],
        &[size::SMALL],
        &[mix::SIMILAR],
        &[amount::TONS],
    )]);
    map.progress(65);

    scenery.add_shuffled(&[
        element(
            fruits,
            avoid![
                c.berries, 30, c.forest, 5, c.metal, 10, c.mountain, 2, c.player, 20, c.rock, 10, c.water, 3
            ],
            &[size::NORMAL],
            &[mix::SAME],
            &[amount::NORMAL, amount::MANY],
        ),
        element(
            game,
            avoid![
                c.animals, 20, c.forest, 2, c.metal, 2, c.mountain, 1, c.player, 20, c.rock, 4, c.water, 3
            ],
            &[size::NORMAL],
            &[mix::SAME],
            &[amount::MANY],
        ),
        element(
            fish,
            avoid![c.fish, 12, c.player, 8] & stay![c.water, 4],
            &[size::NORMAL],
            &[mix::SAME],
            &[amount::MANY],
        ),
        element(
            straggler_trees,
            avoid![
                c.berries, 5, c.forest, 15, c.metal, 2, c.mountain, 1, c.player, 20, c.rock, 4, c.water, 5
            ],
            &[size::NORMAL],
            &[mix::SAME],
            &[amount::MANY],
        ),
    ]);
    map.progress(70);

    scenery.add(&[
        element(
            patches,
            avoid![c.dirt, 5, c.forest, 2, c.mountain, 2, c.player, 12, c.water, 3, shoreline, 2],
            &[size::NORMAL],
            &[mix::NORMAL],
            &[amount::TONS],
        ),
        element(
            plants,
            avoid![c.forest, 2, c.mountain, 2, c.player, 12, c.water, 3],
            &[size::NORMAL],
            &[mix::SIMILAR],
            &[amount::MANY],
        ),
    ]);
    map.progress(80);
    map.log("Painting dirt patches");
    let dirt_patches = [
        (vec![2, 4], map.scale(2, 5), additional_dirt1),
        (vec![4, 6, 8], map.scale(4, 8), additional_dirt2),
    ];
    for (sizes, count, terrain) in dirt_patches {
        map.create_patches(
            sizes,
            terrain,
            stay![c.land, 6] & avoid![c.mountain, 4, c.forest, 2, shoreline, 2, c.player, 12],
            count,
            c.dirt,
        );
    }
    map.progress(85);
    map.log("Adding reeds");
    map.place_groups(
        &group([item(biome.reeds, 5, 12, 1, 4), item(biome.rock_medium, 1, 2, 1, 5)])
            .overlapping()
            .marking(c.dirt),
        height(height_reeds_min, height_reeds_max),
        (map.scale(10, 25), 5),
    );
    map.progress(90);
    map.log("Adding dust");
    map.place_groups(
        &group([item(dust, 1, 1, 1, 4)]).overlapping(),
        stay![c.land, 5] & avoid![c.player, 10],
        (map.scale(10, 50), 20),
    );
    map.progress(95);

    map.place_nomads(
        map.new_class(),
        stay![c.land, 5] & avoid![c.forest, 2, c.rock, 4, c.metal, 4, c.berries, 2, c.animals, 2, c.mountain, 2],
    );

    map.set_wind_angle(-0.43);
    map.set_water_tint(0.161, 0.286, 0.353);
    map.set_water_color(0.129, 0.176, 0.259);
    map.set_water_waviness(8);
    map.set_water_murkiness(0.87);
    map.set_water_type("lake");
    map.set_ambient_color(0.58, 0.443, 0.353);
    map.set_sun_color(0.733, 0.746, 0.574);
    map.set_sun_rotation(PI * 1.1);
    map.set_sun_elevation(PI / 7.0);
    map.set_fog_factor(0);
    map.set_fog_thickness(0);
    map.set_fog_color(0.69, 0.616, 0.541);
    map.set_effect("hdr");
    map.set_contrast(0.67);
    map.set_saturation(0.42);
    map.set_bloom(0.23);
}
