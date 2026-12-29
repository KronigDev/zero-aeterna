//! Lower Nubia: Known in the Greco-Roman world as the Triakontaschoinos, Lower Nubia was the area between the first and second cataracts
//! of the Nile and formed the traditional border region between Kush and Egypt.
use super::common::*;

pub fn generate(map: &RandomMap) {
    let sand = "desert_sand_dunes_100";
    let plateau = mix!["savanna_dirt_a", "savanna_dirt_b"];
    let nile_plants = "desert_plants_a";
    let cliff_upper = mix!["medit_cliff_italia", "medit_cliff_italia", "medit_cliff_italia_grass"];
    let road = "savanna_tile_a";
    let water = "desert_sand_wet";
    let acacia = "gaia/tree/acacia";
    let tree_dead = "gaia/tree/dead";
    let bush_badlands = "gaia/tree/bush_badlands";
    let berry_bush = "gaia/fruit/berry_05";
    let palms = [
        "gaia/tree/cretan_date_palm_tall",
        "gaia/tree/cretan_date_palm_short",
        "gaia/tree/palm_tropic",
        "gaia/tree/date_palm",
        "gaia/tree/senegal_date_palm",
        "gaia/tree/medit_fan_palm",
    ];
    let stone_large = "gaia/rock/savanna_large";
    let stone_small = "gaia/rock/desert_small";
    let metal_large = "gaia/ore/savanna_large";
    let metal_small = "gaia/ore/desert_small";
    let wood_treasure = "gaia/treasure/wood";
    let gazelle = "gaia/fauna_gazelle";
    let elephant = "gaia/fauna_elephant_african_bush";
    let elephant_infant = "gaia/fauna_elephant_african_infant";
    let lion = "gaia/fauna_lion";
    let lioness = "gaia/fauna_lioness";
    let hawk = "birds/buzzard";
    let pyramid = "structures/kush/pyramid_large";
    let rock = "actor|geology/stone_savanna_med.xml";
    let bushes = [
        "actor|props/flora/bush_dry_a.xml",
        "actor|props/flora/bush_medit_la_dry.xml",
        "actor|props/flora/bush_medit_me_dry.xml",
        "actor|props/flora/bush_medit_sm.xml",
        "actor|props/flora/bush_medit_sm_dry.xml",
        "actor|props/flora/bush_tempe_me_dry.xml",
        "actor|props/flora/grass_soft_dry_large_tall.xml",
        "actor|props/flora/grass_soft_dry_small_tall.xml",
    ];

    let height_scale = |num| num * map.size() / 320.0;
    let height_sea_ground = height_scale(-3.0);
    let height_water_level = height_scale(0.0);
    let height_nile_forests = height_scale(15.0);
    let height_plateau2 = height_scale(38.0);
    let min_height = -3.0;
    let max_height = 150.0;
    map.start_tile_centered(0, sand);
    let center = map.center();
    let water_class = map.new_class();
    let cliff = map.new_class();
    let player = map.new_class();
    let base_resource = map.new_class();
    let forest = map.new_class();
    let rock_class = map.new_class();
    let metal = map.new_class();
    let food = map.new_class();
    let pyramid_class = map.new_class();
    let passage = map.new_class();
    map.log("Loading heightmaps");
    let land = map.load_heights("lower_nubia_heightmap");
    let land_threshold = map.load_heights("lower_nubia_land_threshold");
    let water_threshold = map.load_heights("lower_nubia_water_threshold");
    map.progress(3);
    map.log("Composing heightmap");
    // Less of Lake Nasser, which is too young, and of the lakes in the valleys west of the Nile. Heights tell nothing about
    // where water is in such a dry country.
    let combined = Heights::new(land.side, |x, y| {
        if land_threshold.at(x, y) != 0.0 || water_threshold.at(x, y) != 0.0 {
            land.at(x, y)
        } else {
            min_height
        }
    });
    map.progress(6);
    map.log("Applying heightmap");
    map.create_area(Everywhere, FromHeights::new(&combined).between(min_height, max_height), ANYWHERE);
    map.progress(9);
    map.log("Lowering sea ground");
    map.create_area(
        Everywhere,
        (level(height_sea_ground, 3), mark(water_class)),
        height(f64::NEG_INFINITY, height_sea_ground),
    );
    map.progress(15);
    map.log("Creating Nile passages");
    let river_angle = PI * 3.0 / 4.0;
    for _ in times(map.scale(8, 15)) {
        let x = map.tiles(map.random.float(0, 1));
        map.create_area(
            path(
                vec2(x, 0).rotate_around(river_angle, center),
                vec2(x, map.size()).rotate_around(river_angle, center),
                map.scale(5, 7),
                0.2,
                5,
                0.2,
                0,
                f64::INFINITY,
            ),
            (
                Blend {
                    height: height_nile_forests,
                    share: 0.5,
                },
                smooth(2, 1.0, 2),
                mark(passage),
            ),
            near(water_class, 4) & avoid![passage, map.scale(15, 25)],
        );
    }
    map.progress(18);
    map.log("Smoothing heightmap");
    map.create_area(Everywhere, smooth(1, map.scale(0.5, 1), 1), ANYWHERE);
    map.progress(22);
    map.log("Marking water");
    map.create_area(Everywhere, mark(water_class), height(f64::NEG_INFINITY, height_sea_ground));
    map.progress(28);
    map.log("Marking cliffs");
    map.create_area(Everywhere, mark(cliff), slope(2, f64::INFINITY));
    map.progress(32);
    map.log("Painting water and shoreline");
    map.create_area(Everywhere, cover(water), height(f64::NEG_INFINITY, height_water_level));
    map.progress(35);
    map.log("Painting plateau");
    map.create_area(Everywhere, cover(plateau), height(height_plateau2, f64::INFINITY));
    map.progress(38);
    let mut players = Placement::default();
    if !map.settings.nomad {
        map.log("Finding player locations");
        let place = avoid![water_class, map.scale(8, 12), cliff, map.scale(8, 12)];
        players = map.place_at_random(&map.players_by_team(), place);

        map.log("Flatten the initial CC area");
        for &position in &players.positions {
            map.create_area(
                clump(disk_area(map.base_radius() * 0.8), 0.95, 0.6, f64::INFINITY).at(position),
                level(map.height(position), 6),
                ANYWHERE,
            );
        }
    }
    map.progress(43);

    map.place_bases(
        &players,
        &Base {
            constraint: avoid![cliff, 0, water_class, 0],
            city: Some(City::new(road, road)),
            animals: Some(Animals {
                count: Some((2.0, 3.0)),
                distance: 18.0,
                spread: (2.0, 4.0),
                ..Animals::new(gazelle)
            }),
            berries: Some(Berries::new(berry_bush)),
            mines: Some(Mines::new([metal_large, stone_large])),
            trees: Some(Trees {
                distance: (15.0, 16.0),
                spread: (2.0, 6.0),
                ..Trees::new(acacia, map.scale(3, 12))
            }),
            treasures: vec![(wood_treasure, 14.0)],
            decoration: Some(Decoration::new(map.random.pick(&bushes))),
            ..Base::new(player, base_resource)
        },
    );
    map.progress(50);
    map.log("Painting lower cliffs");
    map.create_area(Everywhere, cover(nile_plants), slope(2, f64::INFINITY) & near(water_class, 2));
    map.progress(55);
    map.log("Painting upper cliffs");
    map.create_area(Everywhere, cover(cliff_upper), avoid![water_class, 2] & slope(2, f64::INFINITY));
    map.progress(60);
    map.log("Creating stone mines");
    map.create_some_mines(
        [
            vec![
                item(stone_small, 0, 2, 0, 4).turned(0, 2.0 * PI).apart(1),
                item(stone_large, 1, 1, 0, 4).turned(0, 2.0 * PI).apart(4),
            ],
            vec![item(stone_small, 3, 6, 1, 3).turned(0, 2.0 * PI).apart(1)],
        ],
        avoid![water_class, 4, cliff, 4, player, 20, rock_class, 10],
        rock_class,
        map.scale(10, 30),
    );
    map.progress(63);
    map.log("Creating metal mines");
    map.create_some_mines(
        [
            vec![
                item(metal_small, 0, 2, 0, 4).turned(0, 2.0 * PI).apart(1),
                item(metal_large, 1, 1, 0, 4).turned(0, 2.0 * PI).apart(4),
            ],
            vec![item(metal_small, 3, 6, 1, 3).turned(0, 2.0 * PI).apart(1)],
        ],
        avoid![water_class, 4, cliff, 4, player, 20, metal, 10, rock_class, 5],
        metal,
        map.scale(10, 30),
    );
    map.progress(67);
    map.log("Creating pyramid");
    map.place_groups(
        &group([item(pyramid, 1, 1, 1, 1)]).marking(pyramid_class),
        near(water_class, 10) & avoid![water_class, 6, cliff, 6, player, 40, metal, 6, rock_class, 6],
        (1, 500),
    );
    map.progress(70);
    map.log("Creating trees near the Nile");
    map.place_groups(
        &group([any_item(&palms, 1, 2, 1, 1)]).marking(forest),
        near(water_class, map.scale(1, 8))
            & height(height_nile_forests, f64::INFINITY)
            & avoid![
                water_class, 0, cliff, 0, forest, 1, player, 12, base_resource, 5, metal, 4, rock_class, 4, pyramid_class, 6
            ],
        (map.scale(100, 1000), 200),
    );
    map.progress(73);

    let avoid_collisions = avoid![
        player, 12, base_resource, 5, water_class, 1, forest, 1, rock_class, 4, metal, 4, food, 6, cliff, 0, pyramid_class, 6
    ];

    map.log("Creating straggler trees and bushes");
    let straggler_tree_objects = [
        [item(acacia, 1, 1, 0, 0), item(bush_badlands, 0, 1, 2, 2)],
        [item(tree_dead, 1, 1, 0, 0), item(bush_badlands, 0, 1, 2, 2)],
    ];
    for objects in &straggler_tree_objects {
        map.place_groups(
            &group(objects).marking(forest),
            &avoid_collisions & avoid![water_class, 10, forest, 4],
            map.scale(10, 180),
        );
    }
    map.progress(77);
    map.log("Creating gazelles");
    map.place_groups(
        &group([item(gazelle, 5, 7, 2, 4)]).marking(food),
        &avoid_collisions,
        (map.scale(2, 10), 50),
    );
    map.progress(80);

    if !map.settings.nomad {
        map.log("Creating lions");
        map.place_groups(
            &group([item(lion, 1, 2, 2, 4), item(lioness, 2, 3, 2, 4)]).marking(food),
            &avoid_collisions,
            (map.scale(2, 10), 50),
        );
    }
    map.progress(83);
    map.log("Creating elephants");
    map.place_groups(
        &group([item(elephant, 2, 3, 2, 4), item(elephant_infant, 2, 3, 2, 4)]).marking(food),
        &avoid_collisions,
        (map.scale(2, 10), 50),
    );
    map.progress(86);

    map.place_nomads(
        player,
        avoid![
            water_class, 4, forest, 2, rock_class, 4, metal, 4, food, 2, cliff, 2, pyramid_class, 6
        ],
    );
    map.progress(90);
    map.log("Creating hawk");
    for _ in times(map.scale(0, 2)) {
        map.place_anywhere(hawk, 0, center, map.random.angle());
    }
    map.progress(91);

    map.create_decoration(
        bushes.map(|bush| (vec![item(bush, 0, 3, 2, 4)], map.scale(100, 800) * map.random.whole(1, 3))),
        near(water_class, 2) & height(height_water_level, f64::INFINITY) & avoid![forest, 0],
    );
    map.progress(92);
    map.create_decoration([(vec![item(rock, 0, 4, 2, 4)], map.scale(100, 600))], avoid![water_class, 0]);
    map.progress(95);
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
