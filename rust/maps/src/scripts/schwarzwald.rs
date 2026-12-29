//! Schwarzwald: A forest heavy map with a lake in the middle and plenty of resources.
use super::common::*;
use crate::map::{MAX_HEIGHT, MIN_HEIGHT};

pub fn generate(map: &RandomMap) {
    map.set_sky("fog");
    map.set_fog_factor(0.35);
    map.set_fog_thickness(0.19);
    map.set_water_color(0.501961, 0.501961, 0.501961);
    map.set_water_tint(0.25098, 0.501961, 0.501961);
    map.set_water_waviness(0.5);
    map.set_water_type("clap");
    map.set_water_murkiness(0.75);
    map.set_saturation(0.37);
    map.set_contrast(0.4);
    map.set_brightness(0.4);
    map.set_effect("hdr");
    map.set_bloom(0.4);
    let stone_large = "gaia/rock/alpine_large";
    let metal_large = "gaia/ore/alpine_large";
    let fish = "gaia/fish/generic";
    let grass = "actor|props/flora/grass_soft_small_tall.xml";
    let grass_short = "actor|props/flora/grass_soft_large.xml";
    let rock_large = "actor|geology/stone_granite_med.xml";
    let rock_medium = "actor|geology/stone_granite_med.xml";
    let bush_medium = "actor|props/flora/bush_medit_me.xml";
    let bush_small = "actor|props/flora/bush_medit_sm.xml";
    let reeds = "actor|props/flora/reeds_pond_lush_b.xml";
    let terrain_primary = ["temp_grass_plants", "temp_plants_bog"];
    let terrain_wood = mix![
        grown("alpine_forrestfloor", "gaia/tree/oak"),
        grown("alpine_forrestfloor", "gaia/tree/pine")
    ];
    let terrain_wood_border = mix![
        grown("new_alpine_grass_mossy", "gaia/tree/oak"),
        grown("alpine_forrestfloor", "gaia/tree/pine"),
        grown("temp_grass_long", "gaia/tree/bush_temperate"),
        grown("temp_grass_clovers", "gaia/fruit/berry_01"),
        grown("temp_grass_clovers_2", "gaia/fruit/grapes"),
        grown("temp_grass_plants", "gaia/fauna_deer"),
        grown("temp_grass_plants", "gaia/fauna_rabbit"),
        "new_alpine_grass_dirt_a"
    ];
    let terrain_base = mix![
        "temp_plants_bog",
        "temp_grass_plants",
        "temp_grass_d",
        "temp_grass_plants",
        "temp_plants_bog",
        "temp_grass_plants",
        "temp_grass_plants",
        "temp_plants_bog",
        "temp_grass_plants",
        "temp_grass_plants",
        "temp_plants_bog",
        "temp_grass_plants",
        "temp_grass_plants",
        "temp_plants_bog",
        "temp_grass_plants",
        "temp_grass_plants",
        "temp_plants_bog",
        "temp_grass_plants",
        "temp_grass_plants",
        "temp_plants_bog",
        "temp_grass_plants",
        "temp_grass_d",
        "temp_grass_plants",
        "temp_plants_bog",
        "temp_grass_plants",
        "temp_grass_d",
        "temp_grass_plants",
        "temp_plants_bog",
        "temp_grass_plants",
        "temp_grass_d",
        "temp_grass_plants",
        "temp_plants_bog",
        "temp_grass_plants",
        "temp_grass_d",
        "temp_grass_plants",
        "temp_plants_bog",
        "temp_grass_plants",
        "temp_grass_d",
        "temp_grass_plants",
        "temp_plants_bog",
        "temp_grass_plants",
        "temp_grass_plants",
        grown("temp_grass_plants", "gaia/fauna_sheep")
    ];
    let terrain_base_border = [
        "temp_plants_bog", "temp_grass_plants", "temp_grass_d", "temp_grass_plants", "temp_plants_bog", "temp_grass_plants",
        "temp_grass_plants", "temp_plants_bog", "temp_grass_plants", "temp_grass_plants", "temp_plants_bog", "temp_grass_plants",
        "temp_grass_plants", "temp_plants_bog", "temp_grass_plants", "temp_grass_plants", "temp_plants_bog", "temp_grass_plants",
        "temp_grass_plants", "temp_plants_bog", "temp_grass_plants", "temp_grass_d", "temp_grass_plants", "temp_plants_bog",
        "temp_grass_plants", "temp_grass_d", "temp_grass_plants", "temp_plants_bog", "temp_grass_plants", "temp_grass_d",
        "temp_grass_plants", "temp_plants_bog", "temp_grass_plants", "temp_grass_d", "temp_grass_plants", "temp_plants_bog",
        "temp_grass_plants", "temp_grass_d", "temp_grass_plants", "temp_plants_bog", "temp_grass_plants", "temp_grass_plants",
    ];
    let base_tex = ["temp_road", "temp_road_overgrown"];
    let terrain_path = ["temp_road", "temp_road_overgrown"];
    let water = mix!["dirt_brown_d"];
    let water_border = mix!["dirt_brown_d"];
    let height_land = 1.0;
    let height_offset_path = -0.1;
    map.start(height_land, terrain_primary);
    let player = map.new_class();
    let path = map.new_class();
    let forest = map.new_class();
    let water_class = map.new_class();
    let metal = map.new_class();
    let rock = map.new_class();
    let food = map.new_class();
    let base_resource = map.new_class();
    let open = map.new_class();
    let center = map.center();
    let map_radius = map.size() / 2.0;
    let player_count = map.player_count();
    let base_radius = 15.0;
    let min_player_radius = (map_radius - 1.5 * base_radius).min(5.0 / 8.0 * map_radius);
    let max_player_radius = (map_radius - base_radius).min(3.0 / 4.0 * map_radius);
    let mut player_position = Vec::new();
    let player_angle_start = map.random.angle();
    let player_angle_add_avrg = 2.0 * PI / player_count as f64;
    let player_angle_max_off = player_angle_add_avrg / 4.0;
    let resource_radius = map.tiles(1.0 / 3.0);

    // Set up woods.
    // For large maps there are memory errors with too many trees.
    // A density of 256x192/mapArea works with 0 players.
    // Around each player there is an area without trees
    // so with more players the max density can increase a bit.
    // Has to be tweeked but works ok.
    let max_tree_density = (256.0 * (192.0 + 8.0 * player_count as f64) / map.size().powi(2)).min(1.0);
    // 1 means 50% chance in deepest wood, 0.5 means 25% chance in deepest
    // wood.
    let bush_chance = 1.0 / 3.0;

    // Set height limits and water level by map size.
    // Set target min and max height depending on map size
    // to make average steepness about the same on all map sizes.
    let steepness = (map.size() + 512.0) / 8192.0;
    let (lowest, highest) = (MIN_HEIGHT * steepness, MAX_HEIGHT * steepness);

    // Set average water coverage.
    // NOTE: Since erosion is not predictable actual water coverage might vary
    // much with the same values.
    let average_water_coverage = 1.0 / 5.0;
    let height_sea_ground = lowest - MIN_HEIGHT + average_water_coverage * (highest - lowest);
    let sea = height_sea_ground + MIN_HEIGHT;
    map.set_water_height(height_sea_ground);

    // Setting a 3x3 grid as initial heightmap.
    let initial_reliefmap = [[highest, highest, highest], [highest, lowest, highest], [highest, highest, highest]];

    map.shape_by_grid(lowest, highest, initial_reliefmap, 0.5);
    map.log("Smoothing map");
    map.create_area(Everywhere, smooth(1, 0.8, 5), ANYWHERE);
    map.rescale_heights(lowest, highest);

    // 0 Deep water
    // 1 Medium Water
    // 2 Shallow water
    // 3 Shore
    // 4 Low ground
    // 5 Player and path height
    // 6 High ground
    // 7 Lower forest border
    // 8 Forest
    // 9 Upper forest border
    // 10 Hilltop
    let limits = [
        lowest + 1.0 / 3.0 * (sea - lowest),
        lowest + 2.0 / 3.0 * (sea - lowest),
        lowest + (sea - lowest),
        sea + 1.0 / 8.0 * (highest - sea),
        sea + 2.0 / 8.0 * (highest - sea),
        sea + 3.0 / 8.0 * (highest - sea),
        sea + 4.0 / 8.0 * (highest - sea),
        sea + 5.0 / 8.0 * (highest - sea),
        sea + 6.0 / 8.0 * (highest - sea),
        sea + 7.0 / 8.0 * (highest - sea),
        sea + (highest - sea),
    ];

    map.log("Locating and smoothing playerbases");
    for i in 0..player_count {
        let position = around(
            center,
            map.random.float(min_player_radius, max_player_radius),
            (player_angle_start + i as f64 * player_angle_add_avrg + map.random.float(0, player_angle_max_off)) % (2.0 * PI),
        )
        .round();

        map.create_area(
            clump(disk_area(20), 0.8, 0.8, f64::INFINITY).at(position),
            level(map.height(position), 20),
            ANYWHERE,
        );
        player_position.push(position);
    }

    // player class painted below
    // No chicken
    map.place_bases(
        &Placement::new(map.players_by_team(), player_position.clone()),
        &Base {
            class: None,
            defence: Defence::None,
            city: Some(City {
                radius: Some(0.8 * base_radius),
                smoothness: 1.0 / 8.0,
                ..City::painted((cover(mix![base_tex]), mark(player)))
            }),
            berries: Some(Berries {
                count: (2.0, 2.0),
                ..Berries::new("gaia/fruit/berry_01")
            }),
            mines: Some(Mines {
                distance: 15.0,
                angle: (PI / 2.0, PI),
                ..Mines::new([metal_large, stone_large])
            }),
            trees: Some(Trees::new("gaia/tree/oak_large", 2)),
            ..Base::new(base_resource, base_resource)
        },
    );

    map.log("Creating mines");
    for (min_height, max_height) in [
        (limits[3], (limits[4] + limits[3]) / 2.0),
        ((limits[5] + limits[6]) / 2.0, limits[7]),
    ] {
        for (template, tile_class) in [(stone_large, rock), (metal_large, metal)] {
            map.place_groups(
                &group([item(template, 1, 1, 0, 4)]).marking(tile_class),
                height(min_height, max_height) & avoid![forest, 4, player, 20, metal, 40, rock, 40],
                (map.scale(2, 8), 100),
            );
        }
    }

    map.progress(50);
    map.log("Painting textures");
    let between_shallow_and_shore = (limits[3] + limits[2]) / 2.0;
    map.create_area(
        by_height(limits[2], between_shallow_and_shore, Limits::Both),
        layered(terrains![terrain_base, terrain_base_border], &[5.0]),
        ANYWHERE,
    );

    map.mark_heights(limits[2], between_shallow_and_shore, Limits::Lowest, open);

    map.create_area(
        by_height(lowest, limits[2], Limits::Both),
        layered(terrains![water_border, water], &[2.0]),
        ANYWHERE,
    );

    map.mark_heights(lowest, limits[2], Limits::Lowest, water_class);
    map.progress(60);
    map.log("Painting paths");
    let path_blending = player_count <= 4;
    for i in 0..player_count + usize::from(path_blending) {
        for j in if path_blending { 0 } else { i + 1 }..player_count + 1 {
            let path_start = if i < player_count { player_position[i] } else { center };
            let path_end = if j < player_count { player_position[j] } else { center };

            map.create_area(
                RandomPath {
                    start: path_start,
                    end: path_end,
                    width: 1.75,
                    gap: base_radius / 2.0,
                    blended: path_blending,
                },
                (cover(terrain_path), raise(height_offset_path, 1), mark(path)),
                avoid![path, 0, open, 0, water_class, 4, base_resource, 4],
            );
        }
    }
    map.progress(75);
    map.log("Creating decoration");
    map.create_decoration(
        [
            (vec![item(rock_medium, 1, 3, 0, 1)], map.scale_area(16)),
            (vec![item(rock_large, 1, 2, 0, 1), item(rock_medium, 1, 3, 0, 2)], map.scale_area(8)),
            (vec![item(grass_short, 1, 2, 0, 1)], map.scale_area(13)),
            (
                vec![item(grass, 2, 4, 0, 1.8), item(grass_short, 3, 6, 1.2, 2.5)],
                map.scale_area(13),
            ),
            (
                vec![item(bush_medium, 1, 2, 0, 2), item(bush_small, 2, 4, 0, 2)],
                map.scale_area(13),
            ),
        ],
        avoid![forest, 1, player, 0, path, 3, water_class, 3],
    );

    map.progress(80);
    map.log("Growing fish");
    map.create_food(
        [(vec![item(fish, 2, 3, 0, 2)], 100 * player_count)],
        avoid![food, 5] & stay![water_class, 4],
        food,
    );

    map.progress(85);
    map.log("Planting reeds");
    let kinds = [reeds];
    for &kind in &kinds {
        map.scatter(
            &group([item(kind, 1, 1, 0, 0)]),
            border(water_class, 0, 6),
            map.scale(1, 2) * 1000.0,
        );
    }

    map.progress(90);
    map.log("Planting trees");
    for x in times(map.size()) {
        for z in times(map.size()) {
            let position = vec2(x, z);

            if !map.is_inside(position, 0) {
                continue;
            }

            // The 0.5 is a correction for the entities placed on the
            // center of tiles
            let radius = (position + vec2(0.5, 0.5)).distance_to(center);
            let mut min_dist_to_sl = map.size();
            for &place in &player_position {
                min_dist_to_sl = min_dist_to_sl.min(position.distance_to(place));
            }

            // Woods tile based
            let dens_fact_sl = ((min_dist_to_sl - base_radius) / base_radius).clamp(0.0, 1.0);
            let dens_fact_rad = ((resource_radius - radius) / resource_radius).abs();
            let dens_actual = max_tree_density * dens_fact_sl * dens_fact_rad * 0.75;

            if !map.random.chance(dens_actual) {
                continue;
            }

            let is_border = dens_actual < map.random.float(0, bush_chance * max_tree_density);

            let constraint = if is_border {
                avoid![path, 1, open, 2, water_class, 3, metal, 4, rock, 4]
            } else {
                avoid![path, 2, open, 3, water_class, 4, metal, 4, rock, 4]
            };

            if constraint.allows(map, position) {
                map.mark(forest, position);
                map.cover(position, if is_border { terrain_wood_border } else { terrain_wood });
            }
        }
    }

    map.place_nomads(player, avoid![water_class, 4, forest, 1, food, 2, metal, 4, rock, 4]);
    map.progress(100);
}
