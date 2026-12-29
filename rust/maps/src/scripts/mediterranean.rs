//! Mediterranean: The Mediterranean, home to the Phoenicians, Greeks, Egyptians and later on Romans.
use super::common::*;
use crate::scenery::*;

pub fn generate(map: &RandomMap) {
    let water = "medit_sand_wet";
    let snowed_rocks = mix!["alpine_cliff_b", "alpine_cliff_snow"];
    let biome = map.biome_named("generic/aegean");
    let height_scale = |num| num * map.size() / 320.0;
    let height_sea_ground = height_scale(-6.0);
    let height_water_level = height_scale(0.0);
    let height_shoreline = height_scale(0.5);
    let height_snow = height_scale(10.0);
    map.start_tile_centered(height_water_level, biome.main_terrain);
    let center = map.center();
    map.shape_from_picture("mediterranean", 0, 40);
    map.progress(15);

    let mut scenery = Scenery::new(map, biome.clone());
    let c = scenery.classes;
    let desert = map.new_class();
    let steppe = map.new_class();
    let shoreline = map.new_class();
    let africa = map.new_class();
    let northern_europe = map.new_class();
    let southern_europe = map.new_class();
    let western_europe = map.new_class();
    let eastern_europe = map.new_class();

    let northern_top_left = vec2(map.tiles(0.3), map.tiles(0.7));
    let western_top_left = vec2(map.tiles(0.7), map.tiles(0.47));
    let africa_top = map.tiles(0.33);

    let climate_zones = [
        (
            northern_europe,
            vec2(northern_top_left.x, map.size()),
            vec2(map.size(), northern_top_left.y),
            "generic/arctic",
            ANYWHERE,
        ),
        (
            western_europe,
            vec2(0, map.size()),
            western_top_left,
            "generic/temperate",
            avoid![northern_europe, 0],
        ),
        (
            eastern_europe,
            vec2(western_top_left.x, map.size()),
            vec2(map.size(), western_top_left.y),
            "generic/autumn",
            avoid![northern_europe, 0],
        ),
        (
            southern_europe,
            vec2(0, africa_top),
            vec2(map.size(), western_top_left.y),
            "generic/aegean",
            ANYWHERE,
        ),
        (africa, vec2(0, africa_top), vec2(map.size(), 0), "generic/sahara", ANYWHERE),
    ];

    map.log("Lowering sea ground");
    map.create_area(
        Everywhere,
        level(height_sea_ground, 2),
        height(f64::NEG_INFINITY, height_water_level),
    );
    map.progress(20);
    map.log("Smoothing heightmap");
    map.create_area(Everywhere, smooth(1, map.scale(0.3, 0.8), 1), ANYWHERE);
    map.progress(25);
    map.log("Marking water");
    map.create_area(Everywhere, mark(c.water), height(f64::NEG_INFINITY, height_water_level));
    map.progress(30);
    map.log("Marking land");
    map.create_area(disk(map.tiles(0.5)).at(center), mark(c.land), avoid![c.water, 0]);
    map.progress(35);
    map.log("Marking climate zones");
    for (class, corner1, corner2, biome, constraint) in &climate_zones {
        let biome = map.biome_named(biome);
        map.create_area(rect(*corner1, *corner2, f64::INFINITY), mark(*class), constraint);

        map.create_area(
            rect(*corner1, *corner2, f64::INFINITY),
            cover(biome.main_terrain),
            height(height_water_level, f64::INFINITY) & constraint,
        );
    }
    map.progress(40);
    map.log("Fuzzing biome borders");
    for (class, _, _, biome, _) in &climate_zones {
        let biome = map.biome_named(biome);

        map.create_layered_patches(
            [map.scale(3, 6), map.scale(5, 10), map.scale(8, 21)],
            terrains![
                mix![biome.main_terrain, biome.tier1_terrain],
                mix![biome.tier1_terrain, biome.tier2_terrain],
                mix![biome.tier2_terrain, biome.tier3_terrain]
            ],
            &[1.0, 1.0],
            avoid![c.forest, 2, c.water, 2, c.mountain, 2, c.dirt, 5, c.player, 8] & border(*class, 3, 3),
            map.scale(20, 60),
            c.dirt,
        );
    }
    map.progress(45);

    if !map.settings.nomad {
        map.log("Finding player positions");

        let players = map.place_at_random(&map.players_by_team(), avoid![c.mountain, 5] & stay![c.land, map.scale(8, 25)]);

        map.log("Flatten the initial CC area and placing playerbases");
        for i in 0..map.player_count() {
            let zone = climate_zones.iter().find(|zone| map.is_marked(zone.0, players.positions[i]));
            scenery.biome = map.biome_named(zone.map_or("generic/aegean", |zone| zone.3));

            map.create_area(
                clump(disk_area(map.base_radius() * 0.8), 0.95, 0.6, f64::INFINITY).at(players.positions[i]),
                level(map.height(players.positions[i]), 6),
                ANYWHERE,
            );

            let defence = if map.size() >= 384.0 { Defence::Walls } else { Defence::None };
            scenery.place_base(players.ids[i], players.positions[i], defence);
        }
    }
    map.progress(50);

    for (class, _, _, biome, _) in &climate_zones {
        scenery.biome = map.biome_named(biome);
        let biome = &scenery.biome;
        map.log("Painting shoreline");
        map.create_area(
            Everywhere,
            (cover(biome.shore), mark(shoreline)),
            stay![*class, 0] & height(f64::NEG_INFINITY, height_shoreline),
        );

        map.log("Painting cliffs");
        map.create_area(
            Everywhere,
            (cover(biome.cliff), mark(c.mountain)),
            stay![*class, 0] & avoid![c.water, 2] & slope(2, f64::INFINITY),
        );

        map.log("Placing resources");
        scenery.add(&[
            element(
                metal,
                avoid![
                    c.berries, 5, c.forest, 3, c.mountain, 2, c.player, 30, c.rock, 10, c.metal, 25, c.water, 4
                ] & stay![*class, 0],
                &[size::NORMAL],
                &[mix::SAME],
                &[amount::MANY],
            ),
            element(
                stone,
                avoid![
                    c.berries, 5, c.forest, 3, c.mountain, 2, c.player, 30, c.rock, 10, c.metal, 25, c.water, 4
                ] & stay![*class, 0],
                &[size::NORMAL],
                &[mix::SAME],
                &[amount::MANY],
            ),
            element(
                forests,
                avoid![
                    c.berries, 3, c.forest, 15, c.metal, 3, c.mountain, 2, c.player, 12, c.rock, 2, c.water, 2
                ] & stay![*class, 0],
                &[size::NORMAL],
                &[mix::NORMAL],
                &[amount::NORMAL],
            ),
            element(
                small_metal,
                avoid![
                    c.berries, 5, c.forest, 3, c.mountain, 2, c.player, 30, c.rock, 10, c.metal, 15, c.water, 4
                ] & stay![*class, 0],
                &[size::NORMAL],
                &[mix::SAME],
                &[amount::FEW, amount::NORMAL, amount::MANY],
            ),
            element(
                fruits,
                avoid![
                    c.berries, 30, c.forest, 2, c.metal, 4, c.mountain, 2, c.player, 20, c.rock, 4, c.water, 2
                ] & stay![*class, 0],
                &[size::NORMAL],
                &[mix::NORMAL],
                &[amount::MANY],
            ),
            element(
                game,
                avoid![
                    c.animals, 10, c.forest, 1, c.metal, 2, c.mountain, 1, c.player, 15, c.rock, 2, c.water, 3
                ] & stay![*class, 0],
                &[size::NORMAL],
                &[mix::NORMAL],
                &[amount::MANY],
            ),
            element(
                game,
                avoid![
                    c.animals, 10, c.forest, 1, c.metal, 2, c.mountain, 1, c.player, 15, c.rock, 2, c.water, 1
                ] & stay![*class, 0],
                &[size::SMALL],
                &[mix::NORMAL],
                &[amount::TONS],
            ),
            element(
                straggler_trees,
                avoid![
                    c.berries, 5, c.forest, 5, c.metal, 2, c.mountain, 1, c.player, 12, c.rock, 2, c.water, 3
                ] & stay![*class, 0],
                &[size::NORMAL],
                &[mix::NORMAL],
                &[amount::NORMAL],
            ),
            element(
                patches,
                avoid![c.dirt, 5, c.forest, 2, c.mountain, 2, c.player, 12, c.water, 3] & stay![*class, 0],
                &[size::NORMAL],
                &[mix::NORMAL],
                &[amount::TONS],
            ),
            element(
                plants,
                avoid![c.forest, 2, c.mountain, 2, c.player, 12, c.water, 4] & stay![*class, 0],
                &[size::SMALL],
                &[mix::SAME],
                &[amount::NORMAL],
            ),
        ]);
    }
    map.progress(60);
    map.log("Painting water");
    map.create_area(Everywhere, cover(water), height(f64::NEG_INFINITY, height_water_level));
    map.log("Painting snow on mountains");
    map.create_area(
        Everywhere,
        cover(snowed_rocks),
        height(height_snow, f64::INFINITY) & avoid![africa, 0, southern_europe, 0, c.player, 6],
    );

    map.progress(70);
    map.log("Placing fish");
    scenery.biome.fish = "gaia/fish/generic";
    scenery.add(&[element(
        fish,
        avoid![c.fish, 10] & stay![c.water, 4],
        &[size::NORMAL],
        &[mix::SIMILAR],
        &[amount::MANY],
    )]);
    map.progress(85);
    map.log("Placing whale");
    scenery.biome.fish = "gaia/fauna_whale_fin";
    scenery.add(&[element(
        fish,
        avoid![c.fish, 2, desert, 50, steppe, 50] & stay![c.water, 7],
        &[size::SMALL],
        &[mix::SAME],
        &[amount::SCARCE],
    )]);
    map.progress(95);

    map.place_nomads(
        map.new_class(),
        stay![c.land, 5] & avoid![c.forest, 2, c.rock, 4, c.metal, 4, c.berries, 2, c.animals, 2, c.mountain, 2],
    );

    map.set_wind_angle(-0.589049);
    map.set_water_tint(0.556863, 0.615686, 0.643137);
    map.set_water_color(0.494118, 0.639216, 0.713726);
    map.set_water_waviness(8);
    map.set_water_murkiness(0.87);
    map.set_water_type("ocean");
    map.set_ambient_color(0.72, 0.72, 0.82);
    map.set_sun_color(0.733, 0.746, 0.574);
    map.set_sun_rotation(PI * 0.95);
    map.set_sun_elevation(PI / 6.0);
    map.set_sky("cumulus");
    map.set_fog_factor(0);
    map.set_fog_thickness(0);
    map.set_fog_color(0.69, 0.616, 0.541);
    map.set_effect("hdr");
    map.set_contrast(0.67);
    map.set_saturation(0.42);
    map.set_bloom(0.23);
}
