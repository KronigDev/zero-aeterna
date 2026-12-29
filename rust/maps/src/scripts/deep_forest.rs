//! Deep Forest: A deep dark forest in Germania.
use super::common::*;

pub fn generate(map: &RandomMap) {
    let template_stone = "gaia/rock/temperate_small";
    let template_stone_mine = "gaia/rock/temperate_large";
    let template_metal_mine = "gaia/ore/temperate_large";
    let template_temple = "gaia/ruins/unfinished_greek_temple";

    let terrain_primary = [
        "temp_grass", "temp_grass_b", "temp_grass_c", "temp_grass_d", "temp_grass_long_b", "temp_grass_clovers_2", "temp_grass_mossy",
        "temp_grass_plants",
    ];
    let terrain_wood = mix![
        grown("temp_grass_mossy", "gaia/tree/oak"),
        grown("temp_forestfloor_pine", "gaia/tree/pine"),
        grown("temp_mud_plants", "gaia/tree/dead"),
        grown("temp_plants_bog", "gaia/tree/oak_large"),
        grown("temp_dirt_gravel_plants", "gaia/tree/aleppo_pine"),
        grown("temp_forestfloor_autumn", "gaia/tree/carob")
    ];
    let terrain_wood_border = mix![
        grown("temp_grass_plants", "gaia/tree/euro_beech"),
        grown("temp_grass_mossy", "gaia/tree/poplar"),
        grown("temp_grass_mossy", "gaia/tree/poplar_lombardy"),
        grown("temp_grass_long", "gaia/tree/bush_temperate"),
        grown("temp_mud_plants", "gaia/tree/bush_temperate"),
        grown("temp_mud_plants", "gaia/tree/bush_badlands"),
        grown("temp_grass_long", "gaia/fruit/apple"),
        grown("temp_grass_clovers", "gaia/fruit/berry_01"),
        grown("temp_grass_clovers_2", "gaia/fruit/grapes"),
        grown("temp_grass_plants", "gaia/fauna_deer"),
        grown("temp_grass_long_b", "gaia/fauna_rabbit"),
        "temp_grass_plants"
    ];
    let terrain_base = ["temp_dirt_gravel", "temp_grass_b"];
    let terrain_base_border = ["temp_grass_b", "temp_grass_b", "temp_grass", "temp_grass_c", "temp_grass_mossy"];
    let terrain_base_center = ["temp_dirt_gravel", "temp_dirt_gravel", "temp_grass_b"];
    let terrain_path = ["temp_road", "temp_road_overgrown", "temp_grass_b"];
    let terrain_hill = [
        "temp_highlands", "temp_highlands", "temp_highlands", "temp_dirt_gravel_b", "temp_cliff_a",
    ];
    let terrain_hill_border = mix![
        "temp_highlands",
        "temp_highlands",
        "temp_highlands",
        "temp_dirt_gravel_b",
        "temp_dirt_gravel_plants",
        "temp_highlands",
        "temp_highlands",
        "temp_highlands",
        "temp_dirt_gravel_b",
        "temp_dirt_gravel_plants",
        "temp_highlands",
        "temp_highlands",
        "temp_highlands",
        "temp_cliff_b",
        "temp_dirt_gravel_plants",
        "temp_highlands",
        "temp_highlands",
        "temp_highlands",
        "temp_cliff_b",
        "temp_dirt_gravel_plants",
        grown("temp_highlands", "gaia/fauna_goat")
    ];

    let height_path = -2.0;
    let height_land = 0.0;
    let height_offset_random_path = 1.0;
    map.start(height_land, terrain_primary);
    let map_radius = map.size() / 2.0;
    let center = map.center();
    let player = map.new_class();
    let path = map.new_class();
    let hill = map.new_class();
    let forest = map.new_class();
    let base_resource = map.new_class();
    let player_count = map.player_count();
    let base_radius = 20.0;
    let min_player_radius = (map_radius - 1.5 * base_radius).min(5.0 / 8.0 * map_radius);
    let max_player_radius = (map_radius - base_radius).min(3.0 / 4.0 * map_radius);
    let mut player_position = Vec::new();
    let mut player_angle = Vec::new();
    let player_angle_start = map.random.angle();
    let player_angle_add_avrg = 2.0 * PI / player_count as f64;
    let player_angle_max_off = player_angle_add_avrg / 4.0;
    let radius_ec = (map_radius / 8.0).max(base_radius / 2.0);
    let resource_radius = map.tiles(1.0 / 3.0);
    let resource_per_player = [template_stone, template_metal_mine];

    // For large maps there are memory errors with too many trees. A density
    // of 256x192/mapArea works with 0 players.
    // Around each player there is an area without trees so with more players
    // the max density can increase a bit.
    // Has to be tweeked but works ok
    let max_tree_density = (256.0 * (192.0 + 8.0 * player_count as f64) / map.size().powi(2)).min(1.0);
    // 1 means 50% chance in deepest wood, 0.5 means 25% chance in deepest
    // wood
    let bush_chance = 1.0 / 3.0;

    let player_ids = map.players_by_team();
    for i in 0..player_count {
        let angle = (player_angle_start + i as f64 * player_angle_add_avrg + map.random.float(0, player_angle_max_off)) % (2.0 * PI);
        let distance = vec2(map.random.float(min_player_radius, max_player_radius), 0);
        player_angle.push(angle);
        player_position.push(center + distance.rotate(-angle).round());
    }
    map.progress(10);

    // player class painted below
    map.place_bases(
        &Placement::new(player_ids, player_position.clone()),
        &Base {
            class: None,
            city: Some(City {
                radius: Some(0.8 * base_radius),
                smoothness: 1.0 / 8.0,
                ..City::painted((
                    layered(
                        terrains![terrain_base_border, terrain_base, terrain_base_center],
                        &[base_radius / 4.0, base_radius / 4.0],
                    ),
                    mark(player),
                ))
            }),
            animals: Some(Animals::chicken()),
            berries: Some(Berries {
                count: (2.0, 2.0),
                distance: 12.0,
                spread: (5.0, 8.0),
                ..Berries::new("gaia/fruit/grapes")
            }),
            mines: Some(Mines {
                angle: (PI / 2.0, PI),
                ..Mines::new([template_metal_mine, template_stone_mine])
            }),
            trees: Some(Trees::new("gaia/tree/oak_large", 2)),
            ..Base::new(base_resource, base_resource)
        },
    );
    map.progress(30);
    map.log("Painting paths");
    let path_blending = player_count <= 4;
    for i in times(player_count as f64 + (if path_blending { 1.0 } else { 0.0 })) {
        for j in if path_blending { 0 } else { i + 1 }..player_count + 1 {
            let path_start = if i < player_count { player_position[i] } else { center };
            let path_end = if j < player_count { player_position[j] } else { center };

            map.create_area(
                RandomPath {
                    start: path_start,
                    end: path_end,
                    width: 1.25,
                    gap: base_radius / 2.0,
                    blended: path_blending,
                },
                (
                    cover(terrain_path),
                    level(height_path, 2).rough(height_offset_random_path),
                    mark(path),
                ),
                avoid![base_resource, 4],
            );
        }
    }
    map.progress(50);
    map.log("Placing expansion resources");
    for i in 0..player_count {
        for r_index in 0..resource_per_player.len() {
            let angle_dist = if player_count > 1 {
                (player_angle[(i + 1) % player_count] - player_angle[i] + 2.0 * PI) % (2.0 * PI)
            } else {
                2.0 * PI
            };

            // they are supposed to be in between players on the same
            // radius
            let angle = player_angle[i] + angle_dist * (r_index as f64 + 1.0) / (resource_per_player.len() as f64 + 1.0);
            let position = around(center, resource_radius, angle).round();
            map.place(resource_per_player[r_index], 0, position, map.random.angle());

            map.create_area(
                clump(40, 1.0 / 2.0, 1.0 / 8.0, f64::INFINITY).at(position),
                (
                    layered(terrains![terrain_hill_border, terrain_hill], &[1.0]),
                    flat(map.random.float(1, 2)),
                    mark(hill),
                ),
                ANYWHERE,
            );
        }
    }
    map.progress(60);
    map.log("Placing temple");
    map.place(template_temple, 0, center, map.random.angle());
    map.mark(base_resource, center);
    map.log("Creating central mountain");
    map.create_area(
        clump(radius_ec * radius_ec, 1.0 / 2.0, 1.0 / 8.0, f64::INFINITY).at(center),
        (
            layered(terrains![terrain_hill_border, terrain_hill], &[radius_ec / 4.0]),
            flat(map.random.float(1, 2)),
            mark(hill),
        ),
        ANYWHERE,
    );

    // Woods and general height map
    for x in times(map.size()) {
        for z in times(map.size()) {
            let position = vec2(x, z);

            // The 0.5 is a correction for the entities placed on the
            // center of tiles
            let radius = center.distance_to(position + vec2(0.5, 0.5));
            let mut min_dist_to_sl = map.size();
            for &place in &player_position {
                min_dist_to_sl = min_dist_to_sl.min(position.distance_to(place));
            }

            // Woods tile based
            let dens_fact_sl = ((min_dist_to_sl - base_radius) / base_radius).clamp(0.0, 1.0);
            let dens_fact_rad = ((resource_radius - radius) / resource_radius).abs();
            let dens_fact_ec = ((radius - radius_ec) / radius_ec).clamp(0.0, 1.0);
            let dens_actual = max_tree_density * dens_fact_sl * dens_fact_rad * dens_fact_ec;

            if map.random.chance(dens_actual) && map.is_inside(position, 0) {
                let border = dens_actual < map.random.float(0, bush_chance * max_tree_density);
                if avoid![path, 1, hill, if border { 0.0 } else { 1.0 }].allows(map, position) {
                    map.cover(position, if border { terrain_wood_border } else { terrain_wood });
                    map.set_height(position, map.random.float(0, 1));
                    map.mark(forest, position);
                }
            }

            // General height map
            let h_var_middle_hill = map.tiles(1.0 / 64.0) * (1.0 + libm::cos(3.0 / 2.0 * PI * radius / map_radius));
            let h_var_hills = 5.0 * (1.0 + libm::sin(x as f64 / 10.0) * libm::sin(z as f64 / 10.0));
            map.set_height(position, map.height(position) + h_var_middle_hill + h_var_hills + 1.0);
        }
    }
    map.progress(95);
    map.place_nomads(player, avoid![forest, 1, base_resource, 4, hill, 4]);
}
