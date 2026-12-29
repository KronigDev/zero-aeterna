//! English Channel: Players start in either northern France or southern Britain while the English channel separates them.
use super::common::*;

pub fn generate(map: &RandomMap) {
    let primary = "temp_grass_long";
    let grass = mix!["temp_grass", "temp_grass", "temp_grass_d"];
    let grass_d_forest = "temp_plants_bog";
    let grass_a = "temp_grass_plants";
    let grass_b = "temp_plants_bog";
    let grass_c = "temp_mud_a";
    let hill = mix!["temp_highlands", "temp_grass_long_b"];
    let cliff = mix!["temp_cliff_a", "temp_cliff_b"];
    let road = "temp_road";
    let road_wild = "temp_road_overgrown";
    let shore = "temp_dirt_gravel";
    let water = "temp_dirt_gravel_b";
    let beech = "gaia/tree/euro_beech";
    let poplar = "gaia/tree/poplar";
    let apple = "gaia/fruit/apple";
    let oak = "gaia/tree/oak";
    let berry_bush = "gaia/fruit/berry_01";
    let deer = "gaia/fauna_deer";
    let fish = "gaia/fish/generic";
    let goat = "gaia/fauna_goat";
    let boar = "gaia/fauna_boar";
    let stone_large = "gaia/rock/temperate_large";
    let stone_small = "gaia/rock/temperate_small";
    let metal_large = "gaia/ore/temperate_large";
    let grass_actor = "actor|props/flora/grass_soft_large_tall.xml";
    let grass_short = "actor|props/flora/grass_soft_large.xml";
    let rock_large = "actor|geology/stone_granite_large.xml";
    let rock_medium = "actor|geology/stone_granite_med.xml";
    let bush_medium = "actor|props/flora/bush_medit_me_lush.xml";
    let bush_small = "actor|props/flora/bush_medit_sm_lush.xml";
    let reeds = "actor|props/flora/reeds_pond_lush_a.xml";
    let lillies = "actor|props/flora/water_lillies.xml";
    let forest_d = mix![grown(grass_d_forest, beech), grass_d_forest];
    let height_sea_ground = -4.0;
    let height_shore = 1.0;
    let height_land = 3.0;
    map.start(height_shore, primary);
    let player_count = map.player_count();
    let center = map.center();
    let player = map.new_class();
    let hill_class = map.new_class();
    let forest = map.new_class();
    let water_class = map.new_class();
    let dirt = map.new_class();
    let rock = map.new_class();
    let metal = map.new_class();
    let food = map.new_class();
    let base_resource = map.new_class();
    let shallow = map.new_class();
    let start_angle = map.random.angle();

    map.place_bases(
        &map.place_beside_river(start_angle + PI / 2.0, map.tiles(0.6)),
        &Base {
            city: Some(City::new(road_wild, road)),
            animals: Some(Animals::chicken()),
            berries: Some(Berries::new(berry_bush)),
            mines: Some(Mines::new([metal_large, stone_large])),
            trees: Some(Trees::new(oak, 2)),
            decoration: Some(Decoration::new(grass_short)),
            ..Base::new(player, base_resource)
        },
    );
    map.progress(10);

    map.create_river(&River {
        start: vec2(0, center.y).rotate_around(start_angle, center),
        end: vec2(map.size(), center.y).rotate_around(start_angle, center),
        width: map.tiles(0.25),
        fade: map.scale(3, 10),
        bed: height_sea_ground,
        land: height_land,
        meander_short: 20.0,
        in_water: Some(&|position, height, _| {
            map.cover(position, if height < -1.5 { water.into() } else { shore.into() });
        }),
        on_land: Some(&|position, _, _| {
            map.set_height(position, height_land + 0.1);
        }),
        ..River::default()
    });

    map.progress(20);

    map.create_tributaries(
        &Tributaries {
            angle: start_angle,
            count: map.random.whole(9, map.scale(13, 21)),
            width: map.scale(10, 20),
            bed: height_sea_ground,
            heights: (-6.0, -1.5),
            max_angle: PI / 5.0,
            class: water_class,
            shallows: Some(shallow),
        },
        avoid![player, 8, base_resource, 4],
    );

    map.cover_heights(-5, 1, Limits::Lowest, water);
    map.cover_heights(1, height_land, Limits::Lowest, shore);
    map.mark_heights(-6, 0.5, Limits::Lowest, water_class);
    map.progress(25);
    map.create_bumps(avoid![water_class, 5, player, 20]);
    map.progress(30);

    map.create_hills(
        terrains![cliff, cliff, hill],
        avoid![player, 20, hill_class, 15, water_class, 5],
        hill_class,
        map.scale(1, 4) * player_count as f64,
    );
    map.progress(50);
    let (forest_trees, straggler_trees) = map.tree_counts(500, 3000, 0.7);
    map.create_forests(
        Forest::new(grass, grass_d_forest, grass_d_forest, forest_d, forest_d),
        avoid![player, 20, forest, 17, hill_class, 0, water_class, 6],
        forest,
        forest_trees,
    );
    map.progress(70);
    map.log("Creating dirt patches");
    map.create_layered_patches(
        [map.scale(3, 6), map.scale(5, 10), map.scale(8, 21)],
        terrains![mix![grass, grass_a], grass_b, mix![grass_b, grass_c]],
        &[1.0, 1.0],
        avoid![water_class, 1, forest, 0, hill_class, 0, dirt, 5, player, 6],
        map.scale(15, 45),
        dirt,
    );

    map.progress(80);
    map.log("Creating stone mines");
    map.create_mines(
        [
            vec![
                item(stone_small, 0, 2, 0, 4).turned(0, 2.0 * PI).apart(1),
                item(stone_large, 1, 1, 0, 4).turned(0, 2.0 * PI).apart(4),
            ],
            vec![item(stone_small, 2, 5, 1, 3)],
        ],
        avoid![water_class, 2, forest, 1, player, 20, rock, 10, hill_class, 2],
        rock,
    );

    map.log("Creating metal mines");
    map.create_mines(
        [vec![item(metal_large, 1, 1, 0, 4)]],
        avoid![water_class, 2, forest, 1, player, 20, metal, 10, rock, 5, hill_class, 2],
        metal,
    );
    map.progress(85);

    map.create_decoration(
        [
            (vec![item(rock_medium, 1, 3, 0, 1)], map.scale_area(16)),
            (vec![item(rock_large, 1, 2, 0, 1), item(rock_medium, 1, 3, 0, 2)], map.scale_area(8)),
            (vec![item(grass_short, 1, 2, 0, 1)], map.scale_area(13)),
            (
                vec![item(grass_actor, 2, 4, 0, 1.8), item(grass_short, 3, 6, 1.2, 2.5)],
                map.scale_area(13),
            ),
            (
                vec![item(bush_medium, 1, 2, 0, 2), item(bush_small, 2, 4, 0, 2)],
                map.scale_area(13),
            ),
        ],
        avoid![water_class, 1, forest, 0, player, 0, hill_class, 0],
    );

    map.create_decoration(
        [
            (vec![item(reeds, 1, 3, 0, 1)], map.scale(800, 12800)),
            (vec![item(lillies, 1, 2, 0, 1)], map.scale(800, 12800)),
        ],
        stay![shallow, 0],
    );

    map.create_food(
        [
            (vec![item(deer, 5, 7, 0, 4)], 3 * player_count),
            (vec![item(goat, 2, 3, 0, 2)], 3 * player_count),
            (vec![item(boar, 2, 3, 0, 2)], 3 * player_count),
        ],
        avoid![water_class, 1, forest, 0, player, 20, hill_class, 0, food, 15],
        food,
    );

    map.create_food(
        [(
            vec![item(berry_bush, 5, 7, 0, 4)],
            map.random.whole(1, 4) * player_count as f64 + 2.0,
        )],
        avoid![water_class, 3, forest, 0, player, 20, hill_class, 1, food, 10],
        food,
    );

    map.create_food(
        [(vec![item(fish, 2, 3, 0, 2)], map.scale(30, 45) * player_count as f64)],
        avoid![food, 6] & stay![water_class, 4],
        food,
    );

    map.create_straggler_trees(
        &[beech, poplar, apple],
        avoid![water_class, 1, forest, 1, hill_class, 1, player, 8, metal, 6, rock, 6],
        forest,
        straggler_trees,
    );

    map.set_sky("cirrus");
    map.set_water_color(0.114, 0.192, 0.463);
    map.set_water_tint(0.255, 0.361, 0.651);
    map.set_water_waviness(3);
    map.set_water_type("ocean");
    map.set_water_murkiness(0.83);
    map.set_fog_thickness(0.35);
    map.set_fog_factor(0.55);
    map.set_effect("hdr");
    map.set_saturation(0.62);
    map.set_contrast(0.62);
    map.set_bloom(0.37);
    map.place_nomads(player, avoid![water_class, 4, forest, 1, metal, 4, rock, 4, hill_class, 4, food, 2]);
}
