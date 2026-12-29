//! Arctic Summer: Summer has arrived to the cold regions of the north and with it have many animals, profiting from its milder climate.
use super::common::*;

pub fn generate(map: &RandomMap) {
    map.set_fog_thickness(0.46);
    map.set_fog_factor(0.5);
    map.set_effect("hdr");
    map.set_saturation(0.48);
    map.set_contrast(0.53);
    map.set_bloom(0.12);
    let primary = mix!["alpine_grass_rocky"];
    let forest_floor = "alpine_grass";
    let cliff = mix!["polar_cliff_a", "polar_cliff_b", "polar_cliff_snow"];
    let secondary = "alpine_grass";
    let half_snow = mix!["polar_grass_snow", "ice_dirt"];
    let snow_limited = mix!["polar_snow_rocks", "polar_ice"];
    let dirt = "ice_dirt";
    let shore = "alpine_shore_rocks";
    let water = "polar_ice_b";
    let hill = "polar_ice_cracked";
    let bush = "gaia/tree/bush_badlands";
    let bush2 = "gaia/tree/bush_temperate";
    let berry_bush = "gaia/fruit/berry_01";
    let rabbit = "gaia/fauna_rabbit";
    let muskox = "gaia/fauna_muskox";
    let deer = "gaia/fauna_deer";
    let wolf = "gaia/fauna_wolf";
    let whale_fin = "gaia/fauna_whale_fin";
    let whale_humpback = "gaia/fauna_whale_humpback";
    let fish = "gaia/fish/generic";
    let stone_large = "gaia/rock/alpine_large";
    let stone_small = "gaia/rock/alpine_small";
    let metal_large = "gaia/ore/alpine_large";
    let wood_treasure = "gaia/treasure/wood";
    let rock_large = "actor|geology/stone_granite_med.xml";
    let rock_medium = "actor|geology/stone_granite_med.xml";
    let forest = mix![grown(forest_floor, bush), grown(forest_floor, bush2), forest_floor];
    let height_sea_ground = -5.0;
    let height_land = 2.0;
    map.start(height_land, primary);
    let player_count = map.player_count();
    let player = map.new_class();
    let hill_class = map.new_class();
    let forest_class = map.new_class();
    let water_class = map.new_class();
    let dirt_class = map.new_class();
    let rock = map.new_class();
    let metal = map.new_class();
    let food = map.new_class();
    let base_resource = map.new_class();
    let players = map.place_by_pattern(map.tiles(0.35), map.tiles(0.1), map.random.angle());

    // No decoratives
    map.place_bases(
        &players,
        &Base {
            city: Some(City::new(primary, secondary)),
            animals: Some(Animals::new(rabbit)),
            berries: Some(Berries::new(berry_bush)),
            mines: Some(Mines::new([metal_large, stone_large])),
            treasures: vec![(wood_treasure, 10.0)],
            trees: Some(Trees {
                spread: (0.0, 3.0),
                ..Trees::new(bush, 20)
            }),
            ..Base::new(player, base_resource)
        },
    );
    map.progress(20);

    map.create_hills(
        terrains![primary, cliff, hill],
        avoid![player, 35, forest_class, 20, hill_class, 50, water_class, 2],
        hill_class,
        map.scale(1, 240),
    );

    map.progress(30);
    map.log("Creating lakes");
    map.create_areas(
        chain(1, map.scale(4, 8).floor(), map.scale(40, 180).floor(), f64::INFINITY),
        (
            layered(terrains![shore, water], &[1.0]),
            level(height_sea_ground, 5),
            mark(water_class),
        ),
        avoid![player, 15],
        map.scale(1, 20),
    );

    map.progress(45);

    map.create_shaped_bumps(
        avoid![player, 6, water_class, 2],
        map.scale(30, 300),
        Shape {
            min_radius: Some(1.0),
            max_radius: Some(8.0),
            circles: Some(4.0),
        },
        0.0,
        3,
    );

    map.cover_heights(4, 15, Limits::Neither, cliff);
    map.cover_heights(15, 100, Limits::Both, snow_limited);
    let (forest_trees, straggler_trees) = map.tree_counts(500, 3000, 0.7);
    map.create_forests(
        Forest::new(secondary, forest_floor, forest_floor, forest, forest),
        avoid![player, 20, forest_class, 14, hill_class, 20, water_class, 2],
        forest_class,
        forest_trees,
    );
    map.progress(60);
    map.log("Creating dirt patches");
    map.create_layered_patches(
        [map.scale(3, 6), map.scale(5, 10), map.scale(8, 21)],
        terrains![mix![dirt, half_snow], mix![half_snow, snow_limited]],
        &[2.0],
        avoid![water_class, 3, forest_class, 0, hill_class, 0, dirt_class, 5, player, 12],
        map.scale(15, 45),
        dirt_class,
    );

    map.log("Creating shrubs");
    map.create_patches(
        [map.scale(2, 4), map.scale(3, 7), map.scale(5, 15)],
        secondary,
        avoid![water_class, 3, forest_class, 0, hill_class, 0, dirt_class, 5, player, 12],
        map.scale(15, 45),
        dirt_class,
    );

    map.log("Creating grass patches");
    map.create_patches(
        [map.scale(2, 4), map.scale(3, 7), map.scale(5, 15)],
        secondary,
        avoid![water_class, 3, forest_class, 0, hill_class, 0, dirt_class, 5, player, 12],
        map.scale(15, 45),
        dirt_class,
    );
    map.progress(65);
    map.log("Creating stone mines");
    map.create_mines(
        [
            vec![
                item(stone_small, 0, 2, 0, 4).turned(0, 2.0 * PI).apart(1),
                item(stone_large, 1, 1, 0, 4).turned(0, 2.0 * PI).apart(4),
            ],
            vec![item(stone_small, 2, 5, 1, 3)],
        ],
        avoid![water_class, 3, forest_class, 1, player, 20, rock, 18, hill_class, 1],
        rock,
    );

    map.log("Creating metal mines");
    map.create_mines(
        [vec![item(metal_large, 1, 1, 0, 4)]],
        avoid![water_class, 3, forest_class, 1, player, 20, metal, 18, rock, 5, hill_class, 1],
        metal,
    );
    map.progress(70);

    map.create_decoration(
        [
            (vec![item(rock_medium, 1, 3, 0, 1)], map.scale_area(16)),
            (vec![item(rock_large, 1, 2, 0, 1), item(rock_medium, 1, 3, 0, 1)], map.scale_area(8)),
        ],
        avoid![water_class, 0, forest_class, 0, player, 0, hill_class, 0],
    );
    map.progress(75);

    map.create_food(
        [
            (vec![item(wolf, 3, 5, 0, 3)], 3 * player_count),
            (vec![item(rabbit, 6, 8, 0, 6)], 3 * player_count),
            (vec![item(deer, 3, 4, 0, 3)], 3 * player_count),
            (vec![item(muskox, 3, 4, 0, 3)], 3 * player_count),
        ],
        avoid![food, 20, hill_class, 5, water_class, 5],
        food,
    );

    map.create_food(
        [
            (vec![item(whale_fin, 1, 1, 0, 3)], 3 * player_count),
            (vec![item(whale_humpback, 1, 1, 0, 3)], 3 * player_count),
        ],
        avoid![food, 20] & stay![water_class, 6],
        food,
    );

    map.create_food(
        [(
            vec![item(berry_bush, 5, 7, 0, 4)],
            map.random.whole(1, 4) * player_count as f64 + 2.0,
        )],
        avoid![water_class, 3, forest_class, 0, player, 20, hill_class, 1, food, 10],
        food,
    );

    map.create_food(
        [(vec![item(fish, 2, 3, 0, 2)], 25 * player_count)],
        avoid![food, 10] & stay![water_class, 6],
        food,
    );

    map.progress(85);

    map.create_straggler_trees(
        &[bush, bush2],
        avoid![water_class, 5, forest_class, 3, hill_class, 1, player, 12, metal, 4, rock, 4],
        forest_class,
        straggler_trees,
    );

    map.place_nomads(
        player,
        avoid![forest_class, 1, water_class, 4, metal, 4, rock, 4, hill_class, 4, food, 2],
    );
    map.set_sky("sunset 1");
    map.set_sun_rotation(map.random.angle());
    map.set_sun_color(0.8, 0.7, 0.6);
    map.set_ambient_color(0.6, 0.5, 0.6);
    map.set_sun_elevation(PI * map.random.float(1.0 / 12.0, 1.0 / 7.0));
    map.set_water_color(0, 0.047, 0.286);
    map.set_water_tint(0.462, 0.756, 0.866);
    map.set_water_murkiness(0.92);
    map.set_water_waviness(1);
    map.set_water_type("clap");
}
