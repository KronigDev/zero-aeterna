//! Ngorongoro: Ngorongoro Crater is the world's largest intact volcanic caldera and is one of the Seven Natural Wonders of Africa.
use super::common::*;
use crate::scenery::*;

pub fn generate(map: &RandomMap) {
    let mut biome = map.biome_named("generic/savanna");
    biome.road_wild = "savanna_riparian_dry".into();
    biome.road = "road2".into();
    biome.metal_large = "gaia/ore/savanna_large";
    biome.metal_small = "gaia/ore/tropical_small";
    biome.fish = "gaia/fish/tilapia";
    biome.tree1 = "gaia/tree/baobab";
    biome.tree2 = "gaia/tree/baobab";
    biome.tree3 = "gaia/tree/baobab";
    biome.tree4 = "gaia/tree/baobab";
    biome.tree5 = "gaia/tree/baobab";
    biome.grass = "actor|props/flora/grass_savanna.xml";
    biome.grass_short = "actor|props/flora/grass_soft_dry_tuft_a.xml";
    biome.rock_large = "actor|geology/stone_savanna_med.xml";
    biome.rock_medium = "actor|geology/stone_savanna_med.xml";
    biome.bush_medium = "actor|props/flora/bush_desert_dry_a.xml";
    biome.bush_small = "actor|props/flora/bush_dry_a.xml";
    let height_scale = |num| num * map.size() / 320.0;
    let height_highlands = height_scale(45.0);
    let height_eden = height_scale(60.0);
    let height_max = 150.0;

    map.start(0, biome.main_terrain);
    let center = map.center();

    let mut scenery = Scenery::new(map, biome.clone());
    let c = scenery.classes;
    let eden = map.new_class();
    let highlands = map.new_class();

    map.shape_from_picture("ngorongoro", 0, height_max);
    map.progress(15);
    map.log("Smoothing heightmap");
    map.create_area(Everywhere, smooth(1, map.scale(0.1, 0.5), 1), ANYWHERE);
    map.progress(25);
    map.log("Marking land");
    map.create_area(Everywhere, mark(c.land), ANYWHERE);
    map.progress(40);
    map.log("Marking eden");
    map.create_area(disk(map.tiles(0.14)).at(center), mark(eden), height(f64::NEG_INFINITY, height_eden));
    map.progress(45);
    map.log("Marking highlands");
    map.create_area(
        Everywhere,
        mark(highlands),
        height(height_highlands, f64::INFINITY) & avoid![eden, 0],
    );
    map.progress(50);
    map.log("Painting cliffs");
    map.create_area(Everywhere, (cover(biome.cliff), mark(c.mountain)), slope(2, f64::INFINITY));
    map.progress(55);

    if !map.settings.nomad {
        map.log("Placing players");
        let players = map.place_at_random(
            &map.players_by_team(),
            avoid![c.mountain, 5, highlands, 5, eden, 5] & stay![c.land, map.base_radius()],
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

    map.log("Render lowlands");
    set_biome_lowlands(&mut scenery.biome);
    scenery.add(&[
        element(
            patches,
            avoid![c.dirt, 5, c.forest, 2, c.mountain, 2, c.player, 12, eden, 2, highlands, 2],
            &[size::NORMAL],
            &[mix::NORMAL],
            &[amount::MANY],
        ),
        element(
            plants,
            avoid![c.forest, 2, c.mountain, 2, c.player, 12, eden, 2, highlands, 2],
            &[size::NORMAL],
            &[mix::NORMAL],
            &[amount::MANY],
        ),
    ]);

    scenery.add_shuffled(&[
        element(
            small_metal,
            avoid![
                c.berries, 5, c.forest, 3, c.mountain, 6, c.player, 30, c.rock, 20, c.metal, 10, eden, 2, highlands, 2
            ],
            &[size::NORMAL],
            &[mix::SAME],
            &[amount::FEW],
        ),
        element(
            stone,
            avoid![
                c.berries, 5, c.forest, 3, c.mountain, 6, c.player, 30, c.rock, 20, c.metal, 10, eden, 2, highlands, 2
            ],
            &[size::NORMAL],
            &[mix::SAME],
            &[amount::SCARCE],
        ),
        element(
            forests,
            avoid![
                c.berries, 5, c.forest, 8, c.metal, 3, c.mountain, 6, c.player, 20, c.rock, 3, eden, 2, highlands, 2
            ],
            &[size::NORMAL],
            &[mix::SIMILAR],
            &[amount::NORMAL],
        ),
    ]);

    scenery.add_shuffled(&[
        element(
            game,
            avoid![
                c.animals, 20, c.forest, 2, c.metal, 2, c.mountain, 6, c.player, 20, c.rock, 2, eden, 2, highlands, 2
            ],
            &[size::BIG],
            &[mix::SIMILAR],
            &[amount::MANY],
        ),
        element(
            game,
            avoid![
                c.animals, 20, c.forest, 2, c.metal, 2, c.mountain, 6, c.player, 20, c.rock, 2, eden, 2, highlands, 2
            ],
            &[size::NORMAL],
            &[mix::UNIQUE],
            &[amount::MANY],
        ),
        element(
            straggler_trees,
            avoid![
                c.berries, 5, c.forest, 4, c.metal, 2, c.mountain, 6, c.player, 12, c.rock, 2, eden, 2, highlands, 2
            ],
            &[size::BIG],
            &[mix::SAME],
            &[amount::MANY],
        ),
    ]);
    map.progress(60);
    map.log("Render highlands");
    set_biome_highlands(&mut scenery.biome);
    scenery.add(&[
        element(
            patches,
            avoid![c.forest, 2, c.mountain, 2, c.player, 12] & stay![highlands, 2],
            &[size::NORMAL],
            &[mix::NORMAL],
            &[amount::MANY],
        ),
        element(
            plants,
            avoid![c.forest, 2, c.mountain, 2, c.player, 12] & stay![highlands, 2],
            &[size::NORMAL],
            &[mix::NORMAL],
            &[amount::MANY],
        ),
    ]);

    scenery.add_shuffled(&[
        element(
            small_metal,
            avoid![c.berries, 5, c.forest, 3, c.mountain, 3, c.player, 30, c.rock, 10, c.metal, 20] & stay![highlands, 2],
            &[size::NORMAL],
            &[mix::SAME],
            &[amount::MANY],
        ),
        element(
            stone,
            avoid![c.berries, 5, c.forest, 3, c.mountain, 3, c.player, 30, c.rock, 20, c.metal, 10] & stay![highlands, 2],
            &[size::NORMAL],
            &[mix::SAME],
            &[amount::MANY],
        ),
        element(
            forests,
            avoid![c.berries, 5, c.forest, 8, c.metal, 3, c.mountain, 3, c.player, 20, c.rock, 3] & stay![highlands, 2],
            &[size::HUGE],
            &[mix::SIMILAR],
            &[amount::MANY],
        ),
    ]);

    scenery.add_shuffled(&[
        element(
            game,
            avoid![c.animals, 20, c.forest, 2, c.metal, 2, c.mountain, 3, c.player, 20, c.rock, 2] & stay![highlands, 2],
            &[size::HUGE],
            &[mix::SAME],
            &[amount::MANY],
        ),
        element(
            straggler_trees,
            avoid![c.berries, 5, c.forest, 2, c.metal, 2, c.mountain, 3, c.player, 12, c.rock, 2] & stay![highlands, 2],
            &[size::HUGE],
            &[mix::SAME],
            &[amount::MANY],
        ),
    ]);
    map.progress(70);
    map.log("Render eden");
    set_biome_eden(&mut scenery.biome);
    scenery.add(&[
        element(
            patches,
            avoid![c.dirt, 5, c.forest, 2, c.mountain, 2, c.player, 12] & stay![eden, 2],
            &[size::NORMAL],
            &[mix::NORMAL],
            &[amount::MANY],
        ),
        element(
            plants,
            avoid![c.forest, 2, c.mountain, 2, c.player, 12] & stay![eden, 2],
            &[size::NORMAL],
            &[mix::NORMAL],
            &[amount::MANY],
        ),
    ]);

    scenery.add_shuffled(&[
        element(
            metal,
            avoid![c.berries, 5, c.forest, 3, c.mountain, 2, c.player, 20, c.rock, 3, c.metal, 3] & stay![eden, 2],
            &[size::NORMAL],
            &[mix::SAME],
            &[amount::TONS],
        ),
        element(
            metal,
            avoid![c.berries, 5, c.forest, 3, c.mountain, 2, c.player, 20, c.rock, 3, c.metal, 3] & stay![eden, 2],
            &[size::NORMAL],
            &[mix::SAME],
            &[amount::TONS],
        ),
        element(
            small_metal,
            avoid![c.berries, 5, c.forest, 3, c.mountain, 2, c.player, 20, c.rock, 3, c.metal, 3] & stay![eden, 2],
            &[size::NORMAL],
            &[mix::SAME],
            &[amount::TONS],
        ),
        element(
            stone,
            avoid![c.berries, 5, c.forest, 3, c.mountain, 2, c.player, 30, c.rock, 3, c.metal, 3] & stay![eden, 2],
            &[size::NORMAL],
            &[mix::SAME],
            &[amount::FEW],
        ),
        element(
            forests,
            avoid![c.berries, 5, c.forest, 8, c.metal, 3, c.mountain, 8, c.player, 20, c.rock, 3] & stay![eden, 2],
            &[size::HUGE],
            &[mix::SIMILAR],
            &[amount::SCARCE],
        ),
    ]);

    scenery.add_shuffled(&[
        element(
            game,
            avoid![c.animals, 2, c.forest, 2, c.metal, 2, c.mountain, 3, c.player, 20, c.rock, 2] & stay![eden, 2],
            &[size::NORMAL],
            &[mix::SAME],
            &[amount::MANY],
        ),
        element(
            straggler_trees,
            avoid![c.berries, 5, c.forest, 2, c.metal, 2, c.mountain, 8, c.player, 12, c.rock, 2] & stay![eden, 2],
            &[size::HUGE],
            &[mix::SAME],
            &[amount::SCARCE],
        ),
    ]);
    map.progress(80);

    map.place_nomads(
        map.new_class(),
        stay![c.land, 5] & avoid![c.forest, 2, c.rock, 4, c.metal, 4, c.berries, 2, c.animals, 2, c.mountain, 2],
    );

    map.set_ambient_color(0.521, 0.475, 0.322);
    map.set_sun_color(0.733, 0.746, 0.574);
    map.set_sun_rotation(PI);
    map.set_sun_elevation(1.0 / 2.0);
    map.set_fog_factor(0);
    map.set_fog_thickness(0);
    map.set_fog_color(0.69, 0.616, 0.541);
    map.set_effect("hdr");
    map.set_contrast(0.67);
    map.set_saturation(0.42);
    map.set_bloom(0.23);
}

/// Dry plains inside of the crater.
fn set_biome_lowlands(biome: &mut Biome) {
    biome.main_huntable_animal = "gaia/fauna_giraffe";
    biome.secondary_huntable_animal = "gaia/fauna_zebra";
    biome.main_terrain = "savanna_riparian_bank".into();
    biome.forest_floor1 = "savanna_dirt_rocks_b";
    biome.forest_floor2 = "savanna_dirt_rocks_c";
    biome.tier1_terrain = "savanna_dirt_rocks_a".into();
    biome.tier2_terrain = "savanna_grass_a".into();
    biome.tier3_terrain = "savanna_grass_b".into();
    biome.tier4_terrain = "savanna_forest_floor_a".into();
}

/// Greener land around the crater, where lions live.
fn set_biome_highlands(biome: &mut Biome) {
    biome.main_huntable_animal = "gaia/fauna_lioness";
    biome.secondary_huntable_animal = "gaia/fauna_lion";
    biome.main_terrain = "savanna_grass_a_wetseason".into();
    biome.forest_floor1 = "savanna_grass_a";
    biome.forest_floor2 = "savanna_grass_b";
    biome.tier1_terrain = "savanna_grass_a_wetseason".into();
    biome.tier2_terrain = "savanna_grass_b_wetseason".into();
    biome.tier3_terrain = "savanna_shrubs_a_wetseason".into();
    biome.tier4_terrain = "savanna_shrubs_b".into();
}

/// Land in the middle with larger animals.
fn set_biome_eden(biome: &mut Biome) {
    biome.main_huntable_animal = "gaia/fauna_rhinoceros_white";
    biome.secondary_huntable_animal = "gaia/fauna_elephant_african_bush";
}
