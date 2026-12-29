//! Pompeii: Pompeii was an ancient Roman coastal city, in the Campania region of Italy.
use super::common::*;
use crate::scenery::*;

pub fn generate(map: &RandomMap) {
    let mut biome = map.biome_named("generic/aegean");
    let lava_outer = "LavaTest06";
    let lava_inner = "LavaTest05";
    let lava_center = "LavaTest04";
    biome.main_terrain = "ocean_rock_a".into();
    biome.forest_floor1 = "dirt_burned";
    biome.forest_floor2 = "shoreline_stoney_a";
    biome.tier1_terrain = "rock_metamorphic".into();
    biome.tier2_terrain = "fissures".into();
    biome.tier3_terrain = "LavaTest06".into();
    biome.tier4_terrain = "ocean_rock_b".into();
    biome.road_wild = "road1".into();
    biome.road = "road1".into();
    biome.water = "ocean_rock_a".into();
    biome.cliff = "ocean_rock_b".into();
    biome.main_huntable_animal = "gaia/fauna_goat";
    biome.secondary_huntable_animal = "birds/buzzard";
    biome.fruit_bush = "gaia/fauna_chicken";
    biome.fish = "gaia/fish/generic";
    biome.tree1 = "gaia/tree/dead";
    biome.tree2 = "gaia/tree/oak_dead";
    biome.tree3 = "gaia/tree/dead";
    biome.tree4 = "gaia/tree/oak_dead";
    biome.tree5 = "gaia/tree/dead";
    biome.stone_small = "gaia/rock/alpine_small";
    let columns_doric = "gaia/ruins/column_doric";
    let roman_statue = "gaia/ruins/stone_statues_roman";
    let unfinished_temple = "gaia/ruins/unfinished_greek_temple";
    let dock_object = "structures/rome/dock";
    let dock_rubble = "rubble/rubble_rome_dock";
    let smoke1 = "actor|particle/smoke_volcano.xml";
    let smoke2 = "actor|particle/smoke_curved.xml";
    biome.grass = "actor|props/flora/grass_field_parched_short.xml";
    biome.grass_short = "actor|props/flora/grass_soft_dry_tuft_a.xml";
    biome.bush_medium = "actor|props/special/eyecandy/barrels_buried.xml";
    biome.bush_small = "actor|props/special/eyecandy/handcart_1_broken.xml";
    let skeleton = "actor|props/special/eyecandy/skeleton.xml";
    let shipwrecks = [
        "actor|props/special/eyecandy/shipwreck_hull.xml",
        "actor|props/special/eyecandy/shipwreck_ram_side.xml",
        "actor|props/special/eyecandy/shipwreck_sail_boat.xml",
        "actor|props/special/eyecandy/shipwreck_sail_boat_cut.xml",
        "actor|props/special/eyecandy/barrels_floating.xml",
    ];
    let statues = [
        "actor|props/special/eyecandy/statue_aphrodite_huge.xml",
        "actor|props/special/eyecandy/sele_colonnade.xml",
        "actor|props/special/eyecandy/well_1_b.xml",
        "actor|props/special/eyecandy/anvil.xml",
        "actor|props/special/eyecandy/wheel_laying.xml",
        "actor|props/special/eyecandy/vase_rome_a.xml",
    ];

    let height_scale = |num| num * map.size() / 320.0;
    let height_sea_ground = height_scale(-30.0);
    let height_dock_min = height_scale(-6.0);
    let height_water_level = height_scale(0.0);
    let height_dock_max = height_scale(1.0);
    let height_lava_vesuv = height_scale(38.0);
    let height_mountains = 140.0;
    map.start(0, biome.main_terrain);
    let center = map.center();

    let scenery = Scenery::new(map, biome.clone());
    let c = scenery.classes;
    let decorative = map.new_class();
    let lava = map.new_class();
    let dock = map.new_class();

    map.shape_from_picture("pompeii", 0, height_mountains);
    map.progress(15);
    map.log("Lowering sea ground");
    map.create_area(
        Everywhere,
        level(height_sea_ground, 2),
        height(f64::NEG_INFINITY, height_water_level),
    );
    map.progress(20);
    map.log("Smoothing heightmap");
    map.create_area(Everywhere, smooth(1, 0.8, 1), ANYWHERE);
    map.progress(25);
    map.log("Marking water");
    map.create_area(Everywhere, mark(c.water), height(f64::NEG_INFINITY, height_water_level));
    map.progress(30);
    map.log("Marking land");
    map.create_area(Everywhere, mark(c.land), avoid![c.water, 0]);
    map.progress(35);
    map.log("Painting cliffs");
    map.create_area(
        Everywhere,
        (cover(biome.cliff), mark(c.mountain)),
        avoid![c.water, 2] & slope(2, f64::INFINITY),
    );
    map.progress(45);
    map.log("Painting lava");
    let area_vesuv = map.create_area(
        rect(vec2(center.x, map.tiles(0.3)), vec2(map.tiles(0.7), map.tiles(0.15)), f64::INFINITY),
        (
            layered(terrains![lava_outer, lava_inner, lava_center], &[map.scale(1, 3), 2.0]),
            mark(lava),
        ),
        height(height_lava_vesuv, f64::INFINITY),
    );
    map.progress(46);
    map.log("Adding smoke");
    map.place_groups_in(
        &[area_vesuv],
        &group([item(smoke1, 1, 1, 0, 4), item(smoke2, 2, 2, 0, 4)]).overlapping(),
        stay![lava, 0],
        (map.scale(4, 12), 20),
    );
    map.progress(48);

    if !map.settings.nomad {
        map.log("Placing players");
        let players = map.place_at_random(&map.players_by_team(), avoid![c.mountain, 5] & stay![c.land, map.scale(5, 15)]);
        scenery.place_bases(&players, Defence::None);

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
    map.log("Placing docks");
    let dock_types = [(dock_object, map.scale(1, 2)), (dock_rubble, map.scale(2, 3))];
    for (template, count) in dock_types {
        map.place_docks(
            &Docks {
                template,
                player: 0,
                count,
                water: c.water,
                class: dock,
                heights: (height_dock_min, height_dock_max),
                offset: 0.0,
                retries: 50,
            },
            avoid![dock, map.scale(10, 25)] & avoid![c.mountain, map.scale(6, 8), c.base_resource, 10].remembered(map),
        );
    }
    map.progress(55);

    scenery.add(&[
        element(
            patches,
            avoid![c.dirt, 5, c.forest, 2, c.mountain, 2, c.player, 12, lava, 2, c.water, 3],
            &[size::NORMAL],
            &[mix::NORMAL],
            &[amount::NORMAL],
        ),
        element(
            plants,
            avoid![c.forest, 2, c.mountain, 2, c.player, 12, lava, 2, c.water, 3],
            &[size::NORMAL],
            &[mix::NORMAL],
            &[amount::NORMAL],
        ),
    ]);
    map.progress(60);

    scenery.add_shuffled(&[
        element(
            metal,
            avoid![
                c.berries, 5, c.forest, 3, c.mountain, 2, c.player, 30, c.rock, 10, c.metal, 20, lava, 5, c.water, 3
            ],
            &[size::NORMAL],
            &[mix::SAME],
            &[amount::FEW],
        ),
        element(
            stone,
            avoid![
                c.berries, 5, c.forest, 3, c.mountain, 2, c.player, 30, c.rock, 20, c.metal, 10, lava, 5, c.water, 5
            ],
            &[size::NORMAL],
            &[mix::SAME],
            &[amount::FEW],
        ),
        element(
            forests,
            avoid![
                c.berries, 5, c.forest, 18, c.metal, 3, c.mountain, 5, c.player, 20, c.rock, 3, c.water, 2
            ],
            &[size::NORMAL],
            &[mix::SAME],
            &[amount::MANY],
        ),
    ]);
    map.progress(65);

    scenery.add_shuffled(&[
        element(
            game,
            avoid![
                c.animals, 20, c.forest, 2, c.metal, 2, c.mountain, 1, c.player, 20, c.rock, 2, lava, 10, c.water, 3
            ],
            &[size::NORMAL],
            &[mix::SAME],
            &[amount::FEW],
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
                c.berries, 5, c.forest, 7, c.metal, 2, c.mountain, 1, c.player, 12, c.rock, 2, lava, 5, c.water, 5
            ],
            &[size::NORMAL],
            &[mix::SAME],
            &[amount::TONS],
        ),
    ]);
    map.progress(70);
    map.log("Adding gatherable stone statues");
    map.place_groups(
        &group([item(roman_statue, 1, 1, 1, 4)]).marking(c.metal),
        avoid![c.water, 2, c.player, 20, c.mountain, 3, c.forest, 2, lava, 5, c.metal, 20],
        (5.0 * map.scale(1, 4), 50),
    );
    map.progress(75);
    map.log("Adding stone ruins");
    map.place_groups(
        &group([item(unfinished_temple, 0, 1, 1, 4), item(columns_doric, 1, 1, 1, 4)]).marking(decorative),
        avoid![c.water, 2, c.player, 20, c.mountain, 5, c.forest, 2, lava, 5, decorative, 20],
        (map.scale(1, 4), 20),
    );
    map.progress(80);
    map.log("Adding shipwrecks");
    map.place_groups(
        &group(shipwrecks.iter().map(|shipwreck| item(shipwreck, 0, 1, 1, 20)).collect::<Vec<_>>()).marking(decorative),
        avoid![decorative, 20] & stay![c.water, 0],
        (map.scale(1, 5), 20),
    );
    map.progress(85);
    map.log("Adding more statues");
    map.place_groups(
        &group(statues.iter().map(|ruin| item(ruin, 0, 1, 1, 20)).collect::<Vec<_>>()).marking(decorative),
        avoid![c.water, 2, c.player, 20, c.mountain, 2, c.forest, 2, lava, 5, decorative, 20],
        (map.scale(3, 15), 30),
    );
    map.progress(90);
    map.log("Adding skeletons");
    map.place_groups(
        &group([item(skeleton, 3, 10, 1, 7)]).marking(c.dirt),
        avoid![c.water, 2, c.player, 10, c.mountain, 2, c.forest, 2, decorative, 2],
        (map.scale(1, 5), 50),
    );
    map.progress(95);

    map.place_nomads(
        map.new_class(),
        stay![c.land, 5] & avoid![c.forest, 1, c.rock, 4, c.metal, 4, c.animals, 2, c.mountain, 2],
    );

    map.set_water_tint(0.5, 0.5, 0.5);
    map.set_water_color(0.3, 0.3, 0.3);
    map.set_water_waviness(8);
    map.set_water_murkiness(0.87);
    map.set_water_type("lake");
    map.set_ambient_color(0.3, 0.3, 0.3);
    map.set_sun_color(0.8, 0.8, 0.8);
    map.set_sun_rotation(PI);
    map.set_sun_elevation(1.0 / 2.0);
    map.set_fog_factor(0);
    map.set_fog_thickness(0);
    map.set_fog_color(0.69, 0.616, 0.541);
    map.set_sky("stormy");
    map.set_effect("hdr");
    map.set_contrast(0.67);
    map.set_saturation(0.42);
    map.set_bloom(0.23);
}
