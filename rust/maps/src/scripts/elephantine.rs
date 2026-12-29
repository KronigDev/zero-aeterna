//! Elephantine: Forming the traditional frontier between ancient Kush and Egypt, the fortified Island of Elephantine was situated on the
//! Nile River at the first cataract.
use super::common::*;

pub fn generate(map: &RandomMap) {
    let primary = mix!["savanna_dirt_rocks_a_red", "savanna_dirt_a_red", "savanna_dirt_b_red"];
    let dirt = mix![
        "new_savanna_dirt_c",
        "new_savanna_dirt_d",
        "savanna_dirt_b_red",
        "savanna_dirt_plants_cracked"
    ];
    let water = "desert_sand_wet";
    let road = "savanna_tile_a_red";
    let road_island = "savanna_tile_a";
    let road_wild_island = "savanna_dirt_rocks_a";
    let grasses = [
        "savanna_shrubs_a_wetseason",
        "alpine_grass_b_wild",
        "medit_shrubs_a",
        "steppe_grass_green_a",
    ];
    let grass = Terrain::from(grasses);
    let forest_floor_land = "savanna_forestfloor_b_red";
    let forest_floor_island = *map.random.pick(&grasses);
    let acacia = "gaia/tree/acacia";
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

    let treasure = [
        "gaia/treasure/food_barrel",
        "gaia/treasure/food_bin",
        "gaia/treasure/wood",
        "gaia/treasure/metal",
        "gaia/treasure/stone",
    ];
    let berry_bush = "gaia/fruit/berry_05";
    let gazelle = "gaia/fauna_gazelle";
    let rhino = "gaia/fauna_rhinoceros_white";
    let warthog = "gaia/fauna_boar";
    let giraffe = "gaia/fauna_giraffe";
    let giraffe_infant = "gaia/fauna_giraffe_infant";
    let elephant = "gaia/fauna_elephant_african_bush";
    let elephant_infant = "gaia/fauna_elephant_african_infant";
    let lion = "gaia/fauna_lion";
    let lioness = "gaia/fauna_lioness";
    let crocodile = "gaia/fauna_crocodile_nile";
    let fish = "gaia/fish/tilapia";
    let hawk = "birds/buzzard";

    // The main temple on elephantine was very similar looking
    // (Greco-Roman-Egyptian):
    let wonder = ["structures/ptol/wonder"];
    let temples = ["structures/kush/temple_amun", "structures/kush/temple"];
    let pyramid = "structures/kush/pyramid_large";
    let towers = [
        "uncapturable|structures/kush/sentry_tower",
        "uncapturable|structures/kush/sentry_tower",
        "uncapturable|structures/kush/defense_tower",
    ];

    let (heroes, others): (Vec<Name>, Vec<Name>) = map.find_templates("units/kush/").iter().partition(|name| name.contains("/hero_"));
    let is_townsman = |name: &Name| {
        let template = map.template(name);
        let classes = template.text_at("Identity/VisibleClasses").unwrap_or_default();
        classes
            .split_whitespace()
            .any(|class| ["Soldier", "Healer", "Female"].contains(&class))
    };
    let units: Vec<Name> = others.into_iter().filter(is_townsman).collect();

    let rock = "actor|geology/stone_savanna_med.xml";

    let statues = [
        "actor|props/structures/kushites/statue_bird.xml",
        "actor|props/structures/kushites/statue_lion.xml",
        "actor|props/structures/kushites/statue_ram.xml",
    ];

    let bushes_shoreline = [
        "actor|props/flora/ferns.xml",
        "actor|props/flora/ferns.xml",
        "actor|props/flora/ferns.xml",
        "actor|props/flora/ferns.xml",
        "actor|props/flora/bush.xml",
        "actor|props/flora/bush_medit_la.xml",
        "actor|props/flora/bush_medit_la_lush.xml",
        "actor|props/flora/bush_medit_me_lush.xml",
        "actor|props/flora/bush_medit_sm.xml",
        "actor|props/flora/bush_medit_sm_lush.xml",
        "actor|props/flora/bush_tempe_la_lush.xml",
    ];
    let bushes_islands: [Name; 14] =
        std::array::from_fn(|i| bushes_shoreline.get(i).copied().unwrap_or("actor|props/flora/foliagebush.xml"));

    let bushes_desert = [
        "actor|props/flora/bush_dry_a.xml",
        "actor|props/flora/bush_medit_la_dry.xml",
        "actor|props/flora/bush_medit_me_dry.xml",
        "actor|props/flora/bush_medit_sm.xml",
        "actor|props/flora/bush_medit_sm_dry.xml",
        "actor|props/flora/bush_tempe_me_dry.xml",
        "actor|props/flora/grass_soft_dry_large_tall.xml",
        "actor|props/flora/grass_soft_dry_small_tall.xml",
    ];

    let palm_forest = |floor: Name| {
        let palms = palms.map(|palm| grown(floor, palm));
        Terrain::mixed([&[floor.into()], &palms[..], &[floor.into()]].concat())
    };
    let acacia_forest = |floor: Name| mix![floor, grown(floor, acacia), floor];
    let height_sea_ground = -6.0;
    let height_water_level = 0.0;
    let height_shore = 0.5;
    let height_offset_path = -map.size() / 80.0;
    let min_height = -1.0;
    let max_height = 2.0;
    map.start_tile_centered(0, primary);
    let center = map.center();
    let water_class = map.new_class();
    let island = map.new_class();
    let cliff = map.new_class();
    let player = map.new_class();
    let base_resource = map.new_class();
    let forest = map.new_class();
    let dirt_class = map.new_class();
    let rock_class = map.new_class();
    let metal = map.new_class();
    let food = map.new_class();
    let temple = map.new_class();
    let tower = map.new_class();
    let statue = map.new_class();
    let soldier = map.new_class();
    let treasure_class = map.new_class();
    let path_class = map.new_class();
    let river_angle = 0.22 * PI;
    let river_width_border = map.tiles(0.27);
    let river_width_center = map.tiles(0.35);

    let avoid_collisions = avoid![
        player, 15, water_class, 1, forest, 1, rock_class, 4, metal, 4, food, 6, path_class, 1, temple, 11, cliff, 0, statue, 2, soldier,
        3, tower, 2, treasure_class, 1
    ];

    map.shape_from_picture("elephantine", min_height, max_height);
    map.progress(3);
    map.log("Lowering sea ground");
    map.create_area(
        Everywhere,
        (level(height_sea_ground, 4), mark(water_class)),
        height(f64::NEG_INFINITY, height_water_level),
    );
    map.progress(6);
    map.log("Smoothing heightmap");
    map.create_area(Everywhere, smooth(1, map.scale(0.1, 0.5), 1), ANYWHERE);
    map.progress(10);
    map.log("Marking islands");
    let areas_island = &[map.create_area(
        polygon(
            &[
                vec2(center.x - river_width_border / 2.0, map.size()),
                vec2(center.x - river_width_border / 2.0, 0),
                vec2(center.x - river_width_center / 2.0, center.y),
                vec2(center.x + river_width_center / 2.0, center.y),
                vec2(center.x + river_width_border / 2.0, map.size()),
                vec2(center.x + river_width_border / 2.0, 0),
            ]
            .map(|corner| corner.rotate_around(river_angle, center)),
            f64::INFINITY,
        ),
        mark(island),
        avoid![player, 0, water_class, 0],
    )];
    map.progress(13);
    map.log("Painting islands");
    map.create_area(Everywhere, cover(grass), stay![island, 0]);
    map.progress(16);
    map.log("Painting water and shoreline");
    map.create_area(Everywhere, cover(water), height(f64::NEG_INFINITY, height_shore));
    map.progress(19);

    map.place_bases(
        &map.place_beside_river(river_angle, map.tiles(0.62)),
        &Base {
            constraint: avoid![water_class, 4],
            defence: Defence::Towers,
            city: Some(City::new(road, road)),
            animals: Some(Animals::chicken()),
            berries: Some(Berries::new(berry_bush)),
            mines: Some(Mines::new([metal_large, stone_large])),
            trees: Some(Trees::new(acacia, 2)),
            decoration: Some(Decoration::new(map.random.pick(&bushes_desert))),
            ..Base::new(player, base_resource)
        },
    );
    map.progress(22);
    map.log("Creating temple");
    let group_temple = map.place_groups_in(
        areas_island,
        &group([any_item(if map.size() >= 320.0 { &wonder[..] } else { &temples }, 1, 1, 0, 1).turned(river_angle, river_angle)])
            .marking(temple),
        stay![island, map.scale(10, 20)],
        (1, 200),
    );
    map.progress(34);
    map.log("Creating pyramid");
    let group_pyramid = map.place_groups_in(
        areas_island,
        &group([item(pyramid, 1, 1, 0, 1).turned(river_angle, river_angle)]).marking(temple),
        stay![island, map.scale(10, 20)] & avoid![temple, map.scale(20, 50)] & &avoid_collisions,
        (1, 200),
    );
    map.progress(37);
    map.log("Painting city patches");
    let place_of = |groups: &[Vec<Object>]| groups.first()?.first().map(|object| object.position);
    let city_centers: Vec<Vec2> = [place_of(&group_temple), place_of(&group_pyramid)].into_iter().flatten().collect();
    let area_city_patch: Vec<Area> = [(place_of(&group_temple), 10), (place_of(&group_pyramid), 6)]
        .into_iter()
        .filter_map(|(place, radius)| {
            let ground = layered(terrains![road_wild_island, road_island], &[2.0]);
            Some(map.create_area(disk(radius).at(place?), ground, stay![island, 2]))
        })
        .collect();
    map.progress(40);
    map.log("Painting city path");
    if let [temple, pyramid] = city_centers[..] {
        map.create_area(
            path(temple, pyramid, 4, 0.3, 4, 0.2, 0.05, 0),
            (
                layered(terrains![road_wild_island, road_island], &[1.0]),
                raise(height_offset_path, 4),
                mark(path_class),
            ),
            ANYWHERE,
        );
    }
    map.progress(42);

    map.create_shaped_bumps(
        avoid![player, 10, water_class, 2, temple, 10, path_class, 1],
        map.scale(10, 500),
        Shape {
            min_radius: Some(1.0),
            max_radius: Some(8.0),
            circles: Some(4.0),
        },
        0.2,
        3,
    );
    map.progress(43);
    map.log("Marking cliffs");
    map.create_area(Everywhere, mark(cliff), avoid![water_class, 2] & slope(2, f64::INFINITY));
    map.progress(44);
    map.log("Creating stone mines");
    map.create_some_mines(
        [
            vec![
                item(stone_small, 0, 2, 0, 4).turned(0, 2.0 * PI).apart(1),
                item(stone_large, 1, 1, 0, 4).turned(0, 2.0 * PI).apart(4),
            ],
            vec![item(stone_small, 2, 5, 1, 3).turned(0, 2.0 * PI).apart(1)],
        ],
        avoid![water_class, 4, cliff, 4, player, 20, rock_class, 10, path_class, 1],
        rock_class,
        map.scale(6, 24),
    );
    map.progress(45);
    map.log("Creating metal mines");
    map.create_some_mines(
        [
            vec![
                item(metal_small, 0, 2, 0, 4).turned(0, 2.0 * PI).apart(1),
                item(metal_large, 1, 1, 0, 4).turned(0, 2.0 * PI).apart(4),
            ],
            vec![item(metal_small, 2, 5, 1, 3).turned(0, 2.0 * PI).apart(1)],
        ],
        avoid![water_class, 4, cliff, 4, player, 20, metal, 10, rock_class, 5, path_class, 1],
        metal,
        map.scale(6, 24),
    );
    map.progress(46);
    map.log("Creating kushite towers");
    map.place_groups(
        &group([any_item(&towers, 1, 1, 0, 1)]).marking(tower),
        stay![island, map.scale(4, 8)] & near(temple, 25) & avoid![tower, 12, player, 30] & &avoid_collisions,
        (map.scale(4, 12), 200),
    );
    map.progress(49);
    let (forest_trees, straggler_trees) = map.tree_counts(400, 3000, 0.7);
    map.create_forests(
        Forest::new(
            forest_floor_land,
            forest_floor_land,
            forest_floor_land,
            palm_forest(forest_floor_land),
            acacia_forest(forest_floor_land),
        ),
        &avoid_collisions & avoid![island, 0, player, 20, forest, 18, water_class, 2],
        forest,
        forest_trees / 2.0,
    );
    map.progress(52);

    map.create_forests(
        Forest::new(
            forest_floor_island,
            forest_floor_island,
            forest_floor_island,
            palm_forest(forest_floor_island),
            acacia_forest(forest_floor_island),
        ),
        stay![island, 0] & avoid![forest, 15, water_class, 2] & &avoid_collisions,
        forest,
        forest_trees / 2.0,
    );
    map.progress(55);
    map.log("Creating dirt patches");
    map.create_patches(
        [map.scale(5, 15)],
        dirt,
        avoid![water_class, 0, island, 0, forest, 0, dirt_class, 5, player, 12],
        map.scale(5, 30),
        dirt_class,
    );
    map.progress(58);
    map.log("Creating statues");
    map.place_groups_in(
        areas_island,
        &group([any_item(&statues, 1, 1, 0, 1)]).marking(statue),
        stay![island, map.scale(8, 24)] & near(temple, 10) & &avoid_collisions,
        (map.scale(2, 10), 400),
    );
    map.progress(61);
    map.log("Creating treasure");
    map.place_groups_in(
        &area_city_patch,
        &group([any_item(&treasure, 1, 2, 0, 1)]).marking(treasure_class),
        &avoid_collisions,
        (map.scale(4, 10), 100),
    );
    map.progress(62);
    map.log("Creating hero");
    map.place_groups(
        &group([any_item(&heroes, 1, 1, 0, 1)]).marking(soldier),
        stay![island, map.scale(2, 24)] & near(temple, 14) & &avoid_collisions,
        (1, 500),
    );
    map.progress(64);
    map.log("Creating soldiers");
    map.place_groups(
        &group([any_item(&units, 1, 1, 0, 1)]).marking(soldier),
        (stay![island, map.scale(2, 24)] & near(temple, 20)).remembered(map) & &avoid_collisions,
        (map.scale(12, 60), 200),
    );
    map.progress(67);
    map.log("Creating berries");
    map.place_groups(
        &group([item(berry_bush, 3, 5, 1, 2)]).marking(food),
        &avoid_collisions,
        (map.scale(4, 12), 250),
    );
    map.progress(70);
    map.log("Creating rhinos");
    map.place_groups(
        &group([item(rhino, 1, 1, 0, 1)]).marking(food),
        &avoid_collisions,
        (map.scale(2, 10), 50),
    );
    map.progress(73);
    map.log("Creating warthog");
    map.place_groups(
        &group([item(warthog, 1, 1, 0, 1)]).marking(food),
        &avoid_collisions,
        (map.scale(2, 10), 50),
    );
    map.progress(77);
    map.log("Creating gazelles");
    map.place_groups(
        &group([item(gazelle, 5, 7, 2, 4)]).marking(food),
        avoid![island, 1] & &avoid_collisions,
        (map.scale(2, 10), 50),
    );
    map.progress(80);
    map.log("Creating giraffes");
    map.place_groups(
        &group([item(giraffe, 2, 3, 2, 4), item(giraffe_infant, 2, 3, 2, 4)]).marking(food),
        &avoid_collisions,
        (map.scale(2, 10), 50),
    );
    map.progress(83);

    if !map.settings.nomad {
        map.log("Creating lions");
        map.place_groups(
            &group([item(lion, 1, 2, 2, 4), item(lioness, 2, 3, 2, 4)]).marking(food),
            &avoid_collisions,
            (map.scale(2, 10), 50),
        );
        map.progress(87);
    }

    map.log("Creating elephants");
    map.place_groups(
        &group([item(elephant, 2, 3, 2, 4), item(elephant_infant, 2, 3, 2, 4)]).marking(food),
        &avoid_collisions,
        (map.scale(2, 10), 50),
    );
    map.progress(88);
    map.log("Creating crocodiles");
    map.place_groups(
        &group([item(crocodile, 2, 3, 3, 5)]).marking(food),
        near(water_class, 3) & &avoid_collisions,
        (map.scale(2, 10), 50),
    );
    map.progress(89);
    map.log("Creating hawk");
    for _ in times(map.scale(0, 2)) {
        map.place_anywhere(hawk, 0, center, map.random.angle());
    }
    map.progress(90);
    map.log("Creating fish");
    map.place_groups(
        &group([item(fish, 1, 2, 0, 1)]).marking(food),
        stay![water_class, 2] & avoid![food, 12],
        (map.scale(125, 200), 50),
    );
    map.progress(91);
    map.create_straggler_trees(&[acacia], &avoid_collisions, forest, straggler_trees);
    map.progress(93);
    map.place_nomads(player, &avoid_collisions & avoid![island, 0]);
    map.progress(95);

    map.create_decoration(
        bushes_desert.map(|bush| (vec![item(bush, 0, 3, 2, 4)], map.scale(20, 150) * map.random.whole(1, 3))),
        avoid![island, 0] & &avoid_collisions,
    );
    map.progress(96);

    map.create_decoration(
        bushes_islands.map(|bush| (vec![item(bush, 0, 4, 2, 4)], map.scale(20, 150) * map.random.whole(1, 3))),
        stay![island, 0] & &avoid_collisions,
    );
    map.progress(97);

    map.create_decoration(
        [(vec![item(rock, 0, 4, 2, 4)], map.scale(80, 500))],
        avoid![island, 0] & &avoid_collisions,
    );
    map.progress(98);

    map.create_decoration(
        bushes_shoreline.map(|bush| (vec![item(bush, 0, 3, 2, 4)], map.scale(200, 1000))),
        height(height_water_level, height_shore) & &avoid_collisions,
    );
    map.progress(99);

    map.set_sky("cloudless");
    map.set_sun_color(1, 0.964706, 0.909804);
    map.set_sun_elevation(0.908117);
    map.set_sun_rotation(-0.558369);
    map.set_ambient_color(0.54902, 0.419608, 0.352941);
    map.set_fog_factor(0.195313);
    map.set_fog_thickness(0);
    map.set_fog_color(0.941176, 0.917647, 0.807843);
    map.set_water_type("lake");
    map.set_water_color(0.443137, 0.341176, 0.14902);
    map.set_water_tint(0.705882, 0.67451, 0.454902);
    map.set_water_waviness(8.4668);
    map.set_water_murkiness(0.92);
    map.set_wind_angle(0.625864);
    map.set_brightness(0.5234375);
    map.set_contrast(0.59961);
    map.set_saturation(0.4140625);
    map.set_bloom(0.285155);
    map.set_effect("hdr");
}
