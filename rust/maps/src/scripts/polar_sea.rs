//! Polar Sea: Players start in a cold polar region barren of vegetation.
use super::common::*;

pub fn generate(map: &RandomMap) {
    let primary = mix!["alpine_snow_01"];
    let secondary = "alpine_snow_02";
    let shore = "alpine_ice_01";
    let water = "alpine_ice_01";
    let arctic_fox = "gaia/fauna_fox_arctic";
    let arctic_wolf = "gaia/fauna_wolf_arctic_violent";
    let muskox = "gaia/fauna_muskox";
    let walrus = "gaia/fauna_walrus";
    let whale_fin = "gaia/fauna_whale_fin";
    let whale_humpback = "gaia/fauna_whale_humpback";
    let fish = "gaia/fish/generic";
    let stone_large = "gaia/rock/polar_01";
    let stone_small = "gaia/rock/alpine_small";
    let metal_large = "gaia/ore/polar_01";
    let wood_treasure = "gaia/treasure/wood";
    let market = "skirmish/structures/default_market";
    let rock_large = "actor|geology/stone_granite_med.xml";
    let rock_medium = "actor|geology/stone_granite_med.xml";
    let iceberg = "actor|props/special/eyecandy/iceberg.xml";
    let height_sea_ground = -10.0;
    let height_land = 2.0;
    map.start(height_land, primary);
    let player_count = map.player_count();
    let center = map.center();
    let player = map.new_class();
    let water_class = map.new_class();
    let dirt = map.new_class();
    let rock = map.new_class();
    let metal = map.new_class();
    let hill = map.new_class();
    let food = map.new_class();
    let base_resource = map.new_class();
    let arctic_wolf_class = map.new_class();
    let players = map.place_in_any_circle(map.tiles(0.35));
    let treasures = vec![(wood_treasure, if map.settings.nomad { 16.0 } else { 14.0 })];
    map.log("Creating player markets");
    if !map.settings.nomad {
        for i in 0..player_count {
            let market_pos = (players.positions[i] + vec2(12, 0).rotate(map.random.angle())).round();
            map.place(market, players.ids[i], market_pos, BUILDING_ANGLE);
            map.mark_civic_centre(market_pos, base_resource);
        }
    }

    // No berries, no trees, no decoratives
    map.place_bases(
        &players,
        &Base {
            defence: Defence::Towers,
            city: Some(City::new(secondary, secondary)),
            animals: Some(Animals::new(muskox)),
            mines: Some(Mines::new([metal_large, stone_large])),
            treasures: treasures.clone(),
            ..Base::new(player, base_resource)
        },
    );
    map.progress(30);
    map.log("Creating central lake");
    map.create_area(
        chain(2, map.scale(5, 16).floor(), map.scale(35, 200).floor(), f64::INFINITY)
            .starting_with(&[map.tiles(0.17).floor()])
            .at(center),
        (
            layered(terrains![shore, water], &[1.0]),
            level(height_sea_ground, 4),
            mark(water_class),
        ),
        avoid![player, 20],
    );

    map.progress(40);
    map.log("Creating small lakes");
    map.create_areas(
        chain(1, map.scale(2, 4).floor(), map.scale(20, 140).floor(), 0.7),
        (
            layered(terrains![shore, water], &[1.0]),
            level(height_sea_ground, 5),
            mark(water_class),
        ),
        avoid![player, 20],
        (map.scale(10, 16), 1),
    );
    map.progress(50);
    map.create_bumps(avoid![water_class, 2, player, 20]);
    map.progress(60);

    map.create_hills(
        terrains![secondary, secondary, secondary],
        avoid![player, 20, hill, 35],
        hill,
        map.scale(20, 240),
    );
    map.progress(65);
    map.log("Creating glacier patches");
    map.create_patches(
        [map.scale(10, 20), map.scale(20, 30)],
        secondary,
        avoid![water_class, 3, dirt, 5, player, 12],
        map.scale(15, 45),
        dirt,
    );
    map.progress(70);
    map.log("Creating stone mines");
    map.create_mines(
        [
            vec![
                item(stone_small, 0, 2, 0, 4).turned(0, 2.0 * PI).apart(1),
                item(stone_large, 1, 1, 0, 4).turned(0, 2.0 * PI).apart(4),
            ],
            vec![item(stone_small, 2, 5, 1, 3)],
        ],
        avoid![water_class, 3, player, 20, rock, 18, hill, 2],
        rock,
    );

    map.log("Creating metal mines");
    map.create_mines(
        [vec![item(metal_large, 1, 1, 0, 4)]],
        avoid![water_class, 3, player, 20, metal, 18, rock, 5, hill, 2],
        metal,
    );
    map.progress(75);

    map.create_decoration(
        [
            (vec![item(rock_medium, 1, 3, 0, 1)], map.scale_area(16)),
            (vec![item(rock_large, 1, 2, 0, 1), item(rock_medium, 1, 3, 0, 2)], map.scale_area(8)),
        ],
        avoid![water_class, 0, player, 0],
    );

    map.create_decoration(
        [(vec![item(iceberg, 1, 1, 1, 1)], map.scale_area(8))],
        stay![water_class, 4] & avoid![hill, 2],
    );
    map.progress(80);

    map.create_food(
        [
            (vec![item(arctic_fox, 1, 2, 0, 3)], 3 * player_count),
            (
                vec![item(if map.settings.nomad { arctic_fox } else { arctic_wolf }, 4, 6, 0, 4)],
                5 * player_count,
            ),
            (vec![item(walrus, 2, 3, 0, 2)], 5 * player_count),
            (vec![item(muskox, 2, 3, 0, 2)], 12 * player_count),
        ],
        avoid![player, 35, food, 16, water_class, 2, metal, 4, rock, 4, hill, 2],
        food,
    );

    map.create_food(
        [
            (vec![item(whale_fin, 1, 2, 0, 2)], map.scale(1, 6) * 3.0),
            (vec![item(whale_humpback, 1, 2, 0, 2)], map.scale(1, 6) * 3.0),
        ],
        avoid![food, 20, hill, 5] & stay![water_class, 6],
        food,
    );

    map.create_food(
        [(vec![item(fish, 2, 3, 0, 2)], 100)],
        avoid![food, 12, hill, 5] & stay![water_class, 6],
        food,
    );
    map.progress(85);

    // Create trigger points where wolves spawn
    map.scatter(
        &group([item("trigger/trigger_point_A", 1, 1, 0, 0)]).marking(arctic_wolf_class),
        avoid![water_class, 2, metal, 4, rock, 4, player, 15, hill, 2, arctic_wolf_class, 20],
        1000,
    );
    map.progress(95);

    let dawn = if map.settings.daytime.is_empty() {
        map.random.chance(1.0 / 3.0)
    } else {
        map.settings.daytime == "dawn"
    };
    if dawn {
        map.set_sky("sunset 1");
        map.set_sun_color(0.8, 0.7, 0.6);
        map.set_ambient_color(0.7, 0.6, 0.7);
        map.set_sun_elevation(PI * map.random.float(1.0 / 24.0, 1.0 / 7.0));
    } else {
        map.set_sky(map.random.pick(&["cumulus", "rain", "mountainous", "overcast", "rain", "stratus"]));
        map.set_sun_elevation(PI * map.random.float(1.0 / 9.0, 1.0 / 7.0));
    }

    let constraint = avoid![water_class, 4, metal, 4, rock, 4, hill, 4, food, 2];
    if let Some(players) = map.place_nomads(player, &constraint) {
        for position in players.positions {
            map.place_base_treasures(position, &treasures, base_resource);
        }
    }

    map.set_sun_rotation(map.random.angle());
    map.set_water_color(0.3, 0.3, 0.4);
    map.set_water_tint(0.75, 0.75, 0.75);
    map.set_water_murkiness(0.92);
    map.set_water_waviness(0.5);
    map.set_water_type("clap");
    map.set_fog_thickness(0.76);
    map.set_fog_factor(0.7);
    map.set_effect("hdr");
    map.set_contrast(0.6);
    map.set_saturation(0.45);
    map.set_bloom(0.4);
}
