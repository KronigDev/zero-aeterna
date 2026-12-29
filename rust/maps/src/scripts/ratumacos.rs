//! Ratumacos: Players start on the banks of the River Sequana (Seine) in Northern Gaul near the settlement of Ratumacos.
use super::common::*;
use crate::scenery::*;

pub fn generate(map: &RandomMap) {
    let mut biome = map.biome_named("generic/alpine");
    biome.main_terrain = "new_alpine_grass_d".into();
    biome.forest_floor1 = "alpine_grass_d";
    biome.forest_floor2 = "alpine_grass_c";
    biome.tier1_terrain = "new_alpine_grass_c".into();
    biome.tier2_terrain = "new_alpine_grass_b".into();
    biome.tier3_terrain = "alpine_grass_a".into();
    biome.tier4_terrain = "new_alpine_grass_e".into();
    biome.main_huntable_animal = "gaia/fauna_deer";
    biome.secondary_huntable_animal = "gaia/fauna_pig";
    biome.fish = "gaia/fish/tilapia";
    biome.tree1 = "gaia/tree/poplar";
    biome.tree2 = "gaia/tree/toona";
    biome.tree3 = "gaia/fruit/apple";
    biome.tree4 = "gaia/tree/acacia";
    biome.tree5 = "gaia/tree/carob";
    biome.grass = "actor|props/flora/grass_soft_large.xml";
    biome.grass_short = "actor|props/flora/grass_tufts_a.xml";
    biome.rock_large = "actor|geology/stone_granite_med.xml";
    biome.rock_medium = "actor|geology/stone_granite_small.xml";
    biome.bush_medium = "actor|props/flora/bush_tempe_a.xml";
    biome.bush_small = "actor|props/flora/bush_tempe_b.xml";
    biome.reeds = "actor|props/flora/reeds_pond_lush_a.xml";
    biome.lilies = "actor|props/flora/water_lillies.xml";
    let height_scale = |num| num * map.size() / 320.0;
    let height_reeds_min = height_scale(-2.0);
    let height_shallow = height_scale(-1.0);
    let height_water_level = height_scale(0.0);
    let height_shoreline = height_scale(3.0);
    let height_player = height_scale(10.0);
    map.start(0, biome.main_terrain);
    let center = map.center();
    let river_angle = 0.65 * PI;

    let scenery = Scenery::new(map, biome.clone());
    let c = scenery.classes;
    let shoreline = map.new_class();

    map.shape_from_picture("ratumacos", -3, 20);
    map.progress(15);
    map.log("Smoothing heightmap");
    map.create_area(Everywhere, smooth(1, 0.1, 1), ANYWHERE);
    map.progress(25);
    map.log("Creating shallows");
    for _ in times(map.scale(5, 12)) {
        let x = map.tiles(map.random.float(0, 1));
        map.create_passage(&Passage {
            start: vec2(x, 0).rotate_around(river_angle + PI / 2.0 * map.random.float(0.8, 1.2), center),
            end: vec2(x, map.size()).rotate_around(river_angle + PI / 2.0 * map.random.float(0.8, 1.2), center),
            start_width: map.scale(8, 12),
            end_width: map.scale(8, 12),
            smooth_width: 2.0,
            start_height: Some(height_shallow),
            end_height: Some(height_shallow),
            constraint: height(f64::NEG_INFINITY, height_shallow),
            ..Passage::default()
        });
    }

    map.log("Painting water");
    map.create_area(
        Everywhere,
        (cover(biome.water), mark(c.water)),
        height(f64::NEG_INFINITY, height_water_level),
    );
    map.progress(30);
    map.log("Marking land");
    map.create_area(Everywhere, mark(c.land), avoid![c.water, 0]);
    map.progress(35);
    map.log("Painting shoreline");
    map.create_area(
        Everywhere,
        (cover(biome.shore), mark(shoreline)),
        height(height_water_level, height_shoreline),
    );
    map.progress(40);

    map.place_bases(
        &map.place_beside_river(river_angle, map.tiles(0.6)),
        &Base {
            defence: Defence::Towers,
            city: Some(City::new(biome.road_wild, biome.road).with(level(height_player, 2))),
            animals: Some(Animals::chicken()),
            berries: Some(Berries::new(biome.fruit_bush)),
            mines: Some(Mines::new([biome.metal_large, biome.stone_large])),
            trees: Some(Trees::new(biome.tree1, 2)),
            decoration: Some(Decoration::new(biome.rock_medium)),
            ..Base::new(c.player, c.base_resource)
        },
    );

    scenery.add(&[
        element(
            patches,
            avoid![c.dirt, 5, c.forest, 2, c.mountain, 2, c.player, 12, c.water, 3, shoreline, 3],
            &[size::NORMAL],
            &[mix::NORMAL],
            &[amount::MANY],
        ),
        element(
            plants,
            avoid![c.forest, 2, c.mountain, 2, c.player, 12, c.water, 3, shoreline, 3],
            &[size::NORMAL],
            &[mix::NORMAL],
            &[amount::MANY],
        ),
    ]);

    scenery.add_shuffled(&[
        element(
            small_metal,
            avoid![
                c.berries, 5, c.forest, 3, c.mountain, 6, c.player, 30, c.rock, 20, c.metal, 30, c.water, 3, shoreline, 3
            ],
            &[size::NORMAL],
            &[mix::SAME],
            &[amount::FEW],
        ),
        element(
            metal,
            avoid![
                c.berries, 5, c.forest, 3, c.mountain, 6, c.player, 30, c.rock, 30, c.metal, 20, c.water, 3, shoreline, 3
            ],
            &[size::NORMAL],
            &[mix::SAME],
            &[amount::NORMAL],
        ),
        element(
            stone,
            avoid![
                c.berries, 5, c.forest, 3, c.mountain, 6, c.player, 30, c.rock, 30, c.metal, 20, c.water, 3, shoreline, 3
            ],
            &[size::NORMAL],
            &[mix::SAME],
            &[amount::NORMAL],
        ),
        element(
            forests,
            avoid![
                c.berries, 5, c.forest, 8, c.metal, 3, c.mountain, 6, c.player, 20, c.rock, 3, c.water, 2, shoreline, 2
            ],
            &[size::NORMAL],
            &[mix::SAME],
            &[amount::MANY],
        ),
    ]);

    scenery.add_shuffled(&[
        element(
            game,
            avoid![
                c.animals, 20, c.forest, 2, c.metal, 2, c.mountain, 6, c.player, 20, c.rock, 2, c.water, 3, shoreline, 3
            ],
            &[size::HUGE],
            &[mix::SIMILAR],
            &[amount::TONS],
        ),
        element(
            game,
            avoid![
                c.animals, 20, c.forest, 2, c.metal, 2, c.mountain, 6, c.player, 20, c.rock, 2, c.water, 3, shoreline, 3
            ],
            &[size::HUGE],
            &[mix::SIMILAR],
            &[amount::TONS],
        ),
        element(
            fruits,
            avoid![
                c.berries, 30, c.forest, 5, c.metal, 10, c.mountain, 2, c.player, 20, c.rock, 10, c.water, 3, shoreline, 3
            ],
            &[size::NORMAL],
            &[mix::SAME],
            &[amount::MANY],
        ),
        element(
            straggler_trees,
            avoid![
                c.berries, 5, c.forest, 4, c.metal, 2, c.mountain, 6, c.player, 12, c.rock, 2, c.water, 5, shoreline, 3
            ],
            &[size::NORMAL],
            &[mix::SAME],
            &[amount::TONS],
        ),
    ]);
    map.progress(80);

    map.create_decoration(
        [
            (vec![item(biome.reeds, 1, 3, 0, 1)], map.scale_area(1800)),
            (vec![item(biome.lilies, 1, 2, 0, 1)], map.scale_area(900)),
        ],
        height(height_reeds_min, height_shoreline),
    );
    map.progress(90);
    map.log("Placing fish");
    scenery.add(&[element(
        fish,
        avoid![c.fish, 10] & stay![c.water, 4],
        &[size::NORMAL],
        &[mix::SIMILAR],
        &[amount::FEW],
    )]);
    map.progress(95);

    map.place_nomads(
        map.new_class(),
        stay![c.land, 4] & avoid![c.forest, 1, c.rock, 4, c.metal, 4, c.animals, 1],
    );

    map.set_sun_color(0.733, 0.746, 0.574);
    map.set_water_height(20.0 + height_water_level);
    map.set_water_tint(0.224, 0.271, 0.270);
    map.set_water_color(0.224, 0.271, 0.270);
    map.set_water_waviness(8);
    map.set_water_murkiness(0.87);
    map.set_water_type("clap");
    map.set_ambient_color(0.521, 0.475, 0.322);
    map.set_sun_rotation(-PI);
    map.set_sun_elevation(PI / 6.25);
    map.set_fog_factor(0);
    map.set_fog_thickness(0);
    map.set_fog_color(0.69, 0.616, 0.541);
    map.set_effect("hdr");
    map.set_contrast(0.67);
    map.set_saturation(0.42);
    map.set_bloom(0.23);
}
