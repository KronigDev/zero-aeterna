//! Survival of the Fittest: Protect your base against endless waves of enemies.
use super::common::*;

pub fn generate(map: &RandomMap) {
    let biome = map.biome();
    let waypoint_flag = "actor|props/special/common/waypoint_flag_factions.xml";

    let forest1 = mix![
        grown(biome.forest_floor2, biome.tree1),
        grown(biome.forest_floor2, biome.tree2),
        biome.forest_floor2
    ];
    let forest2 = mix![
        grown(biome.forest_floor1, biome.tree4),
        grown(biome.forest_floor1, biome.tree5),
        biome.forest_floor1
    ];

    let treasure_seeker = "nonbuilder|undeletable|skirmish/units/default_support_civilian";
    let obstruction = "obstructors/placement_24x24";
    let trigger_point_attacker = "trigger/trigger_point_A";
    let trigger_point_treasures = ["trigger/trigger_point_B", "trigger/trigger_point_C", "trigger/trigger_point_D"];

    let height_land = 3.0;
    let height_hill = 30.0;
    map.start(height_hill, biome.main_terrain);
    let player_count = map.player_count();
    let center = map.center();
    let player = map.new_class();
    let hill = map.new_class();
    let forest = map.new_class();
    let dirt = map.new_class();
    let base_resource = map.new_class();
    let land = map.new_class();
    let civilians = map.new_class();
    map.log("Creating central area");
    map.create_area(
        clump(disk_area(map.tiles(0.15)), 0.7, 0.1, f64::INFINITY).at(center),
        (cover(biome.main_terrain), level(height_land, 3), mark(land)),
        ANYWHERE,
    );
    map.progress(10);
    let players = map.place_in_any_circle(map.tiles(0.3));
    let halfway = points_on_circle(player_count, players.start_angle, map.tiles(0.375), center)
        .0
        .iter()
        .map(|v| v.round())
        .collect::<Vec<_>>();
    let attacker = points_on_circle(player_count, players.start_angle, map.tiles(0.45), center)
        .0
        .iter()
        .map(|v| v.round())
        .collect::<Vec<_>>();
    let passage = points_on_circle(player_count, players.start_angle + PI / player_count as f64, map.tiles(0.5), center).0;

    map.log("Creating player bases, passages, treasure seeker woman and attacker points");
    for i in 0..player_count {
        let mut units = map.starting_entities(players.ids[i]);
        units.retain(|(name, _)| name.contains("civil_centre") || name.contains("infantry"));
        map.place_entities(players.positions[i], players.ids[i], &units, 6);
        map.place_base_decoration(players.positions[i], &Decoration::new(biome.grass_short), base_resource);

        // Passage between player and neighbor
        map.create_area(
            path(center, passage[i], map.scale(14, 24), 0.4, map.scale(3, 9), 0.2, 0.05, 0),
            (cover(biome.main_terrain), level(height_land, 4)),
            ANYWHERE,
        );

        // Treasure seeker civilian
        let civilian_location = map.find_height(players.positions[i], center, -3, 3.5, 3).unwrap_or(center).round();
        map.mark(civilians, civilian_location);
        map.place(treasure_seeker, players.ids[i], civilian_location, players.angles[i] + PI);

        // Attacker spawn point
        map.place_anywhere(waypoint_flag, 0, attacker[i], PI / 2.0);
        map.place(trigger_point_attacker, players.ids[i], attacker[i], PI / 2.0);

        // Preventing mountains in the area between player and attackers at
        // player
        map.mark_civic_centre(players.positions[i], player);
        map.mark(player, attacker[i]);
        map.mark(player, halfway[i]);
    }
    map.progress(20);
    map.cover_heights(height_land + 0.12, height_hill - 1.0, Limits::Lowest, biome.cliff);
    map.mark_heights(height_land + 0.12, height_hill - 1.0, Limits::Lowest, hill);
    map.progress(30);
    let land_constraint = stay![land, 5].remembered(map);

    for &trigger_point_treasure in &trigger_point_treasures {
        map.scatter(
            &group([item(trigger_point_treasure, 1, 1, 0, 0)]).marking(civilians),
            avoid![player, 5, hill, 5] & &land_constraint,
            map.scale(40, 140),
        );
    }
    map.progress(35);
    map.create_bumps(&land_constraint);
    map.progress(40);
    let hill_constraint = avoid![hill, 5] & avoid![player, 20, base_resource, 3, civilians, 5].remembered(map);
    if map.random.coin() {
        map.create_hills(
            terrains![biome.main_terrain, biome.cliff, biome.hill],
            &hill_constraint & &land_constraint,
            hill,
            map.scale(10, 60) * player_count as f64,
        );
    } else {
        map.create_mountains(
            biome.cliff,
            &hill_constraint & &land_constraint,
            hill,
            map.scale(10, 60) * player_count as f64,
        );
    }
    map.progress(45);

    map.create_shaped_hills(
        terrains![biome.cliff, biome.cliff, biome.hill],
        &hill_constraint & avoid![land, 5],
        hill,
        map.scale(15, 90) * player_count as f64,
        Shape::default(),
        0.5,
        55,
        2,
    );
    map.progress(50);
    let (forest_trees, straggler_trees) = biome.tree_counts(map, 1);
    map.create_forests(
        Forest::new(biome.main_terrain, biome.forest_floor1, biome.forest_floor2, forest1, forest2),
        avoid![forest, 5] & (avoid![player, 20, hill, 0, base_resource, 2, civilians, 5] & stay![land, 4]).remembered(map),
        forest,
        forest_trees,
    );

    map.progress(60);
    map.log("Creating dirt patches");
    map.create_layered_patches(
        [map.scale(3, 6), map.scale(5, 10), map.scale(8, 21)],
        terrains![
            mix![biome.main_terrain, biome.tier1_terrain],
            mix![biome.tier1_terrain, biome.tier2_terrain],
            mix![biome.tier2_terrain, biome.tier3_terrain]
        ],
        &[1.0, 1.0],
        avoid![forest, 0, hill, 0, dirt, 5, player, 12, civilians, 5] & &land_constraint,
        map.scale(15, 45),
        dirt,
    );
    map.progress(70);
    map.log("Creating grass patches");
    map.create_patches(
        [map.scale(2, 4), map.scale(3, 7), map.scale(5, 15)],
        biome.tier4_terrain,
        avoid![forest, 0, hill, 0, dirt, 5, player, 12, civilians, 5] & &land_constraint,
        map.scale(15, 45),
        dirt,
    );
    map.progress(80);
    let mut planetm = 1.0;
    if biome.id == "generic/india" {
        planetm = 8.0;
    }

    map.create_decoration(
        [
            (vec![item(biome.rock_medium, 1, 3, 0, 1)], map.scale_area(16)),
            (
                vec![item(biome.rock_large, 1, 2, 0, 1), item(biome.rock_medium, 1, 3, 0, 2)],
                map.scale_area(8),
            ),
            (vec![item(biome.grass_short, 1, 2, 0, 1)], planetm * map.scale_area(13)),
            (
                vec![item(biome.grass, 2, 4, 0, 1.8), item(biome.grass_short, 3, 6, 1.2, 2.5)],
                planetm * map.scale_area(13),
            ),
            (
                vec![item(biome.bush_medium, 1, 2, 0, 2), item(biome.bush_small, 2, 4, 0, 2)],
                planetm * map.scale_area(13),
            ),
        ],
        avoid![forest, 0, player, 0, hill, 0] & &land_constraint,
    );
    map.progress(90);

    map.create_straggler_trees(
        &[biome.tree1, biome.tree2, biome.tree4, biome.tree3],
        avoid![forest, 7, hill, 1, player, 9] & stay![land, 7],
        forest,
        straggler_trees,
    );

    map.progress(95);

    // Forbid placing foundations at the center
    let max_height = (height_hill + height_land) / 2.0;
    for x in times(map.size()).step_by(6) {
        for y in times(map.size()).step_by(6) {
            let place = vec2(x, y);
            if map.is_inside(place, 0) && map.height(place) < max_height {
                map.place_anywhere(obstruction, 0, place, PI / 2.0);
            }
        }
    }
}
