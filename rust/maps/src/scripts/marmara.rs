//! Marmara: The Propontis (Sea of Marmara) connects the Pontus Euxinus (Black Sea) to the Aegean Sea, and separates Asia Minor from
//! Thrace.
use super::common::*;
use crate::scenery::*;

pub fn generate(map: &RandomMap) {
    let mut biome = map.biome_named("generic/aegean");
    biome.main_terrain = mix!["grass_mediterranean_dry_1024test", "grass_field_dry", "new_savanna_grass_b"];
    biome.forest_floor1 = "steppe_grass_dirt_66";
    biome.forest_floor2 = "steppe_dirt_a";
    biome.tier1_terrain = "medit_grass_field_b".into();
    biome.tier2_terrain = "medit_grass_field_dry".into();
    biome.tier3_terrain = "medit_shrubs_golden".into();
    biome.tier4_terrain = "steppe_dirt_b".into();
    biome.cliff = "medit_cliff_a".into();
    biome.road_wild = "road_med_a".into();
    biome.road = "road2".into();
    biome.water = "medit_sand_messy".into();
    biome.main_huntable_animal = "gaia/fauna_horse";
    biome.secondary_huntable_animal = "gaia/fauna_boar";
    biome.fish = "gaia/fish/generic";
    biome.tree1 = "gaia/tree/carob";
    biome.tree2 = "gaia/tree/poplar_lombardy";
    biome.tree3 = "gaia/tree/dead";
    biome.tree4 = "gaia/tree/dead";
    biome.tree5 = "gaia/tree/carob";
    biome.fruit_bush = "gaia/fruit/grapes";
    biome.metal_small = "gaia/ore/desert_small";
    biome.grass = "actor|props/special/eyecandy/block_limestone.xml";
    biome.grass_short = "actor|props/special/eyecandy/blocks_sandstone_pile_a.xml";
    biome.rock_large = "actor|geology/stone_savanna_med.xml";
    biome.rock_medium = "actor|geology/stone_granite_small.xml";
    biome.bush_medium = "actor|props/flora/bush_medit_me_dry.xml";
    biome.bush_small = "actor|props/flora/bush_medit_sm_dry.xml";
    biome.reeds = "actor|props/flora/reeds_pond_lush_a.xml";
    let height_scale = |num| num * map.size() / 320.0;
    let height_sea_ground = height_scale(map.scale(-6, -4));
    let height_water_level = height_scale(0.0);
    let height_shoreline = height_scale(0.0);
    map.start(0, biome.main_terrain);

    let scenery = Scenery::new(map, biome.clone());
    let c = scenery.classes;
    let shoreline = map.new_class();

    map.shape_from_picture("marmara", 0, 10);
    map.progress(15);
    map.log("Lowering sea ground");
    // Keep water impassable on all mapsizes
    map.create_area(
        Everywhere,
        level(height_sea_ground, map.scale(1, 3)),
        height(f64::NEG_INFINITY, height_water_level),
    );
    map.progress(20);
    map.log("Smoothing heightmap");
    map.create_area(Everywhere, smooth(1, map.scale(0.1, 0.2), 1), ANYWHERE);
    map.progress(25);
    map.log("Marking water");
    map.create_area(Everywhere, mark(c.water), height(f64::NEG_INFINITY, height_water_level));
    map.progress(30);
    map.log("Marking land");
    map.create_area(Everywhere, mark(c.land), avoid![c.water, 0]);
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
        let players = map.place_at_random(&map.players_by_team(), avoid![c.mountain, 5] & stay![c.land, map.scale(6, 25)]);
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
    map.progress(50);

    scenery.add(&[
        element(
            patches,
            avoid![
                c.bluff, 2, c.dirt, 5, c.forest, 2, c.mountain, 2, c.plateau, 2, c.player, 12, c.water, 3
            ],
            &[size::NORMAL],
            &[mix::NORMAL],
            &[amount::MANY],
        ),
        element(
            plants,
            avoid![c.bluff, 2, c.forest, 2, c.mountain, 2, c.plateau, 2, c.player, 12, c.water, 3],
            &[size::NORMAL],
            &[mix::NORMAL],
            &[amount::MANY],
        ),
    ]);
    map.progress(60);

    scenery.add_shuffled(&[
        element(
            metal,
            avoid![
                c.berries, 5, c.bluff, 5, c.forest, 3, c.mountain, 2, c.plateau, 2, c.player, 30, c.rock, 20, c.metal, 30, c.water, 3
            ],
            &[size::NORMAL],
            &[mix::SAME],
            &[amount::NORMAL, amount::MANY],
        ),
        element(
            small_metal,
            avoid![
                c.berries, 5, c.bluff, 5, c.forest, 3, c.mountain, 2, c.plateau, 2, c.player, 30, c.rock, 20, c.metal, 30, c.water, 3
            ],
            &[size::NORMAL],
            &[mix::SAME],
            &[amount::NORMAL, amount::MANY],
        ),
        element(
            stone,
            avoid![
                c.berries, 5, c.bluff, 5, c.forest, 3, c.mountain, 2, c.plateau, 2, c.player, 30, c.rock, 30, c.metal, 20, c.water, 3
            ],
            &[size::NORMAL],
            &[mix::SAME],
            &[amount::NORMAL, amount::MANY],
        ),
        element(
            forests,
            avoid![
                c.berries, 5, c.bluff, 5, c.forest, 10, c.metal, 3, c.mountain, 5, c.plateau, 5, c.player, 20, c.rock, 3, c.water, 2
            ],
            &[size::NORMAL],
            &[mix::SIMILAR],
            &[amount::MANY],
        ),
    ]);
    map.progress(70);

    scenery.add_shuffled(&[
        element(
            fruits,
            avoid![
                c.berries, 30, c.bluff, 5, c.forest, 5, c.metal, 10, c.mountain, 2, c.plateau, 2, c.player, 20, c.rock, 10, c.water, 3
            ],
            &[size::NORMAL],
            &[mix::SAME],
            &[amount::NORMAL, amount::MANY],
        ),
        element(
            game,
            avoid![
                c.animals, 20, c.bluff, 5, c.forest, 2, c.metal, 2, c.mountain, 1, c.plateau, 2, c.player, 20, c.rock, 2, c.water, 3
            ],
            &[size::HUGE],
            &[mix::UNIQUE],
            &[amount::TONS],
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
                c.berries, 5, c.bluff, 5, c.forest, 5, c.metal, 2, c.mountain, 1, c.plateau, 2, c.player, 12, c.rock, 2, c.water, 5
            ],
            &[size::NORMAL],
            &[mix::SAME],
            &[amount::TONS],
        ),
    ]);
    map.progress(80);
    map.log("Adding reeds");
    map.place_groups(
        &group([item(biome.reeds, 5, 12, 1, 2), item(biome.rock_medium, 1, 2, 1, 3)]).marking(c.dirt),
        stay![c.water, 0] & border(c.water, map.scale(2, 8), map.scale(2, 8)),
        (map.scale(50, 400), 2),
    );
    map.progress(85);

    map.place_nomads(
        map.new_class(),
        stay![c.land, 5] & avoid![c.forest, 2, c.rock, 4, c.metal, 4, c.berries, 2, c.animals, 2, c.mountain, 2],
    );

    map.set_sun_color(0.753, 0.586, 0.584);
    map.set_sky("sunset");

    // Inverted so that water appears on tiny maps and passages are maximized
    // on larger maps
    map.set_water_height(map.scale(20, 18));
    map.set_water_tint(0.25, 0.67, 0.65);
    map.set_water_color(0.18, 0.36, 0.39);
    map.set_water_waviness(8);
    map.set_water_murkiness(0.99);
    map.set_water_type("lake");
    map.set_ambient_color(0.521, 0.475, 0.322);
    map.set_sun_rotation(PI * 0.85);
    map.set_sun_elevation(PI / 14.0);
    map.set_fog_factor(0.15);
    map.set_fog_thickness(0);
    map.set_fog_color(0.64, 0.5, 0.35);
    map.set_effect("hdr");
    map.set_contrast(0.67);
    map.set_saturation(0.42);
    map.set_bloom(0.23);
}
