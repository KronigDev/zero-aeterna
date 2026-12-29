//! Jebel Barkal: Starting near the fertile banks of the Nile, the players besiege the heavily defended city Napata, which lies at the
//! foot of the hill Jebel Barkal, the “Pure Mountain”.
mod city;

use super::common::*;
use crate::walls::WallStyle;
use city::{Building, District, GroundOf};

pub fn generate(map: &RandomMap) {
    let sand = "desert_sand_dunes_100";
    let hilltop = mix!["new_savanna_dirt_c", "new_savanna_dirt_d"];
    let hill_ground = mix!["savanna_dirt_rocks_a", "savanna_dirt_rocks_b", "savanna_dirt_rocks_c"];
    let hill_cliff = mix!["savanna_cliff_a_red", "savanna_cliff_b_red"];
    let road_desert = "savanna_tile_a";
    let road_fertile_land = "savanna_tile_a";
    let water = "desert_sand_wet";
    let grasses = [
        "savanna_shrubs_a_wetseason",
        "alpine_grass_b_wild",
        "medit_shrubs_a",
        "steppe_grass_green_a",
    ];
    let grass = Terrain::from(grasses);
    let forest_floor_fertile = *map.random.pick(&grasses);
    let grass_transition1 = "desert_grass_a";
    let grass_transition2 = "steppe_grass_dirt_66";
    let path_terrain = "road2";
    let path_wild = "road_med";
    let acacia = "gaia/tree/acacia";
    let palm_path = "gaia/tree/cretan_date_palm_tall";
    let palms = [
        "gaia/tree/cretan_date_palm_tall",
        "gaia/tree/cretan_date_palm_short",
        "gaia/tree/palm_tropic",
        "gaia/tree/date_palm",
        "gaia/tree/senegal_date_palm",
        "gaia/tree/medit_fan_palm",
    ];
    let berry_bush_grapes = "gaia/fruit/grapes";
    let berry_bush_desert = "gaia/fruit/berry_05";
    let stone_large_desert = "gaia/rock/desert_large";
    let stone_small_desert = "gaia/rock/desert_small";
    let metal_large_desert = "gaia/ore/desert_large";
    let metal_small_desert = "gaia/ore/desert_small";
    let stone_large_fertile_land = "gaia/rock/desert_large";
    let stone_small_fertile_land = "gaia/rock/greece_small";
    let metal_large_fertile_land = "gaia/ore/desert_large";
    let metal_small_fertile_land = "gaia/ore/temperate_small";
    let food_treasure_bin = "gaia/treasure/food_bin";
    let food_treasure_crate = "gaia/treasure/food_crate";
    let food_treasure_jars = "gaia/treasure/food_jars";
    let wood_treasure = "gaia/treasure/wood";
    let stone_treasure = "gaia/treasure/stone";
    let metal_treasure = "gaia/treasure/metal";
    let treasures_hill = [wood_treasure, stone_treasure, metal_treasure];
    let treasures_city = [
        food_treasure_bin, food_treasure_crate, food_treasure_jars, wood_treasure, stone_treasure, metal_treasure,
    ];
    let giraffe = "gaia/fauna_giraffe";
    let giraffe_infant = "gaia/fauna_giraffe_infant";
    let gazelle = "gaia/fauna_gazelle";
    let rhino = "gaia/fauna_rhinoceros_white";
    let warthog = "gaia/fauna_boar";
    let elephant = "gaia/fauna_elephant_african_bush";
    let elephant_infant = "gaia/fauna_elephant_african_infant";
    let lion = "gaia/fauna_lion";
    let lioness = "gaia/fauna_lioness";
    let crocodile = "gaia/fauna_crocodile_nile";
    let fish = "gaia/fish/tilapia";
    let hawk = "birds/buzzard";
    let temple_apedemak = "structures/kush/temple";
    let temple_amun = "structures/kush/temple_amun";
    let pyramid_large = "structures/kush/pyramid_large";
    let pyramid_small = "structures/kush/pyramid_small";
    let wonder_ptol = "structures/ptol/wonder";
    let tower = if map.size() >= 256.0 && map.settings.trigger_difficulty >= 3 {
        "structures/kush/defense_tower"
    } else {
        "structures/kush/sentry_tower"
    };
    let kush_citizen_archer = "units/kush/infantry_archer_b";
    let kush_healer = "units/kush/support_healer_b";
    let kush_champion_archer = "units/kush/champion_infantry_archer";
    let kush_champions = [
        kush_champion_archer,
        "units/kush/champion_infantry_amun",
        "units/kush/champion_infantry_apedemak",
    ];
    let ptol_siege = ["units/ptol/siege_lithobolos_unpacked", "units/ptol/siege_polybolos_unpacked"];
    let trigger_point_city_path = "trigger/trigger_point_A";
    let trigger_point_attacker_patrol = "trigger/trigger_point_B";
    let palm_path_actor = "actor|flora/trees/palm_cretan_date_tall.xml";
    let rock = "actor|geology/stone_savanna_med.xml";
    let handcart = "actor|props/special/eyecandy/handcart_1.xml";
    let plot_fence = "actor|props/special/common/plot_fence.xml";
    let statue_kush = "actor|props/special/eyecandy/statues_kush.xml";
    let statues = [
        "actor|props/structures/kushites/statue_pedestal_rectangular.xml",
        "actor|props/structures/kushites/statue_pedestal_rectangular_lion.xml",
    ];
    let bushes_fertile_land = [
        "actor|props/flora/shrub_spikes.xml",
        "actor|props/flora/shrub_spikes.xml",
        "actor|props/flora/shrub_spikes.xml",
        "actor|props/flora/ferns.xml",
        "actor|props/flora/ferns.xml",
        "actor|props/flora/ferns.xml",
        "actor|props/flora/shrub_tropic_plant_a.xml",
        "actor|props/flora/shrub_tropic_plant_b.xml",
        "actor|props/flora/shrub_tropic_plant_flower.xml",
        "actor|props/flora/foliagebush.xml",
        "actor|props/flora/bush.xml",
        "actor|props/flora/bush_medit_la.xml",
        "actor|props/flora/bush_medit_la_lush.xml",
        "actor|props/flora/bush_medit_me_lush.xml",
        "actor|props/flora/bush_medit_sm.xml",
        "actor|props/flora/bush_medit_sm_lush.xml",
        "actor|props/flora/bush_tempe_la_lush.xml",
    ];
    let bushes_city = [
        "actor|props/flora/bush_dry_a.xml",
        "actor|props/flora/bush_medit_la_dry.xml",
        "actor|props/flora/bush_medit_me_dry.xml",
        "actor|props/flora/bush_medit_sm.xml",
        "actor|props/flora/bush_medit_sm_dry.xml",
    ];
    let bushes_desert = [
        "actor|props/flora/bush_tempe_me_dry.xml",
        "actor|props/flora/grass_soft_dry_large_tall.xml",
        "actor|props/flora/grass_soft_dry_small_tall.xml",
        "actor|props/flora/bush_dry_a.xml",
        "actor|props/flora/bush_medit_la_dry.xml",
        "actor|props/flora/bush_medit_me_dry.xml",
        "actor|props/flora/bush_medit_sm.xml",
        "actor|props/flora/bush_medit_sm_dry.xml",
    ];
    let water_decoratives = ["actor|props/flora/reeds_pond_lush_a.xml"];

    let palm_ground = palms.map(|palm| grown(forest_floor_fertile, palm));
    let forest_palms = Terrain::mixed([&[forest_floor_fertile.into()], &palm_ground[..], &[forest_floor_fertile.into()]].concat());

    let height_scale = |num: f64| num * map.size() / 320.0;
    let min_height_source = 3.0;
    let max_height_source = 800.0;
    map.start_tile_centered(0, sand);
    let center = map.center();
    let player_count = map.player_count();
    let hill = map.new_class();
    let cliff = map.new_class();
    let desert = map.new_class();
    let fertile_land = map.new_class();
    let water_class = map.new_class();
    let irrigation_canal = map.new_class();
    let passage = map.new_class();
    let player = map.new_class();
    let base_resource = map.new_class();
    let food = map.new_class();
    let forest = map.new_class();
    let rock_class = map.new_class();
    let metal = map.new_class();
    let treasure = map.new_class();
    let city = map.new_class();
    let path_class = map.new_class();
    let path_statues = map.new_class();
    let path_crossing = map.new_class();
    let statue = map.new_class();
    let wall = map.new_class();
    let gate = map.new_class();
    let road = map.new_class();
    let trigger_point_city_path_class = map.new_class();
    let trigger_point_map = map.new_class();
    let soldier = map.new_class();
    let tower_class = map.new_class();
    let fortress_class = map.new_class();
    let temple = map.new_class();
    let ritual_place = map.new_class();
    let pyramid = map.new_class();
    let house_class = map.new_class();
    let forge_class = map.new_class();
    let stable_class = map.new_class();
    let elephant_stable_class = map.new_class();
    let civic_center_class = map.new_class();
    let barracks_class = map.new_class();
    let blemmye_camp_class = map.new_class();
    let noba_camp_class = map.new_class();
    let market_class = map.new_class();
    let decorative = map.new_class();
    let river_angle = 0.05 * PI;
    let hill_radius = map.scale(40, 120);
    let position_pyramids = vec2(map.tiles(0.15), map.tiles(0.75));
    let path_width = 4.0;
    let path_width_center = 10.0;
    let path_width_secondary = 6.0;

    // The easier, the weaker is the wall around the city
    let difficulty = map.settings.trigger_difficulty;
    let wall_style = (map.size() >= 192.0 && difficulty >= 2).then(|| {
        let (medium, tower, gate) = if difficulty >= 3 {
            (
                "uncapturable|structures/kush/wall_medium",
                "uncapturable|structures/kush/wall_tower",
                "uncapturable|structures/kush/wall_gate",
            )
        } else {
            (
                "uncapturable|structures/palisades_medium",
                "uncapturable|structures/palisades_tower",
                "uncapturable|structures/palisades_gate",
            )
        };
        let medium = map.wall_piece(medium);
        WallStyle::new(
            0.05,
            [
                ("short", medium),
                ("medium", medium),
                ("tower", map.wall_piece(tower)),
                ("gate", map.wall_piece(gate)),
            ],
        )
    });

    let layout_fertile_land_textures = [
        (map.tiles(0), map.tiles(0.04), grass_transition1.into(), fertile_land),
        (map.tiles(0.04), map.tiles(0.08), grass_transition2.into(), desert),
    ];

    // Template, distance from the path and size of the smallest map that has it
    let temples = [
        (temple_apedemak, 9.0, 320.0),
        (temple_apedemak, 9.0, 0.0),
        (temple_amun, 12.0, 256.0),
        (wonder_ptol, map.scale(9, 14), 0.0),
        (temple_amun, 12.0, 256.0),
        (temple_apedemak, 9.0, 320.0),
        (temple_apedemak, 9.0, 0.0),
    ];
    let temples: Vec<_> = temples.into_iter().filter(|(_, _, size)| map.size() >= *size).collect();

    // Houses, markets and forges cannot be captured, or else players would gain them with the territory of the other buildings
    let near_path = near(path_class, 8);
    let buildings = [
        (1, "uncapturable|structures/kush/house", house_class, ANYWHERE),
        (
            3,
            "structures/kush/fortress",
            fortress_class,
            avoid![fortress_class, 25] & &near_path,
        ),
        (
            2,
            "structures/kush/civil_centre",
            civic_center_class,
            avoid![civic_center_class, 60] & &near_path,
        ),
        (
            2,
            "structures/kush/elephant_stable",
            elephant_stable_class,
            avoid![elephant_stable_class, 10],
        ),
        (2, "structures/kush/stable", stable_class, avoid![stable_class, 20]),
        (2, "structures/kush/barracks", barracks_class, avoid![barracks_class, 12]),
        (2, tower, tower_class, avoid![tower_class, 17]),
        (1, "uncapturable|structures/kush/market", market_class, avoid![market_class, 15]),
        (1, "uncapturable|structures/kush/forge", forge_class, avoid![forge_class, 30]),
        (2, "structures/kush/camp_noba", noba_camp_class, avoid![noba_camp_class, 30]),
        (
            2,
            "structures/kush/camp_blemmye",
            blemmye_camp_class,
            avoid![blemmye_camp_class, 30],
        ),
    ];
    let buildings: Vec<Building> = buildings
        .into_iter()
        .filter(|(least_difficulty, ..)| difficulty >= *least_difficulty)
        .map(|(_, template, class, constraint)| Building {
            template,
            class,
            constraint,
        })
        .collect();

    map.progress(10);
    map.log("Loading hill heightmap");
    map.create_area(
        Everywhere,
        FromHeights::new(&map.load_heights("jebel_barkal").shifted(vec2(-12, map.scale(-12, -25))))
            .between(min_height_source, max_height_source),
        ANYWHERE,
    );

    let height_desert = map.height(center);
    let height_fertile_land = height_desert - height_scale(2.0);
    let height_shoreline = height_fertile_land - height_scale(0.5);
    let height_water_level = height_fertile_land - height_scale(3.0);
    let height_passage = height_water_level - height_scale(1.5);
    let height_irrigation_canal = height_water_level - height_scale(4.0);
    let height_sea_ground = height_water_level - height_scale(8.0);
    let height_hill = height_desert + height_scale(4.0);
    let height_hilltop = height_hill + height_scale(90.0);
    let height_hill_archers = (height_hilltop + height_hill) / 2.0;
    let height_offset_path = height_scale(-2.5);
    let height_offset_road = height_scale(-1.5);
    let height_offset_walls = height_scale(2.5);
    let height_offset_statue = height_scale(2.5);
    map.log("Flattening land");
    map.create_area(Everywhere, flat(height_desert), height(f64::NEG_INFINITY, height_desert));

    // Fertile land
    let width_fertile_land = map.tiles(0.33);
    map.create_river(&River {
        parallel: true,
        start: vec2(0, 0).rotate_around(-river_angle, center),
        end: vec2(map.size(), 0).rotate_around(-river_angle, center),
        width: 2.0 * width_fertile_land,
        fade: 8.0,
        land: height_desert,
        bed: height_fertile_land,
        meander_short: 40.0,
        in_water: Some(&|position, _, _| {
            map.cover(position, grass);
            map.mark(fertile_land, position);
        }),
        on_land: Some(&|position, shore_dist1, shore_dist2| {
            for (left, right, terrain, tile_class) in layout_fertile_land_textures {
                if left < shore_dist1 && shore_dist1 < right || left < -shore_dist2 && -shore_dist2 < right {
                    map.mark(tile_class, position);
                    map.cover(position, terrain);
                }
            }
        }),
        ..River::default()
    });

    // Nile
    map.create_river(&River {
        parallel: true,
        start: vec2(0, 0).rotate_around(-river_angle, center),
        end: vec2(map.size(), 0).rotate_around(-river_angle, center),
        width: map.tiles(0.2),
        fade: 4.0,
        land: height_fertile_land,
        bed: height_sea_ground,
        meander_short: 40.0,
        ..River::default()
    });
    map.progress(30);
    map.log("Computing player locations");
    let player_ids = map.players_by_team();
    let player_position = map.places_on_arcs(&player_ids, center, map.tiles(0.38), river_angle - 0.5 * PI, 0.05 * PI, 0.55 * PI);

    if !map.settings.nomad {
        map.log("Marking player positions");
        for &position in &player_position {
            map.mark_civic_centre(position, player);
        }
    }

    map.log("Marking water");
    map.create_area(
        Everywhere,
        (mark(water_class), unmark(fertile_land)),
        height(f64::NEG_INFINITY, height_water_level),
    );

    map.log("Marking desert");
    let avoid_water = avoid![water_class, 0].remembered(map);
    map.create_area(
        Everywhere,
        mark(desert),
        height(f64::NEG_INFINITY, height_hill) & &avoid_water & avoid![fertile_land, 0],
    );

    let stay_desert = stay![desert, 0].remembered(map);
    let stay_fertile_land = stay![fertile_land, 0].remembered(map);
    map.log("Finding possible irrigation canal locations");
    let mut irrigation_canal_areas = Vec::new();
    for _ in 0..30 {
        let x = map.tiles(map.random.float(0, 1));
        irrigation_canal_areas.push(map.create_area(
            path(
                vec2(x, 0).rotate_around(-river_angle, center),
                vec2(x, map.size()).rotate_around(-river_angle, center),
                3,
                0,
                10,
                0.1,
                0.01,
                f64::INFINITY,
            ),
            (),
            avoid![desert, 2],
        ));
    }

    map.log("Creating irrigation canals");
    let mut irrigation_canal_locations = Vec::new();
    for canal in &irrigation_canal_areas {
        let keep_off = avoid![player, map.scale(8, 13), irrigation_canal, map.scale(15, 25)];
        if canal.is_empty() || canal.points().iter().any(|point| !keep_off.allows(map, *point)) {
            continue;
        }

        irrigation_canal_locations.push(map.random.pick(canal.points()).rotate_around(river_angle, center).x);
        map.create_area(
            Everywhere,
            (level(height_irrigation_canal, 1), mark(irrigation_canal)),
            in_areas(std::slice::from_ref(canal)) & height(height_irrigation_canal, height_desert),
        );
    }

    map.log("Creating passages");
    let mut previous_passage_y = map.random.whole(0, width_fertile_land);
    let mut areas_passages = Vec::new();
    irrigation_canal_locations.sort_by(f64::total_cmp);
    for i in 0..irrigation_canal_locations.len() {
        let previous = if i == 0 { 0.0 } else { irrigation_canal_locations[i - 1] };
        let next = irrigation_canal_locations.get(i + 1).copied().unwrap_or(map.size());

        let x1 = (irrigation_canal_locations[i] + previous) / 2.0;
        let x2 = (irrigation_canal_locations[i] + next) / 2.0;
        let mut y = 0.0;

        // The passages should be at different locations, so that enemies
        // can't attack each other easily
        for _ in 0..100 {
            y = (previous_passage_y + map.random.whole(0.2 * width_fertile_land, 0.8 * width_fertile_land)) % width_fertile_land;

            let pos = vec2((x1 + x2) / 2.0, y).rotate_around(-river_angle, center).round();

            if map.is_passable(pos)
                && avoid![desert, 12].allows(map, pos)
                && height(height_irrigation_canal, height_fertile_land).allows(map, pos)
            {
                break;
            }
        }

        let passage_area = map.create_area(
            path(
                vec2(x1, y).rotate_around(-river_angle, center),
                vec2(x2, y).rotate_around(-river_angle, center),
                10,
                0,
                1,
                0,
                0,
                f64::INFINITY,
            ),
            (flat(height_passage), mark(passage)),
            height(f64::NEG_INFINITY, height_passage) & stay![fertile_land, 2],
        );

        if passage_area.is_empty() {
            continue;
        }

        previous_passage_y = y;
        areas_passages.push(passage_area);
    }
    map.progress(40);
    map.log("Marking hill");
    map.create_area(Everywhere, mark(hill), height(height_hill, f64::INFINITY));
    map.log("Marking water");
    let area_water = map.create_area(Everywhere, mark(water_class), height(f64::NEG_INFINITY, height_water_level));

    map.log("Painting water and shoreline");
    map.create_area(Everywhere, cover(water), height(f64::NEG_INFINITY, height_shoreline));
    map.log("Painting hill");
    let area_hill = map.create_area(Everywhere, cover(hill_ground), height(height_hill, f64::INFINITY));
    map.log("Painting hilltop");
    let area_hilltop = map.create_area(
        Everywhere,
        cover(hilltop),
        height(height_hilltop, f64::INFINITY) & slope(f64::NEG_INFINITY, 2),
    );

    map.progress(50);

    for i in 0..player_count {
        let is_desert = map.is_marked(desert, player_position[i]);
        map.place_base(
            player_ids[i],
            player_position[i],
            &Base {
                constraint: avoid![player, 4, water_class, 4],
                defence: if map.size() <= 256.0 || map.settings.trigger_difficulty >= 3 {
                    Defence::Towers
                } else {
                    Defence::Walls
                },
                city: Some(City::new(
                    if is_desert { road_desert } else { road_fertile_land },
                    if is_desert { road_desert } else { road_fertile_land },
                )),
                animals: Some(Animals {
                    count: Some((2.0, 3.0)),
                    distance: 15.0,
                    spread: (2.0, 4.0),
                    ..Animals::new(gazelle)
                }),
                berries: Some(Berries::new(if is_desert { berry_bush_desert } else { berry_bush_grapes })),
                mines: Some(Mines::new([
                    if is_desert { metal_large_desert } else { metal_large_fertile_land },
                    if is_desert { stone_large_desert } else { stone_large_fertile_land },
                ])),
                trees: Some(Trees::new(
                    if is_desert { acacia } else { map.random.pick(&palms) },
                    if is_desert { map.scale(5, 10) } else { map.scale(15, 30) },
                )),
                treasures: vec![
                    (wood_treasure, if is_desert { 4.0 } else { 0.0 }),
                    (stone_treasure, if is_desert { 1.0 } else { 0.0 }),
                    (metal_treasure, if is_desert { 1.0 } else { 0.0 }),
                ],
                decoration: Some(Decoration::new(if is_desert {
                    rock
                } else {
                    map.random.pick(&bushes_fertile_land)
                })),
                ..Base::new(player, base_resource)
            },
        );
    }

    map.log("Placing pyramids");
    let area_pyramids = &[map.create_area(disk(map.scale(5, 14)).at(position_pyramids), (), ANYWHERE)];
    // Retry loops are needed due to the self-avoidance
    map.place_groups_in(
        area_pyramids,
        &group([any_item(
            &[pyramid_large, pyramid_small],
            map.scale(1, 6),
            map.scale(2, 8),
            map.scale(6, 8),
            map.scale(6, 14),
        )
        .turned(PI * 1.35, PI * 1.5)
        .apart(map.scale(6, 8))])
        .marking(pyramid),
        ANYWHERE,
        (1, 50),
    );

    map.progress(60);

    // The city is a circle segment of this maximum size
    map.log("Computing city grid");
    let grid_center = (vec2(0, map.tiles(0.3)).rotate(-river_angle) + center).round();
    let grid_max_angle = map.scale(1.0 / 3.0, 1).min(2.0 / 3.0) * PI;
    let grid_start_angle = -PI / 2.0 - grid_max_angle / 2.0 + river_angle;
    let grid_radius = |y: f64| hill_radius + 18.0 * y;
    let grid_points_x = temples.len();
    let grid_points_y = map.scale(2, 5) as usize;
    let grid_point_x_center = grid_points_x / 2;
    let grid_point_y_center = grid_points_y / 2;

    // Maps from grid position to map position
    let (city_grid_position, city_grid_angle): (Vec<Vec<Vec2>>, Vec<Vec<f64>>) = (0..grid_points_y)
        .map(|y| {
            let (places, angles) = points_on_arc(grid_points_x, grid_max_angle, grid_start_angle, grid_radius(y as f64), grid_center);
            (places.into_iter().map(Vec2::round).collect::<Vec<_>>(), angles)
        })
        .unzip();

    map.log("Marking city path crossings");
    for &place in city_grid_position.iter().flatten() {
        map.create_area(disk(path_width).at(place), (mark(path_class), mark(path_crossing)), ANYWHERE);
    }

    map.log("Marking horizontal city paths");
    let mut areas_city_paths = Vec::new();
    for (y, row) in city_grid_position.iter().enumerate() {
        for x in 1..grid_points_x {
            let width = if y == grid_point_y_center {
                path_width_secondary
            } else {
                path_width
            };
            areas_city_paths.push(map.create_area(
                path(row[x - 1], row[x], width, 0, 8, 0, 0, f64::INFINITY),
                mark(path_class),
                ANYWHERE,
            ));
        }
    }

    map.log("Marking vertical city paths");
    for y in 1..grid_points_y {
        for x in 0..grid_points_x {
            let width = match x.abs_diff(grid_point_x_center) {
                0 => path_width_center,
                1 => path_width_secondary,
                _ => path_width,
            };

            areas_city_paths.push(map.create_area(
                path(
                    city_grid_position[y - 1][x],
                    city_grid_position[y][x],
                    width,
                    0,
                    8,
                    0,
                    0,
                    f64::INFINITY,
                ),
                mark(path_class),
                ANYWHERE,
            ));
        }
    }
    map.progress(70);
    map.log("Placing kushite temples");
    let mut entities_temples = Vec::new();
    let mut temple_position = Vec::new();
    for (i, (template, offset, _)) in temples.iter().enumerate() {
        let angle = city_grid_angle[0][i];
        let position = city_grid_position[0][i] + vec2(0, *offset).rotate(-PI / 2.0 - angle);
        temple_position.push(position);
        entities_temples.extend(map.place(template, 0, position, angle));
    }

    map.log("Marking temple area");
    map.create_area(GroundOf(&entities_temples), mark(temple), ANYWHERE);

    map.log("Smoothing temple ground");
    map.create_area(
        Everywhere,
        Blend {
            height: height_desert,
            share: 0.8,
        },
        near(temple, 0),
    );
    map.log("Painting cliffs");
    map.create_area(
        Everywhere,
        (cover(hill_cliff), mark(cliff)),
        stay![hill, 0] & slope(2, f64::INFINITY),
    );
    map.log("Painting temple ground");
    map.create_area(Everywhere, cover(path_wild), near(temple, 1) & avoid![path_class, 0, cliff, 1]);
    map.log("Placing lion statues in the central path");
    let statue_count = map.scale(10, 40);
    let central_path_start = city_grid_position[0][grid_point_x_center];
    let central_path_length = central_path_start.distance_to(city_grid_position[grid_points_y - 1][grid_point_x_center]);
    let central_path_angle = city_grid_angle[0][grid_point_x_center];
    for i in 0..2 {
        for stat in times(statue_count) {
            let start = vec2(0, path_width_center * 3.0 / 4.0 * (i as f64 - 0.5)).rotate(central_path_angle) + central_path_start;
            let position =
                (vec2(central_path_length, 0) * (stat as f64 / statue_count)).rotate(-central_path_angle) + start + vec2(0.5, 0.5);

            if !avoid![path_crossing, 2].allows(map, position) {
                continue;
            }

            map.place(map.random.pick(&statues), 0, position, central_path_angle - PI * (i as f64 + 0.5));
            map.mark(path_statues, position.round());
        }
    }

    map.log("Placing guardian infantry in the central path");
    let central_champions_count = map.scale(2, 40);
    for i in 0..2 {
        for champ in times(central_champions_count) {
            let start = vec2(0, path_width_center / 2.0 * (i as f64 - 0.5)).rotate(-central_path_angle) + central_path_start;
            let position = (vec2(central_path_length, 0) * (champ as f64 / central_champions_count)).rotate(-central_path_angle)
                + start
                + vec2(0.5, 0.5);

            if !avoid![path_crossing, 2].allows(map, position) {
                continue;
            }

            map.place(
                map.random.pick(&kush_champions),
                0,
                position,
                central_path_angle - PI * (i as f64 - 0.5),
            );
            map.mark(path_statues, position.round());
        }
    }

    map.log("Placing kushite statues in the secondary paths");
    for x in [grid_point_x_center - 1, grid_point_x_center + 1] {
        map.place_anywhere(
            statue_kush,
            0,
            city_grid_position[grid_point_y_center][x],
            city_grid_angle[grid_point_y_center][x],
        );
        map.mark(path_statues, city_grid_position[grid_point_y_center][x]);
    }

    map.log("Creating ritual place near the wonder");
    let ritual_position = Vec2::average(&[
        temple_position[temples.len() / 2 - 1],
        temple_position[temples.len().div_ceil(2) - 1],
        city_grid_position[0][grid_point_x_center],
        city_grid_position[0][grid_point_x_center - 1],
    ])
    .round();

    let ritual_angle = (city_grid_angle[0][grid_point_x_center] + city_grid_angle[0][grid_point_x_center - 1]) / 2.0 + PI / 2.0;

    map.place(statue_kush, 0, ritual_position, ritual_angle - PI / 2.0);

    map.create_area(
        disk(map.scale(4, 6)).at(ritual_position),
        (
            layered(terrains![path_wild, path_terrain], &[1.0]),
            raise(height_offset_path, 2),
            mark(ritual_place),
        ),
        avoid![cliff, 1],
    );

    map.create_area(
        disk(0).at(vec2(-1, -1) + ritual_position),
        flat(height_desert + height_offset_statue),
        ANYWHERE,
    );

    map.log("Placing healers at the ritual place");
    let (healer_position, healer_angle) = points_on_arc(map.scale(2, 10), PI, ritual_angle, map.scale(2, 3), ritual_position);
    for i in 0..healer_position.len() {
        map.place(kush_healer, 0, healer_position[i], healer_angle[i] + PI);
    }

    map.log("Placing statues at the ritual place");
    let (statue_position, statue_angle) = points_on_arc(map.scale(4, 8), PI, ritual_angle, map.scale(3, 4), ritual_position);
    for i in 0..statue_position.len() {
        map.place(map.random.pick(&statues), 0, statue_position[i], statue_angle[i] + PI);
    }

    map.log("Placing palms at the ritual place");
    let palm_position = points_on_arc(map.scale(6, 16), PI, ritual_angle, map.scale(4, 5), ritual_position).0;
    for &position in &palm_position {
        if avoid![temple, 1].allows(map, position) {
            map.place(palm_path, 0, position, map.random.angle());
        }
    }

    map.log("Painting city paths");
    let area_paths = &[map.create_area(
        Everywhere,
        (layered(terrains![path_wild, path_terrain], &[1.0]), raise(height_offset_path, 1)),
        stay![path_class, 0],
    )];

    map.log("Placing triggerpoints on city paths");
    map.place_groups_in(
        area_paths,
        &group([item(trigger_point_city_path, 1, 1, 0, 0)]).marking(trigger_point_city_path_class),
        avoid![trigger_point_city_path_class, 8] & stay![path_crossing, 2],
        (map.scale(20, 100), 30),
    );

    map.log("Placing city districts");
    for y in 1..grid_points_y {
        for x in 1..grid_points_x {
            map.create_area(
                polygon(
                    &[
                        city_grid_position[y - 1][x - 1],
                        city_grid_position[y - 1][x],
                        city_grid_position[y][x - 1],
                        city_grid_position[y][x],
                    ],
                    f64::INFINITY,
                ),
                (
                    cover(road_desert),
                    District {
                        buildings: &buildings,
                        angle: (-city_grid_angle[y][x - 1] - city_grid_angle[y][x]) / 2.0,
                    },
                    mark(city),
                ),
                avoid![path_class, 0].remembered(map),
            );
        }
    }

    let mut gates = None;
    if let Some(style) = &wall_style {
        map.log("Placing front walls");
        let wall_grid_max_angle_summand = map.scale(0.04, 0.03) * PI;
        let wall_grid_start_angle = grid_start_angle - wall_grid_max_angle_summand / 2.0;
        let wall_grid_radius_front = grid_radius(grid_points_y as f64 - 1.0) + path_width - 1.0;
        let wall_grid_max_angle_front = grid_max_angle + wall_grid_max_angle_summand;
        let mut entities_walls = map.walls(style).circle(
            grid_center,
            wall_grid_radius_front,
            &["tower", "short", "tower", "gate", "tower", "medium", "tower", "short"],
            wall_grid_start_angle,
            wall_grid_max_angle_front,
        );

        map.log("Placing side and back walls");
        let wall_grid_radius_back = hill_radius - map.scale(15, 25);
        let grid_on = |radius: f64| points_on_arc(grid_points_x, wall_grid_max_angle_front, wall_grid_start_angle, radius, grid_center).0;
        let front = grid_on(wall_grid_radius_front);
        let wall_grid_position = [&front[..1], &grid_on(wall_grid_radius_back), &front[front.len() - 1..]].concat();
        for ends in wall_grid_position.windows(2) {
            let walls = map.walls(style).only_on(avoid![hill, 0, temple, 0]);
            entities_walls.extend(walls.line(
                ends[0],
                ends[1],
                &["tower", "gate", "tower", "short", "tower", "short", "tower"],
                false,
            ));
        }

        map.log("Marking walls");
        map.create_area(GroundOf(&entities_walls), mark(wall), ANYWHERE);
        map.log("Marking gates");
        let entities_gates: Vec<Object> = entities_walls
            .into_iter()
            .filter(|wall| wall.template.ends_with("structures/kush/wall_gate"))
            .collect();
        map.create_area(GroundOf(&entities_gates), mark(gate), ANYWHERE);
        map.log("Painting wall terrain");
        map.create_area(
            Everywhere,
            (raise(height_offset_walls, 2), cover(path_wild)),
            near(wall, 1) & avoid![cliff, 0],
        );

        map.log("Painting gate terrain");
        let entities_gates: Vec<Vec2> = entities_gates.iter().map(|gate| gate.position).collect();
        for &gate in &entities_gates {
            map.create_area(
                disk(path_width).at(gate),
                (layered(terrains![path_wild, path_terrain], &[1.0]), raise(height_offset_path, 2)),
                avoid![cliff, 0, path_class, 0, city, 0] & near(path_class, path_width + 1.0),
            );
        }
        gates = Some(entities_gates);
    }
    map.progress(70);
    map.log("Finding road starting points");
    let road_start_locations = gates.unwrap_or_else(|| {
        let first = city_grid_position.iter().map(|row| row[0]);
        let last = city_grid_position.iter().map(|row| row[grid_points_x - 1]);
        first
            .chain(last)
            .chain(city_grid_position[grid_points_y - 1].iter().copied())
            .collect()
    });
    let road_start_locations = map.random.shuffled(&road_start_locations);

    map.log("Finding possible roads");
    let mut road_constraint = (&stay_desert & avoid![hill, 0, city, 0, pyramid, 6, player, 16]).remembered(map);
    let area_city_paths = Area::new(areas_city_paths.iter().flat_map(Area::points).copied().collect());
    let mut roads = 0;
    for road_start in road_start_locations {
        if f64::from(roads) >= map.scale(2, 5) {
            break;
        }

        let closest_point = area_city_paths.closest_point_to(road_start).unwrap_or(road_start);
        road_constraint = (road_constraint & avoid![road, 20]).remembered(map);
        for _ in 0..30 {
            let passage_area = map.create_area(
                path(
                    closest_point + vec2(0, 3.0 / 4.0 * map.size()).rotate(closest_point.angle_to(road_start)),
                    road_start,
                    map.scale(5, 3),
                    0.1,
                    5,
                    0.5,
                    0,
                    0,
                ),
                mark(road),
                &road_constraint,
            );

            if !passage_area.is_empty() {
                roads += 1;
                break;
            }
        }
    }

    map.log("Painting roads");
    map.create_area(
        Everywhere,
        (raise(height_offset_road, 1), layered(terrains![path_wild, path_terrain], &[1.0])),
        stay![road, 0] & avoid![path_class, 0],
    );

    map.log("Marking road palm area");
    let area_road_palms = &[map.create_area(Everywhere, (), near(road, 1) & avoid![road, 0, path_class, 1, wall, 4, gate, 4])];

    if !area_road_palms[0].is_empty() {
        map.log("Placing road palms");
        map.place_groups_in(
            area_road_palms,
            &group([item(palm_path, 1, 1, 0, 0)]).marking(forest),
            avoid![forest, 2, gate, 7],
            (map.scale(40, 250), 20),
        );

        map.log("Placing road bushes");
        map.place_groups_in(
            area_road_palms,
            &group([any_item(&bushes_city, 1, 1, 0, 0)]).marking(forest),
            avoid![forest, 1],
            (map.scale(40, 200), 20),
        );
    }
    map.progress(75);
    map.log("Marking city bush area");
    let area_city_bushes = &[map.create_area(
        Everywhere,
        (),
        near(path_class, 1)
            & avoid![
                path_class, 0, road, 0, pyramid, 20, ritual_place, 8, temple, 3, wall, 3, tower_class, 1, fortress_class, 1, house_class,
                1, forge_class, 1, elephant_stable_class, 1, stable_class, 1, civic_center_class, 1, barracks_class, 1, blemmye_camp_class,
                1, noba_camp_class, 1, market_class, 1
            ],
    )];

    map.log("Marking city palm area");
    let area_city_palms = &[map.create_area(Everywhere, (), in_areas(area_city_bushes) & avoid![elephant_stable_class, 3])];

    map.log("Placing city palms");
    map.place_groups_in(
        area_city_palms,
        &group([item(palm_path_actor, 1, 1, 0, 0)]).marking(forest),
        avoid![forest, 3],
        (map.scale(40, 400), 15),
    );

    map.log("Placing city bushes");
    map.place_groups_in(
        area_city_bushes,
        &group([any_item(&bushes_city, 1, 1, 0, 0)]).marking(forest),
        avoid![forest, 1],
        (map.scale(20, 200), 15),
    );

    if wall_style.is_some() {
        map.log("Marking wall palm area");
        let area_wall_palms = map.create_area(
            Everywhere,
            (),
            (near(wall, 2) & avoid![path_class, 1, road, 1, wall, 1, gate, 3, temple, 2, hill, 6]).remembered(map),
        );

        map.log("Placing wall palms");
        map.place_groups_in(
            &[area_wall_palms],
            &group([item(palm_path, 1, 1, 0, 0)]).marking(forest),
            avoid![forest, 2],
            (map.scale(40, 250), 50),
        );
    }

    map.create_shaped_bumps(
        avoid![
            player, 6, city, 0, water_class, 2, hill, 0, path_class, 0, road, 0, temple, 4, pyramid, 8, wall, 0, gate, 4
        ]
        .remembered(map),
        map.scale(30, 300),
        Shape {
            min_radius: Some(1.0),
            max_radius: Some(8.0),
            circles: Some(4.0),
        },
        0.0,
        3,
    );
    map.progress(80);
    map.log("Setting up common constraints and areas");
    let near_water = near(water_class, 3);
    let avoid_collisions_nomad = avoid![
        cliff, 0, hill, 0, player, 15, water_class, 1, path_class, 2, ritual_place, 10, temple, 4, pyramid, 7, city, 4, wall, 4, gate, 8
    ]
    .remembered(map)
        & avoid![forest, 1, rock_class, 4, metal, 4, food, 2, soldier, 1, treasure, 1];

    let avoid_collisions = &avoid_collisions_nomad & avoid![road, 6, food, 6].remembered(map);
    let area_desert = &[map.create_area(Everywhere, (), &stay_desert)];
    let area_fertile_land = &[map.create_area(Everywhere, (), &stay_fertile_land)];

    map.create_forests(
        Forest::new(
            forest_floor_fertile, forest_floor_fertile, forest_floor_fertile, forest_palms, forest_palms,
        ),
        &stay_fertile_land & avoid![forest, 15] & (avoid![water_class, 2] & &avoid_collisions).remembered(map),
        forest,
        map.scale(250, 2000),
    );

    map.log("Creating mines");
    let avoid_collisions_mines = avoid![rock_class, 10, metal, 10]
        & avoid![
            water_class, 4, cliff, 4, city, 4, ritual_place, 10, player, 20, forest, 4, pyramid, 6, temple, 4, path_class, 4, road, 4,
            gate, 8
        ]
        .remembered(map);
    let few = |small: Name, large: Name| vec![item(small, 0, 2, 0, 4).apart(1), item(large, 1, 1, 0, 4).apart(4)];
    let many = |small: Name| vec![item(small, 3, 4, 1, 3).apart(1)];
    let desert_mines = [
        (few(metal_small_desert, metal_large_desert), many(metal_small_desert), metal),
        (few(stone_small_desert, stone_large_desert), many(stone_small_desert), rock_class),
    ];
    for _ in times(map.scale(6, 22)) {
        let (large, small, class) = map.random.pick(&desert_mines);
        for mine in [large, small] {
            let mine = group(mine.clone()).marking(*class);
            map.place_groups_in(
                area_desert,
                &mine,
                &avoid_collisions_mines & avoid![fertile_land, 12, *class, 15],
                (1, 60),
            );
        }
    }
    for _ in times(if map.settings.nomad { map.scale(6, 16) } else { map.scale(0, 8) }) {
        let (template, class) = *map
            .random
            .pick(&[(metal_small_fertile_land, metal), (stone_small_fertile_land, rock_class)]);
        let mine = group(many(template)).marking(class);
        let constraint = &avoid_collisions_mines & avoid![desert, 5, metal, 15, rock_class, 15, class, 20];
        map.place_groups_in(area_fertile_land, &mine, constraint, (1, 80));
    }

    map.log("Placing triggerpoints for attackers");
    map.place_groups(
        &group([item(trigger_point_attacker_patrol, 1, 1, 0, 0)]).marking(trigger_point_map),
        avoid![
            city, 8, cliff, 4, hill, 4, water_class, 0, wall, 2, forest, 1, rock_class, 4, metal, 4, trigger_point_map, 15
        ],
        (map.scale(20, 100), 30),
    );

    map.log("Creating berries");
    map.place_groups_in(
        area_fertile_land,
        &group([item(berry_bush_grapes, 4, 6, 1, 2)]).marking(food),
        &avoid_collisions,
        (map.scale(3, 15), 50),
    );

    map.log("Creating rhinos");
    map.place_groups_in(
        area_desert,
        &group([item(rhino, 1, 1, 0, 1)]).marking(food),
        &avoid_collisions,
        (map.scale(2, 10), 50),
    );

    map.log("Creating warthogs");
    map.place_groups_in(
        area_fertile_land,
        &group([item(warthog, 1, 1, 0, 1)]).marking(food),
        &avoid_collisions,
        (map.scale(2, 10), 50),
    );

    map.log("Creating giraffes");
    map.place_groups(
        &group([item(giraffe, 2, 3, 2, 4), item(giraffe_infant, 2, 3, 2, 4)]).marking(food),
        &avoid_collisions,
        (map.scale(2, 10), 50),
    );

    map.log("Creating gazelles");
    map.scatter(
        &group([item(gazelle, 5, 7, 2, 4)]).marking(food),
        &avoid_collisions,
        map.scale(2, 10),
    );

    if !map.settings.nomad {
        map.log("Creating lions");
        map.place_groups_in(
            area_desert,
            &group([item(lion, 1, 2, 2, 4), item(lioness, 2, 3, 2, 4)]).marking(food),
            &avoid_collisions & avoid![player, 20],
            (map.scale(2, 10), 50),
        );
    }

    map.log("Creating elephants");
    map.place_groups_in(
        area_desert,
        &group([item(elephant, 2, 3, 2, 4), item(elephant_infant, 2, 3, 2, 4)]).marking(food),
        &avoid_collisions,
        (map.scale(2, 10), 50),
    );

    map.log("Creating crocodiles");
    if !map.settings.nomad {
        map.place_groups_in(
            area_fertile_land,
            &group([item(crocodile, 2, 3, 3, 5)]).marking(food),
            &near_water & &avoid_collisions,
            (map.scale(1, 6), 50),
        );
    }

    map.progress(85);
    map.log("Marking irrigation canal tree area");
    let area_irrigation_canal_trees = &[map.create_area(Everywhere, (), &near_water & avoid![passage, 3] & &avoid_collisions)];

    map.log("Creating irrigation canal trees");
    map.place_groups_in(
        area_irrigation_canal_trees,
        &group([any_item(&palms, 1, 1, 1, 1)]).marking(forest),
        avoid![forest, 1],
        (map.scale(100, 600), 50),
    );

    map.create_straggler_trees(&palms, &stay_fertile_land & &avoid_collisions, forest, map.scale(50, 400));
    map.create_straggler_trees(&[acacia], &stay_desert & &avoid_collisions, forest, map.scale(50, 400));
    map.log("Placing archer groups on the hilltop");
    map.place_groups_in(
        std::slice::from_ref(&area_hilltop),
        &group([any_item(
            &[kush_citizen_archer, kush_champion_archer],
            map.scale(4, 10),
            map.scale(6, 20),
            1,
            4,
        )])
        .marking(soldier),
        (avoid![cliff, 1] & near(cliff, 5)).remembered(map),
        (map.scale(1, 5) / 3.0 * f64::from(difficulty), 250),
    );

    map.log("Placing individual archers on the hill");
    map.place_groups_in(
        std::slice::from_ref(&area_hill),
        &group([any_item(&[kush_citizen_archer, kush_champion_archer], 1, 1, 1, 3)]).marking(soldier),
        (height(height_hill_archers, height_hilltop) & avoid![cliff, 1, soldier, 1] & near(cliff, 5)).remembered(map),
        (map.scale(8, 100) / 3.0 * f64::from(difficulty), 250),
    );

    map.log("Placing siege engines on the hilltop");
    map.place_groups_in(
        std::slice::from_ref(&area_hilltop),
        &group([any_item(&ptol_siege, 1, 1, 1, 3)]).marking(soldier),
        (near(cliff, 5) & avoid![cliff, 1, soldier, 1]).remembered(map),
        (map.scale(1, 6) / 3.0 * f64::from(difficulty), 250),
    );

    let avoid_collisions_pyramids = (&avoid_collisions & near(pyramid, 10)).remembered(map);
    if !map.settings.nomad {
        map.log("Placing soldiers near pyramids");
        map.place_groups_in(
            area_pyramids,
            &group([item(kush_citizen_archer, 1, 1, 1, 1)]).marking(soldier),
            &avoid_collisions_pyramids,
            (map.scale(3, 8), 250),
        );

        map.log("Placing treasures at the pyramid");
        map.place_groups_in(
            area_pyramids,
            &group([any_item(&treasures_hill, 1, 1, 2, 2)]).marking(treasure),
            &avoid_collisions_pyramids,
            (map.scale(1, 10), 250),
        );
    }

    map.log("Placing treasures on the hilltop");
    map.place_groups_in(
        std::slice::from_ref(&area_hilltop),
        &group([any_item(&treasures_hill, 1, 1, 2, 2)]).marking(treasure),
        avoid![cliff, 1, treasure, 1],
        (map.scale(8, 35), 250),
    );

    map.log("Placing treasures in the city");
    let path_border_constraint = near(city, 1).remembered(map) & avoid![treasure, 2, statue, 10, path_statues, 4, wall, 2, forest, 1];
    map.place_groups_in(
        area_paths,
        &group([any_item(&treasures_city, 1, 1, 0, 2)]).marking(treasure),
        &path_border_constraint,
        (map.scale(2, 60), 500),
    );

    map.log("Placing handcarts on the paths");
    map.place_groups_in(
        area_paths,
        &group([item(handcart, 1, 1, 1, 1)]).marking(decorative),
        &path_border_constraint & avoid![decorative, 10],
        (map.scale(0, 5), 250),
    );

    map.log("Placing fence in fertile land");
    map.place_groups_in(
        area_fertile_land,
        &group([item(plot_fence, 1, 1, 1, 1)]).marking(decorative),
        (&avoid_collisions & avoid![water_class, 6, decorative, 10]).remembered(map),
        (map.scale(1, 10), 250),
    );

    map.log("Creating fish");
    map.place_groups(
        &group([item(fish, 3, 4, 2, 3)]).marking(food),
        stay![water_class, 6].remembered(map) & avoid![food, 12],
        (map.scale(20, 120), 50),
    );

    map.progress(95);
    let avoid_collisions = avoid_collisions.remembered(map);

    map.create_decoration(
        bushes_desert.map(|bush| (vec![item(bush, 0, 3, 2, 4)], map.scale(20, 120) * map.random.whole(1, 3))),
        &stay_desert & &avoid_collisions,
    );

    map.create_decoration(
        bushes_fertile_land.map(|bush| (vec![item(bush, 0, 4, 2, 4)], map.scale(20, 120) * map.random.whole(1, 3))),
        &stay_fertile_land & &avoid_collisions,
    );

    map.create_decoration(
        [(vec![item(rock, 0, 4, 2, 4)], map.scale(80, 500))],
        &stay_desert & &avoid_collisions,
    );

    map.create_decoration(
        bushes_fertile_land.map(|bush| (vec![item(bush, 0, 3, 2, 4)], map.scale(100, 800))),
        height(height_water_level, height_shoreline) & &avoid_collisions,
    );

    map.log("Creating reeds");
    map.place_groups_in(
        &[area_water],
        &group([any_item(&water_decoratives, 2, 4, 1, 2)]),
        near(fertile_land, 4).remembered(map),
        (map.scale(50, 400), 20),
    );

    map.log("Creating reeds at the irrigation canals");
    for passage_area in &areas_passages {
        map.place_groups_in(
            std::slice::from_ref(passage_area),
            &group([any_item(&water_decoratives, 2, 4, 1, 2)]),
            ANYWHERE,
            (15, 20),
        );
    }

    map.log("Creating hawk");
    for _ in times(map.scale(0, 2)) {
        map.place_anywhere(hawk, 0, center, map.random.angle());
    }

    map.place_nomads(player, avoid![hill, 15, soldier, 20, city, 15, wall, 20] & &avoid_collisions_nomad);
    map.set_wind_angle(-0.43);
    map.set_water_height(height_water_level + SEA_LEVEL);
    map.set_water_tint(0.161, 0.286, 0.353);
    map.set_water_color(0.129, 0.176, 0.259);
    map.set_water_waviness(8);
    map.set_water_murkiness(0.87);
    map.set_water_type("lake");
    map.set_ambient_color(0.58, 0.443, 0.353);
    map.set_sun_color(0.733, 0.746, 0.574);
    map.set_sun_rotation(PI / 2.0 * map.random.float(-1, 1));
    map.set_sun_elevation(PI / 7.0);
    map.set_fog_factor(0);
    map.set_fog_thickness(0);
    map.set_fog_color(0.69, 0.616, 0.541);
    map.set_effect("hdr");
    map.set_contrast(0.67);
    map.set_saturation(0.42);
    map.set_bloom(0.23);
}
