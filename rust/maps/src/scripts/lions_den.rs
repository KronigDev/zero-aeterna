//! Lion's Den: High cliffs protect each player's main base.
use super::common::*;
use crate::scenery::*;

pub fn generate(map: &RandomMap) {
    let biome = map.biome();
    let height_valley = 0.0;
    let height_path = 10.0;
    let height_den = 15.0;
    let height_hill = 50.0;
    map.start(height_hill, biome.tier2_terrain);
    let center = map.center();
    let player_count = map.player_count();
    let start_angle = map.random.angle();

    let scenery = Scenery::new(map, biome.clone());
    let c = scenery.classes;
    let step = map.new_class();
    map.create_area(Everywhere, mark(c.land), ANYWHERE);
    map.progress(10);

    scenery.place_bases(
        &map.place_as("circle", map.tiles(0.4), map.tiles(map.random.float(0.05, 0.1)), start_angle),
        Defence::Walls,
    );
    map.progress(20);

    let create_sunken_terrain = || {
        let mut middle = biome.dirt;
        let mut lower = biome.tier2_terrain;
        let mut road = biome.road;

        if biome.id == "generic/arctic" {
            middle = biome.tier2_terrain;
            lower = biome.tier1_terrain;
        }

        if biome.id == "generic/alpine" {
            middle = biome.shore;
            lower = biome.tier4_terrain;
        }

        if biome.id == "generic/aegean" {
            middle = biome.tier1_terrain;
            lower = biome.forest_floor1.into();
        }

        if biome.id == "generic/savanna" {
            middle = biome.tier2_terrain;
            lower = biome.tier4_terrain;
        }

        if biome.id == "generic/india" || biome.id == "generic/autumn" {
            road = biome.road_wild;
        }

        if biome.id == "generic/autumn" {
            middle = biome.shore;
        }

        let mut exp_size = disk_area(map.tiles(0.14)) / player_count as f64;
        let exp_dist = 0.1 + player_count as f64 / 200.0;
        let mut exp_angle = 0.75;

        if player_count <= 2 {
            exp_size = disk_area(map.tiles(0.075));
            exp_angle = 0.72;
        }

        let mut n_road = 0.44;
        let mut n_exp = 0.425;

        if player_count < 4 {
            n_road = 0.42;
            n_exp = 0.4;
        }

        map.log("Creating central valley");
        map.create_area(
            disk(map.tiles(0.29)).at(center),
            (
                layered(terrains![biome.cliff, lower], &[3.0]),
                level(height_valley, 3),
                mark(c.valley),
            ),
            ANYWHERE,
        );

        map.log("Creating central hill");
        map.create_area(
            disk(map.tiles(0.21)).at(center),
            (
                layered(terrains![biome.cliff, biome.tier2_terrain], &[3.0]),
                level(height_hill, 3),
                mark(c.mountain),
            ),
            ANYWHERE,
        );

        let get_coords = |distance: f64, player: usize, offset: f64| {
            let angle = start_angle + (player as f64 + offset) * 2.0 * PI / player_count as f64;
            around(center, map.tiles(distance), angle).round()
        };

        for i in 0..player_count {
            let player_position = get_coords(0.4, i, 0.0);

            // Path from player to expansion
            let expansion_position = get_coords(exp_dist, i, exp_angle);
            map.create_area(
                path(player_position, expansion_position, 12, 0.7, 0.5, 0.1, -1, 0),
                (
                    layered(terrains![biome.cliff, middle, road], &[3.0, 4.0]),
                    level(height_path, 3),
                    mark(step),
                ),
                ANYWHERE,
            );

            // Path from player to neighbor
            for neighbor_offset in [-0.5, 0.5] {
                let neighbor_position = get_coords(n_road, i, neighbor_offset);
                let path_position = get_coords(0.47, i, 0.0);
                map.create_area(
                    path(path_position, neighbor_position, 19, 0.4, 0.5, 0.1, -0.6, 0),
                    (
                        layered(terrains![biome.cliff, middle, road], &[3.0, 6.0]),
                        level(height_path, 3),
                        mark(step),
                    ),
                    ANYWHERE,
                );
            }

            // Den
            map.create_area(
                clump(
                    disk_area(map.tiles(0.1)) / (if map.settings.nomad { 2.0 } else { 1.0 }),
                    0.9,
                    0.3,
                    f64::INFINITY,
                )
                .at(player_position),
                (
                    layered(terrains![biome.cliff, biome.main_terrain], &[3.0]),
                    level(height_den, 3),
                    mark(c.valley),
                ),
                ANYWHERE,
            );

            // Expansion
            map.create_area(
                clump(exp_size, 0.9, 0.3, f64::INFINITY).at(expansion_position),
                (
                    layered(terrains![biome.cliff, biome.main_terrain], &[3.0]),
                    level(height_den, 3),
                    mark(c.settlement),
                ),
                avoid![c.settlement, 2],
            );
        }

        map.log("Creating the expansions between players");
        for i in 0..player_count {
            let position = get_coords(n_exp, i, 0.5);
            map.create_area(
                clump(exp_size, 0.9, 0.3, f64::INFINITY).at(position),
                (
                    layered(terrains![biome.cliff, lower], &[3.0]),
                    level(height_valley, 3),
                    mark(c.settlement),
                ),
                ANYWHERE,
            );
        }
    };

    create_sunken_terrain();
    map.progress(30);

    scenery.add(&[
        element(
            patches,
            avoid![c.base_resource, 5, c.dirt, 5, c.forest, 2, c.mountain, 2, c.player, 12, step, 5] & stay![c.valley, 7],
            &[size::NORMAL],
            &[mix::NORMAL],
            &[amount::NORMAL],
        ),
        element(
            patches,
            avoid![c.base_resource, 5, c.dirt, 5, c.forest, 2, c.mountain, 2, c.player, 12] & stay![c.settlement, 7],
            &[size::NORMAL],
            &[mix::NORMAL],
            &[amount::NORMAL],
        ),
        element(
            patches,
            avoid![c.base_resource, 5, c.dirt, 5, c.forest, 2] & stay![c.player, 1],
            &[size::NORMAL],
            &[mix::NORMAL],
            &[amount::NORMAL],
        ),
        element(
            plants,
            avoid![c.base_resource, 5, c.forest, 2] & stay![c.player, 1],
            &[size::NORMAL],
            &[mix::NORMAL],
            &[amount::NORMAL],
        ),
        element(
            plants,
            avoid![c.base_resource, 5, c.forest, 2, c.mountain, 2, c.player, 12, step, 2] & stay![c.valley, 7],
            &[size::NORMAL],
            &[mix::NORMAL],
            &[amount::NORMAL],
        ),
        element(
            plants,
            avoid![c.base_resource, 5, c.forest, 2, c.mountain, 2, c.player, 12] & stay![c.settlement, 7],
            &[size::NORMAL],
            &[mix::NORMAL],
            &[amount::NORMAL],
        ),
        element(
            plants,
            avoid![c.base_resource, 5, c.forest, 2, c.mountain, 2, c.player, 12] & stay![step, 7],
            &[size::NORMAL],
            &[mix::NORMAL],
            &[amount::SCARCE],
        ),
    ]);
    map.progress(40);

    scenery.add_shuffled(&[
        element(
            metal,
            avoid![c.base_resource, 5, c.berries, 5, c.forest, 3, c.player, 30, c.rock, 10, c.metal, 20] & stay![c.settlement, 7],
            &[size::NORMAL],
            &[mix::SAME],
            &[amount::TONS],
        ),
        element(
            metal,
            avoid![
                c.base_resource, 5, c.berries, 5, c.forest, 3, c.player, 10, c.rock, 10, c.metal, 20, c.mountain, 5, step, 5
            ] & stay![c.valley, 7],
            &[size::NORMAL],
            &[mix::SAME],
            amount::ALL,
        ),
        element(
            stone,
            avoid![c.base_resource, 5, c.berries, 5, c.forest, 3, c.player, 30, c.rock, 20, c.metal, 10] & stay![c.settlement, 7],
            &[size::NORMAL],
            &[mix::SAME],
            &[amount::TONS],
        ),
        element(
            stone,
            avoid![
                c.base_resource, 5, c.berries, 5, c.forest, 3, c.player, 10, c.rock, 20, c.metal, 10, c.mountain, 5, step, 5
            ] & stay![c.valley, 7],
            &[size::NORMAL],
            &[mix::SAME],
            amount::ALL,
        ),
        element(
            forests,
            avoid![c.base_resource, 5, c.berries, 5, c.forest, 18, c.metal, 3, c.player, 20, c.rock, 3] & stay![c.settlement, 7],
            &[size::NORMAL, size::BIG],
            &[mix::SAME],
            &[amount::TONS],
        ),
        element(
            forests,
            avoid![
                c.base_resource, 5, c.berries, 3, c.forest, 18, c.metal, 3, c.mountain, 5, c.player, 5, c.rock, 3, step, 1
            ] & stay![c.valley, 7],
            &[size::NORMAL, size::BIG],
            &[mix::SAME],
            &[amount::TONS],
        ),
    ]);
    map.progress(60);

    scenery.add_shuffled(&[
        element(
            fruits,
            avoid![
                c.base_resource, 5, c.berries, 30, c.forest, 5, c.metal, 10, c.player, 20, c.rock, 10
            ] & stay![c.settlement, 7],
            size::ALL,
            mix::ALL,
            &[amount::TONS],
        ),
        element(
            fruits,
            avoid![
                c.base_resource, 5, c.berries, 30, c.forest, 5, c.metal, 10, c.mountain, 5, c.player, 10, c.rock, 10, step, 5
            ] & stay![c.valley, 7],
            size::ALL,
            mix::ALL,
            amount::ALL,
        ),
        element(
            game,
            avoid![c.animals, 20, c.base_resource, 5, c.forest, 0, c.metal, 1, c.player, 20, c.rock, 1] & stay![c.settlement, 7],
            size::ALL,
            mix::ALL,
            &[amount::TONS],
        ),
        element(
            game,
            avoid![
                c.animals, 20, c.base_resource, 5, c.forest, 0, c.metal, 1, c.mountain, 5, c.player, 10, c.rock, 1, step, 5
            ] & stay![c.valley, 7],
            size::ALL,
            mix::ALL,
            amount::ALL,
        ),
        element(
            straggler_trees,
            avoid![c.base_resource, 5, c.berries, 5, c.forest, 7, c.metal, 3, c.player, 12, c.rock, 3] & stay![c.settlement, 7],
            size::ALL,
            mix::ALL,
            &[amount::TONS],
        ),
        element(
            straggler_trees,
            avoid![
                c.base_resource, 5, c.berries, 5, c.forest, 7, c.metal, 3, c.mountain, 5, c.player, 10, c.rock, 3, step, 5
            ] & stay![c.valley, 7],
            size::ALL,
            mix::ALL,
            amount::PLENTY,
        ),
        element(
            straggler_trees,
            avoid![c.player, 10, c.base_resource, 5, c.berries, 5, c.forest, 3, c.metal, 5, c.rock, 5] & stay![c.player, 1],
            &[size::HUGE],
            &[mix::SAME],
            &[amount::TONS],
        ),
    ]);
    map.progress(75);

    scenery.add(&[element(
        plants,
        avoid![c.base_resource, 5, c.valley, 4, c.player, 4, c.settlement, 4, step, 4] & stay![c.land, 2],
        &[size::NORMAL],
        &[mix::NORMAL],
        &[amount::TONS],
    )]);
    map.progress(80);

    scenery.add(&[element(
        props,
        avoid![c.base_resource, 5, c.valley, 4, c.player, 4, c.settlement, 4, step, 4] & stay![c.land, 2],
        &[size::NORMAL],
        &[mix::NORMAL],
        &[amount::SCARCE],
    )]);
    map.progress(85);

    scenery.add(&[element(
        plants,
        avoid![c.base_resource, 5, c.player, 4, c.settlement, 4, step, 4] & stay![c.mountain, 2],
        &[size::NORMAL],
        &[mix::NORMAL],
        &[amount::TONS],
    )]);
    map.progress(90);

    scenery.add(&[element(
        props,
        avoid![c.base_resource, 5, c.player, 4, c.settlement, 4, step, 4] & stay![c.mountain, 2],
        &[size::NORMAL],
        &[mix::NORMAL],
        &[amount::SCARCE],
    )]);
    map.progress(95);

    map.place_nomads(
        c.player,
        height(height_valley, height_path) & avoid![c.forest, 1, c.metal, 4, c.rock, 4, c.animals, 2],
    );
}
